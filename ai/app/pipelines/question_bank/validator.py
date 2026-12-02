"""Module kiểm tra chất lượng dữ liệu Question Bank (100% thư viện chuẩn Python).

Chức năng chính:
- Đọc Taxonomy IT từ tệp JSON (không hardcode vị trí/chủ đề trong code).
- Kiểm tra cấu trúc, trường bắt buộc, kiểu dữ liệu và enum theo Question Schema v1.
- Phát hiện trùng `question_id` trên toàn bộ tập dữ liệu.
- Áp dụng quy tắc duyệt theo trạng thái (`DRAFT`, `PENDING_REVIEW`, `APPROVED`, `REJECTED`).
- Cảnh báo các cặp câu hỏi có nội dung giống hoặc gần giống nhau bằng độ tương đồng từ vựng.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

# Đường dẫn mặc định tới tệp Taxonomy v1
DEFAULT_TAXONOMY_PATH = (
    Path(__file__).resolve().parents[3]
    / "datasets"
    / "question_bank"
    / "schemas"
    / "taxonomy.v1.json"
)

# Biểu thức chính quy cho mã câu hỏi và mã taxonomy
QUESTION_ID_PATTERN = re.compile(r"^[A-Z]{2,6}_[A-Z0-9]{2,10}_[0-9]{3,4}$")
NON_WORD_PATTERN = re.compile(r"[^\w\s]", flags=re.UNICODE)
WHITESPACE_PATTERN = re.compile(r"\s+")

# Các tập giá trị Enum đã chốt theo Question Schema v1
VALID_QUESTION_TYPES = {
    "TECHNICAL",
    "BEHAVIORAL",
    "EXPERIENCE",
    "SCENARIO",
    "PROBLEM_SOLVING",
    "SYSTEM_DESIGN",
    "DEEP_DIVE",
}
VALID_DIFFICULTIES = {"EASY", "MEDIUM", "HARD"}
VALID_LEVELS = {"INTERN", "FRESHER", "JUNIOR", "MIDDLE", "SENIOR"}
VALID_COGNITIVE_LEVELS = {
    "REMEMBER",
    "UNDERSTAND",
    "APPLY",
    "ANALYZE",
    "EVALUATE",
    "CREATE",
}
VALID_REVIEW_STATUSES = {"DRAFT", "PENDING_REVIEW", "APPROVED", "REJECTED"}

# Tập trường bắt buộc và trường tùy chọn của Question Schema v1
REQUIRED_FIELDS = {
    "question_id",
    "question_text",
    "field_ids",
    "position_ids",
    "topic_ids",
    "question_type",
    "difficulty",
    "applicable_levels",
    "cognitive_level",
    "intent",
    "core_concepts",
    "expected_keywords",
    "rubric_criteria",
    "answer_outline",
    "follow_up_questions",
    "source",
    "source_license",
    "review_status",
}
OPTIONAL_FIELDS = {"schema_version", "review_notes"}
ALLOWED_FIELDS = REQUIRED_FIELDS | OPTIONAL_FIELDS

MIN_QUESTION_LENGTH = 10
MAX_QUESTION_LENGTH = 1000
MIN_INTENT_LENGTH = 5
MIN_APPROVED_OUTLINE_LENGTH = 15
MIN_APPROVED_RUBRIC_COUNT = 2


@dataclass
class TaxonomyData:
    """Lưu danh mục ID hợp lệ được nạp từ taxonomy.v1.json."""

    version: str
    field_ids: set[str]
    position_ids: set[str]
    topic_ids: set[str]
    position_to_field: dict[str, str] = field(default_factory=dict)


@dataclass
class ValidationIssue:
    """Mô tả một lỗi (ERROR) hoặc cảnh báo (WARNING) của một bản ghi câu hỏi."""

    severity: str  # "ERROR" hoặc "WARNING"
    code: str
    message: str
    file: str
    line: int
    question_id: str | None = None
    field: str | None = None


@dataclass
class SimilarityWarning:
    """Mô tả một cặp câu hỏi có nội dung gần giống nhau."""

    question_id_a: str
    question_id_b: str
    score: float
    match_type: str  # "EXACT_NORMALIZED" hoặc "NEAR_DUPLICATE"
    file_a: str
    line_a: int
    file_b: str
    line_b: int
    text_a: str
    text_b: str


@dataclass
class ValidationReport:
    """Báo cáo tổng hợp kết quả kiểm tra cho một hoặc nhiều tệp JSONL."""

    total_records: int = 0
    valid_records: int = 0
    errors: list[ValidationIssue] = field(default_factory=list)
    warnings: list[ValidationIssue] = field(default_factory=list)
    similar_pairs: list[SimilarityWarning] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Chuyển báo cáo sang dict để xuất JSON."""
        return {
            "summary": {
                "total_records": self.total_records,
                "valid_records": self.valid_records,
                "error_count": len(self.errors),
                "warning_count": len(self.warnings),
                "similar_pair_count": len(self.similar_pairs),
            },
            "errors": [asdict(item) for item in self.errors],
            "warnings": [asdict(item) for item in self.warnings],
            "similar_pairs": [asdict(item) for item in self.similar_pairs],
        }


def load_taxonomy(path: Path = DEFAULT_TAXONOMY_PATH) -> TaxonomyData:
    """Đọc tệp taxonomy JSON và trả về tập ID hợp lệ cho field, position, topic."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return TaxonomyData(
        version=raw["taxonomy_version"],
        field_ids={item["id"] for item in raw["fields"]},
        position_ids={item["id"] for item in raw["positions"]},
        topic_ids={item["id"] for item in raw["topics"]},
        position_to_field={
            item["id"]: item["field_id"]
            for item in raw["positions"]
            if "field_id" in item
        },
    )


def normalize_text(text: str) -> str:
    """Chuẩn hóa câu hỏi (chữ thường, bỏ dấu câu và khoảng trắng thừa) để so sánh trùng lặp."""
    lowered = text.strip().lower()
    no_punct = NON_WORD_PATTERN.sub(" ", lowered)
    return WHITESPACE_PATTERN.sub(" ", no_punct).strip()


def compute_text_similarity(text_a: str, text_b: str) -> float:
    """Tính độ tương đồng từ vựng (0.0 đến 1.0) kết hợp SequenceMatcher và Jaccard."""
    norm_a = normalize_text(text_a)
    norm_b = normalize_text(text_b)
    if not norm_a or not norm_b:
        return 0.0
    if norm_a == norm_b:
        return 1.0

    seq_ratio = SequenceMatcher(None, norm_a, norm_b).ratio()
    tokens_a = set(norm_a.split())
    tokens_b = set(norm_b.split())
    union_size = len(tokens_a | tokens_b)
    jaccard = len(tokens_a & tokens_b) / union_size if union_size else 0.0

    # Lấy giá trị trung bình có trọng số để vừa bắt câu đảo từ vừa bắt câu gần giống chuỗi
    return round(0.6 * seq_ratio + 0.4 * jaccard, 4)


def _validate_string_list(
    value: Any,
    field_name: str,
    file_name: str,
    line_no: int,
    question_id: str | None,
    min_items: int = 0,
) -> list[ValidationIssue]:
    """Kiểm tra một trường dạng danh sách chuỗi không rỗng và không trùng phần tử."""
    issues: list[ValidationIssue] = []
    if not isinstance(value, list):
        issues.append(
            ValidationIssue(
                severity="ERROR",
                code="INVALID_TYPE",
                message=f"Trường '{field_name}' phải là danh sách (list).",
                file=file_name,
                line=line_no,
                question_id=question_id,
                field=field_name,
            )
        )
        return issues

    if len(value) < min_items:
        issues.append(
            ValidationIssue(
                severity="ERROR",
                code="TOO_FEW_ITEMS",
                message=f"Trường '{field_name}' cần ít nhất {min_items} phần tử.",
                file=file_name,
                line=line_no,
                question_id=question_id,
                field=field_name,
            )
        )

    seen: set[str] = set()
    for item in value:
        if not isinstance(item, str) or not item.strip():
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    code="EMPTY_LIST_ITEM",
                    message=f"Trường '{field_name}' chứa phần tử rỗng hoặc không phải chuỗi.",
                    file=file_name,
                    line=line_no,
                    question_id=question_id,
                    field=field_name,
                )
            )
            continue
        key = item.strip().casefold()
        if key in seen:
            issues.append(
                ValidationIssue(
                    severity="ERROR",
                    code="DUPLICATE_LIST_ITEM",
                    message=f"Trường '{field_name}' có phần tử trùng lặp: '{item}'.",
                    file=file_name,
                    line=line_no,
                    question_id=question_id,
                    field=field_name,
                )
            )
        seen.add(key)

    return issues


def validate_record(
    record: Any,
    taxonomy: TaxonomyData,
    file_name: str = "<memory>",
    line_no: int = 1,
) -> tuple[list[ValidationIssue], list[ValidationIssue]]:
    """Kiểm tra một bản ghi câu hỏi và trả về cặp danh sách (errors, warnings)."""
    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []

    if not isinstance(record, dict):
        errors.append(
            ValidationIssue(
                severity="ERROR",
                code="INVALID_RECORD",
                message="Mỗi dòng JSONL phải là một JSON object.",
                file=file_name,
                line=line_no,
            )
        )
        return errors, warnings

    qid = record.get("question_id") if isinstance(record.get("question_id"), str) else None

    # 1. Kiểm tra thiếu trường bắt buộc và thừa trường ngoài schema
    missing = sorted(REQUIRED_FIELDS - set(record.keys()))
    for field_name in missing:
        errors.append(
            ValidationIssue(
                severity="ERROR",
                code="MISSING_FIELD",
                message=f"Thiếu trường bắt buộc '{field_name}'.",
                file=file_name,
                line=line_no,
                question_id=qid,
                field=field_name,
            )
        )

    extra = sorted(set(record.keys()) - ALLOWED_FIELDS)
    for field_name in extra:
        errors.append(
            ValidationIssue(
                severity="ERROR",
                code="UNKNOWN_FIELD",
                message=f"Trường '{field_name}' không nằm trong Question Schema v1.",
                file=file_name,
                line=line_no,
                question_id=qid,
                field=field_name,
            )
        )

    # 2. Kiểm tra định dạng question_id
    if "question_id" in record:
        if not isinstance(record["question_id"], str) or not QUESTION_ID_PATTERN.match(
            record["question_id"].strip()
        ):
            errors.append(
                ValidationIssue(
                    severity="ERROR",
                    code="INVALID_QUESTION_ID",
                    message="question_id phải đúng định dạng VD: BE_API_001 hoặc GEN_OS_001.",
                    file=file_name,
                    line=line_no,
                    question_id=qid,
                    field="question_id",
                )
            )

    # 3. Kiểm tra nội dung câu hỏi (rỗng, quá ngắn hoặc quá dài)
    if "question_text" in record:
        qtext = record["question_text"]
        if not isinstance(qtext, str) or not qtext.strip():
            errors.append(
                ValidationIssue(
                    severity="ERROR",
                    code="EMPTY_QUESTION_TEXT",
                    message="question_text không được để trống.",
                    file=file_name,
                    line=line_no,
                    question_id=qid,
                    field="question_text",
                )
            )
        else:
            length = len(qtext.strip())
            if length < MIN_QUESTION_LENGTH:
                errors.append(
                    ValidationIssue(
                        severity="ERROR",
                        code="QUESTION_TOO_SHORT",
                        message=f"question_text quá ngắn ({length} ký tự, tối thiểu {MIN_QUESTION_LENGTH}).",
                        file=file_name,
                        line=line_no,
                        question_id=qid,
                        field="question_text",
                    )
                )
            elif length > MAX_QUESTION_LENGTH:
                errors.append(
                    ValidationIssue(
                        severity="ERROR",
                        code="QUESTION_TOO_LONG",
                        message=f"question_text quá dài ({length} ký tự, tối đa {MAX_QUESTION_LENGTH}).",
                        file=file_name,
                        line=line_no,
                        question_id=qid,
                        field="question_text",
                    )
                )

    # 4. Kiểm tra các trường Enum: difficulty, question_type, cognitive_level, review_status, applicable_levels
    enum_checks = [
        ("difficulty", VALID_DIFFICULTIES, "INVALID_DIFFICULTY"),
        ("question_type", VALID_QUESTION_TYPES, "INVALID_QUESTION_TYPE"),
        ("cognitive_level", VALID_COGNITIVE_LEVELS, "INVALID_COGNITIVE_LEVEL"),
        ("review_status", VALID_REVIEW_STATUSES, "INVALID_REVIEW_STATUS"),
    ]
    for field_name, allowed_set, code in enum_checks:
        if field_name in record:
            val = record[field_name]
            if not isinstance(val, str) or val not in allowed_set:
                errors.append(
                    ValidationIssue(
                        severity="ERROR",
                        code=code,
                        message=f"Giá trị '{val}' không hợp lệ cho '{field_name}'. Hợp lệ: {sorted(allowed_set)}.",
                        file=file_name,
                        line=line_no,
                        question_id=qid,
                        field=field_name,
                    )
                )

    if "applicable_levels" in record:
        level_issues = _validate_string_list(
            record["applicable_levels"], "applicable_levels", file_name, line_no, qid, min_items=1
        )
        errors.extend(level_issues)
        if isinstance(record["applicable_levels"], list):
            for lvl in record["applicable_levels"]:
                if isinstance(lvl, str) and lvl not in VALID_LEVELS:
                    errors.append(
                        ValidationIssue(
                            severity="ERROR",
                            code="INVALID_LEVEL",
                            message=f"Cấp độ '{lvl}' không hợp lệ. Hợp lệ: {sorted(VALID_LEVELS)}.",
                            file=file_name,
                            line=line_no,
                            question_id=qid,
                            field="applicable_levels",
                        )
                    )

    # 5. Kiểm tra Taxonomy: field_ids, position_ids, topic_ids
    taxonomy_checks = [
        ("field_ids", taxonomy.field_ids, "INVALID_FIELD_ID"),
        ("position_ids", taxonomy.position_ids, "INVALID_POSITION_ID"),
        ("topic_ids", taxonomy.topic_ids, "INVALID_TOPIC_ID"),
    ]
    for field_name, valid_ids, code in taxonomy_checks:
        if field_name in record:
            list_issues = _validate_string_list(
                record[field_name], field_name, file_name, line_no, qid, min_items=1
            )
            errors.extend(list_issues)
            if isinstance(record[field_name], list):
                for item in record[field_name]:
                    if isinstance(item, str) and item.strip() and item not in valid_ids:
                        errors.append(
                            ValidationIssue(
                                severity="ERROR",
                                code=code,
                                message=f"'{item}' trong '{field_name}' không tồn tại trong taxonomy v{taxonomy.version}.",
                                file=file_name,
                                line=line_no,
                                question_id=qid,
                                field=field_name,
                            )
                        )

    # 5b. Kiểm tra tính nhất quán giữa field_ids và position_ids
    if (
        isinstance(record.get("field_ids"), list)
        and isinstance(record.get("position_ids"), list)
        and taxonomy.position_to_field
    ):
        present_fields = {f for f in record["field_ids"] if isinstance(f, str)}
        missing_field_positions: dict[str, list[str]] = {}
        for pos in record["position_ids"]:
            if isinstance(pos, str) and pos in taxonomy.position_to_field:
                parent_field = taxonomy.position_to_field[pos]
                if parent_field not in present_fields:
                    missing_field_positions.setdefault(parent_field, []).append(pos)
        for missing_field, positions in sorted(missing_field_positions.items()):
            pos_list = ", ".join(positions)
            errors.append(
                ValidationIssue(
                    severity="ERROR",
                    code="FIELD_POSITION_MISMATCH",
                    message=(
                        f"position_ids có [{pos_list}] thuộc lĩnh vực '{missing_field}' "
                        f"nhưng field_ids chưa bao gồm '{missing_field}'."
                    ),
                    file=file_name,
                    line=line_no,
                    question_id=qid,
                    field="field_ids",
                )
            )

    # 6. Kiểm tra intent, source, source_license và các danh sách nội dung
    if "intent" in record:
        intent = record["intent"]
        if not isinstance(intent, str) or len(intent.strip()) < MIN_INTENT_LENGTH:
            errors.append(
                ValidationIssue(
                    severity="ERROR",
                    code="INVALID_INTENT",
                    message=f"Trường 'intent' phải là chuỗi dài tối thiểu {MIN_INTENT_LENGTH} ký tự.",
                    file=file_name,
                    line=line_no,
                    question_id=qid,
                    field="intent",
                )
            )

    for str_field in ("source", "source_license"):
        if str_field in record:
            val = record[str_field]
            if not isinstance(val, str) or not val.strip():
                errors.append(
                    ValidationIssue(
                        severity="ERROR",
                        code="EMPTY_METADATA",
                        message=f"Trường '{str_field}' không được để trống.",
                        file=file_name,
                        line=line_no,
                        question_id=qid,
                        field=str_field,
                    )
                )

    for list_field in ("core_concepts", "expected_keywords", "rubric_criteria", "follow_up_questions"):
        if list_field in record:
            errors.extend(
                _validate_string_list(record[list_field], list_field, file_name, line_no, qid, min_items=0)
            )

    if "answer_outline" in record and not isinstance(record["answer_outline"], str):
        errors.append(
            ValidationIssue(
                severity="ERROR",
                code="INVALID_TYPE",
                message="Trường 'answer_outline' phải là chuỗi.",
                file=file_name,
                line=line_no,
                question_id=qid,
                field="answer_outline",
            )
        )

    # 7. Kiểm tra quy tắc chất lượng theo review_status (rubric, core_concepts, keywords, outline)
    status = record.get("review_status")
    target_bucket = errors if status == "APPROVED" else warnings
    severity = "ERROR" if status == "APPROVED" else "WARNING"

    core_concepts = record.get("core_concepts")
    if isinstance(core_concepts, list) and len(core_concepts) < 1:
        target_bucket.append(
            ValidationIssue(
                severity=severity,
                code="MISSING_CORE_CONCEPTS",
                message="Thiếu core_concepts (cần ít nhất 1 khái niệm cốt lõi trước khi APPROVED).",
                file=file_name,
                line=line_no,
                question_id=qid,
                field="core_concepts",
            )
        )

    expected_keywords = record.get("expected_keywords")
    if isinstance(expected_keywords, list) and len(expected_keywords) < 1:
        target_bucket.append(
            ValidationIssue(
                severity=severity,
                code="MISSING_EXPECTED_KEYWORDS",
                message="Thiếu expected_keywords (cần ít nhất 1 từ khóa tham chiếu trước khi APPROVED).",
                file=file_name,
                line=line_no,
                question_id=qid,
                field="expected_keywords",
            )
        )

    rubric_criteria = record.get("rubric_criteria")
    if isinstance(rubric_criteria, list) and len(rubric_criteria) < MIN_APPROVED_RUBRIC_COUNT:
        target_bucket.append(
            ValidationIssue(
                severity=severity,
                code="MISSING_RUBRIC_CRITERIA",
                message=f"Thiếu rubric_criteria (cần ít nhất {MIN_APPROVED_RUBRIC_COUNT} tiêu chí chấm điểm trước khi APPROVED).",
                file=file_name,
                line=line_no,
                question_id=qid,
                field="rubric_criteria",
            )
        )

    answer_outline = record.get("answer_outline")
    if isinstance(answer_outline, str) and len(answer_outline.strip()) < MIN_APPROVED_OUTLINE_LENGTH:
        target_bucket.append(
            ValidationIssue(
                severity=severity,
                code="MISSING_ANSWER_OUTLINE",
                message=f"Thiếu hoặc quá ngắn answer_outline (cần ít nhất {MIN_APPROVED_OUTLINE_LENGTH} ký tự trước khi APPROVED).",
                file=file_name,
                line=line_no,
                question_id=qid,
                field="answer_outline",
            )
        )

    if status == "REJECTED":
        notes = record.get("review_notes", "")
        if not isinstance(notes, str) or not notes.strip():
            errors.append(
                ValidationIssue(
                    severity="ERROR",
                    code="MISSING_REVIEW_NOTES",
                    message="Câu hỏi trạng thái REJECTED bắt buộc có review_notes giải thích lý do.",
                    file=file_name,
                    line=line_no,
                    question_id=qid,
                    field="review_notes",
                )
            )

    return errors, warnings


def find_similar_questions(
    entries: list[dict[str, Any]],
    threshold: float = 0.75,
) -> list[SimilarityWarning]:
    """So sánh từng cặp câu hỏi để cảnh báo câu trùng hoặc gần giống nhau."""
    similar_pairs: list[SimilarityWarning] = []
    total = len(entries)

    for i in range(total):
        a = entries[i]
        for j in range(i + 1, total):
            b = entries[j]
            score = compute_text_similarity(a["question_text"], b["question_text"])
            if score >= threshold:
                match_type = "EXACT_NORMALIZED" if score == 1.0 else "NEAR_DUPLICATE"
                similar_pairs.append(
                    SimilarityWarning(
                        question_id_a=a["question_id"],
                        question_id_b=b["question_id"],
                        score=score,
                        match_type=match_type,
                        file_a=a["file"],
                        line_a=a["line"],
                        file_b=b["file"],
                        line_b=b["line"],
                        text_a=a["question_text"],
                        text_b=b["question_text"],
                    )
                )

    similar_pairs.sort(key=lambda item: item.score, reverse=True)
    return similar_pairs


def collect_jsonl_files(paths: list[Path]) -> list[Path]:
    """Thu thập danh sách các tệp .jsonl từ đường dẫn tệp hoặc thư mục truyền vào."""
    files: list[Path] = []
    for path in paths:
        if path.is_file():
            files.append(path)
        elif path.is_dir():
            files.extend(sorted(path.rglob("*.jsonl")))
        else:
            raise FileNotFoundError(f"Không tìm thấy đường dẫn: {path}")
    return files


def validate_jsonl_paths(
    paths: list[Path],
    taxonomy_path: Path = DEFAULT_TAXONOMY_PATH,
    similarity_threshold: float = 0.75,
) -> ValidationReport:
    """Chạy kiểm tra toàn bộ các tệp JSONL (schema, taxonomy, trùng ID và câu gần giống)."""
    taxonomy = load_taxonomy(taxonomy_path)
    files = collect_jsonl_files(paths)
    report = ValidationReport()

    seen_ids: dict[str, tuple[str, int]] = {}
    text_entries: list[dict[str, Any]] = []

    for file_path in files:
        file_label = str(file_path)
        lines = file_path.read_text(encoding="utf-8").splitlines()

        for line_no, raw_line in enumerate(lines, start=1):
            stripped = raw_line.strip()
            if not stripped:
                continue

            report.total_records += 1
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError as exc:
                report.errors.append(
                    ValidationIssue(
                        severity="ERROR",
                        code="INVALID_JSON",
                        message=f"Lỗi cú pháp JSON: {exc.msg}",
                        file=file_label,
                        line=line_no,
                    )
                )
                continue

            rec_errors, rec_warnings = validate_record(
                record=record,
                taxonomy=taxonomy,
                file_name=file_label,
                line_no=line_no,
            )

            # Kiểm tra trùng question_id trên toàn bộ tập dữ liệu
            qid = record.get("question_id") if isinstance(record, dict) else None
            if isinstance(qid, str) and qid.strip():
                clean_qid = qid.strip()
                if clean_qid in seen_ids:
                    prev_file, prev_line = seen_ids[clean_qid]
                    rec_errors.append(
                        ValidationIssue(
                            severity="ERROR",
                            code="DUPLICATE_QUESTION_ID",
                            message=(
                                f"question_id '{clean_qid}' bị trùng với bản ghi tại "
                                f"{prev_file}:{prev_line}."
                            ),
                            file=file_label,
                            line=line_no,
                            question_id=clean_qid,
                            field="question_id",
                        )
                    )
                else:
                    seen_ids[clean_qid] = (file_label, line_no)

            report.errors.extend(rec_errors)
            report.warnings.extend(rec_warnings)
            if not rec_errors:
                report.valid_records += 1

            # Lưu các câu có nội dung để so sánh gần trùng ở bước cuối
            qtext = record.get("question_text") if isinstance(record, dict) else None
            if isinstance(qtext, str) and qtext.strip():
                text_entries.append(
                    {
                        "question_id": qid or f"LINE_{line_no}",
                        "question_text": qtext.strip(),
                        "file": file_label,
                        "line": line_no,
                    }
                )

    report.similar_pairs = find_similar_questions(
        text_entries, threshold=similarity_threshold
    )
    return report
