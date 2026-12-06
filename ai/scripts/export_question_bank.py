"""Script CLI export toàn bộ 255 câu hỏi Question Bank ra JSONL, CSV và Manifest cho Spring Boot (Tuần 8).

Chức năng chính:
- Đọc toàn bộ tệp `.jsonl` trong `ai/datasets/question_bank/raw/` (hoặc thư mục chỉ định).
- Bắt buộc chạy `validate_jsonl_paths()` trước khi xuất; dừng ngay (exit code 1) nếu có bất kỳ ERROR nào.
- Sắp xếp bản ghi theo `id` (tất định), giữ nguyên 100% `review_status` gốc (`DEC-005`, không tự duyệt).
- Xuất 3 tệp tại `ai/datasets/question_bank/exports/`:
  1. `question_bank_255.jsonl`: 1 tệp JSONL gộp chuẩn Question Schema v1.
  2. `question_bank_255.csv`: UTF-8 BOM (`utf-8-sig`) tương thích Excel và MySQL import, các mảng JSON-encoded.
  3. `question_bank_export_manifest.json`: thống kê theo field/position/topic/difficulty/status và SHA-256 checksum.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.pipelines.question_bank.validator import (  # noqa: E402
    DEFAULT_TAXONOMY_PATH,
    validate_jsonl_paths,
)

DEFAULT_RAW_DIR = AI_ROOT / "datasets" / "question_bank" / "raw"
DEFAULT_EXPORTS_DIR = AI_ROOT / "datasets" / "question_bank" / "exports"

CSV_COLUMNS = [
    "id",
    "schema_version",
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
    "review_notes",
]

LIST_COLUMNS = {
    "field_ids",
    "position_ids",
    "topic_ids",
    "applicable_levels",
    "core_concepts",
    "expected_keywords",
    "rubric_criteria",
    "follow_up_questions",
}


def _sha256_file(path: Path) -> str:
    """Tính mã băm SHA-256 của tệp xuất để Spring Boot kiểm tra toàn vẹn khi import."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_question_records(raw_dir: Path) -> list[dict[str, Any]]:
    """Đọc toàn bộ bản ghi từ các tệp `.jsonl` trong `raw_dir` và sắp xếp theo `id`."""
    records: list[dict[str, Any]] = []
    for path in sorted(raw_dir.glob("*.jsonl")):
        with path.open("r", encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if stripped:
                    records.append(json.loads(stripped))
    records.sort(key=lambda item: str(item.get("id", "")))
    return records


def export_question_bank(
    raw_dir: Path = DEFAULT_RAW_DIR,
    exports_dir: Path = DEFAULT_EXPORTS_DIR,
    taxonomy_path: Path = DEFAULT_TAXONOMY_PATH,
    prefix: str = "question_bank_255",
) -> dict[str, Any]:
    """Validate và xuất bộ câu hỏi sang JSONL, CSV và Manifest JSON."""
    report = validate_jsonl_paths([raw_dir], taxonomy_path=taxonomy_path)
    if report.errors:
        raise ValueError(
            f"Question Bank có {len(report.errors)} lỗi (ERROR); hủy export để bảo vệ dữ liệu MySQL."
        )

    records = load_question_records(raw_dir)
    exports_dir.mkdir(parents=True, exist_ok=True)

    jsonl_path = exports_dir / f"{prefix}.jsonl"
    csv_path = exports_dir / f"{prefix}.csv"
    manifest_path = exports_dir / "question_bank_export_manifest.json"

    # 1. Xuất JSONL gộp
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as fh:
        for rec in records:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # 2. Xuất CSV (UTF-8 BOM để mở trực tiếp trên Excel & import vào MySQL)
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for rec in records:
            row: dict[str, Any] = {}
            for col in CSV_COLUMNS:
                val = rec.get(col)
                if col in LIST_COLUMNS:
                    row[col] = json.dumps(val if isinstance(val, list) else [], ensure_ascii=False)
                elif val is None:
                    row[col] = ""
                else:
                    row[col] = str(val)
            writer.writerow(row)

    # 3. Xuất Manifest tổng hợp
    by_status = Counter(str(r.get("review_status", "")) for r in records)
    by_difficulty = Counter(str(r.get("difficulty", "")) for r in records)
    by_type = Counter(str(r.get("question_type", "")) for r in records)
    by_field: Counter[str] = Counter()
    by_position: Counter[str] = Counter()
    by_topic: Counter[str] = Counter()
    for r in records:
        for f in r.get("field_ids", []):
            by_field[str(f)] += 1
        for p in r.get("position_ids", []):
            by_position[str(p)] += 1
        for t in r.get("topic_ids", []):
            by_topic[str(t)] += 1

    manifest = {
        "exported_at_utc": datetime.now(timezone.utc).isoformat(),
        "schema_version": "1.0.0",
        "taxonomy_version": "1.0.0",
        "total_questions": len(records),
        "validation": {
            "valid_records": report.valid_records,
            "error_count": len(report.errors),
            "warning_count": len(report.warnings),
        },
        "files": {
            "jsonl": {
                "filename": jsonl_path.name,
                "size_bytes": jsonl_path.stat().st_size,
                "sha256": _sha256_file(jsonl_path),
            },
            "csv": {
                "filename": csv_path.name,
                "size_bytes": csv_path.stat().st_size,
                "sha256": _sha256_file(csv_path),
            },
        },
        "distribution": {
            "by_review_status": dict(sorted(by_status.items())),
            "by_difficulty": dict(sorted(by_difficulty.items())),
            "by_question_type": dict(sorted(by_type.items())),
            "by_field": dict(sorted(by_field.items())),
            "unique_positions_covered": len(by_position),
            "unique_topics_covered": len(by_topic),
        },
        "spring_boot_import_notes": [
            "Tất cả bản ghi giữ nguyên review_status gốc (PENDING_REVIEW) theo DEC-005.",
            "Các cột mảng trong CSV (field_ids, position_ids, topic_ids, applicable_levels, core_concepts, expected_keywords, rubric_criteria, follow_up_questions) được mã hóa dạng JSON array.",
            "Sau khi Reviewer duyệt APPROVED trong MySQL, Spring Boot gọi POST /api/v1/embeddings/index/sync để đồng bộ vector index.",
        ],
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Question Bank JSONL/CSV sẵn sàng import MySQL.")
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--exports-dir", type=Path, default=DEFAULT_EXPORTS_DIR)
    parser.add_argument("--prefix", default="question_bank_255")
    args = parser.parse_args()

    manifest = export_question_bank(
        raw_dir=args.raw_dir,
        exports_dir=args.exports_dir,
        prefix=args.prefix,
    )
    print(
        f"Export thành công {manifest['total_questions']} câu hỏi "
        f"(0 ERROR, {manifest['validation']['warning_count']} WARNING) -> {args.exports_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
