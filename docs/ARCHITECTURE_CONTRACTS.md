# ARCHITECTURE CONTRACTS — Nguồn sự thật chung (Single Source of Truth)

> **Trạng thái tệp:** VÙNG KHÓA (Shared Contract). Chỉ được chỉnh sửa khi người dùng phê duyệt rõ ràng.

---

## 1. Kiến trúc tổng thể & Ranh giới sở hữu

```text
Next.js (Frontend)
      |  Public REST API (JWT)
      v
Spring Boot (Core Backend — Java 21) <---> MySQL 8.x (smart_interview_db)
      |  Internal REST API (Service Token / API Key)
      v
FastAPI (AI Service — Python)
```

| Thành phần | Trách nhiệm chính | Không được làm |
|---|---|---|
| **Frontend (Next.js)** | Giao diện người dùng, gọi API tới Spring Boot | Không gọi trực tiếp FastAPI hoặc MySQL |
| **Core Backend (Spring Boot)** | Auth/JWT, phân quyền, CRUD nghiệp vụ, lưu MySQL, orchestration session, Admin duyệt câu hỏi | Không chạy model AI nặng trực tiếp trong JVM |
| **AI Service (FastAPI)** | CV Parsing, Question Embedding/Duplicate/Scoring, Personalization, ASR (PhoWhisper), Audio Analysis (Librosa), Answer Evaluation, Report Insights | Không ghi trực tiếp MySQL; không xử lý Auth người dùng; không tự quyết định câu hỏi nào `ACTIVE` |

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

---

## 3. Điểm cần đồng bộ với Database MySQL (`database/init.sql`)

Hiện có **2 điểm lệch giữa `database/init.sql` và đặc tả mới** (cần thống nhất giữa Backend Agent và người dùng trước khi làm module `question` & `evaluation`):

1. **Bảng `questions`**:
   - Schema v1 & đặc tả: 1 câu hỏi có thể thuộc nhiều vị trí/chủ đề (`position_ids`, `topic_ids` → quan hệ N–N).
   - `database/init.sql` hiện tại: quan hệ 1–N (`topic_id`, `position_id` nằm trực tiếp trong bảng `questions`).
2. **Bảng `evaluations`**:
   - Đặc tả & `DEC-003`: chấm theo `content_score`, `relevance_score`, `keyword_score`, `completeness_score`, `final_score` + `evidence`, `model_version`, `prompt_version`, `rubric_version`; tách riêng chỉ số âm thanh; **không** dùng `personality_label`.
   - `database/init.sql` hiện tại: còn các cột cũ (`politeness_score`, `positivity_score`, `coherence_score`, `personality_label`).

---

## 4. Internal API Contract: Spring Boot ↔ FastAPI (`DRAFT`)

*(Chưa chốt chi tiết payload; sẽ chuyển sang `LOCKED` từng endpoint khi triển khai Tuần 3–8.)*

| Method | Endpoint | Mục đích | Trạng thái |
|---|---|---|---|
| `GET` | `/internal/v1/health` | Health check & phiên bản service | `DRAFT` |
| `POST` | `/internal/v1/cv/parse` | Phân tích CV PDF | `DRAFT` |
| `POST` | `/internal/v1/questions/embed` | Tạo vector embedding cho câu hỏi | `DRAFT` |
| `POST` | `/internal/v1/questions/detect-duplicates` | Cảnh báo câu hỏi gần trùng | `DRAFT` |
| `POST` | `/internal/v1/questions/score-candidates` | Tính điểm xếp hạng candidate questions | `DRAFT` |
| `POST` | `/internal/v1/questions/personalize` | Sinh 1–2 câu cá nhân hóa từ CV | `DRAFT` |
| `POST` | `/internal/v1/speech/transcribe` | Speech-to-Text (PhoWhisper) | `DRAFT` |
| `POST` | `/internal/v1/audio/analyze` | Trích xuất đặc trưng âm thanh (Librosa) | `DRAFT` |
| `POST` | `/internal/v1/answers/evaluate` | Chấm điểm transcript theo rubric | `DRAFT` |
| `POST` | `/internal/v1/reports/insights` | Sinh nhận xét/đề xuất từ kết quả đã chấm | `DRAFT` |

### Quy ước giao tiếp chung (`DRAFT`)
- Header nội bộ: `X-Internal-Api-Key` (hoặc service token) và `X-Correlation-Id` để truy vết log xuyên suốt 2 service.
- Không truyền đường dẫn tuyệt đối của máy host giữa Spring Boot và FastAPI; dùng file upload nội bộ hoặc storage reference.
- Mọi response từ pipeline AI bắt buộc trả kèm metadata phiên bản: `model_version`, `pipeline_version`, `prompt_version` (nếu dùng LLM), `rubric_version` (nếu chấm điểm).
