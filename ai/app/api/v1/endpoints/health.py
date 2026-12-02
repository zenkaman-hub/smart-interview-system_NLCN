"""Endpoint kiểm tra sức khỏe (health check) cho Smart Interview AI Service.

Chức năng chính:
- Cung cấp `GET /health` trả về trạng thái sống, tên service, phiên bản, môi trường và uptime.
- Không yêu cầu xác thực nội bộ để công cụ giám sát hoặc Spring Boot dễ kiểm tra trạng thái.
"""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends, Request

from app.core.config import Settings, get_settings
from app.schemas.common import ApiResponse, HealthData

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=ApiResponse[HealthData],
    summary="Kiểm tra trạng thái hoạt động của AI Service",
)
async def health_check(
    request: Request,
    settings: Settings = Depends(get_settings),
) -> ApiResponse[HealthData]:
    """Trả về thông tin trạng thái, phiên bản và thời gian hoạt động của AI Service."""
    started_at = getattr(request.app.state, "started_at", time.monotonic())
    uptime_seconds = round(max(0.0, time.monotonic() - started_at), 2)
    correlation_id = getattr(request.state, "correlation_id", "-")

    return ApiResponse[HealthData](
        data=HealthData(
            status="ok",
            service=settings.app_name,
            version=settings.app_version,
            environment=settings.app_env,
            uptime_seconds=uptime_seconds,
        ),
        message="Service is healthy",
        correlation_id=correlation_id,
    )
