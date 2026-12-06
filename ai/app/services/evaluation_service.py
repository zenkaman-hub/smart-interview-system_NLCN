"""Service điều phối pipeline Chấm điểm câu trả lời (`DEC-007`) và Report Insights (Tuần 7).

Chức năng chính:
- Đóng gói luồng Hybrid 5 bước của `DEC-007`:
  Pre-check Gate (Python) -> Semantic Check (`multilingual-e5-base`) -> Chọn Rubric
  (`technical-v1` / `behavioral-v1` / `follow_up-v1`) -> LLM Evaluator (`temperature = 0`) ->
  Deterministic Score Aggregator (Python).
- Cung cấp phương thức tổng hợp báo cáo phiên phỏng vấn (`generate_report_insights`) mà không sửa điểm.
- Ghi log vận hành an toàn (`session_mode`, `rubric`, `gate_decision`, `final_score`, `latency_ms`;
  tuyệt đối không ghi transcript nhạy cảm hay API key vào log).
"""

from __future__ import annotations

import logging
import time
from functools import lru_cache

from app.pipelines.answer_evaluation.aggregator import (
    aggregate_evaluation_result,
    build_gate_shortcircuit_response,
)
from app.pipelines.answer_evaluation.evaluator import evaluate_with_llm
from app.pipelines.answer_evaluation.precheck import run_precheck_gate
from app.pipelines.answer_evaluation.rubrics import select_rubric_template
from app.pipelines.answer_evaluation.semantic_check import run_semantic_check
from app.pipelines.report_insights.generator import generate_session_report_insights
from app.schemas.evaluation import (
    AnswerEvaluationRequest,
    AnswerEvaluationResponseData,
    ReportInsightsRequest,
    ReportInsightsResponseData,
)
from app.services.embedding_service import EmbeddingService
from app.services.llm_client import BaseLLMClient

logger = logging.getLogger("app.services.evaluation_service")


class EvaluationService:
    """Service nghiệp vụ phục vụ chấm điểm câu trả lời (`DEC-007`) và tổng hợp báo cáo phiên."""

    def evaluate_answer(
        self,
        payload: AnswerEvaluationRequest,
        llm_client: BaseLLMClient,
        *,
        embedding_service: EmbeddingService | None = None,
    ) -> AnswerEvaluationResponseData:
        """Thực thi toàn bộ pipeline chấm điểm Hybrid cho 1 câu trả lời (STANDARD hoặc CUSTOM)."""
        started = time.perf_counter()

        # Bước 1: Chọn rubric phiên bản hóa theo question_type & is_follow_up
        rubric = select_rubric_template(
            payload.question_type,
            is_follow_up=payload.is_follow_up,
        )

        # Bước 2: Pre-check Gate bằng Python (chặn rỗng/quá ngắn/SKIP/CLARIFY với 0 token LLM)
        precheck = run_precheck_gate(payload.transcript)
        if not precheck.should_call_llm:
            result = build_gate_shortcircuit_response(
                request=payload,
                precheck=precheck,
                rubric=rubric,
            )
            latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
            logger.info(
                "Answer evaluation short-circuited | mode=%s | rubric=%s | gate=%s | final_score=%.2f | latency_ms=%.2f",
                payload.session_mode,
                rubric.version,
                precheck.decision,
                result.content_evaluation.final_score,
                latency_ms,
            )
            return result

        # Bước 3: Semantic Check bằng EmbeddingService (multilingual-e5-base, tín hiệu phụ)
        semantic_result = run_semantic_check(
            question_text=payload.question_text,
            transcript=precheck.normalized_transcript,
            embedding_service=embedding_service,
            core_concepts=payload.core_concepts,
            answer_outline=payload.answer_outline,
        )

        # Bước 4: LLM Rubric Evaluator (temperature = 0, ASR-tolerant, thang rời rạc 0–4)
        llm_outcome = evaluate_with_llm(
            request=payload,
            rubric=rubric,
            llm_client=llm_client,
            semantic_result=semantic_result,
        )

        # Bước 5: Deterministic Score Aggregator bằng Python (quy đổi 0–4 -> 0–100 & tính trọng số)
        result = aggregate_evaluation_result(
            request=payload,
            precheck=precheck,
            rubric=rubric,
            raw_llm=llm_outcome.parsed,
            model_used=llm_outcome.model_used,
            semantic_result=semantic_result,
            extra_warnings=list(llm_outcome.warnings),
        )

        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        logger.info(
            "Answer evaluation completed | mode=%s | rubric=%s | gate=%s | final_score=%.2f | semantic=%s | model=%s | latency_ms=%.2f",
            payload.session_mode,
            rubric.version,
            precheck.decision,
            result.content_evaluation.final_score,
            result.content_evaluation.semantic_relevance_signal,
            result.meta.model_version,
            latency_ms,
        )
        return result

    def generate_report_insights(
        self,
        payload: ReportInsightsRequest,
        llm_client: BaseLLMClient,
    ) -> ReportInsightsResponseData:
        """Tổng hợp báo cáo điểm mạnh, điểm yếu và lộ trình ôn tập từ kết quả đã chấm."""
        started = time.perf_counter()
        result = generate_session_report_insights(
            request=payload,
            llm_client=llm_client,
        )
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)
        logger.info(
            "Report insights completed | mode=%s | main_q=%d | follow_up_q=%d | main_avg=%.2f | model=%s | latency_ms=%.2f",
            result.session_mode,
            result.main_question_count,
            result.follow_up_question_count,
            result.main_question_average_score,
            result.meta.model_version,
            latency_ms,
        )
        return result


@lru_cache(maxsize=1)
def get_evaluation_service() -> EvaluationService:
    """Trả về thực thể singleton `EvaluationService` dùng cho FastAPI dependency injection."""
    return EvaluationService()
