"""Tích hợp mô hình embedding văn bản (`intfloat/multilingual-e5-base`) cho Question Bank.

Chức năng chính:
- Chuẩn hóa văn bản tiếng Việt/Anh (Unicode NFC, loại bỏ ký tự điều khiển, gộp khoảng trắng).
- Áp dụng quy ước tiền tố bất đối xứng `query: ` và `passage: ` cho họ mô hình E5.
- Cung cấp lớp adapter `BaseEmbeddingAdapter` và `SentenceTransformerAdapter` có lazy-load
  an toàn luồng, tự chọn thiết bị CPU/GPU (CUDA) và chuẩn hóa vector L2.
"""

from __future__ import annotations

import logging
import math
import re
import threading
import unicodedata
from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any, Literal

from app.core.exceptions import AppException

logger = logging.getLogger("app.pipelines.question_bank.embedding")

InputType = Literal["query", "passage"]
PIPELINE_VERSION = "embedding-v1.0.0"

_WHITESPACE_RE = re.compile(r"\s+")
_EXISTING_E5_PREFIX_RE = re.compile(r"^(query|passage)\s*:\s*", flags=re.IGNORECASE)


def normalize_text(text: str) -> str:
    """Chuẩn hóa chuỗi đầu vào theo Unicode NFC, bỏ ký tự điều khiển và gộp khoảng trắng."""
    normalized = unicodedata.normalize("NFC", text)
    cleaned_chars = [
        " " if unicodedata.category(ch).startswith("C") else ch for ch in normalized
    ]
    return _WHITESPACE_RE.sub(" ", "".join(cleaned_chars)).strip()


def uses_e5_prefix(model_name: str) -> bool:
    """Kiểm tra tên mô hình có thuộc họ E5 cần tiền tố `query:` / `passage:` hay không."""
    lowered = model_name.lower()
    return "e5-" in lowered or "/e5" in lowered or lowered.endswith("e5")


def format_embedding_input(
    text: str,
    input_type: InputType = "passage",
    use_prefix: bool = True,
) -> str:
    """Chuẩn hóa văn bản và gắn tiền tố `query: ` hoặc `passage: ` theo chuẩn E5."""
    if input_type not in ("query", "passage"):
        raise ValueError(f"input_type không hợp lệ: {input_type!r}. Chỉ nhận 'query' hoặc 'passage'.")

    cleaned = normalize_text(text)
    if not cleaned:
        raise ValueError("Văn bản đầu vào không được rỗng sau khi chuẩn hóa.")

    if not use_prefix:
        return cleaned

    # Tránh gắn trùng tiền tố nếu chuỗi đầu vào đã bắt đầu bằng query: hoặc passage:
    body = _EXISTING_E5_PREFIX_RE.sub("", cleaned).strip()
    if not body:
        raise ValueError("Văn bản đầu vào không có nội dung sau tiền tố E5.")
    return f"{input_type}: {body}"


def l2_normalize_vector(vector: Sequence[float]) -> list[float]:
    """Chuẩn hóa L2 một vector số thực về độ dài đơn vị (||v||_2 = 1)."""
    floats = [float(x) for x in vector]
    norm = math.sqrt(sum(x * x for x in floats))
    if norm == 0.0:
        return floats
    return [x / norm for x in floats]


def cosine_similarity(vec_a: Sequence[float], vec_b: Sequence[float]) -> float:
    """Tính độ tương đồng cosine giữa hai vector cùng chiều."""
    if len(vec_a) != len(vec_b):
        raise ValueError(f"Hai vector khác số chiều: {len(vec_a)} vs {len(vec_b)}.")
    dot = sum(float(a) * float(b) for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(float(a) * float(a) for a in vec_a))
    norm_b = math.sqrt(sum(float(b) * float(b) for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def resolve_device(requested_device: str = "auto") -> str:
    """Xác định thiết bị chạy mô hình (`cuda` hoặc `cpu`) theo cấu hình và phần cứng hiện có."""
    device = requested_device.strip().lower()
    if device not in ("auto", "cpu", "cuda"):
        if device.startswith("cuda:"):
            return device
        raise AppException(
            error_code="INVALID_EMBEDDING_DEVICE",
            message=f"Thiết bị embedding không hợp lệ: {requested_device!r}.",
            status_code=400,
        )

    if device == "cpu":
        return "cpu"

    try:
        import torch  # type: ignore[import-not-found]

        cuda_available = bool(torch.cuda.is_available())
    except ImportError:
        cuda_available = False

    if device == "cuda":
        if not cuda_available:
            logger.warning("Yêu cầu chạy CUDA nhưng GPU không khả dụng; chuyển về CPU.")
            return "cpu"
        return "cuda"

    return "cuda" if cuda_available else "cpu"


class BaseEmbeddingAdapter(ABC):
    """Giao diện trừu tượng cho mọi mô hình embedding nhằm dễ mock và thay thế mô hình."""

    def __init__(self, model_name: str, device: str = "auto") -> None:
        """Khởi tạo metadata cơ bản cho adapter mô hình embedding."""
        self.model_name = model_name
        self.requested_device = device
        self._resolved_device: str | None = None

    @property
    def device(self) -> str:
        """Trả về thiết bị thực tế đang dùng để chạy mô hình."""
        if self._resolved_device is None:
            self._resolved_device = resolve_device(self.requested_device)
        return self._resolved_device

    @property
    def is_loaded(self) -> bool:
        """Cho biết mô hình embedding đã được khởi tạo trong bộ nhớ hay chưa."""
        return True

    @property
    @abstractmethod
    def dimension(self) -> int:
        """Trả về số chiều vector đầu ra của mô hình embedding."""

    @abstractmethod
    def warmup(self) -> None:
        """Nạp sẵn mô hình vào bộ nhớ (nếu chưa nạp) để tránh trễ ở yêu cầu đầu tiên."""

    @abstractmethod
    def encode(
        self,
        texts: Sequence[str],
        input_type: InputType = "passage",
        normalize: bool = True,
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Chuyển danh sách văn bản thành danh sách vector embedding."""


class SentenceTransformerAdapter(BaseEmbeddingAdapter):
    """Adapter tích hợp `sentence-transformers` (mặc định `intfloat/multilingual-e5-base`)."""

    def __init__(
        self,
        model_name: str = "intfloat/multilingual-e5-base",
        device: str = "auto",
        use_e5_prefix: bool | None = None,
    ) -> None:
        """Khởi tạo adapter với cơ chế lazy-load và tự động nhận diện quy ước tiền tố E5."""
        super().__init__(model_name=model_name, device=device)
        self.use_e5_prefix = uses_e5_prefix(model_name) if use_e5_prefix is None else use_e5_prefix
        self._model: Any = None
        self._lock = threading.Lock()

    @property
    def is_loaded(self) -> bool:
        """Kiểm tra mô hình SentenceTransformer đã được nạp vào bộ nhớ hay chưa."""
        return self._model is not None

    def _load_model(self) -> Any:
        """Tải mô hình SentenceTransformer đúng một lần duy nhất với khóa an toàn luồng."""
        if self._model is not None:
            return self._model

        with self._lock:
            if self._model is not None:
                return self._model

            try:
                from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]
            except ImportError as exc:
                raise AppException(
                    error_code="EMBEDDING_DEPENDENCY_MISSING",
                    message=(
                        "Chưa cài đặt thư viện `sentence-transformers`. "
                        "Hãy cài đặt theo hướng dẫn trong `ai/requirements.txt`."
                    ),
                    status_code=503,
                ) from exc

            target_device = self.device
            logger.info("Đang tải mô hình embedding '%s' trên thiết bị '%s'...", self.model_name, target_device)
            try:
                self._model = SentenceTransformer(self.model_name, device=target_device)
            except Exception as exc:
                logger.exception("Không thể khởi tạo mô hình embedding '%s'", self.model_name)
                raise AppException(
                    error_code="EMBEDDING_MODEL_LOAD_FAILED",
                    message=f"Không thể khởi tạo mô hình embedding '{self.model_name}'.",
                    status_code=503,
                ) from exc

            dim = self._read_model_dimension(self._model)
            logger.info(
                "Đã tải xong mô hình embedding '%s' (device=%s, dim=%s).",
                self.model_name,
                target_device,
                dim,
            )
            return self._model

    @staticmethod
    def _read_model_dimension(model: Any) -> int | None:
        """Đọc số chiều vector đầu ra tương thích cả sentence-transformers cũ và mới (v6+)."""
        if hasattr(model, "get_embedding_dimension"):
            return model.get_embedding_dimension()
        if hasattr(model, "get_sentence_embedding_dimension"):
            return model.get_sentence_embedding_dimension()
        return None

    @property
    def dimension(self) -> int:
        """Trả về kích thước chiều vector đầu ra của mô hình đang nạp."""
        model = self._load_model()
        dim = self._read_model_dimension(model)
        if dim is None:
            raise AppException(
                error_code="EMBEDDING_DIMENSION_UNKNOWN",
                message="Không xác định được kích thước vector đầu ra của mô hình.",
                status_code=500,
            )
        return int(dim)

    def warmup(self) -> None:
        """Chủ động nạp mô hình vào bộ nhớ trước khi phục vụ request."""
        self._load_model()

    def encode(
        self,
        texts: Sequence[str],
        input_type: InputType = "passage",
        normalize: bool = True,
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Chuẩn hóa văn bản, gắn tiền tố E5 (nếu áp dụng) và sinh vector embedding."""
        if not texts:
            return []

        formatted_texts = [
            format_embedding_input(text, input_type=input_type, use_prefix=self.use_e5_prefix)
            for text in texts
        ]
        model = self._load_model()

        try:
            raw_vectors = model.encode(
                formatted_texts,
                batch_size=batch_size,
                normalize_embeddings=normalize,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
        except Exception as exc:
            logger.exception("Lỗi khi suy luận embedding cho %d văn bản", len(formatted_texts))
            raise AppException(
                error_code="EMBEDDING_INFERENCE_FAILED",
                message="Không thể tạo vector embedding cho dữ liệu đầu vào.",
                status_code=500,
            ) from exc

        vectors = [vector.tolist() for vector in raw_vectors]
        if normalize:
            return [l2_normalize_vector(vec) for vec in vectors]
        return [[float(x) for x in vec] for vec in vectors]
