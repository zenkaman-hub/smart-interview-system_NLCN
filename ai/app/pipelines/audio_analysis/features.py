"""Trích xuất đặc trưng âm thanh khách quan bằng Librosa (Tuần 6 — Nhóm C).

Chức năng chính:
- Trích xuất cao độ giọng nói F0 (`pitch_features`) bằng `librosa.pyin`, chỉ tính trên các frame
  có thanh điệu (`voiced`); trả `None` (không gán 0) nếu không có frame voiced hợp lệ.
- Trích xuất năng lượng RMS (`energy_features`) bằng `librosa.feature.rms` (RMS tuyến tính + dB).
- Tính tốc độ nói `speaking_rate_wpm = word_count / (speech_duration_sec / 60)` minh bạch mẫu số.
- TUYỆT ĐỐI tuân thủ `DEC-003`: không suy diễn cảm xúc, tâm lý hay tính cách từ các chỉ số này.
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass

import numpy as np

logger = logging.getLogger("app.pipelines.audio_analysis.features")

_SILENCE_PEAK_THRESHOLD = 1e-5
_RMS_EPS = 1e-8
_WORD_TOKEN_RE = re.compile(r"[^\W_]+", flags=re.UNICODE)


@dataclass
class PitchFeaturesData:
    """Thống kê cao độ giọng nói cơ bản F0 (đơn vị: Hz), chỉ tính trên các frame có thanh điệu."""

    mean_hz: float | None = None
    std_hz: float | None = None
    min_hz: float | None = None
    max_hz: float | None = None
    voiced_ratio: float | None = None
    unit: str = "Hz"


@dataclass
class EnergyFeaturesData:
    """Thống kê năng lượng tín hiệu âm thanh theo biên độ RMS và thang dB."""

    mean_rms: float | None = None
    std_rms: float | None = None
    max_rms: float | None = None
    mean_db: float | None = None
    dynamic_range_db: float | None = None
    unit: str = "RMS"


def extract_pitch_features(
    waveform: np.ndarray,
    sample_rate: int = 16000,
    *,
    fmin_hz: float = 65.0,
    fmax_hz: float = 600.0,
) -> tuple[PitchFeaturesData, list[str]]:
    """Trích xuất thống kê F0 bằng `librosa.pyin`; trả `None` cho các thống kê Hz nếu không có frame voiced."""
    warnings: list[str] = []
    if waveform.size == 0 or sample_rate <= 0:
        warnings.append("Không đủ dữ liệu âm thanh để ước lượng cao độ F0.")
        return PitchFeaturesData(), warnings

    duration_sec = float(len(waveform)) / float(sample_rate)
    if duration_sec < 0.1 or float(np.max(np.abs(waveform))) < _SILENCE_PEAK_THRESHOLD:
        warnings.append("Tín hiệu im lặng hoặc quá ngắn; không thể ước lượng cao độ F0.")
        return PitchFeaturesData(voiced_ratio=0.0), warnings

    import librosa  # type: ignore[import-not-found]

    # Cap pitch analysis window to 25s and use 64ms hop for long clips so librosa.pyin stays fast (<2s)
    max_pitch_samples = int(sample_rate * 25.0)
    pitch_wave = waveform[:max_pitch_samples] if len(waveform) > max_pitch_samples else waveform
    frame_length = min(2048, max(512, 2 ** int(math.floor(math.log2(len(pitch_wave))))))
    hop_length = max(256, frame_length // 2) if duration_sec >= 5.0 else max(128, frame_length // 4)

    try:
        f0, voiced_flag, _ = librosa.pyin(
            pitch_wave.astype(np.float32, copy=False),
            fmin=fmin_hz,
            fmax=min(fmax_hz, sample_rate / 2.0 - 1.0),
            sr=sample_rate,
            frame_length=frame_length,
            hop_length=hop_length,
        )
    except Exception as exc:
        logger.warning("Lỗi khi ước lượng F0 bằng librosa.pyin: %s", exc)
        warnings.append("Không thể trích xuất cao độ F0 do lỗi xử lý tín hiệu.")
        return PitchFeaturesData(), warnings

    total_frames = int(len(f0))
    if total_frames == 0:
        warnings.append("Không có frame hợp lệ để ước lượng cao độ F0.")
        return PitchFeaturesData(), warnings

    voiced_mask = np.asarray(voiced_flag, dtype=bool) & np.isfinite(f0) & (f0 > 0.0)
    voiced_values = np.asarray(f0[voiced_mask], dtype=np.float64)
    voiced_ratio = round(float(len(voiced_values)) / float(total_frames), 4)

    if voiced_values.size == 0:
        warnings.append("Không phát hiện frame có thanh điệu (voiced) để tính cao độ F0.")
        return PitchFeaturesData(voiced_ratio=0.0), warnings

    return (
        PitchFeaturesData(
            mean_hz=round(float(np.mean(voiced_values)), 2),
            std_hz=round(float(np.std(voiced_values)), 2),
            min_hz=round(float(np.min(voiced_values)), 2),
            max_hz=round(float(np.max(voiced_values)), 2),
            voiced_ratio=voiced_ratio,
        ),
        warnings,
    )


def extract_energy_features(
    waveform: np.ndarray,
    sample_rate: int = 16000,
) -> tuple[EnergyFeaturesData, list[str]]:
    """Trích xuất thống kê năng lượng RMS (tuyến tính và dB) bằng `librosa.feature.rms`."""
    warnings: list[str] = []
    if waveform.size == 0 or sample_rate <= 0:
        warnings.append("Không đủ dữ liệu âm thanh để tính năng lượng RMS.")
        return EnergyFeaturesData(), warnings

    import librosa  # type: ignore[import-not-found]

    frame_length = min(1024, max(256, len(waveform)))
    hop_length = max(64, frame_length // 4)
    rms = librosa.feature.rms(
        y=waveform.astype(np.float32, copy=False),
        frame_length=frame_length,
        hop_length=hop_length,
    )[0]

    if rms.size == 0:
        warnings.append("Không tạo được frame RMS hợp lệ.")
        return EnergyFeaturesData(), warnings

    mean_rms = float(np.mean(rms))
    std_rms = float(np.std(rms))
    max_rms = float(np.max(rms))

    # Nếu tín hiệu gần như bằng 0 tuyệt đối, không tính log10(0) để tránh gán dB giả
    if max_rms < _RMS_EPS:
        warnings.append("Năng lượng RMS xấp xỉ 0; không xác định được chỉ số dB.")
        return (
            EnergyFeaturesData(
                mean_rms=round(mean_rms, 6),
                std_rms=round(std_rms, 6),
                max_rms=round(max_rms, 6),
                mean_db=None,
                dynamic_range_db=None,
            ),
            warnings,
        )

    rms_db = 20.0 * np.log10(np.maximum(rms, _RMS_EPS))
    mean_db = float(np.mean(rms_db))
    p95_db = float(np.percentile(rms_db, 95))
    p10_db = float(np.percentile(rms_db, 10))
    dynamic_range_db = max(0.0, p95_db - p10_db)

    return (
        EnergyFeaturesData(
            mean_rms=round(mean_rms, 6),
            std_rms=round(std_rms, 6),
            max_rms=round(max_rms, 6),
            mean_db=round(mean_db, 2),
            dynamic_range_db=round(dynamic_range_db, 2),
        ),
        warnings,
    )


def count_words(text: str) -> int:
    """Đếm số từ có nghĩa (chữ/số Unicode, bỏ dấu câu) trong chuỗi transcript."""
    if not text:
        return 0
    return len(_WORD_TOKEN_RE.findall(text))


def compute_speaking_rate_wpm(
    transcript: str | None,
    speech_duration_sec: float,
) -> tuple[float | None, int | None, str, list[str]]:
    """Tính tốc độ nói (từ/phút) theo mẫu số `speech_duration_sec`; phân biệt rõ `None` vs `0.0`."""
    basis = "speech_duration"
    warnings: list[str] = []

    if transcript is None:
        warnings.append("Không có transcript đầu vào nên chưa tính được tốc độ nói (WPM).")
        return None, None, basis, warnings

    word_count = count_words(transcript)
    if speech_duration_sec <= 0.0:
        warnings.append("Thời lượng tiếng nói bằng 0s; không thể tính tốc độ nói (WPM).")
        return None, word_count, basis, warnings

    if word_count == 0:
        return 0.0, 0, basis, warnings

    wpm = float(word_count) / (float(speech_duration_sec) / 60.0)
    return round(wpm, 2), word_count, basis, warnings
