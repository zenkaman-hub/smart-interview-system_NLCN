"""Các Pydantic schema cho Speech-to-Text và Audio Analysis (Tuần 6 — Nhóm E).

Chức năng chính:
- Định nghĩa cấu trúc dữ liệu trả về cho 3 endpoint chuẩn theo `ARCHITECTURE_CONTRACTS.md`:
  - `POST /api/v1/speech/transcribe` (`SpeechTranscribeResponseData`)
  - `POST /api/v1/audio/analyze` (`AudioAnalyzeResponseData`)
  - `POST /api/v1/audio/process` (`AudioProcessResponseData`)
- Phân biệt rõ `None` (không xác định / không đủ dữ liệu) với `0` thực tế.
- Tuyệt đối tuân thủ `DEC-003`: không chứa `personality_label` hay diễn giải cảm xúc/tính cách.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import PipelineMeta

ProcessingStatus = Literal["completed", "partial"]


class AudioMetadataSchema(BaseModel):
    """Metadata tệp âm thanh gốc và thông số sau chuẩn hóa."""

    filename: str
    original_format: str
    file_size_bytes: int = Field(ge=0)
    original_sample_rate: int | None = None
    original_channels: int | None = None
    normalized_sample_rate: int = Field(default=16000, ge=8000)
    audio_duration_sec: float = Field(ge=0.0)


class TranscriptSegmentSchema(BaseModel):
    """Một đoạn transcript có mốc thời gian (giây) từ ASR."""

    text: str
    start_sec: float | None = Field(default=None, ge=0.0)
    end_sec: float | None = Field(default=None, ge=0.0)


class VadSegmentSchema(BaseModel):
    """Một đoạn vùng có tiếng nói được phát hiện bởi VAD (đơn vị: giây)."""

    start_sec: float = Field(ge=0.0)
    end_sec: float = Field(ge=0.0)
    duration_sec: float = Field(ge=0.0)


class PitchFeaturesSchema(BaseModel):
    """Thống kê cao độ cơ bản F0 (Hz), chỉ tính trên các frame có thanh điệu (voiced)."""

    mean_hz: float | None = None
    std_hz: float | None = None
    min_hz: float | None = None
    max_hz: float | None = None
    voiced_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    unit: str = "Hz"


class EnergyFeaturesSchema(BaseModel):
    """Thống kê năng lượng tín hiệu âm thanh theo biên độ RMS và thang dB."""

    mean_rms: float | None = Field(default=None, ge=0.0)
    std_rms: float | None = Field(default=None, ge=0.0)
    max_rms: float | None = Field(default=None, ge=0.0)
    mean_db: float | None = None
    dynamic_range_db: float | None = Field(default=None, ge=0.0)
    unit: str = "RMS"


class FillerOccurrenceSchema(BaseModel):
    """Vị trí và mốc thời gian (nếu có) của một lần xuất hiện từ đệm tiếng Việt."""

    word: str
    matched_text: str
    start_char: int = Field(ge=0)
    end_char: int = Field(ge=0)
    segment_start_sec: float | None = Field(default=None, ge=0.0)
    segment_end_sec: float | None = Field(default=None, ge=0.0)


class FillerWordsSchema(BaseModel):
    """Thống kê từ đệm tiếng Việt tách biệt hoàn toàn khỏi transcript gốc."""

    total_count: int = Field(default=0, ge=0)
    total_words: int = Field(default=0, ge=0)
    filler_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    counts_by_word: dict[str, int] = Field(default_factory=dict)
    occurrences: list[FillerOccurrenceSchema] = Field(default_factory=list)
    ratio_formula: str = "total_count / total_words"


class SpeechTranscribeResponseData(BaseModel):
    """Dữ liệu phản hồi của endpoint `POST /api/v1/speech/transcribe`."""

    transcript: str
    normalized_transcript: str
    segments: list[TranscriptSegmentSchema] = Field(default_factory=list)
    language: str = "vi"
    audio_duration_sec: float = Field(ge=0.0)
    audio_metadata: AudioMetadataSchema
    processing_status: ProcessingStatus = "completed"
    warnings: list[str] = Field(default_factory=list)
    meta: PipelineMeta


class AudioAnalyzeResponseData(BaseModel):
    """Dữ liệu phản hồi của endpoint `POST /api/v1/audio/analyze`."""

    audio_duration_sec: float = Field(ge=0.0)
    speech_duration_sec: float = Field(ge=0.0)
    silence_duration_sec: float = Field(ge=0.0)
    silence_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    pause_count: int = Field(default=0, ge=0)
    long_pause_count: int = Field(default=0, ge=0)
    speaking_rate_wpm: float | None = Field(default=None, ge=0.0)
    speaking_rate_basis: str = "speech_duration"
    word_count: int | None = Field(default=None, ge=0)
    pitch_features: PitchFeaturesSchema
    energy_features: EnergyFeaturesSchema
    vad_segments: list[VadSegmentSchema] = Field(default_factory=list)
    filler_words: FillerWordsSchema | None = None
    audio_metadata: AudioMetadataSchema
    processing_status: ProcessingStatus = "completed"
    warnings: list[str] = Field(default_factory=list)
    meta: PipelineMeta


class AudioProcessResponseData(BaseModel):
    """Dữ liệu phản hồi của endpoint gộp `POST /api/v1/audio/process` (1 lần upload)."""

    transcript: str
    normalized_transcript: str
    segments: list[TranscriptSegmentSchema] = Field(default_factory=list)
    language: str = "vi"
    audio_duration_sec: float = Field(ge=0.0)
    speech_duration_sec: float = Field(ge=0.0)
    silence_duration_sec: float = Field(ge=0.0)
    silence_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    pause_count: int = Field(default=0, ge=0)
    long_pause_count: int = Field(default=0, ge=0)
    speaking_rate_wpm: float | None = Field(default=None, ge=0.0)
    speaking_rate_basis: str = "speech_duration"
    word_count: int | None = Field(default=None, ge=0)
    pitch_features: PitchFeaturesSchema
    energy_features: EnergyFeaturesSchema
    vad_segments: list[VadSegmentSchema] = Field(default_factory=list)
    filler_words: FillerWordsSchema
    audio_metadata: AudioMetadataSchema
    processing_status: ProcessingStatus = "completed"
    warnings: list[str] = Field(default_factory=list)
    meta: PipelineMeta
