"""Endpoint FastAPI gợi ý metadata câu hỏi (`POST /api/v1/questions/suggest-metadata`).

Chức năng chính:
- Tiếp nhận `question_text`, `position`, `topic` (và `model` tùy chọn) từ Spring Boot.
- Gọi `MetadataSuggestionService` (tách biệt hoàn toàn khỏi `EmbeddingService` theo `DEC-005`, `DEC-006`).
- Trả về 8 trường metadata đã được Pydantic kiểm định kèm `PipelineMeta` chuẩn `ApiResponse`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.schemas.common import ApiResponse
from app.schemas.metadata import MetadataSuggestRequest, MetadataSuggestResponseData
from app.services.llm_client import LLMClient, get_llm_client
from app.services.metadata_service import MetadataSuggestionService

router = APIRouter(prefix="/questions", tags=["Questions - Metadata Suggestion"])


def get_metadata_service(
    llm_client: LLMClient = Depends(get_llm_client),
) -> MetadataSuggestionService:
    """Dependency khởi tạo `MetadataSuggestionService` dùng chung `LLMClient` của ứng dụng."""
    return MetadataSuggestionService(llm_client=llm_client)


@router.post(
    "/suggest-metadata",
    response_model=ApiResponse[MetadataSuggestResponseData],
    summary="Gợi ý 8 trường metadata chuẩn cho câu hỏi phỏng vấn qua LLM Gateway",
)
async def suggest_question_metadata(
    payload: MetadataSuggestRequest,
    request: Request,
    metadata_service: MetadataSuggestionService = Depends(get_metadata_service),
) -> ApiResponse[MetadataSuggestResponseData]:
    """Đề xuất metadata câu hỏi đã validate theo `question.schema.v1.json` (chỉ mang tính gợi ý)."""
    result = metadata_service.suggest_metadata(payload)
    correlation_id = getattr(request.state, "correlation_id", "-")

    return ApiResponse[MetadataSuggestResponseData](
        data=result,
        message="Metadata suggested successfully",
        correlation_id=correlation_id,
    )
