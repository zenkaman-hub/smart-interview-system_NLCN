"""Pydantic schema cho các endpoint Embedding và Đồng bộ chỉ mục vector (`/api/v1/embeddings`).

Chức năng chính:
- Định nghĩa request/response cho `POST /api/v1/embeddings` (có giới hạn batch và độ dài text).
- Định nghĩa request/response cho `POST /api/v1/embeddings/index/sync` (đồng bộ câu hỏi `APPROVED` từ Spring Boot).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import PipelineMeta

InputTypeLiteral = Literal["query", "passage"]


class EmbeddingRequest(BaseModel):
    """Payload đầu vào cho endpoint `POST /api/v1/embeddings`."""

    texts: list[str] = Field(
        ...,
        min_length=1,
        max_length=64,
        description="Danh sách câu hỏi/văn bản cần tạo vector embedding (1–64 chuỗi/request).",
    )
    input_type: InputTypeLiteral = Field(
        default="passage",
        description="Vai trò văn bản theo chuẩn E5: `'query'` (tìm kiếm) hoặc `'passage'` (kho câu hỏi).",
    )
    normalize: bool = Field(
        default=True,
        description="Chuẩn hóa L2 vector đầu ra (||v||_2 = 1) để tính cosine similarity bằng dot product.",
    )

    @field_validator("texts")
    @classmethod
    def validate_texts_items(cls, value: list[str]) -> list[str]:
        """Kiểm tra từng chuỗi không được rỗng/chỉ chứa khoảng trắng và không quá 4000 ký tự."""
        for idx, item in enumerate(value):
            if not item or not item.strip():
                raise ValueError(f"Phần tử texts[{idx}] không được rỗng hoặc chỉ chứa khoảng trắng.")
            if len(item) > 4000:
                raise ValueError(f"Phần tử texts[{idx}] vượt quá giới hạn 4000 ký tự.")
        return value


class EmbeddingResponseData(BaseModel):
    """Dữ liệu kết quả trả về trong `ApiResponse.data` của `POST /api/v1/embeddings`."""

    embeddings: list[list[float]]
    dimension: int
    count: int
    input_type: InputTypeLiteral
    normalized: bool
    meta: PipelineMeta


class IndexSyncQuestionItem(BaseModel):
    """Một bản ghi câu hỏi tối thiểu gửi từ Spring Boot để đồng bộ chỉ mục vector (`DEC-005`)."""

    question_id: str = Field(..., min_length=1, max_length=128)
    question_text: str = Field(..., min_length=1, max_length=4000)
    topic_ids: list[str] = Field(default_factory=list)
    position_ids: list[str] = Field(default_factory=list)
    review_status: str = Field(default="APPROVED")

    @field_validator("question_id", "question_text")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        """Loại khoảng trắng đầu/cuối và đảm bảo không rỗng."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Giá trị không được rỗng hoặc chỉ chứa khoảng trắng.")
        return cleaned


class IndexSyncRequest(BaseModel):
    """Payload đầu vào cho endpoint `POST /api/v1/embeddings/index/sync`."""

    records: list[IndexSyncQuestionItem] = Field(
        default_factory=list,
        max_length=500,
        description="Danh sách câu hỏi cần thêm mới hoặc cập nhật vào chỉ mục.",
    )
    remove_ids: list[str] = Field(
        default_factory=list,
        max_length=500,
        description="Danh sách `question_id` cần xóa khỏi chỉ mục (câu bị gỡ/từ chối).",
    )
    approved_only: bool = Field(
        default=True,
        description="Chỉ đưa câu `APPROVED` vào chỉ mục và tự xóa câu chuyển sang trạng thái khác.",
    )
    prune_missing: bool = Field(
        default=False,
        description="Nếu True, xóa toàn bộ ID cũ không có trong `records` (dùng khi đồng bộ toàn tập).",
    )
    force_reencode: bool = Field(
        default=False,
        description="Bỏ qua cache và tạo lại vector cho toàn bộ `records` hợp lệ.",
    )

    @model_validator(mode="after")
    def ensure_has_operation(self) -> IndexSyncRequest:
        """Đảm bảo request có ít nhất một bản ghi cần đồng bộ hoặc ID cần xóa (hoặc prune_missing)."""
        if not self.records and not self.remove_ids and not self.prune_missing:
            raise ValueError("Cần cung cấp ít nhất `records`, `remove_ids` hoặc bật `prune_missing`.")
        return self


class IndexSyncResponseData(BaseModel):
    """Thống kê trả về trong `ApiResponse.data` của `POST /api/v1/embeddings/index/sync`."""

    total_in_index: int
    dimension: int
    encoded_count: int
    reused_count: int
    updated_count: int
    removed_count: int
    skipped_unapproved_count: int
    saved_to_disk: bool
    meta: PipelineMeta
