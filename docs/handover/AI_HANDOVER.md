# AI HANDOVER — Trạng thái nhánh AI Service & IT Question Bank

> **Cập nhật lần cuối:** 2026-12-06 (Hoàn tất Tuần 8 — Integration, Regression & Handover)  
> **Tài liệu kế hoạch gốc:** `docs/ai/PLAN_Smart_Interview_AI_Question_Bank.md`  
> **Hướng dẫn chạy & tích hợp nhanh:** `ai/README.md`  
> **Luật chơi bắt buộc:** Đọc `docs/AGENT_PLAYBOOK.md`, `docs/ARCHITECTURE_CONTRACTS.md`, `docs/DECISION_LOG.md` trước khi làm việc. **Trình bày phương án và danh sách tệp dự kiến, chờ người dùng phê duyệt rồi mới code.**

---

## 1. Tổng trạng thái hoàn thành (Tuần 1–8: `DONE` — Sẵn sàng bàn giao Spring Boot)

### Tuần 1–2 — Question Bank MVP (`DONE`)
- **Schema & Taxonomy (`LOCKED`):** `ai/datasets/question_bank/schemas/{taxonomy.v1.json, question.schema.v1.json, question.example.v1.jsonl}` (8 `fields`, 27 `positions`, 58 `topics`).
- **Validator & Dữ liệu MVP:** `255/255` câu hỏi trong `ai/datasets/question_bank/raw/` hợp lệ (`0 ERROR`, `0 WARNING`), phủ đủ 8/8 lĩnh vực, 27/27 vị trí, 58/58 chủ đề.

### Tuần 3 — FastAPI Skeleton, Embedding, Duplicate Detection, `LLMClient` & Metadata Suggestion (`DONE`)
- **Skeleton & Security:** `ai/app/core/{config,logging,middleware,security,exceptions}.py`, `ai/app/schemas/common.py`, `GET /health`.
- **Embedding & Local Vector Index:** `intfloat/multilingual-e5-base` (`dim=768`, L2-normalized), cache nguyên tử tại `ai/storage/embeddings/`, API `POST /api/v1/embeddings` và `POST /api/v1/embeddings/index/sync`.
- **Duplicate Detection (`DEC-005`):** `POST /api/v1/questions/duplicates` (chỉ cảnh báo, không tự xóa), báo cáo `duplicate_report_255.{csv,html}`.
- **`LLMClient` Adapter (`DEC-006`) & Metadata Suggestion (`DEC-005`, `DEC-008`):** `POST /api/v1/questions/suggest-metadata` trả **1 bộ 8 trường metadata chuẩn** đã validate Pydantic.

### Tuần 4 — Question Selector v1 (`DONE`)
- **Core Pipeline & API:** `POST /api/v1/questions/score-candidates` (`0 token LLM`), Hard Filter `review_status == "APPROVED"`, chấm 4 thành phần + MMR, sắp xếp `EASY -> MEDIUM -> HARD`, phát đủ 4 nhóm `warnings`.

### Tuần 5 — CV Parsing & Personalization Data (`DONE`)
- **Core Pipeline & API:** `ai/app/pipelines/cv_parser/{extractor,parser,normalizer,personalizer}.py`, `ai/app/services/cv_service.py`, `POST /api/v1/cv/parse` & `POST /api/v1/cv/personalization`.
- Đọc PDF/DOCX 100% trong RAM, phát hiện PDF scan (`422 CV_SCANNED_OR_UNREADABLE`), mask email/SĐT trước khi gọi LLM, đầu ra cá nhân hóa khớp trực tiếp `QuestionSelectionRequest`.

### Tuần 6 — Speech-to-Text (`openai/whisper-medium`) & Audio Analysis (`DONE`)
- **Core Pipeline & API:** `ai/app/pipelines/asr/`, `ai/app/pipelines/audio_analysis/{preprocessor,vad,features,filler_words}.py`, `ai/app/services/audio_service.py`.
- 3 endpoint chuẩn: `POST /api/v1/speech/transcribe`, `POST /api/v1/audio/analyze`, `POST /api/v1/audio/process` (1 lần upload). Nhận diện định dạng bằng magic bytes (WebM/WAV/MP3/M4A), cắt khoảng lặng bằng VAD chống hallucination, tự xóa thư mục tạm sau FFmpeg, tuân thủ `DEC-003` (không `personality_label`). Mặc định dùng `openai/whisper-medium` (`fp16=True`, VRAM peak `2366 MB`, khớp 4/4 thuật ngữ IT trên RTX 2050 4 GB khi đặt `EMBEDDING_DEVICE=cpu`; xem `ai/experiments/asr_benchmark/asr_it_terms_benchmark_report.md`).

### Tuần 7 — Answer Evaluation (`DEC-007`) & Report Insights (`DONE`)
- **Core Pipeline:** `ai/app/pipelines/answer_evaluation/{precheck,rubrics,semantic_check,evaluator,aggregator}.py`, `ai/app/pipelines/report_insights/generator.py`, `ai/app/services/evaluation_service.py`, `ai/app/schemas/evaluation.py`.
- Luồng Hybrid 5 bước (`Pre-check Gate` -> `Semantic Check` -> `Rubric technical-v1/behavioral-v1/follow_up-v1` -> `LLM temperature=0 ASR-tolerant 0–4` -> `Python Aggregator 0–100`), trả **3 khối tách biệt** (`content_evaluation`, `delivery_metrics`, `communication_feedback`), hỗ trợ cả `STANDARD` và `CUSTOM` (`question_id = None`, `DEC-008`).

### Tuần 8 — Integration, Regression, Resource Benchmark & Handover (`DONE`)
- **Khớp nối đủ 13 API Endpoints:** Thêm `ai/app/api/v1/endpoints/evaluation.py` (`POST /api/v1/answers/evaluate`, `POST /api/v1/reports/insights`) vào `ai/app/api/v1/router.py`; đồng bộ `AudioMetricsInput` chấp nhận trực tiếp cả dạng phẳng lẫn cấu trúc đầu ra từ `/api/v1/audio/{analyze,process}`.
- **Kiểm thử End-to-End & Regression:** Bổ sung `ai/tests/test_evaluation_endpoints.py` và `ai/tests/test_e2e_flows.py` kiểm chứng trọn 2 luồng `STANDARD` & `CUSTOM (DEC-008)`, bảo mật log (không lộ key/PII/transcript) và dọn tệp tạm. **Toàn bộ `115/115` tests PASS (100%).**
- **Đo RAM/VRAM thực tế trên RTX 2050 4 GB (`ai/experiments/resource_benchmark/vram_concurrent_report.md`):**
  - `EMBEDDING_DEVICE=cpu` + `ASR_DEVICE=cuda` (`fp16=True`): VRAM peak reserved **`954.0 MB`** (còn trống `3141.5 MB`), RAM RSS `3012.2 MB`, Emb warm 3 câu `72.5 ms` → **Khuyến nghị mặc định an toàn**.
  - `EMBEDDING_DEVICE=cuda` + `ASR_DEVICE=cuda` (`fp16=True`): VRAM peak reserved **`2026.0 MB`** (còn trống `2069.5 MB`), RAM RSS `2081.3 MB`, Emb warm 3 câu `15.9 ms`.
- **Export 255 câu hỏi cho Spring Boot (`ai/scripts/export_question_bank.py`):** Đã xuất sẵn tại `ai/datasets/question_bank/exports/`:
  - `question_bank_255.jsonl`, `question_bank_255.csv` (UTF-8 BOM), `question_bank_export_manifest.json` (`255/255` hợp lệ, `0 ERROR`, `0 WARNING`, giữ nguyên `PENDING_REVIEW` theo `DEC-005`).
- **Tài liệu bàn giao:** Đã hoàn thiện `ai/README.md` và cập nhật `ai/.env.example` (không chứa secret thật).

---

## 2. Checklist tích hợp cho Backend Agent (Spring Boot)

1. **Import Question Bank vào MySQL:** Dùng `ai/datasets/question_bank/exports/question_bank_255.jsonl` (hoặc `.csv`) kèm đối chiếu SHA-256 trong `question_bank_export_manifest.json`. Sau khi duyệt `APPROVED`, gọi `POST /api/v1/embeddings/index/sync`.
2. **Header bắt buộc mọi cuộc gọi `/api/v1/*`:** Truyền `X-Internal-Api-Key` (khớp `INTERNAL_API_KEY` trong `ai/.env`) và `X-Correlation-Id` để nối log xuyên suốt Spring Boot ↔ FastAPI.
3. **Luồng `STANDARD`:** `cv/parse` → `cv/personalization` → `questions/score-candidates` → `audio/process` → `answers/evaluate` (truyền thẳng object `data` của `/audio/process` vào `audio_metrics`) → `reports/insights`.
4. **Luồng `CUSTOM` (`DEC-008`):** `questions/suggest-metadata` → lưu snapshot vào `session_questions` (`question_id = NULL`) → `audio/process` → `answers/evaluate` (`session_mode = "CUSTOM"`, `question_id = null`) → `reports/insights`. Không đồng bộ câu `CUSTOM` sang `/embeddings/index/sync`.
5. **Đồng bộ `database/init.sql`:** Thống nhất 4 điểm trong Mục 3 của `docs/ARCHITECTURE_CONTRACTS.md` trước khi triển khai các bảng `questions`, `evaluations`, đóng góp/kiểm duyệt và `session_questions`.

---

## 3. Lệnh kiểm chứng nhanh môi trường Python

Chạy từ thư mục `ai/`:
```powershell
# Chạy FastAPI dev server (Swagger UI: http://localhost:8000/docs)
.\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

# Chạy toàn bộ 115 unit, integration và E2E tests
.\.venv\Scripts\python.exe -m unittest discover -s tests -v

# Validate & Export 255 câu hỏi cho Spring Boot
.\.venv\Scripts\python.exe scripts\validate_question_bank.py datasets\question_bank\raw\
.\.venv\Scripts\python.exe scripts\export_question_bank.py

# Build local vector index & kiểm chứng LLM Gateway
.\.venv\Scripts\python.exe scripts\build_question_embeddings.py --prune-missing
.\.venv\Scripts\python.exe scripts\verify_llm_gateway.py
```
