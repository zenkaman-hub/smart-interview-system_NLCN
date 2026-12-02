# Báo cáo Benchmark CV Parser & Personalization (Tuần 5 — Nhóm F)

- **Thời điểm chạy (UTC):** `2026-12-02T18:06:23.349281+00:00`
- **Bộ CV mẫu ẩn danh:** `5` tệp (3 PDF text-based + 2 DOCX có bảng) + 1 PDF scan kiểm chứng lỗi
- **Chặn PDF scan (`422 CV_SCANNED_OR_UNREADABLE`):** `PASS`
- **Tỷ lệ trích xuất đúng Pydantic Schema:** **5/5 (100.0%)**
- **Skill Recall trung bình (so với kỹ năng chuẩn):** **100.0%**
- **Độ trễ trung bình:** Extract `4.39 ms` | LLM Parse `2826.34 ms` | Personalization `3.49 ms`

---

## Bảng kết quả chi tiết từng CV mẫu ẩn danh

| Mã CV | Định dạng | Vị trí / Cấp độ | Model thực tế | Schema OK | PII Masked | Skill Recall | Extract (ms) | LLM Parse (ms) | Personalize (ms) | Topics / Gaps / Hints |
|---|---|---|---|---|---:|---:|---:|---:|---:|---|
| `CV01_JAVA_BACKEND_INTERN` | `pdf` | `BACKEND_DEVELOPER` / `INTERN` | `openai/gpt-oss-120b` | PASS | 2 | 100% | 1.39 | 4937.76 | 13.88 | 8 / 4 / 1 |
| `CV02_BACKEND_JUNIOR_FULL` | `docx` | `BACKEND_DEVELOPER` / `JUNIOR` | `openai/gpt-oss-120b` | PASS | 2 | 100% | 8.92 | 2222.69 | 0.98 | 10 / 4 / 1 |
| `CV03_FRONTEND_FRESHER` | `pdf` | `FRONTEND_DEVELOPER` / `FRESHER` | `openai/gpt-oss-120b` | PASS | 2 | 100% | 1.60 | 2233.24 | 0.89 | 4 / 5 / 1 |
| `CV04_DEVOPS_JUNIOR` | `docx` | `DEVOPS_ENGINEER` / `JUNIOR` | `openai/gpt-oss-120b` | PASS | 2 | 100% | 8.54 | 1879.31 | 1.00 | 9 / 3 / 1 |
| `CV05_ML_ENGINEER_MIDDLE` | `pdf` | `ML_ENGINEER` / `MIDDLE` | `qwen/qwen3.8-27b` | PASS | 2 | 100% | 1.52 | 2858.71 | 0.70 | 7 / 0 / 1 |
