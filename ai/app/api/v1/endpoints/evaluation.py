"""Endpoints FastAPI cho Chấm điểm câu trả lời (`DEC-007`) và Tổng hợp báo cáo phiên (Tuần 7–8).

Chức năng chính:
- `POST /api/v1/answers/evaluate`: chấm điểm câu trả lời theo pipeline Hybrid 5 bước (`DEC-007`),
  trả 3 khối tách biệt (`content_evaluation`, `delivery_metrics`, `communication_feedback`), hỗ trợ cả
  `STANDARD`, `CUSTOM` (`question_id = None`, `DEC-008`) và câu hỏi đào sâu (`follow_up-v1`).
- `POST /api/v1/reports/insights`: tổng hợp điểm mạnh, điểm yếu và lộ trình ôn tập từ danh sách câu trả lời
  đã chấm mà tuyệt đối không sửa điểm trung bình do Python tính.
- Kế thừa `verify_internal_api_key` từ `api_v1_router`, chuẩn hóa vỏ `ApiResponse[T]` và `X-Correlation-Id`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.schemas.common import ApiResponse
from app.schemas.evaluation import (
    AnswerEvaluationRequest,
    AnswerEvaluationResponseData,
    ReportInsightsRequest,
    ReportInsightsResponseData,
)
from app.services.embedding_service import EmbeddingService, get_embedding_service
from app.services.evaluation_service import EvaluationService, get_evaluation_service
from app.services.llm_client import BaseLLMClient, get_llm_client

answers_router = APIRouter(prefix="/answers", tags=["Answer Evaluation"])
reports_router = APIRouter(prefix="/reports", tags=["Report Insights"])


@answers_router.post(
    "/evaluate",
    response_model=ApiResponse[AnswerEvaluationResponseData],
    summary="Chấm điểm câu trả lời phỏng vấn theo rubric phiên bản hóa (DEC-007, 3 khối tách biệt)",
    description=(
        "Thực thi pipeline Hybrid: Pre-check Gate (Python) -> Semantic Check (`multilingual-e5-base`) -> "
        "Chọn rubric (`technical-v1` / `behavioral-v1` / `follow_up-v1`) -> LLM Evaluator (`temperature = 0`, "
        "ASR-tolerant, thang rời rạc `0–4`) -> Deterministic Score Aggregator (Python quy đổi `0–100` và tự tính "
        "`final_score`). Chấp nhận `audio_metrics` cả dạng phẳng lẫn cấu trúc trả về từ `/api/v1/audio/process`."
    ),
)
async def evaluate_answer(
    payload: AnswerEvaluationRequest,
    request: Request,
    llm_client: BaseLLMClient = Depends(get_llm_client),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> ApiResponse[AnswerEvaluationResponseData]:
    """Chấm điểm một câu trả lời phỏng vấn và trả kết quả 3 khối tách biệt."""
    result = evaluation_service.evaluate_answer(
        payload,
        llm_client,
        embedding_service=embedding_service,
    )
    correlation_id = getattr(request.state, "correlation_id", "-")
    return ApiResponse[AnswerEvaluationResponseData](
        data=result,
        message="Answer evaluated successfully",
        correlation_id=correlation_id,
    )


@reports_router.post(
    "/insights",
    response_model=ApiResponse[ReportInsightsResponseData],
    summary="Tổng hợp nhận xét và lộ trình ôn tập toàn phiên phỏng vấn (không sửa điểm)",
    description=(
        "Tổng hợp điểm mạnh, điểm yếu, nhận xét trình bày/giao tiếp và lộ trình ôn tập ưu tiên từ danh sách "
        "kết quả đã chấm. Python tự tính và giữ nguyên `main_question_average_score` (không trộn `follow_up`), "
        "LLM chỉ diễn giải và tuyệt đối không thay đổi điểm số."
    ),
)
async def generate_report_insights(
    payload: ReportInsightsRequest,
    request: Request,
    llm_client: BaseLLMClient = Depends(get_llm_client),
    evaluation_service: EvaluationService = Depends(get_evaluation_service),
) -> ApiResponse[ReportInsightsResponseData]:
    """Sinh báo cáo tổng hợp nhận xét & lộ trình ôn tập cho một phiên phỏng vấn."""
    result = evaluation_service.generate_report_insights(payload, llm_client)
    correlation_id = getattr(request.state, "correlation_id", "-")
    return ApiResponse[ReportInsightsResponseData](
        data=result,
        message="Report insights generated successfully",
        correlation_id=correlation_id,
    )
