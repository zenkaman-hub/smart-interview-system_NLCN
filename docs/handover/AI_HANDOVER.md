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

---

## 2. Nhiệm vụ bàn giao tiếp theo — Tuần 3, Task 2: Embedding Service

> **Vai trò gợi ý:** AI Agent B — Selector & Embedding  
> **Mục tiêu:** Tích hợp mô hình `intfloat/multilingual-e5-base`, tạo dịch vụ embedding có chuẩn hóa đầu vào, hỗ trợ cache/local index, và mở endpoint `POST /api/v1/embeddings`.

### 2.1. Yêu cầu kỹ thuật bắt buộc
1. **Mô hình & Tiền xử lý (`intfloat/multilingual-e5-base`):**
   - Tuân thủ đúng yêu cầu của model card `multilingual-e5-base`: hỗ trợ tiền tố bất đối xứng `query: ` và `passage: ` (ví dụ cho phép chọn `input_type: "query" | "passage"` trong request, mặc định hợp lý và chuẩn hóa khoảng trắng/Unicode NFC).
   - Chuẩn hóa vector L2 (`normalize_embeddings=True`) để tính cosine similarity chính xác bằng dot product.
   - Tải model **một lần** (lazy-load có khóa hoặc qua `lifespan`), không nạp lại model theo từng request; hỗ trợ cấu hình thiết bị (`cpu` / `cuda` tự động hoặc qua `.env`).
2. **Tách rõ tầng xử lý (theo `PLAN.md` Mục 2.2):**
   - `ai/app/pipelines/question_bank/embedding.py` (hoặc `ai/app/models/embedding_model.py` + `ai/app/services/embedding_service.py`): bọc model loader qua adapter để sau này dễ so sánh/đổi sang `BAAI/bge-m3`.
   - Local cache / local index cho tập Question Bank (VD lưu dưới `ai/storage/embeddings/` — nhớ gitignore, không commit file vector nhị phân lớn lên Git).
   - Viết script CLI nhỏ (VD `ai/scripts/build_question_embeddings.py`) để tạo & cache embedding cho 255 câu hỏi hiện có, phục vụ ngay cho **Task 3 (Duplicate Detection)**.
3. **API Endpoint & Schema (`POST /api/v1/embeddings`):**
   - Gắn vào `ai/app/api/v1/router.py` (kế thừa sẵn `verify_internal_api_key` và prefix `/api/v1`).
   - Dùng `ApiResponse[EmbeddingResponseData]` và `PipelineMeta` trong `ai/app/schemas/common.py` (trả kèm `model_version`, `pipeline_version`, `dimension`, danh sách `embeddings`).
   - Giới hạn kích thước batch và độ dài text hợp lý bằng Pydantic để tránh OOM; ném `AppException` rõ ràng khi lỗi.
4. **Ranh giới không được vi phạm:**
   - `multilingual-e5-base` chỉ dùng cho embedding/semantic similarity, **không** dùng để sinh metadata (`DEC-006`).
   - Không tạo database nghiệp vụ riêng thay Spring Boot; không sửa `taxonomy.v1.json` hay `question.schema.v1.json`.
   - Không hardcode đường dẫn tuyệt đối của máy cá nhân.
5. **Quy ước mã nguồn & Kiểm thử:**
   - **Đầu mỗi tệp Python có chú thích tiếng Việt giới thiệu chức năng tệp; từng hàm có chú thích ngắn gọn.**
   - Viết unit test bằng `unittest` (mock model embedding để test chạy nhanh, không cần tải model 1GB khi chạy CI) kiểm tra:
     - Chuẩn hóa đầu vào & gắn đúng tiền tố `query:` / `passage:`.
     - Tính nhất quán kích thước vector (`dimension`) và độ dài vector L2 = 1.
     - API `POST /api/v1/embeddings` trả đúng `ApiResponse`, validate lỗi 422 khi danh sách rỗng/quá giới hạn.
     - Lưu & nạp local cache/index thành công.
   - Đảm bảo toàn bộ test cũ (`14` test) + test mới đều pass 100%.

---

## 3. Các bước kế tiếp sau Task 2
- **Tuần 3 — Task 3:** Duplicate Detection (`POST /api/v1/questions/duplicates` + xuất báo cáo CSV/HTML top-k câu tương tự trên 255 câu; chỉ cảnh báo, không tự xóa).
- **Tuần 3 — Task 4:** `LLMClient` Adapter + `FreeLLMAPI` Gateway + `MetadataSuggestionService` (`POST /api/v1/questions/suggest-metadata`) + benchmark ≥ 2 mô hình.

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
