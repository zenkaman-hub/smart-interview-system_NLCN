"""Định nghĩa giao diện adapter chuẩn cho Speech-to-Text / ASR (Tuần 6 — Nhóm B).

Chức năng chính:
- Cung cấp lớp trừu tượng `BaseASRAdapter` cho phép thay đổi mô hình ASR
  (VD `vinai/PhoWhisper-small`, Whisper khác) mà không sửa tầng service hay business logic.
- Định nghĩa cấu trúc dữ liệu `ASRSegment`, `ASRResult` tách riêng `transcript` gốc
  và `normalized_transcript` (không bao giờ ghi đè transcript gốc).
"""

from __future__ import annotations

import re
import unicodedata
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np

_WHITESPACE_RE = re.compile(r"\s+")


@dataclass
class ASRSegment:
    """Một đoạn văn bản nhận diện kèm mốc thời gian (giây) từ mô hình ASR."""

    text: str
    start_sec: float | None = None
    end_sec: float | None = None


@dataclass
class ASRResult:
    """Kết quả đầu ra có cấu trúc của bước Speech-to-Text (ASR)."""

    transcript: str
    normalized_transcript: str
    segments: list[ASRSegment] = field(default_factory=list)
    language: str = "vi"
    model_version: str = ""
    device: str = "cpu"
    fp16_used: bool = False
    warnings: list[str] = field(default_factory=list)


def normalize_transcript(text: str) -> str:
    """Chuẩn hóa bản sao transcript (Unicode NFC, bỏ ký tự điều khiển, gọn khoảng trắng); không đổi ý nghĩa."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFC", text)
    cleaned_chars = [
        " " if unicodedata.category(ch).startswith("C") else ch for ch in normalized
    ]
    return _WHITESPACE_RE.sub(" ", "".join(cleaned_chars)).strip()


class BaseASRAdapter(ABC):
    """Giao diện trừu tượng cho mọi backend ASR trong hệ thống Smart Interview."""

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Tên hoặc định danh mô hình ASR đang được sử dụng."""

    @abstractmethod
    def transcribe(
        self,
        waveform: np.ndarray,
        sample_rate: int = 16000,
        *,
        language: str | None = None,
    ) -> ASRResult:
        """Chuyển đổi mảng tín hiệu âm thanh mono sang văn bản và trả về `ASRResult`."""
