"""Bộ kiểm thử đơn vị cho module tích hợp embedding `multilingual-e5-base` (T3.4).

Chức năng chính:
- Kiểm tra chuẩn hóa văn bản tiếng Việt (Unicode NFC, loại ký tự điều khiển, gộp khoảng trắng).
- Kiểm tra quy ước tiền tố E5 (`query: ` / `passage: `) và tránh gắn trùng tiền tố.
- Kiểm tra chuẩn hóa vector L2, tính cosine similarity và nhận diện thiết bị CPU/GPU.
- Kiểm tra cơ chế lazy-load một lần của `SentenceTransformerAdapter` bằng mock model.
"""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.exceptions import AppException  # noqa: E402
from app.pipelines.question_bank.embedding import (  # noqa: E402
    SentenceTransformerAdapter,
    cosine_similarity,
    format_embedding_input,
    l2_normalize_vector,
    normalize_text,
    resolve_device,
    uses_e5_prefix,
)


class _FakeVector:
    """Giả lập mảng vector có phương thức `.tolist()` giống numpy.ndarray."""

    def __init__(self, values: list[float]) -> None:
        """Lưu danh sách giá trị số thực của vector giả lập."""
        self._values = values

    def tolist(self) -> list[float]:
        """Trả về bản sao danh sách float."""
        return list(self._values)


class TestEmbeddingPreprocessingAndAdapter(unittest.TestCase):
    """Kiểm thử tiền xử lý đầu vào và adapter mô hình `multilingual-e5-base`."""

    def test_normalize_text_nfc_and_whitespace(self) -> None:
        """Chuẩn hóa Unicode NFD sang NFC, bỏ ký tự điều khiển và gộp khoảng trắng."""
        # 'Tiếng' ở dạng tổ hợp NFD (e + dấu mũ + dấu sắc)
        nfd_text = "  Tie\u0302\u0301ng\tViệt\n\x00  là   ngôn ngữ  "
        self.assertEqual(normalize_text(nfd_text), "Tiếng Việt là ngôn ngữ")

    def test_format_embedding_input_e5_prefixes(self) -> None:
        """Gắn đúng tiền tố `query:` / `passage:` và không gắn lặp nếu đã có sẵn."""
        self.assertEqual(
            format_embedding_input("Process khác gì Thread?", input_type="query"),
            "query: Process khác gì Thread?",
        )
        self.assertEqual(
            format_embedding_input("Process khác gì Thread?", input_type="passage"),
            "passage: Process khác gì Thread?",
        )
        # Không bị thành "query: passage: ..."
        self.assertEqual(
            format_embedding_input("passage: Process khác gì Thread?", input_type="query"),
            "query: Process khác gì Thread?",
        )
        # Khi tắt prefix (cho mô hình khác không phải E5)
        self.assertEqual(
            format_embedding_input("Process khác gì Thread?", input_type="query", use_prefix=False),
            "Process khác gì Thread?",
        )

    def test_format_embedding_input_rejects_empty_or_invalid_type(self) -> None:
        """Phải ném ValueError nếu chuỗi rỗng hoặc input_type sai."""
        with self.assertRaises(ValueError):
            format_embedding_input("   \t\n  ", input_type="query")
        with self.assertRaises(ValueError):
            format_embedding_input("query:   ", input_type="query")
        with self.assertRaises(ValueError):
            format_embedding_input("Câu hỏi", input_type="invalid")  # type: ignore[arg-type]

    def test_uses_e5_prefix_detection(self) -> None:
        """Nhận diện đúng họ mô hình E5 và phân biệt với mô hình khác như BGE-M3."""
        self.assertTrue(uses_e5_prefix("intfloat/multilingual-e5-base"))
        self.assertTrue(uses_e5_prefix("intfloat/multilingual-e5-large"))
        self.assertFalse(uses_e5_prefix("BAAI/bge-m3"))

    def test_l2_normalize_and_cosine_similarity(self) -> None:
        """Vector sau chuẩn hóa L2 phải có độ dài = 1 và cosine của chính nó = 1."""
        vec = l2_normalize_vector([3.0, 4.0, 0.0])
        norm = math.sqrt(sum(x * x for x in vec))
        self.assertAlmostEqual(norm, 1.0, places=6)
        self.assertAlmostEqual(cosine_similarity(vec, vec), 1.0, places=6)
        self.assertAlmostEqual(cosine_similarity([1.0, 0.0], [0.0, 1.0]), 0.0, places=6)

    def test_resolve_device_validation(self) -> None:
        """Thiết bị `cpu` trả về `cpu`; thiết bị sai tên phải ném AppException."""
        self.assertEqual(resolve_device("cpu"), "cpu")
        with self.assertRaises(AppException) as ctx:
            resolve_device("tpu-v99")
        self.assertEqual(ctx.exception.error_code, "INVALID_EMBEDDING_DEVICE")

    def test_adapter_lazy_loads_once_and_formats_e5_inputs(self) -> None:
        """Adapter chỉ tải model một lần duy nhất, truyền đúng tiền tố và chuẩn hóa L2."""
        fake_model = MagicMock()
        fake_model.get_embedding_dimension.return_value = 4
        fake_model.encode.return_value = [_FakeVector([3.0, 4.0, 0.0, 0.0])]

        fake_st_module = MagicMock()
        fake_st_module.SentenceTransformer.return_value = fake_model

        with patch.dict(sys.modules, {"sentence_transformers": fake_st_module}):
            adapter = SentenceTransformerAdapter(
                model_name="intfloat/multilingual-e5-base",
                device="cpu",
            )
            # Chưa nạp model khi mới khởi tạo
            fake_st_module.SentenceTransformer.assert_not_called()

            vectors_1 = adapter.encode(["Phân biệt REST và SOAP"], input_type="query")
            vectors_2 = adapter.encode(["So sánh REST với SOAP"], input_type="passage")

            # Chỉ gọi khởi tạo SentenceTransformer đúng 1 lần duy nhất
            fake_st_module.SentenceTransformer.assert_called_once_with(
                "intfloat/multilingual-e5-base",
                device="cpu",
            )
            self.assertEqual(adapter.dimension, 4)

            # Kiểm tra tiền tố E5 được gắn trước khi đưa vào model.encode
            first_call_texts = fake_model.encode.call_args_list[0].args[0]
            second_call_texts = fake_model.encode.call_args_list[1].args[0]
            self.assertEqual(first_call_texts, ["query: Phân biệt REST và SOAP"])
            self.assertEqual(second_call_texts, ["passage: So sánh REST với SOAP"])

            # Kiểm tra vector trả về có độ dài chuẩn L2 = 1.0
            norm_1 = math.sqrt(sum(x * x for x in vectors_1[0]))
            norm_2 = math.sqrt(sum(x * x for x in vectors_2[0]))
            self.assertAlmostEqual(norm_1, 1.0, places=6)
            self.assertAlmostEqual(norm_2, 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
