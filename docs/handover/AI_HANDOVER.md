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

### Tuần 4 — Question Selector v1 (`DONE` — T4.1–T4.15)
- **Core Pipeline & API:** `ai/app/pipelines/question_selector/{filters.py, scoring.py, selector.py}`, `ai/app/services/selector_service.py`, `ai/app/schemas/selector.py`, `ai/app/api/v1/endpoints/selector.py` (`POST /api/v1/questions/score-candidates`).
- **Logic chuẩn (`0 token LLM`):** Hard Filter (`APPROVED` theo `DEC-005` + loại trùng `history`), chấm 4 thành phần (`0.35*Relevance + 0.25*Novelty + 0.20*Diversity + 0.20*DifficultyFit`), Sequential Greedy/MMR theo `topic_distribution`, sắp xếp `difficulty` (`EASY -> MEDIUM -> HARD`) → `cognitive_level` (`REMEMBER -> CREATE`), phát đủ 4 nhóm `warnings`.
- **Tests & Benchmark:** `test_question_selector.py` (9 test) + `test_selector_endpoints.py` (4 test) → **tổng 66/66 unit & integration tests PASS (100%) trong `~0.49s`**. Benchmark 5 hồ sơ giả lập trên 255 câu tại `ai/experiments/selector_benchmark/` (`~38–41 ms` sau warmup, `Topic Coverage = 1.0`, `Repetition Rate = 0.0`).

---

## 2. Nhiệm vụ bàn giao tiếp theo — Tuần 5: CV Parsing & Personalization Data

> **Vai trò gợi ý:** AI Agent D — CV & Evaluation (và AI Agent E cho API/Integration)  
> **Định hướng đã chốt:** Tuần 5 tập trung **100% vào tạo dữ liệu cá nhân hóa có cấu trúc** (`POST /api/v1/cv/parse` & `POST /api/v1/cv/personalization`) để nuôi **Question Selector** chọn câu từ Question Bank `APPROVED`; **không** để LLM tự sinh câu hỏi mới hay ghi vào Question Bank trong Tuần 5.

### 2.1. Chia 2 Chặng triển khai

#### Chặng 1 — CV Extraction, Parsing & Normalization (Nhóm A, B, C + Unit Test)
1. **Nhóm A — CV Upload & Text Extraction (`ai/app/pipelines/cv_parser/extractor.py`):**
   - Hỗ trợ đọc **PDF** (`pypdf` / `PyMuPDF`) và **DOCX** (`python-docx`); validate định dạng, dung lượng tối đa (VD 5–10 MB), file hỏng.
   - **Phát hiện PDF scan / ảnh:** nếu trích ra rỗng hoặc < 50 ký tự có nghĩa → ném `AppException(422, error_code="CV_SCANNED_OR_UNREADABLE")` báo cần file text-based/OCR, không đẩy chuỗi rỗng lên LLM.
   - Chuẩn hóa Unicode NFC, gọn khoảng trắng; **trích xuất email/SĐT bằng Regex cục bộ và mask PII trước khi gửi text CV lên FreeLLMAPI**.
2. **Nhóm B — CV Information Extraction (`ai/app/pipelines/cv_parser/parser.py`, `ai/app/schemas/cv.py`):**
   - Gọi LLM qua `LLMClient` Adapter (`temperature = 0`, `max_tokens` hợp lý, prompt **Tĩnh trước – Động sau**, bọc nội dung CV trong `<cv_content>...</cv_content>` chống prompt injection).
   - Trích xuất theo Pydantic Schema: `contact`, `education`, `skills`, `programming_languages_and_tech`, `work_experience`, `projects` (tên, vai trò, công nghệ, công việc, thành tựu), `total_experience_months` (nullable).
   - **Không suy diễn thông tin ngoài CV**; phân biệt rõ thông tin trích xuất vs không xác định (`null`); tối đa 1 lần repair nếu JSON sai định dạng.
3. **Nhóm C — Normalization & Skill Mapping (`ai/app/pipelines/cv_parser/normalizer.py`):**
   - Chuẩn hóa tên kỹ năng/công nghệ (VD `ReactJS` → `React`, `SpringBoot` → `Spring Boot`, `Postgres` → `PostgreSQL`), gom nhóm theo lĩnh vực (`Backend`, `Frontend`, `Database`, `DevOps`, `AI/Data`...).
   - Phân biệt rõ **kỹ năng nêu trực tiếp (`explicit_skills`)** và **kỹ năng trong ngữ cảnh dự án (`project_skills`)**; ánh xạ sang `topic_ids` trong `taxonomy.v1.json` (chỉ đọc).

#### Chặng 2 — Personalization Data, API & Testing/Benchmark (Nhóm D, E, F)
4. **Nhóm D — Personalization Data (`ai/app/pipelines/cv_parser/personalizer.py`, `ai/app/services/cv_service.py`):**
   - Đầu vào: `parsed_cv` + `position_id` + `target_level` (tùy chọn) + `jd_text` (tùy chọn) + `taxonomy.v1.json` cục bộ (**không** truyền cả kho 255 câu hỏi).
   - Trả dữ liệu cá nhân hóa có cấu trúc khớp đầu vào của `QuestionSelectionRequest`: `cv_skills`, `cv_summary`, `focus_keywords`, `matched_topics`, `suggested_topic_distribution`, `skill_gaps` / `topics_to_verify`, `project_probe_hints`.
5. **Nhóm E — API Endpoints (`ai/app/api/v1/endpoints/cv.py`):**
   - `POST /api/v1/cv/parse` (nhận `UploadFile` PDF/DOCX → `ApiResponse[CvParseResponseData]` kèm `PipelineMeta`).
   - `POST /api/v1/cv/personalization` (nhận JSON `parsed_cv` + `position_id` + `jd_text` → `ApiResponse[CvPersonalizationResponseData]` kèm `PipelineMeta`).
   - Gắn vào `api_v1_router` (kế thừa `verify_internal_api_key`).
6. **Nhóm F — Tests & Benchmark:**
   - Unit + Integration tests (`test_cv_parser.py`, `test_cv_endpoints.py` — mock `LLMClient`, test PDF/DOCX/PDF scan/file lỗi/PII masking/anti-hallucination).
   - Bộ CV giả lập ẩn danh để đo độ trễ và tỷ lệ trích xuất đúng schema.

### 2.2. Các bước kế tiếp sau Tuần 5
- **Tuần 6 — Speech & Audio Analysis:** `POST /api/v1/speech/transcribe` (PhoWhisper-small) và `POST /api/v1/audio/analyze` (Librosa — theo `DEC-003`). *(Lưu ý GPU RTX 2050 4 GB VRAM: khi chạy chung với `e5-base`, cân nhắc để `e5-base` chạy CPU).*
- **Tuần 7–8 — Answer Evaluation (`DEC-007`: 3 khối + `technical-v1` / `behavioral-v1` / `follow_up-v1`) & Report Insights:** `POST /api/v1/answers/evaluate` và `POST /api/v1/reports/insights`.
- **Tích hợp Spring Boot ↔ FastAPI:** Đồng bộ toàn bộ endpoint `/api/v1/...` với Core Backend.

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
