"""Integration test cho 3 endpoint Speech & Audio Analysis (Tuần 6 — Nhóm F).

Chức năng chính:
- Kiểm thử end-to-end qua FastAPI `TestClient` với `BaseASRAdapter` mock (chạy nhanh, không tải model thật):
  1. Xác thực `X-Internal-Api-Key` (thiếu key -> 401 trên cả 3 endpoint).
  2. `POST /api/v1/speech/transcribe`: WAV & WebM hợp lệ (200 OK), file rỗng/sai định dạng (422).
  3. `POST /api/v1/audio/analyze`: có và không có `transcript` (phân biệt `None` vs `0`),
     đảm bảo tuyệt đối không có `personality_label` (`DEC-003`).
  4. `POST /api/v1/audio/process`: pipeline gộp 1 lần upload cho audio có tiếng nói & audio im lặng.
  5. OpenAPI/Swagger (`/openapi.json`) công bố đủ 3 endpoint chuẩn theo `ARCHITECTURE_CONTRACTS.md`.
"""

from __future__ import annotations

import unittest
from pathlib import Path
import tempfile

import numpy as np
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app
from app.pipelines.asr.base import ASRResult, ASRSegment, BaseASRAdapter, normalize_transcript
from app.services.audio_service import get_asr_adapter
from tests.test_audio_pipeline import (
    build_silence_wav_bytes,
    build_sine_wav_bytes,
    transcode_wav_to_format,
)


class _MockASRAdapter(BaseASRAdapter):
    """Adapter ASR giả lập trả transcript tiếng Việt có từ đệm và segments cho test API."""

    def __init__(self, transcript: str = "Ờm em dùng Spring Boot và MySQL để thiết kế REST API.") -> None:
        """Khởi tạo adapter giả lập với chuỗi transcript mặc định."""
        self._transcript = transcript
        self.calls: int = 0
        self.last_initial_prompt: str | None = None

    @property
    def model_name(self) -> str:
        """Trả tên mô hình mock để kiểm chứng `PipelineMeta`."""
        return "mock/vinai/PhoWhisper-small"

    def transcribe(
        self,
        waveform: np.ndarray,
        sample_rate: int = 16000,
        *,
        language: str | None = None,
        initial_prompt: str | None = None,
    ) -> ASRResult:
        """Trả transcript giả lập hoặc chuỗi rỗng nếu tín hiệu im lặng hoàn toàn."""
        self.calls += 1
        self.last_initial_prompt = initial_prompt
        active_lang = language or "vi"
        if waveform.size == 0 or float(np.max(np.abs(waveform))) < 1e-6:
            return ASRResult(
                transcript="",
                normalized_transcript="",
                segments=[],
                language=active_lang,
                model_version=self.model_name,
                device="cpu",
                fp16_used=False,
                warnings=["Âm thanh im lặng hoặc rỗng; bỏ qua bước suy luận ASR."],
            )
        return ASRResult(
            transcript=self._transcript,
            normalized_transcript=normalize_transcript(self._transcript),
            segments=[
                ASRSegment(text="Ờm em dùng Spring Boot", start_sec=0.0, end_sec=0.6),
                ASRSegment(text="và MySQL để thiết kế REST API.", start_sec=0.6, end_sec=1.2),
            ],
            language=active_lang,
            model_version=self.model_name,
            device="cpu",
            fp16_used=False,
            warnings=[],
        )


class TestAudioEndpoints(unittest.TestCase):
    """Kiểm thử tích hợp 3 endpoint `/api/v1/speech/transcribe`, `/audio/analyze`, `/audio/process`."""

    def setUp(self) -> None:
        """Khởi tạo FastAPI test app với API key bảo vệ và mock ASR adapter."""
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.settings = Settings(
            app_env="testing",
            internal_api_key="test-internal-key",
            embedding_cache_dir=str(Path(self._tmp_dir.name) / "embeddings"),
            audio_max_file_size_mb=5,
            audio_max_duration_sec=60.0,
        )
        self.mock_asr = _MockASRAdapter()
        self.app = create_app(settings=self.settings)
        self.app.dependency_overrides[get_settings] = lambda: self.settings
        self.app.dependency_overrides[get_asr_adapter] = lambda: self.mock_asr
        self.headers = {
            "X-Internal-Api-Key": "test-internal-key",
            "X-Correlation-Id": "corr-audio-001",
        }
        self.wav_bytes = build_sine_wav_bytes(duration_sec=1.2, freq_hz=220.0)
        self.webm_bytes = transcode_wav_to_format(self.wav_bytes, "webm")

    def tearDown(self) -> None:
        """Dọn dẹp thư mục tạm sau mỗi test case."""
        self._tmp_dir.cleanup()

    def test_audio_endpoints_require_internal_api_key(self) -> None:
        """Kiểm tra cả 3 endpoint đều chặn HTTP 401 khi thiếu `X-Internal-Api-Key`."""
        with TestClient(self.app) as client:
            for path in (
                "/api/v1/speech/transcribe",
                "/api/v1/audio/analyze",
                "/api/v1/audio/process",
            ):
                resp = client.post(
                    path,
                    files={"file": ("sample.wav", self.wav_bytes, "audio/wav")},
                )
                self.assertEqual(resp.status_code, 401, msg=f"Endpoint {path} phải yêu cầu API key")

    def test_speech_transcribe_endpoint_wav_webm_and_errors(self) -> None:
        """Kiểm tra `POST /api/v1/speech/transcribe` với WAV, WebM và các trường hợp lỗi 422."""
        with TestClient(self.app) as client:
            # 1. WAV hợp lệ
            resp_wav = client.post(
                "/api/v1/speech/transcribe",
                headers=self.headers,
                files={"file": ("answer.wav", self.wav_bytes, "application/octet-stream")},
            )
            self.assertEqual(resp_wav.status_code, 200)
            body = resp_wav.json()
            self.assertTrue(body["success"])
            self.assertEqual(body["correlation_id"], "corr-audio-001")
            data = body["data"]
            self.assertEqual(data["transcript"], self.mock_asr._transcript)
            self.assertEqual(data["audio_metadata"]["original_format"], "wav")
            self.assertEqual(len(data["segments"]), 2)
            self.assertEqual(data["meta"]["model_version"], "mock/vinai/PhoWhisper-small")

            # 2. WebM/Opus hợp lệ (kể cả khi client gửi sai MIME type)
            resp_webm = client.post(
                "/api/v1/speech/transcribe",
                headers=self.headers,
                files={"file": ("recording.webm", self.webm_bytes, "text/plain")},
            )
            self.assertEqual(resp_webm.status_code, 200)
            self.assertEqual(resp_webm.json()["data"]["audio_metadata"]["original_format"], "webm")

            # 3. File rỗng -> 422 AUDIO_EMPTY_FILE
            resp_empty = client.post(
                "/api/v1/speech/transcribe",
                headers=self.headers,
                files={"file": ("empty.wav", b"", "audio/wav")},
            )
            self.assertEqual(resp_empty.status_code, 422)
            self.assertEqual(resp_empty.json()["error_code"], "AUDIO_EMPTY_FILE")

            # 4. File sai định dạng giả mạo đuôi .wav -> 422 UNSUPPORTED_AUDIO_FORMAT
            resp_bad = client.post(
                "/api/v1/speech/transcribe",
                headers=self.headers,
                files={"file": ("fake.wav", b"not real wav bytes at all", "audio/wav")},
            )
            self.assertEqual(resp_bad.status_code, 422)
            self.assertEqual(resp_bad.json()["error_code"], "UNSUPPORTED_AUDIO_FORMAT")

    def test_audio_analyze_endpoint_with_and_without_transcript(self) -> None:
        """Kiểm tra `POST /api/v1/audio/analyze` tách biệt `None` vs `0` và tuân thủ `DEC-003`."""
        with TestClient(self.app) as client:
            # 1. Không truyền transcript -> speaking_rate_wpm & filler_words là None
            resp_no_tx = client.post(
                "/api/v1/audio/analyze",
                headers=self.headers,
                files={"file": ("answer.wav", self.wav_bytes, "audio/wav")},
            )
            self.assertEqual(resp_no_tx.status_code, 200)
            data_no_tx = resp_no_tx.json()["data"]
            self.assertIsNone(data_no_tx["speaking_rate_wpm"])
            self.assertIsNone(data_no_tx["filler_words"])
            self.assertGreater(data_no_tx["speech_duration_sec"], 0.5)
            self.assertIsNotNone(data_no_tx["pitch_features"]["mean_hz"])
            self.assertNotIn("personality_label", data_no_tx)

            # 2. Truyền kèm transcript -> có WPM & filler_words
            resp_with_tx = client.post(
                "/api/v1/audio/analyze",
                headers=self.headers,
                files={"file": ("answer.wav", self.wav_bytes, "audio/wav")},
                data={"transcript": "Ờm, em dùng Java và Spring Boot để xây dựng API."},
            )
            self.assertEqual(resp_with_tx.status_code, 200)
            data_tx = resp_with_tx.json()["data"]
            self.assertGreater(data_tx["speaking_rate_wpm"], 0.0)
            self.assertEqual(data_tx["filler_words"]["total_count"], 1)
            self.assertEqual(data_tx["filler_words"]["counts_by_word"]["ờm"], 1)
            self.assertNotIn("personality_label", data_tx)

    def test_audio_process_endpoint_full_pipeline_and_silence(self) -> None:
        """Kiểm tra `POST /api/v1/audio/process` chạy trọn gói 1 lần upload và xử lý audio im lặng."""
        with TestClient(self.app) as client:
            # 1. Audio có tiếng nói (WebM)
            resp = client.post(
                "/api/v1/audio/process",
                headers=self.headers,
                files={"file": ("answer.webm", self.webm_bytes, "audio/webm")},
            )
            self.assertEqual(resp.status_code, 200)
            data = resp.json()["data"]
            self.assertEqual(data["transcript"], self.mock_asr._transcript)
            self.assertGreater(data["speech_duration_sec"], 0.5)
            self.assertGreater(data["speaking_rate_wpm"], 0.0)
            self.assertEqual(data["filler_words"]["total_count"], 1)
            self.assertEqual(data["filler_words"]["counts_by_word"]["ờm"], 1)
            self.assertIsNotNone(data["pitch_features"]["mean_hz"])
            self.assertIsNotNone(data["energy_features"]["mean_rms"])
            self.assertGreater(len(data["vad_segments"]), 0)
            self.assertNotIn("personality_label", data)

            # 2. Audio im lặng hoàn toàn -> 200 OK kèm cảnh báo, F0 & WPM là None (không gán 0)
            silent_wav = build_silence_wav_bytes(duration_sec=1.0)
            resp_sil = client.post(
                "/api/v1/audio/process",
                headers=self.headers,
                files={"file": ("silent.wav", silent_wav, "audio/wav")},
            )
            self.assertEqual(resp_sil.status_code, 200)
            sil_data = resp_sil.json()["data"]
            self.assertEqual(sil_data["transcript"], "")
            self.assertEqual(sil_data["speech_duration_sec"], 0.0)
            self.assertEqual(sil_data["silence_ratio"], 1.0)
            self.assertIsNone(sil_data["pitch_features"]["mean_hz"])
            self.assertIsNone(sil_data["speaking_rate_wpm"])
            self.assertTrue(len(sil_data["warnings"]) > 0)

    def test_speech_transcribe_and_audio_process_forward_hint_keywords(self) -> None:
        """Kiểm tra `hint_keywords` và `initial_prompt` được truyền xuống `BaseASRAdapter`."""
        with TestClient(self.app) as client:
            r1 = client.post(
                "/api/v1/speech/transcribe",
                headers=self.headers,
                params={"hint_keywords": "Index, MySQL, SELECT, INSERT"},
                files={"file": ("sample.wav", self.wav_bytes, "audio/wav")},
            )
            self.assertEqual(r1.status_code, 200)
            self.assertEqual(self.mock_asr.last_initial_prompt, "Index, MySQL, SELECT, INSERT")

            r2 = client.post(
                "/api/v1/audio/process",
                headers=self.headers,
                params={
                    "initial_prompt": "Phỏng vấn Backend",
                    "hint_keywords": "Index, MySQL",
                },
                files={"file": ("sample.wav", self.wav_bytes, "audio/wav")},
            )
            self.assertEqual(r2.status_code, 200)
            self.assertEqual(self.mock_asr.last_initial_prompt, "Phỏng vấn Backend. Index, MySQL")

    def test_openapi_exposes_three_speech_audio_endpoints(self) -> None:
        """Kiểm tra OpenAPI/Swagger đã công bố đầy đủ 3 endpoint chuẩn theo ARCHITECTURE_CONTRACTS.md."""
        with TestClient(self.app) as client:
            resp = client.get("/openapi.json")
            self.assertEqual(resp.status_code, 200)
            paths = resp.json().get("paths", {})
            self.assertIn("/api/v1/speech/transcribe", paths)
            self.assertIn("/api/v1/audio/analyze", paths)
            self.assertIn("/api/v1/audio/process", paths)


if __name__ == "__main__":
    unittest.main()
