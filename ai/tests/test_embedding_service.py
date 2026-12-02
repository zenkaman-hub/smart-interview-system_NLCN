"""Bộ kiểm thử đơn vị cho EmbeddingService (T3.5).

Chức năng chính:
- Kiểm tra chuẩn hóa văn bản đầu vào (khoảng trắng, ký tự thừa, chuỗi rỗng, giới hạn độ dài).
- Kiểm tra tạo embedding đơn lẻ (`embed_text`) và theo batch nhiều câu hỏi (`embed_texts`).
- Kiểm tra chuẩn hóa vector L2 (phục vụ cosine similarity) và chế độ không chuẩn hóa.
- Kiểm tra xử lý lỗi khi mô hình chưa khởi tạo và khi dữ liệu đầu vào/đầu ra không hợp lệ.
"""

from __future__ import annotations

import hashlib
import math
import sys
import unittest
from collections.abc import Sequence
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.exceptions import AppException  # noqa: E402
from app.pipelines.question_bank.embedding import (  # noqa: E402
    BaseEmbeddingAdapter,
    InputType,
    cosine_similarity,
)
from app.services.embedding_service import EmbeddingService  # noqa: E402


class _MockEmbeddingAdapter(BaseEmbeddingAdapter):
    """Adapter giả lập sinh vector xác định theo nội dung để chạy unit test nhanh."""

    def __init__(
        self,
        *,
        dim: int = 8,
        initially_loaded: bool = True,
        override_output: list[list[float]] | None = None,
    ) -> None:
        """Khởi tạo adapter giả lập với kích thước vector và trạng thái tải tùy chọn."""
        super().__init__(model_name="intfloat/multilingual-e5-base-mock", device="cpu")
        self._dim = dim
        self._loaded = initially_loaded
        self._override_output = override_output
        self.encode_calls: list[dict] = []

    @property
    def is_loaded(self) -> bool:
        """Trả về trạng thái đã nạp giả lập."""
        return self._loaded

    @property
    def dimension(self) -> int:
        """Trả về số chiều vector giả lập."""
        return self._dim

    def warmup(self) -> None:
        """Đánh dấu mô hình giả lập đã sẵn sàng."""
        self._loaded = True

    def encode(
        self,
        texts: Sequence[str],
        input_type: InputType = "passage",
        normalize: bool = True,
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Sinh vector xác định dựa trên hash SHA-256 của từng văn bản."""
        self.encode_calls.append(
            {
                "texts": list(texts),
                "input_type": input_type,
                "normalize": normalize,
                "batch_size": batch_size,
            }
        )
        if self._override_output is not None:
            return self._override_output

        vectors: list[list[float]] = []
        for text in texts:
            digest = hashlib.sha256(f"{input_type}:{text}".encode("utf-8")).digest()
            # Sinh giá trị khác 0 có độ lớn > 1 để kiểm tra bước chuẩn hóa L2 của service
            vec = [float((digest[i % len(digest)] % 20) + 1) for i in range(self._dim)]
            vectors.append(vec)
        return vectors


class TestEmbeddingService(unittest.TestCase):
    """Kiểm thử toàn diện các chức năng của EmbeddingService (T3.5)."""

    def test_preprocess_text_cleans_whitespace_and_rejects_empty(self) -> None:
        """Chuẩn hóa khoảng trắng/ký tự điều khiển và báo lỗi 422 khi chuỗi rỗng hoặc quá dài."""
        service = EmbeddingService(adapter=_MockEmbeddingAdapter(), max_text_length=50)
        cleaned = service.preprocess_text("  Tie\u0302\u0301ng\tViệt\n\x00  rất   hay  ")
        self.assertEqual(cleaned, "Tiếng Việt rất hay")

        with self.assertRaises(AppException) as empty_ctx:
            service.preprocess_text("   \t\n  ")
        self.assertEqual(empty_ctx.exception.error_code, "EMPTY_EMBEDDING_TEXT")
        self.assertEqual(empty_ctx.exception.status_code, 422)

        with self.assertRaises(AppException) as long_ctx:
            service.preprocess_text("a" * 51)
        self.assertEqual(long_ctx.exception.error_code, "EMBEDDING_TEXT_TOO_LONG")
        self.assertEqual(long_ctx.exception.status_code, 422)

    def test_embed_text_single_question_normalized(self) -> None:
        """Tạo embedding cho 1 câu hỏi đơn lẻ trả về vector chuẩn L2 = 1 và đầy đủ metadata."""
        adapter = _MockEmbeddingAdapter(dim=16)
        service = EmbeddingService(adapter=adapter)

        result = service.embed_text(
            "  Trình bày sự khác nhau giữa process và thread?  ",
            input_type="query",
            normalize=True,
        )

        self.assertEqual(result.dimension, 16)
        self.assertEqual(len(result.vector), 16)
        self.assertEqual(result.input_type, "query")
        self.assertTrue(result.normalized)
        self.assertEqual(
            result.normalized_text,
            "Trình bày sự khác nhau giữa process và thread?",
        )
        self.assertEqual(result.meta.model_version, "intfloat/multilingual-e5-base-mock")

        norm = math.sqrt(sum(v * v for v in result.vector))
        self.assertAlmostEqual(norm, 1.0, places=6)
        self.assertAlmostEqual(cosine_similarity(result.vector, result.vector), 1.0, places=6)

    def test_embed_texts_batch_processing_multiple_questions(self) -> None:
        """Xử lý nhiều câu hỏi trong một lần gọi trả về đúng số lượng và kích thước vector."""
        adapter = _MockEmbeddingAdapter(dim=12)
        service = EmbeddingService(adapter=adapter, batch_size=4, max_texts_per_call=20)
        questions = [
            f"Câu hỏi phỏng vấn IT số {idx}: Giải thích khái niệm hệ thống #{idx}."
            for idx in range(1, 11)
        ]

        result = service.embed_texts(questions, input_type="passage", normalize=True)

        self.assertEqual(result.count, 10)
        self.assertEqual(len(result.embeddings), 10)
        self.assertEqual(result.dimension, 12)
        self.assertEqual(len(adapter.encode_calls), 1)
        self.assertEqual(adapter.encode_calls[0]["batch_size"], 4)

        for vec in result.embeddings:
            self.assertEqual(len(vec), 12)
            norm = math.sqrt(sum(v * v for v in vec))
            self.assertAlmostEqual(norm, 1.0, places=6)

    def test_embed_text_without_normalization_keeps_raw_norm(self) -> None:
        """Khi `normalize=False`, vector đầu ra giữ nguyên giá trị chưa chuẩn hóa L2."""
        adapter = _MockEmbeddingAdapter(dim=4, override_output=[[3.0, 4.0, 0.0, 0.0]])
        service = EmbeddingService(adapter=adapter)

        result = service.embed_text("REST API là gì?", normalize=False)
        self.assertFalse(result.normalized)
        self.assertEqual(result.vector, [3.0, 4.0, 0.0, 0.0])

    def test_error_when_model_not_initialized(self) -> None:
        """Ném AppException 503 khi adapter chưa gắn hoặc chưa khởi tạo (auto_load_model=False)."""
        unconfigured = EmbeddingService(adapter=None)
        self.assertFalse(unconfigured.is_ready)
        with self.assertRaises(AppException) as ctx_none:
            unconfigured.embed_text("Câu hỏi mẫu")
        self.assertEqual(ctx_none.exception.error_code, "EMBEDDING_MODEL_NOT_INITIALIZED")
        self.assertEqual(ctx_none.exception.status_code, 503)

        lazy_adapter = _MockEmbeddingAdapter(initially_loaded=False)
        strict_service = EmbeddingService(adapter=lazy_adapter, auto_load_model=False)
        self.assertFalse(strict_service.is_ready)
        with self.assertRaises(AppException) as ctx_unloaded:
            strict_service.embed_text("Câu hỏi mẫu")
        self.assertEqual(ctx_unloaded.exception.error_code, "EMBEDDING_MODEL_NOT_INITIALIZED")

        # Sau khi gọi initialize(), service hoạt động bình thường
        strict_service.initialize()
        self.assertTrue(strict_service.is_ready)
        ok_res = strict_service.embed_text("Câu hỏi mẫu")
        self.assertEqual(ok_res.dimension, 8)

    def test_input_validation_errors(self) -> None:
        """Kiểm tra lỗi 422 cho danh sách rỗng, vượt giới hạn batch, sai kiểu hoặc input_type."""
        service = EmbeddingService(adapter=_MockEmbeddingAdapter(), max_texts_per_call=2)

        with self.assertRaises(AppException) as ctx_empty:
            service.embed_texts([])
        self.assertEqual(ctx_empty.exception.error_code, "EMPTY_EMBEDDING_BATCH")

        with self.assertRaises(AppException) as ctx_large:
            service.embed_texts(["Câu 1", "Câu 2", "Câu 3"])
        self.assertEqual(ctx_large.exception.error_code, "EMBEDDING_BATCH_TOO_LARGE")

        with self.assertRaises(AppException) as ctx_type:
            service.embed_texts(["Câu 1"], input_type="unknown")  # type: ignore[arg-type]
        self.assertEqual(ctx_type.exception.error_code, "INVALID_EMBEDDING_INPUT_TYPE")

        with self.assertRaises(AppException) as ctx_str:
            service.embed_texts("Không phải danh sách")  # type: ignore[arg-type]
        self.assertEqual(ctx_str.exception.error_code, "INVALID_EMBEDDING_INPUT")

    def test_output_validation_rejects_mismatch_or_nan(self) -> None:
        """Phát hiện và ném lỗi 500 nếu model trả thiếu vector, lệch chiều hoặc có NaN."""
        bad_count_service = EmbeddingService(
            adapter=_MockEmbeddingAdapter(override_output=[[1.0, 2.0]])
        )
        with self.assertRaises(AppException) as ctx_count:
            bad_count_service.embed_texts(["Câu 1", "Câu 2"])
        self.assertEqual(ctx_count.exception.error_code, "EMBEDDING_OUTPUT_MISMATCH")

        bad_dim_service = EmbeddingService(
            adapter=_MockEmbeddingAdapter(override_output=[[1.0, 2.0], [1.0, 2.0, 3.0]])
        )
        with self.assertRaises(AppException) as ctx_dim:
            bad_dim_service.embed_texts(["Câu 1", "Câu 2"])
        self.assertEqual(ctx_dim.exception.error_code, "EMBEDDING_DIMENSION_MISMATCH")

        nan_service = EmbeddingService(
            adapter=_MockEmbeddingAdapter(override_output=[[1.0, float("nan")]])
        )
        with self.assertRaises(AppException) as ctx_nan:
            nan_service.embed_text("Câu 1")
        self.assertEqual(ctx_nan.exception.error_code, "EMBEDDING_OUTPUT_INVALID")


if __name__ == "__main__":
    unittest.main()
