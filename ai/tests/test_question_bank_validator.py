"""Bộ kiểm thử đơn vị (unittest) cho module kiểm tra Question Bank.

Chức năng chính:
- Kiểm tra đủ 8 nhóm lỗi/cảnh báo: thiếu trường, trùng ID, sai difficulty,
  sai question_type, sai taxonomy (position/topic), câu hỏi quá ngắn/rỗng,
  thiếu rubric/core_concepts, và phát hiện câu hỏi gần giống nhau.
- Kiểm tra tệp mẫu `question.example.v1.jsonl` đạt chuẩn không có lỗi ERROR.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.pipelines.question_bank.validator import (  # noqa: E402
    DEFAULT_TAXONOMY_PATH,
    load_taxonomy,
    validate_jsonl_paths,
    validate_record,
)

EXAMPLE_JSONL_PATH = (
    AI_ROOT / "datasets" / "question_bank" / "schemas" / "question.example.v1.jsonl"
)


def make_base_record(**overrides) -> dict:
    """Tạo một bản ghi câu hỏi APPROVED hợp lệ làm dữ liệu nền cho test."""
    record = {
        "schema_version": "1.0.0",
        "question_id": "GEN_OS_001",
        "question_text": "Trình bày sự khác nhau giữa process và thread trong hệ điều hành.",
        "field_ids": ["GENERAL_IT", "SOFTWARE_ENGINEERING"],
        "position_ids": ["BACKEND_DEVELOPER"],
        "topic_ids": ["OPERATING_SYSTEMS"],
        "question_type": "TECHNICAL",
        "difficulty": "MEDIUM",
        "applicable_levels": ["INTERN", "FRESHER", "JUNIOR"],
        "cognitive_level": "ANALYZE",
        "intent": "Đánh giá kiến thức nền tảng về tiến trình và luồng.",
        "core_concepts": ["Process", "Thread", "Memory", "Resource"],
        "expected_keywords": ["bộ nhớ", "tài nguyên", "độc lập", "chia sẻ"],
        "rubric_criteria": [
            "Phân biệt đúng không gian bộ nhớ giữa process và thread",
            "Nêu được ưu nhược điểm về chia sẻ tài nguyên và chi phí chuyển ngữ cảnh",
        ],
        "answer_outline": "Process có vùng nhớ độc lập; thread dùng chung bộ nhớ trong cùng process nhưng có stack riêng.",
        "follow_up_questions": ["Khi nào nên dùng đa tiến trình thay vì đa luồng?"],
        "source": "Team-authored",
        "source_license": "Original",
        "review_status": "APPROVED",
        "review_notes": "",
    }
    record.update(overrides)
    return record


class TestQuestionBankValidator(unittest.TestCase):
    """Kiểm thử các quy tắc kiểm tra dữ liệu Question Bank."""

    @classmethod
    def setUpClass(cls) -> None:
        """Nạp dữ liệu Taxonomy v1 một lần cho toàn bộ lớp test."""
        cls.taxonomy = load_taxonomy(DEFAULT_TAXONOMY_PATH)

    def test_valid_approved_record_passes(self) -> None:
        """Bản ghi APPROVED đầy đủ thông tin phải không có lỗi và không có cảnh báo."""
        errors, warnings = validate_record(make_base_record(), self.taxonomy)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_missing_required_field(self) -> None:
        """Thiếu trường bắt buộc phải báo mã lỗi MISSING_FIELD."""
        rec = make_base_record()
        del rec["intent"]
        errors, _ = validate_record(rec, self.taxonomy)
        codes = {e.code for e in errors}
        self.assertIn("MISSING_FIELD", codes)

    def test_invalid_difficulty_and_question_type(self) -> None:
        """Sai difficulty và question_type phải báo lỗi enum tương ứng."""
        rec = make_base_record(difficulty="SUPER_HARD", question_type="TRIVIA")
        errors, _ = validate_record(rec, self.taxonomy)
        codes = {e.code for e in errors}
        self.assertIn("INVALID_DIFFICULTY", codes)
        self.assertIn("INVALID_QUESTION_TYPE", codes)

    def test_invalid_position_and_topic_ids(self) -> None:
        """position_ids và topic_ids không nằm trong taxonomy phải báo lỗi."""
        rec = make_base_record(position_ids=["UNKNOWN_POS"], topic_ids=["UNKNOWN_TOPIC"])
        errors, _ = validate_record(rec, self.taxonomy)
        codes = {e.code for e in errors}
        self.assertIn("INVALID_POSITION_ID", codes)
        self.assertIn("INVALID_TOPIC_ID", codes)

    def test_field_position_mismatch(self) -> None:
        """position_ids chứa vị trí mà lĩnh vực cha không có trong field_ids phải báo lỗi."""
        rec = make_base_record(
            field_ids=["GENERAL_IT"],
            position_ids=["GENERAL_IT", "BACKEND_DEVELOPER", "DEVOPS_ENGINEER"],
        )
        errors, _ = validate_record(rec, self.taxonomy)
        mismatch_errors = [e for e in errors if e.code == "FIELD_POSITION_MISMATCH"]
        self.assertEqual(len(mismatch_errors), 2)
        messages = " ".join(e.message for e in mismatch_errors)
        self.assertIn("SOFTWARE_ENGINEERING", messages)
        self.assertIn("DEVOPS_CLOUD", messages)

    def test_short_or_empty_question_text(self) -> None:
        """Câu hỏi rỗng hoặc quá ngắn phải báo lỗi."""
        errors_empty, _ = validate_record(make_base_record(question_text="   "), self.taxonomy)
        self.assertIn("EMPTY_QUESTION_TEXT", {e.code for e in errors_empty})

        errors_short, _ = validate_record(make_base_record(question_text="OOP là gì"), self.taxonomy)
        self.assertIn("QUESTION_TOO_SHORT", {e.code for e in errors_short})

    def test_missing_rubric_and_core_concepts_by_status(self) -> None:
        """Thiếu rubric/core_concepts: DRAFT báo WARNING, APPROVED báo ERROR."""
        draft_rec = make_base_record(
            review_status="DRAFT",
            core_concepts=[],
            rubric_criteria=[],
            answer_outline="",
        )
        draft_errors, draft_warnings = validate_record(draft_rec, self.taxonomy)
        self.assertEqual(draft_errors, [])
        self.assertIn("MISSING_CORE_CONCEPTS", {w.code for w in draft_warnings})
        self.assertIn("MISSING_RUBRIC_CRITERIA", {w.code for w in draft_warnings})

        approved_rec = make_base_record(
            review_status="APPROVED",
            core_concepts=[],
            rubric_criteria=[],
            answer_outline="",
        )
        approved_errors, _ = validate_record(approved_rec, self.taxonomy)
        codes = {e.code for e in approved_errors}
        self.assertIn("MISSING_CORE_CONCEPTS", codes)
        self.assertIn("MISSING_RUBRIC_CRITERIA", codes)
        self.assertIn("MISSING_ANSWER_OUTLINE", codes)

    def test_duplicate_id_and_similar_questions_across_jsonl(self) -> None:
        """Kiểm tra phát hiện trùng question_id và cảnh báo câu hỏi gần giống nhau."""
        records = [
            make_base_record(
                question_id="GEN_OS_001",
                question_text="Trình bày sự khác nhau giữa process và thread trong hệ điều hành.",
            ),
            make_base_record(
                question_id="GEN_OS_001",  # Trùng ID
                question_text="Giải thích cơ chế hoạt động của garbage collector trong Java.",
            ),
            make_base_record(
                question_id="GEN_OS_002",  # Câu gần giống GEN_OS_001
                question_text="Trình bày sự khác nhau giữa process và thread trong hệ điều hành?",
            ),
        ]

        with tempfile.TemporaryDirectory() as tmp_dir:
            jsonl_file = Path(tmp_dir) / "sample.jsonl"
            jsonl_file.write_text(
                "\n".join(json.dumps(r, ensure_ascii=False) for r in records),
                encoding="utf-8",
            )
            report = validate_jsonl_paths([jsonl_file], similarity_threshold=0.75)

        self.assertEqual(report.total_records, 3)
        self.assertIn("DUPLICATE_QUESTION_ID", {e.code for e in report.errors})
        self.assertTrue(
            any(
                {p.question_id_a, p.question_id_b} == {"GEN_OS_001", "GEN_OS_002"}
                for p in report.similar_pairs
            )
        )

    def test_example_jsonl_file_has_no_errors(self) -> None:
        """Tệp ví dụ question.example.v1.jsonl phải vượt qua kiểm tra không có ERROR."""
        report = validate_jsonl_paths([EXAMPLE_JSONL_PATH])
        self.assertEqual(report.errors, [])
        self.assertEqual(report.total_records, 2)
        self.assertEqual(report.valid_records, 2)


if __name__ == "__main__":
    unittest.main()
