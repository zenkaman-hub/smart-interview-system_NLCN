"""Service đóng gói pipeline CV Parser và Personalization cho FastAPI (Tuần 5 — Nhóm D).

Chức năng chính:
- Cung cấp lớp `CvService` điều phối `CvParserPipeline` (đọc PDF/DOCX trong RAM, mask PII,
  gọi `LLMClient`, chuẩn hóa kỹ năng) và `build_personalization_data` (tạo dữ liệu cá nhân hóa
  khớp `QuestionSelectionRequest`).
- Ghi nhận log vận hành an toàn (chỉ log định dạng, dung lượng, số PII đã mask, số kỹ năng,
  `latency_ms`; tuyệt đối không ghi nội dung CV hay PII vào log).
- Cung cấp dependency `get_cv_service()` cho FastAPI `Depends`.
"""

from __future__ import annotations

import logging
import time
from functools import lru_cache

from app.pipelines.cv_parser.parser import CvParserPipeline
from app.pipelines.cv_parser.personalizer import build_personalization_data
from app.schemas.cv import (
    CvParseResponseData,
    CvPersonalizationRequest,
    CvPersonalizationResponseData,
)
from app.services.llm_client import BaseLLMClient

logger = logging.getLogger("app.services.cv_service")


class CvService:
    """Service nghiệp vụ phục vụ 2 endpoint `/api/v1/cv/parse` và `/api/v1/cv/personalization`."""

    def parse_cv_bytes(
        self,
        content: bytes,
        filename: str,
        llm_client: BaseLLMClient,
        *,
        model: str | None = None,
    ) -> CvParseResponseData:
        """Phân tích tệp CV từ bytes trong RAM (không lưu đĩa) và trả về cấu trúc chuẩn hóa."""
        started = time.perf_counter()
        pipeline = CvParserPipeline(llm_client)
        result = pipeline.parse_bytes(content, filename, model=model)
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)

        logger.info(
            "CV parse completed | file_type=%s | chars=%d | pii_masked=%d | skills=%d | topics=%d | model=%s | latency_ms=%.2f",
            result.extraction_stats.file_type,
            result.extraction_stats.char_count,
            result.extraction_stats.pii_masked_count,
            len(result.normalized_skills.canonical_skills),
            len(result.normalized_skills.mapped_topic_ids),
            result.meta.model_version,
            latency_ms,
        )
        return result

    def build_personalization(
        self,
        payload: CvPersonalizationRequest,
    ) -> CvPersonalizationResponseData:
        """Tạo dữ liệu cá nhân hóa có cấu trúc khớp đầu vào `QuestionSelectionRequest` (0 token LLM)."""
        started = time.perf_counter()
        result = build_personalization_data(payload)
        latency_ms = round((time.perf_counter() - started) * 1000.0, 2)

        logger.info(
            "CV personalization completed | position=%s | level=%s | matched_topics=%d | gaps=%d | hints=%d | latency_ms=%.2f",
            result.position_id,
            result.target_level or "-",
            len(result.matched_topics),
            len(result.skill_gaps),
            len(result.project_probe_hints),
            latency_ms,
        )
        return result


@lru_cache(maxsize=1)
def get_cv_service() -> CvService:
    """Trả về thực thể singleton `CvService` dùng cho FastAPI dependency injection."""
    return CvService()
