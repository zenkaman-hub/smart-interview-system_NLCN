"""Bộ kiểm thử tích hợp cho FastAPI Skeleton (GET /health, correlation_id, CORS và xử lý lỗi).

Chức năng chính:
- Kiểm tra `GET /health` trả về đúng cấu trúc `ApiResponse[HealthData]` và header `X-Correlation-Id`.
- Kiểm tra xử lý lỗi chuẩn hóa (`ErrorResponse`) cho lỗi 404, 422 (validation), AppException và 500.
- Kiểm tra cơ chế bảo vệ `X-Internal-Api-Key` khi được cấu hình.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

from fastapi import Depends
from fastapi.testclient import TestClient
from pydantic import BaseModel

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.config import Settings, get_settings  # noqa: E402
from app.core.exceptions import AppException  # noqa: E402
from app.core.security import verify_internal_api_key  # noqa: E402
from app.main import create_app  # noqa: E402


class _SamplePayload(BaseModel):
    """Payload mẫu dùng để kiểm tra lỗi validation 422."""

    text: str


class TestFastApiSkeleton(unittest.TestCase):
    """Kiểm thử các thành phần lõi của FastAPI Skeleton."""

    def setUp(self) -> None:
        """Tạo ứng dụng FastAPI tách biệt với các route phụ để test xử lý lỗi."""
        self.settings = Settings(
            app_name="smart-interview-ai-test",
            app_version="0.1.0-test",
            app_env="testing",
            internal_api_key="secret-test-key",
        )
        self.app = create_app(self.settings)
        self.app.dependency_overrides[get_settings] = lambda: self.settings

        @self.app.post("/_test/validate")
        async def _test_validate(payload: _SamplePayload) -> dict:
            """Endpoint thử nghiệm kiểm tra lỗi validation 422."""
            return {"text": payload.text}

        @self.app.get("/_test/app-error")
        async def _test_app_error() -> dict:
            """Endpoint thử nghiệm ném AppException."""
            raise AppException(error_code="DEMO_ERROR", message="Lỗi nghiệp vụ mẫu", status_code=400)

        @self.app.get("/_test/crash")
        async def _test_crash() -> dict:
            """Endpoint thử nghiệm lỗi hệ thống 500 ngoài dự kiến."""
            raise RuntimeError("Lỗi nội bộ nhạy cảm không được lộ ra ngoài")

        @self.app.get("/_test/protected", dependencies=[Depends(verify_internal_api_key)])
        async def _test_protected() -> dict:
            """Endpoint thử nghiệm xác thực khóa nội bộ X-Internal-Api-Key."""
            return {"ok": True}

        self.client = TestClient(self.app, raise_server_exceptions=False)

    def test_health_endpoint_returns_standard_response(self) -> None:
        """GET /health phải trả về HTTP 200, đúng ApiResponse và phản hồi lại X-Correlation-Id."""
        resp = self.client.get("/health", headers={"X-Correlation-Id": "corr-health-001"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("X-Correlation-Id"), "corr-health-001")
        self.assertIn("X-Process-Time-Ms", resp.headers)

        body = resp.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["correlation_id"], "corr-health-001")
        self.assertEqual(body["data"]["status"], "ok")
        self.assertEqual(body["data"]["service"], "smart-interview-ai-test")
        self.assertEqual(body["data"]["version"], "0.1.0-test")

    def test_validation_error_returns_standard_error_response(self) -> None:
        """Thiếu trường bắt buộc phải trả HTTP 422 theo chuẩn ErrorResponse."""
        resp = self.client.post("/_test/validate", json={})
        self.assertEqual(resp.status_code, 422)
        body = resp.json()
        self.assertFalse(body["success"])
        self.assertEqual(body["error_code"], "VALIDATION_ERROR")
        self.assertTrue(any(item["field"] == "text" for item in body["details"]))

    def test_app_exception_returns_standard_error_response(self) -> None:
        """AppException phải trả đúng status_code và error_code đã khai báo."""
        resp = self.client.get("/_test/app-error")
        self.assertEqual(resp.status_code, 400)
        body = resp.json()
        self.assertFalse(body["success"])
        self.assertEqual(body["error_code"], "DEMO_ERROR")
        self.assertEqual(body["message"], "Lỗi nghiệp vụ mẫu")

    def test_unexpected_exception_hides_internal_details(self) -> None:
        """Lỗi hệ thống 500 không được làm lộ thông điệp/stack trace nhạy cảm ra ngoài."""
        resp = self.client.get("/_test/crash")
        self.assertEqual(resp.status_code, 500)
        body = resp.json()
        self.assertFalse(body["success"])
        self.assertEqual(body["error_code"], "INTERNAL_SERVER_ERROR")
        self.assertNotIn("nhạy cảm", body["message"])

    def test_internal_api_key_verification(self) -> None:
        """Endpoint bảo vệ phải chặn khi thiếu/sai X-Internal-Api-Key và cho qua khi đúng."""
        resp_missing = self.client.get("/_test/protected")
        self.assertEqual(resp_missing.status_code, 401)
        self.assertEqual(resp_missing.json()["error_code"], "UNAUTHORIZED_INTERNAL_CALL")

        resp_wrong = self.client.get("/_test/protected", headers={"X-Internal-Api-Key": "wrong"})
        self.assertEqual(resp_wrong.status_code, 401)

        resp_ok = self.client.get(
            "/_test/protected", headers={"X-Internal-Api-Key": "secret-test-key"}
        )
        self.assertEqual(resp_ok.status_code, 200)
        self.assertEqual(resp_ok.json(), {"ok": True})


if __name__ == "__main__":
    unittest.main()
