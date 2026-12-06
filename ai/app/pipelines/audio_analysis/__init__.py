"""Gói pipeline tiền xử lý và phân tích đặc trưng âm thanh (Tuần 6 — Nhóm A, C, D)."""

from app.pipelines.audio_analysis.features import (
    EnergyFeaturesData,
    PitchFeaturesData,
    compute_speaking_rate_wpm,
    count_words,
    extract_energy_features,
    extract_pitch_features,
)
from app.pipelines.audio_analysis.filler_words import (
    DEFAULT_CONTEXTUAL_FILLERS,
    DEFAULT_UNCONDITIONAL_FILLERS,
    FillerOccurrenceData,
    FillerWordsResult,
    detect_filler_words,
)
from app.pipelines.audio_analysis.preprocessor import (
    SUPPORTED_AUDIO_FORMATS,
    PreprocessedAudio,
    detect_audio_format,
    preprocess_audio_bytes,
    resolve_ffmpeg_binary,
)
from app.pipelines.audio_analysis.vad import (
    VadResult,
    VadSegmentData,
    detect_speech_segments,
)

__all__ = [
    "DEFAULT_CONTEXTUAL_FILLERS",
    "DEFAULT_UNCONDITIONAL_FILLERS",
    "EnergyFeaturesData",
    "FillerOccurrenceData",
    "FillerWordsResult",
    "PitchFeaturesData",
    "PreprocessedAudio",
    "SUPPORTED_AUDIO_FORMATS",
    "VadResult",
    "VadSegmentData",
    "compute_speaking_rate_wpm",
    "count_words",
    "detect_audio_format",
    "detect_filler_words",
    "detect_speech_segments",
    "extract_energy_features",
    "extract_pitch_features",
    "preprocess_audio_bytes",
    "resolve_ffmpeg_binary",
]
