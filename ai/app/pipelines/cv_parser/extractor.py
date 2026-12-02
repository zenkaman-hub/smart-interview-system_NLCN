"""Trích xuất văn bản CV từ PDF/DOCX trong RAM, phát hiện PDF scan và mask PII cục bộ (Tuần 5 — Nhóm A).

Chức năng chính:
- Đọc trực tiếp tệp PDF (`pypdf`) và DOCX (`python-docx`, gồm cả đoạn văn và bảng) qua `io.BytesIO`
  nhằm tuyệt đối không lưu tệp CV người dùng xuống ổ đĩa.
- Validate chặt định dạng (đuôi tệp + magic bytes), tệp rỗng, giới hạn dung lượng (mặc định 10 MB)
  và tệp hỏng/mã hóa mật khẩu.
- Phát hiện PDF scan / ảnh hoặc nội dung < 50 ký tự có nghĩa -> ném `AppException(422,
  error_code="CV_SCANNED_OR_UNREADABLE")`, không gửi chuỗi rỗng lên LLM.
- Chuẩn hóa Unicode NFC, làm gọn khoảng trắng và trích xuất + mask PII (email, SĐT) bằng Regex
  cục bộ trước khi gửi văn bản CV lên LLM Gateway.
"""

from __future__ import annotations

import io
import re
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

from docx import Document
from pypdf import PdfReader

from app.core.exceptions import AppException
from app.schemas.cv import CvFileTypeLiteral

DEFAULT_MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MIN_MEANINGFUL_CHARS = 50

EMAIL_PLACEHOLDER = "[EMAIL_REDACTED]"
PHONE_PLACEHOLDER = "[PHONE_REDACTED]"

_PDF_MAGIC = b"%PDF-"
_ZIP_MAGIC = b"PK\x03\x04"

_EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
)

# Khớp số điện thoại VN (+84 / 0...) và quốc tế (+xx ...), tránh bắt nhầm mốc năm (2020-2024).
_PHONE_CANDIDATE_RE = re.compile(
    r"(?<![A-Za-z0-9/])(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?){2,4}\d{2,4}(?![A-Za-z0-9/])",
)

_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_HORIZONTAL_SPACE_RE = re.compile(r"[ \t\r\f\v]+")
_MULTI_NEWLINE_RE = re.compile(r"\n{3,}")


@dataclass(frozen=True)
class ExtractedCvDocument:
    """Kết quả trích xuất văn bản CV sạch kèm bản đã mask PII để gửi sang LLM."""

    raw_text: str
    masked_text: str
    file_type: CvFileTypeLiteral
    page_count: int
    char_count: int
    meaningful_char_count: int
    extracted_emails: list[str] = field(default_factory=list)
    extracted_phones: list[str] = field(default_factory=list)
    pii_masked_count: int = 0


def normalize_cv_text(raw_text: str) -> str:
    """Chuẩn hóa văn bản CV về Unicode NFC, loại ký tự điều khiển và làm gọn khoảng trắng."""
    if not raw_text:
        return ""
    text = unicodedata.normalize("NFC", raw_text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _CONTROL_CHAR_RE.sub("", text)
    lines = [_HORIZONTAL_SPACE_RE.sub(" ", line).strip() for line in text.split("\n")]
    cleaned = "\n".join(lines)
    cleaned = _MULTI_NEWLINE_RE.sub("\n\n", cleaned)
    return cleaned.strip()


def count_meaningful_chars(text: str) -> int:
    """Đếm số ký tự có nghĩa (chữ cái và chữ số) để phát hiện PDF scan hoặc trang trắng."""
    return sum(1 for ch in text if ch.isalnum())


def extract_and_mask_pii(text: str) -> tuple[str, list[str], list[str], int]:
    """Trích xuất email & SĐT bằng Regex cục bộ và thay thế bằng placeholder an toàn trước khi gọi LLM."""
    emails: list[str] = []
    seen_emails: set[str] = set()
    masked_count = 0

    def _replace_email(match: re.Match[str]) -> str:
        nonlocal masked_count
        val = match.group(0).strip()
        key = val.lower()
        if key not in seen_emails:
            seen_emails.add(key)
            emails.append(val)
        masked_count += 1
        return EMAIL_PLACEHOLDER

    masked = _EMAIL_RE.sub(_replace_email, text)

    phones: list[str] = []
    seen_phones: set[str] = set()

    def _replace_phone(match: re.Match[str]) -> str:
        nonlocal masked_count
        raw_val = match.group(0).strip()
        digits = re.sub(r"\D", "", raw_val)
        # Số điện thoại hợp lệ cần có 9..13 chữ số; bỏ qua các chuỗi dạng năm 2021-2024 (8 số).
        if not (9 <= len(digits) <= 13):
            return raw_val
        # Tránh nhầm dãy ngày tháng kiểu 01.02.2023 nếu chỉ có 8 chữ số (đã bị lọc ở trên).
        if digits not in seen_phones:
            seen_phones.add(digits)
            phones.append(raw_val)
        masked_count += 1
        return PHONE_PLACEHOLDER

    masked = _PHONE_CANDIDATE_RE.sub(_replace_phone, masked)
    return masked, emails, phones, masked_count


def _detect_file_type(filename: str, content: bytes) -> CvFileTypeLiteral:
    """Kiểm tra đuôi tệp và magic bytes để xác định định dạng hợp lệ (`pdf` hoặc `docx`)."""
    suffix = Path(filename or "").suffix.lower()
    if suffix == ".pdf":
        if not content.lstrip().startswith(_PDF_MAGIC):
            raise AppException(
                error_code="CV_FILE_CORRUPTED",
                message="Tệp có đuôi .pdf nhưng cấu trúc header PDF không hợp lệ hoặc đã bị hỏng.",
                status_code=422,
            )
        return "pdf"

    if suffix == ".docx":
        if not content.startswith(_ZIP_MAGIC):
            raise AppException(
                error_code="CV_FILE_CORRUPTED",
                message="Tệp có đuôi .docx nhưng không phải định dạng OpenXML hợp lệ hoặc đã bị hỏng.",
                status_code=422,
            )
        return "docx"

    raise AppException(
        error_code="UNSUPPORTED_CV_FORMAT",
        message="Chỉ hỗ trợ tệp CV định dạng PDF (.pdf) hoặc Word (.docx).",
        status_code=422,
    )


def _extract_pdf_text(content: bytes) -> tuple[str, int]:
    """Đọc toàn bộ văn bản từ các trang PDF trong bộ nhớ bằng `pypdf`."""
    try:
        reader = PdfReader(io.BytesIO(content))
        if reader.is_encrypted:
            raise AppException(
                error_code="CV_FILE_CORRUPTED",
                message="Tệp PDF đang được đặt mật khẩu bảo vệ, không thể trích xuất văn bản.",
                status_code=422,
            )
        page_count = len(reader.pages)
        if page_count == 0:
            return "", 1
        page_texts: list[str] = []
        for page in reader.pages:
            extracted = page.extract_text() or ""
            if extracted.strip():
                page_texts.append(extracted)
        return "\n\n".join(page_texts), page_count
    except AppException:
        raise
    except Exception as exc:
        raise AppException(
            error_code="CV_FILE_CORRUPTED",
            message=f"Không thể đọc tệp PDF (tệp bị hỏng hoặc không đúng chuẩn): {exc}",
            status_code=422,
        ) from exc


def _extract_docx_text(content: bytes) -> tuple[str, int]:
    """Đọc toàn bộ văn bản từ đoạn văn (`paragraphs`) và bảng (`tables`) của tệp DOCX trong bộ nhớ."""
    try:
        doc = Document(io.BytesIO(content))
    except (zipfile.BadZipFile, Exception) as exc:
        raise AppException(
            error_code="CV_FILE_CORRUPTED",
            message=f"Không thể đọc tệp DOCX (tệp bị hỏng hoặc không đúng chuẩn): {exc}",
            status_code=422,
        ) from exc

    blocks: list[str] = []
    for para in doc.paragraphs:
        if para.text and para.text.strip():
            blocks.append(para.text.strip())

    # Đọc thêm nội dung trong các bảng (nhiều mẫu CV trình bày 2 cột bằng bảng).
    for table in doc.tables:
        for row in table.rows:
            row_cells: list[str] = []
            prev_text: str | None = None
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text and cell_text != prev_text:
                    row_cells.append(cell_text)
                    prev_text = cell_text
            if row_cells:
                blocks.append(" | ".join(row_cells))

    section_count = max(1, len(doc.sections))
    return "\n".join(blocks), section_count


def extract_cv_document(
    content: bytes,
    filename: str,
    *,
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
    min_meaningful_chars: int = MIN_MEANINGFUL_CHARS,
) -> ExtractedCvDocument:
    """Validate tệp CV, trích xuất văn bản sạch, phát hiện PDF scan và ẩn danh PII cục bộ."""
    if not content:
        raise AppException(
            error_code="CV_FILE_EMPTY",
            message="Tệp CV tải lên bị rỗng (0 byte).",
            status_code=422,
        )

    if len(content) > max_file_size_bytes:
        max_mb = round(max_file_size_bytes / (1024 * 1024), 1)
        raise AppException(
            error_code="CV_FILE_TOO_LARGE",
            message=f"Dung lượng tệp CV vượt quá giới hạn cho phép ({max_mb} MB).",
            status_code=413,
        )

    file_type = _detect_file_type(filename, content)
    if file_type == "pdf":
        raw_extracted, page_count = _extract_pdf_text(content)
    else:
        raw_extracted, page_count = _extract_docx_text(content)

    normalized_text = normalize_cv_text(raw_extracted)
    meaningful_chars = count_meaningful_chars(normalized_text)

    if meaningful_chars < min_meaningful_chars:
        raise AppException(
            error_code="CV_SCANNED_OR_UNREADABLE",
            message=(
                "Không thể trích xuất đủ văn bản có nghĩa từ tệp CV "
                f"(chỉ đọc được {meaningful_chars} ký tự, tối thiểu {min_meaningful_chars}). "
                "Tệp có thể là PDF dạng ảnh scan; vui lòng dùng tệp PDF/DOCX chứa văn bản (text-based) hoặc OCR trước."
            ),
            status_code=422,
        )

    masked_text, emails, phones, pii_masked_count = extract_and_mask_pii(normalized_text)

    return ExtractedCvDocument(
        raw_text=normalized_text,
        masked_text=masked_text,
        file_type=file_type,
        page_count=page_count,
        char_count=len(normalized_text),
        meaningful_char_count=meaningful_chars,
        extracted_emails=emails,
        extracted_phones=phones,
        pii_masked_count=pii_masked_count,
    )
