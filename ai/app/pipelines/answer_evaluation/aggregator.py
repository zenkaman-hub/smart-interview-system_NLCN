"""Bộ tổng hợp điểm tất định (Deterministic Score Aggregator) bằng Python (`DEC-007`).

Chức năng chính:
- Quy đổi thang điểm rời rạc `0–4` từ LLM sang thang `0–100` (`score * 25.0`).
- Tự tính `content_score`, `relevance_score`, `keyword_score`, `completeness_score` và `final_score`
  theo đúng trọng số rubric (tuyệt đối không để LLM tự cộng).
- Đảm bảo chuẩn hóa `concept_checks` đối chiếu đầy đủ `core_concepts` của câu hỏi snapshot.
- Tổng hợp tách biệt Khối 2 (`DeliveryMetricsBlock`) trung tính từ `audio_metrics` (không suy diễn tính cách)
  và Khối 3 (`CommunicationFeedbackBlock`) không chứa `personality_label`.
"""

from __future__ import annotations

from app.pipelines.answer_evaluation.precheck import PrecheckResult
from app.pipelines.answer_evaluation.rubrics import PROMPT_VERSION, RubricTemplate
from app.pipelines.answer_evaluation.semantic_check import SemanticCheckResult
from app.schemas.common import PipelineMeta
from app.schemas.evaluation import (
    AnswerEvaluationRequest,
    AnswerEvaluationResponseData,
    AudioMetricsInput,
    CommunicationFeedbackBlock,
    ConceptCheckItem,
    ContentEvaluationBlock,
    CriterionScoreItem,
    DeliveryMetricsBlock,
    RawLlmEvaluationOutput,
)

PIPELINE_VERSION = "answer-evaluation-v1.0.0"

# Bảng quy đổi cố định thang rời rạc 0–4 -> 0–100 theo DEC-007
DISCRETE_TO_100_MAP: dict[int, float] = {
    0: 0.0,
    1: 25.0,
    2: 50.0,
    3: 75.0,
    4: 100.0,
}


def convert_discrete_to_100(score_0_4: int) -> float:
    """Quy đổi điểm rời rạc `0–4` sang thang `0–100` một cách tất định."""
    clamped = max(0, min(4, int(score_0_4)))
    return DISCRETE_TO_100_MAP[clamped]


def _clamp_score(value: float) -> float:
    """Kẹp điểm số trong đoạn `[0.0, 100.0]` và làm tròn 2 chữ số thập phân."""
    return round(max(0.0, min(100.0, float(value))), 2)


def _clean_list(items: list[str]) -> list[str]:
    """Loại bỏ chuỗi rỗng và trùng lặp khi chuẩn hóa danh sách nhận xét/bằng chứng."""
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in items:
        item = raw.strip()
        key = item.lower()
        if item and key not in seen:
            seen.add(key)
            cleaned.append(item)
    return cleaned


def reconcile_concept_checks(
    expected_concepts: list[str],
    raw_checks: list[ConceptCheckItem],
) -> list[ConceptCheckItem]:
    """Đối chiếu `concept_checks` từ LLM với danh sách `core_concepts` snapshot (không bỏ sót khái niệm)."""
    raw_by_key: dict[str, ConceptCheckItem] = {}
    for item in raw_checks:
        key = item.concept.strip().lower()
        if key and key not in raw_by_key:
            evidence = None if item.status == "MISSING" else (item.evidence.strip() if item.evidence else None)
            raw_by_key[key] = ConceptCheckItem(
                concept=item.concept.strip(),
                status=item.status,
                evidence=evidence or None,
            )

    if not expected_concepts:
        return list(raw_by_key.values())

    reconciled: list[ConceptCheckItem] = []
    for concept in expected_concepts:
        key = concept.strip().lower()
        matched = raw_by_key.get(key)
        if matched is not None:
            reconciled.append(
                ConceptCheckItem(
                    concept=concept,
                    status=matched.status,
                    evidence=matched.evidence,
                )
            )
        else:
            reconciled.append(
                ConceptCheckItem(
                    concept=concept,
                    status="MISSING",
                    evidence=None,
                )
            )
    return reconciled


def _compute_concept_coverage_score(concept_checks: list[ConceptCheckItem]) -> float | None:
    """Tính tỷ lệ bao phủ `core_concepts` (COVERED=1.0, PARTIAL=0.5, MISSING=0.0) thang `0–100`."""
    if not concept_checks:
        return None
    points = 0.0
    for item in concept_checks:
        if item.status == "COVERED":
            points += 1.0
        elif item.status == "PARTIAL":
            points += 0.5
    return _clamp_score((points / len(concept_checks)) * 100.0)


def build_delivery_metrics_block(
    audio_metrics: AudioMetricsInput | None,
) -> tuple[DeliveryMetricsBlock, list[str]]:
    """Tổng hợp Khối 2 (`DeliveryMetricsBlock`) trung tính từ dữ liệu âm thanh Tuần 6 (`DEC-003`)."""
    if audio_metrics is None:
        return (
            DeliveryMetricsBlock(
                available=False,
                observations=[
                    "Không có dữ liệu phân tích âm thanh kèm theo; chỉ đánh giá nội dung dựa trên transcript."
                ],
            ),
            [],
        )

    numeric_fields = (
        audio_metrics.wpm,
        audio_metrics.audio_duration_sec,
        audio_metrics.speech_duration_sec,
        audio_metrics.silence_ratio,
        audio_metrics.long_pause_count,
        audio_metrics.long_pause_duration_sec,
        audio_metrics.filler_word_count,
        audio_metrics.filler_word_ratio,
        audio_metrics.pitch_mean_hz,
        audio_metrics.pitch_std_hz,
        audio_metrics.rms_mean,
        audio_metrics.rms_std,
    )
    has_any_metric = any(val is not None for val in numeric_fields)

    observations: list[str] = []
    warnings: list[str] = list(audio_metrics.warnings)

    if audio_metrics.wpm is not None:
        if audio_metrics.wpm < 95.0:
            observations.append(
                f"Tốc độ nói ở mức chậm ({audio_metrics.wpm:.1f} từ/phút); có thể tăng nhịp độ vừa phải để câu trả lời gọn hơn."
            )
        elif audio_metrics.wpm > 185.0:
            observations.append(
                f"Tốc độ nói khá nhanh ({audio_metrics.wpm:.1f} từ/phút); nên giảm nhẹ tốc độ ở các ý kỹ thuật quan trọng."
            )
        else:
            observations.append(f"Tốc độ nói ở mức ổn định ({audio_metrics.wpm:.1f} từ/phút).")

    if audio_metrics.silence_ratio is not None:
        pct = audio_metrics.silence_ratio * 100.0
        if audio_metrics.silence_ratio >= 0.40:
            observations.append(
                f"Tỷ lệ khoảng lặng tương đối cao ({pct:.1f}% tổng thời lượng ghi âm)."
            )
        else:
            observations.append(f"Tỷ lệ khoảng lặng ở mức kiểm soát ({pct:.1f}%).")

    if audio_metrics.long_pause_count is not None and audio_metrics.long_pause_count > 0:
        if audio_metrics.long_pause_duration_sec is not None:
            observations.append(
                f"Ghi nhận {audio_metrics.long_pause_count} lần ngập ngừng dài "
                f"(tổng {audio_metrics.long_pause_duration_sec:.1f} giây)."
            )
        else:
            observations.append(f"Ghi nhận {audio_metrics.long_pause_count} lần ngập ngừng dài.")

    if audio_metrics.filler_word_count is not None:
        if audio_metrics.filler_word_ratio is not None:
            observations.append(
                f"Số từ đệm ghi nhận: {audio_metrics.filler_word_count} "
                f"(mật độ {audio_metrics.filler_word_ratio * 100.0:.1f}%)."
            )
        else:
            observations.append(f"Số từ đệm ghi nhận: {audio_metrics.filler_word_count}.")

    if not observations and has_any_metric:
        observations.append("Đã ghi nhận các chỉ số âm thanh cơ bản tách biệt với điểm chuyên môn.")
    elif not has_any_metric:
        observations.append("Dữ liệu âm thanh không đủ để trích xuất chỉ số trình bày.")
        warnings.append("AUDIO_METRICS_EMPTY")

    block = DeliveryMetricsBlock(
        available=has_any_metric,
        wpm=audio_metrics.wpm,
        audio_duration_sec=audio_metrics.audio_duration_sec,
        speech_duration_sec=audio_metrics.speech_duration_sec,
        silence_ratio=audio_metrics.silence_ratio,
        long_pause_count=audio_metrics.long_pause_count,
        long_pause_duration_sec=audio_metrics.long_pause_duration_sec,
        filler_word_count=audio_metrics.filler_word_count,
        filler_word_ratio=audio_metrics.filler_word_ratio,
        pitch_mean_hz=audio_metrics.pitch_mean_hz,
        pitch_std_hz=audio_metrics.pitch_std_hz,
        rms_mean=audio_metrics.rms_mean,
        rms_std=audio_metrics.rms_std,
        observations=observations,
    )
    return block, warnings


def build_gate_shortcircuit_response(
    request: AnswerEvaluationRequest,
    precheck: PrecheckResult,
    rubric: RubricTemplate,
) -> AnswerEvaluationResponseData:
    """Tạo kết quả `0 điểm` (0 token LLM) khi Pre-check Gate phân loại `SKIP` hoặc `CLARIFY`."""
    delivery_block, audio_warnings = build_delivery_metrics_block(request.audio_metrics)
    concept_checks = [
        ConceptCheckItem(concept=concept, status="MISSING", evidence=None)
        for concept in request.core_concepts
    ]

    if precheck.decision == "CLARIFY":
        improvement_msg = "Ứng viên cần xác nhận lại câu hỏi và trình bày nội dung trả lời đầy đủ."
        comm_feedback = CommunicationFeedbackBlock(
            structure_feedback="Chưa có nội dung trả lời do ứng viên đang yêu cầu làm rõ câu hỏi.",
            coherence_feedback="Chưa đủ dữ liệu đánh giá độ mạch lạc.",
            professional_tone_feedback="Ứng viên chủ động xác nhận lại yêu cầu câu hỏi trước khi trả lời.",
            evidence=[precheck.normalized_transcript] if precheck.normalized_transcript else [],
        )
    else:
        improvement_msg = "Cần ôn tập lại các khái niệm cốt lõi và chuẩn bị dàn ý ngắn gọn cho câu hỏi này."
        comm_feedback = CommunicationFeedbackBlock(
            structure_feedback="Không có đủ nội dung trả lời để đánh giá cấu trúc trình bày.",
            coherence_feedback="Không có đủ nội dung trả lời để đánh giá tính mạch lạc.",
            professional_tone_feedback="Chưa đủ dữ liệu ngôn ngữ giao tiếp từ câu trả lời.",
            evidence=[precheck.normalized_transcript] if precheck.normalized_transcript else [],
        )

    content_block = ContentEvaluationBlock(
        content_score=0.0,
        relevance_score=0.0,
        keyword_score=0.0,
        completeness_score=0.0,
        final_score=0.0,
        criteria_scores=[
            CriterionScoreItem(
                criterion_key=spec.key,
                criterion_name=spec.name,
                score_0_4=0,
                score_0_100=0.0,
                weight=spec.weight,
                justification=precheck.reason or "Không đủ nội dung để chấm điểm.",
            )
            for spec in rubric.criteria
        ],
        concept_checks=concept_checks,
        evidence=[],
        strengths=[],
        improvements=[improvement_msg],
        semantic_relevance_score=None,
        semantic_relevance_signal="UNAVAILABLE",
        is_follow_up=request.is_follow_up,
        include_in_main_average=rubric.include_in_main_average,
    )

    return AnswerEvaluationResponseData(
        session_mode=request.session_mode,
        question_id=request.question_id,
        gate_decision=precheck.decision,
        gate_reason=precheck.reason,
        content_evaluation=content_block,
        delivery_metrics=delivery_block,
        communication_feedback=comm_feedback,
        warnings=_clean_list(list(precheck.warnings) + audio_warnings),
        meta=PipelineMeta(
            model_version="precheck-gate-python",
            pipeline_version=PIPELINE_VERSION,
            prompt_version=PROMPT_VERSION,
            rubric_version=rubric.version,
        ),
    )


def aggregate_evaluation_result(
    request: AnswerEvaluationRequest,
    precheck: PrecheckResult,
    rubric: RubricTemplate,
    raw_llm: RawLlmEvaluationOutput,
    *,
    model_used: str,
    semantic_result: SemanticCheckResult | None = None,
    extra_warnings: list[str] | None = None,
) -> AnswerEvaluationResponseData:
    """Quy đổi điểm `0–4` -> `0–100`, tự tính `final_score` theo trọng số và lắp ráp 3 khối đầu ra."""
    raw_score_map = {
        item.criterion_key.strip().lower(): item for item in raw_llm.criteria_scores
    }

    criteria_items: list[CriterionScoreItem] = []
    score_by_key: dict[str, float] = {}
    weighted_sum = 0.0

    for spec in rubric.criteria:
        raw_item = raw_score_map[spec.key]
        converted = convert_discrete_to_100(raw_item.score_0_4)
        score_by_key[spec.key] = converted
        weighted_sum += converted * spec.weight
        criteria_items.append(
            CriterionScoreItem(
                criterion_key=spec.key,
                criterion_name=spec.name,
                score_0_4=raw_item.score_0_4,
                score_0_100=converted,
                weight=spec.weight,
                justification=raw_item.justification.strip(),
            )
        )

    final_score = _clamp_score(weighted_sum)
    concept_checks = reconcile_concept_checks(request.core_concepts, raw_llm.concept_checks)

    # Ánh xạ 4 chỉ số thành phần chuẩn của DEC-007 theo từng rubric
    if rubric.version == "follow_up-v1":
        relevance_score = _clamp_score(score_by_key["relevance"])
        content_score = _clamp_score(score_by_key["accuracy"])
        completeness_score = _clamp_score(score_by_key["depth"])
        concept_coverage = _compute_concept_coverage_score(concept_checks)
        keyword_score = concept_coverage if concept_coverage is not None else content_score
    else:
        content_score = _clamp_score(score_by_key["content"])
        relevance_score = _clamp_score(score_by_key["relevance"])
        keyword_score = _clamp_score(score_by_key["keyword"])
        completeness_score = _clamp_score(score_by_key["completeness"])

    content_block = ContentEvaluationBlock(
        content_score=content_score,
        relevance_score=relevance_score,
        keyword_score=keyword_score,
        completeness_score=completeness_score,
        final_score=final_score,
        criteria_scores=criteria_items,
        concept_checks=concept_checks,
        evidence=_clean_list(raw_llm.evidence),
        strengths=_clean_list(raw_llm.strengths),
        improvements=_clean_list(raw_llm.improvements),
        semantic_relevance_score=(
            semantic_result.similarity_score if semantic_result is not None else None
        ),
        semantic_relevance_signal=(
            semantic_result.signal if semantic_result is not None else "UNAVAILABLE"
        ),
        is_follow_up=request.is_follow_up,
        include_in_main_average=rubric.include_in_main_average,
    )

    delivery_block, audio_warnings = build_delivery_metrics_block(request.audio_metrics)

    comm_raw = raw_llm.communication_feedback
    communication_block = CommunicationFeedbackBlock(
        structure_feedback=comm_raw.structure_feedback.strip(),
        coherence_feedback=comm_raw.coherence_feedback.strip(),
        professional_tone_feedback=comm_raw.professional_tone_feedback.strip(),
        evidence=_clean_list(comm_raw.evidence),
    )

    all_warnings: list[str] = list(precheck.warnings) + audio_warnings
    if semantic_result is not None and semantic_result.warning:
        all_warnings.append(semantic_result.warning)
    if extra_warnings:
        all_warnings.extend(extra_warnings)

    return AnswerEvaluationResponseData(
        session_mode=request.session_mode,
        question_id=request.question_id,
        gate_decision=precheck.decision,
        gate_reason=precheck.reason,
        content_evaluation=content_block,
        delivery_metrics=delivery_block,
        communication_feedback=communication_block,
        warnings=_clean_list(all_warnings),
        meta=PipelineMeta(
            model_version=model_used,
            pipeline_version=PIPELINE_VERSION,
            prompt_version=PROMPT_VERSION,
            rubric_version=rubric.version,
        ),
    )
