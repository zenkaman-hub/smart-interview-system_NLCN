"""Bộ lọc đầu vào Pre-check Gate bằng Python trước khi gọi LLM chấm điểm (`DEC-007`).

Chức năng chính:
- Chuẩn hóa transcript (Unicode NFC, gọn khoảng trắng) và đếm số từ có nghĩa.
- Chặn sớm câu trả lời rỗng hoặc quá ngắn (`0 điểm`, `0 token LLM`).
- Phân loại ý định đầu vào thành 3 nhãn: `ANSWER`, `SKIP`, `CLARIFY`.
- Bọc transcript trong thẻ `<candidate_answer>...</candidate_answer>` và vô hiệu hóa thẻ đóng
  giả mạo nhằm chống tấn công prompt injection.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from app.schemas.evaluation import GateDecisionLiteral

MIN_MEANINGFUL_WORDS = 5
MAX_INTENT_PHRASE_WORDS = 22

_WORD_TOKEN_RE = re.compile(r"[^\W_]+", flags=re.UNICODE)
_WHITESPACE_RE = re.compile(r"\s+")
_CANDIDATE_TAG_RE = re.compile(r"</?\s*candidate_answer\s*>", flags=re.IGNORECASE)

# Các từ đệm/thán từ đơn lẻ không mang nội dung chuyên môn khi đếm từ có nghĩa
_PURE_FILLER_TOKENS = frozenset(
    {
        "à",
        "ờ",
        "ờm",
        "ừ",
        "ừm",
        "um",
        "uh",
        "uhm",
        "er",
        "erm",
        "ạ",
        "dạ",
        "vâng",
        "ơ",
        "ê",
        "hả",
    }
)

# Mẫu nhận diện ứng viên yêu cầu nhắc lại / làm rõ câu hỏi (áp dụng cho câu ngắn)
_CLARIFY_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:nhắc|đọc|hỏi|nói)\s+lại\b", flags=re.IGNORECASE),
    re.compile(r"\b(?:chưa|không)\s+nghe\s+rõ\b", flags=re.IGNORECASE),
    re.compile(r"\b(?:chưa|không)\s+hiểu\s+(?:rõ\s+)?(?:câu\s+hỏi|ý\s+câu\s+hỏi|ý\s+anh|ý\s+chị)\b", flags=re.IGNORECASE),
    re.compile(r"\b(?:ý\s+câu\s+hỏi|câu\s+hỏi\s+này)\s+(?:là\s+gì|nghĩa\s+là\s+gì)\b", flags=re.IGNORECASE),
    re.compile(r"\blàm\s+rõ\s+(?:thêm\s+)?(?:câu\s+hỏi|đề\s+bài)\b", flags=re.IGNORECASE),
    re.compile(r"\bcho\s+em\s+hỏi\s+lại\b", flags=re.IGNORECASE),
    re.compile(r"\b(?:repeat|clarify|rephrase)\b", flags=re.IGNORECASE),
)

# Mẫu nhận diện ứng viên chủ động bỏ qua câu hỏi (áp dụng cho câu ngắn)
_SKIP_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:bỏ\s+qua|cho\s+em\s+qua\s+câu|qua\s+câu\s+(?:khác|tiếp|sau))\b", flags=re.IGNORECASE),
    re.compile(r"\b(?:em|mình|tôi)\s+(?:không|chưa)\s+(?:biết|nắm\s+rõ|tìm\s+hiểu|làm\s+qua|trả\s+lời\s+được)\b", flags=re.IGNORECASE),
    re.compile(r"^\s*(?:không\s+biết|chưa\s+biết|em\s+chịu|chịu\s+ạ|skip|pass|next|next\s+question)\s*[.!?]*\s*$", flags=re.IGNORECASE),
    re.compile(r"\b(?:skip|pass)\s+(?:this\s+)?(?:question|câu\s+này)\b", flags=re.IGNORECASE),
    re.compile(r"\bi\s+(?:don'?t|do\s+not)\s+know\b", flags=re.IGNORECASE),
)


@dataclass(frozen=True)
class PrecheckResult:
    """Kết quả kiểm tra đầu vào từ Pre-check Gate bằng Python."""

    decision: GateDecisionLiteral
    reason: str | None
    normalized_transcript: str
    meaningful_word_count: int
    total_word_count: int
    should_call_llm: bool
    warnings: tuple[str, ...] = ()


def normalize_transcript(transcript: str) -> str:
    """Chuẩn hóa Unicode NFC và rút gọn khoảng trắng thừa mà không làm thay đổi nội dung gốc."""
    if not isinstance(transcript, str):
        return ""
    nfc_text = unicodedata.normalize("NFC", transcript)
    return _WHITESPACE_RE.sub(" ", nfc_text).strip()


def count_words(text: str) -> tuple[int, int]:
    """Đếm `(tổng số từ, số từ có nghĩa)` sau khi loại bỏ dấu câu và từ đệm đơn lẻ."""
    tokens = _WORD_TOKEN_RE.findall(text.lower())
    total = len(tokens)
    meaningful = sum(1 for tok in tokens if tok not in _PURE_FILLER_TOKENS)
    return total, meaningful


def wrap_candidate_answer(transcript: str) -> str:
    """Bọc transcript vào thẻ `<candidate_answer>...</candidate_answer>` chống prompt injection."""
    normalized = normalize_transcript(transcript)
    # Vô hiệu hóa mọi thẻ <candidate_answer> hoặc </candidate_answer> do ứng viên cố tình chèn vào
    sanitized = _CANDIDATE_TAG_RE.sub("[filtered_tag]", normalized)
    return f"<candidate_answer>\n{sanitized}\n</candidate_answer>"


def run_precheck_gate(
    transcript: str,
    *,
    min_meaningful_words: int = MIN_MEANINGFUL_WORDS,
) -> PrecheckResult:
    """Thực thi Pre-check Gate phân loại `ANSWER` / `SKIP` / `CLARIFY` với 0 token LLM."""
    normalized = normalize_transcript(transcript)
    if not normalized:
        return PrecheckResult(
            decision="SKIP",
            reason="Transcript rỗng hoặc không ghi nhận được nội dung câu trả lời.",
            normalized_transcript="",
            meaningful_word_count=0,
            total_word_count=0,
            should_call_llm=False,
            warnings=("EMPTY_TRANSCRIPT",),
        )

    total_words, meaningful_words = count_words(normalized)

    # Ưu tiên nhận diện ý định CLARIFY và SKIP trên các câu ngắn trước ngưỡng độ dài tối thiểu
    if total_words <= MAX_INTENT_PHRASE_WORDS:
        for pattern in _CLARIFY_PATTERNS:
            if pattern.search(normalized):
                return PrecheckResult(
                    decision="CLARIFY",
                    reason="Ứng viên yêu cầu nhắc lại hoặc làm rõ câu hỏi, chưa đưa ra nội dung trả lời.",
                    normalized_transcript=normalized,
                    meaningful_word_count=meaningful_words,
                    total_word_count=total_words,
                    should_call_llm=False,
                    warnings=("CANDIDATE_REQUESTED_CLARIFICATION",),
                )

        for pattern in _SKIP_PATTERNS:
            if pattern.search(normalized):
                return PrecheckResult(
                    decision="SKIP",
                    reason="Ứng viên chủ động bỏ qua hoặc xác nhận chưa nắm được câu hỏi này.",
                    normalized_transcript=normalized,
                    meaningful_word_count=meaningful_words,
                    total_word_count=total_words,
                    should_call_llm=False,
                    warnings=("CANDIDATE_SKIPPED_QUESTION",),
                )

    if meaningful_words < min_meaningful_words:
        return PrecheckResult(
            decision="SKIP",
            reason=(
                f"Câu trả lời quá ngắn ({meaningful_words} từ có nghĩa, tối thiểu {min_meaningful_words} từ), "
                "không đủ dữ liệu để đánh giá chuyên môn."
            ),
            normalized_transcript=normalized,
            meaningful_word_count=meaningful_words,
            total_word_count=total_words,
            should_call_llm=False,
            warnings=("TRANSCRIPT_TOO_SHORT",),
        )

    return PrecheckResult(
        decision="ANSWER",
        reason=None,
        normalized_transcript=normalized,
        meaningful_word_count=meaningful_words,
        total_word_count=total_words,
        should_call_llm=True,
        warnings=(),
    )
