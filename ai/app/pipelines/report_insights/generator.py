"""Pipeline tổng hợp báo cáo phiên phỏng vấn Report Insights (`DEC-007`, Tuần 7).

Chức năng chính:
- Tự tính điểm trung bình câu hỏi chính (`main_question_average_score`) và câu hỏi đào sâu
  (`follow_up_average_score`) bằng Python, tuyệt đối không trộn câu follow-up vào điểm trung bình câu chính.
- Tổng hợp điểm mạnh, điểm yếu, lộ trình ôn tập (`study_roadmap`), nhận xét trình bày và giao tiếp
  từ danh sách kết quả đã chấm thông qua `LLMClient` Adapter (`temperature = 0.0`).
- Tuyệt đối không chỉnh sửa điểm số đã chấm và không suy diễn `personality_label`.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from pydantic import ValidationError

from app.core.exceptions import AppException
from app.schemas.common import PipelineMeta
from app.schemas.evaluation import (
    EvaluatedAnswerSummaryInput,
    RawLlmReportInsightsOutput,
    ReportInsightsRequest,
    ReportInsightsResponseData,
    StudyRoadmapItem,
)
from app.services.llm_client import BaseLLMClient, LLMResponse

logger = logging.getLogger("app.pipelines.report_insights.generator")

REPORT_PIPELINE_VERSION = "report-insights-v1.0.0"
REPORT_PROMPT_VERSION = "report-insights-prompt-v1.0.0"
MAX_REPORT_REPAIR_ATTEMPTS = 1
DEFAULT_REPORT_MAX_TOKENS = 1400


@dataclass(frozen=True)
class SessionScoreStats:
    """Thống kê điểm số tất định do Python tính trực tiếp từ danh sách câu trả lời đã chấm."""

    total_questions: int
    main_question_count: int
    follow_up_question_count: int
    skipped_count: int
    answered_count: int
    main_question_average_score: float
    follow_up_average_score: float | None
    missing_concepts: tuple[str, ...]
    partial_concepts: tuple[str, ...]


def compute_session_score_stats(
    evaluated_answers: list[EvaluatedAnswerSummaryInput],
) -> SessionScoreStats:
    """Tính thống kê điểm trung bình câu chính & follow-up tách biệt bằng Python (không sửa điểm)."""
    main_scores: list[float] = []
    follow_up_scores: list[float] = []
    skipped_count = 0
    answered_count = 0
    missing_concepts: list[str] = []
    partial_concepts: list[str] = []
    seen_missing: set[str] = set()
    seen_partial: set[str] = set()

    for item in evaluated_answers:
        if item.gate_decision == "ANSWER":
            answered_count += 1
        else:
            skipped_count += 1

        is_follow_up = item.is_follow_up or (not item.content_evaluation.include_in_main_average)
        if is_follow_up:
            follow_up_scores.append(item.content_evaluation.final_score)
        else:
            main_scores.append(item.content_evaluation.final_score)

        for check in item.content_evaluation.concept_checks:
            key = check.concept.strip().lower()
            if not key:
                continue
            if check.status == "MISSING" and key not in seen_missing:
                seen_missing.add(key)
                missing_concepts.append(check.concept.strip())
            elif check.status == "PARTIAL" and key not in seen_partial:
                seen_partial.add(key)
                partial_concepts.append(check.concept.strip())

    main_avg = round(sum(main_scores) / len(main_scores), 2) if main_scores else 0.0
    follow_up_avg = (
        round(sum(follow_up_scores) / len(follow_up_scores), 2)
        if follow_up_scores
        else None
    )

    return SessionScoreStats(
        total_questions=len(evaluated_answers),
        main_question_count=len(main_scores),
        follow_up_question_count=len(follow_up_scores),
        skipped_count=skipped_count,
        answered_count=answered_count,
        main_question_average_score=main_avg,
        follow_up_average_score=follow_up_avg,
        missing_concepts=tuple(missing_concepts),
        partial_concepts=tuple(partial_concepts),
    )


def _build_static_report_system_prompt() -> str:
    """Tạo system prompt tĩnh cho tác vụ Report Insights (tối ưu Prompt Caching theo `DEC-006`)."""
    return (
        "Bạn là Chuyên gia Cố vấn Phỏng vấn CNTT.\n"
        "Nhiệm vụ: Tổng hợp báo cáo phản hồi cho cả phiên phỏng vấn từ danh sách kết quả ĐÃ ĐƯỢC CHẤM ĐIỂM.\n\n"
        "QUY TẮC BẮT BUỘC:\n"
        "1. TUYỆT ĐỐI KHÔNG thay đổi, chấm lại hoặc phủ nhận bất kỳ điểm số nào đã được tính sẵn.\n"
        "2. Giữ tách biệt 3 góc nhìn theo DEC-007 & DEC-003: (a) Chuyên môn, (b) Chỉ số trình bày âm thanh, "
        "(c) Giao tiếp & mạch lạc. TUYỆT ĐỐI KHÔNG suy diễn tính cách hay tâm lý (`personality_label`).\n"
        "3. Lộ trình ôn tập (`study_roadmap`) phải bám sát các khái niệm `MISSING` / `PARTIAL` và các câu điểm thấp, "
        "xếp độ ưu tiên `HIGH`, `MEDIUM`, `LOW` kèm hành động thực tế.\n"
        "4. Mọi nhận xét phải dựa trên dữ liệu đầu vào, ngắn gọn, mang tính xây dựng bằng tiếng Việt.\n"
        "5. NGÔN NGỮ & CHỐNG LỘ TÊN BIẾN KỸ THUẬT: Viết 100% bằng TIẾNG VIỆT tự nhiên dành cho người dùng cuối "
        "(chỉ giữ nguyên tên thuật ngữ CNTT chuyên ngành). TUYỆT ĐỐI KHÔNG viết cả câu bằng tiếng Anh và "
        "TUYỆT ĐỐI KHÔNG nhắc tên biến/key JSON nội bộ trong nội dung phản hồi (CẤM xuất hiện các từ như "
        "`missing_concepts_across_session`, `partial_concepts_across_session`, `score_summary_locked`, "
        "`evaluated_answers`, `gate_decision`, `delivery_metrics`, `component_scores`, `study_roadmap`). "
        "Thay vì nhắc tên biến, hãy liệt kê trực tiếp tên các khái niệm/chủ đề cụ thể cần ôn tập.\n\n"
        "ĐỊNH DẠNG ĐẦU RA: Trả về DUY NHẤT một đối tượng JSON hợp lệ:\n"
        "{\n"
        '  "overall_summary": "tóm tắt tổng quan phiên phỏng vấn",\n'
        '  "strengths": ["điểm mạnh nổi bật 1"],\n'
        '  "weaknesses": ["điểm yếu / lỗ hổng kiến thức 1"],\n'
        '  "study_roadmap": [\n'
        "    {\n"
        '      "topic_or_concept": "tên chủ đề hoặc khái niệm cần ôn",\n'
        '      "priority": "HIGH|MEDIUM|LOW",\n'
        '      "reason": "lý do cần ưu tiên dựa trên kết quả chấm",\n'
        '      "recommended_actions": ["hành động ôn tập cụ thể 1"]\n'
        "    }\n"
        "  ],\n"
        '  "delivery_summary": "tóm tắt trung tính các chỉ số trình bày âm thanh (nếu có)",\n'
        '  "communication_summary": "tóm tắt về cấu trúc trình bày, độ mạch lạc và ngôn ngữ giao tiếp"\n'
        "}"
    )


def _build_dynamic_report_user_prompt(
    request: ReportInsightsRequest,
    stats: SessionScoreStats,
) -> str:
    """Tạo user prompt động tóm tắt gọn các kết quả đã chấm để tiết kiệm token LLM."""
    compact_answers: list[dict[str, object]] = []
    for idx, ans in enumerate(request.evaluated_answers, start=1):
        ce = ans.content_evaluation
        item_dict: dict[str, object] = {
            "index": idx,
            "question_text": ans.question_text[:260],
            "question_type": ans.question_type,
            "topic": ans.topic,
            "is_follow_up": ans.is_follow_up,
            "gate_decision": ans.gate_decision,
            "final_score": ce.final_score,
            "component_scores": {
                "content": ce.content_score,
                "relevance": ce.relevance_score,
                "keyword": ce.keyword_score,
                "completeness": ce.completeness_score,
            },
            "missing_concepts": [c.concept for c in ce.concept_checks if c.status == "MISSING"],
            "partial_concepts": [c.concept for c in ce.concept_checks if c.status == "PARTIAL"],
            "strengths": ce.strengths[:3],
            "improvements": ce.improvements[:3],
        }
        if ans.delivery_metrics is not None and ans.delivery_metrics.available:
            item_dict["delivery"] = {
                "wpm": ans.delivery_metrics.wpm,
                "silence_ratio": ans.delivery_metrics.silence_ratio,
                "filler_word_count": ans.delivery_metrics.filler_word_count,
                "observations": ans.delivery_metrics.observations[:2],
            }
        if ans.communication_feedback is not None:
            item_dict["communication"] = {
                "structure": ans.communication_feedback.structure_feedback[:200],
                "coherence": ans.communication_feedback.coherence_feedback[:200],
            }
        compact_answers.append(item_dict)

    payload = {
        "session_mode": request.session_mode,
        "position": request.position or "UNSPECIFIED",
        "target_level": request.target_level or "UNSPECIFIED",
        "score_summary_locked": {
            "total_questions": stats.total_questions,
            "main_question_count": stats.main_question_count,
            "follow_up_question_count": stats.follow_up_question_count,
            "skipped_count": stats.skipped_count,
            "main_question_average_score": stats.main_question_average_score,
            "follow_up_average_score": stats.follow_up_average_score,
        },
        "missing_concepts_across_session": list(stats.missing_concepts[:12]),
        "partial_concepts_across_session": list(stats.partial_concepts[:12]),
        "evaluated_answers": compact_answers,
    }
    return (
        "DỮ LIỆU KẾT QUẢ PHIÊN PHỎNG VẤN ĐÃ CHẤM (KHÔNG ĐƯỢC SỬA ĐIỂM):\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}\n\n"
        "Hãy tổng hợp điểm mạnh, điểm yếu và lộ trình ôn tập theo đúng JSON schema. "
        "Viết toàn bộ nhận xét bằng tiếng Việt tự nhiên và không nhắc bất kỳ tên biến JSON kỹ thuật nào."
    )


def _build_all_skipped_fallback_report(
    request: ReportInsightsRequest,
    stats: SessionScoreStats,
) -> ReportInsightsResponseData:
    """Tạo báo cáo tất định bằng Python (0 token LLM) khi không có câu trả lời hợp lệ nào."""
    roadmap = [
        StudyRoadmapItem(
            topic_or_concept=concept,
            priority="HIGH",
            reason="Khái niệm cốt lõi chưa được trả lời trong phiên phỏng vấn.",
            recommended_actions=[
                f"Ôn tập lại khái niệm `{concept}` và luyện giải thích ngắn gọn bằng lời của mình."
            ],
        )
        for concept in stats.missing_concepts[:5]
    ]
    return ReportInsightsResponseData(
        session_mode=request.session_mode,
        total_questions=stats.total_questions,
        main_question_count=stats.main_question_count,
        follow_up_question_count=stats.follow_up_question_count,
        skipped_count=stats.skipped_count,
        main_question_average_score=stats.main_question_average_score,
        follow_up_average_score=stats.follow_up_average_score,
        overall_summary=(
            "Phiên phỏng vấn chưa ghi nhận câu trả lời chuyên môn hợp lệ nào "
            "(toàn bộ câu hỏi bị bỏ qua hoặc yêu cầu làm rõ)."
        ),
        strengths=[],
        weaknesses=["Chưa hoàn thành câu trả lời cho các câu hỏi trong phiên phỏng vấn."],
        study_roadmap=roadmap,
        delivery_summary="Chưa đủ dữ liệu trình bày âm thanh để tổng hợp.",
        communication_summary="Chưa đủ dữ liệu câu trả lời để tổng hợp nhận xét giao tiếp.",
        warnings=["NO_VALID_ANSWERS_FOR_LLM_INSIGHTS"],
        meta=PipelineMeta(
            model_version="report-fallback-python",
            pipeline_version=REPORT_PIPELINE_VERSION,
            prompt_version=REPORT_PROMPT_VERSION,
        ),
    )


def generate_session_report_insights(
    request: ReportInsightsRequest,
    llm_client: BaseLLMClient,
    *,
    max_tokens: int = DEFAULT_REPORT_MAX_TOKENS,
) -> ReportInsightsResponseData:
    """Tổng hợp báo cáo điểm mạnh, điểm yếu và lộ trình ôn tập từ danh sách kết quả đã chấm."""
    stats = compute_session_score_stats(request.evaluated_answers)

    if stats.answered_count == 0:
        return _build_all_skipped_fallback_report(request, stats)

    system_prompt = _build_static_report_system_prompt()
    user_prompt = _build_dynamic_report_user_prompt(request, stats)

    response: LLMResponse = llm_client.chat_from_prompts(
        system_prompt=system_prompt,
        user_prompt=user_prompt,
        model=request.model,
        temperature=0.0,
        max_tokens=max_tokens,
        expect_json=True,
    )

    warnings: list[str] = []
    parsed_output: RawLlmReportInsightsOutput | None = None

    for attempt in range(MAX_REPORT_REPAIR_ATTEMPTS + 1):
        try:
            parsed_output = RawLlmReportInsightsOutput.model_validate(response.parsed_json)
            break
        except (ValidationError, ValueError, TypeError) as exc:
            logger.warning(
                "Report insights LLM schema invalid | attempt=%d | exc_type=%s",
                attempt + 1,
                type(exc).__name__,
            )
            if attempt >= MAX_REPORT_REPAIR_ATTEMPTS:
                break
            warnings.append("REPORT_LLM_OUTPUT_REPAIRED_ONCE")
            repair_prompt = (
                "Phản hồi JSON báo cáo trước đó chưa khớp schema.\n"
                f"Lỗi: {exc}\n"
                "Hãy sửa lại và trả về DUY NHẤT JSON hợp lệ.\n\n"
                f"Nội dung cần sửa:\n{response.content[:3000]}"
            )
            response = llm_client.chat_from_prompts(
                system_prompt=system_prompt,
                user_prompt=repair_prompt,
                model=request.model,
                temperature=0.0,
                max_tokens=max_tokens,
                expect_json=True,
            )

    if parsed_output is None:
        raise AppException(
            error_code="REPORT_INSIGHTS_LLM_INVALID_OUTPUT",
            message=(
                f"Đầu ra từ mô hình LLM không khớp schema Report Insights "
                f"sau {MAX_REPORT_REPAIR_ATTEMPTS} lần sửa định dạng."
            ),
            status_code=502,
        )

    return ReportInsightsResponseData(
        session_mode=request.session_mode,
        total_questions=stats.total_questions,
        main_question_count=stats.main_question_count,
        follow_up_question_count=stats.follow_up_question_count,
        skipped_count=stats.skipped_count,
        main_question_average_score=stats.main_question_average_score,
        follow_up_average_score=stats.follow_up_average_score,
        overall_summary=parsed_output.overall_summary.strip(),
        strengths=[s.strip() for s in parsed_output.strengths if s.strip()],
        weaknesses=[w.strip() for w in parsed_output.weaknesses if w.strip()],
        study_roadmap=parsed_output.study_roadmap,
        delivery_summary=parsed_output.delivery_summary.strip(),
        communication_summary=parsed_output.communication_summary.strip(),
        warnings=warnings,
        meta=PipelineMeta(
            model_version=response.model,
            pipeline_version=REPORT_PIPELINE_VERSION,
            prompt_version=REPORT_PROMPT_VERSION,
        ),
    )
