"""Lõi thuật toán chọn câu hỏi Question Selector v1 (Tuần 4 — T4.8–T4.11).

Chức năng chính:
- Điều phối quy trình chọn câu hỏi gồm: Hard Filter (`APPROVED` theo `DEC-005`) -> Resolve Vector cục bộ
  (0 token LLM) -> Tính điểm 4 thành phần -> Chọn tuần tự (Sequential Greedy MMR) có hỗ trợ phân bổ
  tỷ lệ chủ đề -> Sắp xếp thứ tự phỏng vấn (`EASY -> MEDIUM -> HARD`).
- Tính độ phủ chủ đề (`topic_coverage`), phân bổ độ khó (`difficulty_distribution`) và sinh lý do chọn
  (`selection_reason`) minh bạch cho từng câu hỏi.
- Xử lý fallback có kiểm soát và phát đủ 4 nhóm cảnh báo chuẩn (`INSUFFICIENT_APPROVED_QUESTIONS`,
  `TOPIC_QUOTA_UNMET`, `DIFFICULTY_MISMATCH`, `POTENTIAL_CONTENT_REPETITION`) mà tuyệt đối không âm thầm
  nhét câu chưa duyệt hoặc lạc vị trí.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.pipelines.question_bank.index_store import LocalEmbeddingIndex
from app.pipelines.question_selector.filters import HardFilterResult, apply_hard_filters
from app.pipelines.question_selector.scoring import (
    LEVEL_DIFFICULTY_MATRIX,
    combine_weighted_score,
    compute_difficulty_fit_score,
    compute_diversity_score,
    compute_novelty_score,
    compute_relevance_score,
    resolve_question_vectors,
)
from app.schemas.common import PipelineMeta
from app.schemas.metadata import DifficultyLiteral
from app.schemas.selector import (
    CandidateQuestionInput,
    QuestionSelectionRequest,
    QuestionSelectionResponse,
    ScoreComponents,
    SelectedQuestionItem,
    SelectorWarning,
    TopicCoverageItem,
)
from app.services.embedding_service import EmbeddingService

SELECTOR_PIPELINE_VERSION = "question-selector-v1.0.0"

DIFFICULTY_SORT_RANK: dict[DifficultyLiteral, int] = {
    "EASY": 0,
    "MEDIUM": 1,
    "HARD": 2,
}

# Thứ tự cấp độ nhận thức Bloom tăng dần (nền tảng trước, thiết kế/đánh giá sau khi cùng độ khó).
COGNITIVE_SORT_RANK: dict[str, int] = {
    "REMEMBER": 0,
    "UNDERSTAND": 1,
    "APPLY": 2,
    "ANALYZE": 3,
    "EVALUATE": 4,
    "CREATE": 5,
}


@dataclass(frozen=True)
class _SelectedRecord:
    """Bản ghi nội bộ lưu câu hỏi đã chọn kèm điểm chi tiết và các độ tương đồng kiểm tra lặp."""

    candidate: CandidateQuestionInput
    final_score: float
    components: ScoreComponents
    max_history_sim: float
    max_selected_sim: float
    assigned_topic: str | None


def _normalize_code(value: str) -> str:
    """Chuẩn hóa mã chủ đề về chữ in hoa đã bỏ khoảng trắng thừa."""
    return value.strip().upper()


def compute_topic_quotas(
    request: QuestionSelectionRequest,
    required_topics: list[str],
) -> dict[str, int]:
    """Tính số câu mục tiêu (quota) cho từng chủ đề theo phương pháp Largest Remainder."""
    weights_map: dict[str, float] = {}
    if request.topic_distribution:
        for topic, ratio in request.topic_distribution.items():
            norm = _normalize_code(topic)
            weights_map[norm] = weights_map.get(norm, 0.0) + float(ratio)
    elif request.strategy == "TOPIC_RATIO" and required_topics:
        for topic in required_topics:
            weights_map[_normalize_code(topic)] = 1.0
    else:
        return {}

    total_weight = sum(weights_map.values())
    if total_weight <= 0:
        return {}

    exact = {
        topic: (weight / total_weight) * request.target_count
        for topic, weight in weights_map.items()
    }
    quotas = {topic: int(val) for topic, val in exact.items()}
    remainder_slots = request.target_count - sum(quotas.values())

    # Phân bổ phần dư theo thứ tự phần thập phân giảm dần (ổn định theo mã chủ đề nếu bằng nhau).
    sorted_remainders = sorted(
        exact.keys(),
        key=lambda topic: (-(exact[topic] - quotas[topic]), topic),
    )
    for topic in sorted_remainders[:remainder_slots]:
        quotas[topic] += 1

    return quotas


def _pick_matching_quota_topic(
    candidate: CandidateQuestionInput,
    remaining_quotas: dict[str, int],
) -> str | None:
    """Chọn 1 chủ đề đang còn thiếu quota mà câu hỏi đáp ứng (ưu tiên chủ đề còn thiếu nhiều nhất)."""
    cand_topics = [_normalize_code(t) for t in candidate.topic_ids]
    matching = [topic for topic in cand_topics if remaining_quotas.get(topic, 0) > 0]
    if not matching:
        return None
    matching.sort(key=lambda topic: (-remaining_quotas[topic], topic))
    return matching[0]


def _build_selection_reason(
    candidate: CandidateQuestionInput,
    components: ScoreComponents,
    request: QuestionSelectionRequest,
    assigned_topic: str | None,
) -> str:
    """Sinh câu giải thích ngắn gọn bằng tiếng Việt nêu rõ lý do chọn câu hỏi."""
    reasons: list[str] = []
    if assigned_topic:
        reasons.append(f"đáp ứng phân bổ chủ đề {assigned_topic}")
    elif candidate.topic_ids:
        reasons.append(f"phủ chủ đề {', '.join(candidate.topic_ids[:2])}")

    if components.relevance >= 0.75:
        reasons.append("độ liên quan ngữ nghĩa/metadata cao")
    if components.difficulty_fit >= 0.80:
        reasons.append(f"phù hợp cấp độ {request.target_level} ({candidate.difficulty})")
    if components.novelty >= 0.85 and request.history:
        reasons.append("mới so với lịch sử buổi trước")
    if components.diversity >= 0.75:
        reasons.append("tăng đa dạng nội dung trong buổi")

    if not reasons:
        reasons.append("đạt điểm tổng hợp tốt nhất trong tập ứng viên hợp lệ")
    return "Được chọn vì " + ", ".join(reasons) + "."


def _build_topic_coverage(
    selected_records: list[_SelectedRecord],
    topic_quotas: dict[str, int],
    required_topics: list[str],
) -> list[TopicCoverageItem]:
    """Tổng hợp thống kê độ phủ theo từng chủ đề từ tập câu hỏi đã chọn."""
    counts: dict[str, int] = {}
    display_names: dict[str, str] = {}

    for topic in required_topics:
        norm = _normalize_code(topic)
        display_names.setdefault(norm, topic)
        counts.setdefault(norm, 0)

    for norm_topic in topic_quotas:
        display_names.setdefault(norm_topic, norm_topic)
        counts.setdefault(norm_topic, 0)

    for rec in selected_records:
        for topic in rec.candidate.topic_ids:
            norm = _normalize_code(topic)
            display_names.setdefault(norm, topic)
            counts[norm] = counts.get(norm, 0) + 1

    total_selected = len(selected_records)
    coverage: list[TopicCoverageItem] = []
    for norm_topic in sorted(counts.keys()):
        sel_count = counts[norm_topic]
        ratio = round(sel_count / total_selected, 4) if total_selected > 0 else 0.0
        coverage.append(
            TopicCoverageItem(
                topic_id=display_names[norm_topic],
                selected_count=sel_count,
                target_count=topic_quotas.get(norm_topic),
                ratio=ratio,
            )
        )
    return coverage


def _build_difficulty_distribution(selected_records: list[_SelectedRecord]) -> dict[str, int]:
    """Đếm số lượng câu hỏi đã chọn theo 3 mức độ khó chuẩn `EASY`, `MEDIUM`, `HARD`."""
    dist: dict[str, int] = {"EASY": 0, "MEDIUM": 0, "HARD": 0}
    for rec in selected_records:
        dist[rec.candidate.difficulty] = dist.get(rec.candidate.difficulty, 0) + 1
    return dist


def _build_warnings(
    request: QuestionSelectionRequest,
    filter_result: HardFilterResult,
    selected_records: list[_SelectedRecord],
    topic_quotas: dict[str, int],
    topic_coverage: list[TopicCoverageItem],
) -> list[SelectorWarning]:
    """Kiểm tra và phát đủ 4 nhóm cảnh báo chuẩn của Question Selector v1."""
    warnings: list[SelectorWarning] = []
    stats = filter_result.stats
    selected_count = len(selected_records)

    # 1. Thiếu câu hỏi APPROVED hợp lệ so với target_count
    if selected_count < request.target_count:
        warnings.append(
            SelectorWarning(
                code="INSUFFICIENT_APPROVED_QUESTIONS",
                severity="WARNING",
                message=(
                    f"Chỉ chọn được {selected_count}/{request.target_count} câu hỏi APPROVED hợp lệ "
                    f"(đã loại {stats.rejected_unapproved} câu chưa duyệt, "
                    f"{stats.rejected_history} câu trùng lịch sử, "
                    f"{stats.rejected_position} câu khác vị trí)."
                ),
                details={
                    "requested_count": request.target_count,
                    "selected_count": selected_count,
                    "eligible_count": stats.eligible_count,
                    "rejected_unapproved": stats.rejected_unapproved,
                    "rejected_history": stats.rejected_history,
                    "rejected_position": stats.rejected_position,
                    "rejected_topic": stats.rejected_topic,
                    "rejected_difficulty": stats.rejected_difficulty,
                    "rejected_question_type": stats.rejected_question_type,
                },
            )
        )

    # 2. Một hoặc nhiều chủ đề không đủ số câu mục tiêu
    unmet_topics: list[dict[str, int | str]] = []
    if topic_quotas:
        cov_map = {_normalize_code(item.topic_id): item for item in topic_coverage}
        for norm_topic, target in topic_quotas.items():
            actual = cov_map[norm_topic].selected_count if norm_topic in cov_map else 0
            if actual < target:
                unmet_topics.append(
                    {
                        "topic_id": cov_map[norm_topic].topic_id if norm_topic in cov_map else norm_topic,
                        "target_count": target,
                        "selected_count": actual,
                    }
                )
    elif filter_result.required_topics:
        cov_map = {_normalize_code(item.topic_id): item for item in topic_coverage}
        for topic in filter_result.required_topics:
            norm_topic = _normalize_code(topic)
            actual = cov_map[norm_topic].selected_count if norm_topic in cov_map else 0
            if actual == 0:
                unmet_topics.append(
                    {
                        "topic_id": topic,
                        "target_count": 1,
                        "selected_count": 0,
                    }
                )

    if unmet_topics:
        topic_labels = ", ".join(
            f"{item['topic_id']} ({item['selected_count']}/{item['target_count']})"
            for item in unmet_topics
        )
        warnings.append(
            SelectorWarning(
                code="TOPIC_QUOTA_UNMET",
                severity="WARNING",
                message=f"Một số chủ đề không đủ câu hỏi APPROVED đạt mục tiêu: {topic_labels}.",
                details={"unmet_topics": unmet_topics},
            )
        )

    # 3. Không đáp ứng độ khó mong muốn hoặc lệch kỳ vọng của target_level
    low_fit_questions = [
        {
            "question_id": rec.candidate.question_id,
            "difficulty": rec.candidate.difficulty,
            "difficulty_fit": rec.components.difficulty_fit,
        }
        for rec in selected_records
        if rec.components.difficulty_fit < 0.65
    ]
    preferred_diffs = {
        diff
        for diff, score in LEVEL_DIFFICULTY_MATRIX[request.target_level].items()
        if score >= 0.75
    }
    has_preferred_diff = any(rec.candidate.difficulty in preferred_diffs for rec in selected_records)
    difficulty_filtered_shortage = (
        bool(request.allowed_difficulties)
        and stats.rejected_difficulty > 0
        and selected_count < request.target_count
    )

    if difficulty_filtered_shortage or low_fit_questions or (selected_count > 0 and not has_preferred_diff):
        warnings.append(
            SelectorWarning(
                code="DIFFICULTY_MISMATCH",
                severity="WARNING",
                message=(
                    f"Bộ câu hỏi chưa đáp ứng tối ưu độ khó mong muốn cho cấp độ {request.target_level} "
                    f"(có {len(low_fit_questions)} câu lệch độ khó, "
                    f"{stats.rejected_difficulty} câu bị loại do bộ lọc độ khó)."
                ),
                details={
                    "target_level": request.target_level,
                    "allowed_difficulties": list(request.allowed_difficulties),
                    "rejected_difficulty": stats.rejected_difficulty,
                    "low_fit_questions": low_fit_questions,
                    "has_preferred_difficulty": has_preferred_diff,
                },
            )
        )

    # 4. Nguy cơ lặp nội dung ngữ nghĩa với lịch sử hoặc ngay trong buổi hiện tại
    threshold = request.repetition_similarity_threshold
    repetitive_items: list[dict[str, float | str]] = []
    for rec in selected_records:
        if rec.max_history_sim >= threshold:
            repetitive_items.append(
                {
                    "question_id": rec.candidate.question_id,
                    "source": "HISTORY",
                    "similarity": rec.max_history_sim,
                }
            )
        if rec.max_selected_sim >= threshold:
            repetitive_items.append(
                {
                    "question_id": rec.candidate.question_id,
                    "source": "SESSION",
                    "similarity": rec.max_selected_sim,
                }
            )

    if repetitive_items:
        qids = ", ".join(sorted({str(item["question_id"]) for item in repetitive_items}))
        warnings.append(
            SelectorWarning(
                code="POTENTIAL_CONTENT_REPETITION",
                severity="WARNING",
                message=(
                    f"Phát hiện nguy cơ lặp nội dung ngữ nghĩa (similarity >= {threshold:.2f}) "
                    f"ở các câu hỏi: {qids}."
                ),
                details={
                    "threshold": threshold,
                    "items": repetitive_items,
                },
            )
        )

    return warnings


def sort_selected_records(
    records: list[_SelectedRecord],
    sort_order: str,
) -> list[_SelectedRecord]:
    """Sắp xếp danh sách câu hỏi đã chọn theo độ khó -> cấp độ nhận thức tăng dần hoặc điểm giảm dần."""
    if sort_order == "SCORE_DESC":
        return sorted(
            records,
            key=lambda rec: (-rec.final_score, rec.candidate.question_id),
        )
    return sorted(
        records,
        key=lambda rec: (
            DIFFICULTY_SORT_RANK[rec.candidate.difficulty],
            COGNITIVE_SORT_RANK.get(rec.candidate.cognitive_level or "", 99),
            -rec.final_score,
            rec.candidate.question_id,
        ),
    )


class QuestionSelector:
    """Lõi thuật toán Question Selector v1 kết hợp Hard Filter, 4-component Scoring và MMR tuần tự."""

    def __init__(
        self,
        *,
        embedding_service: EmbeddingService | None = None,
        embedding_index: LocalEmbeddingIndex | None = None,
        pipeline_version: str = SELECTOR_PIPELINE_VERSION,
    ) -> None:
        """Khởi tạo QuestionSelector với EmbeddingService và LocalEmbeddingIndex tùy chọn (0 token LLM)."""
        self.embedding_service = embedding_service
        self.embedding_index = embedding_index
        self.pipeline_version = pipeline_version

    def _resolve_model_version(self) -> str:
        """Trả về chuỗi phiên bản model phục vụ trường `meta.model_version` theo hợp đồng kiến trúc."""
        if self.embedding_service is not None:
            return self.embedding_service.model_name
        if self.embedding_index is not None:
            return self.embedding_index.model_name
        return "metadata-only"

    def select(self, request: QuestionSelectionRequest) -> QuestionSelectionResponse:
        """Thực thi toàn bộ quy trình lọc, chấm điểm, chọn tuần tự, sắp xếp và phát cảnh báo."""
        # Bước 1: Hard Filter bắt buộc APPROVED (DEC-005) + metadata + loại trùng history.
        filter_result = apply_hard_filters(request)
        eligible = filter_result.eligible
        required_topics = filter_result.required_topics

        # Bước 2: Tra cứu / sinh vector cục bộ (0 token LLM).
        query_vector, candidate_vectors, history_vectors = resolve_question_vectors(
            request,
            eligible,
            required_topics,
            embedding_service=self.embedding_service,
            embedding_index=self.embedding_index,
        )

        # Bước 3: Tiền tính 3 thành phần tĩnh (Relevance, Novelty, DifficultyFit) cho từng ứng viên.
        static_scores: dict[str, tuple[float, float, float, float]] = {}
        for cand in eligible:
            cand_vec = candidate_vectors.get(cand.question_id)
            relevance, _ = compute_relevance_score(
                cand,
                request,
                required_topics,
                query_vector=query_vector,
                candidate_vector=cand_vec,
            )
            novelty, max_hist_sim = compute_novelty_score(
                cand,
                request.history,
                candidate_vector=cand_vec,
                history_vectors=history_vectors,
            )
            difficulty_fit = compute_difficulty_fit_score(cand, request.target_level)
            static_scores[cand.question_id] = (
                round(relevance, 4),
                round(novelty, 4),
                round(difficulty_fit, 4),
                max_hist_sim,
            )

        # Bước 4: Tính quota phân bổ chủ đề (nếu có) và chọn tuần tự cập nhật Diversity/MMR từng lượt.
        topic_quotas = compute_topic_quotas(request, required_topics)
        remaining_quotas = dict(topic_quotas)

        remaining_candidates = list(eligible)
        selected_records: list[_SelectedRecord] = []
        selected_candidates: list[CandidateQuestionInput] = []

        target_slots = min(request.target_count, len(remaining_candidates))
        for _ in range(target_slots):
            # Ưu tiên pool ứng viên thỏa mãn chủ đề còn thiếu quota; nếu không có thì fallback an toàn.
            if any(quota > 0 for quota in remaining_quotas.values()):
                quota_pool = [
                    cand
                    for cand in remaining_candidates
                    if _pick_matching_quota_topic(cand, remaining_quotas) is not None
                ]
                active_pool = quota_pool if quota_pool else remaining_candidates
            else:
                active_pool = remaining_candidates

            best_record: _SelectedRecord | None = None
            best_sort_key: tuple[float, float, float, str] | None = None

            for cand in active_pool:
                relevance, novelty, difficulty_fit, max_hist_sim = static_scores[cand.question_id]
                diversity, max_sel_sim = compute_diversity_score(
                    cand,
                    selected_candidates,
                    candidate_vector=candidate_vectors.get(cand.question_id),
                    selected_vectors=candidate_vectors,
                )
                components = ScoreComponents(
                    relevance=relevance,
                    novelty=novelty,
                    diversity=round(diversity, 4),
                    difficulty_fit=difficulty_fit,
                )
                final_score = combine_weighted_score(components, request.weights)
                assigned_topic = _pick_matching_quota_topic(cand, remaining_quotas)

                # Tie-break deterministic: điểm tổng cao hơn -> relevance cao hơn -> difficulty_fit -> ID nhỏ hơn.
                sort_key = (final_score, relevance, difficulty_fit, cand.question_id)
                if best_sort_key is None or (
                    sort_key[:3] > best_sort_key[:3]
                    or (sort_key[:3] == best_sort_key[:3] and sort_key[3] < best_sort_key[3])
                ):
                    best_sort_key = sort_key
                    best_record = _SelectedRecord(
                        candidate=cand,
                        final_score=final_score,
                        components=components,
                        max_history_sim=max_hist_sim,
                        max_selected_sim=max_sel_sim,
                        assigned_topic=assigned_topic,
                    )

            if best_record is None:  # pragma: no cover - phòng thủ khi pool rỗng
                break

            selected_records.append(best_record)
            selected_candidates.append(best_record.candidate)
            remaining_candidates = [
                cand
                for cand in remaining_candidates
                if cand.question_id != best_record.candidate.question_id
            ]
            if best_record.assigned_topic and remaining_quotas.get(best_record.assigned_topic, 0) > 0:
                remaining_quotas[best_record.assigned_topic] -= 1

        # Bước 5: Sắp xếp thứ tự trình bày câu hỏi (`EASY -> MEDIUM -> HARD` mặc định).
        ordered_records = sort_selected_records(selected_records, request.sort_order)
        selected_items = [
            SelectedQuestionItem(
                order=idx,
                question_id=rec.candidate.question_id,
                question_text=rec.candidate.question_text,
                position_ids=list(rec.candidate.position_ids),
                topic_ids=list(rec.candidate.topic_ids),
                question_type=rec.candidate.question_type,
                difficulty=rec.candidate.difficulty,
                cognitive_level=rec.candidate.cognitive_level,
                final_score=rec.final_score,
                score_components=rec.components,
                selection_reason=_build_selection_reason(
                    rec.candidate,
                    rec.components,
                    request,
                    rec.assigned_topic,
                ),
            )
            for idx, rec in enumerate(ordered_records, start=1)
        ]

        # Bước 6: Tổng hợp độ phủ chủ đề, phân bổ độ khó và 4 nhóm cảnh báo.
        topic_coverage = _build_topic_coverage(ordered_records, topic_quotas, required_topics)
        difficulty_distribution = _build_difficulty_distribution(ordered_records)
        warnings = _build_warnings(
            request,
            filter_result,
            ordered_records,
            topic_quotas,
            topic_coverage,
        )

        return QuestionSelectionResponse(
            selected_questions=selected_items,
            topic_coverage=topic_coverage,
            difficulty_distribution=difficulty_distribution,
            total_candidates=filter_result.stats.total_candidates,
            eligible_candidates=filter_result.stats.eligible_count,
            warnings=warnings,
            meta=PipelineMeta(
                model_version=self._resolve_model_version(),
                pipeline_version=self.pipeline_version,
            ),
        )
