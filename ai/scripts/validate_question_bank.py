"""Script dòng lệnh (CLI) kiểm tra dữ liệu Question Bank định dạng JSONL.

Chức năng chính:
- Nhận một hoặc nhiều tệp .jsonl hoặc thư mục chứa các tệp .jsonl.
- Gọi module validator để kiểm tra schema, taxonomy, trùng ID và câu hỏi gần giống nhau.
- In báo cáo chi tiết (ERROR, WARNING, các cặp câu gần trùng) ra màn hình.
- Hỗ trợ xuất báo cáo ra tệp JSON qua tham số `--out`.
- Trả về mã thoát 0 nếu không có lỗi (ERROR), hoặc 1 nếu có lỗi.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Thêm thư mục ai/ vào sys.path để import ổn định dù chạy từ thư mục gốc hay trong ai/
AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.pipelines.question_bank.validator import (  # noqa: E402
    DEFAULT_TAXONOMY_PATH,
    ValidationReport,
    validate_jsonl_paths,
)


def build_parser() -> argparse.ArgumentParser:
    """Khởi tạo bộ phân tích tham số dòng lệnh cho script kiểm tra."""
    parser = argparse.ArgumentParser(
        description="Kiểm tra dữ liệu Question Bank JSONL theo Schema v1 và Taxonomy v1."
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="Đường dẫn tới 1 hoặc nhiều tệp .jsonl hoặc thư mục chứa .jsonl.",
    )
    parser.add_argument(
        "--taxonomy",
        type=Path,
        default=DEFAULT_TAXONOMY_PATH,
        help=f"Đường dẫn tệp taxonomy JSON (mặc định: {DEFAULT_TAXONOMY_PATH}).",
    )
    parser.add_argument(
        "--similarity-threshold",
        type=float,
        default=0.75,
        help="Ngưỡng cảnh báo câu hỏi gần giống nhau từ 0.0 đến 1.0 (mặc định: 0.75).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Tùy chọn: đường dẫn tệp JSON để lưu báo cáo kết quả.",
    )
    return parser


def print_report(report: ValidationReport) -> None:
    """In báo cáo tổng hợp lỗi, cảnh báo và các cặp câu hỏi gần giống ra terminal."""
    print("=" * 64)
    print("BÁO CÁO KIỂM TRA QUESTION BANK")
    print("=" * 64)
    print(f"Tổng số câu hỏi : {report.total_records}")
    print(f"Hợp lệ (0 ERROR): {report.valid_records}")
    print(f"Số lỗi (ERROR)  : {len(report.errors)}")
    print(f"Cảnh báo (WARN) : {len(report.warnings)}")
    print(f"Cặp gần trùng   : {len(report.similar_pairs)}")

    if report.errors:
        print("\n--- DANH SÁCH LỖI (ERROR) ---")
        for err in report.errors:
            qid_label = f"[{err.question_id}] " if err.question_id else ""
            print(f"[ERROR] {err.file}:{err.line} {qid_label}({err.code}) {err.message}")

    if report.warnings:
        print("\n--- DANH SÁCH CẢNH BÁO (WARNING) ---")
        for warn in report.warnings:
            qid_label = f"[{warn.question_id}] " if warn.question_id else ""
            print(f"[WARN]  {warn.file}:{warn.line} {qid_label}({warn.code}) {warn.message}")

    if report.similar_pairs:
        print("\n--- CẢNH BÁO CÂU HỎI GẦN GIỐNG NHAU ---")
        for pair in report.similar_pairs:
            print(
                f"[SIMILAR:{pair.match_type}] score={pair.score:.2f} | "
                f"{pair.question_id_a} ({pair.file_a}:{pair.line_a}) <-> "
                f"{pair.question_id_b} ({pair.file_b}:{pair.line_b})"
            )
            print(f"   A: {pair.text_a}")
            print(f"   B: {pair.text_b}")

    print("=" * 64)


def main(argv: list[str] | None = None) -> int:
    """Điểm chạy chính của CLI, trả về mã thoát 0 nếu đạt hoặc 1 nếu có ERROR."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        report = validate_jsonl_paths(
            paths=args.inputs,
            taxonomy_path=args.taxonomy,
            similarity_threshold=args.similarity_threshold,
        )
    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    print_report(report)

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(
            json.dumps(report.to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Đã lưu báo cáo JSON tại: {args.out}")

    return 1 if report.errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
