"""Middleware gắn X-Correlation-Id và ghi log tổng quan cho mọi HTTP request.

Chức năng chính:
- Đọc header `X-Correlation-Id` do Spring Boot truyền sang hoặc tự sinh UUID mới.
- Lưu correlation_id vào context của request và trả ngược về response header.
- Đo thời gian xử lý (ms) và ghi 1 dòng log gọn cho mỗi request (không log secret/body nhạy cảm).
"""

from __future__ import annotations

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.core.logging import correlation_id_ctx

logger = logging.getLogger("app.http")


class CorrelationAndTimingMiddleware(BaseHTTPMiddleware):
    """Middleware gán correlation_id và đo thời gian phản hồi cho mỗi request."""

    async def dispatch(self, request: Request, call_next) -> Response:
        """Xử lý trước và sau mỗi request để gắn header truy vết và ghi log."""
        correlation_id = request.headers.get("X-Correlation-Id") or f"req-{uuid.uuid4().hex[:12]}"
        request.state.correlation_id = correlation_id
        token = correlation_id_ctx.set(correlation_id)
        start_time = time.perf_counter()

        try:
            response = await call_next(request)
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            response.headers["X-Correlation-Id"] = correlation_id
            response.headers["X-Process-Time-Ms"] = str(duration_ms)
            logger.info(
                "%s %s -> %s (%.2f ms)",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
            )
            return response
        finally:
            correlation_id_ctx.reset(token)
