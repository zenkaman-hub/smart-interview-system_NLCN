# AI HANDOVER — Trạng thái nhánh AI Service & IT Question Bank

> **Cập nhật lần cuối:** 2026-12-02  
> **Tài liệu kế hoạch gốc:** `docs/ai/PLAN_Smart_Interview_AI_Question_Bank.md`  
> **Luật chơi bắt buộc:** Đọc `docs/AGENT_PLAYBOOK.md`, `docs/ARCHITECTURE_CONTRACTS.md`, `docs/DECISION_LOG.md` trước khi làm việc. **Trình bày phương án và danh sách tệp dự kiến, chờ người dùng phê duyệt rồi mới code.**

---

## 1. Đã hoàn thành

### Tuần 1–2 — Question Bank MVP (255 câu, trạng thái `PENDING_REVIEW`)
- **Schema & Taxonomy (`LOCKED`):** `ai/datasets/question_bank/schemas/{taxonomy.v1.json, question.schema.v1.json, question.example.v1.jsonl}` (8 `fields`, 27 `positions`, 58 `topics`).
- **Validator & Tests (100% Python chuẩn):** `ai/app/pipelines/question_bank/validator.py`, `ai/scripts/validate_question_bank.py`, `ai/tests/test_question_bank_validator.py`.
- **Dữ liệu MVP (255 câu trong `ai/datasets/question_bank/raw/`):** 10 tệp JSONL theo chủ đề phủ đủ 8/8 lĩnh vực IT. Kết quả `validate_question_bank.py`: **255/255 hợp lệ, 0 ERROR, 0 WARNING, 0 cặp gần trùng**.

### Tuần 3 — Task 1: FastAPI Skeleton (`DONE`)
Đã xây dựng đầy đủ khung FastAPI và chạy pass **14/14 unit test**:
- Cấu hình & môi trường: `ai/.env.example`, `ai/requirements.txt`, `ai/app/core/config.py` (đã có sẵn `EMBEDDING_MODEL=intfloat/multilingual-e5-base`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `INTERNAL_API_KEY`, `CORS_ORIGINS`).
- Logging, Middleware, Auth, Error Handling:
  - `ai/app/core/logging.py` — log chuẩn kèm `correlation_id`.
  - `ai/app/core/middleware.py` — tự đọc/sinh `X-Correlation-Id` và đo `X-Process-Time-Ms`.
  - `ai/app/core/security.py` — `verify_internal_api_key` kiểm tra `X-Internal-Api-Key` (bỏ qua nếu để trống ở dev).
  - `ai/app/core/exceptions.py` — `AppException` + chuẩn hóa lỗi `4xx`/`422`/`500` theo `ErrorResponse` (không lộ stack trace).
- Schema dùng chung: `ai/app/schemas/common.py` (`ApiResponse[T]`, `ErrorResponse`, `ErrorDetail`, `HealthData`, `PipelineMeta`).
- Router & Entrypoint:
  - `ai/app/api/v1/endpoints/health.py` (`GET /health`).
  - `ai/app/api/v1/router.py` (`api_v1_router` prefix `/api/v1`, đã gắn sẵn `verify_internal_api_key`).
  - `ai/app/main.py` (`create_app()`, `lifespan`, CORS, middleware, exception handlers).
- Unit tests: `ai/tests/test_health_and_errors.py` (5 test pass) + `ai/tests/test_question_bank_validator.py` (9 test pass).

### Tuần 3 — Task 2: Embedding Service & Local Vector Index (`DONE`)
- **Adapter & Service:** `ai/app/pipelines/question_bank/embedding.py`, `ai/app/pipelines/question_bank/index_store.py`, `ai/app/services/embedding_service.py` (tích hợp `intfloat/multilingual-e5-base`, chuẩn hóa Unicode NFC + tiền tố `query:`/`passage:` + L2 norm, lazy-load đa luồng, tự chọn CUDA/CPU).
- **API & Schemas:** `ai/app/schemas/embedding.py`, `ai/app/api/v1/endpoints/embeddings.py` (`POST /api/v1/embeddings`, `POST /api/v1/embeddings/index/sync`), local vector cache lưu tại `ai/storage/embeddings/` (gitignore).
- **Benchmark baseline:** `ai/experiments/embedding_benchmark/e5_base_baseline_report.md` (RTX 2050: `16.56 ms/câu`, CPU: `43.15 ms/câu`, VRAM ~`1.1 GB`).

### Tuần 3 — Task 3: Duplicate Detection (`DONE`)
- **Service & API:** `ai/app/services/duplicate_service.py`, `ai/app/schemas/duplicate.py`, `ai/app/api/v1/endpoints/duplicate.py` (`POST /api/v1/questions/duplicates` — chỉ cảnh báo kèm similarity score, không tự xóa theo `DEC-005`).

### Tuần 3 — T3.10: Triển khai FreeLLMAPI Gateway Local (`DONE`)
- Đã dựng **FreeLLMAPI** (`tashfeenahmed/freellmapi`) bằng Docker ngoài thư mục repo, lắng nghe tại **`http://localhost:3001/v1`**.
- Đã cấu hình chuỗi **`Default` (`LLM_MODEL=auto:default`)** ở chế độ **Manual (ưu tiên theo thứ tự từ trên xuống dưới)** với 4 model đã chốt:
  1. `Gemini 2.5 Flash` *(Google AI Studio — Chính)*
  2. `Qwen3.8 27B` *(Groq — Fallback #1)*
  3. `GPT Oss 120B` *(Groq — Fallback #2)*
  4. `Gemma 4 31B` *(OpenRouter — Fallback #3)*
- Đã tắt các provider `no key needed / keyless` không cần thiết.

---

## 2. Nhiệm vụ bàn giao tiếp theo — Tuần 3, Task 4: `LLMClient` Adapter & `MetadataSuggestionService`

> **Vai trò gợi ý:** AI Agent D / AI Agent E — LLM Integration & Metadata Suggestion  
> **Mục tiêu:** Xây dựng lớp `LLMClient` chuẩn OpenAI nối với FreeLLMAPI Gateway, triển khai `MetadataSuggestionService` tách biệt khỏi `EmbeddingService`, mở endpoint `POST /api/v1/questions/suggest-metadata` và chạy benchmark đối chứng ≥ 2 mô hình.

### 2.1. Yêu cầu kỹ thuật bắt buộc
1. **Cập nhật cấu hình môi trường (`ai/.env.example`, `ai/app/core/config.py`):**
   - Cập nhật default `LLM_BASE_URL=http://localhost:3001/v1`, `LLM_MODEL=auto:default`, `LLM_TIMEOUT_SECONDS=45`, `LLM_MAX_RETRIES=2`, bổ sung cấu hình `LLM_MAX_TOKENS` hợp lý.
2. **Xây dựng `LLMClient` Adapter (`DEC-006`):**
   - Giao tiếp chuẩn OpenAI (`/v1/chat/completions`) qua `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` — hỗ trợ override `model` theo từng request để phục vụ benchmark.
   - Bắt buộc có `timeout`, `retry` giới hạn (cho lỗi tạm thời/429/5xx), `max_tokens`, `temperature` (mặc định `0` cho JSON extraction), xử lý tách sạch JSON nếu model bọc trong markdown ```` ```json ... ``` ````.
   - Ghi log an toàn: `provider`/`model` thực tế trả về, `latency_ms`, `status`, `token_usage` (nếu có); **tuyệt đối không** log `LLM_API_KEY` hay dữ liệu nhạy cảm.
3. **Xây dựng `MetadataSuggestionService` & Endpoint `POST /api/v1/questions/suggest-metadata`:**
   - Tách biệt hoàn toàn khỏi `EmbeddingService` (`DEC-005`, `DEC-006`).
   - Đầu vào tối thiểu: `question_text`, `position_ids` / `position`, `topic_ids` / `topic` (và tùy chọn `target_level`).
   - **Tối ưu token:** Prompt sắp xếp **Tĩnh trước – Động sau** (tận dụng Prompt Caching) và áp dụng **Dynamic Context** (chỉ truyền enum chuẩn + phần taxonomy liên quan thay vì nhét toàn bộ `taxonomy.v1.json`).
   - Đầu ra: validate nghiêm ngặt bằng Pydantic theo các enum `LOCKED` (`question_type`, `difficulty`, `applicable_levels`, `cognitive_level`, `core_concepts`, `expected_keywords`, `rubric_criteria`, `answer_outline`), trả kèm `PipelineMeta` (`model_version`, `pipeline_version`, `prompt_version`).
   - Phục vụ đồng thời **luồng đóng góp cộng đồng (`DEC-005`)** và **chế độ Custom Session (`DEC-008`)** — đầu ra chỉ mang tính đề xuất, không tự xác nhận/duyệt.
4. **Kiểm thử & Benchmark:**
   - Viết unit test bằng `unittest` (mock HTTP/LLMClient — không gọi API thật trong CI) kiểm tra: parse JSON sạch/bọc markdown, retry & timeout, validate Pydantic 422/502, không lộ API key trong log.
   - Viết script benchmark nhỏ so sánh **≥ 2 model** qua FreeLLMAPI (vd `Gemini 2.5 Flash` vs `Qwen3.8 27B`) về tỷ lệ hợp lệ JSON Schema, chất lượng rubric/concepts và latency.
   - **Đầu mỗi tệp Python có chú thích tiếng Việt giới thiệu chức năng tệp; từng hàm có chú thích ngắn gọn.**

---

## 3. Các bước kế tiếp sau Task 4
- **Tuần 4:** Question Selector v1 (`Hard Filter` + `Relevance` + `Novelty` + `Diversity` + `Sequential Selection`).
- **Tuần 5:** CV Parsing (`POST /api/v1/cv/parse`) + Personalized Questions (`POST /api/v1/questions/personalize`).
- **Tuần 6:** Speech-to-Text (`PhoWhisper-small`) + Audio Analysis (`Librosa`). *(Lưu ý phần cứng: RTX 2050 4 GB VRAM — khi chạy chung `PhoWhisper` và `e5-base`, cân nhắc chuyển `e5-base` sang CPU để tránh `CUDA OOM`.)*
- **Tuần 7:** Answer Evaluation (`DEC-007`: Hybrid 3 khối + Pre-check Gate + 2 rubric `technical-v1` / `behavioral-v1` STAR) + Report Insights.

---

## 4. Môi trường Python & Lệnh chạy nhanh
- Môi trường ảo: `ai/.venv/Scripts/python.exe` (Python 3.11 trên Windows + VS Code).
- Lệnh chạy từ thư mục `ai/` (khi đã bật `.venv`):
  ```powershell
  # Chạy FastAPI dev server
  uvicorn app.main:app --reload --port 8000

  # Chạy toàn bộ unit test
  python -m unittest discover -s tests -v

  # Kiểm tra dữ liệu Question Bank
  python scripts/validate_question_bank.py datasets/question_bank/raw/
  ```
- **Lưu ý cài đặt PyTorch/CUDA cho Task 2:** Kiểm tra `nvidia-smi` trước; nếu máy có GPU NVIDIA thì cài PyTorch CUDA tương ứng rồi mới cài `sentence-transformers` (ghi rõ vào `requirements.txt` hoặc hướng dẫn cài đặt).
