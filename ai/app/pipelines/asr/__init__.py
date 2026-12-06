"""Gói pipeline Speech-to-Text (ASR) cho Smart Interview AI Service."""

from app.pipelines.asr.base import (
    ASRResult,
    ASRSegment,
    BaseASRAdapter,
    normalize_transcript,
)
from app.pipelines.asr.phowhisper import PhoWhisperAdapter, resolve_asr_device

__all__ = [
    "ASRResult",
    "ASRSegment",
    "BaseASRAdapter",
    "PhoWhisperAdapter",
    "normalize_transcript",
    "resolve_asr_device",
]
