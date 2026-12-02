"""Pydantic schema cho lõi thuật toán chọn câu hỏi Question Selector v1 (Tuần 4 — T4.1).

Chức năng chính:
- Định nghĩa dữ liệu đầu vào cho câu hỏi ứng viên (`CandidateQuestionInput`), lịch sử phỏng vấn
  (`HistoryQuestionInput`), trọng số chấm điểm (`SelectorWeights`) và yêu cầu chọn câu hỏi
  (`QuestionSelectionRequest`), khớp tuyệt đối với Question Schema v1 (`DEC-002`: `question_id: str`,
  `question_text`, các enum `LOCKED`).
- Định nghĩa dữ liệu đầu ra (`QuestionSelectionResponse`) gồm `selected_questions` (kèm `final_score`,
  `score_components`, `difficulty`, `selection_reason`), `topic_coverage`, `difficulty_distribution`,
  `warnings` (4 nhóm cảnh báo chuẩn) và `meta` (`PipelineMeta`).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.schemas.common import PipelineMeta
from app.schemas.metadata import (
    ApplicableLevelLiteral,
    CognitiveLevelLiteral,
    DifficultyLiteral,
    QuestionTypeLiteral,
)

ReviewStatusLiteral = Literal["DRAFT", "PENDING_REVIEW", "APPROVED", "REJECTED"]
SelectionStrategyLiteral = Literal["BALANCED", "TOPIC_RATIO"]
SortOrderLiteral = Literal["DIFFICULTY_ASC", "SCORE_DESC"]
SelectorWarningCode = Literal[
    "INSUFFICIENT_APPROVED_QUESTIONS",
    "TOPIC_QUOTA_UNMET",
    "DIFFICULTY_MISMATCH",
    "POTENTIAL_CONTENT_REPETITION",
]
WarningSeverityLiteral = Literal["INFO", "WARNING"]


def _dedupe_clean_list(values: list[str]) -> list[str]:
    """Loại bỏ chuỗi rỗng và phần tử trùng lặp (không phân biệt hoa/thường) nhưng giữ nguyên thứ tự."""
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in values:
        if not isinstance(raw, str):
            continue
        item = raw.strip()
        key = item.lower()
        if item and key not in seen:
            seen.add(key)
            cleaned.append(item)
    return cleaned


class CandidateQuestionInput(BaseModel):
    """Mô tả một câu hỏi ứng viên đưa vào Question Selector (khớp Question Schema v1 — DEC-002)."""

    question_id: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Mã định danh chuỗi duy nhất của câu hỏi (VD: `GEN_OS_001`).",
    )
    question_text: str = Field(
        ...,
        min_length=3,
        max_length=4000,
        description="Nội dung văn bản của câu hỏi phỏng vấn.",
    )
    field_ids: list[str] = Field(
        default_factory=list,
        description="Danh sách mã lĩnh vực IT của câu hỏi.",
    )
    position_ids: list[str] = Field(
        default_factory=list,
        description="Danh sách mã vị trí công việc áp dụng.",
    )
    topic_ids: list[str] = Field(
        default_factory=list,
        description="Danh sách mã chủ đề kiến thức của câu hỏi.",
    )
    question_type: QuestionTypeLiteral = Field(
        default="TECHNICAL",
        description="Loại câu hỏi theo enum chuẩn Question Schema v1.",
    )
    difficulty: DifficultyLiteral = Field(
        default="MEDIUM",
        description="Độ khó câu hỏi (`EASY`, `MEDIUM`, `HARD`).",
    )
    applicable_levels: list[ApplicableLevelLiteral] = Field(
        default_factory=list,
        description="Các cấp độ ứng viên phù hợp với câu hỏi.",
    )
    cognitive_level: CognitiveLevelLiteral | None = Field(
        default=None,
        description="Mức độ nhận thức Bloom của câu hỏi (nếu có).",
    )
    core_concepts: list[str] = Field(
        default_factory=list,
        description="Các khái niệm cốt lõi cần có trong câu trả lời.",
    )
    expected_keywords: list[str] = Field(
        default_factory=list,
        description="Các từ khóa kỳ vọng trong câu trả lời.",
    )
    review_status: ReviewStatusLiteral = Field(
        default="DRAFT",
        description="Trạng thái kiểm duyệt; Selector chỉ được chọn `APPROVED` (`DEC-005`).",
    )

    @field_validator("question_id", "question_text")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        """Chuẩn hóa khoảng trắng đầu/cuối và đảm bảo không để trống."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Trường văn bản bắt buộc không được để trống.")
        return cleaned

    @field_validator("field_ids", "position_ids", "topic_ids", "core_concepts", "expected_keywords")
    @classmethod
    def clean_string_lists(cls, values: list[str]) -> list[str]:
        """Làm sạch danh sách mã và từ khóa, loại bỏ phần tử rỗng hoặc trùng lặp."""
        return _dedupe_clean_list(values)


class HistoryQuestionInput(BaseModel):
    """Thông tin một câu hỏi ứng viên đã từng làm ở các buổi phỏng vấn trước."""

    question_id: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Mã câu hỏi đã làm trong lịch sử.",
    )
    question_text: str | None = Field(
        default=None,
        max_length=4000,
        description="Nội dung câu hỏi (tùy chọn, dùng để tạo vector nếu chưa có trong index).",
    )
    topic_ids: list[str] = Field(
        default_factory=list,
        description="Danh sách mã chủ đề của câu hỏi lịch sử (tùy chọn).",
    )
    days_ago: int | None = Field(
        default=None,
        ge=0,
        description="Số ngày kể từ lần ứng viên gặp câu hỏi này (tùy chọn).",
    )

    @field_validator("question_id")
    @classmethod
    def strip_question_id(cls, value: str) -> str:
        """Chuẩn hóa mã câu hỏi trong lịch sử."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("`question_id` trong lịch sử không được rỗng.")
        return cleaned

    @field_validator("topic_ids")
    @classmethod
    def clean_topics(cls, values: list[str]) -> list[str]:
        """Làm sạch danh sách mã chủ đề của câu hỏi lịch sử."""
        return _dedupe_clean_list(values)


class SelectorWeights(BaseModel):
    """Bộ trọng số chấm điểm 4 thành phần của Question Selector v1 (tổng bắt buộc bằng 1.0)."""

    relevance: float = Field(default=0.35, ge=0.0, le=1.0, description="Trọng số độ liên quan.")
    novelty: float = Field(default=0.25, ge=0.0, le=1.0, description="Trọng số độ mới so với lịch sử.")
    diversity: float = Field(default=0.20, ge=0.0, le=1.0, description="Trọng số độ đa dạng trong buổi.")
    difficulty_fit: float = Field(
        default=0.20,
        ge=0.0,
        le=1.0,
        description="Trọng số độ phù hợp cấp độ/độ khó.",
    )

    @model_validator(mode="after")
    def validate_sum_equals_one(self) -> SelectorWeights:
        """Kiểm tra tổng 4 trọng số phải bằng 1.0 (sai số cho phép 1e-6)."""
        total = self.relevance + self.novelty + self.diversity + self.difficulty_fit
        if abs(total - 1.0) > 1e-6:
            raise ValueError(
                f"Tổng 4 trọng số chấm điểm phải bằng 1.0 (hiện tại là {total:.6f})."
            )
        return self


class QuestionSelectionRequest(BaseModel):
    """Yêu cầu chọn bộ câu hỏi phỏng vấn cho Question Selector v1."""

    position_id: str | None = Field(
        default=None,
        max_length=128,
        description="Mã vị trí công việc mục tiêu (VD: `BACKEND_DEVELOPER`).",
    )
    topic_ids: list[str] = Field(
        default_factory=list,
        description="Danh sách mã chủ đề ưu tiên/bắt buộc cho buổi phỏng vấn.",
    )
    topic_distribution: dict[str, float] = Field(
        default_factory=dict,
        description="Tỷ lệ/trọng số phân bổ câu hỏi theo từng chủ đề (VD: `{'REST_API': 0.6, 'SQL': 0.4}`).",
    )
    target_level: ApplicableLevelLiteral = Field(
        default="JUNIOR",
        description="Cấp độ mục tiêu của ứng viên (`INTERN`, `FRESHER`, `JUNIOR`, `MIDDLE`, `SENIOR`).",
    )
    allowed_difficulties: list[DifficultyLiteral] = Field(
        default_factory=list,
        description="Danh sách độ khó được phép chọn (để trống nếu chấp nhận mọi độ khó).",
    )
    allowed_question_types: list[QuestionTypeLiteral] = Field(
        default_factory=list,
        description="Danh sách loại câu hỏi được phép chọn (để trống nếu chấp nhận mọi loại).",
    )
    target_count: int = Field(
        default=5,
        ge=1,
        le=30,
        description="Số lượng câu hỏi mong muốn chọn cho buổi phỏng vấn.",
    )
    cv_summary: str | None = Field(
        default=None,
        max_length=3000,
        description="Tóm tắt ngắn từ CV (tùy chọn, dùng cho semantic similarity 0 token LLM).",
    )
    cv_skills: list[str] = Field(
        default_factory=list,
        description="Danh sách kỹ năng trích từ CV (tùy chọn).",
    )
    focus_keywords: list[str] = Field(
        default_factory=list,
        description="Từ khóa trọng tâm buổi phỏng vấn (tùy chọn).",
    )
    candidates: list[CandidateQuestionInput] = Field(
        default_factory=list,
        description="Tập câu hỏi ứng viên đầu vào.",
    )
    history: list[HistoryQuestionInput] = Field(
        default_factory=list,
        description="Danh sách câu hỏi ứng viên đã từng làm ở các buổi trước.",
    )
    weights: SelectorWeights = Field(
        default_factory=SelectorWeights,
        description="Trọng số chấm điểm 4 thành phần (mặc định 0.35 / 0.25 / 0.20 / 0.20).",
    )
    strategy: SelectionStrategyLiteral = Field(
        default="BALANCED",
        description="Chiến lược chọn (`BALANCED` hoặc `TOPIC_RATIO`).",
    )
    sort_order: SortOrderLiteral = Field(
        default="DIFFICULTY_ASC",
        description="Thứ tự sắp xếp câu hỏi đầu ra (`DIFFICULTY_ASC`: EASY -> MEDIUM -> HARD, hoặc `SCORE_DESC`).",
    )
    repetition_similarity_threshold: float = Field(
        default=0.91,
        ge=0.5,
        le=0.99,
        description="Ngưỡng cosine similarity phát cảnh báo nguy cơ lặp nội dung (hiệu chỉnh cho E5 passage:passage).",
    )

    @field_validator("position_id")
    @classmethod
    def clean_position_id(cls, value: str | None) -> str | None:
        """Chuẩn hóa khoảng trắng của `position_id` (chuyển chuỗi rỗng thành None)."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("topic_ids", "cv_skills", "focus_keywords")
    @classmethod
    def clean_optional_lists(cls, values: list[str]) -> list[str]:
        """Làm sạch danh sách chủ đề và từ khóa đầu vào."""
        return _dedupe_clean_list(values)

    @field_validator("topic_distribution")
    @classmethod
    def validate_topic_distribution(cls, value: dict[str, float]) -> dict[str, float]:
        """Kiểm tra khóa không rỗng và tỷ lệ phân bổ chủ đề phải lớn hơn 0."""
        cleaned: dict[str, float] = {}
        for raw_key, weight in value.items():
            key = raw_key.strip()
            if not key:
                raise ValueError("Mã chủ đề trong `topic_distribution` không được rỗng.")
            if weight <= 0:
                raise ValueError(
                    f"Tỷ lệ phân bổ cho chủ đề `{key}` phải lớn hơn 0 (nhận {weight})."
                )
            cleaned[key] = float(weight)
        return cleaned


class ScoreComponents(BaseModel):
    """Chi tiết 4 thành phần điểm (thang `[0.0, 1.0]`) cho từng câu hỏi được chọn."""

    relevance: float = Field(..., ge=0.0, le=1.0, description="Điểm liên quan ngữ nghĩa & metadata.")
    novelty: float = Field(..., ge=0.0, le=1.0, description="Điểm mới mẻ so với lịch sử.")
    diversity: float = Field(..., ge=0.0, le=1.0, description="Điểm đa dạng chủ đề/loại/MMR trong buổi.")
    difficulty_fit: float = Field(..., ge=0.0, le=1.0, description="Điểm phù hợp độ khó & cấp độ.")


class SelectedQuestionItem(BaseModel):
    """Thông tin một câu hỏi đã được Question Selector chọn và xếp hạng."""

    order: int = Field(..., ge=1, description="Thứ tự trình bày câu hỏi trong buổi phỏng vấn (bắt đầu từ 1).")
    question_id: str = Field(..., description="Mã định danh chuỗi của câu hỏi (khớp DEC-002).")
    question_text: str = Field(..., description="Nội dung câu hỏi phỏng vấn (khớp DEC-002).")
    position_ids: list[str] = Field(default_factory=list, description="Các vị trí áp dụng của câu hỏi.")
    topic_ids: list[str] = Field(default_factory=list, description="Các chủ đề của câu hỏi.")
    question_type: QuestionTypeLiteral = Field(..., description="Loại câu hỏi.")
    difficulty: DifficultyLiteral = Field(..., description="Độ khó của câu hỏi.")
    cognitive_level: CognitiveLevelLiteral | None = Field(
        default=None,
        description="Mức độ nhận thức Bloom của câu hỏi.",
    )
    final_score: float = Field(..., ge=0.0, le=1.0, description="Điểm tổng hợp theo công thức trọng số.")
    score_components: ScoreComponents = Field(..., description="Chi tiết 4 điểm thành phần.")
    selection_reason: str = Field(..., description="Giải thích ngắn gọn lý do chọn câu hỏi này.")


class TopicCoverageItem(BaseModel):
    """Thống kê độ phủ câu hỏi theo từng chủ đề trong kết quả chọn."""

    topic_id: str = Field(..., description="Mã chủ đề.")
    selected_count: int = Field(..., ge=0, description="Số câu hỏi được chọn thuộc chủ đề này.")
    target_count: int | None = Field(
        default=None,
        ge=0,
        description="Số câu mục tiêu của chủ đề (nếu có phân bổ theo chủ đề).",
    )
    ratio: float = Field(..., ge=0.0, le=1.0, description="Tỷ lệ câu hỏi của chủ đề trên tổng số câu đã chọn.")


class SelectorWarning(BaseModel):
    """Cảnh báo có cấu trúc khi bộ câu hỏi gặp thiếu hụt, lệch độ khó hoặc nguy cơ lặp nội dung."""

    code: SelectorWarningCode = Field(..., description="Mã cảnh báo chuẩn hóa.")
    severity: WarningSeverityLiteral = Field(default="WARNING", description="Mức độ cảnh báo.")
    message: str = Field(..., description="Thông điệp cảnh báo tiếng Việt rõ ràng.")
    details: dict[str, Any] = Field(
        default_factory=dict,
        description="Thông tin chi tiết kèm theo để Backend/UI xử lý hoặc hiển thị.",
    )


class QuestionSelectionResponse(BaseModel):
    """Kết quả trả về đầy đủ của lõi Question Selector v1."""

    selected_questions: list[SelectedQuestionItem] = Field(
        default_factory=list,
        description="Danh sách câu hỏi được chọn theo thứ tự trình bày.",
    )
    topic_coverage: list[TopicCoverageItem] = Field(
        default_factory=list,
        description="Thống kê độ phủ chủ đề của bộ câu hỏi đã chọn.",
    )
    difficulty_distribution: dict[str, int] = Field(
        default_factory=dict,
        description="Phân bổ số lượng câu hỏi theo độ khó (`EASY`, `MEDIUM`, `HARD`).",
    )
    total_candidates: int = Field(..., ge=0, description="Tổng số câu hỏi ứng viên đầu vào.")
    eligible_candidates: int = Field(
        ...,
        ge=0,
        description="Số câu hỏi đạt toàn bộ Hard Filter (`APPROVED`, đúng bộ lọc, không trùng lịch sử).",
    )
    warnings: list[SelectorWarning] = Field(
        default_factory=list,
        description="Danh sách cảnh báo phát sinh trong quá trình chọn câu hỏi.",
    )
    meta: PipelineMeta = Field(..., description="Metadata phiên bản pipeline & model.")
