"""Định nghĩa giao diện adapter chuẩn cho Speech-to-Text / ASR (Tuần 6 — Nhóm B, cập nhật Tuần 8).

Chức năng chính:
- Cung cấp lớp trừu tượng `BaseASRAdapter` cho phép thay đổi mô hình ASR
  (VD `vinai/PhoWhisper-small`, `openai/whisper-small`, `openai/whisper-medium`) mà không sửa tầng service.
- Định nghĩa cấu trúc dữ liệu `ASRSegment`, `ASRResult` tách riêng `transcript` gốc
  và `normalized_transcript` (tuyệt đối không ghi đè transcript gốc).
- Cung cấp bộ làm sạch chuỗi hallucination/lặp rác ở đuôi (dấu chấm lặp dài, từ ngắn lặp liên tiếp)
  cho `normalized_transcript` kèm cờ báo để gắn `warnings`.
"""

from __future__ import annotations

import re
import unicodedata
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

import numpy as np

_WHITESPACE_RE = re.compile(r"\s+")
# Chuỗi dấu chấm lặp bất thường kiểu "......." hoặc ". . . . ."
_DOT_RUN_RE = re.compile(r"(?:\.\s*){4,}")
# Cụm từ ngắn (1–2 từ) lặp liên tiếp >= 3 lần ở cuối câu kiểu "the. the. the n." hoặc "à à à à"
_TRAILING_REPEAT_RE = re.compile(
    r"(?:[\s,.;:!?-]+(\b[\w']{1,12}(?:\s+[\w']{1,12})?\b)(?:[\s,.;:!?-]+\1){2,}[\s,.;:!?a-zA-Z0-9']*)$",
    flags=re.IGNORECASE | re.UNICODE,
)
# Rác dấu câu/ký tự đơn lẻ còn sót ở đuôi sau khi cắt dấu chấm lặp
_TRAILING_GARBAGE_RE = re.compile(r"(?:[\s.;:,-]+(?:[a-zA-Z]\.?)){2,}\s*$")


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


def clean_hallucination_artifacts(text: str) -> tuple[str, bool]:
    """Làm sạch chuỗi dấu chấm lặp dài hoặc cụm từ lặp bất thường (Whisper hallucination) trong bản sao chuẩn hóa.

    Trả về `(cleaned_text, detected_hallucination)` — tuyệt đối không dùng để ghi đè `transcript` gốc.
    """
    base = normalize_transcript(text)
    if not base:
        return "", False

    cleaned = base
    detected = False

    # 1. Cắt bỏ chuỗi dấu chấm lặp kéo dài (VD "....... the. the. the n.")
    dot_match = _DOT_RUN_RE.search(cleaned)
    if dot_match is not None:
        detected = True
        prefix = cleaned[: dot_match.start()].rstrip(" .,;:-")
        suffix = cleaned[dot_match.end() :].strip()
        # Nếu phần đuôi sau chuỗi dấu chấm cũng là rác lặp ngắn thì bỏ hẳn đuôi
        if not suffix or _TRAILING_REPEAT_RE.search(" " + suffix) or len(suffix.split()) <= 6:
            cleaned = prefix
        else:
            cleaned = f"{prefix} {suffix}".strip()

    # 2. Cắt cụm từ ngắn lặp liên tiếp >= 3 lần ở cuối câu (VD "the. the. the n.")
    repeat_match = _TRAILING_REPEAT_RE.search(cleaned)
    if repeat_match is not None:
        detected = True
        cleaned = cleaned[: repeat_match.start()].rstrip(" .,;:-")

    # 3. Cắt ký tự đơn lẻ vô nghĩa lặp ở đuôi (VD ". n. a.")
    garbage_match = _TRAILING_GARBAGE_RE.search(cleaned)
    if garbage_match is not None:
        detected = True
        cleaned = cleaned[: garbage_match.start()].rstrip(" .,;:-")

    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    return cleaned, detected


def build_asr_initial_prompt(
    *,
    initial_prompt: str | None = None,
    hint_keywords: str | None = None,
) -> str | None:
    """Gộp `initial_prompt` và `hint_keywords` thành chuỗi gợi ý từ vựng ngắn gọn cho Whisper."""
    parts: list[str] = []
    if initial_prompt and initial_prompt.strip():
        parts.append(initial_prompt.strip())
    if hint_keywords and hint_keywords.strip():
        keywords = [kw.strip() for kw in hint_keywords.split(",") if kw.strip()]
        if keywords:
            parts.append(", ".join(keywords))
    combined = ". ".join(parts).strip()
    return combined or None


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
        initial_prompt: str | None = None,
    ) -> ASRResult:
        """Chuyển đổi mảng tín hiệu âm thanh mono sang văn bản và trả về `ASRResult`."""
