"""Service đóng gói lõi thuật toán Question Selector v1 phục vụ FastAPI (Tuần 4 — T4.12).

Chức năng chính:
- Cung cấp lớp `SelectorService` kết nối `QuestionSelector` với `EmbeddingService` và
  `LocalEmbeddingIndex` dùng chung của ứng dụng FastAPI (0 token LLM).
- Ghi nhận log vận hành an toàn (`total_candidates`, `eligible_candidates`, `selected_count`,
  `warning_count`, `latency_ms`) mà không lộ dữ liệu nhạy cảm.
- Cung cấp dependency `get_selector_service()` cho FastAPI `Depends`.
"""

from __future__ import annotations

import logging
import time
from functools import lru_cache

from app.pipelines.question_bank.index_store import LocalEmbeddingIndex
from app.pipelines.question_selector import SELECTOR_PIPELINE_VERSION, QuestionSelector
from app.schemas.selector import QuestionSelectionRequest, QuestionSelectionResponse
from app.services.embedding_service import EmbeddingService

logger = logging.getLogger("app.services.selector_service")


class SelectorService:
    """Service điều phối chọn và xếp hạng câu hỏi ứng viên cho buổi phỏng vấn."""

    def __init__(self, *, pipeline_version: str = SELECTOR_PIPELINE_VERSION) -> None:
        """Khởi tạo `SelectorService` với phiên bản pipeline chuẩn."""
        self.pipeline_version = pipeline_version

    def select_questions(
        self,
        payload: QuestionSelectionRequest,
        *,
        embedding_service: EmbeddingService | None = None,
        embedding_index: LocalEmbeddingIndex | None = None,
    ) -> QuestionSelectionResponse:
        """Thực thi chọn câu hỏi ứng viên bằng `QuestionSelector` và ghi log độ trễ."""
        started = time.perf_counter()
        selector = QuestionSelector(
            embedding_service=embedding_service,
            embedding_index=embedding_index,
            pipeline_version=self.pipeline_version,
        )
        result = selector.select(payload)
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)

        logger.info(
            "Question selector completed | position=%s | level=%s | total=%d | eligible=%d | selected=%d | warnings=%d | latency_ms=%.2f",
            payload.position_id or "-",
            payload.target_level,
            result.total_candidates,
            result.eligible_candidates,
            len(result.selected_questions),
            len(result.warnings),
            latency_ms,
        )
        return result


@lru_cache(maxsize=1)
def get_selector_service() -> SelectorService:
    """Trả về thực thể singleton `SelectorService` dùng cho FastAPI dependency injection."""
    return SelectorService()
