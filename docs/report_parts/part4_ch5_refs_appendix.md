# CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 5.1. Kết luận

Niên luận đã hoàn thành việc phân tích, thiết kế, cài đặt và kiểm thử hệ thống luyện tập phỏng vấn thông minh **Smart Interview System** dành cho sinh viên và ứng viên ngành Công nghệ thông tin. Đối chiếu với mục tiêu đề ra, các kết quả chính đạt được bao gồm:

- **Kiến trúc 3 tầng tách biệt và minh bạch trách nhiệm:** Hệ thống được xây dựng gồm giao diện người dùng (Next.js 15, TypeScript), dịch vụ lõi nghiệp vụ (Spring Boot 4, Java 21 kết hợp MySQL 8.x đóng vai trò nguồn sự thật duy nhất) và dịch vụ AI độc lập (FastAPI, Python 3.11+). Toàn bộ lưu lượng giao tiếp giữa dịch vụ lõi và dịch vụ AI đi qua kênh nội bộ có xác thực `X-Internal-Api-Key` và mã truy vết `X-Correlation-Id`, đảm bảo trình duyệt không gọi trực tiếp vào dịch vụ AI và dịch vụ AI không ghi trực tiếp vào cơ sở dữ liệu quan hệ.
- **Ngân hàng câu hỏi chuẩn hóa và tính năng cộng đồng:** Hệ thống chuẩn hóa 255 câu hỏi phỏng vấn CNTT theo lược đồ `question.schema.v1.json` và bộ phân loại `taxonomy.v1.json` (8 lĩnh vực, 27 vị trí, 58 chủ đề). Nền tảng hỗ trợ đầy đủ các nghiệp vụ tìm kiếm, lọc đa tiêu chí, gắn sao lưu trữ (bookmark), bình luận cộng đồng, quy trình đóng góp – kiểm duyệt câu hỏi nhiều bước (`DEC-005`) và chế độ phiên phỏng vấn tùy chỉnh `CUSTOM` sử dụng snapshot độc lập (`DEC-008`).
- **Hoàn thiện 13 API endpoints cho các pipeline AI:** Dịch vụ AI cung cấp trọn bộ các tác vụ từ biểu diễn ngữ nghĩa bằng `intfloat/multilingual-e5-base` [3], đồng bộ chỉ mục vector, phát hiện câu hỏi tương tự, gợi ý 8 trường metadata, chọn lọc câu hỏi không tốn token LLM dựa trên thuật toán MMR [4], trích xuất và cá nhân hóa hồ sơ CV (PDF/DOCX), nhận dạng tiếng nói (Whisper/PhoWhisper) [1], [2], phân tích âm thanh khách quan bằng Librosa [6] kết hợp VAD và nhận diện từ đệm, đến chấm điểm câu trả lời và tổng hợp báo cáo lộ trình ôn tập.
- **Cơ chế chấm điểm 3 khối tách biệt (`DEC-007`, `DEC-003`):** Hệ thống áp dụng phương pháp đánh giá lai (Hybrid), tách bạch hoàn toàn ba khối kết quả gồm Điểm chuyên môn (`content_evaluation`), Chỉ số trình bày âm thanh (`delivery_metrics`) và Nhận xét giao tiếp (`communication_feedback`), đồng thời loại bỏ hoàn toàn nhãn suy diễn tính cách (`personality_label`). Quy trình chấm điểm sử dụng mô hình ngôn ngữ lớn đóng vai trò giám khảo theo rubric thang rời rạc `0–4` [5], còn tầng Python đảm nhiệm kiểm tra đầu vào, quy đổi sang thang `0–100` và tính điểm tổng hợp `final_score` theo trọng số cố định.
- **Tối ưu tài nguyên vận hành trên phần cứng phổ thông:** Kết quả thực nghiệm trên GPU NVIDIA RTX 2050 dung lượng 4 GB VRAM cho thấy cấu hình lai (`EMBEDDING_DEVICE=cpu`, `ASR_DEVICE=cuda` với độ chính xác `fp16`) chỉ tiêu thụ mức VRAM đỉnh `954,0 MB` (còn trống `3.141,5 MB` VRAM, RAM RSS `3.012,2 MB`), giảm hơn 50% so với cấu hình chạy đồng thời cả hai mô hình trên GPU (`2.026,0 MB` VRAM). Cấu hình này giúp hệ thống vận hành ổn định khi xử lý âm thanh dài từ 60 đến 300 giây mà không phát sinh lỗi tràn bộ nhớ.

## 5.2. Hạn chế của đề tài

Bên cạnh các kết quả đạt được, nghiên cứu vẫn còn một số hạn chế khách quan cần được ghi nhận và khắc phục trong các giai đoạn tiếp theo:

- **Quy mô dữ liệu chuẩn và tập thẩm định còn khiêm tốn:** Ngân hàng câu hỏi khởi tạo mới đạt 255 câu hỏi; các bộ dữ liệu kiểm thử độ tương quan chấm điểm và trích xuất CV mới dừng ở quy mô thử nghiệm nội bộ, chưa có hội đồng chuyên gia tuyển dụng độc lập chấm chéo trên tập mẫu lớn.
- **Sai số nhận dạng tiếng nói với thuật ngữ song ngữ:** Dù đã áp dụng cắt khoảng lặng bằng VAD, tham số chống lặp và gợi ý từ khóa (`initial_prompt`), mô hình ASR vẫn có thể nhận dạng sai một số thuật ngữ chuyên ngành CNTT pha trộn tiếng Việt – tiếng Anh (code-switching) hoặc khi âm thanh đầu vào có nhiễu nền mạnh.
- **Phụ thuộc vào độ trễ và giới hạn của dịch vụ LLM bên ngoài:** Các tác vụ suy luận văn bản như gợi ý metadata, chấm điểm theo rubric và tổng hợp báo cáo hiện gọi qua cổng LLM tương thích OpenAI (FreeLLMAPI Gateway), do đó thời gian phản hồi và độ ổn định chịu ảnh hưởng trực tiếp từ hạ tầng cung cấp mô hình bên ngoài.
- **Chưa kiểm thử chịu tải với nhiều người dùng đồng thời:** Hệ thống mới được kiểm thử chức năng, tích hợp và đo tài nguyên đơn luồng; các tác vụ nặng như ASR và chấm điểm hiện vẫn thực thi đồng bộ theo chu kỳ yêu cầu HTTP nên dễ gây nghẽn cổ chai khi nhiều ứng viên nộp bài cùng lúc.
- **Phạm vi lĩnh vực còn giới hạn trong ngành CNTT:** Bộ phân loại `taxonomy.v1.json`, tập từ khóa chuyên ngành và các mẫu rubric hiện tại mới được thiết kế chuyên biệt cho nhóm vị trí Công nghệ thông tin.

## 5.3. Hướng phát triển

Từ các hạn chế đã phân tích, hệ thống có thể được mở rộng và nâng cấp theo các hướng cụ thể sau:

- **Triển khai hàng đợi tác vụ bất đồng bộ (Redis / Celery):** Tách các tác vụ tốn thời gian xử lý (ASR, phân tích âm thanh Librosa, chấm điểm LLM và tổng hợp báo cáo) sang cơ chế hàng đợi bất đồng bộ kết hợp WebSocket hoặc Server-Sent Events (SSE) để thông báo tiến độ theo thời gian thực, đồng thời tiến hành kiểm thử chịu tải đa người dùng.
- **Bổ sung câu hỏi đào sâu động và phản hồi giọng nói thời gian thực:** Phát triển cơ chế sinh câu hỏi follow-up thích nghi trực tiếp theo lỗ hổng kiến thức vừa phát hiện trong câu trả lời của ứng viên, kết hợp mô hình tổng hợp tiếng nói (Text-to-Speech – TTS) độ trễ thấp nhằm nâng cao tính chân thực của phiên phỏng vấn.
- **Xây dựng tập dữ liệu thẩm định độc lập:** Thu thập bộ câu trả lời mẫu có điểm chấm chéo từ các kỹ sư và nhà tuyển dụng để đánh giá hệ số tương quan (Pearson, Spearman) giữa hệ thống và con người, đồng thời tinh chỉnh danh sách từ khóa chuyên ngành nhằm cải thiện chất lượng ASR song ngữ.
- **Mở rộng đa lĩnh vực ngoài Công nghệ thông tin:** Tận dụng thiết kế schema và taxonomy linh hoạt để bổ sung ngân hàng câu hỏi và rubric đánh giá cho các nhóm ngành khác như Kinh tế, Tài chính, Marketing và Quản trị nhân sự.
- **Hoàn thiện đóng gói triển khai và giám sát vận hành:** Xây dựng cấu hình Docker Compose thống nhất cho toàn bộ 4 thành phần (MySQL, FastAPI, Spring Boot, Next.js) kèm hệ thống giám sát chỉ số tài nguyên (Prometheus/Grafana) để sẵn sàng triển khai trên môi trường máy chủ thực tế.

---

# TÀI LIỆU THAM KHẢO

[1] A. Radford, J. W. Kim, T. Xu, G. Brockman, C. McLeavey, and I. Sutskever, "Robust Speech Recognition via Large-Scale Weak Supervision," in *Proc. 40th Int. Conf. Machine Learning (ICML)*, 2023, pp. 28492–28518.

[2] T. Le, Q. Tran, T. Nguyen, V. Tran, L. Nguyen, and D. Q. Nguyen, "PhoWhisper: Automatic Speech Recognition for Vietnamese," in *Proc. 18th Conf. European Chapter of the Association for Computational Linguistics (EACL): System Demonstrations*, 2024, pp. 1–8.

[3] L. Wang, N. Yang, X. Huang, L. Yang, R. Majumder, and F. Wei, "Multilingual E5 Text Embeddings: A Technical Report," *arXiv preprint arXiv:2402.05672*, 2024.

[4] J. Carbonell and J. Goldstein, "The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries," in *Proc. 21st Annu. Int. ACM SIGIR Conf. Research and Development in Information Retrieval (SIGIR)*, 1998, pp. 335–336.

[5] L. Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena," in *Advances in Neural Information Processing Systems (NeurIPS)*, vol. 36, 2023, pp. 46595–46623.

[6] B. McFee et al., "librosa: Audio and Music Signal Analysis in Python," in *Proc. 14th Python in Science Conf. (SciPy)*, 2015, pp. 18–25.

[7] T. Wolf et al., "Transformers: State-of-the-Art Natural Language Processing," in *Proc. Conf. Empirical Methods in Natural Language Processing (EMNLP): System Demonstrations*, 2020, pp. 38–45.

[8] Broadcom Inc., *Spring Boot Reference Documentation*. [Online]. Available: https://docs.spring.io/spring-boot/index.html.

[9] S. Ramírez, *FastAPI Documentation*. [Online]. Available: https://fastapi.tiangolo.com/.

[10] Vercel Inc., *Next.js Documentation*. [Online]. Available: https://nextjs.org/docs.

---

# PHỤ LỤC A. TỪ ĐIỂN DỮ LIỆU VÀ SCHEMA JSON

Phụ lục này trình bày đặc tả chi tiết hai hợp đồng dữ liệu (data contracts) cốt lõi được khóa trong hệ thống: lược đồ câu hỏi phỏng vấn chuẩn (`question.schema.v1.json`) và cấu trúc JSON đầu ra của pipeline chấm điểm 3 khối (`DEC-007`).

## A.1. Lược đồ Question Bank Schema v1 (`question.schema.v1.json`)

Bảng A.1 tổng hợp các trường dữ liệu chính quy định cấu trúc một bản ghi câu hỏi hợp lệ dùng để lưu trữ, kiểm duyệt và đồng bộ giữa dịch vụ AI và cơ sở dữ liệu MySQL.

**Bảng A.1. Các trường dữ liệu chính của Question Bank Schema v1**

| Tên trường | Kiểu dữ liệu | Bắt buộc | Ràng buộc / Giá trị cho phép | Mô tả chức năng |
|---|---|---|---|---|
| `schema_version` | `string` | Không | Hằng số `"1.0.0"` | Phiên bản lược đồ dữ liệu câu hỏi |
| `question_id` | `string` | Có | Biểu thức `^[A-Z]{2,6}_[A-Z0-9]{2,10}_[0-9]{3,4}$` | Mã định danh duy nhất, ổn định (VD: `BE_API_001`) |
| `question_text` | `string` | Có | Độ dài từ 10 đến 1.000 ký tự | Nội dung câu hỏi phỏng vấn rõ ràng, không mơ hồ |
| `field_ids` | `array<string>` | Có | Tối thiểu 1 phần tử duy nhất theo `taxonomy.v1.json` | Danh sách mã lĩnh vực CNTT của câu hỏi |
| `position_ids` | `array<string>` | Có | Tối thiểu 1 phần tử duy nhất theo `taxonomy.v1.json` | Danh sách mã vị trí tuyển dụng phù hợp |
| `topic_ids` | `array<string>` | Có | Tối thiểu 1 phần tử duy nhất theo `taxonomy.v1.json` | Danh sách mã chủ đề kiến thức liên quan |
| `question_type` | `string` | Có | `TECHNICAL`, `BEHAVIORAL`, `EXPERIENCE`, `SCENARIO`, `PROBLEM_SOLVING`, `SYSTEM_DESIGN`, `DEEP_DIVE` | Phân loại câu hỏi phỏng vấn |
| `difficulty` | `string` | Có | `EASY`, `MEDIUM`, `HARD` | Độ khó nội tại của câu hỏi |
| `applicable_levels` | `array<string>` | Có | Tập con của `INTERN`, `FRESHER`, `JUNIOR`, `MIDDLE`, `SENIOR` | Các cấp bậc ứng viên phù hợp với câu hỏi |
| `cognitive_level` | `string` | Có | `REMEMBER`, `UNDERSTAND`, `APPLY`, `ANALYZE`, `EVALUATE`, `CREATE` | Bậc nhận thức theo thang Bloom |
| `intent` | `string` | Có | Độ dài từ 5 đến 500 ký tự | Mục tiêu năng lực câu hỏi cần kiểm chứng |
| `core_concepts` | `array<string>` | Có | Phần tử duy nhất; tối thiểu 1 mục khi `APPROVED` | Các khái niệm cốt lõi cần kiểm đếm khi chấm điểm |
| `expected_keywords` | `array<string>` | Có | Phần tử duy nhất; tối thiểu 1 mục khi `APPROVED` | Từ khóa tham khảo hỗ trợ truy xuất và đánh giá |
| `rubric_criteria` | `array<string>` | Có | Phần tử ≥ 5 ký tự; tối thiểu 2 mục khi `APPROVED` | Tiêu chí chấm điểm dành cho người duyệt và LLM |
| `answer_outline` | `string` | Có | Tối đa 3.000 ký tự; tối thiểu 15 ký tự khi `APPROVED` | Dàn ý câu trả lời tham khảo |
| `follow_up_questions` | `array<string>` | Có | Phần tử duy nhất, mỗi câu ≥ 5 ký tự | Danh sách câu hỏi đào sâu gợi ý |
| `source` | `string` | Có | Độ dài từ 1 đến 200 ký tự | Nguồn gốc câu hỏi (VD: `Team-authored`) |
| `source_license` | `string` | Có | Độ dài từ 1 đến 100 ký tự | Điều kiện bản quyền/sử dụng (VD: `Original`) |
| `review_status` | `string` | Có | `DRAFT`, `PENDING_REVIEW`, `APPROVED`, `REJECTED` | Trạng thái trong quy trình kiểm duyệt (`DEC-005`) |
| `review_notes` | `string` | Không | Tối đa 1.000 ký tự, mặc định `""` | Ghi chú kiểm duyệt hoặc lý do từ chối |

Lược đồ trên áp dụng ràng buộc điều kiện (`if/then`): chỉ khi câu hỏi chuyển sang trạng thái `APPROVED` thì hệ thống mới bắt buộc đầy đủ `core_concepts`, `expected_keywords`, tối thiểu 2 `rubric_criteria` và `answer_outline` đạt độ dài tối thiểu. Cách thiết kế này vừa giữ linh hoạt ở bước đóng góp nháp, vừa bảo đảm chất lượng dữ liệu đầu vào cho pipeline chấm điểm.

## A.2. Cấu trúc JSON đầu ra chấm điểm 3 khối (`DEC-007`)

Bảng A.2 mô tả cấu trúc phản hồi của endpoint `POST /api/v1/answers/evaluate` (định nghĩa tại lớp `AnswerEvaluationResponseData` trong `ai/app/schemas/evaluation.py`), thể hiện rõ sự tách biệt giữa ba khối đánh giá.

**Bảng A.2. Cấu trúc JSON đầu ra chấm điểm 3 khối (`DEC-007`)**

| Khối / Trường gốc | Trường con chính | Kiểu dữ liệu | Ý nghĩa và quy tắc ràng buộc |
|---|---|---|---|
| **Thông tin phiên & Cổng tiền kiểm** | `session_mode`, `question_id`, `gate_decision`, `gate_reason`, `warnings` | `string`, `string \| null`, `array<string>` | Chế độ `STANDARD` hoặc `CUSTOM` (`question_id = null` với `CUSTOM`); quyết định tiền kiểm `ANSWER`, `SKIP` hoặc `CLARIFY` cùng cảnh báo phát sinh |
| **Khối 1: `content_evaluation`** (Điểm chuyên môn) | `content_score`, `relevance_score`, `keyword_score`, `completeness_score`, `final_score` | `float` (`0,0–100,0`) | Các điểm thành phần và điểm tổng hợp chuyên môn do Python quy đổi từ thang rời rạc `0–4` và tính theo trọng số cố định |
| **Khối 1: `content_evaluation`** (Chi tiết & Bằng chứng) | `criteria_scores`, `concept_checks`, `evidence`, `strengths`, `improvements`, `semantic_relevance_score`, `semantic_relevance_signal`, `is_follow_up`, `include_in_main_average` | `array<object>`, `array<string>`, `float \| null`, `string`, `boolean` | Chi tiết điểm từng tiêu chí rubric, trạng thái khái niệm (`COVERED`/`PARTIAL`/`MISSING`), trích dẫn transcript, tín hiệu ngữ nghĩa `e5-base` (`HIGH`/`MEDIUM`/`LOW`/`UNAVAILABLE`) và cờ loại trừ câu follow-up khỏi điểm trung bình chính |
| **Khối 2: `delivery_metrics`** (Chỉ số trình bày) | `available`, `wpm`, `audio_duration_sec`, `speech_duration_sec`, `silence_ratio`, `long_pause_count`, `long_pause_duration_sec`, `filler_word_count`, `filler_word_ratio`, `pitch_mean_hz`, `pitch_std_hz`, `rms_mean`, `rms_std`, `observations` | `boolean`, `float \| null`, `int \| null`, `array<string>` | Toàn bộ chỉ số âm thanh đo khách quan từ VAD, Librosa và bộ đếm từ đệm; tách biệt hoàn toàn khỏi điểm chuyên môn và chỉ đưa ra nhận xét mô tả trung tính |
| **Khối 3: `communication_feedback`** (Nhận xét giao tiếp) | `structure_feedback`, `coherence_feedback`, `professional_tone_feedback`, `evidence` | `string`, `array<string>` | Nhận xét về cấu trúc trình bày, độ mạch lạc và ngôn ngữ chuyên nghiệp kèm bằng chứng từ transcript; cấu hình `extra="forbid"` ngăn chặn tuyệt đối trường `personality_label` |
| **Metadata truy vết (`meta`)** | `model_version`, `pipeline_version`, `prompt_version`, `rubric_version` | `object` (`PipelineMeta`) | Thông tin phiên bản mô hình, pipeline, prompt và rubric (`technical-v1`, `behavioral-v1`, `follow_up-v1`) phục vụ kiểm toán và tái lập kết quả |

Cấu trúc JSON trong Bảng A.2 bảo đảm các nguyên tắc cốt lõi của `DEC-003` và `DEC-007`: không trộn chỉ số giọng nói vào điểm kiến thức chuyên môn, không suy diễn tâm lý hay tính cách ứng viên, và mọi nhận định đều gắn với bằng chứng trích xuất trực tiếp từ transcript.

---

# PHỤ LỤC B. HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG HỆ THỐNG

## B.1. Yêu cầu môi trường cài đặt

Để triển khai và chạy thử nghiệm đầy đủ hệ thống trên máy trạm cục bộ (Windows / Linux), môi trường cần đáp ứng các thành phần sau:

- **Cơ sở dữ liệu:** MySQL `8.x` đang hoạt động (cổng mặc định `3306`).
- **Backend lõi:** JDK `21` (sử dụng Maven Wrapper `mvnw.cmd` đi kèm dự án).
- **Dịch vụ AI:** Python `3.11+`, FFmpeg (hoặc dùng bản tích hợp `imageio-ffmpeg`), khuyến nghị GPU NVIDIA hỗ trợ CUDA (tối thiểu 4 GB VRAM) khi chạy ASR cục bộ.
- **Giao diện người dùng:** Node.js `20+` và `npm`.
- **Cổng LLM:** API key hợp lệ cho dịch vụ tương thích OpenAI (mặc định FreeLLMAPI Gateway cục bộ tại `http://localhost:3001/v1` hoặc provider thay thế qua biến môi trường).

## B.2. Các bước cài đặt và khởi chạy 4 thành phần

**Bước 1 – Khởi tạo cơ sở dữ liệu MySQL (`smart_interview_db`):**

```powershell
# Đăng nhập MySQL và thực thi tệp khởi tạo lược đồ
mysql -u root -p < database\init.sql
```

**Bước 2 – Cài đặt môi trường Dịch vụ AI (FastAPI – cổng `8000`):**

```powershell
cd ai
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
copy .env.example .env
# Cập nhật INTERNAL_API_KEY, LLM_BASE_URL, LLM_API_KEY và EMBEDDING_DEVICE/ASR_DEVICE trong ai\.env
```

Tùy chọn xây dựng lại chỉ mục vector cho 255 câu hỏi trước khi chạy:

```powershell
.\.venv\Scripts\python.exe scripts\build_question_embeddings.py --prune-missing
```

**Bước 3 – Cài đặt thư viện Giao diện người dùng (Next.js – cổng `3000`):**

```powershell
cd frontend
npm install
```

**Bước 4 – Khởi chạy đồng thời 3 dịch vụ:**

Có thể khởi chạy nhanh cả 3 dịch vụ bằng script PowerShell tích hợp sẵn từ thư mục gốc dự án:

```powershell
$env:DB_USERNAME="root"
$env:DB_PASSWORD="<mat_khau_mysql>"
.\scripts\dev-start.ps1
```

Hoặc khởi chạy thủ công từng dịch vụ trên 3 cửa sổ dòng lệnh riêng biệt:

1. **AI Service (`http://localhost:8000/docs`):** `cd ai; .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000`
2. **Spring Boot Backend (`http://localhost:8080/api/v1/health`):** `cd backend; .\mvnw.cmd spring-boot:run`
3. **Next.js Frontend (`http://localhost:3000`):** `cd frontend; npm run dev`

## B.3. Luồng thao tác sử dụng cơ bản

Sau khi 3 dịch vụ khởi động thành công, người dùng truy cập địa chỉ `http://localhost:3000` và thực hiện các thao tác chính theo trình tự sau:

1. **Đăng ký và đăng nhập:** Tạo tài khoản mới hoặc đăng nhập bằng tài khoản có sẵn để nhận phiên xác thực JWT và truy cập bảng điều khiển cá nhân (`/dashboard`).
2. **Khám phá và đóng góp ngân hàng câu hỏi:** Tìm kiếm, lọc câu hỏi theo lĩnh vực/vị trí/chủ đề/độ khó; gắn sao lưu trữ hoặc bình luận trao đổi. Khi đóng góp câu hỏi mới, người dùng nhập nội dung, gọi tính năng AI gợi ý metadata, xác nhận hoặc chỉnh sửa từng trường và gửi chờ kiểm duyệt viên (`ADMIN`) phê duyệt.
3. **Tải lên CV (tùy chọn):** Tải tệp CV định dạng PDF hoặc DOCX để hệ thống trích xuất kỹ năng, nhận diện khoảng trống kiến thức so với vị trí mục tiêu và cá nhân hóa danh sách câu hỏi phỏng vấn.
4. **Thực hiện phiên phỏng vấn (`STANDARD` hoặc `CUSTOM`):**
   - Chế độ `STANDARD`: Chọn vị trí, cấp bậc và chủ đề để Question Selector tự động chọn bộ câu hỏi phù hợp.
   - Chế độ `CUSTOM`: Tự nhập danh sách câu hỏi riêng, xác nhận nhanh rubric gợi ý từ AI để bắt đầu phiên luyện tập độc lập.
   - Ứng viên trả lời từng câu hỏi bằng cách ghi âm trực tiếp qua micro (để hệ thống chuyển giọng nói thành văn bản và phân tích âm thanh) hoặc nhập văn bản trực tiếp.
5. **Xem báo cáo kết quả và lộ trình ôn tập:** Sau khi hoàn tất phiên, hệ thống hiển thị chi tiết báo cáo gồm 3 khối tách biệt (Điểm chuyên môn kèm bằng chứng, Chỉ số trình bày âm thanh, Nhận xét giao tiếp) cùng tổng kết điểm mạnh, điểm yếu và lộ trình ôn tập theo mức độ ưu tiên.
