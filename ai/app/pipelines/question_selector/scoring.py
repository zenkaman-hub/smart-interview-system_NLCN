"""Bộ tính điểm 4 thành phần cho lõi Question Selector v1 (Tuần 4 — T4.3–T4.7).

Chức năng chính:
- Tính `Relevance` (0.35): kết hợp khớp metadata (`position_id`, `topic_ids`, kỹ năng/từ khóa) và
  độ tương đồng ngữ nghĩa bằng `EmbeddingService` / `LocalEmbeddingIndex` cục bộ (0 token LLM).
- Tính `Novelty` (0.25): đánh giá độ mới so với lịch sử câu hỏi ứng viên đã làm (`history`) theo
  ngữ nghĩa và độ lặp chủ đề.
- Tính `Diversity` (0.20): đánh giá độ đa dạng `topic_ids` / `question_type` / `cognitive_level`
  kết hợp MMR (Maximal Marginal Relevance) ngay trong buổi phỏng vấn hiện tại.
- Tính `DifficultyFit` (0.20): đánh giá mức độ phù hợp giữa `target_level` với `difficulty` và
  `applicable_levels`.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from app.pipelines.question_bank.embedding import cosine_similarity
from app.pipelines.question_bank.index_store import LocalEmbeddingIndex
from app.schemas.metadata import ApplicableLevelLiteral, DifficultyLiteral
from app.schemas.selector import (
    CandidateQuestionInput,
    HistoryQuestionInput,
    QuestionSelectionRequest,
    ScoreComponents,
    SelectorWeights,
)
from app.services.embedding_service import EmbeddingService

logger = logging.getLogger("app.pipelines.question_selector.scoring")

LEVEL_ORDER: dict[ApplicableLevelLiteral, int] = {
    "INTERN": 0,
    "FRESHER": 1,
    "JUNIOR": 2,
    "MIDDLE": 3,
    "SENIOR": 4,
}

# Ma trận độ phù hợp giữa cấp độ ứng viên và độ khó câu hỏi.
LEVEL_DIFFICULTY_MATRIX: dict[ApplicableLevelLiteral, dict[DifficultyLiteral, float]] = {
    "INTERN": {"EASY": 1.00, "MEDIUM": 0.65, "HARD": 0.20},
    "FRESHER": {"EASY": 0.90, "MEDIUM": 0.85, "HARD": 0.35},
    "JUNIOR": {"EASY": 0.70, "MEDIUM": 1.00, "HARD": 0.65},
    "MIDDLE": {"EASY": 0.45, "MEDIUM": 0.90, "HARD": 0.95},
    "SENIOR": {"EASY": 0.25, "MEDIUM": 0.75, "HARD": 1.00},
}


def clamp_score(value: float) -> float:
    """Giới hạn giá trị điểm nằm chặt trong đoạn `[0.0, 1.0]`."""
    return max(0.0, min(1.0, float(value)))


def _normalize_code(value: str) -> str:
    """Chuẩn hóa mã taxonomy về chữ in hoa đã bỏ khoảng trắng thừa."""
    return value.strip().upper()


def _safe_cosine(vec_a: Sequence[float] | None, vec_b: Sequence[float] | None) -> float | None:
    """Tính cosine similarity an toàn giữa 2 vector; trả về None nếu thiếu vector hoặc lệch chiều."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return None
    return float(cosine_similarity(vec_a, vec_b))


def build_query_context_text(
    request: QuestionSelectionRequest,
    required_topics: Sequence[str],
) -> str:
    """Dựng chuỗi ngữ cảnh truy vấn từ vị trí, chủ đề, kỹ năng và tóm tắt CV (0 token LLM)."""
    parts: list[str] = []
    if request.position_id:
        parts.append(f"Vị trí: {request.position_id.replace('_', ' ')}")
    if required_topics:
        readable_topics = ", ".join(topic.replace("_", " ") for topic in required_topics)
        parts.append(f"Chủ đề: {readable_topics}")
    if request.cv_skills:
        parts.append(f"Kỹ năng CV: {', '.join(request.cv_skills)}")
    if request.focus_keywords:
        parts.append(f"Từ khóa trọng tâm: {', '.join(request.focus_keywords)}")
    if request.cv_summary and request.cv_summary.strip():
        parts.append(f"Tóm tắt CV: {request.cv_summary.strip()}")
    return ". ".join(parts).strip()


def _embed_texts_in_chunks(
    embedding_service: EmbeddingService,
    texts: Sequence[str],
) -> list[list[float]]:
    """Mã hóa danh sách văn bản theo từng đợt nhỏ tôn trọng `max_texts_per_call` của service."""
    if not texts:
        return []
    chunk_size = max(1, int(getattr(embedding_service, "max_texts_per_call", 64)))
    vectors: list[list[float]] = []
    for start in range(0, len(texts), chunk_size):
        batch = list(texts[start : start + chunk_size])
        result = embedding_service.embed_texts(batch, input_type="passage", normalize=True)
        vectors.extend(result.embeddings)
    return vectors


def resolve_question_vectors(
    request: QuestionSelectionRequest,
    candidates: Sequence[CandidateQuestionInput],
    required_topics: Sequence[str],
    *,
    embedding_service: EmbeddingService | None = None,
    embedding_index: LocalEmbeddingIndex | None = None,
) -> tuple[list[float] | None, dict[str, list[float]], dict[str, list[float]]]:
    """Lấy vector cho ngữ cảnh truy vấn, câu hỏi ứng viên và lịch sử từ index cục bộ hoặc EmbeddingService."""
    candidate_vectors: dict[str, list[float]] = {}
    history_vectors: dict[str, list[float]] = {}

    missing_items: list[tuple[str, str, str]] = []  # (group, question_id, text)

    # 1. Ưu tiên tra cứu O(1) từ LocalEmbeddingIndex để tránh encode lại.
    for cand in candidates:
        vec = embedding_index.get_vector(cand.question_id) if embedding_index is not None else None
        if vec is not None:
            candidate_vectors[cand.question_id] = vec
        else:
            missing_items.append(("candidate", cand.question_id, cand.question_text))

    for hist in request.history:
        vec = embedding_index.get_vector(hist.question_id) if embedding_index is not None else None
        if vec is not None:
            history_vectors[hist.question_id] = vec
        elif hist.question_text and hist.question_text.strip():
            missing_items.append(("history", hist.question_id, hist.question_text.strip()))

    # 2. Nếu có EmbeddingService thì encode bổ sung các câu chưa có trong index và ngữ cảnh truy vấn.
    query_vector: list[float] | None = None
    if embedding_service is not None:
        if missing_items:
            try:
                encoded = _embed_texts_in_chunks(
                    embedding_service,
                    [item[2] for item in missing_items],
                )
                for (group, qid, _), vec in zip(missing_items, encoded):
                    if group == "candidate":
                        candidate_vectors[qid] = vec
                    else:
                        history_vectors[qid] = vec
            except Exception as exc:  # pragma: no cover - fallback an toàn khi embedding service lỗi
                logger.warning("Không thể tạo embedding cho câu hỏi chưa có trong index: %s", exc)

        query_text = build_query_context_text(request, required_topics)
        if query_text:
            try:
                query_res = embedding_service.embed_text(query_text, input_type="query", normalize=True)
                query_vector = query_res.vector
            except Exception as exc:  # pragma: no cover - fallback an toàn khi embedding service lỗi
                logger.warning("Không thể tạo embedding cho ngữ cảnh truy vấn: %s", exc)

    return query_vector, candidate_vectors, history_vectors


def compute_relevance_score(
    candidate: CandidateQuestionInput,
    request: QuestionSelectionRequest,
    required_topics: Sequence[str],
    *,
    query_vector: Sequence[float] | None = None,
    candidate_vector: Sequence[float] | None = None,
) -> tuple[float, float | None]:
    """Tính điểm `Relevance` kết hợp khớp metadata và độ tương đồng ngữ nghĩa cục bộ (0 token LLM)."""
    # 1. Khớp vị trí
    if request.position_id:
        req_pos = _normalize_code(request.position_id)
        cand_positions = {_normalize_code(pos) for pos in candidate.position_ids}
        position_match = 1.0 if req_pos in cand_positions else 0.0
    else:
        position_match = 0.85

    # 2. Khớp chủ đề
    if required_topics:
        req_topics_norm = {_normalize_code(topic) for topic in required_topics}
        cand_topics_norm = {_normalize_code(topic) for topic in candidate.topic_ids}
        matched_topics = req_topics_norm & cand_topics_norm
        if matched_topics:
            # Nếu khớp ít nhất 1 chủ đề yêu cầu, thưởng thêm nếu bao phủ nhiều chủ đề hơn.
            coverage_ratio = len(matched_topics) / max(1, len(cand_topics_norm))
            topic_match = clamp_score(0.75 + 0.25 * coverage_ratio)
        else:
            topic_match = 0.0
    else:
        topic_match = 0.80

    # 3. Khớp từ khóa CV / từ khóa trọng tâm với khái niệm cốt lõi & từ khóa kỳ vọng
    target_terms = [
        term.strip().lower()
        for term in list(request.cv_skills) + list(request.focus_keywords)
        if term.strip()
    ]
    if target_terms:
        searchable_blob = " ".join(
            [candidate.question_text]
            + list(candidate.core_concepts)
            + list(candidate.expected_keywords)
            + [t.replace("_", " ") for t in candidate.topic_ids]
        ).lower()
        hits = sum(1 for term in target_terms if term in searchable_blob)
        keyword_match = clamp_score(hits / len(target_terms))
        metadata_score = 0.35 * position_match + 0.35 * topic_match + 0.30 * keyword_match
    else:
        metadata_score = 0.50 * position_match + 0.50 * topic_match

    # 4. Độ tương đồng ngữ nghĩa từ EmbeddingService / LocalEmbeddingIndex
    raw_sim = _safe_cosine(query_vector, candidate_vector)
    if raw_sim is None:
        return clamp_score(metadata_score), None

    semantic_score = clamp_score(raw_sim)
    combined = 0.55 * metadata_score + 0.45 * semantic_score
    return clamp_score(combined), semantic_score


def compute_novelty_score(
    candidate: CandidateQuestionInput,
    history: Sequence[HistoryQuestionInput],
    *,
    candidate_vector: Sequence[float] | None = None,
    history_vectors: dict[str, list[float]] | None = None,
) -> tuple[float, float]:
    """Tính điểm `Novelty` và độ tương đồng lớn nhất so với các câu hỏi ứng viên đã làm ở buổi trước."""
    if not history:
        return 1.0, 0.0

    cand_topics = {_normalize_code(t) for t in candidate.topic_ids}
    history_topics: set[str] = set()
    max_sim = 0.0
    weighted_sim_penalty = 0.0

    for item in history:
        history_topics.update(_normalize_code(t) for t in item.topic_ids)
        # Lịch sử càng mới (days_ago nhỏ) thì hệ số phạt lặp càng cao.
        recency_factor = 1.0 if item.days_ago is None else max(0.45, 1.0 - min(item.days_ago, 90) / 160.0)

        hist_vec = history_vectors.get(item.question_id) if history_vectors else None
        sim = _safe_cosine(candidate_vector, hist_vec)
        if sim is not None:
            sim_clamped = clamp_score(sim)
            if sim_clamped > max_sim:
                max_sim = sim_clamped
            # Chỉ phạt mạnh khi cosine similarity vượt mức nền (0.50 trở lên).
            normalized_excess = max(0.0, (sim_clamped - 0.50) / 0.50)
            weighted_sim_penalty = max(weighted_sim_penalty, normalized_excess * recency_factor)

    topic_overlap = (
        len(cand_topics & history_topics) / max(1, len(cand_topics))
        if (cand_topics and history_topics)
        else 0.0
    )

    if max_sim > 0.0:
        novelty = 1.0 - (0.75 * weighted_sim_penalty + 0.25 * topic_overlap)
    else:
        novelty = 1.0 - 0.50 * topic_overlap

    return clamp_score(novelty), round(max_sim, 4)


def compute_diversity_score(
    candidate: CandidateQuestionInput,
    selected_so_far: Sequence[CandidateQuestionInput],
    *,
    candidate_vector: Sequence[float] | None = None,
    selected_vectors: dict[str, list[float]] | None = None,
) -> tuple[float, float]:
    """Tính điểm `Diversity` (chủ đề/loại câu/nhận thức + MMR) so với tập câu đã chọn trong buổi."""
    if not selected_so_far:
        return 1.0, 0.0

    # 1. Đa dạng chủ đề (ưu tiên chủ đề chưa hoặc ít xuất hiện)
    topic_counts: dict[str, int] = {}
    type_counts: dict[str, int] = {}
    cognitive_counts: dict[str, int] = {}

    for item in selected_so_far:
        for topic in item.topic_ids:
            norm_topic = _normalize_code(topic)
            topic_counts[norm_topic] = topic_counts.get(norm_topic, 0) + 1
        type_counts[item.question_type] = type_counts.get(item.question_type, 0) + 1
        if item.cognitive_level:
            cognitive_counts[item.cognitive_level] = cognitive_counts.get(item.cognitive_level, 0) + 1

    cand_topics = [_normalize_code(t) for t in candidate.topic_ids]
    if cand_topics:
        topic_div_terms = [1.0 / (1.0 + topic_counts.get(topic, 0)) for topic in cand_topics]
        topic_diversity = sum(topic_div_terms) / len(topic_div_terms)
    else:
        topic_diversity = 0.65

    # 2. Đa dạng loại câu hỏi và mức độ nhận thức Bloom
    type_diversity = 1.0 / (1.0 + type_counts.get(candidate.question_type, 0))
    if candidate.cognitive_level:
        cognitive_diversity = 1.0 / (1.0 + cognitive_counts.get(candidate.cognitive_level, 0))
    else:
        cognitive_diversity = 0.70

    metadata_diversity = 0.50 * topic_diversity + 0.30 * type_diversity + 0.20 * cognitive_diversity

    # 3. MMR (Maximal Marginal Relevance): phạt theo độ tương đồng lớn nhất với câu đã chọn
    max_selected_sim = 0.0
    has_semantic_pair = False
    if candidate_vector is not None and selected_vectors:
        for item in selected_so_far:
            sel_vec = selected_vectors.get(item.question_id)
            sim = _safe_cosine(candidate_vector, sel_vec)
            if sim is not None:
                has_semantic_pair = True
                max_selected_sim = max(max_selected_sim, clamp_score(sim))

    if has_semantic_pair:
        mmr_diversity = clamp_score(1.0 - max_selected_sim)
        combined = 0.55 * metadata_diversity + 0.45 * mmr_diversity
    else:
        combined = metadata_diversity

    return clamp_score(combined), round(max_selected_sim, 4)


def compute_difficulty_fit_score(
    candidate: CandidateQuestionInput,
    target_level: ApplicableLevelLiteral,
) -> float:
    """Tính điểm `DifficultyFit` giữa `target_level` với `difficulty` và `applicable_levels`."""
    matrix_score = LEVEL_DIFFICULTY_MATRIX[target_level][candidate.difficulty]

    if not candidate.applicable_levels:
        level_match = 0.75
    elif target_level in candidate.applicable_levels:
        level_match = 1.0
    else:
        target_rank = LEVEL_ORDER[target_level]
        min_distance = min(abs(target_rank - LEVEL_ORDER[lvl]) for lvl in candidate.applicable_levels)
        level_match = max(0.15, 1.0 - 0.30 * min_distance)

    return clamp_score(0.55 * level_match + 0.45 * matrix_score)


def combine_weighted_score(
    components: ScoreComponents,
    weights: SelectorWeights,
) -> float:
    """Tổng hợp điểm cuối cùng theo công thức trọng số `0.35*R + 0.25*N + 0.20*D + 0.20*F`."""
    raw = (
        weights.relevance * components.relevance
        + weights.novelty * components.novelty
        + weights.diversity * components.diversity
        + weights.difficulty_fit * components.difficulty_fit
    )
    return round(clamp_score(raw), 4)
