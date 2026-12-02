"""Service phát hiện câu hỏi trùng lặp / gần trùng dựa trên vector embedding (C.1).

Chức năng chính:
- Nhận vector embedding đã tạo sẵn hoặc nội dung câu hỏi để so sánh với chỉ mục `LocalEmbeddingIndex`.
- Tính độ tương đồng cosine similarity, sắp xếp giảm dần và trả về Top-K câu hỏi gần nhất.
- Phân loại mức độ tương đồng thành 4 nhóm rõ ràng để hỗ trợ người quản trị đánh giá.
- Tổng hợp toàn bộ các cặp câu hỏi tương tự trong chỉ mục phục vụ xuất báo cáo CSV/HTML (C.3).
- Tuân thủ tuyệt đối `DEC-005`: chỉ cảnh báo, KHÔNG tự động xóa hay từ chối câu hỏi.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

import numpy as np

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.pipelines.question_bank.embedding import l2_normalize_vector
from app.pipelines.question_bank.index_store import IndexedQuestionMeta, LocalEmbeddingIndex
from app.schemas.common import ErrorDetail, PipelineMeta
from app.services.embedding_service import EmbeddingService

SimilarityLevel = Literal[
    "EXACT_OR_NEAR_DUPLICATE",
    "HIGH_SIMILARITY",
    "MODERATE_SIMILARITY",
    "LOW_SIMILARITY",
]


@dataclass(frozen=True)
class DuplicateThresholds:
    """Bộ ngưỡng phân loại độ tương đồng cosine (hiệu chỉnh cho `multilingual-e5-base`)."""

    exact_threshold: float = 0.90
    warning_threshold: float = 0.85
    moderate_threshold: float = 0.80

    def classify(self, similarity: float) -> SimilarityLevel:
        """Phân loại điểm cosine similarity thành 4 nhóm mức độ tương đồng."""
        if similarity >= self.exact_threshold:
            return "EXACT_OR_NEAR_DUPLICATE"
        if similarity >= self.warning_threshold:
            return "HIGH_SIMILARITY"
        if similarity >= self.moderate_threshold:
            return "MODERATE_SIMILARITY"
        return "LOW_SIMILARITY"


@dataclass(frozen=True)
class SimilarQuestionMatch:
    """Một câu hỏi tương tự tìm được trong chỉ mục kèm điểm cosine và nhóm mức độ."""

    id: str
    similarity: float
    similarity_level: SimilarityLevel
    question_text: str
    topic_ids: list[str] = field(default_factory=list)
    position_ids: list[str] = field(default_factory=list)
    review_status: str = "APPROVED"


@dataclass(frozen=True)
class DuplicateCheckResult:
    """Kết quả kiểm tra trùng lặp trả về cho API hoặc caller nội bộ (chỉ mang tính cảnh báo)."""

    question_id: str | None
    similar_questions: list[SimilarQuestionMatch]
    has_duplicate_warning: bool
    warning_threshold: float
    highest_similarity: float
    total_indexed: int
    meta: PipelineMeta

    def to_compact_dict(self) -> dict:
        """Chuyển sang dạng JSON rút gọn đúng mẫu `question_id` + `similar_questions`."""
        return {
            "question_id": self.question_id,
            "similar_questions": [
                {"id": item.id, "similarity": item.similarity} for item in self.similar_questions
            ],
        }


@dataclass(frozen=True)
class DuplicatePairItem:
    """Một cặp câu hỏi tương tự trong kho dùng để tổng hợp báo cáo CSV/HTML (C.3)."""

    rank: int
    question_id_a: str
    question_text_a: str
    topic_ids_a: list[str]
    position_ids_a: list[str]
    question_id_b: str
    question_text_b: str
    topic_ids_b: list[str]
    position_ids_b: list[str]
    similarity: float
    similarity_level: SimilarityLevel
    shared_topics: list[str]
    potential_false_positive_hint: str = ""
    reviewer_notes: str = ""


class DuplicateDetectionService:
    """Service so sánh vector bằng cosine similarity và xếp hạng Top-K câu hỏi tương tự."""

    def __init__(
        self,
        *,
        thresholds: DuplicateThresholds | None = None,
        default_top_k: int = 5,
    ) -> None:
        """Khởi tạo service với bộ ngưỡng phân loại và số lượng Top-K mặc định."""
        self.thresholds = thresholds or DuplicateThresholds()
        self.default_top_k = default_top_k

    def _prepare_query_vector(self, query_vector: Sequence[float], expected_dim: int) -> np.ndarray:
        """Kiểm tra chiều, giá trị hữu hạn và chuẩn hóa L2 vector truy vấn."""
        if not query_vector:
            raise AppException(
                error_code="INVALID_QUERY_VECTOR",
                message="Vector truy vấn không được rỗng.",
                status_code=422,
                details=[ErrorDetail(field="query_vector", issue="Vector rỗng.")],
            )

        floats = [float(x) for x in query_vector]
        if any(not math.isfinite(x) for x in floats):
            raise AppException(
                error_code="INVALID_QUERY_VECTOR",
                message="Vector truy vấn chứa giá trị không hợp lệ (NaN/Inf).",
                status_code=422,
            )

        if expected_dim > 0 and len(floats) != expected_dim:
            raise AppException(
                error_code="EMBEDDING_DIMENSION_MISMATCH",
                message=(
                    f"Số chiều vector truy vấn ({len(floats)}) không khớp "
                    f"với chỉ mục hiện tại ({expected_dim})."
                ),
                status_code=400,
            )

        normalized = l2_normalize_vector(floats)
        return np.asarray(normalized, dtype=np.float32)

    def _compute_cosine_scores(self, query_vec: np.ndarray, matrix: np.ndarray) -> np.ndarray:
        """Tính điểm cosine similarity giữa vector truy vấn và toàn bộ ma trận chỉ mục."""
        norms = np.linalg.norm(matrix, axis=1)
        safe_norms = np.where(norms == 0.0, 1.0, norms)
        normalized_matrix = matrix / safe_norms[:, np.newaxis]
        scores = normalized_matrix @ query_vec
        return np.clip(scores, -1.0, 1.0)

    def find_similar_by_vector(
        self,
        query_vector: Sequence[float],
        index: LocalEmbeddingIndex,
        *,
        question_id: str | None = None,
        top_k: int | None = None,
        min_similarity: float | None = None,
        exclude_self: bool = True,
        meta: PipelineMeta | None = None,
    ) -> DuplicateCheckResult:
        """Tìm Top-K câu hỏi tương tự nhất từ một vector embedding có sẵn (không chỉnh sửa index)."""
        effective_top_k = top_k if top_k is not None else self.default_top_k
        if effective_top_k < 1:
            raise AppException(
                error_code="INVALID_TOP_K",
                message="Tham số `top_k` phải lớn hơn hoặc bằng 1.",
                status_code=422,
                details=[ErrorDetail(field="top_k", issue="Giá trị phải >= 1.")],
            )

        items, matrix = index.get_matrix_snapshot()
        resolved_meta = meta or PipelineMeta(
            model_version=index.model_name,
            pipeline_version=index.pipeline_version,
        )

        if not items or matrix.size == 0:
            # Vẫn kiểm tra tính hợp lệ cơ bản của vector truy vấn
            self._prepare_query_vector(query_vector, expected_dim=0)
            return DuplicateCheckResult(
                question_id=question_id,
                similar_questions=[],
                has_duplicate_warning=False,
                warning_threshold=self.thresholds.warning_threshold,
                highest_similarity=0.0,
                total_indexed=0,
                meta=resolved_meta,
            )

        q_vec = self._prepare_query_vector(query_vector, expected_dim=int(matrix.shape[1]))
        scores = self._compute_cosine_scores(q_vec, matrix)

        # Sắp xếp chỉ số theo điểm cosine similarity giảm dần
        sorted_indices = np.argsort(scores)[::-1]
        matches: list[SimilarQuestionMatch] = []

        for idx in sorted_indices:
            item: IndexedQuestionMeta = items[int(idx)]
            if exclude_self and question_id and item.question_id == question_id:
                continue

            raw_score = float(scores[int(idx)])
            if min_similarity is not None and raw_score < min_similarity:
                continue

            rounded_score = round(raw_score, 4)
            matches.append(
                SimilarQuestionMatch(
                    id=item.question_id,
                    similarity=rounded_score,
                    similarity_level=self.thresholds.classify(raw_score),
                    question_text=item.question_text,
                    topic_ids=list(item.topic_ids),
                    position_ids=list(item.position_ids),
                    review_status=item.review_status,
                )
            )
            if len(matches) >= effective_top_k:
                break

        highest = matches[0].similarity if matches else 0.0
        has_warning = highest >= self.thresholds.warning_threshold

        return DuplicateCheckResult(
            question_id=question_id,
            similar_questions=matches,
            has_duplicate_warning=has_warning,
            warning_threshold=self.thresholds.warning_threshold,
            highest_similarity=highest,
            total_indexed=len(items),
            meta=resolved_meta,
        )

    def find_similar_by_text(
        self,
        question_text: str,
        embedding_service: EmbeddingService,
        index: LocalEmbeddingIndex,
        *,
        question_id: str | None = None,
        top_k: int | None = None,
        min_similarity: float | None = None,
        exclude_self: bool = True,
    ) -> DuplicateCheckResult:
        """Tạo embedding cho `question_text` bằng EmbeddingService rồi tìm Top-K câu hỏi tương tự."""
        embed_res = embedding_service.embed_text(
            question_text,
            input_type="query",
            normalize=True,
        )
        return self.find_similar_by_vector(
            embed_res.vector,
            index,
            question_id=question_id,
            top_k=top_k,
            min_similarity=min_similarity,
            exclude_self=exclude_self,
            meta=embed_res.meta,
        )

    def find_duplicate_pairs_in_index(
        self,
        index: LocalEmbeddingIndex,
        *,
        min_similarity: float | None = None,
        max_pairs: int = 200,
        thresholds: DuplicateThresholds | None = None,
    ) -> list[DuplicatePairItem]:
        """Tổng hợp danh sách các cặp câu hỏi tương tự trong toàn bộ chỉ mục (phục vụ báo cáo C.3)."""
        active_thresholds = thresholds or self.thresholds
        cutoff = (
            min_similarity
            if min_similarity is not None
            else active_thresholds.moderate_threshold
        )

        items, matrix = index.get_matrix_snapshot()
        n = len(items)
        if n < 2 or matrix.size == 0:
            return []

        norms = np.linalg.norm(matrix, axis=1)
        safe_norms = np.where(norms == 0.0, 1.0, norms)
        norm_matrix = matrix / safe_norms[:, np.newaxis]
        sim_matrix = np.clip(norm_matrix @ norm_matrix.T, -1.0, 1.0)

        # Chỉ duyệt tam giác trên (i < j) để mỗi cặp chỉ xuất hiện đúng 1 lần
        tri_i, tri_j = np.triu_indices(n, k=1)
        pair_scores = sim_matrix[tri_i, tri_j]

        keep_mask = pair_scores >= cutoff
        kept_i = tri_i[keep_mask]
        kept_j = tri_j[keep_mask]
        kept_scores = pair_scores[keep_mask]

        order = np.argsort(kept_scores)[::-1]
        if max_pairs > 0:
            order = order[:max_pairs]

        results: list[DuplicatePairItem] = []
        for rank, pos in enumerate(order, start=1):
            item_a = items[int(kept_i[pos])]
            item_b = items[int(kept_j[pos])]
            score = float(kept_scores[pos])
            shared_topics = sorted(set(item_a.topic_ids) & set(item_b.topic_ids))

            # Gợi ý kiểm tra false positive nếu 2 câu hoàn toàn không chung topic
            fp_hint = (
                ""
                if shared_topics
                else "Khác chủ đề (topic) — kiểm tra khả năng trùng khuôn mẫu câu hỏi"
            )

            results.append(
                DuplicatePairItem(
                    rank=rank,
                    question_id_a=item_a.question_id,
                    question_text_a=item_a.question_text,
                    topic_ids_a=list(item_a.topic_ids),
                    position_ids_a=list(item_a.position_ids),
                    question_id_b=item_b.question_id,
                    question_text_b=item_b.question_text,
                    topic_ids_b=list(item_b.topic_ids),
                    position_ids_b=list(item_b.position_ids),
                    similarity=round(score, 4),
                    similarity_level=active_thresholds.classify(score),
                    shared_topics=shared_topics,
                    potential_false_positive_hint=fp_hint,
                    reviewer_notes="",
                )
            )
        return results


def create_duplicate_service(settings: Settings | None = None) -> DuplicateDetectionService:
    """Khởi tạo `DuplicateDetectionService` từ cấu hình ngưỡng trong `.env`."""
    active_settings = settings or get_settings()
    thresholds = DuplicateThresholds(
        exact_threshold=active_settings.duplicate_exact_threshold,
        warning_threshold=active_settings.duplicate_warning_threshold,
        moderate_threshold=active_settings.duplicate_moderate_threshold,
    )
    return DuplicateDetectionService(
        thresholds=thresholds,
        default_top_k=active_settings.duplicate_default_top_k,
    )


def get_duplicate_service() -> DuplicateDetectionService:
    """Dependency trả về thực thể `DuplicateDetectionService` theo cấu hình hiện hành."""
    return create_duplicate_service()
