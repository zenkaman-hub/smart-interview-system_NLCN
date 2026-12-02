"""Bộ kiểm thử đơn vị và tích hợp cho Duplicate Detection (C.1, C.2, C.3).

Chức năng chính:
- C.1: Kiểm tra `DuplicateDetectionService` tìm từ vector/text, sắp xếp cosine giảm dần, Top-K,
  phân loại 4 nhóm mức độ tương đồng, tự loại trừ chính nó và không tự xóa dữ liệu (`DEC-005`).
- C.2: Kiểm tra endpoint `POST /api/v1/questions/duplicates` (HTTP 200, 401, 422).
- C.3: Kiểm tra tổng hợp cặp câu hỏi tương tự và xuất báo cáo CSV/HTML hợp lệ.
"""

from __future__ import annotations

import csv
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
from app.pipelines.question_bank.index_store import IndexedQuestionMeta, LocalEmbeddingIndex  # noqa: E402
from app.services.duplicate_service import (  # noqa: E402
    DuplicateDetectionService,
    DuplicateThresholds,
    get_duplicate_service,
)
from app.services.embedding_service import EmbeddingService, get_embedding_service  # noqa: E402
from scripts.export_duplicate_report import export_pairs_to_csv, export_pairs_to_html  # noqa: E402


class _ControlledMockAdapter(BaseEmbeddingAdapter):
    """Adapter giả lập trả vector theo bảng định sẵn để kiểm thử chính xác điểm cosine."""

    def __init__(self, mapping: dict[str, list[float]]) -> None:
        """Khởi tạo adapter với ánh xạ văn bản -> vector 4 chiều."""
        super().__init__(model_name="intfloat/multilingual-e5-base-dup-mock", device="cpu")
        self._mapping = mapping

    @property
    def dimension(self) -> int:
        """Trả về số chiều cố định là 4."""
        return 4

    def warmup(self) -> None:
        """Hàm warmup rỗng cho adapter giả lập."""

    def encode(
        self,
        texts: Sequence[str],
        input_type: InputType = "passage",
        normalize: bool = True,
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Trả về vector định sẵn khớp văn bản (mặc định trả [0, 0, 0, 1])."""
        return [self._mapping.get(t, [0.0, 0.0, 0.0, 1.0]) for t in texts]


class TestDuplicateDetection(unittest.TestCase):
    """Kiểm thử toàn diện C.1 (Service), C.2 (API) và C.3 (CSV/HTML Report)."""

    def setUp(self) -> None:
        """Tạo chỉ mục mẫu gồm 4 câu hỏi với các mức độ tương đồng khác nhau."""
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.storage_dir = Path(self._tmp_dir.name) / "embeddings"
        self.index = LocalEmbeddingIndex(
            self.storage_dir,
            model_name="intfloat/multilingual-e5-base-dup-mock",
        )
        entries = [
            IndexedQuestionMeta(
                question_id="Q001",
                question_text="Trình bày sự khác nhau giữa process và thread.",
                text_hash="h1",
                topic_ids=["OPERATING_SYSTEMS"],
                position_ids=["GENERAL_IT"],
            ),
            IndexedQuestionMeta(
                question_id="Q015",
                question_text="Phân biệt tiến trình và luồng trong hệ điều hành.",
                text_hash="h2",
                topic_ids=["OPERATING_SYSTEMS"],
                position_ids=["GENERAL_IT"],
            ),
            IndexedQuestionMeta(
                question_id="Q021",
                question_text="Process tạo context switch tốn tài nguyên ra sao?",
                text_hash="h3",
                topic_ids=["OPERATING_SYSTEMS"],
                position_ids=["BACKEND_DEVELOPER"],
            ),
            IndexedQuestionMeta(
                question_id="Q099",
                question_text="CSS Flexbox và CSS Grid khác nhau như thế nào?",
                text_hash="h4",
                topic_ids=["FRONTEND"],
                position_ids=["FRONTEND_DEVELOPER"],
            ),
        ]
        # So với vector truy vấn [1, 0, 0, 0]:
        # Q001 = 1.000 (chính nó), Q015 ≈ 0.9487 (EXACT_OR_NEAR_DUPLICATE),
        # Q021 ≈ 0.8700 (HIGH_SIMILARITY), Q099 = 0.000 (LOW_SIMILARITY)
        vectors = [
            [1.0, 0.0, 0.0, 0.0],
            [0.9487, 0.3162, 0.0, 0.0],
            [0.8700, 0.4930, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
        ]
        self.index.upsert_with_vectors(entries, vectors)
        self.index.save()

        self.thresholds = DuplicateThresholds(
            exact_threshold=0.90,
            warning_threshold=0.85,
            moderate_threshold=0.80,
        )
        self.dup_service = DuplicateDetectionService(thresholds=self.thresholds, default_top_k=5)

    def tearDown(self) -> None:
        """Dọn dẹp thư mục tạm sau mỗi test case."""
        self._tmp_dir.cleanup()

    def test_find_similar_by_vector_ranking_and_classification(self) -> None:
        """Tìm kiếm theo vector phải xếp hạng giảm dần, bỏ qua chính nó và phân loại đúng mức độ."""
        res = self.dup_service.find_similar_by_vector(
            [1.0, 0.0, 0.0, 0.0],
            self.index,
            question_id="Q001",
            top_k=2,
        )
        self.assertEqual(res.question_id, "Q001")
        self.assertEqual(len(res.similar_questions), 2)
        self.assertTrue(res.has_duplicate_warning)

        # Kiểm tra thứ tự giảm dần và phân nhóm mức độ
        self.assertEqual(res.similar_questions[0].id, "Q015")
        self.assertEqual(res.similar_questions[0].similarity_level, "EXACT_OR_NEAR_DUPLICATE")
        self.assertEqual(res.similar_questions[1].id, "Q021")
        self.assertEqual(res.similar_questions[1].similarity_level, "HIGH_SIMILARITY")
        self.assertGreater(res.similar_questions[0].similarity, res.similar_questions[1].similarity)

        # Đảm bảo chỉ cảnh báo, tuyệt đối không xóa câu hỏi trong index (DEC-005)
        self.assertEqual(self.index.count, 4)

        compact = res.to_compact_dict()
        self.assertEqual(compact["question_id"], "Q001")
        self.assertEqual([item["id"] for item in compact["similar_questions"]], ["Q015", "Q021"])

    def test_duplicate_api_endpoint_200_401_and_422(self) -> None:
        """Endpoint POST /api/v1/questions/duplicates trả đúng 200, chặn 401 và báo lỗi 422."""
        mapping = {
            "Trình bày sự khác nhau giữa process và thread.": [1.0, 0.0, 0.0, 0.0],
            "CSS Grid dùng như thế nào?": [0.0, 0.0, 1.0, 0.0],
        }
        mock_embed_service = EmbeddingService(adapter=_ControlledMockAdapter(mapping))
        settings = Settings(
            app_env="testing",
            internal_api_key="dup-secret-key",
            embedding_model="intfloat/multilingual-e5-base-dup-mock",
            embedding_cache_dir=str(self.storage_dir),
        )
        app = create_app(settings)
        app.dependency_overrides[get_settings] = lambda: settings
        app.dependency_overrides[get_embedding_service] = lambda: mock_embed_service
        app.dependency_overrides[get_duplicate_service] = lambda: self.dup_service

        headers = {"X-Internal-Api-Key": "dup-secret-key", "X-Correlation-Id": "corr-dup-001"}
        with TestClient(app, raise_server_exceptions=False) as client:
            # Thiếu API key -> 401
            r_unauth = client.post(
                "/api/v1/questions/duplicates",
                json={"question_text": "Trình bày sự khác nhau giữa process và thread."},
            )
            self.assertEqual(r_unauth.status_code, 401)

            # Nội dung chỉ chứa khoảng trắng -> 422
            r_blank = client.post(
                "/api/v1/questions/duplicates",
                headers=headers,
                json={"question_text": "   \n\t  "},
            )
            self.assertEqual(r_blank.status_code, 422)
            self.assertEqual(r_blank.json()["error_code"], "VALIDATION_ERROR")

            # Hợp lệ -> 200 với Top-K đã xếp hạng
            r_ok = client.post(
                "/api/v1/questions/duplicates",
                headers=headers,
                json={
                    "question_id": "Q001",
                    "question_text": "Trình bày sự khác nhau giữa process và thread.",
                    "top_k": 3,
                },
            )
            self.assertEqual(r_ok.status_code, 200)
            body = r_ok.json()
            self.assertTrue(body["success"])
            self.assertEqual(body["correlation_id"], "corr-dup-001")
            data = body["data"]
            self.assertEqual(data["question_id"], "Q001")
            self.assertTrue(data["has_duplicate_warning"])
            self.assertEqual(len(data["similar_questions"]), 3)
            self.assertEqual(data["similar_questions"][0]["id"], "Q015")

    def test_export_duplicate_pairs_to_csv_and_html(self) -> None:
        """Tổng hợp cặp tương tự và xuất ra CSV/HTML chứa đầy đủ ID, nội dung, điểm và cột nhận xét."""
        pairs = self.dup_service.find_duplicate_pairs_in_index(
            self.index,
            min_similarity=0.80,
            thresholds=self.thresholds,
        )
        # Các cặp (Q001, Q015), (Q001, Q021), (Q015, Q021) đều >= 0.80
        self.assertGreaterEqual(len(pairs), 2)
        self.assertGreaterEqual(pairs[0].similarity, pairs[1].similarity)

        csv_path = Path(self._tmp_dir.name) / "report.csv"
        html_path = Path(self._tmp_dir.name) / "report.html"
        export_pairs_to_csv(pairs, csv_path)
        export_pairs_to_html(
            pairs,
            html_path,
            total_questions=self.index.count,
            model_name=self.index.model_name,
            thresholds=self.thresholds,
        )

        self.assertTrue(csv_path.exists())
        self.assertTrue(html_path.exists())

        with open(csv_path, encoding="utf-8-sig", newline="") as f_csv:
            rows = list(csv.DictReader(f_csv))
        self.assertEqual(len(rows), len(pairs))
        self.assertIn("reviewer_notes", rows[0])
        self.assertIn("is_false_positive", rows[0])

        html_content = html_path.read_text(encoding="utf-8")
        self.assertIn("Q001", html_content)
        self.assertIn("Q015", html_content)
        self.assertIn("Phát hiện sai", html_content)


if __name__ == "__main__":
    unittest.main()
