"""Pydantic schema cho API kiểm tra câu hỏi trùng lặp (`POST /api/v1/questions/duplicates`, C.2).

Chức năng chính:
- Định nghĩa `DuplicateCheckRequest` (nhận `question_id`, `question_text`, `top_k`, `min_similarity`).
- Định nghĩa `SimilarQuestionItem` và `DuplicateCheckResponseData` trả về danh sách câu hỏi tương tự
  kèm điểm cosine similarity, nhóm mức độ cảnh báo và metadata phiên bản.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import PipelineMeta
from app.services.duplicate_service import SimilarityLevel


class DuplicateCheckRequest(BaseModel):
    """Payload đầu vào cho endpoint `POST /api/v1/questions/duplicates`."""

    question_id: str | None = Field(
        default=None,
        max_length=128,
        description="ID câu hỏi cần kiểm tra (tùy chọn; dùng để bỏ qua chính nó nếu đã có trong chỉ mục).",
    )
    question_text: str = Field(
        ...,
        min_length=1,
        max_length=4000,
        description="Nội dung câu hỏi cần kiểm tra độ tương đồng.",
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Số lượng câu hỏi tương tự tối đa trả về (1–50).",
    )
    min_similarity: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Ngưỡng cosine tối thiểu để lọc kết quả (mặc định trả đủ Top-K).",
    )
    exclude_self: bool = Field(
        default=True,
        description="Tự loại trừ bản ghi có cùng `question_id` trong chỉ mục nếu tồn tại.",
    )

    @field_validator("question_text")
    @classmethod
    def validate_question_text_not_blank(cls, value: str) -> str:
        """Đảm bảo nội dung câu hỏi không rỗng hoặc chỉ chứa khoảng trắng."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Nội dung câu hỏi (`question_text`) không được rỗng hoặc chỉ chứa khoảng trắng.")
        return cleaned

    @field_validator("question_id")
    @classmethod
    def normalize_question_id(cls, value: str | None) -> str | None:
        """Chuẩn hóa `question_id` (nếu chỉ có khoảng trắng thì chuyển thành None)."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class SimilarQuestionItem(BaseModel):
    """Thông tin một câu hỏi tương tự trả về trong danh sách cảnh báo."""

    id: str = Field(..., description="Mã định danh (`question_id`) của câu hỏi tương tự.")
    similarity: float = Field(..., description="Điểm cosine similarity (làm tròn 4 chữ số).")
    similarity_level: SimilarityLevel = Field(
        ..., description="Nhóm mức độ tương đồng để người quản trị đánh giá."
    )
    question_text: str = Field(..., description="Nội dung câu hỏi tương tự để đối chiếu trực tiếp.")
    topic_ids: list[str] = Field(default_factory=list)
    position_ids: list[str] = Field(default_factory=list)
    review_status: str = "APPROVED"


class DuplicateCheckResponseData(BaseModel):
    """Dữ liệu kết quả trong `ApiResponse.data` của `POST /api/v1/questions/duplicates`."""

    question_id: str | None
    similar_questions: list[SimilarQuestionItem]
    has_duplicate_warning: bool
    warning_threshold: float
    highest_similarity: float
    total_indexed: int
    meta: PipelineMeta
