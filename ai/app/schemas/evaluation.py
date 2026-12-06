"""Pydantic schema cho pipeline Chấm điểm câu trả lời (`DEC-007`) và Tổng hợp báo cáo (Tuần 7).

Chức năng chính:
- Định nghĩa payload đầu vào `AnswerEvaluationRequest` hỗ trợ cả `STANDARD` lẫn `CUSTOM`
  (`question_id = None`, chấm theo question snapshot theo `DEC-008`) và câu hỏi đào sâu (`is_follow_up`).
- Định nghĩa cấu trúc phản hồi 3 khối tách biệt nghiêm ngặt theo `DEC-007` & `DEC-003`:
  (1) `content_evaluation` (Điểm chuyên môn + `concept_checks` + `evidence`),
  (2) `delivery_metrics` (Chỉ số trình bày tách biệt, không trộn vào điểm chuyên môn),
  (3) `communication_feedback` (Nhận xét giao tiếp & mạch lạc, tuyệt đối không có `personality_label`).
- Định nghĩa schema nội bộ kiểm tra đầu ra thô từ LLM (`RawLlmEvaluationOutput`) và schema
  cho pipeline Report Insights (`ReportInsightsRequest`, `ReportInsightsResponseData`).
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.common import PipelineMeta
from app.schemas.metadata import (
    ApplicableLevelLiteral,
    DifficultyLiteral,
    QuestionTypeLiteral,
)

SessionModeLiteral = Literal["STANDARD", "CUSTOM"]
GateDecisionLiteral = Literal["ANSWER", "SKIP", "CLARIFY"]
ConceptStatusLiteral = Literal["COVERED", "PARTIAL", "MISSING"]
RubricVersionLiteral = Literal["technical-v1", "behavioral-v1", "follow_up-v1"]
SemanticSignalLiteral = Literal["HIGH", "MEDIUM", "LOW", "UNAVAILABLE"]
PriorityLiteral = Literal["HIGH", "MEDIUM", "LOW"]


def _clean_text_list(values: list[str]) -> list[str]:
    """Loại bỏ phần tử rỗng và khử trùng lặp không phân biệt hoa/thường, giữ nguyên thứ tự."""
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


class AudioMetricsInput(BaseModel):
    """Chỉ số trình bày âm thanh tùy chọn truyền từ pipeline Audio Analysis (Tuần 6)."""

    model_config = ConfigDict(extra="ignore")

    wpm: float | None = Field(
        default=None,
        ge=0.0,
        description="Tốc độ nói trung bình (từ/phút).",
    )
    audio_duration_sec: float | None = Field(
        default=None,
        ge=0.0,
        description="Tổng thời lượng tệp âm thanh (giây).",
    )
    speech_duration_sec: float | None = Field(
        default=None,
        ge=0.0,
        description="Tổng thời lượng có tiếng nói theo VAD (giây).",
    )
    silence_ratio: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Tỷ lệ khoảng lặng trên tổng thời lượng âm thanh (0.0–1.0).",
    )
    long_pause_count: int | None = Field(
        default=None,
        ge=0,
        description="Số lần ngập ngừng dài phát hiện được.",
    )
    long_pause_duration_sec: float | None = Field(
        default=None,
        ge=0.0,
        description="Tổng thời lượng các khoảng ngập ngừng dài (giây).",
    )
    filler_word_count: int | None = Field(
        default=None,
        ge=0,
        description="Tổng số từ đệm (à, ờm, thì là...) phát hiện được.",
    )
    filler_word_ratio: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Tỷ lệ từ đệm trên tổng số từ (0.0–1.0).",
    )
    pitch_mean_hz: float | None = Field(
        default=None,
        ge=0.0,
        description="Tần số cơ bản F0 trung bình (Hz).",
    )
    pitch_std_hz: float | None = Field(
        default=None,
        ge=0.0,
        description="Độ lệch chuẩn F0 đo mức biến thiên ngữ điệu (Hz).",
    )
    rms_mean: float | None = Field(
        default=None,
        ge=0.0,
        description="Năng lượng âm thanh RMS trung bình.",
    )
    rms_std: float | None = Field(
        default=None,
        ge=0.0,
        description="Độ lệch chuẩn năng lượng RMS.",
    )
    processing_status: str | None = Field(
        default=None,
        max_length=64,
        description="Trạng thái xử lý từ pipeline Tuần 6 (VD: OK, PARTIAL, FAILED).",
    )
    warnings: list[str] = Field(
        default_factory=list,
        description="Danh sách cảnh báo từ quá trình xử lý âm thanh/ASR.",
    )

    @model_validator(mode="before")
    @classmethod
    def normalize_audio_pipeline_payload(cls, data: Any) -> Any:
        """Đồng bộ linh hoạt cả dạng phẳng lẫn cấu trúc trả về trực tiếp từ `/api/v1/audio/{analyze,process}`."""
        if not isinstance(data, dict):
            return data

        normalized = dict(data)

        # Ánh xạ speaking_rate_wpm (audio.py) -> wpm
        if normalized.get("wpm") is None and normalized.get("speaking_rate_wpm") is not None:
            normalized["wpm"] = normalized["speaking_rate_wpm"]

        # Ánh xạ filler_words.{total_count, filler_ratio} -> filler_word_count, filler_word_ratio
        filler_words = normalized.get("filler_words")
        if isinstance(filler_words, dict):
            if normalized.get("filler_word_count") is None and filler_words.get("total_count") is not None:
                normalized["filler_word_count"] = filler_words["total_count"]
            if normalized.get("filler_word_ratio") is None and filler_words.get("filler_ratio") is not None:
                normalized["filler_word_ratio"] = filler_words["filler_ratio"]

        # Ánh xạ pitch_features.{mean_hz, std_hz} -> pitch_mean_hz, pitch_std_hz
        pitch_features = normalized.get("pitch_features")
        if isinstance(pitch_features, dict):
            if normalized.get("pitch_mean_hz") is None and pitch_features.get("mean_hz") is not None:
                normalized["pitch_mean_hz"] = pitch_features["mean_hz"]
            if normalized.get("pitch_std_hz") is None and pitch_features.get("std_hz") is not None:
                normalized["pitch_std_hz"] = pitch_features["std_hz"]

        # Ánh xạ energy_features.{mean_rms, std_rms} -> rms_mean, rms_std
        energy_features = normalized.get("energy_features")
        if isinstance(energy_features, dict):
            if normalized.get("rms_mean") is None and energy_features.get("mean_rms") is not None:
                normalized["rms_mean"] = energy_features["mean_rms"]
            if normalized.get("rms_std") is None and energy_features.get("std_rms") is not None:
                normalized["rms_std"] = energy_features["std_rms"]

        return normalized


class AnswerEvaluationRequest(BaseModel):
    """Payload đầu vào để chấm điểm một câu trả lời phỏng vấn theo `DEC-007`."""

    session_mode: SessionModeLiteral = Field(
        default="STANDARD",
        description="Chế độ phiên phỏng vấn (`STANDARD` từ Question Bank hoặc `CUSTOM` câu hỏi riêng).",
    )
    question_id: str | None = Field(
        default=None,
        max_length=64,
        description="Mã câu hỏi trong Question Bank; luôn là `None` với câu hỏi `CUSTOM` (`DEC-008`).",
    )
    question_text: str = Field(
        ...,
        min_length=5,
        max_length=4000,
        description="Nội dung câu hỏi snapshot tại thời điểm phỏng vấn.",
    )
    question_type: QuestionTypeLiteral = Field(
        default="TECHNICAL",
        description="Loại câu hỏi theo enum khóa (`DEC-002`) để chọn rubric phù hợp.",
    )
    target_level: ApplicableLevelLiteral | None = Field(
        default=None,
        description="Cấp độ mục tiêu của ứng viên (INTERN..SENIOR) để hiệu chỉnh kỳ vọng chấm điểm.",
    )
    difficulty: DifficultyLiteral | None = Field(
        default=None,
        description="Độ khó câu hỏi (EASY/MEDIUM/HARD).",
    )
    core_concepts: list[str] = Field(
        default_factory=list,
        description="Danh sách khái niệm cốt lõi cần kiểm đếm trong câu trả lời.",
    )
    expected_keywords: list[str] = Field(
        default_factory=list,
        description="Danh sách từ khóa tham khảo của câu hỏi.",
    )
    rubric_criteria: list[str] = Field(
        default_factory=list,
        description="Danh sách tiêu chí đánh giá đặc thù của câu hỏi snapshot.",
    )
    answer_outline: str | None = Field(
        default=None,
        max_length=4000,
        description="Dàn ý tham khảo của câu hỏi (không phải đáp án duy nhất).",
    )
    transcript: str = Field(
        default="",
        max_length=15000,
        description="Transcript gốc câu trả lời của ứng viên (từ ASR hoặc nhập trực tiếp).",
    )
    audio_metrics: AudioMetricsInput | None = Field(
        default=None,
        description="Chỉ số trình bày âm thanh tùy chọn từ Tuần 6 (tách riêng khỏi điểm chuyên môn).",
    )
    is_follow_up: bool = Field(
        default=False,
        description="Đánh dấu đây là câu hỏi đào sâu (`follow_up-v1`), không trộn vào điểm trung bình câu chính.",
    )
    parent_question_text: str | None = Field(
        default=None,
        max_length=4000,
        description="Nội dung câu hỏi chính gốc (cung cấp ngữ cảnh khi `is_follow_up = True`).",
    )
    parent_transcript: str | None = Field(
        default=None,
        max_length=15000,
        description="Transcript câu trả lời chính gốc (cung cấp ngữ cảnh khi `is_follow_up = True`).",
    )
    model: str | None = Field(
        default=None,
        max_length=128,
        description="Tùy chọn chỉ định tên model LLM cụ thể (override `LLM_MODEL` phục vụ benchmark).",
    )

    @field_validator("question_text")
    @classmethod
    def validate_question_text(cls, value: str) -> str:
        """Chuẩn hóa khoảng trắng và đảm bảo câu hỏi snapshot đủ độ dài tối thiểu."""
        cleaned = value.strip()
        if len(cleaned) < 5:
            raise ValueError("Nội dung câu hỏi (`question_text`) cần ít nhất 5 ký tự.")
        return cleaned

    @field_validator(
        "question_id",
        "answer_outline",
        "parent_question_text",
        "parent_transcript",
        "model",
    )
    @classmethod
    def normalize_optional_strings(cls, value: str | None) -> str | None:
        """Chuyển chuỗi chỉ chứa khoảng trắng về `None`."""
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("core_concepts", "expected_keywords", "rubric_criteria")
    @classmethod
    def clean_metadata_lists(cls, value: list[str]) -> list[str]:
        """Làm sạch danh sách metadata câu hỏi snapshot."""
        return _clean_text_list(value)

    @model_validator(mode="after")
    def enforce_custom_session_boundary(self) -> AnswerEvaluationRequest:
        """Đảm bảo chế độ `CUSTOM` không gắn `question_id` vào Question Bank chính thức (`DEC-008`)."""
        if self.session_mode == "CUSTOM" and self.question_id is not None:
            raise ValueError("Phiên `CUSTOM` bắt buộc để `question_id = None` theo DEC-008.")
        return self


class ConceptCheckItem(BaseModel):
    """Kết quả kiểm đếm một khái niệm cốt lõi (`core_concepts`) dựa trên transcript."""

    concept: str = Field(..., min_length=1)
    status: ConceptStatusLiteral
    evidence: str | None = Field(
        default=None,
        description="Trích đoạn bằng chứng từ transcript (để `None` nếu `MISSING`).",
    )


class CriterionScoreItem(BaseModel):
    """Điểm chi tiết một tiêu chí sau khi Python quy đổi thang rời rạc `0–4` sang `0–100`."""

    criterion_key: str = Field(..., min_length=1)
    criterion_name: str = Field(..., min_length=1)
    score_0_4: int = Field(..., ge=0, le=4)
    score_0_100: float = Field(..., ge=0.0, le=100.0)
    weight: float = Field(..., ge=0.0, le=1.0)
    justification: str = Field(default="")


class ContentEvaluationBlock(BaseModel):
    """Khối 1 (`DEC-007`): Điểm chuyên môn, kiểm đếm khái niệm và bằng chứng từ transcript."""

    content_score: float = Field(..., ge=0.0, le=100.0)
    relevance_score: float = Field(..., ge=0.0, le=100.0)
    keyword_score: float = Field(..., ge=0.0, le=100.0)
    completeness_score: float = Field(..., ge=0.0, le=100.0)
    final_score: float = Field(..., ge=0.0, le=100.0)
    criteria_scores: list[CriterionScoreItem] = Field(default_factory=list)
    concept_checks: list[ConceptCheckItem] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    semantic_relevance_score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
        description="Độ tương đồng ngữ nghĩa từ `multilingual-e5-base` (chỉ là tín hiệu phụ).",
    )
    semantic_relevance_signal: SemanticSignalLiteral = Field(default="UNAVAILABLE")
    is_follow_up: bool = Field(default=False)
    include_in_main_average: bool = Field(
        default=True,
        description="False đối với câu hỏi đào sâu (`follow_up-v1`) theo `DEC-007`.",
    )


class DeliveryMetricsBlock(BaseModel):
    """Khối 2 (`DEC-007` & `DEC-003`): Chỉ số trình bày âm thanh tách biệt khỏi điểm chuyên môn."""

    available: bool = Field(
        default=False,
        description="True nếu có ít nhất một chỉ số trình bày âm thanh hợp lệ.",
    )
    wpm: float | None = None
    audio_duration_sec: float | None = None
    speech_duration_sec: float | None = None
    silence_ratio: float | None = None
    long_pause_count: int | None = None
    long_pause_duration_sec: float | None = None
    filler_word_count: int | None = None
    filler_word_ratio: float | None = None
    pitch_mean_hz: float | None = None
    pitch_std_hz: float | None = None
    rms_mean: float | None = None
    rms_std: float | None = None
    observations: list[str] = Field(
        default_factory=list,
        description="Nhận xét mô tả trung tính dựa trên số liệu đo được, không kết luận tính cách.",
    )


class CommunicationFeedbackBlock(BaseModel):
    """Khối 3 (`DEC-007` & `DEC-003`): Nhận xét giao tiếp & mạch lạc (tuyệt đối không có `personality_label`)."""

    model_config = ConfigDict(extra="forbid")

    structure_feedback: str = Field(
        default="",
        description="Nhận xét về cấu trúc trình bày (mở ý, triển khai, kết luận / khung STAR).",
    )
    coherence_feedback: str = Field(
        default="",
        description="Nhận xét về tính mạch lạc, liên kết ý giữa các phần trả lời.",
    )
    professional_tone_feedback: str = Field(
        default="",
        description="Nhận xét về ngôn ngữ giao tiếp chuyên nghiệp, lịch sự, cầu thị.",
    )
    evidence: list[str] = Field(
        default_factory=list,
        description="Trích dẫn từ transcript làm căn cứ cho nhận xét giao tiếp.",
    )


class AnswerEvaluationResponseData(BaseModel):
    """Kết quả đầy đủ của pipeline đánh giá 1 câu trả lời phỏng vấn (3 khối tách biệt)."""

    session_mode: SessionModeLiteral
    question_id: str | None = None
    gate_decision: GateDecisionLiteral
    gate_reason: str | None = None
    content_evaluation: ContentEvaluationBlock
    delivery_metrics: DeliveryMetricsBlock
    communication_feedback: CommunicationFeedbackBlock
    warnings: list[str] = Field(default_factory=list)
    meta: PipelineMeta


# --- Schema nội bộ validate JSON thô từ LLM Evaluator ---


class RawLlmCriterionScore(BaseModel):
    """Điểm rời rạc `0–4` cho một tiêu chí mà LLM trả về trước khi Python quy đổi."""

    criterion_key: str = Field(..., min_length=1)
    score_0_4: int = Field(..., ge=0, le=4)
    justification: str = Field(default="")


class RawLlmCommunicationFeedback(BaseModel):
    """Nhận xét giao tiếp do LLM trả về (chỉ mô tả dựa trên transcript, không suy diễn tính cách)."""

    structure_feedback: str = Field(default="")
    coherence_feedback: str = Field(default="")
    professional_tone_feedback: str = Field(default="")
    evidence: list[str] = Field(default_factory=list)


class RawLlmEvaluationOutput(BaseModel):
    """Cấu trúc JSON bắt buộc LLM phải tuân thủ; tuyệt đối không chứa `final_score` hay `personality_label`."""

    concept_checks: list[ConceptCheckItem] = Field(default_factory=list)
    criteria_scores: list[RawLlmCriterionScore] = Field(..., min_length=1)
    evidence: list[str] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    communication_feedback: RawLlmCommunicationFeedback = Field(
        default_factory=RawLlmCommunicationFeedback
    )


# --- Schema cho Report Insights (`POST /api/v1/reports/insights`) ---


class EvaluatedAnswerSummaryInput(BaseModel):
    """Tóm tắt 1 câu trả lời đã được chấm điểm để đưa vào pipeline Report Insights."""

    question_id: str | None = None
    question_text: str = Field(..., min_length=5, max_length=4000)
    question_type: QuestionTypeLiteral = "TECHNICAL"
    topic: str | None = Field(default=None, max_length=150)
    is_follow_up: bool = Field(default=False)
    gate_decision: GateDecisionLiteral = "ANSWER"
    content_evaluation: ContentEvaluationBlock
    delivery_metrics: DeliveryMetricsBlock | None = None
    communication_feedback: CommunicationFeedbackBlock | None = None


class ReportInsightsRequest(BaseModel):
    """Payload đầu vào cho pipeline Report Insights tổng hợp toàn bộ phiên phỏng vấn."""

    session_mode: SessionModeLiteral = "STANDARD"
    position: str | None = Field(default=None, max_length=150)
    target_level: ApplicableLevelLiteral | None = None
    evaluated_answers: list[EvaluatedAnswerSummaryInput] = Field(..., min_length=1)
    model: str | None = Field(default=None, max_length=128)


class StudyRoadmapItem(BaseModel):
    """Một mục trong lộ trình ôn tập có thứ tự ưu tiên, gắn với lỗ hổng kiến thức cụ thể."""

    topic_or_concept: str = Field(..., min_length=1)
    priority: PriorityLiteral
    reason: str = Field(..., min_length=1)
    recommended_actions: list[str] = Field(default_factory=list)


class RawLlmReportInsightsOutput(BaseModel):
    """Cấu trúc JSON thô mà LLM trả về cho Report Insights (không chứa bất kỳ trường sửa điểm nào)."""

    overall_summary: str = Field(..., min_length=5)
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    study_roadmap: list[StudyRoadmapItem] = Field(default_factory=list)
    delivery_summary: str = Field(default="")
    communication_summary: str = Field(default="")


class ReportInsightsResponseData(BaseModel):
    """Kết quả tổng hợp báo cáo phiên phỏng vấn (điểm số do Python giữ nguyên từ kết quả đã chấm)."""

    session_mode: SessionModeLiteral
    total_questions: int = Field(..., ge=0)
    main_question_count: int = Field(..., ge=0)
    follow_up_question_count: int = Field(..., ge=0)
    skipped_count: int = Field(..., ge=0)
    main_question_average_score: float = Field(..., ge=0.0, le=100.0)
    follow_up_average_score: float | None = Field(default=None, ge=0.0, le=100.0)
    overall_summary: str
    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    study_roadmap: list[StudyRoadmapItem] = Field(default_factory=list)
    delivery_summary: str = Field(default="")
    communication_summary: str = Field(default="")
    warnings: list[str] = Field(default_factory=list)
    meta: PipelineMeta
