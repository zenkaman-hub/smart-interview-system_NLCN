"""Bộ gom router trung tâm cho nhóm endpoint `/api/v1`.

Chức năng chính:
- Gom các router nghiệp vụ AI (Embedding, Duplicate Detection, Metadata Suggestion, ...)
  dưới tiền tố `/api/v1` và gắn kiểm tra xác thực nội bộ dùng chung.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.security import verify_internal_api_key

api_v1_router = APIRouter(
    prefix="/api/v1",
    dependencies=[Depends(verify_internal_api_key)],
)

# Các router Task 2–4 sẽ được gắn vào đây:
# - POST /api/v1/embeddings
# - POST /api/v1/questions/duplicates
# - POST /api/v1/questions/suggest-metadata
