"""Các Pydantic schema dùng chung cho toàn bộ request/response của AI Service.

Chức năng chính:
- Chuẩn hóa vỏ phản hồi thành công (`ApiResponse[T]`) và phản hồi lỗi (`ErrorResponse`).
- Định nghĩa dữ liệu kiểm tra trạng thái (`HealthData`) cho endpoint `GET /health`.
- Định nghĩa metadata phiên bản (`PipelineMeta`) để mọi pipeline AI trả kèm khi suy luận.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


def _utc_now() -> datetime:
    """Trả về mốc thời gian hiện tại theo chuẩn UTC có múi giờ."""
    return datetime.now(timezone.utc)


class ApiResponse(BaseModel, Generic[T]):
    """Cấu trúc JSON chuẩn cho mọi phản hồi thành công của AI Service."""

    success: bool = True
    data: T
    message: str = "OK"
    correlation_id: str = "-"
    timestamp: datetime = Field(default_factory=_utc_now)


class ErrorDetail(BaseModel):
    """Mô tả chi tiết một trường bị lỗi (thường dùng cho lỗi validation 422)."""

    field: str
    issue: str


class ErrorResponse(BaseModel):
    """Cấu trúc JSON chuẩn cho mọi phản hồi lỗi (4xx/5xx) của AI Service."""

    success: bool = False
    error_code: str
    message: str
    details: list[ErrorDetail] = Field(default_factory=list)
    correlation_id: str = "-"
    timestamp: datetime = Field(default_factory=_utc_now)


class HealthData(BaseModel):
    """Thông tin trạng thái vận hành trả về bởi endpoint GET /health."""

    status: str = "ok"
    service: str
    version: str
    environment: str
    uptime_seconds: float


class PipelineMeta(BaseModel):
    """Metadata phiên bản bắt buộc gắn kèm kết quả của các pipeline AI."""

    model_version: str
    pipeline_version: str
    prompt_version: str | None = None
    rubric_version: str | None = None
