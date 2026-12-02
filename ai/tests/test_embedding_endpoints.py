"""Bộ kiểm thử tích hợp cho các endpoint `POST /api/v1/embeddings` và `/api/v1/embeddings/index/sync`.

Chức năng chính:
- Kiểm tra `POST /api/v1/embeddings` trả HTTP 200 đúng `ApiResponse[EmbeddingResponseData]` và `PipelineMeta`.
- Kiểm tra bảo vệ `X-Internal-Api-Key` (HTTP 401 khi thiếu/sai khóa nội bộ).
- Kiểm tra lỗi validation HTTP 422 khi `texts` rỗng, chỉ chứa khoảng trắng, vượt quá 64 câu hoặc sai `input_type`.
- Kiểm tra `POST /api/v1/embeddings/index/sync` đồng bộ câu `APPROVED`, tái sử dụng cache và xóa ID.
"""

from __future__ import annotations

import hashlib
import math
import sys
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path

from fastapi.testclient import TestClient

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.config import Settings, get_settings  # noqa: E402
from app.main import create_app  # noqa: E402
from app.pipelines.question_bank.embedding import BaseEmbeddingAdapter, InputType  # noqa: E402
from app.services.embedding_service import EmbeddingService, get_embedding_service  # noqa: E402


class _ApiMockAdapter(BaseEmbeddingAdapter):
    """Adapter giả lập dùng trong kiểm thử API để chạy nhanh không cần tải mô hình thật."""

    def __init__(self, dim: int = 8) -> None:
        """Khởi tạo adapter giả lập với kích thước vector cố định."""
        super().__init__(model_name="intfloat/multilingual-e5-base-api-mock", device="cpu")
        self._dim = dim

    @property
    def dimension(self) -> int:
        """Trả về số chiều vector giả lập."""
        return self._dim

    def warmup(self) -> None:
        """Hàm warmup rỗng cho adapter giả lập."""

    def encode(
        self,
        texts: Sequence[str],
        input_type: InputType = "passage",
        normalize: bool = True,
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Sinh vector xác định dựa trên hash nội dung."""
        vectors: list[list[float]] = []
        for text in texts:
            digest = hashlib.sha256(f"{input_type}:{text}".encode("utf-8")).digest()
            vectors.append([float((digest[i % len(digest)] % 20) + 1) for i in range(self._dim)])
        return vectors


class TestEmbeddingEndpoints(unittest.TestCase):
    """Kiểm thử 2 endpoint `/api/v1/embeddings` và `/api/v1/embeddings/index/sync`."""

    def setUp(self) -> None:
        """Khởi tạo FastAPI TestClient với cấu hình test, khóa nội bộ và thư mục cache tạm."""
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.storage_dir = Path(self._tmp_dir.name) / "embeddings"
        self.api_key = "test-internal-key"
        self.headers = {
            "X-Internal-Api-Key": self.api_key,
            "X-Correlation-Id": "corr-embed-001",
        }

        self.settings = Settings(
            app_env="testing",
            internal_api_key=self.api_key,
            embedding_model="intfloat/multilingual-e5-base-api-mock",
            embedding_cache_dir=str(self.storage_dir),
        )
        self.mock_service = EmbeddingService(adapter=_ApiMockAdapter(dim=8))

        self.app = create_app(self.settings)
        self.app.dependency_overrides[get_settings] = lambda: self.settings
        self.app.dependency_overrides[get_embedding_service] = lambda: self.mock_service
        self.client_cm = TestClient(self.app, raise_server_exceptions=False)
        self.client = self.client_cm.__enter__()

    def tearDown(self) -> None:
        """Đóng TestClient và dọn dẹp thư mục cache tạm."""
        self.client_cm.__exit__(None, None, None)
        self._tmp_dir.cleanup()

    def test_create_embeddings_success(self) -> None:
        """POST /api/v1/embeddings trả HTTP 200, đúng ApiResponse, L2 = 1 và PipelineMeta."""
        resp = self.client.post(
            "/api/v1/embeddings",
            headers=self.headers,
            json={
                "texts": [
                    "Phân biệt process và thread trong hệ điều hành.",
                    "REST API khác gì SOAP API?",
                ],
                "input_type": "query",
                "normalize": True,
            },
        )
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["correlation_id"], "corr-embed-001")

        data = body["data"]
        self.assertEqual(data["count"], 2)
        self.assertEqual(data["dimension"], 8)
        self.assertEqual(data["input_type"], "query")
        self.assertTrue(data["normalized"])
        self.assertEqual(data["meta"]["model_version"], "intfloat/multilingual-e5-base-api-mock")

        for vec in data["embeddings"]:
            self.assertEqual(len(vec), 8)
            norm = math.sqrt(sum(v * v for v in vec))
            self.assertAlmostEqual(norm, 1.0, places=6)

    def test_create_embeddings_requires_internal_api_key(self) -> None:
        """Thiếu hoặc sai header X-Internal-Api-Key phải trả HTTP 401."""
        resp = self.client.post(
            "/api/v1/embeddings",
            json={"texts": ["Câu hỏi mẫu"]},
        )
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(resp.json()["error_code"], "UNAUTHORIZED_INTERNAL_CALL")

    def test_create_embeddings_validation_errors_422(self) -> None:
        """Danh sách rỗng, chuỗi chỉ chứa khoảng trắng, vượt 64 câu hoặc sai input_type trả 422."""
        r_empty = self.client.post("/api/v1/embeddings", headers=self.headers, json={"texts": []})
        self.assertEqual(r_empty.status_code, 422)
        self.assertEqual(r_empty.json()["error_code"], "VALIDATION_ERROR")

        r_blank = self.client.post(
            "/api/v1/embeddings", headers=self.headers, json={"texts": ["   \t  "]}
        )
        self.assertEqual(r_blank.status_code, 422)

        r_too_many = self.client.post(
            "/api/v1/embeddings",
            headers=self.headers,
            json={"texts": [f"Câu hỏi {i}" for i in range(65)]},
        )
        self.assertEqual(r_too_many.status_code, 422)

        r_bad_type = self.client.post(
            "/api/v1/embeddings",
            headers=self.headers,
            json={"texts": ["Câu hỏi hợp lệ"], "input_type": "invalid"},
        )
        self.assertEqual(r_bad_type.status_code, 422)

    def test_sync_embedding_index_endpoint_flow(self) -> None:
        """POST /api/v1/embeddings/index/sync đồng bộ câu APPROVED, dùng cache và xóa remove_ids."""
        # Lần 1: 2 câu APPROVED + 1 câu PENDING_REVIEW (bị bỏ qua vì approved_only=True mặc định)
        r1 = self.client.post(
            "/api/v1/embeddings/index/sync",
            headers=self.headers,
            json={
                "records": [
                    {
                        "question_id": "Q1",
                        "question_text": "Giải thích ACID trong SQL.",
                        "topic_ids": ["DATABASE"],
                        "position_ids": ["BACKEND_DEVELOPER"],
                        "review_status": "APPROVED",
                    },
                    {
                        "question_id": "Q2",
                        "question_text": "Deadlock là gì?",
                        "topic_ids": ["OPERATING_SYSTEMS"],
                        "position_ids": ["GENERAL_IT"],
                        "review_status": "APPROVED",
                    },
                    {
                        "question_id": "Q3",
                        "question_text": "Câu hỏi chưa duyệt.",
                        "review_status": "PENDING_REVIEW",
                    },
                ]
            },
        )
        self.assertEqual(r1.status_code, 200)
        d1 = r1.json()["data"]
        self.assertEqual(d1["total_in_index"], 2)
        self.assertEqual(d1["encoded_count"], 2)
        self.assertEqual(d1["skipped_unapproved_count"], 1)
        self.assertTrue(d1["saved_to_disk"])

        # Lần 2: gửi lại Q1 (reuse cache) và xóa Q2 qua remove_ids
        r2 = self.client.post(
            "/api/v1/embeddings/index/sync",
            headers=self.headers,
            json={
                "records": [
                    {
                        "question_id": "Q1",
                        "question_text": "Giải thích ACID trong SQL.",
                        "topic_ids": ["DATABASE"],
                        "position_ids": ["BACKEND_DEVELOPER"],
                        "review_status": "APPROVED",
                    }
                ],
                "remove_ids": ["Q2"],
            },
        )
        self.assertEqual(r2.status_code, 200)
        d2 = r2.json()["data"]
        self.assertEqual(d2["total_in_index"], 1)
        self.assertEqual(d2["encoded_count"], 0)
        self.assertEqual(d2["reused_count"], 1)
        self.assertEqual(d2["removed_count"], 1)

    def test_sync_embedding_index_rejects_empty_operation(self) -> None:
        """Gửi payload rỗng không có records/remove_ids/prune_missing phải trả HTTP 422."""
        resp = self.client.post(
            "/api/v1/embeddings/index/sync",
            headers=self.headers,
            json={},
        )
        self.assertEqual(resp.status_code, 422)
        self.assertEqual(resp.json()["error_code"], "VALIDATION_ERROR")


if __name__ == "__main__":
    unittest.main()
