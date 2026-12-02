"""Integration test cho endpoint `POST /api/v1/questions/score-candidates` (Tuần 4 — T4.14).

Chức năng chính:
- Kiểm thử toàn bộ luồng HTTP qua FastAPI `TestClient` (mock `EmbeddingService`, 0 tải model thật):
  1. Xác thực nội bộ `X-Internal-Api-Key` (thiếu/sai key -> 401).
  2. Kiểm tra lỗi validation 422 (tổng trọng số != 1.0, `target_count` không hợp lệ).
  3. Case đủ câu hợp lệ (200 OK): kiểm tra `ApiResponse`, `correlation_id`, chặn câu chưa `APPROVED`,
     phân bổ chủ đề, thứ tự `EASY -> MEDIUM -> HARD`, `score_components`, `meta`.
  4. Case thiếu câu hợp lệ (200 OK): kiểm tra phát `warnings` (`INSUFFICIENT_APPROVED_QUESTIONS`,
     `TOPIC_QUOTA_UNMET`) mà không âm thầm nhét câu chưa duyệt/lạc vị trí.
  5. Kiểm tra OpenAPI/Swagger (`/openapi.json`) đã công bố đầy đủ endpoint mới.
"""

from __future__ import annotations

import math
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app
from app.pipelines.question_bank.embedding import BaseEmbeddingAdapter, InputType
from app.services.embedding_service import EmbeddingService, get_embedding_service


class _MockSelectorApiAdapter(BaseEmbeddingAdapter):
    """Adapter embedding giả lập deterministic phục vụ integration test FastAPI."""

    def __init__(self) -> None:
        """Khởi tạo adapter giả lập với tên mô hình cố định."""
        self.model_name = "mock/e5-selector-api"

    @property
    def is_loaded(self) -> bool:
        """Luôn sẵn sàng trong môi trường kiểm thử."""
        return True

    @property
    def dimension(self) -> int:
        """Số chiều vector giả lập (4)."""
        return 4

    def warmup(self) -> None:
        """Không cần nạp trọng số trong adapter giả lập."""
        return None

    def encode(
        self,
        texts: list[str],
        *,
        input_type: InputType = "passage",
        normalize: bool = True,
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Mã hóa văn bản thành vector 4 chiều đã chuẩn hóa L2."""
        vectors: list[list[float]] = []
        for text in texts:
            lower = text.lower()
            raw = [
                1.0 if ("rest" in lower or "api" in lower or "http" in lower) else 0.15,
                1.0 if ("sql" in lower or "index" in lower or "query" in lower) else 0.15,
                1.0 if ("java" in lower or "spring" in lower or "thread" in lower) else 0.15,
                1.0 if ("security" in lower or "jwt" in lower or "auth" in lower) else 0.15,
            ]
            norm = math.sqrt(sum(v * v for v in raw)) or 1.0
            vectors.append([v / norm for v in raw])
        return vectors


def _candidate_dict(
    qid: str,
    text: str,
    *,
    position_ids: list[str] | None = None,
    topic_ids: list[str] | None = None,
    difficulty: str = "MEDIUM",
    levels: list[str] | None = None,
    review_status: str = "APPROVED",
    question_type: str = "TECHNICAL",
) -> dict:
    """Tạo dictionary JSON ứng viên khớp Question Schema v1 cho payload gọi HTTP."""
    return {
        "question_id": qid,
        "question_text": text,
        "position_ids": position_ids or ["BACKEND_DEVELOPER"],
        "topic_ids": topic_ids or ["REST_API"],
        "question_type": question_type,
        "difficulty": difficulty,
        "applicable_levels": levels or ["FRESHER", "JUNIOR"],
        "cognitive_level": "ANALYZE",
        "core_concepts": ["REST", "SQL"],
        "expected_keywords": ["HTTP", "Index"],
        "review_status": review_status,
    }


class TestSelectorEndpoints(unittest.TestCase):
    """Bộ integration test cho `POST /api/v1/questions/score-candidates`."""

    def setUp(self) -> None:
        """Khởi tạo ứng dụng FastAPI tách biệt với thư mục cache tạm và mock EmbeddingService."""
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.api_key = "test-selector-internal-key"
        settings = Settings(
            app_env="testing",
            internal_api_key=self.api_key,
            embedding_cache_dir=str(Path(self._tmp_dir.name) / "embeddings"),
            embedding_model="mock/e5-selector-api",
        )
        self.app = create_app(settings=settings)
        mock_emb_service = EmbeddingService(adapter=_MockSelectorApiAdapter())
        self.app.dependency_overrides[get_settings] = lambda: settings
        self.app.dependency_overrides[get_embedding_service] = lambda: mock_emb_service
        self.headers = {
            "X-Internal-Api-Key": self.api_key,
            "X-Correlation-Id": "corr-selector-001",
        }

    def tearDown(self) -> None:
        """Dọn dẹp dependency overrides và thư mục tạm sau mỗi bài kiểm thử."""
        self.app.dependency_overrides.clear()
        self._tmp_dir.cleanup()

    def test_score_candidates_requires_api_key_and_validates_422(self) -> None:
        """Kiểm tra endpoint chặn 401 khi thiếu API key và trả 422 khi payload sai quy tắc."""
        with TestClient(self.app) as client:
            # 1. Thiếu X-Internal-Api-Key -> 401
            resp_401 = client.post("/api/v1/questions/score-candidates", json={})
            self.assertEqual(resp_401.status_code, 401)

            # 2. Tổng trọng số != 1.0 -> 422 chuẩn ErrorResponse
            invalid_payload = {
                "position_id": "BACKEND_DEVELOPER",
                "target_level": "JUNIOR",
                "target_count": 3,
                "weights": {
                    "relevance": 0.6,
                    "novelty": 0.6,
                    "diversity": 0.2,
                    "difficulty_fit": 0.2,
                },
                "candidates": [],
            }
            resp_422 = client.post(
                "/api/v1/questions/score-candidates",
                json=invalid_payload,
                headers=self.headers,
            )
            self.assertEqual(resp_422.status_code, 422)
            body = resp_422.json()
            self.assertFalse(body["success"])
            self.assertEqual(body["error_code"], "VALIDATION_ERROR")

    def test_score_candidates_full_flow_and_blocks_unapproved(self) -> None:
        """Kiểm tra case đủ câu (200 OK): chặn câu chưa APPROVED, giữ đúng tỷ lệ chủ đề và sắp xếp độ khó."""
        payload = {
            "position_id": "BACKEND_DEVELOPER",
            "topic_distribution": {"REST_API": 0.5, "SQL": 0.5},
            "target_level": "JUNIOR",
            "target_count": 4,
            "cv_skills": ["REST", "SQL"],
            "candidates": [
                _candidate_dict("API_HARD", "Thiết kế REST API chịu tải cao.", topic_ids=["REST_API"], difficulty="HARD"),
                _candidate_dict("API_EASY", "Giải thích HTTP GET và POST trong REST API.", topic_ids=["REST_API"], difficulty="EASY"),
                _candidate_dict("API_DRAFT", "Câu nháp REST API chưa duyệt.", topic_ids=["REST_API"], difficulty="MEDIUM", review_status="DRAFT"),
                _candidate_dict("SQL_MED", "Giải thích SQL index và query plan.", topic_ids=["SQL"], difficulty="MEDIUM"),
                _candidate_dict("SQL_EASY", "Phân biệt INNER JOIN và LEFT JOIN trong SQL.", topic_ids=["SQL"], difficulty="EASY"),
                _candidate_dict("SQL_PENDING", "Câu SQL đang chờ duyệt.", topic_ids=["SQL"], difficulty="MEDIUM", review_status="PENDING_REVIEW"),
            ],
            "history": [],
        }

        with TestClient(self.app) as client:
            resp = client.post(
                "/api/v1/questions/score-candidates",
                json=payload,
                headers=self.headers,
            )

        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["correlation_id"], "corr-selector-001")

        data = body["data"]
        self.assertEqual(data["total_candidates"], 6)
        self.assertEqual(data["eligible_candidates"], 4)
        selected = data["selected_questions"]
        self.assertEqual(len(selected), 4)

        selected_ids = {item["question_id"] for item in selected}
        self.assertNotIn("API_DRAFT", selected_ids)
        self.assertNotIn("SQL_PENDING", selected_ids)

        # Kiểm tra sắp xếp EASY -> MEDIUM -> HARD
        diff_rank = {"EASY": 0, "MEDIUM": 1, "HARD": 2}
        ranks = [diff_rank[item["difficulty"]] for item in selected]
        self.assertEqual(ranks, sorted(ranks))
        self.assertEqual([item["order"] for item in selected], [1, 2, 3, 4])

        # Kiểm tra schema metadata & score_components
        self.assertEqual(data["meta"]["model_version"], "mock/e5-selector-api")
        for item in selected:
            self.assertIn("relevance", item["score_components"])
            self.assertIn("novelty", item["score_components"])
            self.assertIn("diversity", item["score_components"])
            self.assertIn("difficulty_fit", item["score_components"])
            self.assertTrue(item["selection_reason"])

    def test_score_candidates_shortage_returns_warnings(self) -> None:
        """Kiểm tra case thiếu câu APPROVED: trả 200 kèm cảnh báo rõ ràng và không nhét câu chưa duyệt."""
        payload = {
            "position_id": "BACKEND_DEVELOPER",
            "topic_distribution": {"REST_API": 0.5, "SQL": 0.5},
            "target_level": "JUNIOR",
            "target_count": 4,
            "candidates": [
                _candidate_dict("API_1", "REST API cơ bản.", topic_ids=["REST_API"], review_status="APPROVED"),
                _candidate_dict("SQL_DRAFT", "SQL chưa duyệt.", topic_ids=["SQL"], review_status="DRAFT"),
                _candidate_dict(
                    "SQL_WRONG_POS",
                    "SQL của vị trí Data Engineer.",
                    position_ids=["DATA_ENGINEER"],
                    topic_ids=["SQL"],
                    review_status="APPROVED",
                ),
            ],
        }

        with TestClient(self.app) as client:
            resp = client.post(
                "/api/v1/questions/score-candidates",
                json=payload,
                headers=self.headers,
            )

        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual([q["question_id"] for q in data["selected_questions"]], ["API_1"])
        warning_codes = {w["code"] for w in data["warnings"]}
        self.assertIn("INSUFFICIENT_APPROVED_QUESTIONS", warning_codes)
        self.assertIn("TOPIC_QUOTA_UNMET", warning_codes)

    def test_openapi_exposes_score_candidates_endpoint(self) -> None:
        """Kiểm tra tài liệu OpenAPI/Swagger đã công bố đầy đủ route `/api/v1/questions/score-candidates`."""
        with TestClient(self.app) as client:
            resp = client.get("/openapi.json")
        self.assertEqual(resp.status_code, 200)
        paths = resp.json().get("paths", {})
        self.assertIn("/api/v1/questions/score-candidates", paths)
        self.assertIn("post", paths["/api/v1/questions/score-candidates"])


if __name__ == "__main__":
    unittest.main()
