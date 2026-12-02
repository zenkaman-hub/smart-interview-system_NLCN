"""Bộ kiểm thử đơn vị cho module lưu trữ & quản lý chỉ mục vector (T3.6).

Chức năng chính:
- Kiểm tra lưu, tải lại và truy xuất vector theo `question_id`.
- Kiểm tra cơ chế cache theo `text_hash` (không tạo lại embedding khi nội dung không đổi).
- Kiểm tra cập nhật vector khi câu hỏi đổi nội dung và xóa vector khi câu hỏi không còn hợp lệ.
- Kiểm tra đồng bộ theo trạng thái `APPROVED` và cắt tỉa (`prune_missing`) từ nguồn Spring Boot/MySQL.
- Kiểm tra phát hiện mất nhất quán ID-vector và tự động nạp lại chỉ mục khi FastAPI khởi động.
"""

from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.config import Settings  # noqa: E402
from app.core.exceptions import AppException  # noqa: E402
from app.main import create_app  # noqa: E402
from app.pipelines.question_bank.embedding import BaseEmbeddingAdapter, InputType  # noqa: E402
from app.pipelines.question_bank.index_store import LocalEmbeddingIndex  # noqa: E402
from app.services.embedding_service import EmbeddingService  # noqa: E402


class _DeterministicMockAdapter(BaseEmbeddingAdapter):
    """Adapter giả lập sinh vector xác định và đếm số lần gọi encode để kiểm tra cache."""

    def __init__(self, *, model_name: str = "intfloat/multilingual-e5-base-mock", dim: int = 8) -> None:
        """Khởi tạo adapter giả lập với tên mô hình và số chiều vector."""
        super().__init__(model_name=model_name, device="cpu")
        self._dim = dim
        self.total_encoded_texts = 0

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
        """Tạo vector xác định từ SHA-256 và cộng dồn bộ đếm số văn bản đã mã hóa."""
        self.total_encoded_texts += len(texts)
        vectors: list[list[float]] = []
        for text in texts:
            digest = hashlib.sha256(f"{self.model_name}:{input_type}:{text}".encode("utf-8")).digest()
            vec = [float((digest[i % len(digest)] % 25) + 1) for i in range(self._dim)]
            vectors.append(vec)
        return vectors


class TestLocalEmbeddingIndex(unittest.TestCase):
    """Kiểm thử đầy đủ các tính năng lưu trữ, cache, cập nhật và xóa của LocalEmbeddingIndex."""

    def setUp(self) -> None:
        """Tạo thư mục tạm sạch và bộ bản ghi câu hỏi mẫu cho mỗi test case."""
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.storage_dir = Path(self._tmp_dir.name) / "embeddings"
        self.adapter = _DeterministicMockAdapter(dim=8)
        self.service = EmbeddingService(adapter=self.adapter)
        self.sample_records = [
            {
                "question_id": "BE_API_001",
                "question_text": "REST API và SOAP API khác nhau như thế nào?",
                "topic_ids": ["REST_API", "WEB"],
                "position_ids": ["BACKEND_DEVELOPER"],
                "review_status": "APPROVED",
            },
            {
                "question_id": "GEN_OS_001",
                "question_text": "Trình bày sự khác nhau giữa process và thread.",
                "topic_ids": ["OPERATING_SYSTEMS"],
                "position_ids": ["GENERAL_IT"],
                "review_status": "APPROVED",
            },
            {
                "question_id": "DB_SQL_001",
                "question_text": "Index trong SQL hoạt động như thế nào?",
                "topic_ids": ["DATABASE"],
                "position_ids": ["BACKEND_DEVELOPER"],
                "review_status": "PENDING_REVIEW",
            },
        ]

    def tearDown(self) -> None:
        """Dọn dẹp thư mục tạm sau khi kết thúc mỗi test case."""
        self._tmp_dir.cleanup()

    def test_save_load_and_retrieve_vector_by_id(self) -> None:
        """Lưu chỉ mục xuống đĩa, tải lại từ đầu và truy xuất đúng vector + metadata theo ID."""
        index = LocalEmbeddingIndex(self.storage_dir, model_name=self.service.model_name)
        summary = index.sync_from_records(self.sample_records, self.service)

        self.assertEqual(summary.total_in_index, 3)
        self.assertEqual(summary.dimension, 8)
        self.assertEqual(summary.encoded_count, 3)
        self.assertTrue(summary.saved_to_disk)

        # Tải lại vào một thực thể mới hoàn toàn
        reloaded = LocalEmbeddingIndex(self.storage_dir)
        self.assertTrue(reloaded.load())
        self.assertEqual(reloaded.count, 3)
        self.assertEqual(reloaded.dimension, 8)

        vec = reloaded.get_vector("BE_API_001")
        entry = reloaded.get_entry("BE_API_001")
        self.assertIsNotNone(vec)
        self.assertEqual(len(vec or []), 8)
        self.assertIsNotNone(entry)
        self.assertEqual(entry.question_text, "REST API và SOAP API khác nhau như thế nào?")
        self.assertEqual(entry.topic_ids, ["REST_API", "WEB"])
        self.assertIsNone(reloaded.get_vector("NON_EXISTENT_ID"))

    def test_cache_reuses_vectors_when_text_unchanged(self) -> None:
        """Đồng bộ lần 2 với cùng nội dung phải tái sử dụng 100% cache, không gọi model encode."""
        index = LocalEmbeddingIndex(self.storage_dir, model_name=self.service.model_name)
        first = index.sync_from_records(self.sample_records, self.service)
        self.assertEqual(first.encoded_count, 3)
        self.assertEqual(self.adapter.total_encoded_texts, 3)

        second = index.sync_from_records(self.sample_records, self.service)
        self.assertEqual(second.encoded_count, 0)
        self.assertEqual(second.reused_count, 3)
        self.assertEqual(self.adapter.total_encoded_texts, 3)

    def test_update_vector_when_question_text_changes(self) -> None:
        """Khi nội dung 1 câu hỏi thay đổi, chỉ encode lại đúng câu đó và giữ nguyên câu còn lại."""
        index = LocalEmbeddingIndex(self.storage_dir, model_name=self.service.model_name)
        index.sync_from_records(self.sample_records, self.service)
        old_vec_api = index.get_vector("BE_API_001")
        old_vec_os = index.get_vector("GEN_OS_001")

        updated_records = [dict(r) for r in self.sample_records]
        updated_records[0]["question_text"] = "So sánh chi tiết RESTful API và GraphQL trong thực tế."

        summary = index.sync_from_records(updated_records, self.service)
        self.assertEqual(summary.encoded_count, 1)
        self.assertEqual(summary.reused_count, 2)
        self.assertEqual(summary.updated_count, 1)

        self.assertNotEqual(index.get_vector("BE_API_001"), old_vec_api)
        self.assertEqual(index.get_vector("GEN_OS_001"), old_vec_os)
        self.assertEqual(
            index.get_entry("BE_API_001").question_text,  # type: ignore[union-attr]
            "So sánh chi tiết RESTful API và GraphQL trong thực tế.",
        )

    def test_remove_invalid_unapproved_and_pruned_questions(self) -> None:
        """Xóa vector khi câu bị chuyển khỏi APPROVED, có trong remove_ids hoặc không còn trong nguồn."""
        index = LocalEmbeddingIndex(self.storage_dir, model_name=self.service.model_name)
        # Ban đầu chỉ đồng bộ câu APPROVED (bỏ qua DB_SQL_001 đang PENDING_REVIEW)
        s1 = index.sync_from_records(self.sample_records, self.service, approved_only=True)
        self.assertEqual(s1.total_in_index, 2)
        self.assertEqual(s1.skipped_unapproved_count, 1)
        self.assertFalse(index.has_question("DB_SQL_001"))

        # BE_API_001 bị chuyển sang REJECTED => phải bị gỡ khỏi chỉ mục
        changed = [
            {
                "question_id": "BE_API_001",
                "question_text": "REST API và SOAP API khác nhau như thế nào?",
                "review_status": "REJECTED",
            },
            {
                "question_id": "DB_SQL_001",
                "question_text": "Index trong SQL hoạt động như thế nào?",
                "review_status": "APPROVED",
            },
        ]
        s2 = index.sync_from_records(changed, self.service, approved_only=True)
        self.assertFalse(index.has_question("BE_API_001"))
        self.assertTrue(index.has_question("GEN_OS_001"))
        self.assertTrue(index.has_question("DB_SQL_001"))
        self.assertEqual(s2.removed_count, 1)

        # Đồng bộ toàn tập với prune_missing=True => xóa GEN_OS_001 vì không còn trong nguồn
        s3 = index.sync_from_records(
            [changed[1]],
            self.service,
            approved_only=True,
            prune_missing=True,
        )
        self.assertEqual(s3.total_in_index, 1)
        self.assertEqual(s3.removed_count, 1)
        self.assertEqual(index.list_question_ids(), ["DB_SQL_001"])

    def test_validate_consistency_detects_corrupted_vectors_file(self) -> None:
        """Phát hiện lỗi nhất quán nếu tệp `vectors.npy` bị lệch số hàng so với `metadata.json`."""
        index = LocalEmbeddingIndex(self.storage_dir, model_name=self.service.model_name)
        index.sync_from_records(self.sample_records[:2], self.service)

        # Ghi đè vectors.npy bằng ma trận chỉ có 1 hàng (lệch với 2 bản ghi trong metadata.json)
        with open(index.vectors_path, "wb") as f_vec:
            np.save(f_vec, np.ones((1, 8), dtype=np.float32))

        broken = LocalEmbeddingIndex(self.storage_dir)
        with self.assertRaises(AppException) as ctx:
            broken.load()
        self.assertEqual(ctx.exception.error_code, "EMBEDDING_INDEX_CORRUPTED")

    def test_fastapi_lifespan_auto_loads_saved_index_on_startup(self) -> None:
        """FastAPI lifespan phải tự động nạp lại chỉ mục vector vào `app.state.embedding_index`."""
        index = LocalEmbeddingIndex(self.storage_dir, model_name=self.service.model_name)
        index.sync_from_records(self.sample_records[:2], self.service)

        settings = Settings(
            app_env="testing",
            embedding_model=self.service.model_name,
            embedding_cache_dir=str(self.storage_dir),
        )
        app = create_app(settings)
        with TestClient(app):
            loaded_index: LocalEmbeddingIndex = app.state.embedding_index
            self.assertEqual(loaded_index.count, 2)
            self.assertEqual(loaded_index.dimension, 8)
            self.assertIsNotNone(loaded_index.get_vector("BE_API_001"))


if __name__ == "__main__":
    unittest.main()
