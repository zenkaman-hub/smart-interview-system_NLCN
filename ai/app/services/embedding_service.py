"""Service đóng gói chức năng tạo vector embedding tái sử dụng cho AI Service (T3.5).

Chức năng chính:
- Chuẩn hóa văn bản đầu vào (Unicode NFC, xử lý khoảng trắng, ký tự thừa và chuỗi rỗng).
- Tạo vector embedding cho một câu hỏi đơn lẻ (`embed_text`) và nhiều câu hỏi theo batch (`embed_texts`).
- Chuẩn hóa vector L2 phục vụ so sánh cosine similarity.
- Kiểm tra chặt chẽ dữ liệu đầu vào/đầu ra và xử lý lỗi khi mô hình chưa được khởi tạo.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.pipelines.question_bank.embedding import (
    PIPELINE_VERSION,
    BaseEmbeddingAdapter,
    InputType,
    SentenceTransformerAdapter,
    l2_normalize_vector,
    normalize_text,
)
from app.schemas.common import ErrorDetail, PipelineMeta


@dataclass(frozen=True)
class SingleEmbeddingResult:
    """Kết quả tạo embedding cho một câu hỏi đơn lẻ kèm metadata phiên bản."""

    vector: list[float]
    dimension: int
    input_type: InputType
    normalized: bool
    normalized_text: str
    meta: PipelineMeta


@dataclass(frozen=True)
class BatchEmbeddingResult:
    """Kết quả tạo embedding cho nhiều câu hỏi theo batch kèm metadata phiên bản."""

    embeddings: list[list[float]]
    dimension: int
    count: int
    input_type: InputType
    normalized: bool
    normalized_texts: list[str]
    meta: PipelineMeta


class EmbeddingService:
    """Service tái sử dụng để chuẩn hóa văn bản và sinh vector embedding đơn lẻ hoặc theo batch."""

    def __init__(
        self,
        adapter: BaseEmbeddingAdapter | None = None,
        *,
        batch_size: int = 32,
        max_texts_per_call: int = 64,
        max_text_length: int = 4000,
        auto_load_model: bool = True,
        pipeline_version: str = PIPELINE_VERSION,
    ) -> None:
        """Khởi tạo EmbeddingService với adapter mô hình và các giới hạn kiểm tra đầu vào."""
        self._adapter = adapter
        self.batch_size = batch_size
        self.max_texts_per_call = max_texts_per_call
        self.max_text_length = max_text_length
        self.auto_load_model = auto_load_model
        self.pipeline_version = pipeline_version

    @property
    def is_ready(self) -> bool:
        """Trả về True nếu adapter đã được gắn và mô hình đã khởi tạo trong bộ nhớ."""
        return self._adapter is not None and self._adapter.is_loaded

    @property
    def model_name(self) -> str:
        """Trả về tên mô hình embedding đang cấu hình."""
        if self._adapter is None:
            return "uninitialized"
        return self._adapter.model_name

    def initialize(self) -> None:
        """Chủ động khởi tạo (warmup) mô hình embedding trước khi xử lý yêu cầu."""
        if self._adapter is None:
            raise AppException(
                error_code="EMBEDDING_MODEL_NOT_INITIALIZED",
                message="Mô hình embedding chưa được cấu hình hoặc khởi tạo.",
                status_code=503,
            )
        self._adapter.warmup()

    def _ensure_model_ready(self) -> BaseEmbeddingAdapter:
        """Đảm bảo adapter tồn tại và mô hình sẵn sàng; ném AppException nếu chưa khởi tạo."""
        if self._adapter is None:
            raise AppException(
                error_code="EMBEDDING_MODEL_NOT_INITIALIZED",
                message="Mô hình embedding chưa được khởi tạo.",
                status_code=503,
            )

        if not self._adapter.is_loaded:
            if not self.auto_load_model:
                raise AppException(
                    error_code="EMBEDDING_MODEL_NOT_INITIALIZED",
                    message=(
                        "Mô hình embedding chưa được khởi tạo. "
                        "Hãy gọi `initialize()` trước khi tạo vector."
                    ),
                    status_code=503,
                )
            self._adapter.warmup()

        return self._adapter

    def preprocess_text(self, text: str, *, field_name: str = "text") -> str:
        """Chuẩn hóa văn bản đầu vào, bỏ khoảng trắng/ký tự thừa và kiểm tra rỗng/độ dài."""
        if not isinstance(text, str):
            raise AppException(
                error_code="INVALID_EMBEDDING_INPUT",
                message="Văn bản đầu vào phải là chuỗi ký tự (str).",
                status_code=422,
                details=[ErrorDetail(field=field_name, issue="Giá trị phải có kiểu str.")],
            )

        cleaned = normalize_text(text)
        if not cleaned:
            raise AppException(
                error_code="EMPTY_EMBEDDING_TEXT",
                message="Văn bản đầu vào không được rỗng hoặc chỉ chứa khoảng trắng.",
                status_code=422,
                details=[ErrorDetail(field=field_name, issue="Chuỗi rỗng sau khi chuẩn hóa.")],
            )

        if len(cleaned) > self.max_text_length:
            raise AppException(
                error_code="EMBEDDING_TEXT_TOO_LONG",
                message=(
                    f"Văn bản vượt quá giới hạn tối đa {self.max_text_length} ký tự "
                    f"(hiện tại: {len(cleaned)})."
                ),
                status_code=422,
                details=[
                    ErrorDetail(
                        field=field_name,
                        issue=f"Độ dài vượt quá {self.max_text_length} ký tự.",
                    )
                ],
            )

        return cleaned

    def _validate_input_type(self, input_type: str) -> InputType:
        """Kiểm tra `input_type` chỉ nhận `'query'` hoặc `'passage'`."""
        if input_type not in ("query", "passage"):
            raise AppException(
                error_code="INVALID_EMBEDDING_INPUT_TYPE",
                message=f"input_type không hợp lệ: {input_type!r}. Chỉ chấp nhận 'query' hoặc 'passage'.",
                status_code=422,
                details=[ErrorDetail(field="input_type", issue="Phải là 'query' hoặc 'passage'.")],
            )
        return input_type  # type: ignore[return-value]

    def _validate_and_finalize_vectors(
        self,
        raw_vectors: Sequence[Sequence[float]],
        expected_count: int,
        normalize: bool,
    ) -> tuple[list[list[float]], int]:
        """Kiểm tra tính hợp lệ của vector đầu ra (số lượng, số chiều, NaN/Inf) và chuẩn hóa L2."""
        if len(raw_vectors) != expected_count:
            raise AppException(
                error_code="EMBEDDING_OUTPUT_MISMATCH",
                message=(
                    f"Số lượng vector đầu ra ({len(raw_vectors)}) không khớp "
                    f"số lượng văn bản đầu vào ({expected_count})."
                ),
                status_code=500,
            )

        finalized: list[list[float]] = []
        expected_dim: int | None = None

        for idx, vec in enumerate(raw_vectors):
            floats = [float(val) for val in vec]
            if not floats:
                raise AppException(
                    error_code="EMBEDDING_OUTPUT_INVALID",
                    message=f"Vector đầu ra tại vị trí {idx} bị rỗng.",
                    status_code=500,
                )

            if expected_dim is None:
                expected_dim = len(floats)
            elif len(floats) != expected_dim:
                raise AppException(
                    error_code="EMBEDDING_DIMENSION_MISMATCH",
                    message=(
                        f"Vector tại vị trí {idx} có số chiều {len(floats)}, "
                        f"không khớp kích thước chuẩn {expected_dim}."
                    ),
                    status_code=500,
                )

            if any(not math.isfinite(val) for val in floats):
                raise AppException(
                    error_code="EMBEDDING_OUTPUT_INVALID",
                    message=f"Vector đầu ra tại vị trí {idx} chứa giá trị không hợp lệ (NaN/Inf).",
                    status_code=500,
                )

            finalized.append(l2_normalize_vector(floats) if normalize else floats)

        return finalized, expected_dim or 0

    def _build_meta(self, adapter: BaseEmbeddingAdapter) -> PipelineMeta:
        """Tạo đối tượng `PipelineMeta` chuẩn đính kèm kết quả suy luận."""
        return PipelineMeta(
            model_version=adapter.model_name,
            pipeline_version=self.pipeline_version,
        )

    def embed_text(
        self,
        text: str,
        *,
        input_type: InputType = "passage",
        normalize: bool = True,
    ) -> SingleEmbeddingResult:
        """Tạo vector embedding cho một câu hỏi đơn lẻ."""
        batch_result = self.embed_texts(
            [text],
            input_type=input_type,
            normalize=normalize,
        )
        return SingleEmbeddingResult(
            vector=batch_result.embeddings[0],
            dimension=batch_result.dimension,
            input_type=batch_result.input_type,
            normalized=batch_result.normalized,
            normalized_text=batch_result.normalized_texts[0],
            meta=batch_result.meta,
        )

    def embed_texts(
        self,
        texts: Sequence[str],
        *,
        input_type: InputType = "passage",
        normalize: bool = True,
        batch_size: int | None = None,
    ) -> BatchEmbeddingResult:
        """Tạo vector embedding cho nhiều câu hỏi trong một lần gọi (batch)."""
        validated_type = self._validate_input_type(input_type)

        if isinstance(texts, (str, bytes)) or not isinstance(texts, Sequence):
            raise AppException(
                error_code="INVALID_EMBEDDING_INPUT",
                message="Tham số `texts` phải là một danh sách chuỗi.",
                status_code=422,
                details=[ErrorDetail(field="texts", issue="Phải là danh sách các chuỗi ký tự.")],
            )

        if len(texts) == 0:
            raise AppException(
                error_code="EMPTY_EMBEDDING_BATCH",
                message="Danh sách văn bản đầu vào không được rỗng.",
                status_code=422,
                details=[ErrorDetail(field="texts", issue="Cần ít nhất 1 văn bản.")],
            )

        if len(texts) > self.max_texts_per_call:
            raise AppException(
                error_code="EMBEDDING_BATCH_TOO_LARGE",
                message=(
                    f"Số lượng văn bản ({len(texts)}) vượt quá giới hạn tối đa "
                    f"{self.max_texts_per_call} câu/lần gọi."
                ),
                status_code=422,
                details=[
                    ErrorDetail(
                        field="texts",
                        issue=f"Tối đa {self.max_texts_per_call} văn bản mỗi lần gọi.",
                    )
                ],
            )

        normalized_texts = [
            self.preprocess_text(item, field_name=f"texts[{idx}]")
            for idx, item in enumerate(texts)
        ]

        adapter = self._ensure_model_ready()
        effective_batch_size = batch_size or self.batch_size
        raw_vectors = adapter.encode(
            normalized_texts,
            input_type=validated_type,
            normalize=normalize,
            batch_size=effective_batch_size,
        )
        final_vectors, dimension = self._validate_and_finalize_vectors(
            raw_vectors=raw_vectors,
            expected_count=len(normalized_texts),
            normalize=normalize,
        )

        return BatchEmbeddingResult(
            embeddings=final_vectors,
            dimension=dimension,
            count=len(final_vectors),
            input_type=validated_type,
            normalized=normalize,
            normalized_texts=normalized_texts,
            meta=self._build_meta(adapter),
        )


def create_embedding_service(settings: Settings | None = None) -> EmbeddingService:
    """Khởi tạo thực thể `EmbeddingService` mới dựa trên cấu hình môi trường."""
    active_settings = settings or get_settings()
    adapter = SentenceTransformerAdapter(
        model_name=active_settings.embedding_model,
        device=active_settings.embedding_device,
    )
    return EmbeddingService(
        adapter=adapter,
        batch_size=active_settings.embedding_batch_size,
        max_texts_per_call=active_settings.embedding_max_texts_per_request,
        max_text_length=active_settings.embedding_max_text_length,
        auto_load_model=True,
    )


@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    """Trả về thực thể `EmbeddingService` dùng chung (singleton) trong suốt vòng đời ứng dụng."""
    return create_embedding_service()
