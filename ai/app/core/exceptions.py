"""Định nghĩa ngoại lệ nghiệp vụ và bộ xử lý lỗi tập trung cho FastAPI.

Chức năng chính:
- Cung cấp lớp `AppException` cho các lỗi có kiểm soát trong toàn bộ AI Service.
- Chuẩn hóa phản hồi lỗi (AppException, HTTPException, RequestValidationError, Exception 500)
  về cùng cấu trúc `ErrorResponse` mà không làm lộ stack trace ra ngoài.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.schemas.common import ErrorDetail, ErrorResponse

logger = logging.getLogger("app.exceptions")


class AppException(Exception):
    """Ngoại lệ ứng dụng có mã lỗi nội bộ và HTTP status code rõ ràng."""

    def __init__(
        self,
        error_code: str,
        message: str,
        status_code: int = 400,
        details: list[ErrorDetail] | None = None,
    ) -> None:
        """Khởi tạo AppException với mã lỗi, thông điệp và danh sách chi tiết tùy chọn."""
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.status_code = status_code
        self.details = details or []


def _get_correlation_id(request: Request) -> str:
    """Lấy correlation_id gắn trong request.state (nếu chưa có thì trả '-')."""
    return getattr(request.state, "correlation_id", "-")


def _build_error_response(
    status_code: int,
    error_code: str,
    message: str,
    correlation_id: str,
    details: list[ErrorDetail] | None = None,
) -> JSONResponse:
    """Tạo JSONResponse tuân thủ đúng schema ErrorResponse."""
    payload = ErrorResponse(
        error_code=error_code,
        message=message,
        details=details or [],
        correlation_id=correlation_id,
    )
    return JSONResponse(status_code=status_code, content=payload.model_dump(mode="json"))


def register_exception_handlers(app: FastAPI) -> None:
    """Đăng ký toàn bộ bộ xử lý lỗi tập trung vào ứng dụng FastAPI."""

    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        """Xử lý lỗi nghiệp vụ AppException do các service/pipeline chủ động ném ra."""
        return _build_error_response(
            status_code=exc.status_code,
            error_code=exc.error_code,
            message=exc.message,
            correlation_id=_get_correlation_id(request),
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        """Chuẩn hóa lỗi validation đầu vào (HTTP 422) thành danh sách trường lỗi rõ ràng."""
        details: list[ErrorDetail] = []
        for err in exc.errors():
            loc_parts = [str(part) for part in err.get("loc", []) if part != "body"]
            field_path = ".".join(loc_parts) if loc_parts else "request"
            details.append(ErrorDetail(field=field_path, issue=str(err.get("msg", "Invalid value"))))

        return _build_error_response(
            status_code=422,
            error_code="VALIDATION_ERROR",
            message="Dữ liệu đầu vào không hợp lệ.",
            correlation_id=_get_correlation_id(request),
            details=details,
        )

    @app.exception_handler(HTTPException)
    async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
        """Chuẩn hóa HTTPException mặc định của FastAPI/Starlette (VD 404, 405, 401)."""
        message = exc.detail if isinstance(exc.detail, str) else "Yêu cầu không hợp lệ."
        return _build_error_response(
            status_code=exc.status_code,
            error_code=f"HTTP_{exc.status_code}",
            message=message,
            correlation_id=_get_correlation_id(request),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception) -> JSONResponse:
        """Bắt mọi lỗi hệ thống ngoài dự kiến (HTTP 500), ghi log nội bộ và ẩn stack trace."""
        logger.exception("Unhandled server error on %s %s: %s", request.method, request.url.path, exc)
        return _build_error_response(
            status_code=500,
            error_code="INTERNAL_SERVER_ERROR",
            message="Đã xảy ra lỗi hệ thống nội bộ. Vui lòng thử lại sau.",
            correlation_id=_get_correlation_id(request),
        )
