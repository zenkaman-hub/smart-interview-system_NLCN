"""Dependency kiểm tra xác thực nội bộ giữa Spring Boot và FastAPI AI Service.

Chức năng chính:
- Kiểm tra header `X-Internal-Api-Key` trên các endpoint `/api/v1/*`.
- Nếu `INTERNAL_API_KEY` trong `.env` để trống (môi trường dev) thì cho qua để tiện thử nghiệm Swagger.
- So sánh khóa theo thời gian hằng (`hmac.compare_digest`) để tránh tấn công timing attack.
"""

from __future__ import annotations

import hmac

from fastapi import Depends, Header

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException


def verify_internal_api_key(
    x_internal_api_key: str | None = Header(default=None, alias="X-Internal-Api-Key"),
    settings: Settings = Depends(get_settings),
) -> None:
    """Xác thực khóa nội bộ X-Internal-Api-Key khi biến INTERNAL_API_KEY được cấu hình."""
    expected_key = settings.internal_api_key.strip()
    if not expected_key:
        return

    if not x_internal_api_key or not hmac.compare_digest(x_internal_api_key, expected_key):
        raise AppException(
            error_code="UNAUTHORIZED_INTERNAL_CALL",
            message="Thiếu hoặc sai khóa xác thực nội bộ X-Internal-Api-Key.",
            status_code=401,
        )
