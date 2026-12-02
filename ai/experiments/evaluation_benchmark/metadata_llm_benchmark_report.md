# Báo cáo So sánh & Lựa chọn Mô hình LLM cho Metadata Suggestion (T3.13)

> **Ngày thực hiện:** 2026-12-02  
> **Gateway thử nghiệm:** FreeLLMAPI (`http://localhost:3001/v1`, chuẩn OpenAI-compatible theo `DEC-006`)  
> **Script benchmark:** `ai/experiments/evaluation_benchmark/benchmark_metadata_llms.py`  
> **Dữ liệu đo gốc (JSON):** `ai/experiments/evaluation_benchmark/metadata_llm_benchmark_results.json`

---

## 1. Thiết lập thử nghiệm

- **Bộ dữ liệu chung:** 10 câu hỏi phỏng vấn IT tiếng Việt (`T01`–`T10`) phủ các lĩnh vực: Hệ điều hành, REST/SOAP API, Database/SQL, Bảo mật Web, Docker/CI-CD, Machine Learning, JavaScript/Event Loop, System Design, Behavioral (STAR), Mạng máy tính.
- **Prompt & Schema:** Toàn bộ 3 mô hình nhận **cùng 1 system prompt** sinh trực tiếp từ các enum khóa trong `question.schema.v1.json` (`question_type`, `difficulty`, `applicable_levels`, `cognitive_level`) và các quy tắc chất lượng của `DEC-002` (`core_concepts >= 1`, `expected_keywords >= 1`, `rubric_criteria >= 2`, `answer_outline >= 15` ký tự).
- **Cấu hình gọi:** `temperature = 0.0`, `max_tokens = 900`, `timeout = 45s`, `max_retries = 1`, **tắt fallback** để đo đúng năng lực và giới hạn thực tế của từng mô hình.

---

## 2. Bảng so sánh định lượng

| Tiêu chí | `gpt-oss-120b` | `qwen3.8-27b` | `gemini-2.5-flash` | `gemma-4-31b-it` |
|---|---:|---:|---:|---:|
| Số câu chạy thành công (trên 10 câu liên tiếp) | **6 / 10** | 2 / 10 | 2 / 10 | 0 / 10 |
| Số lỗi gặp phải trên FreeLLMAPI | **4** (`429`) | 8 (`429`) | 8 (`429`) | **10** (`Timeout`/`500`/`429`) |
| Tỉ lệ **JSON hợp lệ** (trên số lượt thành công) | **100%** (6/6) | **100%** (2/2) | **100%** (2/2) | N/A (0/0) |
| Tỉ lệ **tuân thủ Schema & Taxonomy v1** (trên lượt thành công) | **100%** (6/6) | **100%** (2/2) | **100%** (2/2) | N/A (0/0) |
| Độ trễ trung bình (`avg_latency_ms`) | **2,204.7 ms** | 2,487.0 ms | 6,042.7 ms | Timeout (>45,000 ms) |
| Độ trễ thấp nhất / cao nhất (`min` – `max`) | `1,748` – `2,766 ms` | `1,114` – `3,860 ms` | `3,633` – `8,452 ms` | — |
| Token trung bình / câu (`avg_total_tokens`) | `1,223.5` | `815.0` | **782.0** | — |
| Chi phí thử nghiệm trên FreeLLMAPI | Miễn phí (giới hạn RPM) | Miễn phí (giới hạn RPM) | Miễn phí (giới hạn RPM) | Không ổn định |

---

## 3. Đánh giá định tính chất lượng metadata tiếng Việt (đối chiếu mẫu `T01`–`T02`)

1. **`qwen3.8-27b`:**
   - **Ưu điểm:** Tiếng Việt tự nhiên và sát ngữ cảnh phỏng vấn nhất; `expected_keywords` cân bằng tốt từ khóa tiếng Việt (`bộ nhớ riêng`, `chia sẻ bộ nhớ`, `đơn vị lập lịch`, `chi phí tạo`); `rubric_criteria` và `follow_up_questions` sắc nét (gợi ý hỏi sâu về `race condition`, `deadlock`, Java/Go thread); tốc độ nhanh (`2.49s` TB) và tiêu thụ ít token (`815` tokens/câu).
   - **Nhược điểm:** Trên FreeLLMAPI có giới hạn tần suất khá chặt (~`2 req/phút` khi gửi burst liên tiếp).
2. **`gpt-oss-120b`:**
   - **Ưu điểm:** Độ ổn định tốc độ tốt nhất (`1.75s–2.77s`, TB `2.20s`), chịu tải liên tiếp cao gấp 3 lần 2 model còn lại trên FreeLLMAPI (`6/10` câu liên tiếp trước khi chạm `429`), tuân thủ 100% JSON & Schema v1 trên cả 6 câu đa chủ đề (từ OS, API, SQL đến Security, Docker, ML).
   - **Nhược điểm:** `expected_keywords` hơi thiên về thuật ngữ tiếng Anh (`memory`, `context switch`, `resource isolation`), tiêu thụ nhiều token hơn (~`1,224` tokens/câu).
3. **`gemini-2.5-flash`:**
   - **Ưu điểm:** Chất lượng tiếng Việt và `answer_outline` mạch lạc, tiêu thụ ít token nhất (`782` tokens/câu), tuân thủ 100% Schema v1.
   - **Nhược điểm:** Độ trễ cao nhất trên FreeLLMAPI (`6.04s` TB, lên tới `8.45s`) và cũng chạm giới hạn `429` sau ~`2 req/phút`.
4. **`gemma-4-31b-it`:**
   - **Kết quả thực tế:** Thất bại **10/10** lượt trên FreeLLMAPI — câu đầu tiên bị `APITimeoutError` (>45s) rồi `500 InternalServerError` (42.4s), 9 câu tiếp theo bị `429 RateLimitError`. **Không phù hợp** làm model mặc định hoặc dự phòng trên gateway hiện tại.
5. **Nhóm `gemini-3.5-flash`, `gemini-3.6-flash`, `gemini-3.7-flash`, `gemini-3.8-flash`:**
   - **Kết quả thực tế:** Cả 4 mô hình đều đạt **0/10** lượt thành công trên FreeLLMAPI tại thời điểm kiểm thử (`3.5` / `3.6` / `3.7` trả lỗi `500 InternalServerError`, `3.8` trả `429 RateLimitError` ngay từ yêu cầu đầu tiên). Không đưa vào danh sách vận hành chính thức.

---

## 4. Quyết định lựa chọn mô hình (T3.13 & `DEC-006`)

Từ số liệu thực tế trên, **không nên phụ thuộc vào 1 model đơn lẻ** trên FreeLLMAPI do giới hạn RPM (`429 RateLimitError`). Cấu hình tối ưu cho chức năng **Metadata Suggestion** là:

| Vai trò | Mô hình được chọn | Căn cứ lựa chọn |
|---|---|---|
| **Model mặc định (`LLM_MODEL`)** | **`gpt-oss-120b`** *(hoặc `auto:default` khi muốn để gateway tự cân bằng tải)* | Tốc độ trung bình nhanh nhất (`2.20s`), ổn định nhất (`6/10` burst), đạt 100% JSON & Schema v1 trên 6/6 lĩnh vực IT thử nghiệm. |
| **Model dự phòng 1 (`LLM_FALLBACK_MODELS[0]`)** | **`qwen3.8-27b`** | Chất lượng từ khóa/rubric tiếng Việt tự nhiên nhất, nhanh (`2.49s`), ít token (`815`), tự động thay thế ngay khi model chính chạm `429` hoặc timeout. |
| **Model dự phòng 2 (`LLM_FALLBACK_MODELS[1]`)** | **`gemini-2.5-flash`** | Đa dạng nhà cung cấp (Google), chất lượng tiếng Việt tốt, ít token nhất (`782`), làm lớp bảo vệ cuối cùng khi cả 2 model trên quá tải. |

**Gợi ý cấu hình trong `ai/.env`:**
```env
LLM_MODEL=gpt-oss-120b
LLM_FALLBACK_MODELS=qwen3.8-27b,gemini-2.5-flash
```
*(Hoặc giữ `LLM_MODEL=auto:default` và `LLM_FALLBACK_MODELS=gpt-oss-120b,qwen3.8-27b,gemini-2.5-flash`.)*
