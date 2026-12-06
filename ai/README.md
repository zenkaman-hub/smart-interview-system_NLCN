# Smart Interview AI Service (FastAPI)

Dịch vụ AI nội bộ (Python / FastAPI) cho hệ thống **Smart Interview System**, cung cấp các pipeline: Question Bank Embedding & Duplicate Detection, Metadata Suggestion, Question Selector, CV Parsing & Personalization, Speech-to-Text (`openai/whisper-medium`, hỗ trợ `PhoWhisper-small`/`whisper-small`), Audio Analysis (Librosa + VAD + Filler words), Answer Evaluation (`DEC-007`, 3 khối tách biệt) và Report Insights.

> **Ranh giới kiến trúc (`DEC-001`, `DEC-005`, `DEC-008`):**
> - Spring Boot + MySQL (`smart_interview_db`) là **Source of Truth** duy nhất. AI Service **không** ghi trực tiếp MySQL và **không** xử lý Auth người dùng.
> - Trình duyệt không gọi trực tiếp FastAPI; mọi request đi từ Spring Boot qua header `X-Internal-Api-Key` và `X-Correlation-Id`.
> - Câu hỏi `CUSTOM` (`DEC-008`) chỉ chấm theo snapshot (`question_id = None`), tuyệt đối **không** ghi vào Question Bank hay Shared Vector Index.

---

## 1. Cài đặt & Khởi chạy nhanh

Yêu cầu: Python `3.11+` (khuyến nghị tạo virtualenv `ai/.venv`), FFmpeg (hoặc dùng bản đi kèm `imageio-ffmpeg`), và tùy chọn GPU NVIDIA hỗ trợ CUDA.

```powershell
# Từ thư mục ai/
copy .env.example .env
# Điền INTERNAL_API_KEY và LLM_API_KEY trong ai/.env (không commit .env)

# Cài dependencies
.\.venv\Scripts\pip.exe install -r requirements.txt

# Khởi chạy FastAPI dev server (Swagger UI: http://localhost:8000/docs)
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

### Khuyến nghị cấu hình GPU RTX 2050 4 GB VRAM (đo thực tế)

Khi chạy đồng thời `intfloat/multilingual-e5-base` và `vinai/PhoWhisper-small` trên RTX 2050 4 GB (`ai/experiments/resource_benchmark/vram_concurrent_report.md`):

| Cấu hình (`EMBEDDING_DEVICE` / `ASR_DEVICE`) | RAM RSS (MB) | VRAM Peak Reserved (MB) | VRAM trống (MB) | Khuyến nghị |
|---|---:|---:|---:|---|
| `cpu` / `cuda` (`ASR_USE_FP16=true`) | `3012.2` | `954.0` | `3141.5` | **Khuyến nghị mặc định khi chạy đồng thời** (an toàn tuyệt đối cho audio dài 60–300s) |
| `cuda` / `cuda` (`ASR_USE_FP16=true`) | `2081.3` | `2026.0` | `2069.5` | Phù hợp khi build index offline hoặc ít ứng dụng dùng GPU |

---

## 2. Danh sách 13 API Endpoints (`/api/v1/...`)

Mọi endpoint `/api/v1/*` đều yêu cầu header `X-Internal-Api-Key` (khi `INTERNAL_API_KEY` được cấu hình), trả về vỏ chuẩn `ApiResponse[T]` / `ErrorResponse`, gắn `X-Correlation-Id` và `PipelineMeta`.

| Method | Endpoint | Chức năng |
|---|---|---|
| `GET` | `/health` | Kiểm tra trạng thái, phiên bản và uptime (không cần API key) |
| `POST` | `/api/v1/embeddings` | Tạo vector embedding `multilingual-e5-base` chuẩn hóa L2 (`dim=768`) |
| `POST` | `/api/v1/embeddings/index/sync` | Đồng bộ/cập nhật/xóa vector câu hỏi `APPROVED` vào local vector index |
| `POST` | `/api/v1/questions/duplicates` | Tìm Top-K câu hỏi tương tự kèm cosine similarity (chỉ cảnh báo, không tự xóa) |
| `POST` | `/api/v1/questions/suggest-metadata` | Gợi ý 1 bộ 8 trường metadata chuẩn `question.schema.v1.json` (dùng cho đóng góp & `CUSTOM`) |
| `POST` | `/api/v1/questions/score-candidates` | Question Selector v1 (0 token LLM, chặn 100% câu chưa `APPROVED`, MMR + độ khó) |
| `POST` | `/api/v1/cv/parse` | Phân tích CV (PDF/DOCX trong RAM, phát hiện PDF scan, mask email/SĐT trước LLM) |
| `POST` | `/api/v1/cv/personalization` | Tạo dữ liệu cá nhân hóa có cấu trúc khớp đầu vào `QuestionSelectionRequest` |
| `POST` | `/api/v1/speech/transcribe` | Speech-to-Text (`openai/whisper-medium` mặc định, chống lặp, hỗ trợ `hint_keywords`), giữ nguyên transcript gốc |
| `POST` | `/api/v1/audio/analyze` | Trích xuất đặc trưng âm thanh khách quan (VAD, F0, RMS, WPM, từ đệm; `DEC-003`) |
| `POST` | `/api/v1/audio/process` | Pipeline gộp 1 lần upload: Preprocess + ASR + VAD + Librosa + Filler words |
| `POST` | `/api/v1/answers/evaluate` | Chấm điểm Hybrid `DEC-007` (3 khối tách biệt, chấp nhận `audio_metrics` trực tiếp từ `/audio/process`) |
| `POST` | `/api/v1/reports/insights` | Tổng hợp nhận xét & lộ trình ôn tập toàn phiên (Python giữ nguyên điểm, LLM không sửa điểm) |

---

## 3. Lệnh kiểm thử, Validate & Export cho Spring Boot

Chạy từ thư mục `ai/`:

```powershell
# Chạy toàn bộ unit, integration và E2E tests (100% mock model nặng & LLM)
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Kiểm tra dữ liệu Question Bank theo Schema v1 & Taxonomy v1
.\.venv\Scripts\python.exe scripts\validate_question_bank.py datasets\question_bank\raw\

# Export 255 câu hỏi sang JSONL, CSV (UTF-8 BOM) và Manifest SHA-256 cho Spring Boot import MySQL
.\.venv\Scripts\python.exe scripts\export_question_bank.py

# Xây dựng / cập nhật local vector index cho 255 câu
.\.venv\Scripts\python.exe scripts\build_question_embeddings.py --prune-missing

# Xuất báo cáo câu hỏi tương tự CSV & HTML
.\.venv\Scripts\python.exe scripts\export_duplicate_report.py

# Kiểm chứng kết nối LLM Gateway (FreeLLMAPI)
.\.venv\Scripts\python.exe scripts\verify_llm_gateway.py
```

Dữ liệu export cho Spring Boot nằm tại `ai/datasets/question_bank/exports/`:
- `question_bank_255.jsonl` (255 bản ghi chuẩn Schema v1, giữ nguyên `review_status = PENDING_REVIEW` theo `DEC-005`)
- `question_bank_255.csv` (UTF-8 BOM, các cột mảng mã hóa JSON array)
- `question_bank_export_manifest.json` (thống kê phân bổ 8 lĩnh vực / 27 vị trí / 58 chủ đề và checksum SHA-256)

---

## 4. Danh mục Báo cáo Thực nghiệm & Benchmark (Tuần 3–8)

| Hạng mục | Tệp báo cáo |
|---|---|
| Tổng hợp thực nghiệm Tuần 3 | `ai/experiments/WEEK3_AI_TEST_AND_BENCHMARK_REPORT.md` |
| Baseline `multilingual-e5-base` (GPU vs CPU) | `ai/experiments/embedding_benchmark/e5_base_baseline_report.md` |
| Quét trùng lặp 255 câu hỏi (CSV & HTML) | `ai/experiments/embedding_benchmark/duplicate_report_255.{csv,html}` |
| Benchmark 8 mô hình LLM (Metadata Suggestion) | `ai/experiments/evaluation_benchmark/metadata_llm_benchmark_report.md` |
| Benchmark Question Selector v1 (5 hồ sơ) | `ai/experiments/selector_benchmark/selector_benchmark_report.md` |
| Benchmark CV Parser (6 CV mẫu PDF/DOCX/Scan) | `ai/experiments/cv_benchmark/cv_benchmark_report.md` |
| Benchmark Answer Evaluation (`DEC-007`) | `ai/experiments/evaluation_benchmark/evaluation_benchmark_results.json` |
| Đo RAM/VRAM đồng thời RTX 2050 4 GB | `ai/experiments/resource_benchmark/vram_concurrent_report.md` |
