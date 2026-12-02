"""Endpoints FastAPI cho phân tích CV & tạo dữ liệu cá nhân hóa (Tuần 5 — Nhóm E).

Chức năng chính:
- `POST /api/v1/cv/parse`: nhận tệp CV (`UploadFile` PDF/DOCX), đọc hoàn toàn trong RAM (không lưu đĩa),
  mask PII, trích xuất có cấu trúc qua `LLMClient`, chuẩn hóa kỹ năng và trả `ApiResponse[CvParseResponseData]`.
- `POST /api/v1/cv/personalization`: nhận `parsed_cv` + `position_id` + `target_level` + `jd_text`,
  trả `ApiResponse[CvPersonalizationResponseData]` khớp trực tiếp đầu vào `QuestionSelectionRequest`.
- Bảo vệ bởi `verify_internal_api_key` tại `api_v1_router`, chuẩn hóa OpenAPI/Swagger và `PipelineMeta`.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Query, Request, UploadFile

from app.schemas.common import ApiResponse
from app.schemas.cv import (
    CvParseResponseData,
    CvPersonalizationRequest,
    CvPersonalizationResponseData,
)
from app.services.cv_service import CvService, get_cv_service
from app.services.llm_client import BaseLLMClient, get_llm_client

router = APIRouter(prefix="/cv", tags=["CV - Parsing & Personalization"])


@router.post(
    "/parse",
    response_model=ApiResponse[CvParseResponseData],
    summary="Phân tích tệp CV (PDF/DOCX) sang JSON có cấu trúc và chuẩn hóa kỹ năng",
    description=(
        "Đọc tệp PDF/DOCX trong RAM (không lưu file CV lâu dài), phát hiện PDF scan (`CV_SCANNED_OR_UNREADABLE`), "
        "ẩn danh email/SĐT trước khi gọi LLM qua `LLMClient` (`temperature=0`, chống prompt injection), "
        "và chuẩn hóa kỹ năng + ánh xạ `topic_ids` từ `taxonomy.v1.json`."
    ),
)
async def parse_cv_file(
    request: Request,
    file: UploadFile = File(..., description="Tệp CV định dạng .pdf (text-based) hoặc .docx (tối đa 10 MB)."),
    model: str | None = Query(
        default=None,
        max_length=128,
        description="Tùy chọn chỉ định model LLM cụ thể (override `LLM_MODEL`).",
    ),
    llm_client: BaseLLMClient = Depends(get_llm_client),
    cv_service: CvService = Depends(get_cv_service),
) -> ApiResponse[CvParseResponseData]:
    """Nhận UploadFile CV, đọc bytes trong RAM và trả kết quả trích xuất + chuẩn hóa kỹ năng."""
    content = await file.read()
    filename = file.filename or "uploaded_cv"
    result = cv_service.parse_cv_bytes(
        content,
        filename,
        llm_client,
        model=model,
    )
    correlation_id = getattr(request.state, "correlation_id", "-")
    return ApiResponse[CvParseResponseData](
        data=result,
        message="CV parsed successfully",
        correlation_id=correlation_id,
    )


@router.post(
    "/personalization",
    response_model=ApiResponse[CvPersonalizationResponseData],
    summary="Tạo dữ liệu cá nhân hóa có cấu trúc khớp đầu vào Question Selector",
    description=(
        "Tổng hợp `cv_skills`, `cv_summary`, `focus_keywords`, `matched_topics`, "
        "`suggested_topic_distribution`, `skill_gaps`, `topics_to_verify` và `project_probe_hints` "
        "từ `parsed_cv` + `position_id` + `jd_text` (tùy chọn) + `taxonomy.v1.json` (0 token LLM; "
        "không tự sinh câu hỏi mới hay ghi vào Question Bank)."
    ),
)
async def generate_cv_personalization(
    payload: CvPersonalizationRequest,
    request: Request,
    cv_service: CvService = Depends(get_cv_service),
) -> ApiResponse[CvPersonalizationResponseData]:
    """Tạo dữ liệu cá nhân hóa có cấu trúc để truyền trực tiếp sang `POST /api/v1/questions/score-candidates`."""
    result = cv_service.build_personalization(payload)
    correlation_id = getattr(request.state, "correlation_id", "-")
    return ApiResponse[CvPersonalizationResponseData](
        data=result,
        message="CV personalization generated successfully",
        correlation_id=correlation_id,
    )
