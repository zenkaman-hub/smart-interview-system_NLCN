# CHƯƠNG 3. THIẾT KẾ VÀ CÀI ĐẶT HỆ THỐNG

Chương này trình bày chi tiết kiến trúc hệ thống, thiết kế giao tiếp API, lược đồ cơ sở dữ liệu MySQL, các pipeline trí tuệ nhân tạo, giao diện người dùng Next.js và các cơ chế bảo đảm độ tin cậy, bảo mật, truy vết cho hệ thống Smart Interview.

---

## 3.1. Kiến trúc tổng quát và giao tiếp hệ thống

### 3.1.1. Kiến trúc 3 tầng và ranh giới sở hữu

Hệ thống Smart Interview được thiết kế theo kiến trúc 3 tầng tách biệt giữa tầng trình diễn (Frontend Next.js), tầng nghiệp vụ lõi (Core Backend Spring Boot — Java 21) kết hợp cơ sở dữ liệu MySQL 8.x (`smart_interview_db`), và tầng xử lý trí tuệ nhân tạo nội bộ (AI Service FastAPI — Python). Luồng tương tác và ranh giới sở hữu giữa các thành phần được thể hiện ở Hình 3.1.

> **[CHÈN HÌNH 3.1: Kiến trúc tổng quát 3 tầng của hệ thống Smart Interview]**
*Hình 3.1. Kiến trúc tổng quát 3 tầng của hệ thống Smart Interview*

Kiến trúc trong Hình 3.1 đảm bảo Spring Boot cùng MySQL là nguồn sự thật duy nhất (*Single Source of Truth*) cho toàn bộ dữ liệu nghiệp vụ, trong khi FastAPI vận hành như một dịch vụ tính toán phi trạng thái về mặt nghiệp vụ. Việc tách lớp `LLMClient` adapter chuẩn OpenAI-compatible giúp hệ thống kết nối linh hoạt tới FreeLLMAPI Gateway, Gemini hoặc OpenRouter mà không cần thay đổi mã nguồn nghiệp vụ.

Ranh giới trách nhiệm và các giới hạn bắt buộc của từng thành phần được tổng hợp trong Bảng 3.1.

**Bảng 3.1. Vai trò và ranh giới của các thành phần trong kiến trúc**

| Thành phần | Công nghệ chính | Trách nhiệm cốt lõi | Giới hạn không được vi phạm |
|---|---|---|---|
| **Frontend** | Next.js (App Router), TypeScript, Tailwind CSS | Cung cấp giao diện người dùng (xác thực, khám phá/đóng góp câu hỏi, xác nhận metadata AI, quản lý CV, phỏng vấn giọng nói, báo cáo 3 khối, quản trị); gọi Public REST API tới Spring Boot. | Không gọi trực tiếp FastAPI hoặc truy cập MySQL trong luồng vận hành. |
| **Core Backend** | Spring Boot (Java 21), Spring Security, JPA/Hibernate | Xác thực JWT, phân quyền RBAC, CRUD nghiệp vụ, lưu trữ MySQL, quản lý quy trình kiểm duyệt câu hỏi, kích hoạt đồng bộ embedding index sau khi duyệt và điều phối phiên phỏng vấn. | Không nạp hoặc thực thi trực tiếp các mô hình AI nặng (Whisper, E5, Librosa) trong JVM. |
| **AI Service** | FastAPI (Python 3.11), PyTorch, Transformers, Librosa | Thực thi các pipeline AI: Embedding, phát hiện trùng lặp, gợi ý metadata, phân tích CV, chọn câu hỏi, ASR, phân tích âm thanh, chấm điểm 3 khối và sinh nhận xét tổng hợp. | Không ghi trực tiếp vào MySQL; không xử lý xác thực người dùng; không tự duyệt hoặc tự xóa câu hỏi nghi trùng. |
| **Cơ sở dữ liệu** | MySQL 8.x (`smart_interview_db`) | Lưu trữ bền vững toàn bộ 22 bảng dữ liệu người dùng, danh mục, câu hỏi, kiểm duyệt, cộng đồng, phiên phỏng vấn, kết quả chấm điểm và báo cáo. | Chỉ cho phép truy cập qua tầng Core Backend. |

Việc phân tách trách nhiệm theo Bảng 3.1 giúp giảm sự phụ thuộc chéo giữa mã nguồn Java và hệ sinh thái Python, đồng thời cho phép nâng cấp độc lập các mô hình AI hoặc mở rộng tài nguyên GPU mà không ảnh hưởng đến tầng nghiệp vụ.

---

### 3.1.2. Giao tiếp API công khai và nội bộ

Toàn bộ yêu cầu từ trình duyệt đi qua nhóm Public REST API của Spring Boot dưới tiền tố `/api/v1/*` sử dụng định dạng JSON và xác thực bằng JWT Bearer Token. Các cụm API chính tại Spring Boot bao gồm:

- **Xác thực và người dùng:** `AuthController`, `UserController` và `AdminUserController` quản lý đăng ký, đăng nhập, hồ sơ cá nhân và phân quyền tài khoản (`USER`, `ADMIN`).
- **Danh mục và ngân hàng câu hỏi:** `CatalogController`, `AdminCatalogController`, `AdminQuestionController`, `AdminReviewController` và `QuestionContributionController` phục vụ tra cứu taxonomy, đóng góp câu hỏi kèm metadata và kiểm duyệt.
- **Tương tác cộng đồng (`QuestionCommunityController`):** cung cấp các endpoint công khai cho câu hỏi đã duyệt gồm `GET /api/v1/questions/browse` (tìm kiếm theo từ khóa `q`, lọc theo `positionId`, `topicId`, `difficulty`, sắp xếp `sort` và phân trang), `GET /api/v1/questions/{questionId}`, cụm gắn sao kiểu GitHub (`GET`/`POST /api/v1/questions/{questionId}/star`) và cụm bình luận thảo luận (`GET`/`POST /api/v1/questions/{questionId}/comments`, `DELETE /api/v1/questions/{questionId}/comments/{commentId}`).
- **CV, phiên phỏng vấn, trả lời và báo cáo:** `CvController`, `InterviewSessionController`, `AnswerController`, `SessionEvaluationController`, `ReportController`, `DashboardController`, `ProgressController` và `HistoryController` điều phối trọn vẹn vòng đời phiên phỏng vấn.

Tại tầng giao tiếp nội bộ, Spring Boot gọi sang 13 endpoint của FastAPI (`GET /health` và 12 endpoint `/api/v1/*`). Mọi yêu cầu tới `/api/v1/*` đều bắt buộc đính kèm header `X-Internal-Api-Key` để xác thực liên dịch vụ và `X-Correlation-Id` để truy vết nhật ký xuyên suốt hai tiến trình. Toàn bộ phản hồi từ FastAPI được chuẩn hóa theo vỏ `ApiResponse[T]` (hoặc `ErrorResponse` khi có lỗi) và gắn kèm đối tượng `PipelineMeta` chứa `model_version`, `pipeline_version`, `prompt_version` và `rubric_version`. Danh mục đầy đủ các điểm giao tiếp nội bộ được liệt kê trong Bảng 3.2.

**Bảng 3.2. Danh mục các điểm giao tiếp nội bộ giữa Spring Boot và FastAPI**

| STT | Phương thức | Endpoint FastAPI | Chức năng chính |
|---:|---|---|---|
| 1 | `GET` | `/health` | Kiểm tra trạng thái hoạt động, phiên bản dịch vụ và thời gian chạy (không yêu cầu API key). |
| 2 | `POST` | `/api/v1/embeddings` | Tạo vector embedding `multilingual-e5-base` chuẩn hóa L2 (`dim = 768`). |
| 3 | `POST` | `/api/v1/embeddings/index/sync` | Đồng bộ, cập nhật hoặc xóa vector của câu hỏi `APPROVED` trong chỉ mục cục bộ. |
| 4 | `POST` | `/api/v1/questions/duplicates` | Tìm Top-K câu hỏi tương tự kèm điểm cosine similarity (chỉ cảnh báo, không tự xóa). |
| 5 | `POST` | `/api/v1/questions/suggest-metadata` | Gợi ý 8 trường metadata chuẩn `Schema v1` cho luồng đóng góp và phiên `CUSTOM`. |
| 6 | `POST` | `/api/v1/questions/score-candidates` | Thực thi Question Selector v1 (0 token LLM, lọc cứng `APPROVED`, cân bằng độ khó và MMR). |
| 7 | `POST` | `/api/v1/cv/parse` | Đọc tệp CV (PDF/DOCX) trong RAM, phát hiện PDF scan, che PII và trích xuất hồ sơ JSON. |
| 8 | `POST` | `/api/v1/cv/personalization` | Tổng hợp dữ liệu cá nhân hóa từ CV và JD khớp trực tiếp đầu vào của Question Selector. |
| 9 | `POST` | `/api/v1/speech/transcribe` | Nhận dạng giọng nói tiếng Việt (`whisper-medium` mặc định), giữ nguyên transcript gốc và timestamps. |
| 10 | `POST` | `/api/v1/audio/analyze` | Trích xuất đặc trưng âm thanh khách quan (VAD, F0, RMS, WPM, tỷ lệ từ đệm). |
| 11 | `POST` | `/api/v1/audio/process` | Pipeline gộp 1 lần tải lên: tiền xử lý FFmpeg, ASR, VAD, Librosa và thống kê từ đệm. |
| 12 | `POST` | `/api/v1/answers/evaluate` | Chấm điểm lai 3 khối tách biệt (`DEC-007`), nhận trực tiếp `audio_metrics` từ `/audio/process`. |
| 13 | `POST` | `/api/v1/reports/insights` | Tổng hợp nhận xét và lộ trình ôn tập toàn phiên (Python bảo toàn điểm, LLM không sửa điểm). |

Để minh họa sự phối hợp giữa 3 tầng trong ca sử dụng cốt lõi của hệ thống, Hình 3.2 trình bày sơ đồ tuần tự từ lúc ứng viên thiết lập phiên phỏng vấn đến khi nhận báo cáo kết quả.

> **[CHÈN HÌNH 3.2: Sơ đồ tuần tự luồng thiết lập phiên phỏng vấn, xử lý giọng nói và chấm điểm]**
*Hình 3.2. Sơ đồ tuần tự luồng thiết lập phiên phỏng vấn, xử lý giọng nói và chấm điểm*

Sơ đồ tại Hình 3.2 cho thấy tệp âm thanh được gửi một lần duy nhất qua endpoint gộp `/api/v1/audio/process` nhằm loại bỏ chi phí truyền tải và giải mã lặp lại, sau đó kết quả transcript và `audio_metrics` được Spring Boot lưu MySQL trước khi chuyển sang bước chấm điểm `/api/v1/answers/evaluate`.

---

## 3.2. Thiết kế cơ sở dữ liệu và chuẩn hóa dữ liệu

### 3.2.1. Lược đồ cơ sở dữ liệu MySQL (`smart_interview_db`)

Cơ sở dữ liệu quan hệ `smart_interview_db` sử dụng bộ mã `utf8mb4` (collation `utf8mb4_unicode_ci`) và engine `InnoDB` gồm tổng cộng 22 bảng, được chuẩn hóa nhằm hỗ trợ đầy đủ quan hệ N–N của ngân hàng câu hỏi, quy trình kiểm duyệt, tương tác cộng đồng, hai chế độ phỏng vấn và lưu vết đánh giá 3 khối. Sơ đồ thực thể liên kết (ERD) tổng thể được bố trí tại Hình 3.3.

> **[CHÈN HÌNH 3.3: Sơ đồ thực thể liên kết (ERD) cơ sở dữ liệu smart_interview_db]**
*Hình 3.3. Sơ đồ thực thể liên kết (ERD) cơ sở dữ liệu `smart_interview_db`*

Các bảng dữ liệu trong Hình 3.3 được phân thành 5 phân nhóm nghiệp vụ rõ ràng như tổng hợp ở Bảng 3.3.

**Bảng 3.3. Nhóm các bảng dữ liệu chính trong hệ thống**

| Phân nhóm nghiệp vụ | Danh sách bảng thực tế (`database/init.sql`) | Vai trò lưu trữ chính |
|---|---|---|
| **Người dùng & Hồ sơ CV** (2 bảng) | `users`, `cvs` | Tài khoản, phân quyền (`USER`/`ADMIN`), mục tiêu cấp độ (`target_level`), tệp CV và kết quả trích xuất `parsed_profile` (JSON). |
| **Danh mục & Cấu hình** (6 bảng) | `fields`, `positions`, `topics`, `interview_topics`, `interview_types`, `interview_configs` | Hệ thống phân loại IT 3 cấp (8 lĩnh vực, 27 vị trí, 58 chủ đề), trọng số chủ đề theo vị trí và cấu hình phiên phỏng vấn. |
| **Ngân hàng câu hỏi, Kiểm duyệt & Cộng đồng** (6 bảng) | `questions`, `question_positions`, `question_topics`, `question_moderation_logs`, `question_stars`, `question_comments` | Câu hỏi chuẩn Schema v1, liên kết N–N với vị trí/chủ đề, lưu song song `suggested_metadata` và `confirmed_metadata`, nhật ký kiểm duyệt, lượt gắn sao (ràng buộc duy nhất theo cặp `question_id`, `user_id`) và bình luận cộng đồng. |
| **Điều phối phiên phỏng vấn** (3 bảng) | `interview_sessions`, `session_topic_distributions`, `session_questions` | Trạng thái phiên, chế độ `session_mode`, phân bổ số câu theo chủ đề, danh sách câu hỏi chính/đào sâu (`is_follow_up`) cùng điểm chọn lọc và `question_snapshot`. |
| **Trả lời, Phân tích & Đánh giá** (5 bảng) | `answers`, `transcripts`, `audio_analysis`, `evaluations`, `session_reports` | Âm thanh trả lời, văn bản gốc/chỉnh sửa, đặc trưng trình bày âm thanh, điểm chuyên môn 4 thành phần kèm `concept_checks`/`evidence`/nhận xét giao tiếp và báo cáo tổng hợp toàn phiên. |

Một điểm thiết kế quan trọng trong lược đồ Bảng 3.3 là cơ chế hỗ trợ đồng thời hai chế độ phỏng vấn thông qua cột `session_mode` (`STANDARD` hoặc `CUSTOM`) tại bảng `interview_sessions` và cặp cột `question_id` (cho phép `NULL`) cùng `question_snapshot` (kiểu `JSON`) tại bảng `session_questions`:

- **Chế độ `STANDARD`:** câu hỏi được chọn từ bảng `questions` (chỉ trạng thái `APPROVED`), liên kết qua `question_id` và đồng thời chụp lại siêu dữ liệu tại thời điểm phỏng vấn vào `question_snapshot` để bảo toàn tính nhất quán lịch sử nếu câu hỏi gốc được cập nhật về sau.
- **Chế độ `CUSTOM`:** ứng viên tự nhập danh sách câu hỏi riêng và xác nhận nhanh bộ metadata gợi ý từ AI; các câu hỏi này chỉ được lưu dạng snapshot trong `session_questions` với `question_id = NULL`, không ghi vào bảng `questions` chính thức và không đồng bộ vào chỉ mục vector dùng chung.

Ngoài ra, bảng `evaluations` loại bỏ hoàn toàn nhãn suy diễn tính cách (`personality_label`), lưu tách biệt 4 điểm thành phần (`content_score`, `relevance_score`, `keyword_score`, `completeness_score`), `final_score`, cờ `include_in_main_average` (tách riêng câu hỏi follow-up) cùng 4 trường phiên bản (`model_version`, `pipeline_version`, `prompt_version`, `rubric_version`) để đảm bảo khả năng kiểm toán.

---

### 3.2.2. Chuẩn hóa dữ liệu Question Bank (`Schema v1` và `Taxonomy v1`)

Dữ liệu ngân hàng câu hỏi được chuẩn hóa theo hai đặc tả khóa là `question.schema.v1.json` (`schema_version = "1.0.0"`) và `taxonomy.v1.json` (`taxonomy_version = "1.0.0"`). Bộ dữ liệu khởi tạo gồm 255 câu hỏi tiếng Việt phủ trên 8 lĩnh vực CNTT (`fields`), 27 vị trí nghề nghiệp (`positions`) và 58 chủ đề chuyên môn (`topics`), được kiểm định tự động bằng script `validate_question_bank.py` và xuất kèm mã băm SHA-256 trước khi nạp vào MySQL.

Mỗi bản ghi câu hỏi tuân thủ 5 tập giá trị Enum chuẩn sau:

- `question_type`: `TECHNICAL`, `BEHAVIORAL`, `EXPERIENCE`, `SCENARIO`, `PROBLEM_SOLVING`, `SYSTEM_DESIGN`, `DEEP_DIVE`.
- `difficulty`: `EASY`, `MEDIUM`, `HARD`.
- `applicable_levels`: mảng chứa một hoặc nhiều giá trị trong `INTERN`, `FRESHER`, `JUNIOR`, `MIDDLE`, `SENIOR`.
- `cognitive_level` (theo thang nhận thức Bloom): `REMEMBER`, `UNDERSTAND`, `APPLY`, `ANALYZE`, `EVALUATE`, `CREATE`.
- `review_status`: `DRAFT`, `PENDING_REVIEW`, `APPROVED`, `REJECTED`.

Bên cạnh các trường phân loại, mỗi câu hỏi bắt buộc lưu trữ các thuộc tính phục vụ chấm điểm trực tiếp gồm `core_concepts`, `expected_keywords`, `rubric_criteria` (tối thiểu 2 tiêu chí) và `answer_outline`, giúp pipeline chấm điểm vận hành nhất quán trên cả câu hỏi chuẩn và câu hỏi tự tạo.

---

## 3.3. Thiết kế và cài đặt các thành phần xử lý AI

### 3.3.1. Embedding, phát hiện trùng lặp và gợi ý Metadata (`DEC-005`)

Hệ thống sử dụng mô hình nhúng đa ngôn ngữ `intfloat/multilingual-e5-base` tạo vector đặc trưng 768 chiều (`dim = 768`) được chuẩn hóa L2, tuân thủ quy ước tiền tố `query:` cho văn bản truy vấn và `passage:` cho nội dung câu hỏi. Chỉ mục vector cục bộ (`LocalEmbeddingIndex`) chỉ đồng bộ các câu hỏi đã đạt trạng thái `APPROVED` thông qua endpoint `POST /api/v1/embeddings/index/sync` do Spring Boot kích hoạt sau bước phê duyệt.

Dịch vụ phát hiện trùng lặp (`DuplicateDetectionService`) tính toán độ tương đồng cosine giữa câu hỏi mới và chỉ mục `APPROVED`, trả về Top-K câu tương tự kèm 4 mức phân loại:

- `EXACT_OR_NEAR_DUPLICATE`: cosine similarity $\ge 0,90$.
- `HIGH_SIMILARITY`: cosine similarity trong khoảng $[0,85; 0,90)$ (ngưỡng bật cờ cảnh báo `has_duplicate_warning`).
- `MODERATE_SIMILARITY`: cosine similarity trong khoảng $[0,80; 0,85)$.
- `LOW_SIMILARITY`: cosine similarity $< 0,80$.

Cơ chế kiểm tra trùng lặp chỉ đóng vai trò cảnh báo hỗ trợ quản trị viên ra quyết định, tuyệt đối không tự động xóa hoặc từ chối câu hỏi đóng góp. Song song đó, endpoint `POST /api/v1/questions/suggest-metadata` (tách biệt hoàn toàn khỏi `EmbeddingService`) gọi LLM với ngữ cảnh động để đề xuất đúng 8 trường metadata bắt buộc được kiểm định chặt bằng Pydantic: `question_type`, `difficulty`, `applicable_levels`, `cognitive_level`, `core_concepts`, `expected_keywords`, `rubric_criteria` và `answer_outline`. Người đóng góp bắt buộc xem lại và xác nhận hoặc chỉnh sửa từng trường; hệ thống lưu song song cả `suggested_metadata` (gốc của AI) và `confirmed_metadata` (người dùng xác nhận) vào MySQL để phục vụ kiểm duyệt và truy vết.

---

### 3.3.2. Phân tích CV và trích xuất dữ liệu cá nhân hóa

Pipeline phân tích CV (`POST /api/v1/cv/parse`) tiếp nhận tệp `.pdf` hoặc `.docx` (giới hạn dung lượng tối đa 10 MB) và đọc toàn bộ dữ liệu trực tiếp trong bộ nhớ RAM mà không lưu trữ tệp CV lâu dài trên đĩa của AI Service. Đối với tệp PDF không trích xuất được văn bản (PDF dạng ảnh quét), hệ thống phát hiện sớm và trả mã lỗi chuẩn `CV_SCANNED_OR_UNREADABLE` để hướng dẫn người dùng tải tệp hợp lệ.

Trước khi gửi văn bản CV tới `LLMClient` (`temperature = 0`), tầng tiền xử lý thực hiện che giấu thông tin định danh cá nhân (PII) như địa chỉ email và số điện thoại, đồng thời áp dụng kỹ thuật cô lập văn bản đầu vào chống tấn công prompt injection. Hồ sơ JSON trích xuất sau đó được chuẩn hóa kỹ năng và ánh xạ về `taxonomy.v1.json`.

Ở bước kế tiếp (`POST /api/v1/cv/personalization`), hệ thống vận hành hoàn toàn bằng logic tất định trong Python (0 token LLM) để đối chiếu `parsed_cv`, `position_id`, `target_level` và nội dung mô tả công việc `jd_text` (nếu có). Đầu ra gồm các trường có cấu trúc `cv_skills`, `cv_summary`, `focus_keywords`, `matched_topics`, `suggested_topic_distribution`, `skill_gaps`, `topics_to_verify` và `project_probe_hints`, khớp trực tiếp với đầu vào của thuật toán chọn câu hỏi.

---

### 3.3.3. Thuật toán chọn câu hỏi (`Question Selector v1`)

Thuật toán `Question Selector v1` (`POST /api/v1/questions/score-candidates`) được thiết kế chạy hoàn toàn cục bộ với 0 token LLM nhằm đảm bảo độ trễ thấp, tính lặp lại và kiểm soát chặt chất lượng bộ đề. Quy trình gồm 5 bước nối tiếp như minh họa ở Hình 3.4:

1. **Lọc cứng (Hard Filter):** loại bỏ tuyệt đối 100% câu hỏi chưa đạt trạng thái `APPROVED` và các câu không phù hợp ràng buộc vị trí/danh sách loại trừ.
2. **Truy xuất vector cục bộ:** tra cứu vector câu hỏi ứng viên và lịch sử câu đã làm theo độ phức tạp $O(1)$ từ `LocalEmbeddingIndex`, chỉ mã hóa bổ sung chuỗi ngữ cảnh truy vấn (ghép từ vị trí, chủ đề, `cv_skills`, `focus_keywords` và `cv_summary`).
3. **Tính điểm 4 thành phần:** mỗi câu hỏi ứng viên được chấm theo tổng trọng số mặc định gồm `Relevance` (trọng số $0,35$, kết hợp khớp metadata và cosine similarity ngữ nghĩa), `Novelty` (trọng số $0,25$, giảm điểm các câu gần nghĩa hoặc lặp chủ đề với lịch sử đã làm), `Diversity` (trọng số $0,20$, đánh giá sự đa dạng theo `topic_ids`, `question_type`, `cognitive_level` và độ khác biệt ngữ nghĩa với tập đã chọn) và `DifficultyFit` (trọng số $0,20$, đối chiếu `target_level` với `difficulty` qua ma trận `LEVEL_DIFFICULTY_MATRIX` và `applicable_levels`).
4. **Chọn tuần tự có đa dạng hóa MMR và phân bổ chủ đề:** tính hạn mức số câu từng chủ đề bằng phương pháp số dư lớn nhất (*Largest Remainder*), sau đó áp dụng chiến lược tham lam tuần tự kết hợp thuật toán *Maximal Marginal Relevance* (MMR) để cân bằng giữa độ liên quan và tính đa dạng ngữ nghĩa trong cùng một phiên [4].
5. **Sắp xếp trình tự phỏng vấn và phát cảnh báo:** sắp xếp các câu hỏi đã chọn theo độ khó tăng dần (`EASY` $\rightarrow$ `MEDIUM` $\rightarrow$ `HARD`) và tăng dần theo bậc nhận thức Bloom khi cùng độ khó, đồng thời sinh `selection_reason` minh bạch và 4 mã cảnh báo chuẩn (`INSUFFICIENT_APPROVED_QUESTIONS`, `TOPIC_QUOTA_UNMET`, `DIFFICULTY_MISMATCH`, `POTENTIAL_CONTENT_REPETITION`) nếu nguồn câu hỏi chưa đáp ứng đủ tiêu chí.

> **[CHÈN HÌNH 3.4: Sơ đồ quy trình cá nhân hóa và chọn câu hỏi Question Selector v1]**
*Hình 3.4. Sơ đồ quy trình cá nhân hóa và chọn câu hỏi Question Selector v1*

Nhờ tách biệt hoàn toàn bước cá nhân hóa và chọn câu hỏi khỏi LLM, quy trình ở Hình 3.4 vừa loại bỏ rủi ro sinh câu hỏi ngoài phạm vi kiểm duyệt vừa đảm bảo ứng viên luôn nhận được bộ câu hỏi bám sát CV và có độ khó tăng tiến hợp lý.

---

### 3.3.4. Nhận dạng giọng nói và phân tích âm thanh

Để xử lý phản hồi giọng nói tiếng Việt có pha trộn thuật ngữ CNTT tiếng Anh, hệ thống cung cấp pipeline gộp `POST /api/v1/audio/process` cho phép xử lý trọn gói trong một lần tải tệp lên (hỗ trợ WebM/Opus, WAV, MP3, M4A). Các giai đoạn xử lý bên trong pipeline gồm:

- **Kiểm tra an toàn và tiền xử lý FFmpeg:** xác thực chữ ký nhị phân (magic bytes) thực tế của tệp thay vì tin cậy MIME header, chuyển đổi âm thanh về định dạng chuẩn 16 kHz mono và tự động xóa tệp tạm ngay khi hoàn tất xử lý.
- **Nhận dạng giọng nói (ASR):** sử dụng kiến trúc Whisper [1] với mô hình mặc định `openai/whisper-medium` và hỗ trợ chuyển đổi linh hoạt sang `vinai/PhoWhisper-small` [2] hoặc `openai/whisper-small` qua biến môi trường `ASR_MODEL`. Pipeline áp dụng cắt khoảng lặng bằng VAD để hạn chế hiện tượng lặp chữ (hallucination), hỗ trợ truyền `initial_prompt` và danh sách thuật ngữ chuyên ngành `hint_keywords` (như tên công nghệ, khái niệm từ câu hỏi) để cải thiện độ chính xác nhận dạng từ tiếng Anh xen kẽ, đồng thời giữ nguyên transcript gốc kèm dấu thời gian từng đoạn (`segments`).
- **Phân tích đặc trưng âm thanh khách quan:** kết hợp VAD và thư viện Librosa [6] trên tín hiệu âm thanh cùng transcript để trích xuất các chỉ số định lượng gồm thời lượng tệp (`audio_duration_sec`), thời lượng phát biểu (`speech_duration_sec`), tỷ lệ im lặng (`silence_ratio`), tốc độ nói (`speaking_rate_wpm`), số lần và tổng thời gian ngập ngừng dài (`long_pause_count`, `long_pause_duration_sec`), số lượng và tỷ lệ từ đệm tiếng Việt (`filler_word_count`, `filler_word_ratio`), năng lượng giọng nói (`rms_mean`, `rms_std`) và tần số cơ bản cao độ (`pitch_mean_hz`, `pitch_std_hz`).

Toàn bộ các chỉ số âm thanh đều phân biệt rõ trạng thái thiếu dữ liệu (`null`) với giá trị `0`, và chỉ dùng để mô tả đặc trưng trình bày trung tính mà không suy diễn cảm xúc hay tính cách ứng viên.

---

### 3.3.5. Chấm điểm câu trả lời lai 3 khối (`DEC-007`) và tổng hợp nhận xét toàn phiên

Hệ thống áp dụng kiến trúc chấm điểm lai kết hợp Python tất định, mô hình nhúng ngữ nghĩa và LLM-as-a-Judge [5] tại endpoint `POST /api/v1/answers/evaluate`. Quy trình chấm điểm được thực thi qua 4 tầng liên tiếp:

1. **Pre-check Gate (Python, 0 token LLM):** chuẩn hóa Unicode NFC, đếm số từ có nghĩa (loại trừ từ đệm đơn lẻ), chặn sớm câu trả lời rỗng hoặc dưới 5 từ có nghĩa và phân loại ý định thành 3 nhãn `ANSWER`, `SKIP`, `CLARIFY`. Trước khi đưa vào prompt, transcript được bọc trong thẻ `<candidate_answer>...</candidate_answer>` và vô hiệu hóa mọi thẻ giả mạo nhằm ngăn chặn prompt injection.
2. **Semantic Check (`multilingual-e5-base`):** tính cosine similarity giữa vector `query:` (câu hỏi, `core_concepts`, `answer_outline`) và vector `passage:` (transcript), phân loại tín hiệu phụ thành `HIGH` ($\ge 0,80$), `MEDIUM` ($[0,65; 0,80)$) hoặc `LOW` ($< 0,65$). Tín hiệu này chỉ đóng vai trò tham chiếu bổ trợ, không thay thế điểm rubric.
3. **LLM Rubric Evaluator (`temperature = 0`):** tự động chọn một trong 3 bộ rubric phiên bản hóa dựa trên loại câu hỏi:
   - `technical-v1` (câu kỹ thuật, thiết kế hệ thống, giải quyết vấn đề): `content` ($0,40$), `relevance` ($0,20$), `keyword` ($0,15$), `completeness` ($0,25$).
   - `behavioral-v1` (câu hành vi, kinh nghiệm, tình huống theo khung STAR): `content` — Action & Result ($0,35$), `relevance` — Situation & Task ($0,25$), `keyword` ($0,15$), `completeness` — độ đầy đủ STAR ($0,25$).
   - `follow_up-v1` (câu đào sâu, `include_in_main_average = false`): `relevance` ($0,30$), `accuracy` ($0,40$), `depth` ($0,30$).
   
   Prompt áp dụng thiết kế tĩnh trước – động sau, cơ chế *ASR-tolerant* (không trừ điểm lỗi chính tả do nhận dạng giọng nói), chấm theo thang rời rạc nguyên từ 0 đến 4, bắt buộc đối chiếu từng khái niệm trong `core_concepts` (`COVERED`/`PARTIAL`/`MISSING`) và trích dẫn bằng chứng (`evidence`) trực tiếp từ transcript. Phản hồi JSON được kiểm định bằng Pydantic với tối đa 1 lần gọi sửa định dạng (*JSON repair*) nếu sai cấu trúc.
4. **Deterministic Score Aggregator (Python):** quy đổi tất định điểm rời rạc 0–4 sang thang 0–100 theo công thức $\text{điểm}_{100} = \text{điểm}_{0\text{--}4} \times 25,0$, sau đó Python tự tính toán các điểm thành phần và `final_score` theo đúng trọng số rubric cố định mà không cho phép LLM tự cộng điểm.

Kết quả đầu ra của mỗi câu trả lời luôn được tách biệt thành 3 khối độc lập như mô tả trong Bảng 3.4.

**Bảng 3.4. Cấu trúc 3 khối đánh giá tách biệt theo DEC-007**

| Khối đánh giá | Dữ liệu đầu vào | Chỉ số / Trường thông tin đầu ra | Quy tắc tách biệt bắt buộc |
|---|---|---|---|
| **Khối 1: Đánh giá chuyên môn** (`ContentEvaluationBlock`) | Transcript, `question_snapshot`, `rubric` | `content_score`, `relevance_score`, `keyword_score`, `completeness_score`, `final_score` (0–100), `concept_checks`, `evidence`, `strengths`, `improvements`. | Chỉ dựa trên nội dung chuyên môn; không cộng/trừ điểm từ chỉ số âm thanh; câu follow-up không trộn vào điểm trung bình câu chính. |
| **Khối 2: Chỉ số trình bày** (`DeliveryMetricsBlock`) | `audio_metrics` từ `/audio/process` | `available`, `audio_duration_sec`, `speech_duration_sec`, `silence_ratio`, `wpm`, `long_pause_count`, `filler_word_count`, `filler_word_ratio`, `pitch_mean_hz`, `rms_mean`, `observations`. | Hiển thị số liệu định lượng và quan sát trung tính; không suy diễn cảm xúc hoặc tính cách. |
| **Khối 3: Giao tiếp & mạch lạc** (`CommunicationFeedbackBlock`) | Transcript có trích dẫn `evidence` | Đánh giá cấu trúc trình bày, độ mạch lạc, thái độ giao tiếp chuyên nghiệp kèm bằng chứng cụ thể. | Độc lập với `final_score`; tuyệt đối không sinh trường `personality_label`. |

Ở bước cuối phiên, endpoint `POST /api/v1/reports/insights` tổng hợp điểm trung bình các câu chính, phân tích theo chủ đề và dữ liệu âm thanh bằng Python, sau đó sử dụng LLM để viết nhận xét tổng quan, điểm mạnh, điểm yếu và lộ trình ôn tập theo từng tuần với ràng buộc cứng không được chỉnh sửa điểm số đã chấm. Toàn bộ luồng chấm điểm lai và cơ chế dự phòng được thể hiện ở Hình 3.5.

> **[CHÈN HÌNH 3.5: Sơ đồ quy trình chấm điểm lai 3 khối và cơ chế fallback]**
*Hình 3.5. Sơ đồ quy trình chấm điểm lai 3 khối và cơ chế fallback*

Thiết kế tách biệt tại Bảng 3.4 và Hình 3.5 giúp khắc phục tình trạng điểm số thiếu ổn định khi chấm trực tiếp bằng LLM, đồng thời mang lại phản hồi minh bạch và có căn cứ cho người học.

---

## 3.4. Chi tiết chức năng và giao diện người dùng (Frontend Next.js)

Tầng giao diện được xây dựng bằng Next.js (App Router) với cấu trúc định tuyến phân tách rõ khu vực công khai, khu vực người dùng đã đăng nhập và phân hệ quản trị (`/admin/*`).

### 3.4.1. Giao diện trang chủ, xác thực, tổng quan và theo dõi tiến bộ

Nhóm trang khởi đầu bao gồm trang giới thiệu hệ thống (`/`), đăng nhập (`/login`), đăng ký (`/register`), khôi phục mật khẩu (`/forgot-password`) và cài đặt tài khoản (`/settings`). Sau khi đăng nhập thành công bằng JWT, người dùng được điều hướng tới bảng điều khiển tổng quan (`/dashboard`) hiển thị thống kê số phiên đã hoàn thành, điểm trung bình, các phiên gần đây và lối tắt bắt đầu luyện tập nhanh. Trang theo dõi tiến bộ (`/progress`) trực quan hóa xu hướng điểm số theo thời gian và mức độ thành thạo theo từng chủ đề chuyên môn. Các giao diện này được minh họa tại Hình 3.6 và Hình 3.7.

> **[CHÈN HÌNH 3.6: Giao diện trang chủ và đăng nhập]**
*Hình 3.6. Giao diện trang chủ và đăng nhập*

> **[CHÈN HÌNH 3.7: Giao diện bảng điều khiển Dashboard và biểu đồ tiến bộ]**
*Hình 3.7. Giao diện bảng điều khiển Dashboard và biểu đồ tiến bộ*

Giao diện tổng quan tại Hình 3.7 giúp ứng viên nhanh chóng nắm bắt điểm mạnh, điểm yếu hiện tại để lựa chọn chủ đề ôn luyện phù hợp ở các phiên tiếp theo.

---

### 3.4.2. Giao diện khám phá, tìm kiếm, gắn sao, bình luận và đóng góp câu hỏi

Trang ngân hàng câu hỏi cộng đồng (`/questions`) cho phép người dùng tra cứu kho câu hỏi đã được phê duyệt thông qua thanh tìm kiếm từ khóa kết hợp bộ lọc đa chiều theo vị trí (`position`), chủ đề (`topic`), độ khó (`difficulty`) và tiêu chí sắp xếp (`newest`, phổ biến theo sao). Trên mỗi câu hỏi, người dùng có thể thực hiện hai tương tác cộng đồng:

- **Gắn sao kiểu GitHub (`Star` / `Unstar`):** nhấn bật/tắt trạng thái yêu thích và cập nhật tức thời bộ đếm `star_count` (ràng buộc mỗi tài khoản chỉ tính tối đa 1 sao cho mỗi câu hỏi).
- **Bình luận thảo luận:** xem danh sách góp ý của cộng đồng, gửi bình luận chia sẻ cách tiếp cận hoặc xóa bình luận của chính mình.

Trang đóng góp câu hỏi (`/questions/contribute`) cung cấp biểu mẫu nhập nội dung câu hỏi, chọn vị trí và chủ đề, sau đó kích hoạt AI gợi ý tự động 8 trường metadata chuẩn cùng cảnh báo trùng lặp (nếu có). Giao diện yêu cầu người đóng góp rà soát và xác nhận từng trường metadata trước khi gửi lên hàng đợi `PENDING_REVIEW` để quản trị viên duyệt tại phân hệ `/admin/review`. Hình 3.8 và Hình 3.9 minh họa luồng khám phá cộng đồng và đóng góp câu hỏi.

> **[CHÈN HÌNH 3.8: Giao diện tìm kiếm, gắn sao và bình luận câu hỏi cộng đồng]**
*Hình 3.8. Giao diện tìm kiếm, gắn sao và bình luận câu hỏi cộng đồng*

> **[CHÈN HÌNH 3.9: Giao diện đóng góp câu hỏi và xác nhận metadata AI]**
*Hình 3.9. Giao diện đóng góp câu hỏi và xác nhận metadata AI*

Cơ chế tương tác cộng đồng kết hợp bước xác nhận metadata trước khi gửi như trong Hình 3.8 và Hình 3.9 vừa tăng tính gắn kết người dùng vừa giảm tải đáng kể công sức biên tập cho quản trị viên.

---

### 3.4.3. Giao diện quản lý CV, thiết lập và phòng phỏng vấn giọng nói

Trang quản lý hồ sơ (`/cv`) cho phép người dùng tải lên tệp CV định dạng PDF hoặc DOCX, theo dõi trạng thái phân tích và xem danh sách kỹ năng, kinh nghiệm cùng các chủ đề được trích xuất tự động. Tại trang thiết lập phiên phỏng vấn (`/interview/setup`), người dùng có thể lựa chọn giữa hai chế độ:

- **Chế độ `STANDARD`:** chọn vị trí ứng tuyển, cấp độ mục tiêu, số lượng câu hỏi, chọn CV đã phân tích và tùy chọn dán nội dung mô tả công việc (JD) để hệ thống tự động sinh bộ câu hỏi cá nhân hóa.
- **Chế độ `CUSTOM`:** tự nhập danh sách câu hỏi mong muốn, gọi AI gợi ý nhanh tiêu chí chấm điểm tạm thời và xác nhận trước khi vào phòng phỏng vấn.

Trong phòng phỏng vấn tương tác (`/interview/room`), hệ thống hiển thị lần lượt từng câu hỏi, đồng hồ đếm thời gian, trình ghi âm trực tiếp trên trình duyệt (WebM/Opus) kèm tùy chọn nhập văn bản bổ trợ, cho phép chuyển câu hoặc trả lời câu hỏi đào sâu (*follow-up*) khi có yêu cầu. Các giao diện của giai đoạn này được thể hiện từ Hình 3.10 đến Hình 3.12.

> **[CHÈN HÌNH 3.10: Giao diện tải lên và phân tích CV]**
*Hình 3.10. Giao diện tải lên và phân tích CV*

> **[CHÈN HÌNH 3.11: Giao diện thiết lập phiên phỏng vấn chế độ STANDARD và CUSTOM]**
*Hình 3.11. Giao diện thiết lập phiên phỏng vấn chế độ STANDARD và CUSTOM*

> **[CHÈN HÌNH 3.12: Giao diện phòng phỏng vấn tương tác giọng nói]**
*Hình 3.12. Giao diện phòng phỏng vấn tương tác giọng nói*

Luồng giao diện liên mạch từ tải CV đến phòng phỏng vấn giọng nói giúp người học mô phỏng sát trải nghiệm phỏng vấn thực tế và giảm thao tác cấu hình thủ công.

---

### 3.4.4. Giao diện theo dõi xử lý, báo cáo 3 khối và lịch sử

Sau khi kết thúc phiên phỏng vấn, ứng viên được chuyển tới màn hình theo dõi tiến trình xử lý (`/report/processing`) hiển thị trạng thái nhận dạng giọng nói, chấm điểm từng câu và tổng hợp báo cáo. Khi hoàn tất, trang báo cáo chi tiết (`/report/[id]`) trình bày điểm tổng kết, biểu đồ phân bổ theo chủ đề, nhận xét tổng quan, lộ trình ôn tập và chi tiết từng câu trả lời theo đúng cấu trúc 3 khối tách biệt (Điểm chuyên môn kèm `concept_checks`/`evidence`, Chỉ số trình bày âm thanh và Nhận xét giao tiếp).

Bên cạnh đó, trang lịch sử (`/history` và `/history/[id]`) lưu trữ danh sách toàn bộ các phiên phỏng vấn trước đây kèm trạng thái, chế độ phiên và điểm số để ứng viên dễ dàng tra cứu lại bất kỳ lúc nào. Hình 3.13 và Hình 3.14 minh họa giao diện báo cáo và lịch sử phiên.

> **[CHÈN HÌNH 3.13: Giao diện báo cáo chi tiết kết quả 3 khối và lộ trình ôn tập]**
*Hình 3.13. Giao diện báo cáo chi tiết kết quả 3 khối và lộ trình ôn tập*

> **[CHÈN HÌNH 3.14: Giao diện lịch sử các phiên phỏng vấn]**
*Hình 3.14. Giao diện lịch sử các phiên phỏng vấn*

Cách trình bày tách biệt 3 khối trên màn hình báo cáo ở Hình 3.13 giúp ứng viên phân biệt rõ lỗ hổng về kiến thức chuyên môn với hạn chế về tốc độ nói hay độ trôi chảy khi trình bày.

---

## 3.5. Bảo đảm độ tin cậy, bảo mật và khả năng truy vết

Để hệ thống vận hành ổn định trong môi trường thực tế khi tích hợp nhiều mô hình AI cục bộ và dịch vụ LLM bên ngoài, các cơ chế bảo vệ đa tầng được cài đặt xuyên suốt từ Backend tới AI Service:

- **Xác thực và phân quyền chặt chẽ:** toàn bộ Public API của Spring Boot được bảo vệ bằng JWT và kiểm tra vai trò (`USER`/`ADMIN`), trong khi mọi endpoint `/api/v1/*` của FastAPI yêu cầu khớp khóa bí mật `X-Internal-Api-Key` và không mở trực tiếp cho trình duyệt.
- **Khả năng chịu lỗi tại `LLMClient`:** cấu hình tập trung qua biến môi trường (`LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, `LLM_FALLBACK_MODELS`), thiết lập giới hạn `timeout` mặc định 45 giây, số lần thử lại `retry` tối đa 2 lần, tự động chuyển sang mô hình dự phòng (*fallback model*) khi mô hình chính gặp lỗi và kiểm định lại toàn bộ đầu ra JSON bằng Pydantic trước khi trả về Spring Boot.
- **Bảo vệ dữ liệu nhạy cảm và chống tấn công đầu vào:** tệp CV được đọc hoàn toàn trong RAM và che giấu PII (email, số điện thoại) trước khi gửi tới LLM; tệp âm thanh được kiểm tra chữ ký nhị phân và xóa tệp tạm ngay sau khi trích xuất; transcript câu trả lời được bọc trong thẻ `<candidate_answer>` có lọc thẻ đóng giả mạo nhằm ngăn chặn prompt injection.
- **Cô lập dữ liệu `CUSTOM`:** mọi câu hỏi tự tạo trong chế độ `CUSTOM` chỉ lưu dưới dạng `question_snapshot` với `question_id = NULL`, tuyệt đối không trộn vào bảng `questions` chính thức và chỉ mục vector dùng chung.
- **Khả năng truy vết toàn diện (Auditability):** mỗi yêu cầu liên dịch vụ gắn mã `X-Correlation-Id` xuyên suốt nhật ký của Spring Boot và FastAPI (tuyệt đối không ghi API key hay nội dung nhạy cảm vào log); mọi bản ghi đánh giá và báo cáo trong MySQL lưu đầy đủ bộ 4 siêu dữ liệu phiên bản (`model_version`, `pipeline_version`, `prompt_version`, `rubric_version`) cùng nhật ký kiểm duyệt câu hỏi (`question_moderation_logs`).

---

## 3.6. Tổng kết chương

Chương 3 đã trình bày đầy đủ thiết kế kiến trúc và chi tiết cài đặt của hệ thống Smart Interview trên cả ba tầng Frontend Next.js, Core Backend Spring Boot và AI Service FastAPI. Hệ thống đã chuẩn hóa 22 bảng dữ liệu trong MySQL, xây dựng 13 điểm giao tiếp nội bộ phục vụ trọn vẹn các bài toán từ nhúng ngữ nghĩa, kiểm tra trùng lặp, phân tích CV, chọn câu hỏi 0-token LLM, xử lý giọng nói tiếng Việt đến chấm điểm lai 3 khối tách biệt. Kết quả cài đặt này là cơ sở trực tiếp để tiến hành đánh giá thực nghiệm, đo đạc hiệu năng và kiểm thử tích hợp ở Chương 4.
