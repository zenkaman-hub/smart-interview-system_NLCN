"""Tiền xử lý và kiểm tra tính hợp lệ tệp âm thanh đầu vào (Tuần 6 — Nhóm A).

Chức năng chính:
- Kiểm tra tệp âm thanh thực tế qua chữ ký byte (magic bytes) — tuyệt đối không tin MIME type từ client.
- Hỗ trợ các định dạng thực tế: WebM/Opus (ưu tiên ghi âm trình duyệt), WAV, MP3, M4A.
- Kiểm tra giới hạn dung lượng và thời lượng cấu hình qua `Settings`.
- Giải mã và chuẩn hóa về mono 16kHz `float32` bằng `soundfile` / `FFmpeg` (tự động xóa tệp tạm sau xử lý).
"""

from __future__ import annotations

import io
import logging
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from app.core.exceptions import AppException

logger = logging.getLogger("app.pipelines.audio_analysis.preprocessor")

SUPPORTED_AUDIO_FORMATS = ("webm", "wav", "mp3", "m4a")
_M4A_FTYP_BRANDS = {b"M4A ", b"M4B ", b"mp42", b"isom", b"mp41", b"qt  ", b"iso2", b"M4V "}
_SILENCE_PEAK_THRESHOLD = 1e-6


@dataclass
class PreprocessedAudio:
    """Kết quả chuẩn hóa tín hiệu âm thanh sẵn sàng cho ASR, VAD và Librosa."""

    waveform: np.ndarray
    sample_rate: int
    duration_sec: float
    original_format: str
    original_sample_rate: int | None
    original_channels: int | None
    file_size_bytes: int
    filename: str
    is_silent: bool = False
    warnings: list[str] = field(default_factory=list)


def detect_audio_format(data: bytes) -> str:
    """Nhận diện định dạng tệp âm thanh thực tế dựa trên magic bytes (không tin MIME/đuôi tệp)."""
    if len(data) < 12:
        raise AppException(
            error_code="UNSUPPORTED_AUDIO_FORMAT",
            message="Tệp âm thanh quá nhỏ hoặc không khớp định dạng hỗ trợ (WebM, WAV, MP3, M4A).",
            status_code=422,
        )

    # WAV (RIFF....WAVE)
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"

    # WebM / Matroska (EBML header: 1A 45 DF A3)
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"

    # M4A / MP4 ISO Base Media File Format (byte 4..8 == 'ftyp')
    if data[4:8] == b"ftyp":
        major_brand = data[8:12]
        if major_brand in _M4A_FTYP_BRANDS or b"M4A" in data[8:32] or b"mp4" in data[8:32].lower():
            return "m4a"

    # MP3 có thẻ ID3 ở đầu tệp
    if data[:3] == b"ID3":
        return "mp3"

    # MP3 không có thẻ ID3: kiểm tra MPEG frame sync (11 bit đầu bằng 1, loại trừ byte 0xFF 0xFF)
    if data[0] == 0xFF and (data[1] & 0xE0) == 0xE0 and data[1] != 0xFF:
        mpeg_version = (data[1] >> 3) & 0x03
        layer = (data[1] >> 1) & 0x03
        # MPEG version != reserved (01) và layer != reserved (00)
        if mpeg_version != 1 and layer != 0:
            return "mp3"

    raise AppException(
        error_code="UNSUPPORTED_AUDIO_FORMAT",
        message="Định dạng tệp âm thanh không được hỗ trợ. Chỉ chấp nhận WebM/Opus, WAV, MP3 hoặc M4A hợp lệ.",
        status_code=422,
    )


def resolve_ffmpeg_binary(configured_path: str = "") -> str:
    """Xác định đường dẫn thực thi FFmpeg: ưu tiên cấu hình, sau đó PATH, cuối cùng imageio-ffmpeg."""
    if configured_path:
        candidate = Path(configured_path)
        if candidate.is_file():
            return str(candidate)
        found = shutil.which(configured_path)
        if found:
            return found

    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    try:
        import imageio_ffmpeg  # type: ignore[import-not-found]

        bundled = imageio_ffmpeg.get_ffmpeg_exe()
        if bundled and Path(bundled).is_file():
            return bundled
    except Exception as exc:  # pragma: no cover - chỉ xảy ra khi thiếu cả hệ thống lẫn package
        logger.warning("Không thể lấy FFmpeg từ imageio-ffmpeg: %s", exc)

    raise AppException(
        error_code="FFMPEG_NOT_AVAILABLE",
        message="Không tìm thấy FFmpeg để giải mã tệp âm thanh. Vui lòng cài FFmpeg hoặc gói imageio-ffmpeg.",
        status_code=500,
    )


def _decode_wav_in_memory(data: bytes) -> tuple[np.ndarray, int, int]:
    """Giải mã trực tiếp tệp WAV trong RAM bằng soundfile, trả về (waveform_mono, sample_rate, channels)."""
    import soundfile as sf  # type: ignore[import-not-found]

    with sf.SoundFile(io.BytesIO(data)) as audio_file:
        original_sr = int(audio_file.samplerate)
        original_channels = int(audio_file.channels)
        frames = audio_file.read(dtype="float32", always_2d=True)

    if frames.size == 0:
        raise ValueError("Tệp WAV không chứa mẫu âm thanh nào.")

    # Trộn các kênh về mono bằng trung bình cộng để giữ nguyên nội dung âm thanh
    mono = frames.mean(axis=1, dtype=np.float32) if original_channels > 1 else frames[:, 0]
    return np.ascontiguousarray(mono, dtype=np.float32), original_sr, original_channels


def _decode_with_ffmpeg(
    data: bytes,
    audio_format: str,
    target_sample_rate: int,
    ffmpeg_binary: str,
    timeout_seconds: int = 60,
) -> tuple[np.ndarray, int | None, int | None]:
    """Giải mã tệp WebM/MP3/M4A/WAV sang WAV 16kHz mono bằng FFmpeg trong thư mục tạm tự xóa."""
    import soundfile as sf  # type: ignore[import-not-found]

    with tempfile.TemporaryDirectory(prefix="smart_interview_audio_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        input_path = tmp_path / f"input.{audio_format}"
        output_path = tmp_path / "normalized.wav"

        input_path.write_bytes(data)

        cmd = [
            ffmpeg_binary,
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(input_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            str(target_sample_rate),
            "-acodec",
            "pcm_s16le",
            str(output_path),
        ]

        try:
            completed = subprocess.run(
                cmd,
                capture_output=True,
                timeout=timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise AppException(
                error_code="AUDIO_DECODE_TIMEOUT",
                message="Quá thời gian giải mã tệp âm thanh bằng FFmpeg.",
                status_code=422,
            ) from exc
        except OSError as exc:
            raise AppException(
                error_code="FFMPEG_EXECUTION_ERROR",
                message="Không thể khởi chạy tiến trình FFmpeg để giải mã âm thanh.",
                status_code=500,
            ) from exc

        if completed.returncode != 0 or not output_path.is_file():
            stderr_preview = completed.stderr.decode("utf-8", errors="ignore").strip()[:200]
            logger.warning("FFmpeg decode failed (fmt=%s): %s", audio_format, stderr_preview)
            raise AppException(
                error_code="AUDIO_DECODE_ERROR",
                message="Không thể giải mã tệp âm thanh. Tệp có thể bị hỏng hoặc không hợp lệ.",
                status_code=422,
            )

        try:
            frames, out_sr = sf.read(str(output_path), dtype="float32", always_2d=False)
        except Exception as exc:
            raise AppException(
                error_code="AUDIO_DECODE_ERROR",
                message="Không thể đọc dữ liệu âm thanh sau khi chuẩn hóa.",
                status_code=422,
            ) from exc

        waveform = np.asarray(frames, dtype=np.float32)
        if waveform.ndim > 1:
            waveform = waveform.mean(axis=1, dtype=np.float32)

        return np.ascontiguousarray(waveform, dtype=np.float32), None, None


def _resample_if_needed(waveform: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    """Chuyển tần số lấy mẫu sang `target_sr` bằng librosa khi khác tần số mục tiêu."""
    if orig_sr == target_sr:
        return waveform

    import librosa  # type: ignore[import-not-found]

    resampled = librosa.resample(waveform, orig_sr=orig_sr, target_sr=target_sr)
    return np.ascontiguousarray(resampled, dtype=np.float32)


def preprocess_audio_bytes(
    data: bytes,
    *,
    filename: str = "uploaded_audio",
    max_file_size_bytes: int = 25 * 1024 * 1024,
    max_duration_sec: float = 300.0,
    min_duration_sec: float = 0.1,
    target_sample_rate: int = 16000,
    ffmpeg_binary: str = "",
) -> PreprocessedAudio:
    """Kiểm tra, giải mã và chuẩn hóa bytes âm thanh về 16kHz mono float32; tự xóa mọi tệp tạm."""
    if not data:
        raise AppException(
            error_code="AUDIO_EMPTY_FILE",
            message="Tệp âm thanh rỗng (0 byte).",
            status_code=422,
        )

    file_size_bytes = len(data)
    if file_size_bytes > max_file_size_bytes:
        max_mb = max_file_size_bytes / (1024 * 1024)
        raise AppException(
            error_code="AUDIO_FILE_TOO_LARGE",
            message=f"Dung lượng tệp âm thanh vượt giới hạn cho phép ({max_mb:.1f} MB).",
            status_code=413,
        )

    detected_format = detect_audio_format(data)
    warnings: list[str] = []

    original_sr: int | None = None
    original_channels: int | None = None
    decoded_sr = target_sample_rate

    if detected_format == "wav":
        try:
            waveform, original_sr, original_channels = _decode_wav_in_memory(data)
            decoded_sr = original_sr
        except Exception as wav_exc:
            logger.info(
                "Đọc WAV trực tiếp bằng soundfile thất bại (%s); thử giải mã dự phòng bằng FFmpeg.",
                wav_exc,
            )
            resolved_ffmpeg = resolve_ffmpeg_binary(ffmpeg_binary)
            waveform, original_sr, original_channels = _decode_with_ffmpeg(
                data=data,
                audio_format=detected_format,
                target_sample_rate=target_sample_rate,
                ffmpeg_binary=resolved_ffmpeg,
            )
            decoded_sr = target_sample_rate
    else:
        resolved_ffmpeg = resolve_ffmpeg_binary(ffmpeg_binary)
        waveform, original_sr, original_channels = _decode_with_ffmpeg(
            data=data,
            audio_format=detected_format,
            target_sample_rate=target_sample_rate,
            ffmpeg_binary=resolved_ffmpeg,
        )
        decoded_sr = target_sample_rate

    if waveform.size == 0:
        raise AppException(
            error_code="AUDIO_DECODE_ERROR",
            message="Tệp âm thanh không chứa dữ liệu mẫu hợp lệ sau khi giải mã.",
            status_code=422,
        )

    if not np.all(np.isfinite(waveform)):
        waveform = np.nan_to_num(waveform, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)
        warnings.append("Tín hiệu âm thanh chứa giá trị không hữu hạn (NaN/Inf) và đã được làm sạch.")

    waveform = _resample_if_needed(waveform, decoded_sr, target_sample_rate)
    waveform = np.clip(waveform, -1.0, 1.0).astype(np.float32, copy=False)

    duration_sec = float(len(waveform)) / float(target_sample_rate)
    if duration_sec < min_duration_sec:
        raise AppException(
            error_code="AUDIO_TOO_SHORT",
            message=(
                f"Thời lượng âm thanh ({duration_sec:.2f}s) ngắn hơn mức tối thiểu "
                f"({min_duration_sec:.2f}s)."
            ),
            status_code=422,
        )

    if duration_sec > max_duration_sec:
        raise AppException(
            error_code="AUDIO_TOO_LONG",
            message=(
                f"Thời lượng âm thanh ({duration_sec:.2f}s) vượt giới hạn tối đa "
                f"({max_duration_sec:.0f}s)."
            ),
            status_code=422,
        )

    peak_amplitude = float(np.max(np.abs(waveform))) if waveform.size > 0 else 0.0
    is_silent = peak_amplitude < _SILENCE_PEAK_THRESHOLD
    if is_silent:
        warnings.append("Âm thanh gần như im lặng hoàn toàn (biên độ đỉnh xấp xỉ 0).")

    return PreprocessedAudio(
        waveform=waveform,
        sample_rate=target_sample_rate,
        duration_sec=round(duration_sec, 4),
        original_format=detected_format,
        original_sample_rate=original_sr,
        original_channels=original_channels,
        file_size_bytes=file_size_bytes,
        filename=filename,
        is_silent=is_silent,
        warnings=warnings,
    )
