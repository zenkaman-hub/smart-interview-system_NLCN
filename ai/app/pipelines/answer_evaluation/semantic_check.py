"""Tín hiệu phụ đo độ bám đề bằng `EmbeddingService` (`intfloat/multilingual-e5-base`, `DEC-007`).

Chức năng chính:
- Tái sử dụng `EmbeddingService` đã triển khai ở Tuần 3 với đúng tiền tố `query:` (câu hỏi + ngữ cảnh)
  và `passage:` (transcript câu trả lời).
- Tính độ tương đồng cosine giữa câu hỏi và câu trả lời, phân loại mức tín hiệu phụ (`HIGH`/`MEDIUM`/`LOW`).
- Không bao giờ thay thế điểm chuyên môn từ rubric và không làm sập pipeline nếu mô hình embedding chưa sẵn sàng.
"""

from __future__ import annotations

import logging
import math
from dataclasses import dataclass

from app.schemas.evaluation import SemanticSignalLiteral
from app.services.embedding_service import EmbeddingService

logger = logging.getLogger("app.pipelines.answer_evaluation.semantic_check")

# Ngưỡng tham chiếu ban đầu cho tín hiệu phụ e5-base (query vs passage)
HIGH_RELEVANCE_THRESHOLD = 0.80
MEDIUM_RELEVANCE_THRESHOLD = 0.65


@dataclass(frozen=True)
class SemanticCheckResult:
    """Kết quả đo độ bám đề ngữ nghĩa (chỉ đóng vai trò tín hiệu phụ theo `DEC-007`)."""

    similarity_score: float | None
    signal: SemanticSignalLiteral
    warning: str | None = None


def compute_cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Tính cosine similarity an toàn giữa 2 vector và kẹp giá trị trong khoảng `[0.0, 1.0]`."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    cosine = dot_product / (norm_a * norm_b)
    return round(max(0.0, min(1.0, cosine)), 4)


def classify_semantic_signal(similarity_score: float) -> SemanticSignalLiteral:
    """Phân loại độ bám đề ngữ nghĩa thành 3 mức `HIGH` / `MEDIUM` / `LOW`."""
    if similarity_score >= HIGH_RELEVANCE_THRESHOLD:
        return "HIGH"
    if similarity_score >= MEDIUM_RELEVANCE_THRESHOLD:
        return "MEDIUM"
    return "LOW"


def build_question_reference_text(
    question_text: str,
    *,
    core_concepts: list[str] | None = None,
    answer_outline: str | None = None,
) -> str:
    """Ghép văn bản tham chiếu câu hỏi gọn gàng để tạo vector `query:`."""
    parts = [question_text.strip()]
    if core_concepts:
        parts.append("Khái niệm cốt lõi: " + ", ".join(core_concepts[:8]))
    if answer_outline:
        parts.append("Dàn ý: " + answer_outline.strip()[:500])
    return " | ".join(p for p in parts if p)


def run_semantic_check(
    question_text: str,
    transcript: str,
    embedding_service: EmbeddingService | None,
    *,
    core_concepts: list[str] | None = None,
    answer_outline: str | None = None,
) -> SemanticCheckResult:
    """Đo độ tương đồng ngữ nghĩa giữa câu hỏi (`query:`) và câu trả lời (`passage:`)."""
    if embedding_service is None:
        return SemanticCheckResult(
            similarity_score=None,
            signal="UNAVAILABLE",
            warning="SEMANTIC_CHECK_SKIPPED_NO_SERVICE",
        )

    reference_text = build_question_reference_text(
        question_text,
        core_concepts=core_concepts,
        answer_outline=answer_outline,
    )
    cleaned_transcript = transcript.strip()
    if not reference_text or not cleaned_transcript:
        return SemanticCheckResult(
            similarity_score=None,
            signal="UNAVAILABLE",
            warning="SEMANTIC_CHECK_EMPTY_INPUT",
        )

    try:
        # Cắt an toàn theo giới hạn ký tự của EmbeddingService để không văng lỗi 422 trên transcript rất dài
        max_len = getattr(embedding_service, "max_text_length", 4000)
        q_emb = embedding_service.embed_text(
            reference_text[:max_len],
            input_type="query",
            normalize=True,
        )
        a_emb = embedding_service.embed_text(
            cleaned_transcript[:max_len],
            input_type="passage",
            normalize=True,
        )
        score = compute_cosine_similarity(q_emb.vector, a_emb.vector)
        return SemanticCheckResult(
            similarity_score=score,
            signal=classify_semantic_signal(score),
            warning=None,
        )
    except Exception as exc:
        logger.warning(
            "Semantic check fallback | exc_type=%s",
            type(exc).__name__,
        )
        return SemanticCheckResult(
            similarity_score=None,
            signal="UNAVAILABLE",
            warning=f"SEMANTIC_CHECK_FAILED:{type(exc).__name__}",
        )
