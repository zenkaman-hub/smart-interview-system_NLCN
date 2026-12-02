"""Các endpoint FastAPI cho dịch vụ Embedding và Đồng bộ chỉ mục vector (`/api/v1/embeddings`).

Chức năng chính:
- `POST /api/v1/embeddings`: tạo vector embedding (`multilingual-e5-base`) cho 1 hoặc nhiều văn bản.
- `POST /api/v1/embeddings/index/sync`: đồng bộ/cập nhật/xóa vector câu hỏi `APPROVED` trong chỉ mục cục bộ.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.core.config import Settings, get_settings
from app.pipelines.question_bank.index_store import LocalEmbeddingIndex
from app.schemas.common import ApiResponse, PipelineMeta
from app.schemas.embedding import (
    EmbeddingRequest,
    EmbeddingResponseData,
    IndexSyncRequest,
    IndexSyncResponseData,
)
from app.services.embedding_service import EmbeddingService, get_embedding_service

router = APIRouter(prefix="/embeddings", tags=["Embeddings"])


def _get_or_init_embedding_index(request: Request, settings: Settings) -> LocalEmbeddingIndex:
    """Lấy `LocalEmbeddingIndex` từ `app.state` (tự khởi tạo và nạp nếu chưa có)."""
    index: LocalEmbeddingIndex | None = getattr(request.app.state, "embedding_index", None)
    if index is None:
        index = LocalEmbeddingIndex(
            storage_dir=settings.get_embedding_cache_path(),
            model_name=settings.embedding_model,
        )
        index.load()
        request.app.state.embedding_index = index
    return index


@router.post(
    "",
    response_model=ApiResponse[EmbeddingResponseData],
    summary="Tạo vector embedding cho danh sách văn bản/câu hỏi",
)
async def create_embeddings(
    payload: EmbeddingRequest,
    request: Request,
    embedding_service: EmbeddingService = Depends(get_embedding_service),
) -> ApiResponse[EmbeddingResponseData]:
    """Tạo vector embedding chuẩn hóa L2 kèm metadata phiên bản mô hình."""
    result = embedding_service.embed_texts(
        payload.texts,
        input_type=payload.input_type,
        normalize=payload.normalize,
    )
    correlation_id = getattr(request.state, "correlation_id", "-")

    return ApiResponse[EmbeddingResponseData](
        data=EmbeddingResponseData(
            embeddings=result.embeddings,
            dimension=result.dimension,
            count=result.count,
            input_type=result.input_type,
            normalized=result.normalized,
            meta=result.meta,
        ),
        message="Embeddings generated successfully",
        correlation_id=correlation_id,
    )


@router.post(
    "/index/sync",
    response_model=ApiResponse[IndexSyncResponseData],
    summary="Đồng bộ vector câu hỏi APPROVED vào chỉ mục cục bộ",
)
async def sync_embedding_index(
    payload: IndexSyncRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
) -> ApiResponse[IndexSyncResponseData]:
    """Đồng bộ, cập nhật hoặc xóa vector câu hỏi trong chỉ mục cục bộ theo nguồn Spring Boot."""
    index = _get_or_init_embedding_index(request, settings)
    raw_records = [item.model_dump() for item in payload.records]

    summary = index.sync_from_records(
        raw_records,
        embedding_service,
        approved_only=payload.approved_only,
        prune_missing=payload.prune_missing,
        remove_ids=payload.remove_ids,
        force_reencode=payload.force_reencode,
        auto_save=True,
    )
    correlation_id = getattr(request.state, "correlation_id", "-")

    return ApiResponse[IndexSyncResponseData](
        data=IndexSyncResponseData(
            total_in_index=summary.total_in_index,
            dimension=summary.dimension,
            encoded_count=summary.encoded_count,
            reused_count=summary.reused_count,
            updated_count=summary.updated_count,
            removed_count=summary.removed_count,
            skipped_unapproved_count=summary.skipped_unapproved_count,
            saved_to_disk=summary.saved_to_disk,
            meta=PipelineMeta(
                model_version=embedding_service.model_name,
                pipeline_version=embedding_service.pipeline_version,
            ),
        ),
        message="Embedding index synchronized successfully",
        correlation_id=correlation_id,
    )
