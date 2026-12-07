# CHƯƠNG 3. THIẾT KẾ VÀ CÀI ĐẶT HỆ THỐNG

Chương này trình bày chi tiết kiến trúc tổng thể, thiết kế giao tiếp API, lược đồ cơ sở dữ liệu MySQL, các chuỗi xử lý trí tuệ nhân tạo, giao diện người dùng trên nền tảng Next.js và các cơ chế bảo đảm độ tin cậy, bảo mật, truy vết cho hệ thống Smart Interview.

---

## 3.1. Kiến trúc tổng quát và giao tiếp hệ thống

### 3.1.1. Kiến trúc 3 tầng và ranh giới sở hữu

Hệ thống Smart Interview được thiết kế theo kiến trúc 3 tầng tách biệt gồm tầng trình diễn xây dựng bằng Next.js, tầng nghiệp vụ lõi xây dựng bằng Spring Boot trên nền Java 21 kết hợp cơ sở dữ liệu MySQL 8.x và tầng xử lý trí tuệ nhân tạo nội bộ xây dựng bằng FastAPI trên nền Python. Luồng tương tác và ranh giới sở hữu giữa các thành phần được thể hiện ở Hình 3.1.

> **[CHÈN HÌNH 3.1: Sơ đồ kiến trúc tổng quát 3 tầng của hệ thống Smart Interview gồm Frontend Next.js, Core Backend Spring Boot, cơ sở dữ liệu MySQL và AI Service FastAPI]**

*Hình 3.1. Kiến trúc tổng quát 3 tầng của hệ thống Smart Interview*

Kiến trúc trong Hình 3.1 bảo đảm Spring Boot cùng MySQL đóng vai trò là nguồn dữ liệu gốc duy nhất cho toàn bộ nghiệp vụ, trong khi FastAPI vận hành như một dịch vụ tính toán phi trạng thái về mặt nghiệp vụ. Việc tách riêng lớp kết nối mô hình ngôn ngữ lớn tương thích chuẩn OpenAI giúp hệ thống chuyển đổi linh hoạt giữa FreeLLMAPI Gateway, Gemini hoặc OpenRouter mà không cần chỉnh sửa mã nguồn nghiệp vụ.

Ranh giới trách nhiệm và các giới hạn bắt buộc của từng thành phần được tổng hợp trong Bảng 3.1.

**Bảng 3.1. Vai trò và ranh giới của các thành phần trong kiến trúc**

| Thành phần | Công nghệ chính | Trách nhiệm cốt lõi | Giới hạn không được vi phạm |
|---|---|---|---|
| Frontend | Next.js sử dụng App Router, TypeScript, Tailwind CSS | Cung cấp giao diện người dùng gồm xác thực, khám phá và đóng góp câu hỏi, xác nhận siêu dữ liệu gợi ý từ AI, quản lý CV, phỏng vấn giọng nói, xem báo cáo 3 khối và quản trị; gọi các API công khai tới Spring Boot. | Không gọi trực tiếp FastAPI và không truy cập trực tiếp MySQL trong luồng vận hành. |
| Core Backend | Spring Boot trên Java 21, Spring Security, JPA và Hibernate | Xác thực JWT, phân quyền theo vai trò, xử lý nghiệp vụ và lưu trữ MySQL, quản lý quy trình kiểm duyệt câu hỏi, kích hoạt đồng bộ chỉ mục vector sau khi duyệt và điều phối phiên phỏng vấn. | Không nạp hoặc thực thi trực tiếp các mô hình AI nặng như Whisper, E5 hay Librosa trong máy ảo Java. |
| AI Service | FastAPI trên Python 3.11, PyTorch, Transformers, Librosa | Thực thi các chuỗi xử lý AI gồm tạo vector ngữ nghĩa, phát hiện trùng lặp, gợi ý siêu dữ liệu, phân tích CV, chọn câu hỏi, nhận dạng giọng nói, phân tích âm thanh, chấm điểm 3 khối và tổng hợp nhận xét. | Không ghi trực tiếp vào MySQL; không xử lý xác thực người dùng; không tự duyệt hoặc tự xóa câu hỏi nghi trùng. |
| Cơ sở dữ liệu | MySQL 8.x | Lưu trữ bền vững toàn bộ 22 bảng dữ liệu gồm người dùng, danh mục, câu hỏi, kiểm duyệt, cộng đồng, phiên phỏng vấn, kết quả chấm điểm và báo cáo. | Chỉ cho phép truy cập thông qua tầng Core Backend. |

Việc phân tách trách nhiệm theo Bảng 3.1 giúp giảm sự phụ thuộc chéo giữa mã nguồn Java và hệ sinh thái Python, đồng thời cho phép nâng cấp độc lập các mô hình AI hoặc mở rộng tài nguyên tính toán mà không làm gián đoạn tầng nghiệp vụ.

---

### 3.1.2. Giao tiếp API công khai và nội bộ

Toàn bộ yêu cầu từ trình duyệt đều đi qua nhóm giao diện lập trình ứng dụng công khai theo kiến trúc REST của Spring Boot theo chuẩn giao tiếp REST, trao đổi dữ liệu ở định dạng JSON và xác thực bằng thẻ JWT Bearer Token. Các cụm API chính tại tầng Core Backend bao gồm:

- Xác thực và quản lý người dùng: đảm nhiệm đăng ký, đăng nhập, cập nhật hồ sơ cá nhân và phân quyền giữa vai trò người dùng thông thường và quản trị viên.
- Danh mục và ngân hàng câu hỏi: phục vụ tra cứu cây phân loại chuyên môn, đóng góp câu hỏi mới kèm siêu dữ liệu gợi ý từ AI và thực hiện quy trình kiểm duyệt của quản trị viên.
- Tương tác cộng đồng: cung cấp các điểm giao tiếp cho kho câu hỏi đã phê duyệt gồm tìm kiếm theo từ khóa, lọc theo vị trí, chủ đề và độ khó, sắp xếp và phân trang; xem chi tiết câu hỏi; đánh dấu yêu thích hoặc bỏ sao kiểu GitHub; cũng như xem, đăng và xóa bình luận thảo luận.
- Quản lý CV, phiên phỏng vấn, trả lời và báo cáo: điều phối trọn vẹn vòng đời luyện tập từ tải lên hồ sơ CV, thiết lập phiên, nộp câu trả lời giọng nói đến chấm điểm, tổng hợp báo cáo, bảng điều khiển tổng quan, theo dõi tiến bộ và tra cứu lịch sử.

Tại tầng giao tiếp nội bộ, Spring Boot gọi sang 13 điểm giao tiếp của FastAPI gồm một điểm kiểm tra trạng thái dịch vụ và 12 điểm xử lý nghiệp vụ AI. Mọi yêu cầu xử lý AI đều bắt buộc đính kèm khóa xác thực nội bộ trong phần đầu yêu cầu để bảo vệ kênh liên dịch vụ và mã định danh tương quan nhằm truy vết nhật ký xuyên suốt hai tiến trình. Toàn bộ phản hồi từ FastAPI được đóng gói theo cấu trúc phản hồi thống nhất hoặc cấu trúc báo lỗi thống nhất, đi kèm thông tin siêu dữ liệu phiên bản gồm phiên bản mô hình, phiên bản chuỗi xử lý, phiên bản câu lệnh nhắc và phiên bản bộ tiêu chí chấm điểm. Danh mục đầy đủ các điểm giao tiếp nội bộ được liệt kê trong Bảng 3.2.

**Bảng 3.2. Danh mục các điểm giao tiếp nội bộ giữa Spring Boot và FastAPI**

| STT | Phương thức | Endpoint FastAPI | Chức năng chính |
|---:|---|---|---|
| 1 | GET | /health | Kiểm tra trạng thái hoạt động, phiên bản dịch vụ và thời gian chạy mà không yêu cầu khóa API nội bộ. |
| 2 | POST | /api/v1/embeddings | Tạo vector ngữ nghĩa 768 chiều đã chuẩn hóa L2 bằng mô hình multilingual-e5-base. |
| 3 | POST | /api/v1/embeddings/index/sync | Đồng bộ, cập nhật hoặc xóa vector của câu hỏi đã phê duyệt trong chỉ mục cục bộ. |
| 4 | POST | /api/v1/questions/duplicates | Tìm danh sách câu hỏi tương tự nhất kèm điểm tương đồng cosine để cảnh báo mà không tự động xóa. |
| 5 | POST | /api/v1/questions/suggest-metadata | Gợi ý 8 trường siêu dữ liệu theo lược đồ chuẩn cho luồng đóng góp câu hỏi và chế độ phỏng vấn tùy chỉnh. |
| 6 | POST | /api/v1/questions/score-candidates | Thực thi thuật toán chọn câu hỏi Question Selector không tốn token LLM, lọc cứng câu đã duyệt, cân bằng độ khó và đa dạng hóa nội dung. |
| 7 | POST | /api/v1/cv/parse | Đọc tệp CV định dạng PDF hoặc DOCX trong bộ nhớ RAM, phát hiện tệp PDF dạng ảnh quét, che thông tin cá nhân và trích xuất hồ sơ JSON. |
| 8 | POST | /api/v1/cv/personalization | Tổng hợp dữ liệu cá nhân hóa từ hồ sơ CV và mô tả công việc sao cho khớp trực tiếp đầu vào của thuật toán chọn câu hỏi. |
| 9 | POST | /api/v1/speech/transcribe | Nhận dạng giọng nói tiếng Việt mặc định bằng mô hình whisper-medium, giữ nguyên văn bản chuyển đổi gốc kèm mốc thời gian. |
| 10 | POST | /api/v1/audio/analyze | Trích xuất các đặc trưng âm thanh khách quan gồm hoạt động giọng nói, cao độ, năng lượng, tốc độ nói và tỷ lệ từ đệm. |
| 11 | POST | /api/v1/audio/process | Chuỗi xử lý gộp trong một lần tải tệp gồm tiền xử lý FFmpeg, nhận dạng giọng nói, phát hiện đoạn nói, phân tích Librosa và thống kê từ đệm. |
| 12 | POST | /api/v1/answers/evaluate | Chấm điểm lai theo 3 khối tách biệt, nhận trực tiếp các chỉ số âm thanh từ bước xử lý âm thanh gộp. |
| 13 | POST | /api/v1/reports/insights | Tổng hợp nhận xét và lộ trình ôn tập toàn phiên, trong đó Python bảo toàn điểm số và LLM không được chỉnh sửa điểm. |

Để minh họa sự phối hợp giữa 3 tầng trong ca sử dụng cốt lõi của hệ thống, Hình 3.2 trình bày sơ đồ tuần tự từ lúc ứng viên thiết lập phiên phỏng vấn đến khi nhận báo cáo kết quả.

> **[CHÈN HÌNH 3.2: Sơ đồ tuần tự luồng thiết lập phiên phỏng vấn, xử lý giọng nói và chấm điểm giữa Frontend, Spring Boot và FastAPI]**

*Hình 3.2. Sơ đồ tuần tự luồng thiết lập phiên phỏng vấn, xử lý giọng nói và chấm điểm*

Sơ đồ tại Hình 3.2 cho thấy tệp âm thanh được gửi một lần duy nhất qua điểm xử lý gộp của FastAPI nhằm loại bỏ chi phí truyền tải và giải mã lặp lại. Sau đó, Spring Boot lưu văn bản chuyển đổi cùng các chỉ số âm thanh vào MySQL trước khi chuyển sang bước chấm điểm câu trả lời.

---

## 3.2. Thiết kế cơ sở dữ liệu và chuẩn hóa dữ liệu

### 3.2.1. Lược đồ cơ sở dữ liệu MySQL

Cơ sở dữ liệu quan hệ mang tên smart_interview_db sử dụng bộ mã utf8mb4 với bảng đối chiếu chuẩn Unicode và bộ máy lưu trữ InnoDB, bao gồm tổng cộng 22 bảng. Lược đồ được chuẩn hóa nhằm hỗ trợ đầy đủ quan hệ nhiều nhiều của ngân hàng câu hỏi, quy trình kiểm duyệt, tương tác cộng đồng, hai chế độ phỏng vấn và lưu vết đánh giá 3 khối tách biệt. Sơ đồ thực thể liên kết ERD tổng thể được bố trí tại Hình 3.3.

> **[CHÈN HÌNH 3.3: Sơ đồ thực thể liên kết ERD của cơ sở dữ liệu smart_interview_db gồm 22 bảng và các khóa ngoại liên kết]**

*Hình 3.3. Sơ đồ thực thể liên kết ERD của cơ sở dữ liệu smart_interview_db*

Các bảng dữ liệu trong Hình 3.3 được phân thành 5 phân nhóm nghiệp vụ rõ ràng như tổng hợp ở Bảng 3.3.

**Bảng 3.3. Nhóm các bảng dữ liệu chính trong hệ thống**

| Phân nhóm nghiệp vụ | Danh sách bảng thực tế trong cơ sở dữ liệu | Vai trò lưu trữ chính |
|---|---|---|
| Người dùng và Hồ sơ CV, gồm 2 bảng | users, cvs | Lưu tài khoản, phân quyền người dùng và quản trị viên, cấp độ mục tiêu, thông tin tệp CV và kết quả hồ sơ trích xuất ở định dạng JSON. |
| Danh mục và Cấu hình, gồm 6 bảng | fields, positions, topics, interview_topics, interview_types, interview_configs | Lưu hệ thống phân loại công nghệ thông tin 3 cấp gồm 8 lĩnh vực, 27 vị trí và 58 chủ đề, trọng số chủ đề theo vị trí và cấu hình phiên phỏng vấn. |
| Ngân hàng câu hỏi, Kiểm duyệt và Cộng đồng, gồm 6 bảng | questions, question_positions, question_topics, question_moderation_logs, question_stars, question_comments | Lưu câu hỏi lược đồ chuẩn, liên kết nhiều nhiều với vị trí và chủ đề, lưu song song siêu dữ liệu gợi ý và siêu dữ liệu xác nhận, nhật ký kiểm duyệt, lượt đánh dấu yêu thích có ràng buộc duy nhất theo từng cặp câu hỏi và người dùng cùng bình luận cộng đồng. |
| Điều phối phiên phỏng vấn, gồm 3 bảng | interview_sessions, session_topic_distributions, session_questions | Lưu trạng thái phiên, chế độ phỏng vấn, phân bổ số câu theo chủ đề, danh sách câu hỏi chính và câu hỏi đào sâu kèm điểm chọn lọc và bản lưu trạng thái độc lập nội dung câu hỏi. |
| Trả lời, Phân tích và Đánh giá, gồm 5 bảng | answers, transcripts, audio_analysis, evaluations, session_reports | Lưu tệp âm thanh trả lời, văn bản chuyển đổi gốc và bản chỉnh sửa, đặc trưng trình bày âm thanh, điểm chuyên môn 4 thành phần kèm kiểm tra khái niệm, bằng chứng trích dẫn, nhận xét giao tiếp và báo cáo tổng hợp toàn phiên. |

Một điểm thiết kế quan trọng trong lược đồ Bảng 3.3 là cơ chế hỗ trợ đồng thời hai chế độ phỏng vấn thông qua trường chế độ phiên tại bảng quản lý phiên phỏng vấn cùng cặp trường mã câu hỏi cho phép để trống và trường bản lưu trạng thái độc lập kiểu JSON tại bảng danh sách câu hỏi trong phiên:

- Chế độ phỏng vấn chuẩn từ ngân hàng câu hỏi: câu hỏi được chọn từ tập các câu đã được phê duyệt trong ngân hàng chính thức, gắn mã liên kết tới câu hỏi gốc đồng thời lưu lại bản lưu trạng thái độc lập siêu dữ liệu tại thời điểm phỏng vấn nhằm bảo toàn tính nhất quán lịch sử nếu câu hỏi gốc được cập nhật về sau.
- Chế độ phỏng vấn tùy chỉnh do người dùng tự nhập câu hỏi: ứng viên tự nhập danh sách câu hỏi riêng và xác nhận nhanh bộ siêu dữ liệu gợi ý từ AI. Các câu hỏi này chỉ được lưu thành bản sao độc lập trong phiên phỏng vấn mà không gắn với mã câu hỏi của ngân hàng chính thức, không ghi vào bảng câu hỏi chung và không đồng bộ vào chỉ mục vector dùng chung.

Ngoài ra, bảng kết quả đánh giá loại bỏ hoàn toàn nhãn suy diễn tính cách, lưu tách biệt 4 điểm thành phần chuyên môn, điểm tổng kết, cờ đánh dấu tách riêng câu hỏi đào sâu khỏi điểm trung bình câu chính cùng 4 trường siêu dữ liệu phiên bản nhằm bảo đảm khả năng kiểm toán kết quả về sau.

---

### 3.2.2. Chuẩn hóa dữ liệu ngân hàng câu hỏi

Dữ liệu ngân hàng câu hỏi được chuẩn hóa theo hai đặc tả cố định là chuẩn lược đồ câu hỏi chuẩn và bộ phân loại chuyên môn chuẩn. Bộ dữ liệu khởi tạo gồm 255 câu hỏi tiếng Việt bao phủ 8 lĩnh vực công nghệ thông tin, 27 vị trí nghề nghiệp và 58 chủ đề chuyên môn, được kiểm định tự động bằng công cụ kiểm tra hợp lệ và xuất kèm mã băm SHA-256 trước khi nạp vào MySQL.

Mỗi bản ghi câu hỏi bắt buộc tuân thủ 5 tập giá trị phân loại chuẩn sau:

- Loại câu hỏi: gồm 7 nhóm là kỹ thuật, hành vi, kinh nghiệm, tình huống, giải quyết vấn đề, thiết kế hệ thống và câu hỏi đào sâu.
- Độ khó: gồm 3 mức là dễ, trung bình và khó.
- Cấp độ áp dụng: mảng chứa một hoặc nhiều bậc nghề nghiệp gồm thực tập sinh, mới ra trường, sơ cấp, trung cấp và cao cấp.
- Bậc nhận thức theo thang Bloom: gồm 6 mức là ghi nhớ, thông hiểu, vận dụng, phân tích, đánh giá và sáng tạo.
- Trạng thái kiểm duyệt: gồm 4 trạng thái là bản nháp, chờ duyệt, đã phê duyệt và bị từ chối.

Bên cạnh các trường phân loại trên, mỗi câu hỏi bắt buộc lưu trữ các thuộc tính phục vụ chấm điểm trực tiếp gồm danh sách khái niệm cốt lõi, từ khóa kỳ vọng, tối thiểu 2 tiêu chí chấm điểm và dàn ý câu trả lời mẫu. Nhờ cấu trúc đồng nhất này, chuỗi chấm điểm có thể vận hành ổn định trên cả câu hỏi chuẩn lẫn câu hỏi do người dùng tự tạo.

---

## 3.3. Thiết kế và cài đặt các thành phần xử lý AI

### 3.3.1. Biểu diễn ngữ nghĩa, phát hiện trùng lặp và gợi ý siêu dữ liệu

Hệ thống sử dụng mô hình nhúng đa ngôn ngữ multilingual-e5-base để tạo vector đặc trưng 768 chiều đã chuẩn hóa độ dài L2, tuân thủ quy ước gắn tiền tố truy vấn cho ngữ cảnh tìm kiếm và tiền tố đoạn văn cho nội dung câu hỏi. Chỉ mục vector cục bộ chỉ đồng bộ các câu hỏi đã đạt trạng thái phê duyệt thông qua điểm giao tiếp đồng bộ do Spring Boot kích hoạt ngay sau bước quản trị viên duyệt bài.

Dịch vụ phát hiện trùng lặp tính toán độ tương đồng cosine giữa câu hỏi mới đóng góp và tập vector câu hỏi đã phê duyệt, trả về danh sách các câu tương tự nhất kèm 4 mức phân loại:

- Trùng khớp hoặc gần như trùng hoàn toàn: độ tương đồng cosine từ 0,90 trở lên.
- Mức tương đồng cao: độ tương đồng cosine từ 0,85 đến dưới 0,90, đồng thời là ngưỡng kích hoạt cờ cảnh báo trùng lặp.
- Mức tương đồng trung bình: độ tương đồng cosine từ 0,80 đến dưới 0,85.
- Mức tương đồng thấp: độ tương đồng cosine nhỏ hơn 0,80.

Cơ chế kiểm tra trùng lặp chỉ đóng vai trò cảnh báo hỗ trợ quản trị viên ra quyết định, tuyệt đối không tự động xóa hoặc từ chối câu hỏi đóng góp. Song song đó, dịch vụ gợi ý siêu dữ liệu được tách biệt hoàn toàn khỏi dịch vụ nhúng vector, sử dụng mô hình ngôn ngữ lớn với ngữ cảnh động để đề xuất đúng 8 trường siêu dữ liệu bắt buộc đã kiểm định chặt bằng Pydantic gồm loại câu hỏi, độ khó, cấp độ áp dụng, bậc nhận thức, khái niệm cốt lõi, từ khóa kỳ vọng, tiêu chí chấm điểm và dàn ý câu trả lời. Người đóng góp bắt buộc xem lại và xác nhận hoặc chỉnh sửa từng trường; hệ thống lưu song song cả bản gợi ý gốc của AI và bản người dùng xác nhận vào MySQL để phục vụ kiểm duyệt và truy vết.

---

### 3.3.2. Phân tích CV và trích xuất dữ liệu cá nhân hóa

Chuỗi xử lý phân tích CV tiếp nhận tệp định dạng PDF hoặc DOCX với giới hạn dung lượng tối đa 10 MB và đọc toàn bộ dữ liệu trực tiếp trong bộ nhớ RAM mà không lưu trữ tệp CV lâu dài trên ổ đĩa của dịch vụ AI. Đối với tệp PDF không thể trích xuất văn bản do được tạo từ ảnh quét, hệ thống phát hiện sớm và trả mã lỗi chuẩn để hướng dẫn người dùng tải lên tệp hợp lệ.

Trước khi gửi văn bản hồ sơ tới mô hình ngôn ngữ lớn ở mức nhiệt độ bằng 0 nhằm giữ đầu ra ổn định, tầng tiền xử lý thực hiện che giấu thông tin định danh cá nhân như địa chỉ email và số điện thoại, đồng thời cô lập nội dung văn bản đầu vào để chống tấn công chèn câu lệnh độc hại. Hồ sơ JSON trích xuất sau đó được chuẩn hóa tên kỹ năng và ánh xạ trực tiếp về bộ phân loại chuyên môn chuẩn.

Ở bước kế tiếp, hệ thống vận hành hoàn toàn bằng logic tất định trong Python không tiêu tốn token LLM để đối chiếu hồ sơ CV đã phân tích, vị trí ứng tuyển, cấp độ mục tiêu và nội dung mô tả công việc nếu người dùng cung cấp. Đầu ra bao gồm các nhóm thông tin có cấu trúc như kỹ năng trích xuất từ CV, tóm tắt hồ sơ, từ khóa trọng tâm, danh sách chủ đề phù hợp, gợi ý phân bổ số câu theo chủ đề, khoảng trống kỹ năng, chủ đề cần kiểm chứng và gợi ý câu hỏi khai thác dự án, khớp trực tiếp với đầu vào của thuật toán chọn câu hỏi.

---

### 3.3.3. Thuật toán chọn câu hỏi Question Selector

Thuật toán chọn câu hỏi Question Selector được thiết kế chạy hoàn toàn cục bộ không tiêu tốn token LLM nhằm bảo đảm độ trễ thấp, tính lặp lại và kiểm soát chặt chất lượng bộ đề. Quy trình gồm 5 bước nối tiếp như minh họa ở Hình 3.4:

1. Lọc cứng nguồn câu hỏi: loại bỏ tuyệt đối 100% câu hỏi chưa đạt trạng thái phê duyệt cùng các câu không thỏa mãn ràng buộc vị trí ứng tuyển hoặc nằm trong danh sách loại trừ.
2. Truy xuất vector cục bộ: tra cứu vector câu hỏi ứng viên và lịch sử câu đã làm với thời gian truy xuất hằng số từ chỉ mục cục bộ, chỉ mã hóa bổ sung chuỗi ngữ cảnh truy vấn ghép từ vị trí, chủ đề, kỹ năng CV, từ khóa trọng tâm và tóm tắt hồ sơ.
3. Tính điểm theo 4 thành phần: mỗi câu hỏi ứng viên được chấm theo tổng trọng số mặc định gồm độ liên quan chiếm trọng số 0,35 kết hợp khớp siêu dữ liệu và độ tương đồng ngữ nghĩa; tính mới mẻ chiếm trọng số 0,25 nhằm giảm điểm các câu gần nghĩa hoặc lặp chủ đề với lịch sử đã làm; tính đa dạng chiếm trọng số 0,20 đánh giá sự phong phú theo chủ đề, loại câu hỏi, bậc nhận thức và khoảng cách ngữ nghĩa với tập đã chọn; cùng mức độ phù hợp độ khó chiếm trọng số 0,20 thông qua ma trận đối chiếu giữa cấp độ mục tiêu và độ khó câu hỏi.
4. Chọn tuần tự có đa dạng hóa MMR và phân bổ chủ đề: tính hạn mức số câu cho từng chủ đề bằng phương pháp số dư lớn nhất, sau đó áp dụng chiến lược chọn tuần tự kết hợp thuật toán Maximal Marginal Relevance viết tắt là MMR nhằm cân bằng giữa độ liên quan và tính đa dạng ngữ nghĩa trong cùng một phiên [4].
5. Sắp xếp trình tự phỏng vấn và phát cảnh báo: sắp xếp các câu hỏi đã chọn theo độ khó tăng dần từ dễ chuyển sang trung bình rồi sang khó, đồng thời tăng dần theo bậc nhận thức Bloom khi cùng độ khó. Hệ thống sinh lý do chọn câu hỏi minh bạch và phát ra 4 mã cảnh báo chuẩn khi không đủ câu đã duyệt, chưa đạt hạn mức chủ đề, lệch độ khó mục tiêu hoặc có khả năng lặp nội dung.

> **[CHÈN HÌNH 3.4: Sơ đồ quy trình cá nhân hóa từ CV và thuật toán chọn câu hỏi 5 bước của Question Selector]**

*Hình 3.4. Sơ đồ quy trình cá nhân hóa và chọn câu hỏi Question Selector*

Nhờ tách biệt hoàn toàn bước cá nhân hóa và chọn câu hỏi khỏi mô hình ngôn ngữ lớn, quy trình ở Hình 3.4 vừa loại bỏ rủi ro sinh câu hỏi ngoài phạm vi kiểm duyệt vừa bảo đảm ứng viên luôn nhận được bộ câu hỏi bám sát CV và có độ khó tăng tiến hợp lý.

---

### 3.3.4. Nhận dạng giọng nói và phân tích âm thanh

Để xử lý phản hồi giọng nói tiếng Việt có pha trộn thuật ngữ công nghệ thông tin tiếng Anh, hệ thống cung cấp chuỗi xử lý âm thanh gộp cho phép hoàn tất toàn bộ khâu trích xuất chỉ trong một lần tải tệp lên, hỗ trợ các định dạng WebM sử dụng bộ mã hóa Opus, WAV, MP3 và M4A. Các giai đoạn xử lý bên trong chuỗi này gồm:

- Kiểm tra an toàn và tiền xử lý bằng FFmpeg: xác thực chữ ký nhị phân thực tế của tệp thay vì chỉ tin cậy thông tin tiêu đề, chuyển đổi âm thanh về định dạng chuẩn 16 kHz đơn kênh và tự động xóa tệp tạm ngay khi hoàn tất xử lý.
- Nhận dạng giọng nói tự động: sử dụng kiến trúc Whisper [1] với mô hình mặc định whisper-medium và hỗ trợ chuyển đổi linh hoạt sang PhoWhisper-small [2] hoặc whisper-small thông qua cấu hình biến môi trường. Chuỗi xử lý áp dụng bộ phát hiện đoạn nói để cắt khoảng lặng nhằm hạn chế hiện tượng lặp chữ ảo, đồng thời hỗ trợ truyền ngữ cảnh khởi tạo và danh sách từ khóa chuyên ngành từ câu hỏi để tăng độ chính xác nhận dạng từ tiếng Anh xen kẽ, vẫn giữ nguyên văn bản chuyển đổi gốc kèm dấu thời gian từng phân đoạn.
- Phân tích đặc trưng âm thanh khách quan: kết hợp phát hiện đoạn nói và thư viện Librosa [6] trên tín hiệu âm thanh cùng văn bản chuyển đổi để trích xuất các chỉ số định lượng gồm tổng thời lượng tệp, thời lượng phát biểu thực tế, tỷ lệ im lặng, tốc độ nói tính theo số từ trên phút, số lần và tổng thời gian ngập ngừng dài, số lượng và tỷ lệ từ đệm tiếng Việt, trung bình và độ lệch chuẩn năng lượng giọng nói cùng trung bình và độ lệch chuẩn tần số cơ bản cao độ.

Toàn bộ các chỉ số âm thanh đều phân biệt rõ trạng thái thiếu dữ liệu với giá trị bằng 0 và chỉ dùng để mô tả đặc trưng trình bày trung tính mà không suy diễn cảm xúc hay tính cách của ứng viên.

---

### 3.3.5. Chấm điểm câu trả lời lai 3 khối và tổng hợp nhận xét toàn phiên

Hệ thống áp dụng kiến trúc chấm điểm lai kết hợp xử lý Python tất định, mô hình nhúng ngữ nghĩa và phương pháp dùng mô hình ngôn ngữ lớn làm giám khảo [5]. Quy trình chấm điểm được thực thi qua 4 tầng liên tiếp:

1. Cổng tiền kiểm tra bằng Python không tốn token LLM: chuẩn hóa bảng mã Unicode về dạng NFC, đếm số từ có nghĩa sau khi loại trừ từ đệm đơn lẻ, chặn sớm các câu trả lời rỗng hoặc ít hơn 5 từ có nghĩa và phân loại ý định người dùng thành 3 nhóm là trả lời câu hỏi, bỏ qua câu hỏi hoặc yêu cầu làm rõ. Trước khi đưa vào câu lệnh chấm điểm, văn bản câu trả lời được cô lập trong thẻ đánh dấu riêng và vô hiệu hóa mọi thẻ giả mạo nhằm ngăn chặn tấn công chèn câu lệnh.
2. Kiểm tra tương đồng ngữ nghĩa: mô hình multilingual-e5-base tính độ tương đồng cosine giữa ngữ cảnh câu hỏi kèm khái niệm cốt lõi và dàn ý mẫu với văn bản trả lời của ứng viên, phân loại tín hiệu phụ thành mức cao khi từ 0,80 trở lên, mức trung bình khi từ 0,65 đến dưới 0,80 và mức thấp khi nhỏ hơn 0,65. Tín hiệu này chỉ đóng vai trò tham chiếu bổ trợ, không thay thế điểm tiêu chí chuyên môn.
3. Đánh giá theo bộ tiêu chí phiên bản hóa bằng LLM ở nhiệt độ bằng 0: hệ thống tự động chọn một trong 3 bộ tiêu chí chấm điểm tùy theo loại câu hỏi:
   + Bộ tiêu chí kỹ thuật áp dụng cho câu kỹ thuật, thiết kế hệ thống và giải quyết vấn đề với trọng số nội dung 0,40, độ liên quan 0,20, từ khóa 0,15 và độ đầy đủ 0,25.
   + Bộ tiêu chí hành vi áp dụng cho câu hành vi, kinh nghiệm và tình huống theo khung STAR với trọng số nội dung hành động và kết quả 0,35, độ liên quan bối cảnh và nhiệm vụ 0,25, từ khóa 0,15 và độ đầy đủ theo khung STAR 0,25.
   + Bộ tiêu chí câu hỏi đào sâu được tách khỏi điểm trung bình câu chính với trọng số độ liên quan 0,30, độ chính xác 0,40 và chiều sâu phân tích 0,30.

   Câu lệnh chấm điểm áp dụng thiết kế phần tĩnh đặt trước phần động, bật cơ chế bỏ qua lỗi chính tả phát sinh từ nhận dạng giọng nói, chấm theo thang số nguyên rời rạc từ 0 đến 4, bắt buộc đối chiếu từng khái niệm cốt lõi theo 3 mức đạt đầy đủ, đạt một phần hoặc còn thiếu và trích dẫn bằng chứng trực tiếp từ văn bản trả lời. Phản hồi JSON được kiểm định bằng Pydantic kèm tối đa một lần gọi sửa cấu trúc nếu sai định dạng.
4. Bộ tổng hợp điểm tất định bằng Python: quy đổi tất định điểm rời rạc từ thang 0 đến 4 sang thang 0 đến 100 bằng cách nhân mỗi điểm tiêu chí với 25,0, sau đó Python tự tính toán các điểm thành phần và điểm tổng kết theo đúng trọng số cố định mà không cho phép mô hình ngôn ngữ lớn tự cộng điểm.

Kết quả đầu ra của mỗi câu trả lời luôn được tách biệt thành 3 khối độc lập như mô tả trong Bảng 3.4.

**Bảng 3.4. Cấu trúc 3 khối đánh giá tách biệt của hệ thống**

| Khối đánh giá | Dữ liệu đầu vào | Chỉ số và thông tin đầu ra | Quy tắc tách biệt bắt buộc |
|---|---|---|---|
| Khối 1: Đánh giá chuyên môn | Văn bản trả lời, bản lưu trạng thái độc lập và bộ tiêu chí chấm điểm | Bốn điểm thành phần chuyên môn gồm nội dung, độ liên quan, từ khóa và độ đầy đủ; điểm tổng kết thang 0 đến 100; bảng kiểm tra khái niệm cốt lõi; bằng chứng trích dẫn; điểm mạnh và hướng cải thiện. | Chỉ dựa trên nội dung chuyên môn; không cộng hoặc trừ điểm từ chỉ số âm thanh; câu hỏi đào sâu không trộn vào điểm trung bình câu chính. |
| Khối 2: Chỉ số trình bày | Các chỉ số âm thanh từ bước xử lý âm thanh gộp | Cờ sẵn sàng dữ liệu, thời lượng âm thanh, thời lượng phát biểu, tỷ lệ im lặng, tốc độ nói, số lần ngập ngừng dài, số lượng và tỷ lệ từ đệm, cao độ trung bình, năng lượng trung bình và các nhận xét mô tả trung tính. | Chỉ hiển thị số liệu định lượng và quan sát khách quan; không suy diễn cảm xúc hoặc tính cách. |
| Khối 3: Giao tiếp và mạch lạc | Văn bản trả lời kèm bằng chứng trích dẫn | Đánh giá cấu trúc trình bày, độ mạch lạc và thái độ giao tiếp chuyên nghiệp dựa trên trích dẫn cụ thể. | Độc lập hoàn toàn với điểm tổng kết chuyên môn; tuyệt đối không sinh nhãn đánh giá tính cách. |

Ở bước cuối phiên, dịch vụ tổng hợp báo cáo dùng Python tính điểm trung bình các câu chính, phân tích kết quả theo từng chủ đề và tổng hợp số liệu âm thanh, sau đó giao cho mô hình ngôn ngữ lớn viết nhận xét tổng quan, điểm mạnh, điểm yếu và lộ trình ôn tập theo từng tuần với ràng buộc cứng không được chỉnh sửa điểm số đã chấm. Toàn bộ luồng chấm điểm lai và cơ chế dự phòng được thể hiện ở Hình 3.5.

> **[CHÈN HÌNH 3.5: Sơ đồ quy trình chấm điểm lai 3 khối tách biệt và cơ chế dự phòng khi gọi mô hình ngôn ngữ lớn]**

*Hình 3.5. Sơ đồ quy trình chấm điểm lai 3 khối và cơ chế dự phòng*

Thiết kế tách biệt tại Bảng 3.4 và Hình 3.5 giúp khắc phục tình trạng điểm số thiếu ổn định khi chấm trực tiếp bằng mô hình ngôn ngữ lớn, đồng thời mang lại phản hồi minh bạch và có căn cứ cho người học.

---

## 3.4. Chi tiết chức năng và giao diện người dùng trên nền tảng Next.js

Tầng giao diện được xây dựng bằng Next.js theo kiến trúc App Router với cấu trúc định tuyến phân tách rõ ba khu vực gồm khu vực công khai, khu vực dành cho người dùng đã đăng nhập và phân hệ quản trị.

### 3.4.1. Giao diện trang chủ, xác thực, tổng quan và theo dõi tiến bộ

Nhóm trang khởi đầu bao gồm trang giới thiệu hệ thống, trang đăng nhập, trang đăng ký tài khoản, trang khôi phục mật khẩu và trang cài đặt cá nhân. Sau khi đăng nhập thành công bằng mã xác thực JWT, người dùng được điều hướng tới bảng điều khiển tổng quan hiển thị thống kê số phiên đã hoàn thành, điểm trung bình, danh sách các phiên gần đây và lối tắt bắt đầu luyện tập nhanh. Trang theo dõi tiến bộ trực quan hóa xu hướng điểm số theo thời gian cùng mức độ thành thạo theo từng chủ đề chuyên môn. Các giao diện này được minh họa tại Hình 3.6 và Hình 3.7.

> **[CHÈN HÌNH 3.6: Ảnh chụp giao diện trang chủ giới thiệu hệ thống và màn hình đăng nhập]**

*Hình 3.6. Giao diện trang chủ và đăng nhập*

> **[CHÈN HÌNH 3.7: Ảnh chụp giao diện bảng điều khiển tổng quan Dashboard và biểu đồ theo dõi tiến bộ theo chủ đề]**

*Hình 3.7. Giao diện bảng điều khiển tổng quan và biểu đồ theo dõi tiến bộ*

Giao diện tổng quan tại Hình 3.7 giúp ứng viên nhanh chóng nắm bắt điểm mạnh và điểm yếu hiện tại để lựa chọn chủ đề ôn luyện phù hợp ở các phiên tiếp theo.

---

### 3.4.2. Giao diện khám phá, tìm kiếm, đánh dấu yêu thích, bình luận và đóng góp câu hỏi

Trang ngân hàng câu hỏi cộng đồng cho phép người dùng tra cứu kho câu hỏi đã được phê duyệt thông qua thanh tìm kiếm từ khóa kết hợp bộ lọc đa chiều theo vị trí ứng tuyển, chủ đề chuyên môn, độ khó và tiêu chí sắp xếp theo mới nhất hoặc phổ biến theo lượt sao. Trên mỗi câu hỏi, người dùng có thể thực hiện hai tương tác cộng đồng trực tiếp:

- Đánh dấu yêu thích kiểu GitHub: nhấn bật hoặc tắt trạng thái yêu thích và cập nhật tức thời bộ đếm lượt sao với ràng buộc mỗi tài khoản chỉ được tính tối đa một sao cho mỗi câu hỏi.
- Bình luận thảo luận: xem danh sách góp ý của cộng đồng, gửi bình luận chia sẻ cách tiếp cận câu trả lời hoặc xóa bình luận do người dùng đó đăng tải.

Trang đóng góp câu hỏi cung cấp biểu mẫu nhập nội dung câu hỏi, chọn vị trí và chủ đề, sau đó kích hoạt AI gợi ý tự động 8 trường siêu dữ liệu chuẩn kèm cảnh báo trùng lặp nếu phát hiện câu hỏi tương tự. Giao diện yêu cầu người đóng góp rà soát và xác nhận từng trường siêu dữ liệu trước khi gửi lên hàng đợi chờ duyệt để quản trị viên thẩm định tại phân hệ kiểm duyệt. Hình 3.8 và Hình 3.9 minh họa luồng khám phá cộng đồng và đóng góp câu hỏi.

> **[CHÈN HÌNH 3.8: Ảnh chụp giao diện tìm kiếm, lọc đa chiều, đánh dấu yêu thích (gắn sao) và bình luận câu hỏi cộng đồng]**

*Hình 3.8. Giao diện tìm kiếm, đánh dấu yêu thích và bình luận câu hỏi cộng đồng*

> **[CHÈN HÌNH 3.9: Ảnh chụp giao diện đóng góp câu hỏi, hiển thị cảnh báo trùng lặp và xác nhận 8 trường siêu dữ liệu gợi ý từ AI]**

*Hình 3.9. Giao diện đóng góp câu hỏi và xác nhận siêu dữ liệu gợi ý từ AI*

Cơ chế tương tác cộng đồng kết hợp bước xác nhận siêu dữ liệu trước khi gửi như trong Hình 3.8 và Hình 3.9 vừa tăng tính gắn kết người dùng vừa giảm tải đáng kể công sức biên tập cho quản trị viên.

---

### 3.4.3. Giao diện quản lý CV, thiết lập và phòng phỏng vấn giọng nói

Trang quản lý hồ sơ cho phép người dùng tải lên tệp CV định dạng PDF hoặc DOCX, theo dõi trạng thái phân tích và xem danh sách kỹ năng, kinh nghiệm cùng các chủ đề chuyên môn được trích xuất tự động. Tại trang thiết lập phiên phỏng vấn, người dùng có thể lựa chọn giữa hai chế độ:

- Chế độ phỏng vấn chuẩn từ ngân hàng câu hỏi: chọn vị trí ứng tuyển, cấp độ mục tiêu, số lượng câu hỏi, chọn CV đã phân tích và tùy chọn dán nội dung mô tả công việc để hệ thống tự động sinh bộ câu hỏi cá nhân hóa.
- Chế độ phỏng vấn tùy chỉnh do người dùng tự nhập câu hỏi: tự nhập danh sách câu hỏi mong muốn, gọi AI gợi ý nhanh bộ tiêu chí chấm điểm tạm thời và xác nhận trước khi bước vào phòng phỏng vấn.

Trong phòng phỏng vấn tương tác, hệ thống hiển thị lần lượt từng câu hỏi, đồng hồ đếm thời gian, trình ghi âm trực tiếp trên trình duyệt theo định dạng WebM sử dụng bộ mã hóa Opus kèm tùy chọn nhập văn bản bổ trợ, cho phép chuyển câu hoặc trả lời câu hỏi đào sâu khi có yêu cầu. Các giao diện của giai đoạn này được thể hiện từ Hình 3.10 đến Hình 3.12.

> **[CHÈN HÌNH 3.10: Ảnh chụp giao diện tải lên tệp CV và hiển thị kỹ năng, kinh nghiệm đã trích xuất]**

*Hình 3.10. Giao diện tải lên và phân tích CV*

> **[CHÈN HÌNH 3.11: Ảnh chụp giao diện thiết lập phiên phỏng vấn với hai chế độ chuẩn và tùy chỉnh]**

*Hình 3.11. Giao diện thiết lập phiên phỏng vấn chế độ chuẩn và chế độ tùy chỉnh*

> **[CHÈN HÌNH 3.12: Ảnh chụp giao diện phòng phỏng vấn tương tác giọng nói với trình ghi âm trực tiếp và đồng hồ đếm thời gian]**

*Hình 3.12. Giao diện phòng phỏng vấn tương tác giọng nói*

Luồng giao diện liên mạch từ tải CV đến phòng phỏng vấn giọng nói giúp người học mô phỏng sát trải nghiệm phỏng vấn thực tế và giảm đáng kể thao tác cấu hình thủ công.

---

### 3.4.4. Giao diện theo dõi xử lý, báo cáo 3 khối và lịch sử

Sau khi kết thúc phiên phỏng vấn, ứng viên được chuyển tới màn hình theo dõi tiến trình xử lý hiển thị trạng thái nhận dạng giọng nói, chấm điểm từng câu và tổng hợp báo cáo. Khi hoàn tất, trang báo cáo chi tiết trình bày điểm tổng kết, biểu đồ phân bổ theo chủ đề, nhận xét tổng quan, lộ trình ôn tập và chi tiết từng câu trả lời theo đúng cấu trúc 3 khối tách biệt gồm điểm chuyên môn kèm kiểm tra khái niệm và bằng chứng trích dẫn, chỉ số trình bày âm thanh và nhận xét giao tiếp.

Bên cạnh đó, trang lịch sử lưu trữ danh sách toàn bộ các phiên phỏng vấn trước đây kèm trạng thái, chế độ phiên và điểm số để ứng viên dễ dàng tra cứu lại bất kỳ lúc nào. Hình 3.13 và Hình 3.14 minh họa giao diện báo cáo và lịch sử phiên.

> **[CHÈN HÌNH 3.13: Ảnh chụp giao diện báo cáo chi tiết kết quả 3 khối tách biệt và lộ trình ôn tập theo tuần]**

*Hình 3.13. Giao diện báo cáo chi tiết kết quả 3 khối và lộ trình ôn tập*

> **[CHÈN HÌNH 3.14: Ảnh chụp giao diện danh sách lịch sử các phiên phỏng vấn đã thực hiện]**

*Hình 3.14. Giao diện lịch sử các phiên phỏng vấn*

Cách trình bày tách biệt 3 khối trên màn hình báo cáo ở Hình 3.13 giúp ứng viên phân biệt rõ lỗ hổng về kiến thức chuyên môn với hạn chế về tốc độ nói hay độ trôi chảy khi trình bày.

---

## 3.5. Bảo đảm độ tin cậy, bảo mật và khả năng truy vết

Để hệ thống vận hành ổn định trong môi trường thực tế khi tích hợp nhiều mô hình AI cục bộ và dịch vụ mô hình ngôn ngữ lớn bên ngoài, các cơ chế bảo vệ đa tầng được cài đặt xuyên suốt từ tầng Core Backend tới tầng AI Service:

- Xác thực và phân quyền chặt chẽ: toàn bộ các điểm giao tiếp công khai của Spring Boot được bảo vệ bằng JWT và kiểm tra vai trò người dùng thông thường hoặc quản trị viên, trong khi mọi điểm xử lý của FastAPI yêu cầu khớp khóa bí mật nội bộ và không mở trực tiếp cho trình duyệt.
- Khả năng chịu lỗi tại lớp kết nối LLM: toàn bộ địa chỉ cổng kết nối, khóa API, mô hình chính và danh sách mô hình dự phòng được cấu hình tập trung qua biến môi trường. Hệ thống thiết lập thời gian chờ mặc định 45 giây, số lần thử lại tối đa 2 lần, tự động chuyển sang mô hình dự phòng khi mô hình chính gặp lỗi và kiểm định lại toàn bộ đầu ra JSON bằng Pydantic trước khi trả về Spring Boot.
- Bảo vệ dữ liệu nhạy cảm và chống tấn công đầu vào: tệp CV được đọc hoàn toàn trong bộ nhớ RAM và che giấu thông tin cá nhân như email và số điện thoại trước khi gửi tới LLM; tệp âm thanh được kiểm tra chữ ký nhị phân và xóa tệp tạm ngay sau khi trích xuất; văn bản trả lời của ứng viên được bọc trong thẻ cô lập có bộ lọc thẻ đóng giả mạo nhằm ngăn chặn tấn công chèn câu lệnh.
- Cô lập dữ liệu câu hỏi tùy chỉnh: mọi câu hỏi tự tạo trong chế độ phỏng vấn tùy chỉnh chỉ lưu dưới dạng bản sao độc lập trong phiên phỏng vấn mà không gắn mã câu hỏi chính thức, tuyệt đối không trộn vào ngân hàng câu hỏi chung và chỉ mục vector dùng chung.
- Khả năng truy vết toàn diện: mỗi yêu cầu liên dịch vụ gắn một mã định danh tương quan xuyên suốt nhật ký của Spring Boot và FastAPI, tuyệt đối không ghi khóa API hay nội dung nhạy cảm vào tệp nhật ký. Đồng thời, mọi bản ghi đánh giá và báo cáo trong MySQL lưu đầy đủ bộ 4 siêu dữ liệu phiên bản cùng nhật ký kiểm duyệt câu hỏi để phục vụ đối chiếu và kiểm toán.

---

## 3.6. Tổng kết chương

Chương 3 đã trình bày đầy đủ thiết kế kiến trúc và chi tiết cài đặt của hệ thống Smart Interview trên cả ba tầng Frontend Next.js, Core Backend Spring Boot và AI Service FastAPI. Hệ thống đã chuẩn hóa 22 bảng dữ liệu trong MySQL, xây dựng 13 điểm giao tiếp nội bộ phục vụ trọn vẹn các bài toán từ nhúng ngữ nghĩa, kiểm tra trùng lặp, phân tích CV, chọn câu hỏi không tốn token LLM, xử lý giọng nói tiếng Việt đến chấm điểm lai 3 khối tách biệt. Kết quả cài đặt này là cơ sở trực tiếp để tiến hành đánh giá thực nghiệm, đo đạc hiệu năng và kiểm thử tích hợp ở Chương 4.
