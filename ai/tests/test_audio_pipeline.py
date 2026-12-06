"""Unit test cho pipeline Speech & Audio Analysis (Tuần 6 — Nhóm A, B, C, D).

Chức năng chính:
- Kiểm thử Nhóm A (`preprocessor.py`): nhận diện định dạng thực tế bằng magic bytes (WebM/Opus,
  WAV, MP3, M4A), giải mã & chuẩn hóa 16kHz mono, dọn sạch thư mục tạm, lỗi file rỗng/quá lớn/hỏng/quá dài.
- Kiểm thử Nhóm B (`asr/`): `resolve_asr_device` độc lập, `PhoWhisperAdapter` xử lý im lặng,
  CUDA OOM và giữ nguyên transcript gốc tách riêng `normalized_transcript` (mock model chạy nhanh).
- Kiểm thử Nhóm C (`vad.py`, `features.py`): VAD segments, khoảng nghỉ, im lặng hoàn toàn,
  phân biệt `None` vs `0` cho F0/RMS/WPM.
- Kiểm thử Nhóm D (`filler_words.py`): từ đệm tiếng Việt, quy tắc ngữ cảnh cho 'thì'/'dạ',
  từ đệm cấu hình thêm và giữ nguyên tuyệt đối transcript gốc.
"""

from __future__ import annotations

import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import soundfile as sf

from app.core.exceptions import AppException
from app.pipelines.asr.base import ASRSegment, clean_hallucination_artifacts
from app.pipelines.asr.phowhisper import (
    PhoWhisperAdapter,
    compute_max_new_tokens,
    resolve_asr_device,
    trim_waveform_for_asr,
)
from app.pipelines.audio_analysis.features import (
    compute_speaking_rate_wpm,
    extract_energy_features,
    extract_pitch_features,
)
from app.pipelines.audio_analysis.filler_words import detect_filler_words
from app.pipelines.audio_analysis.preprocessor import (
    detect_audio_format,
    preprocess_audio_bytes,
    resolve_ffmpeg_binary,
)
from app.pipelines.audio_analysis.vad import detect_speech_segments


def build_sine_wav_bytes(
    *,
    duration_sec: float = 1.5,
    sample_rate: int = 16000,
    freq_hz: float = 220.0,
    amplitude: float = 0.4,
    channels: int = 1,
) -> bytes:
    """Tạo tệp WAV sóng sin trong RAM dùng cho kiểm thử âm thanh có thanh điệu."""
    num_samples = int(duration_sec * sample_rate)
    t = np.linspace(0.0, duration_sec, num_samples, endpoint=False, dtype=np.float32)
    mono = (amplitude * np.sin(2.0 * np.pi * freq_hz * t)).astype(np.float32)
    data = np.column_stack([mono] * channels) if channels > 1 else mono
    buf = io.BytesIO()
    sf.write(buf, data, sample_rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def build_silence_wav_bytes(*, duration_sec: float = 1.0, sample_rate: int = 16000) -> bytes:
    """Tạo tệp WAV im lặng hoàn toàn (biên độ = 0) trong RAM."""
    samples = np.zeros(int(duration_sec * sample_rate), dtype=np.float32)
    buf = io.BytesIO()
    sf.write(buf, samples, sample_rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def build_two_segment_speech_waveform(sample_rate: int = 16000) -> np.ndarray:
    """Tạo tín hiệu có 2 đoạn sóng 220Hz (0.6s) cách nhau khoảng lặng 1.2s để test VAD & pause."""
    t_seg = np.linspace(0.0, 0.6, int(0.6 * sample_rate), endpoint=False, dtype=np.float32)
    speech = (0.4 * np.sin(2.0 * np.pi * 220.0 * t_seg)).astype(np.float32)
    lead_sil = np.zeros(int(0.2 * sample_rate), dtype=np.float32)
    mid_sil = np.zeros(int(1.2 * sample_rate), dtype=np.float32)
    tail_sil = np.zeros(int(0.2 * sample_rate), dtype=np.float32)
    return np.concatenate([lead_sil, speech, mid_sil, speech, tail_sil])


def transcode_wav_to_format(wav_bytes: bytes, target_format: str) -> bytes:
    """Chuyển đổi WAV mẫu sang WebM/Opus, MP3 hoặc M4A bằng FFmpeg để kiểm thử giải mã thật."""
    ffmpeg_bin = resolve_ffmpeg_binary()
    codec_args = {
        "webm": ["-c:a", "libopus", "-b:a", "48k"],
        "mp3": ["-c:a", "libmp3lame", "-b:a", "64k"],
        "m4a": ["-c:a", "aac", "-b:a", "64k"],
    }
    with tempfile.TemporaryDirectory(prefix="test_transcode_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        src = tmp_path / "source.wav"
        dst = tmp_path / f"output.{target_format}"
        src.write_bytes(wav_bytes)
        cmd = [
            ffmpeg_bin,
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(src),
            *codec_args[target_format],
            str(dst),
        ]
        completed = subprocess.run(cmd, capture_output=True, timeout=30, check=False)
        if completed.returncode != 0 or not dst.is_file():
            raise RuntimeError(
                f"FFmpeg transcode -> {target_format} failed: {completed.stderr.decode('utf-8', errors='ignore')}"
            )
        return dst.read_bytes()


class TestAudioPreprocessor(unittest.TestCase):
    """Kiểm thử Nhóm A: nhận diện định dạng thực tế, chuẩn hóa 16kHz mono và xử lý lỗi."""

    def test_detect_audio_format_and_reject_spoofed_content(self) -> None:
        """Kiểm tra nhận diện WAV/WebM/MP3/M4A qua magic bytes và chặn tệp giả mạo MIME."""
        wav_data = build_sine_wav_bytes(duration_sec=0.3)
        self.assertEqual(detect_audio_format(wav_data), "wav")
        self.assertEqual(detect_audio_format(b"\x1a\x45\xdf\xa3" + b"\x00" * 20), "webm")
        self.assertEqual(detect_audio_format(b"ID3" + b"\x00" * 20), "mp3")
        self.assertEqual(detect_audio_format(b"\xff\xfb\x90\x00" + b"\x00" * 20), "mp3")
        self.assertEqual(detect_audio_format(b"\x00\x00\x00\x20ftypM4A " + b"\x00" * 20), "m4a")

        # Tệp văn bản/PNG đổi đuôi thành .wav vẫn phải bị từ chối
        with self.assertRaises(AppException) as ctx:
            detect_audio_format(b"This is plain text pretending to be wav audio")
        self.assertEqual(ctx.exception.error_code, "UNSUPPORTED_AUDIO_FORMAT")
        self.assertEqual(ctx.exception.status_code, 422)

    def test_preprocess_wav_webm_mp3_m4a_and_temp_cleanup(self) -> None:
        """Kiểm tra chuẩn hóa 4 định dạng thực tế (WAV, WebM/Opus, MP3, M4A) về 16kHz mono và dọn tệp tạm."""
        stereo_44k_wav = build_sine_wav_bytes(duration_sec=0.8, sample_rate=44100, channels=2)
        samples_by_format = {
            "wav": stereo_44k_wav,
            "webm": transcode_wav_to_format(stereo_44k_wav, "webm"),
            "mp3": transcode_wav_to_format(stereo_44k_wav, "mp3"),
            "m4a": transcode_wav_to_format(stereo_44k_wav, "m4a"),
        }

        temp_root = Path(tempfile.gettempdir())
        before_temp = set(temp_root.glob("smart_interview_audio_*"))

        for fmt, raw_bytes in samples_by_format.items():
            result = preprocess_audio_bytes(raw_bytes, filename=f"sample.{fmt}")
            self.assertEqual(result.original_format, fmt)
            self.assertEqual(result.sample_rate, 16000)
            self.assertEqual(result.waveform.ndim, 1)
            self.assertEqual(result.waveform.dtype, np.float32)
            self.assertGreater(result.duration_sec, 0.5)
            self.assertLess(result.duration_sec, 1.3)
            self.assertFalse(result.is_silent)

        after_temp = set(temp_root.glob("smart_interview_audio_*"))
        self.assertEqual(after_temp - before_temp, set())

    def test_preprocess_error_cases(self) -> None:
        """Kiểm tra xử lý tệp rỗng, quá lớn, quá ngắn, quá dài và tệp hỏng."""
        # Tệp rỗng
        with self.assertRaises(AppException) as ctx:
            preprocess_audio_bytes(b"", filename="empty.wav")
        self.assertEqual(ctx.exception.error_code, "AUDIO_EMPTY_FILE")
        self.assertEqual(ctx.exception.status_code, 422)

        # Tệp vượt dung lượng
        wav_data = build_sine_wav_bytes(duration_sec=0.5)
        with self.assertRaises(AppException) as ctx:
            preprocess_audio_bytes(wav_data, max_file_size_bytes=100)
        self.assertEqual(ctx.exception.error_code, "AUDIO_FILE_TOO_LARGE")
        self.assertEqual(ctx.exception.status_code, 413)

        # Tệp vượt thời lượng
        with self.assertRaises(AppException) as ctx:
            preprocess_audio_bytes(wav_data, max_duration_sec=0.2)
        self.assertEqual(ctx.exception.error_code, "AUDIO_TOO_LONG")
        self.assertEqual(ctx.exception.status_code, 422)

        # Tệp quá ngắn
        short_wav = build_sine_wav_bytes(duration_sec=0.05)
        with self.assertRaises(AppException) as ctx:
            preprocess_audio_bytes(short_wav, min_duration_sec=0.1)
        self.assertEqual(ctx.exception.error_code, "AUDIO_TOO_SHORT")
        self.assertEqual(ctx.exception.status_code, 422)

        # Tệp WebM giả/hỏng (đúng magic bytes nhưng dữ liệu rác)
        corrupt_webm = b"\x1a\x45\xdf\xa3" + b"\xde\xad\xbe\xef" * 32
        with self.assertRaises(AppException) as ctx:
            preprocess_audio_bytes(corrupt_webm, filename="corrupt.webm")
        self.assertEqual(ctx.exception.error_code, "AUDIO_DECODE_ERROR")
        self.assertEqual(ctx.exception.status_code, 422)


class TestASRAdapter(unittest.TestCase):
    """Kiểm thử Nhóm B: cấu hình ASR_DEVICE độc lập, xử lý im lặng, OOM và giữ transcript gốc."""

    def test_resolve_asr_device_independent_and_validation(self) -> None:
        """Kiểm tra `resolve_asr_device` chấp nhận cpu/auto và chặn cấu hình sai."""
        self.assertEqual(resolve_asr_device("cpu"), "cpu")
        self.assertIn(resolve_asr_device("auto"), ("cpu", "cuda"))
        with self.assertRaises(AppException) as ctx:
            resolve_asr_device("tpu:0")
        self.assertEqual(ctx.exception.error_code, "INVALID_ASR_DEVICE")

    def test_phowhisper_adapter_skips_silence_and_handles_mock_inference(self) -> None:
        """Kiểm tra PhoWhisperAdapter bỏ qua âm thanh im lặng và tách transcript gốc với bản chuẩn hóa."""
        adapter = PhoWhisperAdapter(model_name="vinai/PhoWhisper-small", device="cpu", use_fp16=True)

        # 1. Im lặng hoàn toàn -> trả rỗng kèm cảnh báo, không nạp model
        silent = np.zeros(16000, dtype=np.float32)
        silent_res = adapter.transcribe(silent, 16000)
        self.assertEqual(silent_res.transcript, "")
        self.assertEqual(silent_res.normalized_transcript, "")
        self.assertTrue(len(silent_res.warnings) > 0)

        # 2. Mock pipeline suy luận trả raw text có khoảng trắng thừa + segments
        speech = np.sin(np.linspace(0, 100, 16000, dtype=np.float32)) * 0.3
        mock_output = {
            "text": "  Ờm   em dùng   Spring Boot  và MySQL. ",
            "chunks": [
                {"text": "Ờm em dùng Spring Boot", "timestamp": (0.0, 1.2)},
                {"text": "và MySQL.", "timestamp": (1.2, 2.0)},
            ],
        }
        with (
            patch.object(adapter, "_ensure_loaded", return_value=(object(), "cpu", False)),
            patch.object(adapter, "_run_pipeline", return_value=mock_output),
        ):
            res = adapter.transcribe(speech, 16000)

        self.assertEqual(res.transcript, "Ờm   em dùng   Spring Boot  và MySQL.")
        self.assertEqual(res.normalized_transcript, "Ờm em dùng Spring Boot và MySQL.")
        self.assertEqual(len(res.segments), 2)
        self.assertEqual(res.segments[0].start_sec, 0.0)
        self.assertEqual(res.segments[1].end_sec, 2.0)

    def test_phowhisper_adapter_handles_cuda_oom(self) -> None:
        """Kiểm tra PhoWhisperAdapter bắt lỗi CUDA OOM và trả mã lỗi `ASR_CUDA_OOM` (503)."""
        adapter = PhoWhisperAdapter(model_name="vinai/PhoWhisper-small", device="cuda", use_fp16=True)
        speech = np.sin(np.linspace(0, 100, 16000, dtype=np.float32)) * 0.3

        with (
            patch.object(adapter, "_ensure_loaded", return_value=(object(), "cuda", True)),
            patch.object(adapter, "_run_pipeline", side_effect=RuntimeError("CUDA out of memory")),
        ):
            with self.assertRaises(AppException) as ctx:
                adapter.transcribe(speech, 16000)
        self.assertEqual(ctx.exception.error_code, "ASR_CUDA_OOM")
        self.assertEqual(ctx.exception.status_code, 503)

    def test_hallucination_cleanup_and_segment_end_sec_fill_and_initial_prompt(self) -> None:
        """Kiểm tra làm sạch chuỗi lặp rác trong `normalized_transcript`, vá `end_sec=None`, trim silence và truyền `initial_prompt`."""
        cleaned, detected = clean_hallucination_artifacts(
            "Index trong MySQL giúp SELECT nhanh hơn ....... the. the. the n."
        )
        self.assertTrue(detected)
        self.assertEqual(cleaned, "Index trong MySQL giúp SELECT nhanh hơn")

        # Kiểm tra trim_waveform_for_asr cắt khoảng lặng đầu/cuối
        sr = 16000
        silence_lead = np.zeros(int(sr * 1.0), dtype=np.float32)
        t = np.linspace(0.0, 1.0, sr, endpoint=False, dtype=np.float32)
        tone = (0.35 * np.sin(2.0 * np.pi * 220.0 * t)).astype(np.float32)
        silence_tail = np.zeros(int(sr * 1.5), dtype=np.float32)
        padded = np.concatenate([silence_lead, tone, silence_tail])
        trimmed, start_sec, end_sec = trim_waveform_for_asr(padded, sr, pad_sec=0.2)
        self.assertLess(len(trimmed), len(padded))
        self.assertGreater(start_sec, 0.5)
        self.assertLess(end_sec, 2.6)
        self.assertEqual(compute_max_new_tokens(18.0), 216)

        # Kiểm tra PhoWhisperAdapter giữ transcript gốc, làm sạch normalized_transcript, gắn warning và vá end_sec=None
        adapter = PhoWhisperAdapter(model_name="vinai/PhoWhisper-small", device="cpu", use_fp16=False)
        captured_kwargs: dict = {}

        def _fake_pipe(audio_input, **kwargs):
            captured_kwargs.update(kwargs)
            return {
                "text": "Index trong MySQL ....... the. the. the n.",
                "chunks": [{"text": "Index trong MySQL", "timestamp": (0.0, None)}],
            }

        class _FakeProcessor:
            def get_prompt_ids(self, text: str, return_tensors: str = "pt"):
                return f"PROMPT_IDS:{text}"

        adapter._processor = _FakeProcessor()
        with patch.object(adapter, "_ensure_loaded", return_value=(_fake_pipe, "cpu", False)):
            res = adapter.transcribe(padded, sr, language="vi", initial_prompt="Index, MySQL, SELECT, INSERT")

        self.assertEqual(res.transcript, "Index trong MySQL ....... the. the. the n.")
        self.assertEqual(res.normalized_transcript, "Index trong MySQL")
        self.assertTrue(any("hallucination" in w.lower() or "lặp" in w.lower() for w in res.warnings))
        self.assertEqual(len(res.segments), 1)
        self.assertIsNotNone(res.segments[0].end_sec)
        self.assertGreater(res.segments[0].end_sec or 0.0, res.segments[0].start_sec or 0.0)
        self.assertTrue(captured_kwargs.get("return_timestamps"))
        gen_kwargs = captured_kwargs.get("generate_kwargs", {})
        self.assertEqual(gen_kwargs.get("no_repeat_ngram_size"), 3)
        self.assertAlmostEqual(gen_kwargs.get("repetition_penalty"), 1.15)
        self.assertEqual(gen_kwargs.get("prompt_ids"), "PROMPT_IDS:Index, MySQL, SELECT, INSERT")


class TestVadFeaturesAndFillers(unittest.TestCase):
    """Kiểm thử Nhóm C & D: VAD, F0, RMS, Speaking Rate và từ đệm tiếng Việt."""

    def test_vad_detects_segments_pauses_and_silence(self) -> None:
        """Kiểm tra VAD phát hiện 2 đoạn nói + 1 khoảng nghỉ dài, và xử lý âm thanh im lặng."""
        waveform = build_two_segment_speech_waveform(16000)
        vad_res = detect_speech_segments(waveform, 16000, long_pause_sec=1.0)
        self.assertEqual(len(vad_res.segments), 2)
        self.assertEqual(vad_res.pause_count, 1)
        self.assertEqual(vad_res.long_pause_count, 1)
        self.assertGreater(vad_res.speech_duration_sec, 1.0)
        self.assertIsNotNone(vad_res.silence_ratio)
        self.assertGreater(vad_res.silence_ratio or 0.0, 0.3)

        # Âm thanh im lặng hoàn toàn
        silent = np.zeros(16000, dtype=np.float32)
        silent_vad = detect_speech_segments(silent, 16000)
        self.assertEqual(silent_vad.segments, [])
        self.assertEqual(silent_vad.speech_duration_sec, 0.0)
        self.assertEqual(silent_vad.silence_ratio, 1.0)
        self.assertTrue(len(silent_vad.warnings) > 0)

    def test_pitch_and_energy_distinguish_null_vs_zero(self) -> None:
        """Kiểm tra F0 và RMS trả `None` khi không xác định (không gán 0 giả) và đo đúng trên sóng 220Hz."""
        # Sóng sin 220Hz có thanh điệu
        t = np.linspace(0.0, 1.0, 16000, endpoint=False, dtype=np.float32)
        sine = (0.4 * np.sin(2.0 * np.pi * 220.0 * t)).astype(np.float32)
        pitch, _ = extract_pitch_features(sine, 16000)
        energy, _ = extract_energy_features(sine, 16000)

        self.assertIsNotNone(pitch.mean_hz)
        self.assertAlmostEqual(pitch.mean_hz or 0.0, 220.0, delta=15.0)
        self.assertGreater(pitch.voiced_ratio or 0.0, 0.5)
        self.assertGreater(energy.mean_rms or 0.0, 0.1)
        self.assertIsNotNone(energy.mean_db)

        # Im lặng hoàn toàn -> F0 mean/std/min/max là None, voiced_ratio là 0.0; mean_db là None
        silent = np.zeros(16000, dtype=np.float32)
        silent_pitch, pitch_warns = extract_pitch_features(silent, 16000)
        silent_energy, energy_warns = extract_energy_features(silent, 16000)

        self.assertIsNone(silent_pitch.mean_hz)
        self.assertIsNone(silent_pitch.std_hz)
        self.assertEqual(silent_pitch.voiced_ratio, 0.0)
        self.assertTrue(len(pitch_warns) > 0)

        self.assertEqual(silent_energy.mean_rms, 0.0)
        self.assertIsNone(silent_energy.mean_db)
        self.assertIsNone(silent_energy.dynamic_range_db)
        self.assertTrue(len(energy_warns) > 0)

    def test_speaking_rate_wpm_calculation_and_null_cases(self) -> None:
        """Kiểm tra công thức WPM theo `speech_duration_sec` và phân biệt `None` vs `0.0`."""
        wpm, words, basis, warns = compute_speaking_rate_wpm("em dùng java spring boot và mysql", 3.0)
        self.assertEqual(words, 7)
        self.assertEqual(basis, "speech_duration")
        self.assertAlmostEqual(wpm or 0.0, 140.0, places=1)
        self.assertEqual(warns, [])

        # Không có transcript -> None
        wpm_none, words_none, _, warns_none = compute_speaking_rate_wpm(None, 3.0)
        self.assertIsNone(wpm_none)
        self.assertIsNone(words_none)
        self.assertTrue(len(warns_none) > 0)

        # Không có tiếng nói -> None
        wpm_zero_speech, _, _, _ = compute_speaking_rate_wpm("xin chào", 0.0)
        self.assertIsNone(wpm_zero_speech)

        # Có tiếng nói nhưng transcript rỗng -> 0.0
        wpm_empty_text, words_empty, _, _ = compute_speaking_rate_wpm("", 2.0)
        self.assertEqual(wpm_empty_text, 0.0)
        self.assertEqual(words_empty, 0)

    def test_filler_words_vietnamese_context_and_preserve_transcript(self) -> None:
        """Kiểm tra phát hiện từ đệm tiếng Việt, ngữ cảnh 'thì'/'dạ' và không sửa transcript gốc."""
        # Ngữ cảnh bình thường: KHÔNG đếm 'thì' trong 'Nếu ... thì ...' và 'dạ' trong 'Dạ em...'
        clean_text = "Dạ em nghĩ nếu hệ thống quá tải thì ta nên dùng Redis cache và hàng đợi."
        clean_res = detect_filler_words(clean_text)
        self.assertEqual(clean_res.total_count, 0)
        self.assertEqual(clean_res.filler_ratio, 0.0)

        # Ngữ cảnh có từ đệm rõ ràng + từ đệm ngữ cảnh + custom filler + gắn timestamp segment
        filler_text = "Ờm, nói chung là dạ ờ thì thì em dùng kiểu như Docker để triển khai."
        original_copy = str(filler_text)
        segments = [
            ASRSegment(text="Ờm, nói chung là dạ ờ thì thì", start_sec=0.0, end_sec=2.1),
            ASRSegment(text="em dùng kiểu như Docker để triển khai.", start_sec=2.1, end_sec=4.5),
        ]
        res = detect_filler_words(
            filler_text,
            custom_fillers=["triển khai"],
            segments=segments,
        )
        # Không làm thay đổi chuỗi gốc
        self.assertEqual(filler_text, original_copy)
        self.assertGreaterEqual(res.total_count, 6)
        self.assertIn("ờm", res.counts_by_word)
        self.assertIn("nói chung là", res.counts_by_word)
        self.assertIn("kiểu như", res.counts_by_word)
        self.assertIn("thì", res.counts_by_word)
        self.assertIn("dạ", res.counts_by_word)
        self.assertIn("triển khai", res.counts_by_word)
        self.assertIsNotNone(res.filler_ratio)
        self.assertTrue(any(occ.segment_start_sec == 0.0 for occ in res.occurrences))
        self.assertTrue(any(occ.segment_start_sec == 2.1 for occ in res.occurrences))


if __name__ == "__main__":
    unittest.main()
