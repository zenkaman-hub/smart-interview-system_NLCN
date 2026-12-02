"""Endpoint FastAPI chấm điểm và chọn câu hỏi ứng viên (`POST /api/v1/questions/score-candidates`, T4.12).

Chức năng chính:
- Nhận danh sách câu hỏi ứng viên, hồ sơ buổi phỏng vấn (vị trí, chủ đề, phân bổ tỷ lệ, cấp độ,
  CV tùy chọn, lịch sử phỏng vấn) từ Spring Boot hoặc Swagger UI.
- Tái sử dụng `LocalEmbeddingIndex` đã nạp trong `app.state` cùng `EmbeddingService` cục bộ (0 token LLM).
- Trả về danh sách câu hỏi được chọn theo thứ tự `EASY -> MEDIUM -> HARD`, chi tiết 4 điểm thành phần,
  độ phủ chủ đề, cảnh báo fallback và `PipelineMeta` trong vỏ chuẩn `ApiResponse`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.v1.endpoints.embeddings import _get_or_init_embedding_index
from app.core.config import Settings, get_settings
from app.schemas.common import ApiResponse
from app.schemas.selector import QuestionSelectionRequest, QuestionSelectionResponse
from app.services.embedding_service import EmbeddingService, get_embedding_service
from app.services.selector_service import SelectorService, get_selector_service

router = APIRouter(prefix="/questions", tags=["Questions - Question Selector"])


@router.post(
    "/score-candidates",
    response_model=ApiResponse[QuestionSelectionResponse],
    summary="Chấm điểm, chọn tuần tự và xếp hạng câu hỏi phỏng vấn (Question Selector v1)",
    description=(
        "Áp dụng Hard Filter bắt buộc `review_status == 'APPROVED'` (DEC-005), tính điểm 4 thành phần "
        "`0.35*Relevance + 0.25*Novelty + 0.20*Diversity(MMR) + 0.20*DifficultyFit` (0 token LLM), "
        "chọn tuần tự theo tỷ lệ chủ đề và sắp xếp `EASY -> MEDIUM -> HARD` kèm 4 nhóm cảnh báo."
    ),
)
async def score_candidate_questions(
    payload: QuestionSelectionRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    selector_service: SelectorService = Depends(get_selector_service),
) -> ApiResponse[QuestionSelectionResponse]:
    """Xử lý yêu cầu chấm điểm và chọn bộ câu hỏi ứng viên tối ưu cho buổi phỏng vấn."""
    index = _get_or_init_embedding_index(request, settings)
    result = selector_service.select_questions(
        payload,
        embedding_service=embedding_service,
        embedding_index=index,
    )
    correlation_id = getattr(request.state, "correlation_id", "-")

    return ApiResponse[QuestionSelectionResponse](
        data=result,
        message="Question selection completed",
        correlation_id=correlation_id,
    )
