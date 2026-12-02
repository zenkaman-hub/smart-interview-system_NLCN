# DECISION LOG — Nhật ký các quyết định đã chốt (ADR rút gọn)

> Mục đích: Ghi lại các quyết định kiến trúc/thiết kế đã được người dùng phê duyệt để các Agent ở phiên sau hiểu **tại sao** hệ thống làm như vậy và không tự ý sửa ngược lại.

---

### DEC-001 — Ranh giới sở hữu dữ liệu Question Bank & Database
- **Ngày:** 2026-12-01
- **Trạng thái:** LOCKED
- **Quyết định:** Spring Boot + MySQL (`smart_interview_db`) là nguồn sự thật (Source of Truth) duy nhất cho dữ liệu nghiệp vụ và Question Bank khi tích hợp. Python AI Service không tạo database nghiệp vụ riêng; trong giai đoạn xây dựng AI trước, Question Bank được soạn và kiểm duyệt dưới dạng JSONL trong `ai/datasets/question_bank/` rồi export/import sang MySQL.
- **Lý do:** Tránh 2 backend cùng ghi 2 bản Question Bank gây lệch dữ liệu.

---

### DEC-002 — Chốt Question Schema v1 & Taxonomy dạng dữ liệu
- **Ngày:** 2026-12-01
- **Trạng thái:** LOCKED
- **Quyết định:**
  - Chuẩn hóa Question Schema v1 tại `ai/datasets/question_bank/schemas/question.schema.v1.json` (19 trường, dùng `question_text` thay vì `text`, có `schema_version`, `cognitive_level`, `source`, `source_license`, `review_notes`).
  - Tách danh mục IT (8 `fields`, 27 `positions`, 58 `topics`) ra tệp dữ liệu `ai/datasets/question_bank/schemas/taxonomy.v1.json`; không hardcode toàn bộ vị trí/chủ đề vào code Python.
  - Áp dụng quy tắc kiểm duyệt theo trạng thái: câu `APPROVED` bắt buộc có `core_concepts` (≥1), `expected_keywords` (≥1), `rubric_criteria` (≥2), `answer_outline` (≥15 ký tự); câu `REJECTED` bắt buộc có `review_notes`.
- **Lý do:** Đồng bộ với `PLAN.md` và cột `question_text` của MySQL, đảm bảo chất lượng câu hỏi trước khi đưa vào sử dụng và dễ mở rộng taxonomy.

---

### DEC-003 — Ranh giới đánh giá Audio & Answer Evaluation
- **Ngày:** 2026-12-01
- **Trạng thái:** LOCKED
- **Quyết định:**
  - Audio Analysis (Librosa) chỉ đo các chỉ số trình bày (duration, WPM, pause/silence, pitch/energy statistics); **không** suy luận tính cách hay độ trung thực (`personality_label`).
  - Tách nhóm điểm nội dung (rubric + evidence từ transcript) khỏi chỉ số âm thanh.
- **Lý do:** Đảm bảo tính khoa học, minh bạch và tránh suy diễn thiếu cơ sở từ tín hiệu giọng nói.

---

### DEC-004 — Quy trình làm việc nhiều Agent
- **Ngày:** 2026-12-02
- **Trạng thái:** LOCKED
- **Quyết định:** Mọi Agent phải tuân thủ `docs/AGENT_PLAYBOOK.md`, trình bày phương án và chờ người dùng phê duyệt trước khi tạo/sửa file lớn hoặc thay đổi contract. Tất cả tệp handover đặt tập trung trong `docs/handover/`.
- **Lý do:** Tránh xung đột giữa nhiều phiên Agent và giúp người dùng kiểm soát 100% kiến trúc cũng như mã nguồn dự án.

---

### DEC-005 — Luồng đóng góp câu hỏi cộng đồng, AI gợi ý metadata và kiểm duyệt
- **Ngày:** 2026-12-02
- **Trạng thái:** LOCKED
- **Quyết định:**
  - Mọi người dùng đã đăng ký tài khoản đều có quyền gửi câu hỏi đóng góp.
  - Người dùng nhập `question_text`, `topic`, `position`; FastAPI gợi ý các trường metadata còn thiếu (qua **Metadata Suggestion Service** tách biệt khỏi `EmbeddingService`), và người dùng **bắt buộc xác nhận hoặc chỉnh sửa từng trường** trước khi gửi.
  - Câu hỏi gửi lên có trạng thái `PENDING_REVIEW`; chỉ người có quyền kiểm duyệt mới được `APPROVED` hoặc `REJECTED` (người đóng góp không được tự duyệt câu hỏi của mình).
  - MySQL/Spring Boot lưu cả `suggested_metadata` (gốc do AI đề xuất, không ghi đè mất), `confirmed_metadata` (người dùng xác nhận), thông tin người duyệt, ghi chú, thời gian và lịch sử kiểm duyệt.
  - Chỉ câu hỏi `APPROVED` mới được đưa vào Question Bank chính thức, đồng bộ/cập nhật embedding index và được Question Selector sử dụng.
  - AI không tự xác nhận thay người dùng, không tự duyệt và không tự xóa câu hỏi bị nghi trùng (similarity chỉ là cảnh báo).
- **Lý do:** Mở rộng Question Bank có kiểm soát chất lượng, giữ dấu vết kiểm duyệt minh bạch và giữ vững Spring Boot + MySQL là nguồn sự thật duy nhất.

---

### DEC-006 — Kiến trúc tích hợp LLM qua `LLMClient` Adapter và `FreeLLMAPI` Gateway
- **Ngày:** 2026-12-02
- **Trạng thái:** LOCKED
- **Quyết định:**
  - Tách biệt hoàn toàn lớp gọi LLM khỏi nghiệp vụ chính qua một `LLMClient`/provider adapter trong FastAPI, cấu hình bằng biến môi trường `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` (giao diện tương thích OpenAI) để thay đổi giữa FreeLLMAPI, Gemini, OpenRouter hoặc provider khác mà không sửa logic nghiệp vụ.
  - Dùng **FreeLLMAPI** làm gateway định tuyến/thử nghiệm nhiều model từ Tuần 3, nhưng không phụ thuộc tuyệt đối vào một model miễn phí duy nhất cho production; bắt buộc có timeout, retry có giới hạn, fallback và ghi log an toàn (log provider/model/latency/status, tuyệt đối không log API key hoặc dữ liệu nhạy cảm).
  - Giao tiếp API giữa Next.js ↔ Spring Boot ↔ FastAPI luôn giữ chuẩn **JSON**; các tối ưu như **Prompt Caching** (cho phần prompt tĩnh: system prompt, taxonomy, schema) chỉ bật khi provider hỗ trợ, **TOON format** chỉ thử nghiệm ở lớp giao tiếp với LLM sau khi có luồng cơ bản, **DSPy** để từ Tuần 4/giai đoạn đánh giá, còn **Distill** chưa là thành phần bắt buộc.
  - Giữ ranh giới: `multilingual-e5-base` đảm nhiệm embedding/duplicate detection, không thay thế LLM sinh nội dung; đầu ra LLM bắt buộc validate bằng JSON Schema/Pydantic và chỉ mang tính đề xuất.
- **Lý do:** Giảm rủi ro phụ thuộc một nhà cung cấp LLM, kiểm soát chi phí/quota khi thử nghiệm và đảm bảo tính kiểm chứng được trên nhiều model.

---

### DEC-007 — Kiến trúc Pipeline chấm điểm Hybrid & 3 khối đánh giá câu trả lời
- **Ngày:** 2026-12-02
- **Trạng thái:** LOCKED
- **Quyết định:**
  - **Cấu trúc đầu ra 3 khối tách biệt** cho mỗi câu trả lời:
    1. **Điểm chuyên môn (Content Evaluation):** `content_score`, `relevance_score`, `keyword_score`, `completeness_score`, `final_score` (thang `0–100`), kèm `concept_checks` (`COVERED` / `PARTIAL` / `MISSING` đối chiếu với `core_concepts` sẵn có của câu hỏi — không phụ thuộc thứ tự trình bày), `evidence` trích từ transcript, `strengths`, `improvements`.
    2. **Chỉ số trình bày (Delivery Metrics — tách riêng, không trộn vào điểm chuyên môn):** tốc độ nói (WPM), số lần/thời lượng ngập ngừng dài, mật độ từ đệm (*"à, ờm, thì là"*), độ biến thiên âm lượng/ngữ điệu (từ Librosa + Transcript).
    3. **Nhận xét giao tiếp & thái độ chuyên nghiệp (Communication Feedback — tách riêng):** đánh giá độ mạch lạc, cấu trúc trình bày, ngôn ngữ lịch sự/cầu thị dựa trên transcript có `evidence`; **tuyệt đối giữ `DEC-003` — không suy diễn tính cách (`personality_label`)**.
  - **Nguyên tắc chấm Hybrid & Deterministic:**
    - Có **Pre-check Gate bằng Python** trước khi gọi LLM (transcript rỗng hoặc quá ngắn → `0 điểm`; bọc transcript tránh prompt injection).
    - Dùng `multilingual-e5-base` đo nhanh độ bám đề làm tín hiệu phụ.
    - Tách tối thiểu **2 rubric template** cho câu hỏi chính: `technical-v1` (Technical/System Design/Problem Solving/Deep Dive) và `behavioral-v1` theo khung STAR (Behavioral/Experience/Scenario), điều chỉnh kỳ vọng theo `level`; riêng câu hỏi đào sâu đi kèm (`follow_up_questions`) dùng rubric rút gọn **`follow_up-v1`** (3 tiêu chí: `Relevance` 30%, `Accuracy` 40%, `Depth` 30% trên thang `0–4` → `0–100`, nhận ngữ cảnh câu chính + follow-up, không trộn làm lệch điểm trung bình các câu chính).
    - Prompt chấm điểm áp dụng quy tắc **ASR-tolerant** (không trừ điểm lỗi chính tả/phiên âm thuật ngữ IT từ PhoWhisper), `temperature = 0`, chấm từng tiêu chí theo **thang rời rạc `0–4`** sau khi kiểm đếm `core_concepts`.
    - **Python tự validate JSON (Pydantic), quy đổi `0–4` → `0–100` và tự tính `final_score` theo công thức trọng số** (không để LLM tự cộng).
- **Lý do:** Tăng độ ổn định điểm giữa các lần chạy và các model LLM khác nhau, tránh điểm ảo, chống trừ điểm oan do lỗi ASR, đồng thời cung cấp phản hồi toàn diện về trình bày/giao tiếp nhưng vẫn chặt chẽ về mặt khoa học.

---

### DEC-008 — Chế độ Buổi phỏng vấn tự tạo (Custom Interview Session — Cách A)
- **Ngày:** 2026-12-02
- **Trạng thái:** LOCKED
- **Quyết định:**
  - Hỗ trợ chế độ buổi phỏng vấn riêng (`session_mode = CUSTOM`, song song với `STANDARD` dùng Question Bank), trong đó người dùng **tự nhập danh sách câu hỏi riêng** (Cách A).
  - Với mỗi câu hỏi người dùng nhập, hệ thống tái sử dụng **Metadata Suggestion Service** (`POST /api/v1/questions/suggest-metadata`) để AI gợi ý nhanh `core_concepts`, `rubric_criteria`, `answer_outline` tạm thời cho phiên phỏng vấn đó; người dùng có thể xem/chỉnh sửa trước khi bắt đầu.
  - Phiên phỏng vấn riêng chạy lại **100% pipeline ASR + Audio Analysis + Answer Evaluation (`DEC-007`)**.
  - **Ranh giới dữ liệu bắt buộc (`DEC-005`):** Câu hỏi tự tạo **chỉ lưu dạng snapshot trong `session_questions`** (`question_id = NULL`, kèm `question_snapshot` JSON), **tuyệt đối không** đưa vào bảng `questions` chính thức và **không** đưa vào vector index chung. Nếu người dùng muốn chia sẻ, phải đi qua luồng đóng góp cộng đồng `PENDING_REVIEW` riêng.
  - **Thứ tự triển khai:** Chừa sẵn cột hỗ trợ trong `database/init.sql` (`session_mode`, `question_id` nullable, `question_snapshot`) ngay khi chốt DB; triển khai UI/API cho chế độ `CUSTOM` sau khi hoàn thành luồng phỏng vấn chuẩn (`STANDARD`).
- **Lý do:** Tăng tính linh hoạt cho người dùng luyện phỏng vấn theo bộ câu hỏi riêng mà không làm bẩn Question Bank, không phá vỡ kiến trúc và không gây phình phạm vi giai đoạn MVP.
