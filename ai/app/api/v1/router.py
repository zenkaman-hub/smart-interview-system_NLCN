"""Bộ gom router trung tâm cho nhóm endpoint `/api/v1`.

Chức năng chính:
- Gom các router nghiệp vụ AI (Embedding, Duplicate Detection, Metadata Suggestion, ...)
  dưới tiền tố `/api/v1` và gắn kiểm tra xác thực nội bộ dùng chung.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.v1.endpoints.audio import audio_router, speech_router
from app.api.v1.endpoints.cv import router as cv_router
from app.api.v1.endpoints.duplicate import router as duplicate_router
from app.api.v1.endpoints.embeddings import router as embeddings_router
from app.api.v1.endpoints.evaluation import answers_router, reports_router
from app.api.v1.endpoints.metadata import router as metadata_router
from app.api.v1.endpoints.selector import router as selector_router
from app.core.security import verify_internal_api_key

api_v1_router = APIRouter(
    prefix="/api/v1",
    dependencies=[Depends(verify_internal_api_key)],
)

api_v1_router.include_router(embeddings_router)
api_v1_router.include_router(duplicate_router)
api_v1_router.include_router(metadata_router)
api_v1_router.include_router(selector_router)
api_v1_router.include_router(cv_router)
api_v1_router.include_router(speech_router)
api_v1_router.include_router(audio_router)
api_v1_router.include_router(answers_router)
api_v1_router.include_router(reports_router)
