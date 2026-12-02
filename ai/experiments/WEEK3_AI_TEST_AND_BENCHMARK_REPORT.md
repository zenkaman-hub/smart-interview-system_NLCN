# BÁO CÁO TỔNG HỢP THỰC NGHIỆM, ĐÁNH GIÁ VÀ KIỂM THỬ — PHÂN HỆ AI SERVICE (TUẦN 3)

> **Dự án:** Smart Interview System (Hệ thống Phỏng vấn Thông minh cho lĩnh vực CNTT)  
> **Phạm vi báo cáo:** Question Bank Validator, FastAPI Service, Embedding (`intfloat/multilingual-e5-base`), Local Vector Index & Cache, Duplicate Detection, `LLMClient` Adapter (FreeLLMAPI Gateway) và Metadata Suggestion.  
> **Ngày tổng hợp:** 2026-12-02  
> **Nguồn dữ liệu thực nghiệm gốc:**
> - `ai/experiments/embedding_benchmark/e5_base_baseline_results.json`
> - `ai/experiments/embedding_benchmark/duplicate_report_255.csv` & `duplicate_report_255.html`
> - `ai/experiments/evaluation_benchmark/metadata_llm_benchmark_results.json`

---

## 1. Môi trường phần cứng & Phần mềm thực nghiệm

| Thành phần | Thông số thực tế |
|---|---|
| Hệ điều hành | Windows (64-bit) |
| GPU | **NVIDIA GeForce RTX 2050** (VRAM `4,096 MiB`, Driver `555.97`, CUDA `12.5`) |
| Môi trường Python | Python `3.11.9` (`ai/.venv`) |
| Khung Web API | `fastapi==0.165.0`, `uvicorn==0.55.0`, `pydantic==2.14.4`, `pydantic-settings==2.16.3` |
| Embedding & Xử lý vector | `torch==2.6.0+cu124`, `sentence-transformers==6.3.0`, `transformers==5.25.0`, `numpy==2.4.6` |
| LLM Gateway SDK | `openai==3.62.2` kết nối FreeLLMAPI (`http://localhost:3001/v1`, chuẩn OpenAI-compatible) |
| Tập dữ liệu Question Bank MVP | **255 câu hỏi** tiếng Việt phủ **8/8 lĩnh vực IT**, 27 vị trí, 58 chủ đề (`taxonomy.v1.json`, 255/255 hợp lệ, 0 ERROR, 0 WARNING) |

---

## 2. Thực nghiệm 1 — Đánh giá mô hình Embedding `intfloat/multilingual-e5-base` (T3.4)

### 2.1. Cấu hình tiền xử lý & đặc tính vector
- **Tiền xử lý văn bản:** Chuẩn hóa Unicode dạng `NFC`, loại bỏ ký tự điều khiển ẩn, gộp khoảng trắng thừa.
- **Quy ước tiền tố E5:** Áp dụng đúng tiền tố bất đối xứng `query: ` (cho câu hỏi truy vấn/kiểm tra mới) và `passage: ` (cho câu hỏi lưu trữ trong kho), đồng thời chặn gắn trùng tiền tố.
- **Đặc tính vector đầu ra:**
  - Số chiều (`dimension`): **`768`** (`float32`).
  - Chuẩn hóa L2 (`normalize_embeddings=True`): độ dài vector đạt chính xác **`1.000000`**, cho phép tính cosine similarity trực tiếp bằng tích vô hướng (dot product).

### 2.2. So sánh hiệu năng & tài nguyên: GPU (RTX 2050) vs CPU

| Chỉ số đo | GPU (`cuda` — RTX 2050) | CPU (`cpu`) | So sánh GPU / CPU |
|---|---:|---:|---|
| Thời gian nạp mô hình | `50.36 s` *(gồm tải ~1.1 GB lần đầu)* | `4.95 s` *(từ cache cục bộ)* | Chỉ nạp 1 lần duy nhất (lazy-load) |
| Độ trễ 1 câu đơn (TB 5 lần) | **16.56 ms** (min `12.90 ms`) | `43.15 ms` (min `41.96 ms`) | GPU nhanh hơn **2.6x** |
| Thời gian xử lý batch 32 câu | **122.14 ms** | `514.13 ms` | GPU nhanh hơn **4.2x** |
| Thông lượng batch 32 câu | **261.99 câu/giây** | `62.24 câu/giây` | GPU cao hơn **4.2x** |
| Mức tăng RAM (RSS) | `+1,116.32 MB` (tổng `1.52 GB`) | `+1,414.81 MB` (tổng `2.65 GB`) | GPU tiết kiệm RAM hệ thống hơn |
| VRAM GPU (đỉnh suy luận) | **1,094.92 MB** (reserved `1,158 MB`) | Không dùng | Chỉ chiếm **~28%** trong 4 GB VRAM |

**Kết luận phần cứng:** GPU RTX 2050 đáp ứng rất tốt cho `intfloat/multilingual-e5-base` với độ trễ chỉ `16.56 ms`/câu và chiếm ~1.1 GB VRAM. Hệ thống cấu hình `EMBEDDING_DEVICE=auto` (ưu tiên `cuda`, tự động chuyển về `cpu` trên môi trường không có GPU).

### 2.3. Đánh giá chất lượng ngữ nghĩa tiếng Việt (`query:` vs `passage:`)

| Nhóm cặp câu hỏi | Số cặp thử | Cosine thấp nhất | Cosine cao nhất | Cosine trung bình |
|---|---:|---:|---:|---:|
| **Cùng nghĩa / diễn đạt khác (Paraphrase)** | 4 | `0.8764` | `0.9097` | **0.8901** |
| **Khác chủ đề hoàn toàn** | 4 | `0.7453` | `0.8006` | **0.7783** |
| **Biên độ phân tách trung bình (Margin)** | — | — | — | **+0.1118** |

*(Khi so sánh cùng tiền tố `passage:` vs `passage:`, điểm trung bình cao hơn khoảng `+0.05`: nhóm cùng nghĩa đạt `0.9464`, nhóm khác chủ đề đạt `0.8482`.)*

---

## 3. Thực nghiệm 2 — Lưu trữ, Cache & Quản lý chỉ mục Vector trên 255 câu hỏi thật (T3.5–T3.6)

### 3.1. Kiến trúc lưu trữ cục bộ
- **Nguyên tắc kiến trúc (`DEC-001`, `DEC-005`):** MySQL (qua Spring Boot) là nguồn sự thật duy nhất; FastAPI chỉ lưu chỉ mục vector phục vụ tác vụ AI tại `ai/storage/embeddings/` (`vectors.npy` kiểu `float32` + `metadata.json` ghi nguyên tử qua `os.replace`, có kiểm tra nhất quán và tự nạp lại trong FastAPI `lifespan`).
- **Cơ chế cache tăng trưởng (Incremental Cache):** Sử dụng mã băm `SHA-256` (`text_hash`) của văn bản đã chuẩn hóa để tái sử dụng vector cũ khi câu hỏi không đổi nội dung.

### 3.2. Kết quả chạy thực tế trên toàn bộ 255 câu hỏi Question Bank

| Lần chạy (`build_question_embeddings.py`) | Tổng số câu | Kích thước ma trận | Số câu phải encode | Số câu tái sử dụng cache | L2 norm (`min`–`max`) | `NaN`/`Inf` | Thời gian xử lý |
|---|---:|---|---:|---:|---|---:|---:|
| **Lần 1 (chưa có cache)** | 255 / 255 | `(255, 768)` | 255 | 0 | `1.000000` – `1.000000` | 0 | `16.01 s` *(gồm nạp model; riêng suy luận 255 câu mất `2.01 s` ≈ `127.2 câu/s`)* |
| **Lần 2 (đã có cache)** | 255 / 255 | `(255, 768)` | **0** | **255 (100%)** | `1.000000` – `1.000000` | 0 | **0.02 s** *(nhanh hơn ~800x)* |

---

## 4. Thực nghiệm 3 — Phát hiện câu hỏi trùng lặp & Hiệu chỉnh ngưỡng Cosine (C.1–C.3)

### 4.1. Kiểm chứng 3 kịch bản ngữ nghĩa thực tế trên kho 255 câu (GPU RTX 2050)

| Kịch bản thử nghiệm | Câu hỏi đầu vào | Top-1 tìm được trong kho 255 câu | Cosine (`query:passage`) | Nhóm phân loại | Cảnh báo trùng? |
|---|---|---|---:|---|---|
| **1. Giống hệt** | *"Trình bày sự khác nhau giữa process và thread."* | `GEN_OS_001` | **0.9423** | `EXACT_OR_NEAR_DUPLICATE` | **Có** |
| **2. Cùng nghĩa, diễn đạt khác** | *"Phân biệt tiến trình và luồng trong hệ điều hành."* | `GEN_OS_001` | **0.8881** | `HIGH_SIMILARITY` | **Có** |
| **3. Trùng vài từ khóa, khác nội dung** | *"Làm sao cài đặt và nâng cấp phiên bản trình duyệt web trên hệ điều hành Windows?"* | `SUP_OS_002` | **0.8274** | `MODERATE_SIMILARITY` | **Không** |

### 4.2. Phân tích phát hiện sai (False Positive) trên báo cáo 255 câu (`passage:passage`)
- Khi quét toàn bộ 255 câu bằng `export_duplicate_report.py` (xuất `duplicate_report_255.csv` & `duplicate_report_255.html`, top 100 cặp có cosine `>= 0.87`):
  - Có `3` cặp đạt `>= 0.93` (`SEC_EXP_001` vs `SUP_EXP_001`: `0.9457`; `SEC_BEH_001` vs `DEVOPS_BEH_001`: `0.9346`; `ML_EXP_001` vs `DEVOPS_EXP_001`: `0.9331`).
  - **Phát hiện quan trọng:** Cả 3 cặp trên đều là câu hỏi hành vi/kinh nghiệm có **cùng khuôn mẫu câu hỏi** (*"Hãy kể về một lần/dự án..."*) nhưng thuộc **các lĩnh vực chuyên môn khác nhau** (Security vs IT Support vs DevOps vs ML).
  - **Giá trị khoa học & kỹ thuật:** Kết quả này củng cố trực tiếp quyết định kiến trúc `DEC-005`: hệ thống **chỉ cảnh báo** kèm thông tin `topic_ids` và cột đánh dấu phát hiện sai để người kiểm duyệt xem xét, **tuyệt đối không tự động xóa hay từ chối câu hỏi**.

### 4.3. Khuyến nghị hiệu chỉnh ngưỡng Cosine cho `multilingual-e5-base`

| Chế độ so sánh | Mức Trùng rất cao | Mức Cảnh báo (Warning) | Mức Tham khảo (Moderate) |
|---|---:|---:|---:|
| **API kiểm tra câu mới (`query` vs `passage`)** | `>= 0.91` | **`>= 0.86`** *(loại nhiễu ~0.850, bắt trọn paraphrase >= 0.876)* | `>= 0.82` |
| **Quét nội bộ kho (`passage` vs `passage`)** | `>= 0.94` | **`>= 0.91`** | `>= 0.89` |

---

## 5. Thực nghiệm 4 — Kết nối FreeLLMAPI & Benchmark 8 mô hình LLM (T3.11–T3.13)

### 5.1. Kiểm chứng kết nối & xử lý lỗi trên FreeLLMAPI (`verify_llm_gateway.py`)

| Kịch bản kiểm chứng | Kết quả thực tế | Độ trễ | Ghi chú |
|---|---|---:|---|
| Chat completion văn bản (`auto:default`) | **PASS** (`200 OK`, `openai/gpt-oss-120b`) | `3,015.12 ms` | Trả lời đúng tiếng Việt |
| Phản hồi JSON (`chat_json`, `auto:default`) | **PASS** (`200 OK`, `qwen/qwen3.8-27b`) | `312.46 ms` | Parse JSON hợp lệ không lỗi |
| API Key sai | **PASS** (`401` → `LLM_AUTH_ERROR`, HTTP 502) | `2,050.95 ms` | Không retry vô ích, không lộ key |
| Model không tồn tại | **PASS** (`404` → `LLM_MODEL_UNAVAILABLE`, HTTP 503) | `2,083.66 ms` | Bắt lỗi chuẩn `AppException` |
| Timeout (`0.001s`) | **PASS** (`APITimeoutError` → `LLM_TIMEOUT`, HTTP 504) | `39.78 ms` | Kích hoạt đúng cơ chế timeout |

### 5.2. Bảng so sánh 8 mô hình LLM trên cùng 10 câu hỏi IT tiếng Việt (Metadata Suggestion)
*(Cùng 1 system prompt sinh từ `question.schema.v1.json`, `temperature = 0.0`, `max_tokens = 900`, tắt fallback để đo năng lực thực tế từng model.)*

| Mô hình LLM | Thành công / 10 câu | JSON hợp lệ *(trên lượt OK)* | Tuân thủ Schema v1 *(trên lượt OK)* | Độ trễ TB (`ms`) | Token TB / câu | Tình trạng lỗi thực tế |
|---|---:|---:|---:|---:|---:|---|
| **`gpt-oss-120b`** | **6 / 10** | **100%** (6/6) | **100%** (6/6) | **2,204.7** | `1,223.5` | 4 lỗi `429 RateLimit` |
| **`qwen3.8-27b`** | 2 / 10 | **100%** (2/2) | **100%** (2/2) | `2,487.0` | `815.0` | 8 lỗi `429 RateLimit` |
| **`gemini-2.5-flash`** | 2 / 10 | **100%** (2/2) | **100%** (2/2) | `6,042.7` | **782.0** | 8 lỗi `429 RateLimit` |
| `gemma-4-31b-it` | 0 / 10 | N/A | N/A | Timeout (`>45s`) | — | 1 `Timeout/500`, 9 `429` |
| `gemini-3.5-flash` | 0 / 10 | N/A | N/A | — | — | 10 lỗi `500 InternalServerError` |
| `gemini-3.6-flash` | 0 / 10 | N/A | N/A | — | — | 10 lỗi `500 InternalServerError` |
| `gemini-3.7-flash` | 0 / 10 | N/A | N/A | — | — | 10 lỗi `500 InternalServerError` |
| `gemini-3.8-flash` | 0 / 10 | N/A | N/A | — | — | 10 lỗi `429 RateLimit` |

### 5.3. Căn cứ quyết định lựa chọn mô hình (`DEC-006`)
- **Model mặc định (`LLM_MODEL`):** **`gpt-oss-120b`** (nhanh nhất `2.20s`, chịu tải liên tiếp cao nhất `6/10`, đạt 100% JSON & Schema v1 trên 6/6 chủ đề IT) hoặc **`auto:default`** để FreeLLMAPI tự định tuyến.
- **Chuỗi dự phòng (`LLM_FALLBACK_MODELS`):** **`qwen3.8-27b,gemini-2.5-flash`** (`qwen3.8-27b` có từ khóa & rubric tiếng Việt tự nhiên nhất và tốn ít token `815`; `gemini-2.5-flash` đa dạng nhà cung cấp làm lớp bảo vệ cuối).
- **Loại trừ:** 5 mô hình còn lại (`gemma-4-31b-it`, `gemini-3.5/3.6/3.7/3.8-flash`) do không ổn định trên gateway tại thời điểm thử nghiệm.

---

## 6. Thực nghiệm 5 — Kiểm chứng trực tiếp API `POST /api/v1/questions/suggest-metadata` (T3.14, T3.18–T3.19)

| Kịch bản kiểm thử trực tiếp trên FreeLLMAPI | HTTP | Model thực tế phản hồi | Độ trễ | Fallback | Sửa JSON | Kết quả kiểm định Pydantic (8 trường) |
|---|---:|---|---:|---|---|---|
| **Case 1 — Question Bank (`DEC-005`)**<br>`position="BACKEND_DEVELOPER"`, `topic="SECURITY"` | **200** | `qwen/qwen3.8-27b` | `1,227.62 ms` | Không | `False` | **Đạt 8/8 trường** (`TECHNICAL`, `MEDIUM`, 5 `core_concepts`, 6 `expected_keywords`, 3 `rubric_criteria`, `answer_outline` đầy đủ). Tra được `Backend Developer (BACKEND_DEVELOPER)`. |
| **Case 2 — Custom Session (`DEC-008`)**<br>`position="Blockchain Engineer"`, `topic="Solidity Gas Optimization"` | **200** | `qwen/qwen3.8-27b` | `1,267.53 ms` | **Có** (`gpt-oss-120b` dính `429` → tự chuyển `qwen3.8-27b`) | `False` | **Đạt 8/8 trường** (`TECHNICAL`, `MEDIUM`, 3 `rubric_criteria`). Giữ nguyên chuỗi tự do ngoài taxonomy (`in_taxonomy=False`), `tokens=920`. |

---

## 7. Tổng hợp kết quả Kiểm thử Tự động (Unit & Integration Tests)

Lệnh chạy: `python -m unittest discover -s tests -v` (tại thư mục `ai/`).

| Bộ kiểm thử (File) | Phạm vi kiểm thử | Số test | Kết quả |
|---|---|---:|---|
| `tests/test_question_bank_validator.py` | Schema v1, taxonomy v1, quy tắc `DRAFT`/`APPROVED`/`REJECTED`, trùng ID | 9 | **9/9 PASS** |
| `tests/test_health_and_errors.py` | `GET /health`, `X-Correlation-Id`, `X-Internal-Api-Key`, chuẩn hóa lỗi 400/401/422/500 | 5 | **5/5 PASS** |
| `tests/test_embedding_adapter.py` | Chuẩn hóa Unicode NFC, tiền tố E5 `query:`/`passage:`, L2 norm, chọn thiết bị, lazy-load 1 lần | 7 | **7/7 PASS** |
| `tests/test_embedding_service.py` | `EmbeddingService` đơn lẻ/batch, kiểm tra đầu vào/đầu ra (`NaN`/chiều), lỗi chưa khởi tạo model | 7 | **7/7 PASS** |
| `tests/test_embedding_index.py` | `LocalEmbeddingIndex` lưu/tải/tra cứu O(1), cache `text_hash`, cập nhật/xóa, nhất quán, FastAPI `lifespan` | 6 | **6/6 PASS** |
| `tests/test_embedding_endpoints.py` | `POST /api/v1/embeddings` và `POST /api/v1/embeddings/index/sync` (200/401/422) | 5 | **5/5 PASS** |
| `tests/test_duplicate_detection.py` | `DuplicateDetectionService`, `POST /api/v1/questions/duplicates`, xuất CSV/HTML, không tự xóa (`DEC-005`) | 3 | **3/3 PASS** |
| `tests/test_llm_client.py` | `LLMClient` adapter: text/JSON mode, fallback parse JSON, lỗi 401/timeout/404, fallback model | 7 | **7/7 PASS** |
| `tests/test_metadata_suggestion.py` | `TaxonomyReference` (`DEC-005` & `DEC-008`), prompt tĩnh trước–động sau, single-shot JSON repair, API `suggest-metadata` | 4 | **4/4 PASS** |
| **TỔNG CỘNG** | **Toàn bộ phân hệ AI Service đến hết Tuần 3** | **53** | **53/53 PASS (100%)** |
