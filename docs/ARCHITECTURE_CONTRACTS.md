# ARCHITECTURE CONTRACTS — Nguồn sự thật chung (Single Source of Truth)

> **Trạng thái tệp:** VÙNG KHÓA (Shared Contract). Chỉ được chỉnh sửa khi người dùng phê duyệt rõ ràng.

---

## 1. Kiến trúc tổng thể & Ranh giới sở hữu

```text
Next.js (Frontend)
      |  Public REST API (JWT, JSON)
      v
Spring Boot (Core Backend — Java 21) <---> MySQL 8.x (smart_interview_db)
      |  Internal REST API (Service Token / API Key, JSON)
      v
FastAPI (AI Service — Python)
      |  LLMClient Adapter (OpenAI-compatible)
      v
FreeLLMAPI Gateway (hoặc Gemini / OpenRouter / provider khác)
```

| Thành phần | Trách nhiệm chính | Không được làm |
|---|---|---|
| **Frontend (Next.js)** | Giao diện người dùng (gồm đóng góp câu hỏi, xác nhận từng trường metadata, theo dõi trạng thái), gọi API tới Spring Boot | Không gọi trực tiếp FastAPI hoặc MySQL trong luồng thông thường |
| **Core Backend (Spring Boot)** | Auth/JWT, phân quyền, tiếp nhận đóng góp, CRUD nghiệp vụ, lưu MySQL, quản lý kiểm duyệt & Question Bank chính thức, đồng bộ embedding index sau khi duyệt, orchestration session | Không chạy model AI nặng trực tiếp trong JVM |
| **AI Service (FastAPI)** | Đề xuất metadata (`Metadata Suggestion`), CV Parsing, Question Embedding/Duplicate/Scoring, Personalization, ASR (PhoWhisper), Audio Analysis (Librosa), Answer Evaluation, Report Insights | Không ghi trực tiếp MySQL; không xử lý Auth người dùng; không tự xác nhận/duyệt câu hỏi; không tự xóa câu nghi trùng |

---

## 2. Data Contracts đã chốt (LOCKED)

### 2.1. Question Bank Schema v1 (`LOCKED`)
- **JSON Schema:** `ai/datasets/question_bank/schemas/question.schema.v1.json` (`schema_version = "1.0.0"`)
- **Taxonomy v1:** `ai/datasets/question_bank/schemas/taxonomy.v1.json` (`taxonomy_version = "1.0.0"`, gồm 8 `fields`, 27 `positions`, 58 `topics`)
- **Bản ghi mẫu:** `ai/datasets/question_bank/schemas/question.example.v1.jsonl`
- **Các Enum chuẩn:**
  - `question_type`: `TECHNICAL`, `BEHAVIORAL`, `EXPERIENCE`, `SCENARIO`, `PROBLEM_SOLVING`, `SYSTEM_DESIGN`, `DEEP_DIVE`
  - `difficulty`: `EASY`, `MEDIUM`, `HARD`
  - `applicable_levels`: `INTERN`, `FRESHER`, `JUNIOR`, `MIDDLE`, `SENIOR`
  - `cognitive_level`: `REMEMBER`, `UNDERSTAND`, `APPLY`, `ANALYZE`, `EVALUATE`, `CREATE`
  - `review_status`: `DRAFT`, `PENDING_REVIEW`, `APPROVED`, `REJECTED`

### 2.2. Question Contribution & Moderation Data Contract (`LOCKED` — theo `DEC-005`)
MySQL (qua Spring Boot) lưu câu hỏi chính thức, câu hỏi đóng góp và lịch sử kiểm duyệt. Bản ghi đóng góp tối thiểu cần lưu:
- Nội dung câu hỏi (`question_text`), `topic`, `position` và `contributor_id`.
- `suggested_metadata`: metadata gốc do AI đề xuất (**không ghi đè mất**).
- `confirmed_metadata`: metadata người dùng đã xác nhận/chỉnh sửa từng trường trước khi gửi.
- `status`: `PENDING_REVIEW`, `APPROVED` hoặc `REJECTED` (người đóng góp không được tự duyệt).
- Thông tin người duyệt (`reviewer_id`), ghi chú (`review_notes`), thời gian kiểm duyệt và lịch sử kiểm duyệt.
- Khi `APPROVED`: Spring Boot đưa câu hỏi vào Question Bank chính thức và kích hoạt đồng bộ/cập nhật embedding index. Chỉ câu `APPROVED` mới được Question Selector sử dụng.

### 2.3. Answer Evaluation & 3-Block Feedback Contract (`LOCKED` — theo `DEC-003`, `DEC-007`)
Mỗi kết quả chấm câu trả lời gồm **3 khối tách biệt** (không trộn chỉ số trình bày hay giao tiếp vào điểm chuyên môn; không suy diễn `personality_label`):
1. **Điểm chuyên môn:** `content_score`, `relevance_score`, `keyword_score`, `completeness_score`, `final_score` (`0–100`), kèm `concept_checks` (`COVERED` / `PARTIAL` / `MISSING` theo `core_concepts` sẵn có), `evidence` trích từ transcript, `strengths`, `improvements`.
2. **Chỉ số trình bày (Delivery Metrics):** WPM, số lần/độ dài ngập ngừng, mật độ từ đệm, thống kê năng lượng/ngữ điệu (Librosa + Transcript).
3. **Nhận xét giao tiếp & mạch lạc (Communication Feedback):** cấu trúc trình bày, độ mạch lạc, thái độ giao tiếp chuyên nghiệp (dựa trên transcript có `evidence`).

**Quy tắc tính điểm bắt buộc:** Pre-check Gate (Python) → Semantic check (`multilingual-e5-base`) → LLM chấm theo rubric (`technical-v1` / `behavioral-v1` STAR cho câu chính, `follow_up-v1` rút gọn 3 tiêu chí Relevance/Accuracy/Depth cho câu follow-up và không trộn vào điểm trung bình câu chính; `temperature = 0`, ASR-tolerant, thang rời rạc `0–4`) → Python quy đổi `0–100` và tự tính `final_score` theo trọng số. Report Insights chỉ diễn giải, không sửa điểm.

### 2.4. Custom Interview Session Contract (`LOCKED` — theo `DEC-008`)
- Hỗ trợ `session_mode`: `STANDARD` (dùng Question Bank) và `CUSTOM` (người dùng tự nhập câu hỏi riêng — Cách A).
- Trong chế độ `CUSTOM`: tái sử dụng `POST /api/v1/questions/suggest-metadata` để sinh nhanh `core_concepts`, `rubric_criteria`, `answer_outline` tạm cho từng câu → người dùng xác nhận/sửa → chấm điểm theo đúng `DEC-007`.
- Câu hỏi tự tạo **chỉ lưu dạng snapshot** trong `session_questions` (`question_id = NULL`), **không** ghi vào bảng `questions` chính thức và **không** đồng bộ vào vector index chung.

---

## 3. Điểm cần đồng bộ với Database MySQL (`database/init.sql`)

Hiện có **4 điểm cần đồng bộ giữa `database/init.sql` và đặc tả mới** (cần thống nhất giữa Backend Agent và người dùng trước khi làm module `question`, `interview` & `evaluation`):

1. **Bảng `questions`**:
   - Schema v1 & đặc tả: 1 câu hỏi có thể thuộc nhiều vị trí/chủ đề (`position_ids`, `topic_ids` → quan hệ N–N).
   - `database/init.sql` hiện tại: quan hệ 1–N (`topic_id`, `position_id` nằm trực tiếp trong bảng `questions`).
2. **Bảng `evaluations`**:
   - Đặc tả & `DEC-003`: chấm theo `content_score`, `relevance_score`, `keyword_score`, `completeness_score`, `final_score` + `evidence`, `model_version`, `prompt_version`, `rubric_version`; tách riêng chỉ số âm thanh; **không** dùng `personality_label`.
   - `database/init.sql` hiện tại: còn các cột cũ (`politeness_score`, `positivity_score`, `coherence_score`, `personality_label`).
3. **Bảng đóng góp & lịch sử kiểm duyệt câu hỏi (`DEC-005`)**:
   - Cần bổ sung bảng lưu câu hỏi đóng góp (`contributor_id`, `suggested_metadata`, `confirmed_metadata`, `status`, thông tin duyệt) và bảng lịch sử kiểm duyệt vào `database/init.sql`.
4. **Bảng `interview_sessions` & `session_questions` (`DEC-008` & Personalized Questions)**:
   - Bổ sung `session_mode` (`STANDARD` / `CUSTOM`) ở `interview_sessions`; cho phép `question_id` là `NULL` và bổ sung cột `question_snapshot` (JSON chứa nội dung câu hỏi + `core_concepts` + `rubric_criteria` + `answer_outline`) ở `session_questions`.

---

## 4. Internal API Contract: Spring Boot ↔ FastAPI (`DRAFT`)

*(Trình duyệt không gọi trực tiếp FastAPI; mọi yêu cầu đi qua Spring Boot. Các endpoint sẽ chuyển sang `LOCKED` khi chốt payload chi tiết.)*

### 4.1. Nhóm Endpoint Tuần 3 — Question Bank, Embedding & Metadata Suggestion (`DRAFT`)

| Method | Endpoint | Chức năng | Trạng thái |
|---|---|---|---|
| `GET` | `/health` | Kiểm tra trạng thái & phiên bản AI Service | `DRAFT` |
| `POST` | `/api/v1/embeddings` | Tạo vector embedding (`multilingual-e5-base`) | `DRAFT` |
| `POST` | `/api/v1/embeddings/index/sync` | Đồng bộ/cập nhật vector câu hỏi `APPROVED` vào embedding index (`DEC-005`) | `DRAFT` |
| `POST` | `/api/v1/questions/duplicates` | Tìm top-k câu hỏi tương tự kèm similarity score | `DRAFT` |
| `POST` | `/api/v1/questions/suggest-metadata` | Đề xuất metadata từ câu hỏi + topic + position (LLM/generator tách riêng khỏi EmbeddingService, validate bằng Pydantic) | `DRAFT` |

### 4.2. Nhóm Endpoint Tuần 4–8 — Selector, CV, Speech & Evaluation (`DRAFT`)

| Method | Endpoint | Mục đích | Trạng thái |
|---|---|---|---|
| `POST` | `/api/v1/cv/parse` | Phân tích CV (PDF/DOCX) thành profile có cấu trúc | `DRAFT` |
| `POST` | `/api/v1/cv/personalization` | Tạo dữ liệu cá nhân hóa có cấu trúc (`cv_skills`, `focus_keywords`, `suggested_topics`, `skill_gaps`) từ CV + JD + vị trí cho Question Selector | `DRAFT` |
| `POST` | `/api/v1/questions/score-candidates` | Tính điểm xếp hạng candidate questions | `DRAFT` |
| `POST` | `/api/v1/questions/personalize` | *(Mở rộng tùy chọn sau)* Sinh 1–2 câu hỏi snapshot từ dự án trong CV | `DRAFT` |
| `POST` | `/api/v1/speech/transcribe` | Speech-to-Text (`openai/whisper-medium` mặc định, hỗ trợ đổi sang `vinai/PhoWhisper-small` / `openai/whisper-small` qua `ASR_MODEL`) | `DRAFT` |
| `POST` | `/api/v1/audio/analyze` | Trích xuất đặc trưng âm thanh (Librosa + VAD + Filler words) | `DRAFT` |
| `POST` | `/api/v1/audio/process` | Pipeline gộp 1 lần upload: Preprocess + ASR + VAD + Audio Analysis + Filler words | `DRAFT` |
| `POST` | `/api/v1/answers/evaluate` | Chấm điểm transcript theo rubric | `DRAFT` |
| `POST` | `/api/v1/reports/insights` | Sinh nhận xét/đề xuất từ kết quả đã chấm | `DRAFT` |

### Quy ước giao tiếp chung (`DRAFT`)
- Header nội bộ: `X-Internal-Api-Key` (hoặc service token) và `X-Correlation-Id` để truy vết log xuyên suốt 2 service.
- Toàn bộ API giữa Next.js, Spring Boot và FastAPI luôn dùng chuẩn **JSON** (nếu thử nghiệm TOON format thì chỉ chuyển đổi nội bộ tại lớp `LLMClient`).
- Không truyền đường dẫn tuyệt đối của máy host giữa Spring Boot và FastAPI; dùng file upload nội bộ hoặc storage reference.
- Mọi response từ pipeline AI bắt buộc trả kèm metadata phiên bản: `model_version`, `pipeline_version`, `prompt_version` (nếu dùng LLM), `rubric_version` (nếu chấm điểm).

### Quy ước tích hợp LLM (`DEC-006`)
- Cấu hình qua biến môi trường: `LLM_BASE_URL` (mặc định FreeLLMAPI Docker local `http://localhost:3001/v1`), `LLM_API_KEY`, `LLM_MODEL` (VD `auto:default` hoặc tên model cụ thể khi benchmark) thông qua `LLMClient` adapter (tương thích OpenAI, có thể đổi sang Gemini/OpenRouter không cần sửa nghiệp vụ).
- Bắt buộc có `timeout` (khuyến nghị `45s`), `retry` giới hạn (`2`), `max_tokens` hợp lý cho từng tác vụ và cơ chế `fallback`; ghi log `provider`/`model`/`latency`/`status`, **không** ghi API key hoặc dữ liệu nhạy cảm vào log.
- Tối ưu token ngay từ thiết kế prompt: sắp xếp **Tĩnh trước (system prompt, schema, quy tắc) – Động sau (câu hỏi/transcript)** để tận dụng Prompt Caching; áp dụng **Dynamic Context** (chỉ truyền enum/phần taxonomy liên quan thay vì nhét nguyên `taxonomy.v1.json`); đặt `temperature = 0` cho tác vụ trích xuất/chấm điểm.
- Đầu ra LLM luôn được kiểm tra lại bằng JSON Schema / Pydantic trước khi trả về Spring Boot.
