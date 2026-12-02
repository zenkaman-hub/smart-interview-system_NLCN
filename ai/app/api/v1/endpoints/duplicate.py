"""Endpoint FastAPI kiểm tra câu hỏi trùng lặp (`POST /api/v1/questions/duplicates`, C.2).

Chức năng chính:
- Nhận `question_id` và `question_text` từ Spring Boot (hoặc Swagger/Postman).
- Gọi `EmbeddingService` tạo vector embedding và `DuplicateDetectionService` tìm Top-K câu hỏi tương tự.
- Trả về danh sách cảnh báo tương đồng chuẩn `ApiResponse[DuplicateCheckResponseData]` (không tự xóa câu hỏi).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.v1.endpoints.embeddings import _get_or_init_embedding_index
from app.core.config import Settings, get_settings
from app.schemas.common import ApiResponse
from app.schemas.duplicate import (
    DuplicateCheckRequest,
    DuplicateCheckResponseData,
    SimilarQuestionItem,
)
from app.services.duplicate_service import DuplicateDetectionService, get_duplicate_service
from app.services.embedding_service import EmbeddingService, get_embedding_service

router = APIRouter(prefix="/questions", tags=["Questions - Duplicate Detection"])


@router.post(
    "/duplicates",
    response_model=ApiResponse[DuplicateCheckResponseData],
    summary="Kiểm tra Top-K câu hỏi tương tự kèm điểm cosine similarity",
)
async def check_question_duplicates(
    payload: DuplicateCheckRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    duplicate_service: DuplicateDetectionService = Depends(get_duplicate_service),
) -> ApiResponse[DuplicateCheckResponseData]:
    """Nhận câu hỏi đầu vào, tạo embedding và trả về Top-K câu tương tự dạng cảnh báo."""
    index = _get_or_init_embedding_index(request, settings)

    result = duplicate_service.find_similar_by_text(
        payload.question_text,
        embedding_service,
        index,
        question_id=payload.question_id,
        top_k=payload.top_k,
        min_similarity=payload.min_similarity,
        exclude_self=payload.exclude_self,
    )
    correlation_id = getattr(request.state, "correlation_id", "-")

    items = [
        SimilarQuestionItem(
            id=match.id,
            similarity=match.similarity,
            similarity_level=match.similarity_level,
            question_text=match.question_text,
            topic_ids=match.topic_ids,
            position_ids=match.position_ids,
            review_status=match.review_status,
        )
        for match in result.similar_questions
    ]

    return ApiResponse[DuplicateCheckResponseData](
        data=DuplicateCheckResponseData(
            question_id=result.question_id,
            similar_questions=items,
            has_duplicate_warning=result.has_duplicate_warning,
            warning_threshold=result.warning_threshold,
            highest_similarity=result.highest_similarity,
            total_indexed=result.total_indexed,
            meta=result.meta,
        ),
        message="Duplicate check completed",
        correlation_id=correlation_id,
    )
