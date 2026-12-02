"""Pydantic schema cho pipeline trích xuất và chuẩn hóa CV (Tuần 5 — Chặng 1).

Chức năng chính:
- Định nghĩa cấu trúc CV trích xuất từ LLM (`RawParsedCvData`) gồm thông tin liên hệ, học vấn,
  kỹ năng, ngôn ngữ/công nghệ, kinh nghiệm làm việc, dự án và tổng số tháng kinh nghiệm (nullable).
- Định nghĩa cấu trúc kỹ năng đã chuẩn hóa (`NormalizedCvSkills`) phân biệt rõ `explicit_skills`
  và `project_skills`, gom nhóm theo lĩnh vực và ánh xạ sang `topic_ids` từ `taxonomy.v1.json`.
- Định nghĩa `CvParseResponseData` kèm thống kê trích xuất (`CvExtractionStats`) và `PipelineMeta`.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import PipelineMeta
from app.schemas.metadata import ApplicableLevelLiteral

CvFileTypeLiteral = Literal["pdf", "docx"]


def _clean_optional_str(value: str | None) -> str | None:
    """Chuẩn hóa chuỗi tùy chọn: cắt khoảng trắng thừa và chuyển chuỗi rỗng thành `None`."""
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _clean_str_list(values: list[str] | None) -> list[str]:
    """Làm sạch danh sách chuỗi, loại bỏ phần tử rỗng và trùng lặp (không phân biệt hoa/thường)."""
    if not values:
        return []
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


class CvContactInfo(BaseModel):
    """Thông tin liên hệ trích xuất từ CV (email/SĐT được ưu tiên khôi phục từ Regex cục bộ)."""

    full_name: str | None = Field(default=None, description="Họ và tên ứng viên (null nếu không có trong CV).")
    email: str | None = Field(default=None, description="Địa chỉ email (khôi phục từ Regex cục bộ).")
    phone: str | None = Field(default=None, description="Số điện thoại (khôi phục từ Regex cục bộ).")
    location: str | None = Field(default=None, description="Địa chỉ / thành phố (null nếu không có).")
    links: list[str] = Field(default_factory=list, description="Liên kết GitHub, LinkedIn, Portfolio...")

    @field_validator("full_name", "email", "phone", "location")
    @classmethod
    def normalize_optional_fields(cls, value: str | None) -> str | None:
        """Chuẩn hóa các trường văn bản tùy chọn trong thông tin liên hệ."""
        return _clean_optional_str(value)

    @field_validator("links", mode="before")
    @classmethod
    def normalize_links(cls, value: list[str] | None) -> list[str]:
        """Làm sạch danh sách liên kết cá nhân."""
        return _clean_str_list(value)


class CvEducationItem(BaseModel):
    """Một mục học vấn trích xuất nguyên văn từ CV."""

    school: str | None = Field(default=None, description="Tên trường đại học / cao đẳng / trung tâm.")
    degree: str | None = Field(default=None, description="Bằng cấp / trình độ (VD: Cử nhân, Kỹ sư).")
    major: str | None = Field(default=None, description="Chuyên ngành đào tạo.")
    start_date: str | None = Field(default=None, description="Thời điểm bắt đầu (theo đúng CV).")
    end_date: str | None = Field(default=None, description="Thời điểm tốt nghiệp hoặc dự kiến.")
    gpa: str | None = Field(default=None, description="Điểm trung bình tích lũy (nếu có).")

    @field_validator("school", "degree", "major", "start_date", "end_date", "gpa")
    @classmethod
    def normalize_optional_fields(cls, value: str | None) -> str | None:
        """Chuẩn hóa các trường chuỗi tùy chọn của mục học vấn."""
        return _clean_optional_str(value)


class CvWorkExperienceItem(BaseModel):
    """Một mục kinh nghiệm làm việc trích xuất từ CV."""

    company: str | None = Field(default=None, description="Tên công ty / tổ chức.")
    role: str | None = Field(default=None, description="Vị trí / chức danh đảm nhiệm.")
    start_date: str | None = Field(default=None, description="Thời điểm bắt đầu.")
    end_date: str | None = Field(default=None, description="Thời điểm kết thúc hoặc Hiện tại.")
    duration_months: int | None = Field(
        default=None,
        ge=0,
        le=600,
        description="Số tháng làm việc nếu xác định rõ từ CV (null nếu không đủ dữ kiện).",
    )
    responsibilities: list[str] = Field(
        default_factory=list,
        description="Danh sách công việc chính đã thực hiện.",
    )
    technologies: list[str] = Field(
        default_factory=list,
        description="Công nghệ/công cụ sử dụng trong vị trí này.",
    )
    achievements: list[str] = Field(
        default_factory=list,
        description="Thành tựu cụ thể nêu trong CV.",
    )

    @field_validator("company", "role", "start_date", "end_date")
    @classmethod
    def normalize_optional_fields(cls, value: str | None) -> str | None:
        """Chuẩn hóa chuỗi tùy chọn của mục kinh nghiệm làm việc."""
        return _clean_optional_str(value)

    @field_validator("responsibilities", "technologies", "achievements", mode="before")
    @classmethod
    def normalize_lists(cls, value: list[str] | None) -> list[str]:
        """Làm sạch danh sách mô tả công việc, công nghệ và thành tựu."""
        return _clean_str_list(value)


class CvProjectItem(BaseModel):
    """Một mục dự án (đồ án / dự án thực tế) trích xuất từ CV."""

    name: str = Field(..., min_length=1, description="Tên dự án nêu trong CV.")
    role: str | None = Field(default=None, description="Vai trò của ứng viên trong dự án.")
    technologies: list[str] = Field(default_factory=list, description="Các công nghệ sử dụng trong dự án.")
    responsibilities: list[str] = Field(default_factory=list, description="Công việc cụ thể ứng viên đã làm.")
    achievements: list[str] = Field(default_factory=list, description="Kết quả / thành tựu đo được.")
    description: str | None = Field(default=None, description="Mô tả ngắn gọn của dự án theo CV.")

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        """Chuẩn hóa tên dự án và đảm bảo không rỗng."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Tên dự án (`name`) không được để trống.")
        return cleaned

    @field_validator("role", "description")
    @classmethod
    def normalize_optional_fields(cls, value: str | None) -> str | None:
        """Chuẩn hóa chuỗi tùy chọn trong mục dự án."""
        return _clean_optional_str(value)

    @field_validator("technologies", "responsibilities", "achievements", mode="before")
    @classmethod
    def normalize_lists(cls, value: list[str] | None) -> list[str]:
        """Làm sạch danh sách công nghệ, công việc và thành tựu dự án."""
        return _clean_str_list(value)


class RawParsedCvData(BaseModel):
    """Cấu trúc thông tin CV trích xuất từ LLM (không suy diễn ngoài nội dung CV)."""

    contact: CvContactInfo = Field(default_factory=CvContactInfo, description="Thông tin liên hệ.")
    summary: str | None = Field(default=None, description="Tóm tắt mục tiêu/hồ sơ nêu trong CV (nếu có).")
    education: list[CvEducationItem] = Field(default_factory=list, description="Danh sách học vấn.")
    skills: list[str] = Field(
        default_factory=list,
        description="Kỹ năng chuyên môn/mềm được nêu trực tiếp trong CV.",
    )
    programming_languages_and_tech: list[str] = Field(
        default_factory=list,
        description="Ngôn ngữ lập trình, framework, thư viện, công cụ nêu trực tiếp trong CV.",
    )
    work_experience: list[CvWorkExperienceItem] = Field(
        default_factory=list,
        description="Danh sách kinh nghiệm làm việc.",
    )
    projects: list[CvProjectItem] = Field(default_factory=list, description="Danh sách dự án.")
    certifications: list[str] = Field(default_factory=list, description="Chứng chỉ / giải thưởng (nếu có).")
    total_experience_months: int | None = Field(
        default=None,
        ge=0,
        le=600,
        description="Tổng số tháng kinh nghiệm đi làm thực tế (null nếu CV không có mốc thời gian rõ).",
    )

    @field_validator("summary")
    @classmethod
    def normalize_summary(cls, value: str | None) -> str | None:
        """Chuẩn hóa phần tóm tắt CV."""
        return _clean_optional_str(value)

    @field_validator("skills", "programming_languages_and_tech", "certifications", mode="before")
    @classmethod
    def normalize_lists(cls, value: list[str] | None) -> list[str]:
        """Làm sạch danh sách kỹ năng, công nghệ và chứng chỉ."""
        return _clean_str_list(value)


class NormalizedCvSkills(BaseModel):
    """Kết quả chuẩn hóa kỹ năng và ánh xạ sang `topic_ids` trong `taxonomy.v1.json`."""

    canonical_skills: list[str] = Field(
        default_factory=list,
        description="Toàn bộ kỹ năng/công nghệ sau khi chuẩn hóa tên gọi chuẩn và khử trùng lặp.",
    )
    explicit_skills: list[str] = Field(
        default_factory=list,
        description="Kỹ năng được ứng viên liệt kê trực tiếp ở mục kỹ năng/công nghệ.",
    )
    project_skills: list[str] = Field(
        default_factory=list,
        description="Kỹ năng xuất hiện trong ngữ cảnh dự án hoặc kinh nghiệm làm việc.",
    )
    skills_by_domain: dict[str, list[str]] = Field(
        default_factory=dict,
        description="Gom nhóm kỹ năng chuẩn hóa theo lĩnh vực (Backend, Frontend, Database, DevOps & Cloud...).",
    )
    mapped_topic_ids: list[str] = Field(
        default_factory=list,
        description="Danh sách mã `topic_id` hợp lệ đã đối chiếu với `taxonomy.v1.json` (chỉ đọc).",
    )
    unmapped_skills: list[str] = Field(
        default_factory=list,
        description="Kỹ năng đã chuẩn hóa nhưng chưa ánh xạ trực tiếp tới mã chủ đề nào trong taxonomy.",
    )


class CvExtractionStats(BaseModel):
    """Thống kê kỹ thuật của bước đọc tệp CV và ẩn danh PII cục bộ."""

    file_type: CvFileTypeLiteral = Field(..., description="Định dạng tệp CV (`pdf` hoặc `docx`).")
    page_count: int = Field(..., ge=1, description="Số trang (PDF) hoặc số phần/đoạn chính (DOCX).")
    char_count: int = Field(..., ge=0, description="Số ký tự văn bản sạch sau khi chuẩn hóa NFC.")
    pii_masked_count: int = Field(
        ...,
        ge=0,
        description="Tổng số thực thể PII (email/SĐT) đã được mask trước khi gửi lên LLM.",
    )


class CvParseResponseData(BaseModel):
    """Kết quả tổng hợp hoàn chỉnh của pipeline CV Parser (Chặng 1)."""

    parsed_cv: RawParsedCvData = Field(..., description="Thông tin CV có cấu trúc trích xuất từ LLM.")
    normalized_skills: NormalizedCvSkills = Field(
        ...,
        description="Kỹ năng chuẩn hóa, phân tách explicit/project và ánh xạ taxonomy.",
    )
    extraction_stats: CvExtractionStats = Field(..., description="Thống kê đọc file và ẩn danh PII.")
    meta: PipelineMeta = Field(..., description="Metadata phiên bản model, pipeline và prompt.")


class ProjectProbeHint(BaseModel):
    """Gợi ý khía cạnh cần kiểm chứng/đào sâu từ một dự án thật trong CV (không sinh câu hỏi vào Question Bank)."""

    project_name: str = Field(..., description="Tên dự án trích từ CV.")
    role: str | None = Field(default=None, description="Vai trò của ứng viên trong dự án.")
    technologies: list[str] = Field(default_factory=list, description="Công nghệ chuẩn hóa dùng trong dự án.")
    probe_aspects: list[str] = Field(
        default_factory=list,
        description="Các khía cạnh kỹ thuật nên kiểm chứng khi phỏng vấn dựa trên mô tả dự án.",
    )


class CvPersonalizationRequest(BaseModel):
    """Payload đầu vào cho `POST /api/v1/cv/personalization` (Nhóm D & E)."""

    parsed_cv: RawParsedCvData = Field(..., description="Thông tin CV đã trích xuất từ `/api/v1/cv/parse`.")
    normalized_skills: NormalizedCvSkills | None = Field(
        default=None,
        description="Kỹ năng chuẩn hóa (tùy chọn; nếu bỏ trống hệ thống tự chuẩn hóa từ `parsed_cv`).",
    )
    position_id: str = Field(
        ...,
        min_length=2,
        max_length=128,
        description="Mã vị trí công việc mục tiêu theo `taxonomy.v1.json` (VD: `BACKEND_DEVELOPER`).",
    )
    target_level: ApplicableLevelLiteral | None = Field(
        default=None,
        description="Cấp độ phỏng vấn mục tiêu (`INTERN`, `FRESHER`, `JUNIOR`, `MIDDLE`, `SENIOR`).",
    )
    jd_text: str | None = Field(
        default=None,
        max_length=6000,
        description="Mô tả công việc JD tùy chọn dùng để trích xuất từ khóa trọng tâm và khoảng trống kỹ năng.",
    )

    @field_validator("position_id")
    @classmethod
    def normalize_position_id(cls, value: str) -> str:
        """Chuẩn hóa mã vị trí công việc về dạng chữ in hoa gọn khoảng trắng."""
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("`position_id` không được để trống.")
        return cleaned

    @field_validator("jd_text")
    @classmethod
    def normalize_jd_text(cls, value: str | None) -> str | None:
        """Chuẩn hóa văn bản JD tùy chọn."""
        return _clean_optional_str(value)


class CvPersonalizationResponseData(BaseModel):
    """Dữ liệu cá nhân hóa có cấu trúc khớp trực tiếp đầu vào `QuestionSelectionRequest`."""

    position_id: str = Field(..., description="Mã vị trí mục tiêu.")
    target_level: ApplicableLevelLiteral | None = Field(default=None, description="Cấp độ phỏng vấn mục tiêu.")
    cv_skills: list[str] = Field(
        default_factory=list,
        description="Danh sách kỹ năng chuẩn hóa truyền trực tiếp sang `QuestionSelectionRequest.cv_skills`.",
    )
    cv_summary: str = Field(
        ...,
        description="Tóm tắt ngắn gọn hồ sơ CV truyền trực tiếp sang `QuestionSelectionRequest.cv_summary`.",
    )
    focus_keywords: list[str] = Field(
        default_factory=list,
        description="Từ khóa trọng tâm kết hợp từ CV & JD truyền sang `QuestionSelectionRequest.focus_keywords`.",
    )
    matched_topics: list[str] = Field(
        default_factory=list,
        description="Danh sách mã `topic_id` hợp lệ từ `taxonomy.v1.json` khớp vị trí & hồ sơ ứng viên.",
    )
    suggested_topic_distribution: dict[str, float] = Field(
        default_factory=dict,
        description="Đề xuất tỷ lệ phân bổ chủ đề (tổng = 1.0) truyền sang `QuestionSelectionRequest.topic_distribution`.",
    )
    skill_gaps: list[str] = Field(
        default_factory=list,
        description="Các chủ đề/kỹ năng cốt lõi của vị trí hoặc JD chưa thấy thể hiện rõ trong CV.",
    )
    topics_to_verify: list[str] = Field(
        default_factory=list,
        description="Các chủ đề cần kiểm chứng sâu (VD: kỹ năng chỉ liệt kê explicit nhưng chưa thấy trong dự án).",
    )
    project_probe_hints: list[ProjectProbeHint] = Field(
        default_factory=list,
        description="Gợi ý khía cạnh đào sâu dự án từ CV (chỉ là dữ liệu định hướng, không sinh câu hỏi mới).",
    )
    meta: PipelineMeta = Field(..., description="Metadata phiên bản pipeline & taxonomy.")
