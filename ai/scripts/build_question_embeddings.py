"""Script CLI xây dựng và đồng bộ chỉ mục vector cục bộ cho Question Bank (T3.6).

Chức năng chính:
- Đọc dữ liệu câu hỏi từ thư mục/tệp JSONL (dữ liệu phát triển hoặc bản xuất từ MySQL).
- Gọi `EmbeddingService` và `LocalEmbeddingIndex.sync_from_records()` có tận dụng cache theo `text_hash`.
- Hỗ trợ lọc chỉ câu `APPROVED` (`--approved-only`), xóa ID cũ không còn trong nguồn (`--prune-missing`),
  hoặc ép tạo lại toàn bộ vector (`--force`).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.pipelines.question_bank.index_store import (  # noqa: E402
    LocalEmbeddingIndex,
    load_jsonl_questions,
)
from app.services.embedding_service import create_embedding_service  # noqa: E402


def parse_args() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh cho script xây dựng/đồng bộ chỉ mục vector."""
    settings = get_settings()
    parser = argparse.ArgumentParser(
        description="Xây dựng và đồng bộ chỉ mục vector cục bộ cho Question Bank."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=AI_ROOT / "datasets" / "question_bank" / "raw",
        help="Đường dẫn tệp .jsonl hoặc thư mục chứa các tệp .jsonl câu hỏi.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=settings.get_embedding_cache_path(),
        help="Thư mục lưu chỉ mục vector (`vectors.npy` và `metadata.json`).",
    )
    parser.add_argument(
        "--approved-only",
        action="store_true",
        help="Chỉ đưa vào chỉ mục các câu có `review_status == APPROVED` (và xóa câu không hợp lệ).",
    )
    parser.add_argument(
        "--prune-missing",
        action="store_true",
        help="Xóa khỏi chỉ mục các question_id không còn tồn tại trong dữ liệu đầu vào.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Bỏ qua cache và tạo lại toàn bộ vector embedding.",
    )
    return parser.parse_args()


def main() -> None:
    """Thực thi quy trình đọc dữ liệu, tải cache cũ, đồng bộ vector và in báo cáo kết quả."""
    args = parse_args()
    settings = get_settings()

    records = load_jsonl_questions(args.input)
    print(f"Đã đọc {len(records)} câu hỏi từ: {args.input}")

    index = LocalEmbeddingIndex(
        storage_dir=args.output,
        model_name=settings.embedding_model,
    )
    had_cache = index.load()
    print(f"Trạng thái cache cũ: {'đã nạp (' + str(index.count) + ' câu)' if had_cache else 'chưa có'}")

    service = create_embedding_service(settings)
    t0 = time.perf_counter()
    summary = index.sync_from_records(
        records,
        service,
        approved_only=args.approved_only,
        prune_missing=args.prune_missing,
        force_reencode=args.force,
        auto_save=True,
    )
    elapsed = time.perf_counter() - t0

    print("\n=== KẾT QUẢ ĐỒNG BỘ CHỈ MỤC VECTOR ===")
    print(f"Thư mục lưu trữ     : {args.output}")
    print(f"Mô hình             : {index.model_name}")
    print(f"Tổng câu trong index: {summary.total_in_index} (dim={summary.dimension})")
    print(f"Đã tạo mới/encode   : {summary.encoded_count}")
    print(f"Tái sử dụng cache   : {summary.reused_count}")
    print(f"Cập nhật bản ghi    : {summary.updated_count}")
    print(f"Đã xóa khỏi index   : {summary.removed_count}")
    print(f"Bỏ qua chưa APPROVED: {summary.skipped_unapproved_count}")
    print(f"Thời gian xử lý     : {elapsed:.2f}s")


if __name__ == "__main__":
    main()
