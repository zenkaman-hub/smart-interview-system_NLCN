"""Script tổng hợp và xuất báo cáo CSV/HTML các cặp câu hỏi tương tự trong Question Bank (C.3).

Chức năng chính:
- Đọc chỉ mục vector `LocalEmbeddingIndex` (tự build nếu chưa có cache).
- Tổng hợp toàn bộ các cặp câu hỏi tương tự vượt ngưỡng xem xét, phân nhóm theo mức độ tương đồng.
- Xuất báo cáo CSV (`utf-8-sig` mở chuẩn tiếng Việt trên Excel) và báo cáo HTML trực quan
  có thống kê, bộ lọc mức độ, gợi ý kiểm tra phát hiện sai và cột ghi nhận nhận xét người đánh giá.
"""

from __future__ import annotations

import argparse
import csv
import html
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parents[1]
if str(AI_ROOT) not in sys.path:
    sys.path.insert(0, str(AI_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.pipelines.question_bank.index_store import (  # noqa: E402
    LocalEmbeddingIndex,
    load_jsonl_questions,
)
from app.services.duplicate_service import (  # noqa: E402
    DuplicateDetectionService,
    DuplicatePairItem,
    DuplicateThresholds,
)
from app.services.embedding_service import create_embedding_service  # noqa: E402

LEVEL_LABELS_VI: dict[str, str] = {
    "EXACT_OR_NEAR_DUPLICATE": "Trùng rất cao",
    "HIGH_SIMILARITY": "Tương đồng cao",
    "MODERATE_SIMILARITY": "Tương đồng trung bình",
    "LOW_SIMILARITY": "Thấp",
}


def export_pairs_to_csv(pairs: list[DuplicatePairItem], output_path: Path) -> Path:
    """Xuất danh sách các cặp câu hỏi tương tự ra tệp CSV chuẩn UTF-8 BOM cho Excel."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "rank",
        "similarity",
        "similarity_level",
        "question_id_a",
        "question_text_a",
        "topic_ids_a",
        "question_id_b",
        "question_text_b",
        "topic_ids_b",
        "shared_topics",
        "potential_false_positive_hint",
        "is_false_positive",
        "reviewer_notes",
    ]
    with open(output_path, "w", encoding="utf-8-sig", newline="") as f_csv:
        writer = csv.DictWriter(f_csv, fieldnames=fieldnames)
        writer.writeheader()
        for pair in pairs:
            writer.writerow(
                {
                    "rank": pair.rank,
                    "similarity": f"{pair.similarity:.4f}",
                    "similarity_level": pair.similarity_level,
                    "question_id_a": pair.question_id_a,
                    "question_text_a": pair.question_text_a,
                    "topic_ids_a": ", ".join(pair.topic_ids_a),
                    "question_id_b": pair.question_id_b,
                    "question_text_b": pair.question_text_b,
                    "topic_ids_b": ", ".join(pair.topic_ids_b),
                    "shared_topics": ", ".join(pair.shared_topics),
                    "potential_false_positive_hint": pair.potential_false_positive_hint,
                    "is_false_positive": "",
                    "reviewer_notes": pair.reviewer_notes,
                }
            )
    return output_path


def export_pairs_to_html(
    pairs: list[DuplicatePairItem],
    output_path: Path,
    *,
    total_questions: int,
    model_name: str,
    thresholds: DuplicateThresholds,
) -> Path:
    """Tạo báo cáo HTML trực quan có thống kê, lọc theo nhóm mức độ và ô nhận xét người đánh giá."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter(p.similarity_level for p in pairs)
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    rows_html: list[str] = []
    for pair in pairs:
        badge_class = pair.similarity_level.lower()
        label_vi = LEVEL_LABELS_VI.get(pair.similarity_level, pair.similarity_level)
        shared_str = ", ".join(pair.shared_topics) if pair.shared_topics else "Không chung topic"
        hint_html = (
            f'<div class="fp-hint">⚠ {html.escape(pair.potential_false_positive_hint)}</div>'
            if pair.potential_false_positive_hint
            else ""
        )
        rows_html.append(
            f"""
            <tr data-level="{html.escape(pair.similarity_level)}">
                <td class="num">{pair.rank}</td>
                <td class="num">
                    <strong>{pair.similarity:.4f}</strong><br>
                    <span class="badge {badge_class}">{html.escape(label_vi)}</span>
                </td>
                <td>
                    <div class="qid">{html.escape(pair.question_id_a)}</div>
                    <div>{html.escape(pair.question_text_a)}</div>
                    <div class="meta">Topics: {html.escape(", ".join(pair.topic_ids_a))}</div>
                </td>
                <td>
                    <div class="qid">{html.escape(pair.question_id_b)}</div>
                    <div>{html.escape(pair.question_text_b)}</div>
                    <div class="meta">Topics: {html.escape(", ".join(pair.topic_ids_b))}</div>
                </td>
                <td>
                    <div class="meta">Chung: {html.escape(shared_str)}</div>
                    {hint_html}
                </td>
                <td>
                    <label class="chk"><input type="checkbox" class="fp-chk"> Phát hiện sai</label>
                    <textarea class="note-input" rows="2" placeholder="Nhận xét người đánh giá...">{html.escape(pair.reviewer_notes)}</textarea>
                </td>
            </tr>
            """
        )

    table_body = (
        "\n".join(rows_html)
        if rows_html
        else '<tr><td colspan="6" style="text-align:center;padding:24px;">Không có cặp câu hỏi nào vượt ngưỡng lọc hiện tại.</td></tr>'
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Báo cáo Câu hỏi Tương tự — Smart Interview AI</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 24px; background: #f8fafc; color: #0f172a; }}
  h1 {{ margin: 0 0 6px 0; font-size: 22px; }}
  .subtitle {{ color: #475569; margin-bottom: 18px; font-size: 13px; }}
  .notice {{ background: #eff6ff; border-left: 4px solid #2563eb; padding: 10px 14px; border-radius: 6px; margin-bottom: 18px; font-size: 13px; }}
  .cards {{ display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 18px; }}
  .card {{ background: #fff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px 16px; min-width: 165px; }}
  .card .label {{ font-size: 12px; color: #64748b; }}
  .card .val {{ font-size: 22px; font-weight: 700; margin-top: 4px; }}
  .controls {{ display: flex; gap: 10px; align-items: center; margin-bottom: 14px; flex-wrap: wrap; }}
  select, button {{ padding: 7px 12px; border-radius: 6px; border: 1px solid #cbd5e1; background: #fff; font-size: 13px; cursor: pointer; }}
  button.primary {{ background: #0f172a; color: #fff; border-color: #0f172a; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 2px rgba(0,0,0,0.05); }}
  th, td {{ border-bottom: 1px solid #e2e8f0; padding: 10px 12px; text-align: left; vertical-align: top; font-size: 13px; }}
  th {{ background: #f1f5f9; font-weight: 600; color: #334155; }}
  td.num {{ text-align: center; white-space: nowrap; }}
  .qid {{ font-weight: 700; color: #1d4ed8; margin-bottom: 4px; font-size: 12px; }}
  .meta {{ color: #64748b; font-size: 11px; margin-top: 4px; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; margin-top: 4px; }}
  .badge.exact_or_near_duplicate {{ background: #fee2e2; color: #b91c1c; }}
  .badge.high_similarity {{ background: #fef3c7; color: #b45309; }}
  .badge.moderate_similarity {{ background: #e0f2fe; color: #0369a1; }}
  .badge.low_similarity {{ background: #f1f5f9; color: #475569; }}
  .fp-hint {{ margin-top: 6px; font-size: 11px; color: #b45309; background: #fffbeb; padding: 4px 6px; border-radius: 4px; }}
  .chk {{ display: block; font-size: 12px; margin-bottom: 4px; }}
  .note-input {{ width: 100%; min-width: 170px; box-sizing: border-box; font-family: inherit; font-size: 12px; padding: 5px; border: 1px solid #cbd5e1; border-radius: 4px; }}
</style>
</head>
<body>
  <h1>Báo cáo Đánh giá Câu hỏi Tương tự (Duplicate Detection — C.3)</h1>
  <div class="subtitle">
    Mô hình: <strong>{html.escape(model_name)}</strong> | Tổng số câu trong chỉ mục: <strong>{total_questions}</strong> |
    Ngưỡng: Trùng rất cao &ge; {thresholds.exact_threshold:.2f}, Cao &ge; {thresholds.warning_threshold:.2f}, Trung bình &ge; {thresholds.moderate_threshold:.2f} |
    Xuất lúc: {generated_at}
  </div>
  <div class="notice">
    <strong>Nguyên tắc (DEC-005):</strong> Điểm cosine similarity chỉ là <strong>cảnh báo</strong> hỗ trợ người quản trị kiểm tra và hiệu chỉnh ngưỡng, tuyệt đối không tự động xóa hoặc từ chối câu hỏi.
  </div>
  <div class="cards">
    <div class="card"><div class="label">Tổng cặp trong báo cáo</div><div class="val">{len(pairs)}</div></div>
    <div class="card"><div class="label">Trùng rất cao (&ge; {thresholds.exact_threshold:.2f})</div><div class="val" style="color:#b91c1c">{counts.get("EXACT_OR_NEAR_DUPLICATE", 0)}</div></div>
    <div class="card"><div class="label">Tương đồng cao (&ge; {thresholds.warning_threshold:.2f})</div><div class="val" style="color:#b45309">{counts.get("HIGH_SIMILARITY", 0)}</div></div>
    <div class="card"><div class="label">Tương đồng trung bình (&ge; {thresholds.moderate_threshold:.2f})</div><div class="val" style="color:#0369a1">{counts.get("MODERATE_SIMILARITY", 0)}</div></div>
  </div>
  <div class="controls">
    <label for="levelFilter"><strong>Lọc theo mức độ:</strong></label>
    <select id="levelFilter" onchange="filterRows()">
      <option value="ALL">Tất cả ({len(pairs)})</option>
      <option value="EXACT_OR_NEAR_DUPLICATE">Trùng rất cao ({counts.get("EXACT_OR_NEAR_DUPLICATE", 0)})</option>
      <option value="HIGH_SIMILARITY">Tương đồng cao ({counts.get("HIGH_SIMILARITY", 0)})</option>
      <option value="MODERATE_SIMILARITY">Tương đồng trung bình ({counts.get("MODERATE_SIMILARITY", 0)})</option>
    </select>
    <button class="primary" onclick="exportReviewedCsv()">Tải CSV kèm nhận xét đánh giá</button>
  </div>
  <table id="reportTable">
    <thead>
      <tr>
        <th>#</th>
        <th>Cosine / Nhóm</th>
        <th>Câu hỏi A</th>
        <th>Câu hỏi B</th>
        <th>Phân tích nhanh</th>
        <th>Đánh giá thủ công</th>
      </tr>
    </thead>
    <tbody>
      {table_body}
    </tbody>
  </table>
<script>
function filterRows() {{
  const level = document.getElementById('levelFilter').value;
  document.querySelectorAll('#reportTable tbody tr').forEach(tr => {{
    tr.style.display = (level === 'ALL' || tr.dataset.level === level) ? '' : 'none';
  }});
}}
function exportReviewedCsv() {{
  const headers = ['rank','similarity_and_level','question_a','question_b','is_false_positive','reviewer_notes'];
  const lines = [headers.join(',')];
  document.querySelectorAll('#reportTable tbody tr').forEach(tr => {{
    const tds = tr.querySelectorAll('td');
    if (tds.length < 6) return;
    const vals = [
      tds[0].innerText.trim(),
      tds[1].innerText.replace(/\\s+/g, ' ').trim(),
      tds[2].innerText.replace(/\\s+/g, ' ').trim(),
      tds[3].innerText.replace(/\\s+/g, ' ').trim(),
      tr.querySelector('.fp-chk')?.checked ? 'YES' : 'NO',
      (tr.querySelector('.note-input')?.value || '').trim()
    ].map(v => '"' + v.replace(/"/g, '""') + '"');
    lines.push(vals.join(','));
  }});
  const blob = new Blob(['\\ufeff' + lines.join('\\n')], {{ type: 'text/csv;charset=utf-8;' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'duplicate_report_reviewed.csv';
  a.click();
}}
</script>
</body>
</html>
"""
    output_path.write_text(html_doc, encoding="utf-8")
    return output_path


def parse_args() -> argparse.Namespace:
    """Phân tích tham số dòng lệnh cho script xuất báo cáo trùng lặp CSV/HTML."""
    settings = get_settings()
    default_out_dir = AI_ROOT / "experiments" / "embedding_benchmark"
    parser = argparse.ArgumentParser(
        description="Tổng hợp và xuất báo cáo CSV/HTML các cặp câu hỏi tương tự trong Question Bank."
    )
    parser.add_argument(
        "--index-dir",
        type=Path,
        default=settings.get_embedding_cache_path(),
        help="Thư mục chỉ mục vector cục bộ (`vectors.npy` + `metadata.json`).",
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=AI_ROOT / "datasets" / "question_bank" / "raw",
        help="Nguồn JSONL dự phòng để tự build chỉ mục nếu chưa có cache.",
    )
    parser.add_argument(
        "--csv-out",
        type=Path,
        default=default_out_dir / "duplicate_report_255.csv",
        help="Đường dẫn tệp CSV đầu ra.",
    )
    parser.add_argument(
        "--html-out",
        type=Path,
        default=default_out_dir / "duplicate_report_255.html",
        help="Đường dẫn tệp HTML đầu ra.",
    )
    parser.add_argument("--exact", type=float, default=0.93, help="Ngưỡng nhóm Trùng rất cao (passage-passage).")
    parser.add_argument("--warning", type=float, default=0.90, help="Ngưỡng nhóm Tương đồng cao.")
    parser.add_argument("--moderate", type=float, default=0.87, help="Ngưỡng nhóm Tương đồng trung bình (ngưỡng lọc báo cáo).")
    parser.add_argument("--max-pairs", type=int, default=100, help="Số cặp câu hỏi tối đa đưa vào báo cáo.")
    return parser.parse_args()


def main() -> None:
    """Thực thi tổng hợp cặp câu hỏi tương tự và xuất 2 tệp báo cáo CSV & HTML."""
    args = parse_args()
    settings = get_settings()

    index = LocalEmbeddingIndex(storage_dir=args.index_dir, model_name=settings.embedding_model)
    loaded = index.load()
    if not loaded or index.count == 0:
        print("Chưa có chỉ mục vector cục bộ, đang tự động xây dựng từ nguồn JSONL...")
        records = load_jsonl_questions(args.input)
        service = create_embedding_service(settings)
        index.sync_from_records(records, service, auto_save=True)

    thresholds = DuplicateThresholds(
        exact_threshold=args.exact,
        warning_threshold=args.warning,
        moderate_threshold=args.moderate,
    )
    dup_service = DuplicateDetectionService(thresholds=thresholds)
    pairs = dup_service.find_duplicate_pairs_in_index(
        index,
        min_similarity=args.moderate,
        max_pairs=args.max_pairs,
        thresholds=thresholds,
    )

    csv_path = export_pairs_to_csv(pairs, args.csv_out)
    html_path = export_pairs_to_html(
        pairs,
        args.html_out,
        total_questions=index.count,
        model_name=index.model_name,
        thresholds=thresholds,
    )

    counts = Counter(p.similarity_level for p in pairs)
    print("\n=== BÁO CÁO PHÁT HIỆN CÂU HỎI TƯƠNG TỰ (C.3) ===")
    print(f"Tổng câu hỏi trong index    : {index.count}")
    print(f"Tổng cặp đưa vào báo cáo    : {len(pairs)} (ngưỡng >= {args.moderate:.2f})")
    print(f"  - EXACT_OR_NEAR_DUPLICATE : {counts.get('EXACT_OR_NEAR_DUPLICATE', 0)}")
    print(f"  - HIGH_SIMILARITY         : {counts.get('HIGH_SIMILARITY', 0)}")
    print(f"  - MODERATE_SIMILARITY     : {counts.get('MODERATE_SIMILARITY', 0)}")
    print(f"Đã xuất CSV                 : {csv_path}")
    print(f"Đã xuất HTML                : {html_path}")


if __name__ == "__main__":
    main()
