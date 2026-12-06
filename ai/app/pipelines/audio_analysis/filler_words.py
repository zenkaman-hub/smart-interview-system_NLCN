"""Phát hiện và thống kê từ đệm tiếng Việt có xét ngữ cảnh (Tuần 6 — Nhóm D).

Chức năng chính:
- Hỗ trợ danh sách từ đệm tiếng Việt cấu hình được (mặc định gồm: "ờ", "ờm", "à", "ừm", "ừ",
  "kiểu như", "nói chung là", "đại loại là" và nhóm phụ thuộc ngữ cảnh "thì", "dạ").
- Áp dụng quy tắc ngữ cảnh cho "thì" và "dạ" để tránh đếm nhầm cách dùng bình thường
  (VD: "nếu ... thì ...", "khi ... thì ...", "dạ em hiểu ạ").
- Giữ nguyên tuyệt đối `transcript` gốc; trả về thống kê, tỷ lệ `filler_ratio` và vị trí/timestamp nếu có.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field

from app.pipelines.asr.base import ASRSegment
from app.pipelines.audio_analysis.features import count_words

# Các từ/cụm từ đệm rõ ràng (sắp xếp dài -> ngắn để tránh khớp chồng lấn)
DEFAULT_UNCONDITIONAL_FILLERS: tuple[str, ...] = (
    "nói chung là",
    "đại loại là",
    "kiểu như",
    "ờm",
    "ừm",
    "ờ",
    "à",
    "ừ",
)

# Các từ cần xét ngữ cảnh, không mặc định mọi lần xuất hiện đều là từ đệm
DEFAULT_CONTEXTUAL_FILLERS: tuple[str, ...] = ("thì", "dạ")

# Các liên từ đứng trước "thì" trong cấu trúc ngữ pháp bình thường (không phải từ đệm)
_THI_GRAMMATICAL_PREFIX_RE = re.compile(
    r"(?:^|[\s,;:.!?])(nếu|khi|vì|do|bởi\s+vì|hễ|tuy|dù|mặc\s+dù|càng|giá\s+như|nếu\s+như)\b[^.!?]{0,80}$",
    flags=re.IGNORECASE | re.UNICODE,
)

# Các cụm mở đầu lễ phép tự nhiên với "dạ" (không phải từ đệm)
_DA_POLITE_FOLLOW_RE = re.compile(
    r"^\s*(em|mình|tôi|vâng|có|không|đúng|chính\s+xác|thưa|chào|cảm\s+ơn)\b",
    flags=re.IGNORECASE | re.UNICODE,
)

# Các từ đệm đứng liền kề giúp nhận diện "thì"/"dạ" dùng như từ ngập ngừng
_HESITATION_NEIGHBOR_RE = re.compile(
    r"^\s*[,.\-…]?\s*(ờm|ừm|ờ|à|ừ|thì|kiểu\s+như|nói\s+chung\s+là)\b",
    flags=re.IGNORECASE | re.UNICODE,
)


@dataclass
class FillerOccurrenceData:
    """Thông tin chi tiết một lần xuất hiện từ đệm trong transcript."""

    word: str
    matched_text: str
    start_char: int
    end_char: int
    segment_start_sec: float | None = None
    segment_end_sec: float | None = None


@dataclass
class FillerWordsResult:
    """Kết quả thống kê từ đệm tiếng Việt tách biệt hoàn toàn khỏi transcript gốc."""

    total_count: int = 0
    total_words: int = 0
    filler_ratio: float | None = None
    counts_by_word: dict[str, int] = field(default_factory=dict)
    occurrences: list[FillerOccurrenceData] = field(default_factory=list)
    ratio_formula: str = "total_count / total_words"


def _build_word_boundary_pattern(phrase: str) -> re.Pattern[str]:
    """Tạo regex khớp đúng biên từ Unicode cho một từ hoặc cụm từ tiếng Việt."""
    escaped = re.escape(phrase.strip())
    escaped = escaped.replace(r"\ ", r"\s+")
    return re.compile(rf"(?<!\w){escaped}(?!\w)", flags=re.IGNORECASE | re.UNICODE)


def _is_contextual_thi_filler(text: str, start: int, end: int) -> bool:
    """Xác định một lần xuất hiện của 'thì' có phải từ đệm ngập ngừng theo ngữ cảnh hay không."""
    before = text[:start]
    after = text[end:]

    # Nếu nằm trong cấu trúc điều kiện/ngữ pháp chuẩn ("nếu ... thì ...", "khi ... thì ...") -> không phải từ đệm
    if _THI_GRAMMATICAL_PREFIX_RE.search(before):
        return False

    # Lặp từ "thì thì" hoặc đi kèm dấu ngắt/từ đệm ngập ngừng ("thì, ...", "thì ờ...")
    if _HESITATION_NEIGHBOR_RE.match(after):
        return True

    # Đứng ngay sau dấu phẩy/chấm lửng hoặc đầu câu kèm dấu phẩy ngắt nhịp ("thì, em nghĩ...")
    stripped_before = before.rstrip()
    if (not stripped_before or stripped_before[-1] in ",.;!?…") and after.lstrip().startswith((",", "...")):
        return True

    # Đứng liền sau từ đệm khác ("ờ thì", "à thì", "dạ thì")
    if re.search(r"(?<!\w)(ờm|ừm|ờ|à|ừ|dạ)\s*[,…]?\s*$", before, flags=re.IGNORECASE | re.UNICODE):
        return True

    return False


def _is_contextual_da_filler(text: str, start: int, end: int) -> bool:
    """Xác định một lần xuất hiện của 'dạ' có phải từ đệm ngập ngừng thay vì lời thưa lễ phép hay không."""
    before = text[:start]
    after = text[end:]

    # "dạ dạ" (lặp từ) hoặc "dạ ờ / dạ à / dạ thì / dạ, ờ..." -> tính là từ đệm
    if re.match(r"^\s*[,…]?\s*dạ\b", after, flags=re.IGNORECASE | re.UNICODE):
        return True
    if _HESITATION_NEIGHBOR_RE.match(after):
        return True

    # Lời thưa/chào tự nhiên ("dạ em...", "dạ vâng...", "dạ đúng...") -> không tính từ đệm
    if _DA_POLITE_FOLLOW_RE.match(after):
        return False

    # Đứng giữa câu sau dấu phẩy và theo sau cũng là dấu phẩy ngập ngừng (", dạ, ...")
    stripped_before = before.rstrip()
    if stripped_before.endswith(",") and after.lstrip().startswith(","):
        return True

    return False


def _find_segment_timestamp(
    matched_text: str,
    segments: Sequence[ASRSegment] | None,
    used_counts: dict[int, int],
) -> tuple[float | None, float | None]:
    """Tìm mốc thời gian gần đúng của từ đệm dựa trên danh sách segment từ ASR (nếu có)."""
    if not segments:
        return None, None

    pattern = _build_word_boundary_pattern(matched_text)
    for idx, seg in enumerate(segments):
        matches = list(pattern.finditer(seg.text))
        already_used = used_counts.get(idx, 0)
        if already_used < len(matches):
            used_counts[idx] = already_used + 1
            return seg.start_sec, seg.end_sec
    return None, None


def detect_filler_words(
    transcript: str | None,
    *,
    custom_fillers: Sequence[str] | None = None,
    segments: Sequence[ASRSegment] | None = None,
) -> FillerWordsResult:
    """Phát hiện và thống kê từ đệm tiếng Việt trên transcript mà không làm thay đổi chuỗi gốc."""
    if not transcript or not transcript.strip():
        return FillerWordsResult(
            total_count=0,
            total_words=0,
            filler_ratio=None,
            counts_by_word={},
            occurrences=[],
        )

    # Làm việc trên bản sao chuẩn hóa NFC để khớp chính xác ký tự có dấu tiếng Việt
    working_text = unicodedata.normalize("NFC", transcript)
    total_words = count_words(working_text)

    # Ghép danh sách từ đệm rõ ràng + từ đệm cấu hình thêm (loại trùng, sắp dài -> ngắn)
    unconditional_set: dict[str, str] = {}
    for item in DEFAULT_UNCONDITIONAL_FILLERS:
        key = unicodedata.normalize("NFC", item.strip().lower())
        if key:
            unconditional_set[key] = key
    for item in custom_fillers or ():
        key = unicodedata.normalize("NFC", item.strip().lower())
        if key and key not in DEFAULT_CONTEXTUAL_FILLERS:
            unconditional_set[key] = key

    unconditional_sorted = sorted(unconditional_set.keys(), key=len, reverse=True)

    occupied_spans: list[tuple[int, int]] = []
    raw_matches: list[tuple[int, int, str, str]] = []

    def _is_overlapping(start: int, end: int) -> bool:
        """Kiểm tra vị trí mới có trùng lặp với cụm từ đệm dài hơn đã khớp trước đó không."""
        return any(not (end <= s or start >= e) for s, e in occupied_spans)

    # 1. Khớp các từ/cụm từ đệm rõ ràng
    for filler in unconditional_sorted:
        pattern = _build_word_boundary_pattern(filler)
        for match in pattern.finditer(working_text):
            start, end = match.span()
            if _is_overlapping(start, end):
                continue
            occupied_spans.append((start, end))
            raw_matches.append((start, end, filler, match.group(0)))

    # 2. Khớp các từ phụ thuộc ngữ cảnh ("thì", "dạ")
    for ctx_word in DEFAULT_CONTEXTUAL_FILLERS:
        pattern = _build_word_boundary_pattern(ctx_word)
        for match in pattern.finditer(working_text):
            start, end = match.span()
            if _is_overlapping(start, end):
                continue
            is_filler = (
                _is_contextual_thi_filler(working_text, start, end)
                if ctx_word == "thì"
                else _is_contextual_da_filler(working_text, start, end)
            )
            if is_filler:
                occupied_spans.append((start, end))
                raw_matches.append((start, end, ctx_word, match.group(0)))

    # Sắp xếp theo thứ tự xuất hiện trong transcript
    raw_matches.sort(key=lambda item: item[0])

    counts_by_word: dict[str, int] = {}
    occurrences: list[FillerOccurrenceData] = []
    segment_used_by_word: dict[str, dict[int, int]] = {}

    for start, end, canonical_word, matched_text in raw_matches:
        counts_by_word[canonical_word] = counts_by_word.get(canonical_word, 0) + 1
        used_map = segment_used_by_word.setdefault(canonical_word, {})
        seg_start, seg_end = _find_segment_timestamp(matched_text, segments, used_map)
        occurrences.append(
            FillerOccurrenceData(
                word=canonical_word,
                matched_text=matched_text,
                start_char=start,
                end_char=end,
                segment_start_sec=seg_start,
                segment_end_sec=seg_end,
            )
        )

    total_count = len(occurrences)
    filler_ratio = round(float(total_count) / float(total_words), 4) if total_words > 0 else None

    return FillerWordsResult(
        total_count=total_count,
        total_words=total_words,
        filler_ratio=filler_ratio,
        counts_by_word=counts_by_word,
        occurrences=occurrences,
    )
