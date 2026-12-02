"""Gói pipeline CV Parser: đọc PDF/DOCX, ẩn danh PII, trích xuất LLM và chuẩn hóa kỹ năng (Tuần 5).

Chức năng chính:
- Xuất công khai các thành phần cốt lõi của Chặng 1:
  - Nhóm A: `extract_cv_document`, `extract_and_mask_pii`, `normalize_cv_text`, `ExtractedCvDocument`.
  - Nhóm B: `CvParserPipeline`, `build_cv_parse_messages`, `CV_PARSER_PIPELINE_VERSION`, `CV_PARSE_PROMPT_VERSION`.
  - Nhóm C: `normalize_cv_skills`, `canonicalize_skill_name`, `load_valid_taxonomy_topics`.
"""

from app.pipelines.cv_parser.extractor import (
    EMAIL_PLACEHOLDER,
    PHONE_PLACEHOLDER,
    ExtractedCvDocument,
    count_meaningful_chars,
    extract_and_mask_pii,
    extract_cv_document,
    normalize_cv_text,
)
from app.pipelines.cv_parser.normalizer import (
    canonicalize_skill_name,
    load_valid_taxonomy_topics,
    normalize_cv_skills,
)
from app.pipelines.cv_parser.parser import (
    CV_PARSE_PROMPT_VERSION,
    CV_PARSER_PIPELINE_VERSION,
    CvParserPipeline,
    build_cv_parse_messages,
    sanitize_cv_text_for_prompt,
)
from app.pipelines.cv_parser.personalizer import (
    PERSONALIZER_PIPELINE_VERSION,
    build_personalization_data,
    extract_jd_skills_and_topics,
)

__all__ = [
    "CV_PARSE_PROMPT_VERSION",
    "CV_PARSER_PIPELINE_VERSION",
    "EMAIL_PLACEHOLDER",
    "ExtractedCvDocument",
    "PERSONALIZER_PIPELINE_VERSION",
    "PHONE_PLACEHOLDER",
    "CvParserPipeline",
    "build_cv_parse_messages",
    "build_personalization_data",
    "canonicalize_skill_name",
    "count_meaningful_chars",
    "extract_and_mask_pii",
    "extract_cv_document",
    "extract_jd_skills_and_topics",
    "load_valid_taxonomy_topics",
    "normalize_cv_skills",
    "normalize_cv_text",
    "sanitize_cv_text_for_prompt",
]
