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
