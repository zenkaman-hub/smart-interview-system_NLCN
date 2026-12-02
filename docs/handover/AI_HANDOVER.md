# AI HANDOVER — Trạng thái nhánh AI Service & IT Question Bank

> **Cập nhật lần cuối:** 2026-12-02  
> **Tài liệu kế hoạch gốc:** `docs/ai/PLAN_Smart_Interview_AI_Question_Bank.md`  
> **Báo cáo tổng hợp thực nghiệm Tuần 3:** `ai/experiments/WEEK3_AI_TEST_AND_BENCHMARK_REPORT.md`  
> **Luật chơi bắt buộc:** Đọc `docs/AGENT_PLAYBOOK.md`, `docs/ARCHITECTURE_CONTRACTS.md`, `docs/DECISION_LOG.md` trước khi làm việc. **Trình bày phương án và danh sách tệp dự kiến, chờ người dùng phê duyệt rồi mới code.**

---

## 1. Đã hoàn thành

### Tuần 1–2 — Question Bank MVP (`DONE`)
- **Schema & Taxonomy (`LOCKED`):** `ai/datasets/question_bank/schemas/{taxonomy.v1.json, question.schema.v1.json, question.example.v1.jsonl}` (8 `fields`, 27 `positions`, 58 `topics`).
- **Validator & Tests:** `ai/app/pipelines/question_bank/validator.py`, `ai/scripts/validate_question_bank.py`, `ai/tests/test_question_bank_validator.py` (9 test).
- **Dữ liệu MVP (255 câu trong `ai/datasets/question_bank/raw/`):** 10 tệp JSONL phủ đủ 8/8 lĩnh vực IT (`255/255` hợp lệ, 0 ERROR, 0 WARNING).

### Tuần 3 — Task 1: FastAPI Skeleton (`DONE`)
- Cấu hình, logging có `correlation_id`, middleware timing, xác thực nội bộ `X-Internal-Api-Key`, chuẩn hóa lỗi `ErrorResponse` và `GET /health`:
  - `ai/app/core/{config.py, logging.py, middleware.py, security.py, exceptions.py}`
  - `ai/app/schemas/common.py`, `ai/app/api/v1/endpoints/health.py`, `ai/app/api/v1/router.py`, `ai/app/main.py`
  - Unit test: `ai/tests/test_health_and_errors.py` (5 test).

### Tuần 3 — Task 2: Embedding Service & Local Vector Index (`DONE` — T3.4, T3.5, T3.6)
- **Tích hợp `intfloat/multilingual-e5-base` trên GPU RTX 2050 (`torch==2.6.0+cu124`, `sentence-transformers==6.3.0`):**
  - `ai/app/pipelines/question_bank/embedding.py`: chuẩn hóa Unicode NFC, tiền tố `query:`/`passage:`, lazy-load an toàn luồng 1 lần, chuẩn hóa L2 (`dim=768`), tự chọn `cuda`/`cpu` (`EMBEDDING_DEVICE=auto`).
  - Hiệu năng đo thực tế: `16.56 ms`/câu, `262 câu/s` (batch 32), VRAM đỉnh `1,095 MB` (nhanh gấp 4.2x CPU); báo cáo tại `ai/experiments/embedding_benchmark/e5_base_baseline_report.md`.
- **Embedding Service (`T3.5`):** `ai/app/services/embedding_service.py` — đóng gói `embed_text` (đơn lẻ) và `embed_texts` (batch), kiểm tra đầu vào/đầu ra (`NaN`/chiều) và lỗi chưa khởi tạo model.
- **Local Vector Index & Cache (`T3.6`):**
  - `ai/app/pipelines/question_bank/index_store.py`: lưu nguyên tử tại `ai/storage/embeddings/` (`vectors.npy` + `metadata.json`, đã thêm `ai/storage/` vào `.gitignore`), tra cứu `O(1)` theo `question_id`, cache theo `text_hash` (SHA-256), cập nhật/xóa, kiểm tra nhất quán và tự nạp lại trong FastAPI `lifespan`.
  - Script CLI: `ai/scripts/build_question_embeddings.py` — đã build & cache 255/255 câu (`16.01s` lần đầu → `0.02s` lần 2 tái sử dụng 100% cache).
- **API Endpoints:** `POST /api/v1/embeddings` và `POST /api/v1/embeddings/index/sync` (`ai/app/schemas/embedding.py`, `ai/app/api/v1/endpoints/embeddings.py`).
- **Unit tests:** `test_embedding_adapter.py` (7), `test_embedding_service.py` (7), `test_embedding_index.py` (6), `test_embedding_endpoints.py` (5).

### Tuần 3 — Task 3: Duplicate Detection & Báo cáo CSV/HTML (`DONE` — C.1, C.2, C.3)
- **Service:** `ai/app/services/duplicate_service.py` — tìm Top-K theo cosine similarity, phân loại 4 mức độ tương đồng, tổng hợp cặp tương tự toàn kho; chỉ cảnh báo, **không tự xóa/từ chối** (`DEC-005`).
- **API Endpoint:** `POST /api/v1/questions/duplicates` (`ai/app/schemas/duplicate.py`, `ai/app/api/v1/endpoints/duplicate.py`).
- **Báo cáo CSV/HTML:** `ai/scripts/export_duplicate_report.py` → đã xuất `ai/experiments/embedding_benchmark/duplicate_report_255.{csv,html}`.
- **Ngưỡng khuyến nghị sau hiệu chỉnh thực nghiệm:** API (`query:passage`): `0.91 / 0.86 / 0.82`; Quét nội bộ kho (`passage:passage`): `0.94 / 0.91 / 0.89`.
- **Unit test:** `ai/tests/test_duplicate_detection.py` (3 test).

### Tuần 3 — Task 4: `LLMClient` Adapter, Benchmark 8 LLM & Metadata Suggestion (`DONE` — T3.11–T3.14, T3.18–T3.19)
- **`LLMClient` dùng chung (`DEC-006`):** `ai/app/services/llm_client.py` (`openai==3.62.2`) kết nối FreeLLMAPI (`http://localhost:3001/v1`), hỗ trợ `chat()`, `chat_json()`, `chat_from_prompts()`, override `model`, retry giới hạn cho lỗi tạm thời (`timeout`, `429`, `5xx`), không retry mù quáng `400`/`401`/`404`/`422`, fallback model, log an toàn (không lộ API key).
- **Benchmark 8 mô hình LLM:** `ai/experiments/evaluation_benchmark/benchmark_metadata_llms.py` → báo cáo tại `metadata_llm_benchmark_report.md`:
  - **Model mặc định khuyến nghị:** `gpt-oss-120b` (hoặc `auto:default` trên FreeLLMAPI); **dự phòng:** `qwen3.8-27b,gemini-2.5-flash`.
  - 5 model loại trừ do không ổn định trên gateway: `gemma-4-31b-it`, `gemini-3.5/3.6/3.7/3.8-flash`.
- **Metadata Suggestion (`DEC-002`, `DEC-005`, `DEC-008`):**
  - `ai/app/schemas/metadata.py`, `ai/app/services/metadata_service.py`, `ai/app/api/v1/endpoints/metadata.py` (`POST /api/v1/questions/suggest-metadata`).
  - Đọc chỉ đọc `taxonomy.v1.json` (không nhét 58 topics/27 positions vào prompt), hỗ trợ cả mã chuẩn lẫn chuỗi tự do (`DEC-008`), prompt **Tĩnh trước – Động sau** (`temperature = 0`), validate đủ 8 trường bằng Pydantic + tối đa 1 lần gọi sửa định dạng JSON.
- **Unit tests:** `test_llm_client.py` (7 test) + `test_metadata_suggestion.py` (4 test).
- **Tổng trạng thái kiểm thử hiện tại:** **53/53 unit & integration tests PASS (100%)**.

---

## 2. Các bước kế tiếp (Tuần 4+)
- **Tuần 4 — CV Parser & Question Selector Scoring:**
  - `POST /api/v1/cv/parse` (PyMuPDF/pypdf + LLM trích xuất kỹ năng/dự án/kinh nghiệm từ CV PDF).
  - `POST /api/v1/questions/score-candidates` (tính điểm xếp hạng candidate questions dựa trên embedding similarity + độ đa dạng).
  - `POST /api/v1/questions/personalize` (sinh 1–2 câu hỏi cá nhân hóa từ CV).
- **Tuần 5–6 — Speech & Audio Analysis:**
  - `POST /api/v1/speech/transcribe` (PhoWhisper) và `POST /api/v1/audio/analyze` (Librosa — chỉ đo chỉ số trình bày theo `DEC-003`).
- **Tuần 7–8 — Answer Evaluation (3 khối theo `DEC-007`) & Report Insights:**
  - `POST /api/v1/answers/evaluate` và `POST /api/v1/reports/insights`.
- **Tích hợp Spring Boot ↔ FastAPI:** Đồng bộ các endpoint Tuần 3 (`/health`, `/api/v1/embeddings`, `/api/v1/embeddings/index/sync`, `/api/v1/questions/duplicates`, `/api/v1/questions/suggest-metadata`) với Core Backend.

---

## 3. Môi trường Python & Lệnh chạy nhanh
- Môi trường ảo: `ai/.venv/Scripts/python.exe` (Python 3.11.9 + PyTorch CUDA trên GPU RTX 2050).
- Lệnh chạy từ thư mục `ai/`:
  ```powershell
  # Chạy FastAPI dev server (Swagger UI: http://localhost:8000/docs)
  .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000

  # Chạy toàn bộ 53 unit test
  .\.venv\Scripts\python.exe -m unittest discover -s tests -v

  # Kiểm tra dữ liệu Question Bank
  .\.venv\Scripts\python.exe scripts\validate_question_bank.py datasets\question_bank\raw\

  # Xây dựng / cập nhật local vector index cho 255 câu
  .\.venv\Scripts\python.exe scripts\build_question_embeddings.py --prune-missing

  # Xuất báo cáo câu hỏi tương tự CSV & HTML
  .\.venv\Scripts\python.exe scripts\export_duplicate_report.py

  # Kiểm chứng kết nối FreeLLMAPI
  .\.venv\Scripts\python.exe scripts\verify_llm_gateway.py
  ```
