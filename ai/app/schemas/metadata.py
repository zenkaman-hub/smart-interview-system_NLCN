"""Pydantic schema cho API gợi ý metadata câu hỏi (`POST /api/v1/questions/suggest-metadata`, T3.14).

Chức năng chính:
- Định nghĩa các enum khóa (`LOCKED`) khớp 100% `question.schema.v1.json` (`DEC-002`).
- Định nghĩa `MetadataSuggestRequest` hỗ trợ cả mã taxonomy (`DEC-005`) lẫn chuỗi tự do (`DEC-008`)
  và cho phép override `model` theo từng lần gọi (phục vụ benchmark T3.20).
- Định nghĩa `SuggestedMetadata` kiểm tra chặt đủ 8 trường bắt buộc (`DEC-002`, `DEC-007`)
  và `MetadataSuggestResponseData` kèm `PipelineMeta` (`model_version`, `pipeline_version`, `prompt_version`).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import PipelineMeta

QuestionTypeLiteral = Literal[
    "TECHNICAL",
    "BEHAVIORAL",
    "EXPERIENCE",
    "SCENARIO",
    "PROBLEM_SOLVING",
    "SYSTEM_DESIGN",
    "DEEP_DIVE",
]
DifficultyLiteral = Literal["EASY", "MEDIUM", "HARD"]
ApplicableLevelLiteral = Literal["INTERN", "FRESHER", "JUNIOR", "MIDDLE", "SENIOR"]
CognitiveLevelLiteral = Literal[
    "REMEMBER",
    "UNDERSTAND",
    "APPLY",
    "ANALYZE",
    "EVALUATE",
    "CREATE",
]


def _clean_string_list(values: list[str], *, min_items: int, field_label: str) -> list[str]:
    """Loại bỏ phần tử rỗng, khử trùng lặp giữ nguyên thứ tự và kiểm tra số lượng tối thiểu."""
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
    if len(cleaned) < min_items:
        raise ValueError(f"Trường `{field_label}` cần ít nhất {min_items} phần tử hợp lệ.")
    return cleaned


class MetadataSuggestRequest(BaseModel):
    """Payload đầu vào cho endpoint `POST /api/v1/questions/suggest-metadata`."""

    question_text: str = Field(
        ...,
        min_length=5,
        max_length=4000,
        description="Nội dung câu hỏi phỏng vấn cần gợi ý metadata.",
    )
    position: str | None = Field(
        default=None,
        max_length=150,
        description="Mã vị trí trong taxonomy (VD `BACKEND_DEVELOPER`) hoặc chuỗi tự do (Custom Session DEC-008).",
    )
    topic: str | None = Field(
        default=None,
        max_length=150,
        description="Mã chủ đề trong taxonomy (VD `REST_API`) hoặc chuỗi tự do (Custom Session DEC-008).",
    )
    model: str | None = Field(
        default=None,
        max_length=128,
        description="Tùy chọn chỉ định tên model cụ thể (override `LLM_MODEL`, phục vụ benchmark T3.20).",
    )

    @field_validator("question_text")
    @classmethod
    def validate_question_text(cls, value: str) -> str:
        """Chuẩn hóa khoảng trắng đầu/cuối và đảm bảo nội dung câu hỏi đủ độ dài."""
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("Nội dung câu hỏi (`question_text`) cần ít nhất 5 ký tự.")
        return cleaned

    @field_validator("position", "topic", "model")
    @classmethod
    def normalize_optional_strings(cls, value: str | None) -> str | None:
        """Chuẩn hóa các trường chuỗi tùy chọn (chuỗi chỉ có khoảng trắng chuyển thành None)."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class SuggestedMetadata(BaseModel):
    """8 trường metadata gợi ý bắt buộc khớp `question.schema.v1.json` (`DEC-002`, `DEC-007`)."""

    # Nhóm phân loại (LOCKED enums)
    question_type: QuestionTypeLiteral
    difficulty: DifficultyLiteral
    applicable_levels: list[ApplicableLevelLiteral] = Field(..., min_length=1)
    cognitive_level: CognitiveLevelLiteral

    # Nhóm nội dung & chấm điểm (DEC-002, DEC-007)
    core_concepts: list[str] = Field(..., min_length=1)
    expected_keywords: list[str] = Field(..., min_length=1)
    rubric_criteria: list[str] = Field(..., min_length=2)
    answer_outline: str = Field(..., min_length=15)

    # Trường bổ sung tùy chọn (nếu model có sinh thêm)
    intent: str | None = None
    follow_up_questions: list[str] = Field(default_factory=list)

    @field_validator("applicable_levels")
    @classmethod
    def deduplicate_levels(cls, value: list[ApplicableLevelLiteral]) -> list[ApplicableLevelLiteral]:
        """Khử trùng lặp danh sách `applicable_levels` nhưng giữ nguyên thứ tự."""
        deduped: list[ApplicableLevelLiteral] = []
        for lv in value:
            if lv not in deduped:
                deduped.append(lv)
        if not deduped:
            raise ValueError("Trường `applicable_levels` cần ít nhất 1 cấp độ hợp lệ.")
        return deduped

    @field_validator("core_concepts")
    @classmethod
    def validate_core_concepts(cls, value: list[str]) -> list[str]:
        """Đảm bảo `core_concepts` có ít nhất 1 khái niệm cốt lõi hợp lệ."""
        return _clean_string_list(value, min_items=1, field_label="core_concepts")

    @field_validator("expected_keywords")
    @classmethod
    def validate_expected_keywords(cls, value: list[str]) -> list[str]:
        """Đảm bảo `expected_keywords` có ít nhất 1 từ khóa kỳ vọng hợp lệ."""
        return _clean_string_list(value, min_items=1, field_label="expected_keywords")

    @field_validator("rubric_criteria")
    @classmethod
    def validate_rubric_criteria(cls, value: list[str]) -> list[str]:
        """Đảm bảo `rubric_criteria` có ít nhất 2 tiêu chí chấm điểm rõ ràng (`DEC-002`)."""
        return _clean_string_list(value, min_items=2, field_label="rubric_criteria")

    @field_validator("answer_outline")
    @classmethod
    def validate_answer_outline(cls, value: str) -> str:
        """Đảm bảo `answer_outline` sau khi làm sạch có độ dài tối thiểu 15 ký tự (`DEC-002`)."""
        cleaned = value.strip()
        if len(cleaned) < 15:
            raise ValueError("Trường `answer_outline` cần ít nhất 15 ký tự.")
        return cleaned


class ResolvedContextInfo(BaseModel):
    """Thông tin tra cứu `position`/`topic` từ `taxonomy.v1.json` (hỗ trợ cả chuỗi tự do `DEC-008`)."""

    position_input: str | None = None
    position_label: str | None = None
    position_in_taxonomy: bool = False
    topic_input: str | None = None
    topic_label: str | None = None
    topic_in_taxonomy: bool = False


class MetadataSuggestResponseData(BaseModel):
    """Dữ liệu kết quả trong `ApiResponse.data` của `POST /api/v1/questions/suggest-metadata`."""

    suggested_metadata: SuggestedMetadata
    resolved_context: ResolvedContextInfo
    repaired_format: bool = False
    used_fallback_model: bool = False
    latency_ms: float
    token_usage: dict[str, int] = Field(default_factory=dict)
    meta: PipelineMeta
