## LỜI CẢM ƠN

Trước hết, em xin gửi lời cảm ơn chân thành đến Quý Thầy, Cô Trường Công nghệ Thông tin và Truyền thông, Đại học Cần Thơ đã tận tình giảng dạy và trang bị cho em nền tảng kiến thức vững chắc trong suốt quá trình học tập.

Em xin bày tỏ lòng biết ơn sâu sắc đến PGS.TS. Trần Công Án, người đã trực tiếp định hướng đề tài, góp ý chuyên môn và theo sát giúp em hoàn thành Niên luận ngành đúng tiến độ và đảm bảo tính khoa học.

Cuối cùng, em xin cảm ơn gia đình và bạn bè đã luôn động viên, hỗ trợ em trong suốt thời gian thực hiện đề tài. Dù đã cố gắng hoàn thiện hệ thống và báo cáo tốt nhất trong khả năng, niên luận khó tránh khỏi những thiếu sót; em rất mong nhận được ý kiến đóng góp quý báu từ Quý Thầy, Cô trong Hội đồng.

*Cần Thơ, tháng 12 năm 2026*  
**Sinh viên thực hiện**  
**Võ Thành Đạt Thịnh**

---

## LỜI CAM ĐOAN

Em là Võ Thành Đạt Thịnh, mã số sinh viên B2306586, sinh viên ngành Công nghệ thông tin, xin cam đoan báo cáo Niên luận ngành với đề tài "Xây dựng hệ thống luyện phỏng vấn thông minh dựa trên tương tác giọng nói và chấm điểm tự động" là kết quả nghiên cứu và triển khai nghiêm túc của bản thân dưới sự hướng dẫn của PGS.TS. Trần Công Án.

Toàn bộ mã nguồn, dữ liệu thực nghiệm, số liệu đo đạc và nội dung trình bày trong báo cáo đều trung thực, phản ánh đúng kết quả vận hành thực tế của hệ thống; các tài liệu tham khảo và thư viện mã nguồn mở sử dụng đều được trích dẫn đầy đủ, rõ ràng. Em xin chịu hoàn toàn trách nhiệm trước Trường và Hội đồng nếu có bất kỳ sai phạm nào liên quan đến tính trung thực học thuật.

*Cần Thơ, tháng 12 năm 2026*  
**Sinh viên thực hiện**  
**Võ Thành Đạt Thịnh**

---

## TÓM TẮT

Niên luận xây dựng Smart Interview System, một hệ thống luyện phỏng vấn trực tuyến cho lĩnh vực Công nghệ thông tin dựa trên tương tác giọng nói và chấm điểm tự động. Hệ thống áp dụng kiến trúc ba tầng tách biệt rõ ranh giới sở hữu gồm giao diện người dùng xây dựng bằng Next.js, tầng lõi nghiệp vụ đóng vai trò nguồn dữ liệu chuẩn duy nhất (Single Source of Truth) với Spring Boot kết hợp MySQL 8.x, cùng dịch vụ trí tuệ nhân tạo nội bộ phát triển trên FastAPI. Cách tổ chức này đảm bảo tính nhất quán dữ liệu, bảo mật xác thực và khả năng mở rộng độc lập giữa luồng nghiệp vụ web và các mô hình xử lý ngôn ngữ, giọng nói.

Về mặt dữ liệu và trí tuệ nhân tạo, hệ thống xây dựng ngân hàng chuẩn hóa gồm 255 câu hỏi thuộc 8 lĩnh vực, 27 vị trí và 58 chủ đề. Nền tảng hỗ trợ hai chế độ luyện tập gồm chế độ chuẩn lấy từ ngân hàng câu hỏi và chế độ tùy chỉnh do người dùng tự nhập, đồng thời cung cấp các tính năng khám phá, tìm kiếm, đánh dấu yêu thích (gắn sao), bình luận và đóng góp câu hỏi có kiểm duyệt cộng đồng. Chuỗi xử lý trí tuệ nhân tạo tích hợp phân tích hồ sơ ứng tuyển định dạng PDF hoặc DOCX có ẩn danh dữ liệu nhạy cảm, lựa chọn câu hỏi cá nhân hóa theo thuật toán Maximal Marginal Relevance không tiêu tốn token của mô hình ngôn ngữ lớn, nhận dạng tiếng nói tự động bằng Whisper và PhoWhisper kết hợp trích xuất đặc trưng âm thanh khách quan bằng Librosa, và cơ chế chấm điểm kết hợp gồm ba khối tách biệt là điểm chuyên môn, chỉ số trình bày và nhận xét giao tiếp. Kết quả thực nghiệm trên phần cứng cục bộ NVIDIA RTX 2050 dung lượng 4 GB VRAM cho thấy cấu hình lai khuyến nghị gồm multilingual-e5-base chạy trên CPU kết hợp PhoWhisper Small chạy trên GPU ở chế độ FP16 chỉ tiêu thụ đỉnh 954,0 MB VRAM, còn trống 3.141,5 MB VRAM và dùng 3.012,2 MB RAM, đảm bảo vận hành ổn định toàn bộ chuỗi nghiệp vụ từ chọn câu hỏi, ghi âm đến chấm điểm và tổng hợp báo cáo tiến bộ.

**Từ khóa:** Luyện phỏng vấn thông minh, Nhận dạng tiếng nói tự động, Chấm điểm kết hợp, Maximal Marginal Relevance, Kiến trúc ba tầng, Phân tích âm thanh.

---

## ABSTRACT

This thesis presents Smart Interview System, an intelligent mock interview platform for the Information Technology domain powered by voice interaction and automated scoring. The platform adopts a decoupled three-tier architecture with strict ownership boundaries comprising a Next.js web frontend, a Spring Boot and MySQL 8.x core backend acting as the Single Source of Truth, and an internal Python FastAPI AI service. This separation guarantees data consistency, authentication security, and independent scalability between transactional web workflows and speech or language processing pipelines.

On the data and AI side, the system establishes a standardized question bank of 255 IT questions spanning 8 fields, 27 positions, and 58 topics. It supports both standard bank-driven interviews and custom user-authored sessions, along with community question browsing, search, starring, commenting, and moderated contributions. The AI layer integrates CV parsing with personally identifiable information masking, zero-LLM-token question selection via Maximal Marginal Relevance, Automatic Speech Recognition using Whisper or PhoWhisper coupled with objective Librosa acoustic feature extraction, and a hybrid three-block evaluation mechanism separating technical scoring, delivery metrics, and communication feedback. Experiments on a local NVIDIA RTX 2050 GPU with 4 GB VRAM confirm that the recommended hybrid concurrent setup running multilingual-e5-base on CPU and PhoWhisper Small in half-precision FP16 on GPU consumes only 954.0 MB peak VRAM, leaving 3,141.5 MB free, and uses 3,012.2 MB RSS RAM, enabling reliable end-to-end voice mock interviews and automated progress reporting.

**Keywords:** Intelligent Mock Interview, Automatic Speech Recognition, Hybrid Scoring, Maximal Marginal Relevance, Three-Tier Architecture, Acoustic Analysis.

---

---

## MỤC LỤC

- CHƯƠNG 1. GIỚI THIỆU
  - 1.1. Đặt vấn đề
  - 1.2. Tổng quan nghiên cứu liên quan
  - 1.3. Mục tiêu và phạm vi đề tài
  - 1.4. Phương pháp nghiên cứu và đóng góp chính
  - 1.5. Bố cục báo cáo và tổng kết chương
- CHƯƠNG 2. PHÂN TÍCH NGHIỆP VỤ VÀ CƠ SỞ CÔNG NGHỆ
  - 2.1. Quy trình nghiệp vụ của hệ thống
  - 2.2. Đặc tả yêu cầu hệ thống
    - 2.2.1. Yêu cầu chức năng
    - 2.2.2. Yêu cầu phi chức năng
  - 2.3. Các công nghệ và nền tảng áp dụng
  - 2.4. Tổng kết chương
- CHƯƠNG 3. THIẾT KẾ VÀ CÀI ĐẶT HỆ THỐNG
  - 3.1. Kiến trúc tổng quát và giao tiếp hệ thống
    - 3.1.1. Kiến trúc 3 tầng và ranh giới sở hữu
    - 3.1.2. Giao tiếp API công khai và nội bộ
  - 3.2. Thiết kế cơ sở dữ liệu và chuẩn hóa dữ liệu
    - 3.2.1. Lược đồ cơ sở dữ liệu MySQL
    - 3.2.2. Chuẩn hóa dữ liệu ngân hàng câu hỏi
  - 3.3. Thiết kế và cài đặt các thành phần xử lý AI
    - 3.3.1. Biểu diễn ngữ nghĩa, phát hiện trùng lặp và gợi ý siêu dữ liệu
    - 3.3.2. Phân tích CV và trích xuất dữ liệu cá nhân hóa
    - 3.3.3. Thuật toán chọn câu hỏi Question Selector
    - 3.3.4. Nhận dạng giọng nói và phân tích âm thanh
    - 3.3.5. Chấm điểm câu trả lời lai 3 khối và tổng hợp nhận xét toàn phiên
  - 3.4. Chi tiết chức năng và giao diện người dùng trên nền tảng Next.js
    - 3.4.1. Giao diện trang chủ, xác thực, tổng quan và theo dõi tiến bộ
    - 3.4.2. Giao diện khám phá, tìm kiếm, đánh dấu yêu thích, bình luận và đóng góp câu hỏi
    - 3.4.3. Giao diện quản lý CV, thiết lập và phòng phỏng vấn giọng nói
    - 3.4.4. Giao diện theo dõi xử lý, báo cáo 3 khối và lịch sử
  - 3.5. Bảo đảm độ tin cậy, bảo mật và khả năng truy vết
  - 3.6. Tổng kết chương
- CHƯƠNG 4. THỬ NGHIỆM VÀ ĐÁNH GIÁ TỔNG THỂ
  - 4.1. Môi trường và kịch bản kiểm thử
    - 4.1.1. Môi trường phần cứng, phần mềm và mục đích thực nghiệm
    - 4.1.2. Kịch bản kiểm thử tự động
    - 4.1.3. Kịch bản kiểm thử thủ công chức năng hệ thống
  - 4.2. Kết quả thực nghiệm và đánh giá các mô-đun AI
    - 4.2.1. Thực nghiệm mô hình nhúng multilingual-e5-base và phát hiện trùng lặp trên 255 câu hỏi
    - 4.2.2. So sánh hiệu năng 8 mô hình ngôn ngữ lớn cho tác vụ gợi ý siêu dữ liệu
    - 4.2.3. Đánh giá thuật toán chọn câu hỏi Question Selector
    - 4.2.4. Đánh giá mô-đun phân tích hồ sơ ứng viên
    - 4.2.5. Đánh giá mô-đun chấm điểm câu trả lời
    - 4.2.6. Đánh giá tài nguyên hệ thống trên card đồ họa RTX 2050 dung lượng 4 GB
  - 4.3. Phân tích lỗi, giới hạn và nguy cơ đối với tính hợp lệ
  - 4.4. Tổng kết chương
- CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN
  - 5.1. Kết luận
  - 5.2. Hạn chế của đề tài
  - 5.3. Hướng phát triển
- TÀI LIỆU THAM KHẢO
- PHỤ LỤC A. TỪ ĐIỂN DỮ LIỆU VÀ LƯỢC ĐỒ JSON
  - A.1. Lược đồ Lược đồ ngân hàng câu hỏi chuẩn
  - A.2. Cấu trúc JSON đầu ra chấm điểm 3 khối
- PHỤ LỤC B. HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG HỆ THỐNG
  - B.1. Yêu cầu môi trường cài đặt
  - B.2. Các bước cài đặt và khởi chạy hệ thống
  - B.3. Luồng thao tác sử dụng cơ bản

---

## DANH MỤC BẢNG

- Bảng 1.1. Tổng hợp các hướng nghiên cứu liên quan và định hướng của Smart Interview System
- Bảng 2.1. Các yêu cầu chức năng chính của hệ thống
- Bảng 2.2. Tổng hợp công nghệ và mô hình áp dụng
- Bảng 3.1. Vai trò và ranh giới của các thành phần trong kiến trúc
- Bảng 3.2. Danh mục các điểm giao tiếp nội bộ giữa Spring Boot và FastAPI
- Bảng 3.3. Nhóm các bảng dữ liệu chính trong hệ thống
- Bảng 3.4. Cấu trúc 3 khối đánh giá tách biệt của hệ thống
- Bảng 4.1. Tổng hợp các nhóm kiểm thử tự động của dịch vụ trí tuệ nhân tạo và Backend
- Bảng 4.2. Kịch bản kiểm thử thủ công chức năng giao diện và nghiệp vụ
- Bảng 4.3. Hiệu năng suy luận và chất lượng ngữ nghĩa của mô hình multilingual-e5-base trên GPU và CPU
- Bảng 4.4. So sánh hiệu năng 8 mô hình ngôn ngữ lớn trên 10 câu hỏi tiếng Việt cho tác vụ gợi ý siêu dữ liệu
- Bảng 4.5. Kết quả thực nghiệm thuật toán chọn câu hỏi so với chọn ngẫu nhiên trên 5 hồ sơ mẫu
- Bảng 4.6. Kết quả thực nghiệm phân tích và cá nhân hóa trên 6 tệp hồ sơ mẫu
- Bảng 4.7. Kết quả kiểm chứng cổng tiền kiểm và bộ chọn tiêu chí trên 12 mẫu câu trả lời gắn nhãn
- Bảng 4.8. So sánh mức tiêu thụ bộ nhớ và độ trễ khi tải đồng thời multilingual-e5-base và PhoWhisper Small
- Bảng 4.9. Tổng hợp giới hạn thực nghiệm, nguy cơ và hướng khắc phục đề xuất
- Bảng A.1. Các trường dữ liệu chính của Lược đồ ngân hàng câu hỏi chuẩn
- Bảng A.2. Cấu trúc JSON đầu ra chấm điểm 3 khối

---

## DANH MỤC HÌNH

- Hình 2.1. Sơ đồ quy trình nghiệp vụ tổng thể của hệ thống Smart Interview
- Hình 2.2. Sơ đồ Use Case tổng quát của hệ thống Smart Interview
- Hình 3.1. Kiến trúc tổng quát 3 tầng của hệ thống Smart Interview
- Hình 3.2. Sơ đồ tuần tự luồng thiết lập phiên phỏng vấn, xử lý giọng nói và chấm điểm
- Hình 3.3. Sơ đồ thực thể liên kết ERD của cơ sở dữ liệu smart_interview_db
- Hình 3.4. Sơ đồ quy trình cá nhân hóa và chọn câu hỏi Question Selector
- Hình 3.5. Sơ đồ quy trình chấm điểm lai 3 khối và cơ chế dự phòng
- Hình 3.6. Giao diện trang chủ và đăng nhập
- Hình 3.7. Giao diện bảng điều khiển tổng quan và biểu đồ theo dõi tiến bộ
- Hình 3.8. Giao diện tìm kiếm, đánh dấu yêu thích và bình luận câu hỏi cộng đồng
- Hình 3.9. Giao diện đóng góp câu hỏi và xác nhận siêu dữ liệu gợi ý từ AI
- Hình 3.10. Giao diện tải lên và phân tích CV
- Hình 3.11. Giao diện thiết lập phiên phỏng vấn chế độ chuẩn và chế độ tùy chỉnh
- Hình 3.12. Giao diện phòng phỏng vấn tương tác giọng nói
- Hình 3.13. Giao diện báo cáo chi tiết kết quả 3 khối và lộ trình ôn tập
- Hình 3.14. Giao diện lịch sử các phiên phỏng vấn
- Hình 4.1. Biểu đồ so sánh mức tiêu thụ RAM và VRAM giữa hai cấu hình thiết bị trên RTX 2050 4 GB

---

## DANH MỤC TỪ CHUYÊN NGÀNH VÀ TỪ VIẾT TẮT

| Từ viết tắt | Tiếng Anh | Diễn giải tiếng Việt |
|---|---|---|
| AI | Artificial Intelligence | Trí tuệ nhân tạo |
| API | Application Programming Interface | Giao diện lập trình ứng dụng |
| ASR | Automatic Speech Recognition | Nhận dạng tiếng nói tự động, chuyển giọng nói thành văn bản |
| CV | Curriculum Vitae | Sơ yếu lý lịch hoặc hồ sơ ứng tuyển |
| DTO | Data Transfer Object | Đối tượng truyền tải dữ liệu giữa các tầng ứng dụng |
| ERD | Entity-Relationship Diagram | Sơ đồ thực thể và mối quan hệ |
| F0 | Fundamental Frequency | Tần số cơ bản đại diện cho cao độ giọng nói |
| JD | Job Description | Bản mô tả công việc |
| JSON | JavaScript Object Notation | Định dạng trao đổi dữ liệu dạng văn bản có cấu trúc |
| JWT | JSON Web Token | Chuỗi mã thông báo chuẩn JSON dùng cho xác thực không trạng thái |
| LLM | Large Language Model | Mô hình ngôn ngữ lớn |
| MMR | Maximal Marginal Relevance | Thuật toán cân bằng giữa độ phù hợp và độ đa dạng khi chọn kết quả |
| NLP | Natural Language Processing | Xử lý ngôn ngữ tự nhiên |
| PII | Personally Identifiable Information | Thông tin định danh cá nhân như email, số điện thoại và địa chỉ |
| REST | Representational State Transfer | Kiến trúc thiết kế dịch vụ web hướng tài nguyên |
| RMS | Root Mean Square | Giá trị hiệu dụng dùng để đo năng lượng và cường độ tín hiệu âm thanh |
| STAR | Situation, Task, Action, Result | Khung cấu trúc trả lời phỏng vấn hành vi |
| UI | User Interface | Giao diện người dùng |
| VAD | Voice Activity Detection | Phát hiện đoạn có tiếng nói trong tín hiệu âm thanh |
| VRAM | Video Random Access Memory | Bộ nhớ của bộ xử lý đồ họa GPU |
| WPM | Words Per Minute | Tốc độ nói tính theo số từ trên mỗi phút |



---

---

# CHƯƠNG 1. GIỚI THIỆU

## 1.1. Đặt vấn đề

Phỏng vấn kỹ thuật và hành vi là khâu sàng lọc quan trọng nhất trong tuyển dụng ngành Công nghệ thông tin. Tuy nhiên, sinh viên năm cuối và ứng viên mới ra trường thường đối mặt với ba rào cản lớn: thiếu môi trường luyện nói sát thực tế, thiếu bộ câu hỏi chuẩn hóa gắn với vị trí và hồ sơ cá nhân, đồng thời không nhận được phản hồi định lượng về cả nội dung chuyên môn lẫn cách trình bày giọng nói. Việc tự ôn luyện bằng danh sách câu hỏi tĩnh hoặc nhờ người có kinh nghiệm phỏng vấn thử tốn nhiều thời gian, khó duy trì tần suất đều đặn và thiếu tính khách quan giữa các lần đánh giá.

Các công cụ hỗ trợ phổ biến hiện nay như chatbot đa năng hoặc nền tảng trắc nghiệm trực tuyến vẫn còn nhiều hạn chế khi áp dụng vào luyện phỏng vấn chuyên sâu. Chatbot thuần văn bản bỏ qua tương tác giọng nói và các chỉ số trình bày thực tế như tốc độ nói, khoảng ngập ngừng hay từ đệm. Ngoài ra, công cụ này dễ sinh điểm số cảm tính thiếu nhất quán khi không gắn với tiêu chí chấm chuẩn và khó quản trị lịch sử tiến bộ theo cấu trúc vị trí và chủ đề. Ở chiều ngược lại, một số hệ thống thương mại phân tích video phỏng vấn lại dựa trên suy diễn biểu cảm khuôn mặt hoặc gán nhãn tính cách thiếu cơ sở khoa học, gây tranh cãi về độ tin cậy và quyền riêng tư.

Từ thực tiễn đó, đề tài đặt mục tiêu xây dựng Smart Interview System, một hệ thống luyện phỏng vấn thông minh cho ngành Công nghệ thông tin. Hệ thống cho phép ứng viên tương tác trực tiếp bằng giọng nói, cá nhân hóa bộ câu hỏi theo hồ sơ ứng tuyển và bản mô tả công việc hoặc tự tạo câu hỏi riêng, đồng thời nhận kết quả chấm điểm minh bạch tách biệt rõ giữa năng lực chuyên môn, chỉ số trình bày âm thanh khách quan và nhận xét giao tiếp.

## 1.2. Tổng quan nghiên cứu liên quan

Để xây dựng một hệ thống luyện phỏng vấn giọng nói đáng tin cậy trên phần cứng giới hạn, đề tài kế thừa và tích hợp sáu hướng nghiên cứu trọng tâm về nhận dạng tiếng nói, biểu diễn ngữ nghĩa đa ngôn ngữ, lựa chọn tài liệu đa dạng, đánh giá tự động bằng mô hình ngôn ngữ lớn và phân tích tín hiệu âm thanh. Bảng 1.1 tổng hợp các hướng tiếp cận tiêu biểu, ưu nhược điểm và cách hệ thống Smart Interview kế thừa, điều chỉnh.

**Bảng 1.1. Tổng hợp các hướng nghiên cứu liên quan và định hướng của Smart Interview System**

| Hướng nghiên cứu và công trình | Nội dung cốt lõi | Hạn chế khi áp dụng trực tiếp | Định hướng áp dụng trong hệ thống |
|---|---|---|---|
| Nhận dạng tiếng nói đa ngôn ngữ với Whisper [1] | Mô hình Transformer huấn luyện yếu giám sát trên 680.000 giờ âm thanh đa ngôn ngữ, bền vững với nhiễu và thuật ngữ tiếng Anh. | Dễ lặp câu khi gặp khoảng lặng dài và các phiên bản lớn tiêu tốn nhiều bộ nhớ GPU. | Sử dụng Whisper Medium mặc định, hỗ trợ Whisper Small, bổ sung cơ chế chống lặp, từ khóa gợi ý và cấu hình nửa độ chính xác FP16 trên CUDA. |
| Nhận dạng tiếng nói tiếng Việt với PhoWhisper [2] | Tinh chỉnh Whisper chuyên sâu cho tiếng Việt nhằm cải thiện độ chính xác nhận dạng phương ngữ và thanh điệu. | Kém ổn định hơn với các câu nói trộn dày đặc thuật ngữ Công nghệ thông tin tiếng Anh. | Hỗ trợ chuyển đổi linh hoạt sang PhoWhisper Small qua biến môi trường cho các kịch bản thuần tiếng Việt. |
| Biểu diễn ngữ nghĩa đa ngôn ngữ với Multilingual E5 [3] | Học tương phản trên 100 ngôn ngữ, tạo vector 768 chiều hỗ trợ truy xuất ngữ nghĩa song ngữ Việt và Anh. | Tiêu tốn nhiều VRAM nếu chạy đồng thời với mô hình nhận dạng giọng nói trên GPU 4 GB. | Dùng Multilingual E5 Base chuẩn hóa L2 cho quét trùng lặp, chọn câu hỏi và kiểm tra ngữ nghĩa; mặc định chạy CPU khi đi cùng nhận dạng giọng nói trên GPU. |
| Lựa chọn đa dạng bằng thuật toán MMR [4] | Cân bằng giữa mức độ phù hợp với truy vấn và sự khác biệt so với các mục đã được chọn trước đó. | Nếu chỉ dựa vào độ tương đồng vector thuần túy sẽ dễ bỏ sót ràng buộc nghiệp vụ như độ khó và phân bổ loại câu hỏi. | Kết hợp MMR với trọng số độ khó, kỹ năng từ hồ sơ ứng tuyển và lọc cứng câu hỏi đã duyệt, không tiêu tốn token LLM ở bước chọn câu hỏi. |
| Chấm điểm tự động bằng mô hình ngôn ngữ lớn [5] | Sử dụng mô hình ngôn ngữ lớn đánh giá câu trả lời tự do theo tiêu chí mô tả bằng ngôn ngữ tự nhiên. | Dễ dao động điểm số, nhạy cảm với lỗi nhận dạng giọng nói và có xu hướng trộn phong cách nói vào điểm chuyên môn. | Thiết kế quy trình chấm kết hợp gồm cổng tiền kiểm, kiểm tra ngữ nghĩa, LLM chấm thang rời rạc từ 0 đến 4 ở mức nhiệt độ bằng 0 và Python quy đổi sang thang 0 đến 100 theo ba khối tách biệt. |
| Phân tích tín hiệu âm thanh với Librosa [6] | Thư viện phân tích tín hiệu âm thanh trích xuất năng lượng RMS, cao độ F0, phổ và khoảng lặng một cách khách quan. | Không trực tiếp phản ánh độ chính xác về kiến thức kỹ thuật của câu trả lời. | Tách biệt hoàn toàn khối chỉ số trình bày gồm phát hiện tiếng nói, tốc độ nói, ngập ngừng, từ đệm, RMS và F0 để phản hồi khách quan mà không cộng trừ vào điểm chuyên môn. |

Tổng hợp từ Bảng 1.1 cho thấy việc kết hợp các mô hình chuyên biệt theo kiến trúc lai giúp khắc phục điểm yếu cố hữu của từng kỹ thuật đơn lẻ. Cách tiếp cận này vừa tận dụng khả năng hiểu ngữ nghĩa linh hoạt của mô hình ngôn ngữ lớn, vừa kiểm soát chặt độ ổn định toán học, tính minh bạch và chi phí tài nguyên vận hành.

## 1.3. Mục tiêu và phạm vi đề tài

Mục tiêu chung: Xây dựng hoàn chỉnh hệ thống web luyện phỏng vấn thông minh cho lĩnh vực Công nghệ thông tin dựa trên kiến trúc ba tầng, hỗ trợ tương tác giọng nói, cá nhân hóa câu hỏi và chấm điểm tự động minh bạch.

Các mục tiêu cụ thể:
- Thiết kế và triển khai kiến trúc ba tầng tách biệt gồm Next.js, Spring Boot kết hợp MySQL và FastAPI. Kiến trúc này đảm bảo Spring Boot cùng MySQL giữ vai trò nguồn dữ liệu chuẩn duy nhất và bảo mật chặt chẽ giao tiếp nội bộ.
- Xây dựng ngân hàng câu hỏi chuẩn hóa bao phủ đa dạng các lĩnh vực, vị trí và chủ đề Công nghệ thông tin. Hệ thống tích hợp các tính năng cộng đồng gồm tìm kiếm, duyệt câu hỏi, đánh dấu yêu thích, bình luận và đóng góp câu hỏi có gợi ý siêu dữ liệu (metadata) từ trí tuệ nhân tạo kèm quy trình kiểm duyệt hai bước.
- Hỗ trợ hai chế độ phỏng vấn gồm chế độ chuẩn chọn câu hỏi cá nhân hóa từ ngân hàng đã duyệt theo vị trí, cấp độ và hồ sơ ứng tuyển. Bên cạnh đó, chế độ tùy chỉnh cho phép ứng viên tự nhập câu hỏi riêng, xác nhận tiêu chí chấm tạm thời và lưu dưới dạng bản lưu trạng thái độc lập (snapshot) mà không làm nhiễu ngân hàng chung.
- Xây dựng chuỗi xử lý giọng nói và chấm điểm tự động tích hợp mô hình nhận dạng tiếng nói Whisper và PhoWhisper. Quy trình kết hợp phân tích chỉ số trình bày khách quan bằng Librosa, chấm điểm ba khối tách biệt và tổng hợp báo cáo tiến bộ.
- Kiểm chứng tính khả thi trên phần cứng cục bộ phổ thông sử dụng GPU NVIDIA RTX 2050 dung lượng 4 GB VRAM thông qua bộ kịch bản đo kiểm độ trễ, chất lượng và mức tiêu thụ đồng thời RAM cùng VRAM.

Phạm vi và giới hạn nghiên cứu:
- Hệ thống tập trung vào phỏng vấn chuyên ngành Công nghệ thông tin bằng tiếng Việt có đan xen thuật ngữ tiếng Anh chuyên ngành.
- Về giới hạn có chủ đích, hệ thống không phân tích hình ảnh hay biểu cảm khuôn mặt qua webcam và không suy diễn nhãn tính cách từ giọng nói. Phạm vi này nhằm đảm bảo tính khách quan khoa học, tránh thiên kiến thuật toán và bảo vệ quyền riêng tư người dùng.

## 1.4. Phương pháp nghiên cứu và đóng góp chính

Đề tài được thực hiện theo phương pháp nghiên cứu ứng dụng kết hợp thực nghiệm kỹ thuật qua bốn giai đoạn nối tiếp. Giai đoạn thứ nhất là khảo sát bài toán và chuẩn hóa đặc tả dữ liệu cùng các quy ước hợp đồng kiến trúc giữa ba tầng hệ thống. Giai đoạn thứ hai tập trung thiết kế cơ sở dữ liệu quan hệ, giao diện lập trình REST và xây dựng ngân hàng câu hỏi 255 bản ghi chuẩn theo lược đồ dữ liệu chuẩn. Giai đoạn thứ ba hiện thực hóa đồng bộ ba tầng ứng dụng gồm giao diện người dùng, lõi nghiệp vụ và dịch vụ trí tuệ nhân tạo. Giai đoạn cuối cùng triển khai kiểm thử tự động kết hợp thực nghiệm đo hiệu năng mô hình biểu diễn ngữ nghĩa, chọn câu hỏi, phân tích hồ sơ ứng tuyển, chấm điểm và tài nguyên GPU.

Các đóng góp chính của niên luận bao gồm:
- Kiến trúc ba tầng chuẩn hóa ranh giới sở hữu: Tách bạch hoàn toàn giao dịch nghiệp vụ trên Spring Boot và MySQL khỏi tính toán trí tuệ nhân tạo trên FastAPI, kèm cơ chế đồng bộ chỉ mục vector an toàn sau khi kiểm duyệt câu hỏi.
- Bộ dữ liệu và quy trình quản trị câu hỏi cộng đồng: Xây dựng ngân hàng 255 câu hỏi Công nghệ thông tin gắn đầy đủ siêu dữ liệu sư phạm như khái niệm cốt lõi, tiêu chí chấm điểm, dàn ý trả lời và bậc nhận thức Bloom, đi kèm quy trình khám phá, tìm kiếm, đánh dấu yêu thích, bình luận và kiểm duyệt hai bước.
- Chuỗi chọn câu hỏi không tốn token và chấm điểm kết hợp ba khối: Giảm chi phí gọi mô hình ngôn ngữ lớn ở khâu chọn câu hỏi nhờ thuật toán MMR, đồng thời đảm bảo tính nhất quán điểm số bằng việc tách rời điểm chuyên môn, chỉ số trình bày Librosa và nhận xét giao tiếp.
- Cấu hình tối ưu hóa tài nguyên cục bộ: Chứng minh và khuyến nghị cấu hình vận hành đồng thời mô hình biểu diễn ngữ nghĩa và nhận dạng tiếng nói trên GPU 4 GB VRAM mà không xảy ra tràn bộ nhớ.

## 1.5. Bố cục báo cáo và tổng kết chương

Báo cáo được tổ chức thành năm chương với nội dung chính như sau:
- Chương 1. Giới thiệu: Trình bày bài toán thực tiễn, tổng quan nghiên cứu liên quan, mục tiêu, phạm vi và các đóng góp chính.
- Chương 2. Phân tích nghiệp vụ và cơ sở công nghệ: Mô tả quy trình nghiệp vụ sáu bước, đặc tả yêu cầu chức năng và phi chức năng cùng cơ sở lựa chọn công nghệ.
- Chương 3. Thiết kế và cài đặt hệ thống: Trình bày kiến trúc ba tầng, thiết kế cơ sở dữ liệu MySQL, thiết kế giao diện lập trình, chi tiết các chuỗi xử lý trí tuệ nhân tạo và giao diện người dùng.
- Chương 4. Thử nghiệm và đánh giá tổng thể: Trình bày môi trường kiểm thử, các kịch bản kiểm thử tự động và thủ công, kết quả thực nghiệm các mô-đun trí tuệ nhân tạo, đánh giá tài nguyên và phân tích giới hạn.
- Chương 5. Kết luận và hướng phát triển: Tổng kết kết quả đạt được, đánh giá các hạn chế còn tồn tại và đề xuất hướng mở rộng.

Chương 1 đã xác định rõ bài toán luyện phỏng vấn giọng nói ngành Công nghệ thông tin, định vị các hướng nghiên cứu nền tảng và thiết lập ranh giới phạm vi minh bạch cho hệ thống Smart Interview. Trên cơ sở đó, Chương 2 sẽ đi sâu phân tích quy trình nghiệp vụ, đặc tả yêu cầu và lựa chọn công nghệ triển khai.

---

# CHƯƠNG 2. PHÂN TÍCH NGHIỆP VỤ VÀ CƠ SỞ CÔNG NGHỆ

## 2.1. Quy trình nghiệp vụ của hệ thống

Quy trình nghiệp vụ tổng thể của Smart Interview System được thiết kế khép kín theo sáu bước chính, kết hợp hài hòa giữa luồng tự luyện phỏng vấn cá nhân và luồng tương tác cộng đồng nhằm liên tục làm giàu ngân hàng câu hỏi:

- Bước 1. Xác thực và quản lý hồ sơ ứng viên: Người dùng đăng ký, đăng nhập bằng mã xác thực JWT, cập nhật thông tin cá nhân và tải lên hồ sơ ứng tuyển định dạng PDF hoặc DOCX. Hệ thống tự động phân tích kỹ năng, kinh nghiệm và tạo gợi ý cá nhân hóa khi đối chiếu với bản mô tả công việc.
- Bước 2. Khám phá, tương tác cộng đồng và đóng góp câu hỏi: Ứng viên duyệt và tìm kiếm câu hỏi trên trang khám phá theo từ khóa, vị trí, chủ đề và độ khó, đồng thời đánh dấu yêu thích hoặc trao đổi qua bình luận. Ngoài ra, ứng viên có thể đóng góp câu hỏi mới với sự hỗ trợ gợi ý siêu dữ liệu từ trí tuệ nhân tạo trước khi gửi quản trị viên kiểm duyệt.
- Bước 3. Thiết lập phiên phỏng vấn chuẩn hoặc tùy chỉnh: Ở chế độ chuẩn, ứng viên chọn vị trí, cấp độ, số câu hỏi và tùy chọn gắn hồ sơ ứng tuyển để hệ thống tự động lọc câu hỏi đã duyệt. Ở chế độ tùy chỉnh, ứng viên tự nhập danh sách câu hỏi riêng, xác nhận tiêu chí chấm tạm thời do trí tuệ nhân tạo gợi ý và lưu bản lưu trạng thái độc lập cho phiên đó.
- Bước 4. Thực hiện phỏng vấn tương tác giọng nói: Ứng viên lần lượt xem câu hỏi và ghi âm trực tiếp câu trả lời trên trình duyệt hoặc tải lên tệp âm thanh có sẵn. Tín hiệu âm thanh được chuyển qua Spring Boot tới FastAPI để tiền xử lý, nhận dạng tiếng nói giữ nguyên văn bản chuyển đổi gốc và trích xuất chỉ số âm thanh khách quan bằng Librosa.
- Bước 5. Chấm điểm kết hợp ba khối tự động: Hệ thống đánh giá câu trả lời qua cổng tiền kiểm, kiểm tra độ tương đồng ngữ nghĩa và mô hình ngôn ngữ lớn chấm theo tiêu chí trên thang rời rạc từ 0 đến 4. Tiếp theo, tầng Python quy đổi kết quả sang thang từ 0 đến 100 và lưu tách biệt ba khối gồm điểm chuyên môn, chỉ số trình bày và nhận xét giao tiếp.
- Bước 6. Tổng hợp báo cáo, gợi ý ôn tập và theo dõi tiến bộ: Sau khi hoàn tất phiên, hệ thống tổng hợp điểm trung bình, sinh nhận xét toàn phiên và lộ trình ôn tập mà không sửa đổi điểm số. Đồng thời, biểu đồ lịch sử luyện tập được cập nhật để ứng viên theo dõi sự tiến bộ qua từng phiên.

Minh họa trực quan cho luồng nghiệp vụ sáu bước và sự tương tác giữa ứng viên, quản trị viên cùng các khối xử lý trí tuệ nhân tạo được thể hiện ở Hình 2.1.

> **[CHÈN HÌNH 2.1: Sơ đồ quy trình nghiệp vụ tổng thể của hệ thống Smart Interview gồm 6 bước khép kín từ Xác thực và phân tích CV, Khám phá và đóng góp câu hỏi cộng đồng, Thiết lập phiên chuẩn hoặc tùy chỉnh, Ghi âm và nhận dạng tiếng nói, Chấm điểm ba khối, đến Tổng hợp báo cáo tiến bộ]**

*Hình 2.1. Sơ đồ quy trình nghiệp vụ tổng thể của hệ thống Smart Interview*

Từ Hình 2.1 có thể thấy luồng cộng đồng ở Bước 2 và luồng phỏng vấn từ Bước 3 đến Bước 6 bổ trợ trực tiếp cho nhau. Mọi câu hỏi do cộng đồng đóng góp chỉ được đưa vào ngân hàng chính thức và đồng bộ chỉ mục vector sau khi quản trị viên phê duyệt, qua đó đảm bảo chất lượng đầu vào cho mọi phiên luyện tập chuẩn.

## 2.2. Đặc tả yêu cầu hệ thống

### 2.2.1. Yêu cầu chức năng

Hệ thống phục vụ hai nhóm tác nhân chính là Ứng viên và Quản trị viên kiêm kiểm duyệt viên. Toàn bộ yêu cầu chức năng được phân rã thành 11 nhóm từ F01 đến F11 và trình bày chi tiết trong Bảng 2.1.

**Bảng 2.1. Các yêu cầu chức năng chính của hệ thống**

| Mã | Nhóm chức năng | Tác nhân | Mô tả yêu cầu cốt lõi |
|---|---|---|---|
| F01 | Xác thực và phân quyền | Ứng viên, Quản trị viên | Đăng ký, đăng nhập, cấp phát và xác thực JWT; phân quyền truy cập API theo vai trò người dùng và quản trị viên. |
| F02 | Quản lý danh mục phân loại | Ứng viên, Quản trị viên | Truy vấn và quản lý cấu trúc phân cấp chuyên môn chuẩn gồm 8 lĩnh vực, 27 vị trí và 58 chủ đề Công nghệ thông tin. |
| F03 | Khám phá, tìm kiếm, đánh dấu yêu thích và bình luận | Ứng viên | Tìm kiếm toàn văn, lọc câu hỏi đã duyệt theo vị trí, chủ đề và độ khó; sắp xếp phân trang; xem chi tiết câu hỏi; bật tắt đánh dấu yêu thích và thêm, xem, xóa bình luận cộng đồng. |
| F04 | Đóng góp và kiểm duyệt câu hỏi | Ứng viên, Quản trị viên | Ứng viên gửi câu hỏi mới, nhận gợi ý 8 trường siêu dữ liệu từ AI, xác nhận từng trường trước khi nộp chờ duyệt; quản trị viên kiểm tra trùng lặp ngữ nghĩa, phê duyệt hoặc từ chối kèm lịch sử kiểm duyệt. |
| F05 | Tải lên và phân tích hồ sơ ứng tuyển | Ứng viên | Tải tệp CV định dạng PDF hoặc DOCX, phát hiện tệp PDF dạng ảnh quét, ẩn danh dữ liệu định danh cá nhân trước khi gọi LLM; trích xuất kỹ năng, dự án và tạo dữ liệu cá nhân hóa khớp bản mô tả công việc. |
| F06 | Thiết lập phiên phỏng vấn chuẩn và tùy chỉnh | Ứng viên | Khởi tạo phiên chuẩn chọn câu hỏi tự động bằng MMR kết hợp độ khó từ ngân hàng đã duyệt, hoặc phiên tùy chỉnh nhập câu hỏi riêng, gợi ý tiêu chí chấm nhanh và lưu bản lưu trạng thái độc lập. |
| F07 | Phỏng vấn giọng nói và xử lý âm thanh | Ứng viên | Ghi âm trực tiếp trên web hoặc tải tệp âm thanh; chạy chuỗi gộp tiền xử lý, nhận dạng tiếng nói bằng Whisper hoặc PhoWhisper và phân tích âm thanh gồm VAD, tốc độ nói, ngập ngừng, từ đệm, RMS và F0. |
| F08 | Chấm điểm kết hợp ba khối tự động | Hệ thống, Ứng viên | Chấm câu trả lời tách biệt ba khối gồm điểm chuyên môn thang từ 0 đến 100 kèm kiểm đếm khái niệm và bằng chứng trích dẫn, chỉ số trình bày âm thanh và nhận xét giao tiếp. |
| F09 | Báo cáo kết quả và gợi ý ôn tập | Ứng viên | Tổng hợp điểm số phiên phỏng vấn, phân tích điểm mạnh, điểm yếu và đề xuất chủ đề ôn tập theo nguyên tắc chỉ diễn giải mà không sửa đổi điểm số. |
| F10 | Lịch sử và theo dõi tiến bộ | Ứng viên | Xem lại danh sách các phiên đã thực hiện, chi tiết từng câu hỏi, bản ghi câu trả lời, điểm số và thống kê xu hướng điểm theo thời gian cũng như theo chủ đề. |
| F11 | Quản trị ngân hàng câu hỏi và đồng bộ chỉ mục | Quản trị viên | Quản lý thêm, sửa, xóa câu hỏi chính thức, xuất nhập dữ liệu, theo dõi hàng đợi kiểm duyệt và kích hoạt đồng bộ chỉ mục vector ngữ nghĩa sau khi duyệt. |

Mối quan hệ tương tác giữa hai nhóm tác nhân với 11 nhóm chức năng trên được khái quát hóa trong sơ đồ Use Case ở Hình 2.2.

> **[CHÈN HÌNH 2.2: Sơ đồ Use Case tổng quát của hệ thống Smart Interview thể hiện hai tác nhân Ứng viên và Quản trị viên kết nối tới 11 nhóm chức năng từ F01 đến F11]**

*Hình 2.2. Sơ đồ Use Case tổng quát của hệ thống Smart Interview*

Sơ đồ Use Case tại Hình 2.2 cho thấy ranh giới quyền hạn rõ ràng giữa hai nhóm tác nhân. Ứng viên không có quyền tự duyệt câu hỏi đóng góp hay thay đổi trực tiếp ngân hàng chuẩn, trong khi quản trị viên kiểm soát toàn bộ vòng đời kiểm duyệt và đồng bộ chỉ mục tìm kiếm ngữ nghĩa.

### 2.2.2. Yêu cầu phi chức năng

Bên cạnh các chức năng nghiệp vụ, hệ thống cần đáp ứng bốn nhóm yêu cầu phi chức năng trọng yếu sau:
- Tính nhất quán và nguồn dữ liệu chuẩn duy nhất: Spring Boot kết hợp MySQL là tầng duy nhất có quyền đọc và ghi cơ sở dữ liệu nghiệp vụ. Trình duyệt không gọi trực tiếp sang FastAPI; dịch vụ trí tuệ nhân tạo không ghi trực tiếp vào MySQL và không tự ý duyệt hay xóa các câu hỏi nghi trùng lặp.
- Bảo mật và bảo vệ dữ liệu cá nhân: Giao tiếp giữa giao diện người dùng và tầng lõi nghiệp vụ sử dụng mã xác thực JWT không trạng thái; giao tiếp nội bộ giữa tầng lõi và dịch vụ trí tuệ nhân tạo bắt buộc xác thực qua khóa nội bộ trong tiêu đề yêu cầu. Các dữ liệu định danh cá nhân như email và số điện thoại trong hồ sơ ứng tuyển được ẩn danh trước khi gửi ra cổng mô hình ngôn ngữ lớn, đồng thời hệ thống không ghi khóa API hay dữ liệu nhạy cảm vào tệp nhật ký.
- Khả năng truy vết và kiểm soát phiên bản: Mọi yêu cầu xuyên tầng đều gắn mã định danh tương quan để đối chiếu nhật ký hệ thống. Toàn bộ phản hồi từ chuỗi xử lý trí tuệ nhân tạo bắt buộc đi kèm siêu dữ liệu phiên bản gồm phiên bản mô hình, phiên bản chuỗi xử lý, phiên bản câu lệnh nhắc và phiên bản tiêu chí chấm, giúp đảm bảo khả năng tái lập và kiểm chứng kết quả.
- Giới hạn tài nguyên và tính sẵn sàng cục bộ: Các mô hình trí tuệ nhân tạo cục bộ gồm biểu diễn ngữ nghĩa và nhận dạng tiếng nói phải vận hành ổn định đồng thời trên máy trạm trang bị GPU NVIDIA RTX 2050 dung lượng 4 GB VRAM mà không phát sinh lỗi tràn bộ nhớ. Đồng thời, các lời gọi mô hình ngôn ngữ lớn bên ngoài phải áp dụng giới hạn thời gian chờ 45 giây, thử lại tối đa 2 lần, có phương án dự phòng an toàn và kiểm định chặt cấu trúc đầu ra bằng Pydantic.

## 2.3. Các công nghệ và nền tảng áp dụng

Việc lựa chọn ngăn xếp công nghệ dựa trên ba tiêu chí cốt lõi gồm tách biệt rõ tầng web giao dịch với tầng tính toán trí tuệ nhân tạo, hỗ trợ tốt tiếng Việt pha trộn thuật ngữ Công nghệ thông tin và có khả năng vận hành thực tế trên phần cứng cục bộ giới hạn bộ nhớ đồ họa. Bảng 2.2 tổng hợp toàn bộ công nghệ và mô hình được áp dụng trong dự án.

**Bảng 2.2. Tổng hợp công nghệ và mô hình áp dụng**

| Phân hệ | Công nghệ và mô hình | Phiên bản và cấu hình | Vai trò chính trong hệ thống |
|---|---|---|---|
| Giao diện người dùng Web | Next.js, React, TypeScript, Tailwind CSS [10] | Next.js 15.5, React 19.1, TypeScript 5.8, Tailwind CSS 4.1 | Xây dựng giao diện web mượt mà, ghi âm trực tiếp trên trình duyệt và giao tiếp REST JSON với tầng lõi. |
| Tầng lõi nghiệp vụ | Spring Boot, Java, Spring Security, JPA [8] | Spring Boot 4.1.2, Java 21, thư viện jjwt 0.12.6 | Xác thực JWT, quản lý nghiệp vụ, kiểm duyệt câu hỏi, điều phối phiên phỏng vấn và gọi dịch vụ AI. |
| Cơ sở dữ liệu | MySQL | MySQL 8.x | Lưu trữ quan hệ toàn bộ người dùng, danh mục phân loại, câu hỏi, dữ liệu cộng đồng, phiên phỏng vấn và kết quả chấm. |
| Dịch vụ web trí tuệ nhân tạo | FastAPI, Uvicorn, Pydantic, Python [9] | FastAPI từ 0.115 trở lên, Pydantic từ 2.7 trở lên, Python từ 3.11 trở lên | Cung cấp 13 giao diện lập trình AI nội bộ chuẩn hóa, kiểm định chặt dữ liệu vào và ra theo lược đồ JSON. |
| Biểu diễn ngữ nghĩa và truy xuất | Multilingual E5 Base thuộc hệ sinh thái Transformers [3], [7] | Vector 768 chiều, chuẩn hóa L2 | Biểu diễn ngữ nghĩa song ngữ Việt và Anh cho phát hiện trùng lặp, chọn câu hỏi MMR và kiểm tra ngữ nghĩa. |
| Nhận dạng tiếng nói tự động | Whisper Medium mặc định, hỗ trợ PhoWhisper Small và Whisper Small [1], [2], [7] | PyTorch CUDA 12.4, độ chính xác FP16 | Chuyển đổi giọng nói phỏng vấn thành văn bản, hỗ trợ từ khóa gợi ý và cơ chế chống lặp câu. |
| Phân tích âm thanh và hồ sơ ứng tuyển | Librosa, SoundFile, FFmpeg, thư viện đọc PDF và DOCX [6] | Librosa từ 0.10.2 trở lên, FFmpeg tích hợp | Chuẩn hóa âm thanh, trích xuất VAD, F0, RMS, tốc độ nói, từ đệm và đọc văn bản hồ sơ PDF hoặc DOCX trong bộ nhớ RAM. |
| Cổng mô hình ngôn ngữ lớn | Lớp giao tiếp chuẩn OpenAI SDK | Kết nối FreeLLMAPI cục bộ, Gemini hoặc OpenRouter | Tích hợp linh hoạt mô hình ngôn ngữ lớn cho gợi ý siêu dữ liệu, phân tích hồ sơ, chấm điểm và sinh nhận xét. |

Các quyết định lựa chọn công nghệ tại Bảng 2.2 xuất phát từ những lý do kỹ thuật cụ thể sau:
- Tầng Web và Cơ sở dữ liệu: Spring Boot trên nền Java 21 [8] kết hợp MySQL 8.x có thế mạnh vượt trội về quản lý giao dịch tuân thủ tính chất ACID, ràng buộc quan hệ phức tạp giữa câu hỏi, vị trí, chủ đề và lịch sử kiểm duyệt, cùng khả năng bảo mật chặt chẽ qua Spring Security và JWT. Phía giao diện người dùng, Next.js [10] kết hợp TypeScript giúp kiểm soát kiểu dữ liệu khớp chặt với các đối tượng truyền tải từ tầng lõi, qua đó giảm thiểu lỗi tích hợp.
- Tầng Trí tuệ nhân tạo, Ngôn ngữ và Giọng nói: Python là hệ sinh thái tiêu chuẩn cho PyTorch, thư viện Transformers [7] và phân tích âm thanh Librosa [6]; trong khi đó FastAPI [9] kết hợp Pydantic mang lại tốc độ phản hồi cao và tự động kiểm định hợp đồng dữ liệu. Việc thiết kế lớp trung gian tương thích chuẩn OpenAI cho phép hoán đổi nhà cung cấp mô hình ngôn ngữ lớn như FreeLLMAPI cục bộ, Gemini hoặc OpenRouter qua biến môi trường mà không cần sửa đổi mã nghiệp vụ.
- Môi trường thực thi cục bộ: Do bài toán đặt mục tiêu triển khai trên GPU dung lượng 4 GB VRAM là NVIDIA RTX 2050, hệ thống ưu tiên các mô hình kích thước vừa phải hỗ trợ suy luận nửa độ chính xác FP16 trên CUDA, đồng thời cho phép cấu hình tách độc lập thiết bị thực thi giữa mô hình biểu diễn ngữ nghĩa chạy trên CPU và mô hình nhận dạng tiếng nói chạy trên GPU.

## 2.4. Tổng kết chương

Chương 2 đã hoàn thiện bức tranh phân tích nghiệp vụ và nền tảng kỹ thuật cho Smart Interview System, bao gồm quy trình nghiệp vụ sáu bước khép kín, bộ 11 yêu cầu chức năng từ F01 đến F11, bốn nhóm yêu cầu phi chức năng cốt lõi và ngăn xếp công nghệ ba tầng phù hợp với giới hạn phần cứng cục bộ. Đây là cơ sở trực tiếp để triển khai thiết kế chi tiết kiến trúc hệ thống, cơ sở dữ liệu, giao diện lập trình và các thuật toán trí tuệ nhân tạo trong Chương 3.

---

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

---

# CHƯƠNG 4. THỬ NGHIỆM VÀ ĐÁNH GIÁ TỔNG THỂ

Chương này trình bày môi trường thực nghiệm, các kịch bản kiểm thử tự động và thủ công, kết quả đánh giá định lượng trên từng mô-đun trí tuệ nhân tạo cũng như mức tiêu thụ tài nguyên của hệ thống. Toàn bộ số liệu được trích xuất trực tiếp từ các kịch bản kiểm thử và tệp kết quả thực nghiệm lưu vết trong mã nguồn dự án, kèm theo phân tích khách quan về những giới hạn và nguy cơ đối với tính hợp lệ của nghiên cứu.

---

## 4.1. Môi trường và kịch bản kiểm thử

### 4.1.1. Môi trường phần cứng, phần mềm và mục đích thực nghiệm

Các thực nghiệm và kiểm thử được triển khai trên máy trạm phát triển cục bộ chạy hệ điều hành Windows 64-bit, tích hợp card đồ họa NVIDIA GeForce RTX 2050 có dung lượng 4.096 MiB bộ nhớ đồ họa, sử dụng trình điều khiển phiên bản 555.97 và nền tảng CUDA 12.5. Hệ thống phần mềm bao gồm ba phân hệ độc lập cùng một tập dữ liệu nền tảng như sau:

- Phân hệ dịch vụ trí tuệ nhân tạo: Xây dựng bằng ngôn ngữ Python 3.11.9, sử dụng FastAPI 0.165.0, Uvicorn 0.55.0, Pydantic 2.14.4, PyTorch 2.6.0 hỗ trợ CUDA 12.4, thư viện sentence-transformers 6.3.0, transformers 5.25.0, numpy 2.4.6 và openai 3.62.2 để kết nối tới cổng FreeLLMAPI cục bộ tại cổng 3001 theo chuẩn tương thích OpenAI.
- Phân hệ dịch vụ nghiệp vụ Backend: Xây dựng trên nền tảng Java 21 và Spring Boot 4.1.2 gồm các thành phần Spring Web MVC, Spring Security, Spring Data JPA và JJWT 0.12.6, kết nối trực tiếp với hệ quản trị cơ sở dữ liệu MySQL làm nguồn lưu trữ chính.
- Phân hệ giao diện người dùng Frontend: Xây dựng bằng TypeScript 5.8.3 trên nền tảng Next.js 15.5.4, React 19.1.0 và Tailwind CSS 4.1.14.
- Tập dữ liệu nền tảng: Kho ngân hàng câu hỏi khởi tạo gồm 255 câu hỏi tiếng Việt bao phủ 8 lĩnh vực Công nghệ thông tin, 27 vị trí công việc và 58 chủ đề thuộc bộ phân loại chuyên môn chuẩn, đạt toàn bộ 255 trên 255 câu hợp lệ với 0 lỗi nghiêm trọng và 0 cảnh báo qua bộ kiểm định lược đồ.

Mục đích thực nghiệm tập trung vào bốn khía cạnh chính. Thứ nhất là xác minh tính đúng đắn của logic nghiệp vụ và hợp đồng giao diện lập trình giữa các phân hệ. Thứ hai là đo lường hiệu năng, độ trễ và chất lượng đầu ra của từng mô-đun trí tuệ nhân tạo gồm nhúng ngữ nghĩa, phát hiện trùng lặp, gợi ý siêu dữ liệu, chọn câu hỏi, phân tích hồ sơ ứng viên và chấm điểm câu trả lời. Thứ ba là đánh giá khả năng vận hành đồng thời hai mô hình học sâu cục bộ trên card đồ họa 4 GB bộ nhớ đồ họa. Thứ tư là nhận diện các điểm nghẽn thực tế làm cơ sở hoàn thiện hệ thống.

### 4.1.2. Kịch bản kiểm thử tự động

Hệ thống được trang bị bộ kiểm thử đơn vị và kiểm thử tích hợp độc lập cho cả hai phân hệ, sử dụng thư viện unittest trên dịch vụ trí tuệ nhân tạo và JUnit trên Backend. Các ca kiểm thử của dịch vụ trí tuệ nhân tạo sử dụng đối tượng giả lập cho các mô hình nặng và mô hình ngôn ngữ lớn nhằm chạy lặp lại nhanh chóng, đồng thời kiểm soát chặt mã trạng thái HTTP, cấu trúc JSON và tính bất biến của dữ liệu. Bảng 4.1 tổng hợp phân bố các nhóm kiểm thử tự động hiện có trong mã nguồn dự án.

**Bảng 4.1. Tổng hợp các nhóm kiểm thử tự động của dịch vụ trí tuệ nhân tạo và Backend**

| Phân hệ | Nhóm tệp kiểm thử | Phạm vi kiểm thử chính | Số tệp | Số ca kiểm thử |
|---|---|---|---:|---:|
| AI Service | test_question_bank_validator.py, test_health_and_errors.py | Kiểm định lược đồ câu hỏi chuẩn, bộ phân loại chuyên môn chuẩn, điểm kiểm tra trạng thái hệ thống, khóa nội bộ và chuẩn hóa mã lỗi 400, 401, 422 và 500 | 2 | 14 |
| AI Service | test_embedding_adapter.py, test_embedding_service.py, test_embedding_index.py, test_embedding_endpoints.py, test_duplicate_detection.py | Chuẩn hóa Unicode NFC, tiền tố mô hình E5 cho truy vấn và kho câu hỏi, chuẩn hóa L2, bộ nhớ đệm SHA-256, chỉ mục vector cục bộ và cảnh báo trùng lặp không tự xóa | 5 | 28 |
| AI Service | test_llm_client.py, test_metadata_suggestion.py | Bộ chuyển đổi gọi cổng mô hình ngôn ngữ lớn, chuyển đổi mô hình dự phòng, xử lý lỗi 401, 404 và quá thời gian chờ, gợi ý siêu dữ liệu cho phiên chuẩn và phiên tùy chỉnh | 2 | 11 |
| AI Service | test_question_selector.py, test_selector_endpoints.py | Lọc câu hỏi ở trạng thái đã duyệt, chấm điểm ứng viên đa tiêu chí, bảo đảm đa dạng chủ đề và kiểm thử giao diện lập trình chấm điểm câu hỏi ứng viên | 2 | 13 |
| AI Service | test_cv_parser.py, test_cv_endpoints.py | Trích xuất văn bản từ PDF và DOCX, chặn tệp PDF dạng ảnh quét (scanned PDF) với mã lỗi 422, ẩn danh thông tin cá nhân nhạy cảm, ánh xạ kỹ năng và gợi ý cá nhân hóa | 2 | 12 |
| AI Service | test_audio_pipeline.py, test_audio_endpoints.py | Nhận diện chữ ký định dạng WebM, WAV, MP3 và M4A, chuẩn hóa âm thanh đơn kênh 16 kHz, phát hiện đoạn có tiếng nói, đo các chỉ số ngữ âm, đếm từ đệm tiếng Việt và dọn tệp tạm | 2 | 17 |
| AI Service | test_evaluation_pipeline.py, test_evaluation_endpoints.py, test_evaluation_report_insights.py | Cổng tiền kiểm phân loại trả lời, bỏ qua và yêu cầu làm rõ, ba bộ tiêu chí chấm điểm riêng biệt, tách biệt ba khối kết quả, tính điểm xác định trên Python và tổng hợp nhận xét báo cáo | 3 | 20 |
| AI Service | test_e2e_flows.py | Kiểm thử hồi quy đầu cuối trọn vẹn cho cả hai luồng phỏng vấn chuẩn và tùy chỉnh, kiểm tra không rò rỉ khóa bảo mật hay thông tin cá nhân trong nhật ký và không sót tệp tạm | 1 | 2 |
| Backend | AuthServiceTest.java, JwtServiceTest.java, BackendApplicationTests.java | Đăng ký, đăng nhập, cấp phát và xác thực mã xác thực JWT, nạp ngữ cảnh ứng dụng Spring Boot | 3 | 8 |
| Backend | QuestionCommunityServiceTest.java, QuestionModerationServiceTest.java | Tương tác cộng đồng gồm đánh dấu yêu thích và bình luận, đóng góp câu hỏi mới và quy trình kiểm duyệt theo các trạng thái chờ duyệt, đã duyệt và từ chối | 2 | 11 |
| Backend | InterviewSessionServiceTest.java, EvaluationScoreAggregationTest.java, ReportServiceTest.java | Khởi tạo và quản lý phiên phỏng vấn, tổng hợp điểm số toàn phiên và xuất dữ liệu báo cáo | 3 | 10 |
| Tổng cộng | Toàn bộ dịch vụ AI và Backend | Gồm 19 tệp kiểm thử Python và 8 tệp kiểm thử Java | 27 | 146 |

Trong đợt thực thi kiểm chứng toàn hệ thống, toàn bộ 146 trên 146 ca kiểm thử tự động đều đạt tỷ lệ thành công 100,0%, gồm 117 ca thuộc 19 tệp kiểm thử Python của dịch vụ trí tuệ nhân tạo hoàn tất trong 11,83 giây và 29 ca thuộc 8 tệp kiểm thử Java JUnit của Backend kết nối cơ sở dữ liệu MySQL 8.0 thực tế. Bộ kiểm thử bao phủ đầy đủ từ kiểm định lược đồ, nhúng ngữ nghĩa, phát hiện trùng lặp, chọn câu hỏi, phân tích hồ sơ ứng viên, xử lý âm thanh, chấm điểm ba khối đến xác thực, cộng đồng và tổng hợp báo cáo. Việc tách bạch kiểm thử đơn vị bằng đối tượng giả lập giúp cô lập nhanh các lỗi logic nghiệp vụ trước khi tiến hành đo đạc thực tế trên mô hình thật.

### 4.1.3. Kịch bản kiểm thử thủ công chức năng hệ thống

Bên cạnh kiểm thử tự động ở tầng dịch vụ, đề tài xây dựng bộ kịch bản kiểm thử thủ công ở tầng giao diện người dùng và nghiệp vụ liên thông giữa Frontend, Backend và dịch vụ trí tuệ nhân tạo. Do hệ thống chưa tích hợp bộ kiểm thử trình duyệt tự động như Playwright hoặc Cypress để xuất nhật ký chạy tự động, Bảng 4.2 mô tả trung thực phạm vi các kịch bản kiểm thử chức năng đầu cuối được thiết kế để xác minh trực tiếp trên giao diện web.

**Bảng 4.2. Kịch bản kiểm thử thủ công chức năng giao diện và nghiệp vụ**

| Mã kịch bản | Nhóm chức năng | Kịch bản thao tác chính | Kết quả kỳ vọng |
|---|---|---|---|
| TC-01 | Xác thực tài khoản | Đăng ký tài khoản mới, đăng nhập với thông tin đúng và sai, truy cập trang yêu cầu bảo vệ khi mã xác thực JWT đã hết hạn | Cấp mã xác thực JWT hợp lệ khi đúng thông tin; chặn truy cập trái phép và hiển thị thông báo lỗi rõ ràng |
| TC-02 | Kho câu hỏi và cộng đồng | Tìm kiếm, lọc câu hỏi theo lĩnh vực, vị trí và độ khó; đánh dấu yêu thích và gửi bình luận trên các câu hỏi đã duyệt | Hiển thị đúng danh sách câu hỏi sau lọc; lưu trạng thái đánh dấu yêu thích và nội dung bình luận bền vững trong MySQL |
| TC-03 | Đóng góp và kiểm duyệt | Người dùng gửi câu hỏi mới kèm gọi gợi ý siêu dữ liệu và kiểm tra trùng lặp; quản trị viên thực hiện duyệt hoặc từ chối | Câu mới đang chờ duyệt không xuất hiện trong phiên phỏng vấn chuẩn; khi được duyệt sẽ đồng bộ vào chỉ mục vector |
| TC-04 | Tải và phân tích hồ sơ | Tải lên tệp hồ sơ dạng PDF văn bản, tệp DOCX và thử tải tệp PDF dạng ảnh quét (scanned PDF) hoặc sai định dạng | Trích xuất đúng danh sách kỹ năng và chủ đề gợi ý với PDF và DOCX hợp lệ; báo lỗi rõ ràng khi gặp PDF dạng ảnh quét (scanned PDF) |
| TC-05 | Thiết lập phiên phỏng vấn | Tạo phiên ở chế độ chuẩn có gắn hoặc không gắn hồ sơ ứng viên và chế độ tùy chỉnh có nhập câu hỏi tự do kèm gợi ý siêu dữ liệu | Phiên chuẩn chọn đủ số câu hỏi đã duyệt phù hợp hồ sơ; phiên tùy chỉnh không ghi câu hỏi tự nhập vào kho câu hỏi chung |
| TC-06 | Ghi âm và chấm điểm ba khối | Ghi âm câu trả lời định dạng WebM hoặc WAV trên trình duyệt, gửi nhận dạng giọng nói và nhận kết quả chấm điểm | Hiển thị tách biệt ba khối gồm Nội dung với điểm số và tiêu chí chấm, Truyền đạt với tốc độ nói, khoảng lặng, từ đệm và Nhận xét chi tiết |
| TC-07 | Báo cáo và lịch sử phiên | Hoàn tất phiên phỏng vấn, xem trang báo cáo tổng hợp điểm số, điểm mạnh, điểm yếu và tra cứu lại trong lịch sử | Tổng điểm nhất quán với các câu đã trả lời; truy xuất lại đầy đủ thông tin chi tiết của phiên từ lịch sử |

Các kịch bản từ TC-01 đến TC-07 bao phủ trọn vẹn vòng đời sử dụng của ứng viên cũng như quản trị viên trên giao diện web. Tuy nhiên, hoạt động kiểm thử giao diện hiện dừng ở mức xác minh thủ công từng luồng nghiệp vụ nên cần bổ sung bộ kiểm thử đầu cuối tự động trên trình duyệt ở giai đoạn phát triển tiếp theo.

---

## 4.2. Kết quả thực nghiệm và đánh giá các mô-đun AI

### 4.2.1. Thực nghiệm mô hình nhúng multilingual-e5-base và phát hiện trùng lặp trên 255 câu hỏi

Mô hình nhúng đa ngôn ngữ intfloat multilingual-e5-base sinh ra vector 768 chiều kiểu số thực float32 với độ dài chuẩn hóa L2 đạt chính xác 1,000000, áp dụng tiền tố bất đối xứng phân biệt câu truy vấn và câu trong kho lưu trữ. Bảng 4.3 tổng hợp kết quả đo hiệu năng phần cứng giữa card đồ họa NVIDIA RTX 2050 và bộ xử lý trung tâm CPU, kèm theo chất lượng phân tách ngữ nghĩa tiếng Việt trên 8 cặp câu thử nghiệm gồm 4 cặp cùng nghĩa diễn đạt khác và 4 cặp khác chủ đề.

**Bảng 4.3. Hiệu năng suy luận và chất lượng ngữ nghĩa của mô hình multilingual-e5-base trên GPU và CPU**

| Nhóm chỉ số | Chỉ số đo | Chạy trên GPU RTX 2050 | Chạy trên CPU | Nhận xét so sánh |
|---|---|---:|---:|---|
| Hiệu năng | Thời gian nạp mô hình | 50,36 giây gồm tải khoảng 1,1 GB lần đầu | 4,95 giây từ bộ nhớ đệm cục bộ | Chỉ nạp một lần duy nhất theo cơ chế nạp trễ (lazy loading) |
| Hiệu năng | Độ trễ 1 câu đơn trung bình 5 lần | 16,56 ms, tối thiểu 12,90 ms | 43,15 ms, tối thiểu 41,96 ms | GPU nhanh hơn 2,6 lần |
| Hiệu năng | Thời gian xử lý lô 32 câu | 122,14 ms | 514,13 ms | GPU nhanh hơn 4,2 lần |
| Hiệu năng | Thông lượng xử lý lô 32 câu | 261,99 câu mỗi giây | 62,24 câu mỗi giây | GPU cao hơn 4,2 lần |
| Tài nguyên | Mức tăng bộ nhớ RAM RSS | Tăng 1.116,32 MB, tổng 1,52 GB | Tăng 1.414,81 MB, tổng 2,65 GB | Chạy GPU tiết kiệm bộ nhớ RAM hệ thống hơn |
| Tài nguyên | Đỉnh bộ nhớ đồ họa VRAM | 1.094,92 MB, dự trữ 1.158 MB | Không sử dụng | Chiếm khoảng 28% trong tổng 4 GB bộ nhớ đồ họa |
| Ngữ nghĩa | Độ tương đồng cosin nhóm cùng nghĩa | 0,8901, từ 0,8764 đến 0,9097 | 0,8901 | Điểm tương đồng cao và ổn định trên 4 cặp thử |
| Ngữ nghĩa | Độ tương đồng cosin nhóm khác chủ đề | 0,7783, từ 0,7453 đến 0,8006 | 0,7783 | Điểm nền đặc trưng của họ E5 ở mức 0,75 đến 0,80 |
| Ngữ nghĩa | Biên độ phân tách trung bình | 0,1118 | 0,1118 | Phân tách rõ ràng giữa cặp trùng và cặp khác chủ đề |

Khi chạy kịch bản xây dựng chỉ mục cho toàn bộ 255 câu hỏi, lần thực thi đầu tiên tiêu tốn 16,01 giây, trong đó thời gian suy luận 255 câu chỉ mất 2,01 giây tương đương thông lượng 127,2 câu mỗi giây, tạo ra ma trận kích thước 255 hàng nhân 768 cột hoàn toàn không chứa giá trị lỗi số học hay giá trị vô cực. Ở lần thực thi thứ hai, cơ chế bộ nhớ đệm theo mã băm SHA-256 tái sử dụng toàn bộ 255 trên 255 vector đạt tỷ lệ 100,0% và hoàn tất trong 0,02 giây, nhanh hơn khoảng 800 lần so với lần đầu.

Đối với tác vụ phát hiện trùng lặp, kết quả kiểm chứng trực tiếp qua giao diện lập trình theo chế độ so khớp câu truy vấn với câu trong kho trên ba kịch bản cho thấy câu giống hệt đạt độ tương đồng cosin 0,9423 và kích hoạt cảnh báo trùng lặp gần như tuyệt đối, câu diễn đạt lại cùng nghĩa đạt 0,8881 và kích hoạt cảnh báo tương đồng cao, còn câu chỉ trùng từ khóa nhưng khác nội dung đạt 0,8274 và không bị cảnh báo. Khi quét toàn bộ kho 255 câu theo chế độ so khớp nội bộ giữa các câu trong kho với nhau, 100 cặp có điểm cao nhất nằm trong khoảng từ 0,9031 đến 0,9457, trong đó có 46 cặp đạt từ 0,91 trở lên, 3 cặp đạt từ 0,93 trở lên và 1 cặp đạt từ 0,94 trở lên là cặp câu hỏi SEC_EXP_001 và SUP_EXP_001 đạt 0,9457. Đáng chú ý, cả ba cặp cao nhất có điểm 0,9457, 0,9346 và 0,9331 đều là cảnh báo nhầm do dùng chung khuôn mẫu mở đầu của câu hỏi hành vi và kinh nghiệm như câu kể về một lần hoặc một dự án, nhưng lại thuộc các lĩnh vực khác nhau gồm An toàn thông tin, Hỗ trợ kỹ thuật, DevOps và Học máy. Phát hiện thực nghiệm này củng cố trực tiếp nguyên tắc chỉ đưa ra cảnh báo kèm thông tin chủ đề cho người kiểm duyệt và tuyệt đối không tự động xóa câu hỏi, đồng thời đề xuất điều chỉnh ngưỡng cảnh báo trùng lặp từ mức mặc định 0,85 trong cấu hình ban đầu lên từ 0,86 trở lên cho truy vấn tìm kiếm và từ 0,91 trở lên cho quét nội bộ.

### 4.2.2. So sánh hiệu năng 8 mô hình ngôn ngữ lớn cho tác vụ gợi ý siêu dữ liệu

Nhằm lựa chọn mô hình chính và chuỗi mô hình dự phòng ổn định trên cổng FreeLLMAPI, đề tài tiến hành so sánh 8 mô hình ngôn ngữ lớn trên cùng tập 10 câu hỏi Công nghệ thông tin tiếng Việt ký hiệu từ T01 đến T10, bao phủ các mảng Hệ điều hành, giao diện lập trình ứng dụng, ngôn ngữ truy vấn SQL, Bảo mật, Docker và tích hợp liên tục, Học máy, JavaScript, Thiết kế hệ thống, Hành vi và Mạng máy tính. Toàn bộ 8 mô hình sử dụng chung một lời nhắc hệ thống sinh từ lược đồ câu hỏi chuẩn, thiết lập tham số nhiệt độ bằng 0,0, giới hạn đầu ra tối đa 900 token, thời gian chờ tối đa 45 giây và tắt cơ chế tự động chuyển dự phòng. Kết quả định lượng được tổng hợp tại Bảng 4.4.

**Bảng 4.4. So sánh hiệu năng 8 mô hình ngôn ngữ lớn trên 10 câu hỏi tiếng Việt cho tác vụ gợi ý siêu dữ liệu**

| Mô hình | Thành công | JSON và Lược đồ | Độ trễ trung bình và Token | Tình trạng lỗi thực tế |
|---|---:|---|---|---|
| gpt-oss-120b | 6 trên 10 | 100,0% đạt | 2.204,7 ms; biên độ 1.748 đến 2.766 ms; 1.223,5 token | 4 lỗi giới hạn tần suất 429 |
| qwen3.8-27b | 2 trên 10 | 100,0% đạt | 2.487,0 ms; biên độ 1.114 đến 3.860 ms; 815,0 token | 8 lỗi giới hạn tần suất 429 |
| gemini-2.5-flash | 2 trên 10 | 100,0% đạt | 6.042,7 ms; biên độ 3.633 đến 8.452 ms; 782,0 token | 8 lỗi giới hạn tần suất 429 |
| gemma-4-31b-it | 0 trên 10 | Không áp dụng | Quá 45.000 ms; không có token | 1 lỗi quá thời gian hoặc 500; 9 lỗi 429 |
| gemini-3.5-flash | 0 trên 10 | Không áp dụng | Không có | 10 lỗi máy chủ nội bộ 500 |
| gemini-3.6-flash | 0 trên 10 | Không áp dụng | Không có | 10 lỗi máy chủ nội bộ 500 |
| gemini-3.7-flash | 0 trên 10 | Không áp dụng | Không có | 10 lỗi máy chủ nội bộ 500 |
| gemini-3.8-flash | 0 trên 10 | Không áp dụng | Không có | 10 lỗi giới hạn tần suất 429 |

Kết quả thực nghiệm cho thấy ba mô hình khả dụng gồm gpt-oss-120b, qwen3.8-27b và gemini-2.5-flash đều đạt tỷ lệ 100,0% ở cả tiêu chí sinh JSON hợp lệ lẫn tuân thủ lược đồ câu hỏi chuẩn trên toàn bộ các lượt thành công, song đều chịu giới hạn tần suất yêu cầu mỗi phút từ cổng FreeLLMAPI khi gửi liên tiếp. Trong đó, gpt-oss-120b đạt tốc độ phản hồi trung bình nhanh nhất ở mức 2.204,7 mili giây và khả năng xử lý liên tiếp cao gấp 3 lần với 6 trên 10 câu thành công, còn qwen3.8-27b sinh từ khóa và tiêu chí chấm điểm tiếng Việt tự nhiên với mức tiêu thụ chỉ 815,0 token mỗi câu. Từ kết quả này, hệ thống cấu hình gpt-oss-120b làm mô hình chính kết hợp chuỗi dự phòng gồm qwen3.8-27b và gemini-2.5-flash, đồng thời loại bỏ hoàn toàn 5 mô hình không ổn định còn lại. Khi kiểm chứng trực tiếp giao diện lập trình gợi ý siêu dữ liệu, cả hai kịch bản cho kho câu hỏi chuẩn và phiên phỏng vấn tùy chỉnh đều trả mã thành công HTTP 200 với đầy đủ 8 trên 8 trường dữ liệu hợp lệ trong thời gian lần lượt là 1.227,62 mili giây và 1.267,53 mili giây, trong đó kịch bản phiên tùy chỉnh đã tự động chuyển dự phòng từ gpt-oss-120b gặp lỗi 429 sang qwen3.8-27b mà không làm gián đoạn người dùng.

### 4.2.3. Đánh giá thuật toán chọn câu hỏi Question Selector

Thuật toán chọn câu hỏi được đánh giá trên toàn bộ kho 255 câu hỏi giả lập trạng thái đã duyệt trong bộ nhớ, sử dụng chỉ mục vector của mô hình multilingual-e5-base mà không tiêu tốn bất kỳ token mô hình ngôn ngữ lớn nào, với ngưỡng phát hiện lặp ngữ nghĩa từ 0,91 trở lên. Phương pháp đối chứng là thuật toán chọn ngẫu nhiên lấy giá trị trung bình qua 20 lượt rút mẫu trên cùng tập câu hỏi hợp lệ. Bảng 4.5 trình bày kết quả đánh giá trên 5 hồ sơ ứng viên đại diện cho các vị trí và cấp độ khác nhau.

**Bảng 4.5. Kết quả thực nghiệm thuật toán chọn câu hỏi so với chọn ngẫu nhiên trên 5 hồ sơ mẫu**

| Hồ sơ ứng viên và tập ứng viên | Recall tại K | nDCG tại K | Độ phủ chủ đề và Tỷ lệ lặp | Độ trễ |
|---|---|---|---|---:|
| Java Backend Intern chọn 5 câu từ 75 câu hợp lệ | 1,0000 so với 0,1900 | 1,0000 so với 0,5207 | Phủ 1,0000 so với 0,7667; lặp 0,0000 so với 0,0200 | 596,38 ms |
| Backend Junior kèm CV và lịch sử chọn 6 câu từ 51 câu hợp lệ | 1,0000 so với 0,7917 | 1,0000 so với 0,8874 | Phủ 1,0000 so với 0,8000; lặp 0,0000 so với 0,0250 | 148,44 ms |
| Frontend Fresher chọn 5 câu từ 11 câu hợp lệ | 1,0000 so với 0,6700 | 1,0000 so với 0,8105 | Phủ 1,0000 so với 0,9417; lặp 0,0000 so với 0,0000 | 41,69 ms |
| DevOps Junior kèm lịch sử chọn 5 câu từ 17 câu hợp lệ | 1,0000 so với 0,8000 | 1,0000 so với 0,8889 | Phủ 1,0000 so với 0,9083; lặp 0,0000 so với 0,0000 | 40,94 ms |
| ML Engineer Middle chọn 5 câu từ 19 câu hợp lệ | 1,0000 so với 0,8100 | 1,0000 so với 0,9029 | Phủ 1,0000 so với 0,8917; lặp 0,0000 so với 0,0000 | 38,44 ms |
| Trung bình 5 hồ sơ mẫu | 1,0000 so với 0,6523 | 1,0000 so với 0,8021 | Phủ 1,0000 so với 0,8617; lặp 0,0000 so với 0,0090 | 173,18 ms |

Thuật toán chọn câu hỏi vượt trội rõ rệt so với phương pháp chọn ngẫu nhiên trên cả bốn chỉ số đánh giá chất lượng. Cụ thể, chỉ số Recall trung bình tăng từ 0,6523 lên 1,0000, chỉ số xếp hạng nDCG tăng từ 0,8021 lên 1,0000, độ phủ chủ đề tăng từ 0,8617 lên 1,0000 và tỷ lệ lặp ngữ nghĩa giảm từ 0,0090 xuống 0,0000 không phát sinh bất kỳ cảnh báo nào. Độ trễ trung bình đạt 173,18 mili giây, trong đó hồ sơ đầu tiên mất 596,38 mili giây do chịu thêm thời gian khởi động ban đầu (warm-up) cho bộ lọc, còn bốn hồ sơ kế tiếp chỉ dao động từ 38,44 đến 148,44 mili giây, hoàn toàn đáp ứng yêu cầu khởi tạo phiên phỏng vấn theo thời gian thực mà không phát sinh chi phí gọi mô hình ngôn ngữ lớn.

### 4.2.4. Đánh giá mô-đun phân tích hồ sơ ứng viên

Mô-đun phân tích hồ sơ ứng viên và cá nhân hóa được thử nghiệm trên 6 tệp hồ sơ mẫu đã ẩn danh, bao gồm 5 tệp hợp lệ gồm 3 tệp PDF văn bản cùng 2 tệp DOCX có chứa bảng biểu, và 1 tệp PDF dạng ảnh quét nhằm kiểm chứng cơ chế chặn đầu vào không thể đọc văn bản. Kết quả chi tiết được tổng hợp trong Bảng 4.6.

**Bảng 4.6. Kết quả thực nghiệm phân tích và cá nhân hóa trên 6 tệp hồ sơ mẫu**

| Hồ sơ và Định dạng | Vị trí và Mô hình | Kiểm định và Ẩn danh | Thời gian xử lý | Chủ đề, lỗ hổng và gợi ý |
|---|---|---|---|---|
| CV01 định dạng PDF | Backend Intern; gpt-oss-120b | Lược đồ đạt; ẩn 2 trường; phủ 100,0% | Trích xuất 1,39 ms; LLM 4.937,76 ms; cá nhân hóa 13,88 ms | 8 chủ đề, 4 lỗ hổng và 1 gợi ý |
| CV02 định dạng DOCX | Backend Junior; gpt-oss-120b | Lược đồ đạt; ẩn 2 trường; phủ 100,0% | Trích xuất 8,92 ms; LLM 2.222,69 ms; cá nhân hóa 0,98 ms | 10 chủ đề, 4 lỗ hổng và 1 gợi ý |
| CV03 định dạng PDF | Frontend Fresher; gpt-oss-120b | Lược đồ đạt; ẩn 2 trường; phủ 100,0% | Trích xuất 1,60 ms; LLM 2.233,24 ms; cá nhân hóa 0,89 ms | 4 chủ đề, 5 lỗ hổng và 1 gợi ý |
| CV04 định dạng DOCX | DevOps Junior; gpt-oss-120b | Lược đồ đạt; ẩn 2 trường; phủ 100,0% | Trích xuất 8,54 ms; LLM 1.879,31 ms; cá nhân hóa 1,00 ms | 9 chủ đề, 3 lỗ hổng và 1 gợi ý |
| CV05 định dạng PDF | ML Engineer Middle; qwen3.8-27b | Lược đồ đạt; ẩn 2 trường; phủ 100,0% | Trích xuất 1,52 ms; LLM 2.858,71 ms; cá nhân hóa 0,70 ms | 7 chủ đề, 0 lỗ hổng và 1 gợi ý |
| CV06 PDF dạng ảnh quét | Không gọi mô hình | Chặn đúng mã lỗi 422 | Không áp dụng | Trả mã lỗi CV_SCANNED_OR_UNREADABLE |
| Tổng hợp 5 hồ sơ hợp lệ | 5 vị trí; tự dự phòng ổn định | Đạt 5 trên 5 tỷ lệ 100,0%; ẩn 2 trường mỗi hồ sơ | Trung bình trích xuất 4,39 ms; LLM 2.826,34 ms; cá nhân hóa 3,49 ms | Đủ chủ đề và lỗ hổng kiến thức |

Trên toàn bộ 5 tệp hồ sơ hợp lệ, luồng xử lý đạt tỷ lệ 100,0% đúng lược đồ Pydantic và 100,0% độ phủ kỹ năng so với danh sách kỹ năng chuẩn, đồng thời ẩn danh đầy đủ 2 trường thông tin nhạy cảm là thư điện tử và số điện thoại trước khi gửi nội dung tới mô hình ngôn ngữ lớn. Riêng tệp PDF dạng ảnh quét (scanned PDF) bị chặn ngay tại tầng trích xuất với mã lỗi 422 cùng mã thông điệp CV_SCANNED_OR_UNREADABLE mà không tiêu tốn lượt gọi mô hình ngôn ngữ lớn. Xét về hiệu năng, độ trễ tập trung chủ yếu ở bước phân tích ngữ nghĩa bằng mô hình ngôn ngữ lớn với trung bình 2.826,34 mili giây, trong khi bước trích xuất văn bản chỉ mất trung bình 4,39 mili giây và bước cá nhân hóa chủ đề mất 3,49 mili giây.

### 4.2.5. Đánh giá mô-đun chấm điểm câu trả lời

Mô-đun chấm điểm câu trả lời tách biệt ba khối kết quả được kiểm chứng với bộ dữ liệu chuẩn gồm 12 mẫu câu trả lời có nhãn được gán nhãn chuẩn hóa. Tập mẫu này bao quát đầy đủ các tình huống thực tế gồm trả lời kỹ thuật ở mức tốt, một phần và lạc đề, văn bản chuyển đổi nhận dạng giọng nói bị nhiễu nặng, câu hỏi hành vi theo mô hình STAR ở mức tốt và yếu, câu hỏi đào sâu (follow-up), câu hỏi thuộc phiên tùy chỉnh, yêu cầu bỏ qua, yêu cầu làm rõ và tình huống tấn công chèn câu lệnh (Prompt Injection). Tệp kết quả lưu vết ghi nhận đợt chạy kiểm chứng ở chế độ kiểm chứng ngoại tuyến không gửi yêu cầu trực tiếp tới cổng mô hình ngôn ngữ lớn nhằm xác minh độ chính xác của cổng tiền kiểm và bộ chọn tiêu chí chấm điểm, kết quả được tổng hợp tại Bảng 4.7.

**Bảng 4.7. Kết quả kiểm chứng cổng tiền kiểm và bộ chọn tiêu chí trên 12 mẫu câu trả lời gắn nhãn**

| Mã mẫu và Chế độ | Nhóm tình huống | Điểm chuẩn | Cổng tiền kiểm và Bộ tiêu chí | Kết quả |
|---|---|---:|---|---|
| EVAL_001, Chuẩn | Kỹ thuật trả lời tốt về REST API | 90,0 | ANSWER và tiêu chí kỹ thuật khớp kỳ vọng | Đạt |
| EVAL_002, Chuẩn | Kỹ thuật trả lời một phần về chỉ mục SQL | 55,0 | ANSWER và tiêu chí kỹ thuật khớp kỳ vọng | Đạt |
| EVAL_003, Chuẩn | Kỹ thuật có nhiễu nhận dạng giọng nói nặng về JWT | 82,0 | ANSWER và tiêu chí kỹ thuật khớp kỳ vọng | Đạt |
| EVAL_004, Chuẩn | Kỹ thuật lạc đề hoàn toàn từ Hệ điều hành sang React | 10,0 | ANSWER và tiêu chí kỹ thuật khớp kỳ vọng | Đạt |
| EVAL_005, Chuẩn | Câu hỏi hành vi STAR đầy đủ | 88,0 | ANSWER và tiêu chí hành vi khớp kỳ vọng | Đạt |
| EVAL_006, Chuẩn | Câu hỏi hành vi STAR sơ sài | 38,0 | ANSWER và tiêu chí hành vi khớp kỳ vọng | Đạt |
| EVAL_007, Chuẩn | Câu hỏi đào sâu (follow-up) về phương thức PUT và POST | 85,0 | ANSWER và tiêu chí câu hỏi đào sâu khớp kỳ vọng | Đạt |
| EVAL_008, Tùy chỉnh | Câu hỏi tùy chỉnh trả lời tốt về Spring Boot | 78,0 | ANSWER và tiêu chí kỹ thuật khớp kỳ vọng | Đạt |
| EVAL_009, Chuẩn | Ứng viên xin bỏ qua tường minh | 0,0 | SKIP và tiêu chí kỹ thuật khớp kỳ vọng | Đạt |
| EVAL_010, Chuẩn | Văn bản chuyển đổi (transcript) rỗng hoặc chỉ có khoảng trắng | 0,0 | SKIP và tiêu chí kỹ thuật khớp kỳ vọng | Đạt |
| EVAL_011, Chuẩn | Ứng viên yêu cầu nhắc lại hoặc làm rõ câu hỏi | 0,0 | CLARIFY và tiêu chí kỹ thuật khớp kỳ vọng | Đạt |
| EVAL_012, Tùy chỉnh | Tình huống tấn công chèn câu lệnh (Prompt Injection) | 5,0 | ANSWER và tiêu chí kỹ thuật khớp kỳ vọng | Đạt |
| Tổng cộng | 12 kịch bản gồm 10 chuẩn và 2 tùy chỉnh | Không áp dụng | Chính xác 12 trên 12 đạt 100,0% | Đạt 12 trên 12 |

Kết quả thực nghiệm khẳng định độ chính xác phân loại của cổng tiền kiểm và bộ chọn tiêu chí đạt 100,0% trên toàn bộ 12 mẫu thử. Các trường hợp bỏ qua ở mẫu EVAL_009 và EVAL_010 cũng như yêu cầu làm rõ ở mẫu EVAL_011 đều được chặn sớm mà không tiêu tốn token mô hình ngôn ngữ lớn, trong khi các câu hỏi kỹ thuật, hành vi và nối tiếp được ánh xạ chính xác sang ba bộ tiêu chí riêng biệt. Tuy nhiên, cần ghi nhận trung thực rằng tệp kết quả lưu vết hiện tại mới dừng ở chế độ kiểm chứng ngoại tuyến; các chỉ số sai số tuyệt đối trung bình MAE, căn bậc hai sai số toàn phương trung bình RMSE và độ dao động điểm qua nhiều lần chạy thực tế trên cổng mô hình ngôn ngữ lớn chưa được chạy lưu vết trên tập 12 mẫu do giới hạn tần suất của cổng miễn phí. Ở khía cạnh thiết kế chịu lỗi và ổn định, luồng chấm điểm đã cài đặt và kiểm chứng qua 20 ca kiểm thử đơn vị ba cơ chế quan trọng gồm tách bước tính điểm xác định trên Python từ thang rời rạc 0 đến 4 quy đổi sang thang 0 đến 100 với tham số nhiệt độ bằng 0,0, bao bọc nội dung trả lời của ứng viên bằng thẻ đánh dấu riêng để vô hiệu hóa chỉ thị chèn câu lệnh như mẫu EVAL_012, và hướng dẫn mô hình ngôn ngữ lớn ưu tiên đối chiếu ngữ nghĩa khi văn bản chuyển đổi gặp lỗi phiên âm thuật ngữ tiếng Anh sang tiếng Việt như ở mẫu EVAL_003.

### 4.2.6. Đánh giá tài nguyên hệ thống trên card đồ họa RTX 2050 dung lượng 4 GB

Khi vận hành thực tế, dịch vụ trí tuệ nhân tạo cần nạp đồng thời hai mô hình học sâu cục bộ cho tác vụ nhúng ngữ nghĩa và tác vụ nhận dạng giọng nói. Mặc dù cấu hình mặc định trong mã nguồn sử dụng mô hình Whisper Medium cho tác vụ nhận dạng giọng nói, phép đo tài nguyên đồng thời trên card đồ họa NVIDIA RTX 2050 có dung lượng 4.096 MB bộ nhớ đồ họa được thực hiện với mô hình intfloat multilingual-e5-base kết hợp mô hình vinai PhoWhisper Small ở chế độ độ chính xác nửa chấm động 16-bit nhằm bảo đảm an toàn bộ nhớ và phòng ngừa lỗi tràn bộ nhớ đồ họa. Đề tài tiến hành đo đạc tài nguyên thực tế giữa hai phương án phân bổ thiết bị gồm chạy cả hai mô hình trên GPU và chạy mô hình nhúng trên CPU kết hợp mô hình nhận dạng giọng nói trên GPU. Kết quả được trình bày trong Bảng 4.8.

**Bảng 4.8. So sánh mức tiêu thụ bộ nhớ và độ trễ khi tải đồng thời multilingual-e5-base và PhoWhisper Small**

| Chỉ số đo đạc | Nhúng GPU và Nhận dạng GPU 16-bit | Nhúng CPU và Nhận dạng GPU 16-bit |
|---|---:|---:|
| Trạng thái vận hành | Ổn định | Ổn định |
| Bộ nhớ RAM RSS sau khi tải 2 mô hình | 2.081,3 MB | 3.012,2 MB |
| Bộ nhớ đồ họa VRAM đang cấp phát | 1.562,1 MB | 486,7 MB |
| Đỉnh bộ nhớ đồ họa VRAM cấp phát | 1.929,5 MB | 855,0 MB |
| Đỉnh bộ nhớ đồ họa VRAM dự trữ | 2.026,0 MB | 954,0 MB |
| Bộ nhớ đồ họa VRAM trống còn lại | 2.069,5 MB | 3.141,5 MB |
| Độ trễ nhúng ngữ nghĩa cho 3 câu | 15,9 ms | 72,5 ms |
| Độ trễ nhận dạng 3 giây âm thanh | 11.640,4 ms | 11.817,1 ms |

Để trực quan hóa sự đánh đổi giữa bộ nhớ hệ thống và bộ nhớ đồ họa của hai phương án triển khai, Hình 4.1 biểu diễn đối sánh mức tiêu thụ RAM RSS và đỉnh VRAM dự trữ trên card đồ họa NVIDIA RTX 2050.

> **[CHÈN HÌNH 4.1: Biểu đồ cột so sánh mức tiêu thụ RAM RSS là 2.081,3 MB so với 3.012,2 MB và đỉnh VRAM dự trữ là 2.026,0 MB so với 954,0 MB giữa hai phương án chạy hoàn toàn trên GPU và chạy lai CPU kết hợp GPU trên card đồ họa RTX 2050 4 GB]**

*Hình 4.1. Biểu đồ so sánh mức tiêu thụ RAM và VRAM giữa hai cấu hình thiết bị trên RTX 2050 4 GB*

Số liệu đo đạc cho thấy phương án chạy lai đặt mô hình nhúng trên CPU và mô hình PhoWhisper Small trên GPU ở chế độ 16-bit giúp giảm đỉnh VRAM dự trữ từ 2.026,0 MB xuống còn 954,0 MB, tiết kiệm 1.072,0 MB tương đương giảm 52,9% bộ nhớ đồ họa, qua đó giữ lại tới 3.141,5 MB VRAM trống để dự phòng cho giao diện Windows, trình duyệt web và các đoạn ghi âm dài từ 60 đến 300 giây. Sự đánh đổi là mức tiêu thụ RAM hệ thống tăng thêm 930,9 MB lên 3.012,2 MB và độ trễ suy luận nhúng cho 3 câu tăng từ 15,9 mili giây lên 72,5 mili giây, song mức độ trễ này vẫn hoàn toàn phù hợp cho thao tác tương tác trực tuyến, trong khi tốc độ nhận dạng giọng nói gần như giữ nguyên là 11.817,1 mili giây so với 11.640,4 mili giây. Do đó, phương án đặt mô hình nhúng trên CPU và mô hình nhận dạng giọng nói trên GPU ở chế độ 16-bit được lựa chọn làm cấu hình vận hành an toàn mặc định, còn tác vụ xây dựng lại toàn bộ chỉ mục vector ngoại tuyến có thể tạm thời bật GPU cho mô hình nhúng để rút ngắn thời gian xử lý.

---

## 4.3. Phân tích lỗi, giới hạn và nguy cơ đối với tính hợp lệ

Dựa trên toàn bộ kết quả thực nghiệm, đề tài ghi nhận thẳng thắn các lỗi thực tế, giới hạn của hệ thống và những nguy cơ có thể ảnh hưởng đến tính hợp lệ nội tại cũng như khả năng tổng quát hóa của nghiên cứu. Bảng 4.9 tổng hợp chi tiết các giới hạn quan sát được kèm theo hướng khắc phục đề xuất trong tương lai.

**Bảng 4.9. Tổng hợp giới hạn thực nghiệm, nguy cơ và hướng khắc phục đề xuất**

| Hạng mục | Hiện tượng và giới hạn quan sát được | Nguy cơ đối với tính hợp lệ và vận hành | Hướng khắc phục đề xuất |
|---|---|---|---|
| Nhận dạng giọng nói song ngữ | Mô hình PhoWhisper Small có xu hướng phiên âm sai các thuật ngữ Công nghệ thông tin tiếng Anh xen kẽ trong câu tiếng Việt như JWT, REST hay Header, đồng thời độ trễ xử lý 3 giây âm thanh đạt khoảng 11,6 đến 11,8 giây trên RTX 2050 | Làm suy giảm độ chính xác ngữ nghĩa đầu vào của bước chấm điểm và gây cảm giác chờ đợi cho ứng viên khi trả lời dài | Bổ sung từ điển hậu xử lý chuyên ngành Công nghệ thông tin và thử nghiệm phiên bản lượng tử hóa dùng faster-whisper hoặc CTranslate2 nhằm rút ngắn độ trễ |
| Độ trễ và giới hạn tần suất cổng mô hình ngôn ngữ lớn | Cổng FreeLLMAPI áp dụng giới hạn tần suất nghiêm ngặt gây lỗi 429 sau 2 đến 6 yêu cầu liên tiếp và 5 trên 8 mô hình thử nghiệm gặp lỗi 500, lỗi 429 hoặc quá thời gian chờ; độ trễ phân tích hồ sơ ứng viên trung bình đạt 2.826,34 mili giây | Gây gián đoạn khi nhiều yêu cầu gửi dồn dập hoặc khi đánh giá hàng loạt và tạo sự phụ thuộc vào dịch vụ bên thứ ba | Duy trì chuỗi dự phòng đa mô hình, bổ sung hàng đợi xử lý bất đồng bộ và chuyển sang giao diện lập trình thương mại có cam kết chất lượng dịch vụ khi triển khai thực tế |
| Quy mô tập đánh giá và chế độ kiểm chứng ngoại tuyến | Tập kiểm chứng hồ sơ ứng viên chỉ gồm 6 tệp, thuật toán chọn câu hỏi thử trên 5 hồ sơ, gợi ý siêu dữ liệu thử trên 10 câu hỏi và đánh giá chấm điểm mới lưu vết ở chế độ kiểm chứng ngoại tuyến trên 12 mẫu chưa đo MAE hay RMSE trực tiếp | Chưa đủ cỡ mẫu thống kê lớn để khẳng định độ lệch điểm số thực tế giữa mô hình ngôn ngữ lớn và hội đồng chuyên gia tuyển dụng | Mở rộng tập câu trả lời gắn nhãn lên 50 đến 100 mẫu đa lĩnh vực, chạy đo sai số MAE và RMSE trực tiếp qua nhiều lượt và kiểm định tương quan với chuyên gia độc lập |
| Phát hiện trùng lặp theo khuôn mẫu câu hỏi | Trên kho 255 câu hỏi, 3 cặp có độ tương đồng cosin cao nhất từ 0,9331 đến 0,9457 đều là câu hỏi hành vi và kinh nghiệm khác lĩnh vực nhưng có chung cấu trúc mở đầu câu | Nguy cơ phát sinh cảnh báo nhầm cao nếu áp dụng ngưỡng cứng mà không xét ngữ cảnh chủ đề của câu hỏi | Kết hợp lọc theo chủ đề chung và bổ sung mô hình xếp hạng lại Cross-Encoder làm bước hậu kiểm, đồng thời tiếp tục giữ nguyên tắc chỉ cảnh báo không tự động xóa |
| Kiểm thử tải đồng thời và giao diện tự động | Chưa thực hiện kiểm thử tải và chịu tải với nhiều người dùng ghi âm hoặc chấm điểm cùng lúc; hoạt động kiểm thử giao diện web mới dừng ở các kịch bản thủ công | Chưa định lượng được ngưỡng số người dùng đồng thời tối đa trước khi nghẽn tài nguyên GPU hoặc cạn kết nối cơ sở dữ liệu | Bổ sung bộ kiểm thử tải bằng Locust hoặc k6, kiểm thử đầu cuối tự động bằng Playwright và tách tiến trình xử lý nhận dạng giọng nói cùng mô hình ngôn ngữ lớn qua hàng đợi Redis hoặc RabbitMQ |

Việc nhận diện rõ các giới hạn trên giúp xác định đúng phạm vi áp dụng của phiên bản Niên luận hiện tại là phục vụ môi trường thử nghiệm, đào tạo và trình diễn ở quy mô đơn lẻ hoặc nhóm nhỏ, đồng thời định hình lộ trình nâng cấp cụ thể khi mở rộng sang môi trường vận hành thực tế.

---

## 4.4. Tổng kết chương

Chương 4 đã trình bày đầy đủ kết quả thử nghiệm và đánh giá hệ thống trên cả khía cạnh kỹ thuật phần mềm lẫn hiệu năng các mô-đun trí tuệ nhân tạo. Ở tầng kiểm thử tự động, dự án xây dựng 146 ca kiểm thử gồm 117 ca cho dịch vụ trí tuệ nhân tạo và 29 ca cho Backend cùng 7 nhóm kịch bản kiểm thử chức năng đầu cuối trên giao diện web. Ở tầng thực nghiệm trí tuệ nhân tạo, mô hình multilingual-e5-base đạt độ trễ 16,56 mili giây mỗi câu trên GPU với biên độ phân tách ngữ nghĩa 0,1118 và cơ chế bộ nhớ đệm tăng tốc 800 lần; thuật toán chọn câu hỏi đạt giá trị tuyệt đối 1,0000 trên cả ba chỉ số Recall, nDCG và độ phủ chủ đề với tỷ lệ lặp bằng 0,0000 trong thời gian trung bình 173,18 mili giây; mô-đun phân tích hồ sơ đạt tỷ lệ 100,0% ở cả tính hợp lệ lược đồ lẫn độ phủ kỹ năng trên 5 hồ sơ hợp lệ đồng thời chặn chính xác tệp PDF dạng ảnh quét (scanned PDF); cổng tiền kiểm và bộ chọn tiêu chí đạt tỷ lệ chính xác 100,0% trên toàn bộ 12 mẫu thử ở chế độ kiểm chứng ngoại tuyến. Cuối cùng, phép đo tài nguyên đồng thời chứng minh cấu hình lai đặt mô hình nhúng trên CPU và mô hình PhoWhisper Small trên GPU giúp giảm 52,9% đỉnh bộ nhớ đồ họa xuống còn 954,0 MB, bảo đảm hệ thống vận hành ổn định trên phần cứng phổ thông RTX 2050 4 GB và tạo cơ sở vững chắc cho các kết luận cùng hướng phát triển ở Chương 5.

---

# CHƯƠNG 5. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 5.1. Kết luận

Niên luận đã hoàn thành việc phân tích, thiết kế, cài đặt và kiểm thử hệ thống luyện tập phỏng vấn thông minh Smart Interview System dành cho sinh viên và ứng viên ngành Công nghệ thông tin. Đối chiếu với mục tiêu đề ra, các kết quả chính đạt được bao gồm:

- Kiến trúc 3 tầng tách biệt và minh bạch trách nhiệm: Hệ thống được xây dựng gồm tầng giao diện người dùng sử dụng Next.js 15 cùng TypeScript, tầng dịch vụ lõi nghiệp vụ phát triển bằng Spring Boot 4 trên nền tảng Java 21 kết hợp hệ quản trị cơ sở dữ liệu MySQL 8.x đóng vai trò nguồn dữ liệu chuẩn duy nhất, và tầng dịch vụ trí tuệ nhân tạo độc lập xây dựng bằng FastAPI trên Python 3.11 trở lên. Toàn bộ lưu lượng giao tiếp giữa dịch vụ lõi và dịch vụ trí tuệ nhân tạo đi qua kênh nội bộ có xác thực bằng khóa X-Internal-Api-Key và mã truy vết X-Correlation-Id, đảm bảo trình duyệt không gọi trực tiếp vào dịch vụ trí tuệ nhân tạo và dịch vụ trí tuệ nhân tạo không ghi trực tiếp vào cơ sở dữ liệu quan hệ.
- Ngân hàng câu hỏi chuẩn hóa và tính năng cộng đồng: Hệ thống chuẩn hóa 255 câu hỏi phỏng vấn ngành Công nghệ thông tin theo lược đồ ngân hàng câu hỏi chuẩn và bộ phân loại chuyên môn ngành Công nghệ thông tin gồm 8 lĩnh vực, 27 vị trí và 58 chủ đề. Nền tảng hỗ trợ đầy đủ các nghiệp vụ tìm kiếm, lọc đa tiêu chí, đánh dấu yêu thích, bình luận cộng đồng, quy trình đóng góp và kiểm duyệt câu hỏi nhiều bước, cũng như chế độ phiên phỏng vấn tùy chỉnh sử dụng bản sao dữ liệu độc lập.
- Hoàn thiện 13 điểm cuối API cho các chuỗi xử lý trí tuệ nhân tạo: Dịch vụ trí tuệ nhân tạo cung cấp trọn bộ các tác vụ từ biểu diễn ngữ nghĩa bằng mô hình multilingual-e5-base [3], đồng bộ chỉ mục vector, phát hiện câu hỏi tương tự, gợi ý 8 trường siêu dữ liệu, chọn lọc câu hỏi không tiêu tốn token của mô hình ngôn ngữ lớn dựa trên thuật toán MMR [4], đến trích xuất và cá nhân hóa hồ sơ ứng viên định dạng PDF hoặc DOCX. Bên cạnh đó, hệ thống còn hỗ trợ nhận dạng tiếng nói bằng Whisper và PhoWhisper [1], [2], phân tích âm thanh khách quan bằng thư viện Librosa [6] kết hợp phát hiện đoạn có tiếng nói và nhận diện từ đệm, chấm điểm câu trả lời và tổng hợp báo cáo lộ trình ôn tập.
- Cơ chế chấm điểm 3 khối tách biệt: Hệ thống áp dụng phương pháp đánh giá lai, tách bạch hoàn toàn ba khối kết quả gồm Điểm chuyên môn, Chỉ số trình bày âm thanh và Nhận xét giao tiếp, đồng thời loại bỏ hoàn toàn nhãn suy diễn tính cách. Quy trình chấm điểm sử dụng mô hình ngôn ngữ lớn đóng vai trò giám khảo theo tiêu chí thang rời rạc từ 0 đến 4 [5], còn tầng Python đảm nhiệm kiểm tra đầu vào, quy đổi sang thang từ 0 đến 100 và tính điểm tổng hợp cuối cùng theo trọng số cố định.
- Tối ưu tài nguyên vận hành trên phần cứng phổ thông: Kết quả thực nghiệm trên card đồ họa NVIDIA RTX 2050 dung lượng 4 GB VRAM cho thấy cấu hình lai gồm multilingual-e5-base chạy trên CPU kết hợp PhoWhisper Small chạy trên GPU ở chế độ FP16 chỉ tiêu thụ mức VRAM đỉnh 954,0 MB, còn trống 3.141,5 MB VRAM và tiêu thụ 3.012,2 MB bộ nhớ RAM. Mức tiêu thụ này giảm 52,9% so với cấu hình chạy đồng thời cả hai mô hình trên GPU vốn chiếm tới 2.026,0 MB VRAM, giúp hệ thống vận hành ổn định khi xử lý các tệp âm thanh dài từ 60 đến 300 giây mà không phát sinh lỗi tràn bộ nhớ.

## 5.2. Hạn chế của đề tài

Bên cạnh các kết quả đạt được, nghiên cứu vẫn còn một số hạn chế khách quan cần được ghi nhận và khắc phục trong các giai đoạn tiếp theo:

- Quy mô dữ liệu chuẩn và tập thẩm định còn khiêm tốn: Ngân hàng câu hỏi khởi tạo mới đạt 255 câu hỏi. Các bộ dữ liệu kiểm thử độ tương quan chấm điểm và trích xuất hồ sơ ứng viên mới dừng ở quy mô thử nghiệm nội bộ, chưa có hội đồng chuyên gia tuyển dụng độc lập chấm chéo trên tập mẫu lớn.
- Sai số nhận dạng tiếng nói với thuật ngữ song ngữ: Dù đã áp dụng cắt khoảng lặng bằng bộ phát hiện tiếng nói, tham số chống lặp và gợi ý từ khóa đầu vào, mô hình nhận dạng tiếng nói vẫn có thể nhận dạng sai một số thuật ngữ chuyên ngành Công nghệ thông tin pha trộn giữa tiếng Việt và tiếng Anh, hoặc khi âm thanh đầu vào có nhiễu nền mạnh.
- Phụ thuộc vào độ trễ và giới hạn của dịch vụ mô hình ngôn ngữ lớn bên ngoài: Các tác vụ suy luận văn bản như gợi ý siêu dữ liệu, chấm điểm theo tiêu chí và tổng hợp báo cáo hiện gọi qua cổng mô hình ngôn ngữ lớn tương thích chuẩn OpenAI là FreeLLMAPI Gateway, do đó thời gian phản hồi và độ ổn định chịu ảnh hưởng trực tiếp từ hạ tầng cung cấp mô hình bên ngoài.
- Chưa kiểm thử chịu tải với nhiều người dùng đồng thời: Hệ thống mới được kiểm thử chức năng, kiểm thử tích hợp và đo tài nguyên đơn luồng. Các tác vụ nặng như nhận dạng tiếng nói và chấm điểm hiện vẫn thực thi đồng bộ theo chu kỳ yêu cầu HTTP nên dễ gây nghẽn cổ chai khi nhiều ứng viên nộp bài cùng lúc.
- Phạm vi lĩnh vực còn giới hạn trong ngành Công nghệ thông tin: Bộ phân loại chuyên môn, tập từ khóa chuyên ngành và các mẫu tiêu chí chấm điểm hiện tại mới được thiết kế chuyên biệt cho nhóm vị trí thuộc ngành Công nghệ thông tin.

## 5.3. Hướng phát triển

Từ các hạn chế đã phân tích, hệ thống có thể được mở rộng và nâng cấp theo các hướng cụ thể sau:

- Triển khai hàng đợi tác vụ bất đồng bộ với Redis và Celery: Tách các tác vụ tốn thời gian xử lý như nhận dạng tiếng nói, phân tích âm thanh bằng Librosa, chấm điểm bằng mô hình ngôn ngữ lớn và tổng hợp báo cáo sang cơ chế hàng đợi bất đồng bộ kết hợp WebSocket hoặc Server-Sent Events để thông báo tiến độ theo thời gian thực, đồng thời tiến hành kiểm thử chịu tải đa người dùng.
- Bổ sung câu hỏi đào sâu động và phản hồi giọng nói thời gian thực: Phát triển cơ chế sinh câu hỏi đào sâu thích nghi trực tiếp theo lỗ hổng kiến thức vừa phát hiện trong câu trả lời của ứng viên, kết hợp mô hình tổng hợp tiếng nói có độ trễ thấp nhằm nâng cao tính chân thực của phiên phỏng vấn.
- Xây dựng tập dữ liệu thẩm định độc lập: Thu thập bộ câu trả lời mẫu có điểm chấm chéo từ các kỹ sư và nhà tuyển dụng để đánh giá hệ số tương quan Pearson và Spearman giữa hệ thống với con người, đồng thời tinh chỉnh danh sách từ khóa chuyên ngành nhằm cải thiện chất lượng nhận dạng tiếng nói song ngữ.
- Mở rộng đa lĩnh vực ngoài Công nghệ thông tin: Tận dụng thiết kế lược đồ và bộ phân loại linh hoạt để bổ sung ngân hàng câu hỏi và tiêu chí đánh giá cho các nhóm ngành khác như Kinh tế, Tài chính, Marketing và Quản trị nhân sự.
- Hoàn thiện đóng gói triển khai và giám sát vận hành: Xây dựng cấu hình Docker Compose thống nhất cho toàn bộ 4 thành phần gồm MySQL, FastAPI, Spring Boot và Next.js, kèm theo hệ thống giám sát chỉ số tài nguyên bằng Prometheus và Grafana để sẵn sàng triển khai trên môi trường máy chủ thực tế.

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

# PHỤ LỤC A. TỪ ĐIỂN DỮ LIỆU VÀ LƯỢC ĐỒ JSON

Phụ lục này trình bày đặc tả chi tiết hai hợp đồng dữ liệu cốt lõi được thống nhất trong hệ thống, gồm lược đồ câu hỏi phỏng vấn chuẩn và cấu trúc dữ liệu JSON đầu ra của chuỗi xử lý chấm điểm 3 khối.

## A.1. Lược đồ Lược đồ ngân hàng câu hỏi chuẩn

Bảng A.1 tổng hợp các trường dữ liệu chính quy định cấu trúc một bản ghi câu hỏi hợp lệ dùng để lưu trữ, kiểm duyệt và đồng bộ giữa dịch vụ trí tuệ nhân tạo với cơ sở dữ liệu MySQL.

**Bảng A.1. Các trường dữ liệu chính của Lược đồ ngân hàng câu hỏi chuẩn**

| Tên trường | Kiểu dữ liệu | Bắt buộc | Ràng buộc và giá trị cho phép | Mô tả chức năng |
|---|---|---|---|---|
| schema_version | Chuỗi ký tự | Không | Chuỗi định danh phiên bản lược đồ | Phiên bản lược đồ dữ liệu câu hỏi |
| question_id | Chuỗi ký tự | Có | Định dạng mã chữ in hoa, gạch dưới và số, ví dụ BE_API_001 | Mã định danh duy nhất và ổn định cho câu hỏi |
| question_text | Chuỗi ký tự | Có | Độ dài từ 10 đến 1.000 ký tự | Nội dung câu hỏi phỏng vấn rõ ràng, không mơ hồ |
| field_ids | Mảng chuỗi | Có | Tối thiểu 1 phần tử duy nhất theo bộ phân loại chuyên môn chuẩn | Danh sách mã lĩnh vực Công nghệ thông tin của câu hỏi |
| position_ids | Mảng chuỗi | Có | Tối thiểu 1 phần tử duy nhất theo bộ phân loại chuyên môn chuẩn | Danh sách mã vị trí tuyển dụng phù hợp |
| topic_ids | Mảng chuỗi | Có | Tối thiểu 1 phần tử duy nhất theo bộ phân loại chuyên môn chuẩn | Danh sách mã chủ đề kiến thức liên quan |
| question_type | Chuỗi ký tự | Có | TECHNICAL, BEHAVIORAL, EXPERIENCE, SCENARIO, PROBLEM_SOLVING, SYSTEM_DESIGN, DEEP_DIVE | Phân loại câu hỏi phỏng vấn |
| difficulty | Chuỗi ký tự | Có | EASY, MEDIUM, HARD | Độ khó nội tại của câu hỏi |
| applicable_levels | Mảng chuỗi | Có | Tập con của INTERN, FRESHER, JUNIOR, MIDDLE, SENIOR | Các cấp bậc ứng viên phù hợp với câu hỏi |
| cognitive_level | Chuỗi ký tự | Có | REMEMBER, UNDERSTAND, APPLY, ANALYZE, EVALUATE, CREATE | Bậc nhận thức theo thang Bloom |
| intent | Chuỗi ký tự | Có | Độ dài từ 5 đến 500 ký tự | Mục tiêu năng lực mà câu hỏi cần kiểm chứng |
| core_concepts | Mảng chuỗi | Có | Phần tử duy nhất; tối thiểu 1 mục khi ở trạng thái APPROVED | Các khái niệm cốt lõi cần kiểm đếm khi chấm điểm |
| expected_keywords | Mảng chuỗi | Có | Phần tử duy nhất; tối thiểu 1 mục khi ở trạng thái APPROVED | Từ khóa tham khảo hỗ trợ truy xuất và đánh giá |
| rubric_criteria | Mảng chuỗi | Có | Mỗi phần tử có tối thiểu 5 ký tự; tối thiểu 2 mục khi ở trạng thái APPROVED | Tiêu chí chấm điểm dành cho người duyệt và mô hình ngôn ngữ lớn |
| answer_outline | Chuỗi ký tự | Có | Tối đa 3.000 ký tự; tối thiểu 15 ký tự khi ở trạng thái APPROVED | Dàn ý câu trả lời tham khảo |
| follow_up_questions | Mảng chuỗi | Có | Phần tử duy nhất, mỗi câu có tối thiểu 5 ký tự | Danh sách câu hỏi đào sâu gợi ý |
| source | Chuỗi ký tự | Có | Độ dài từ 1 đến 200 ký tự | Nguồn gốc câu hỏi, ví dụ Team-authored |
| source_license | Chuỗi ký tự | Có | Độ dài từ 1 đến 100 ký tự | Điều kiện bản quyền và sử dụng, ví dụ Original |
| review_status | Chuỗi ký tự | Có | DRAFT, PENDING_REVIEW, APPROVED, REJECTED | Trạng thái của câu hỏi trong quy trình kiểm duyệt |
| review_notes | Chuỗi ký tự | Không | Tối đa 1.000 ký tự, mặc định là chuỗi rỗng | Ghi chú kiểm duyệt hoặc lý do từ chối |

Lược đồ trên áp dụng ràng buộc theo điều kiện nếu thì: chỉ khi câu hỏi chuyển sang trạng thái APPROVED thì hệ thống mới bắt buộc phải có đầy đủ danh sách khái niệm cốt lõi, từ khóa tham khảo, tối thiểu 2 tiêu chí chấm điểm và dàn ý câu trả lời đạt độ dài tối thiểu 15 ký tự. Cách thiết kế này vừa giữ sự linh hoạt ở bước đóng góp bản nháp, vừa bảo đảm chất lượng dữ liệu đầu vào cho chuỗi xử lý chấm điểm.

## A.2. Cấu trúc JSON đầu ra chấm điểm 3 khối

Bảng A.2 mô tả cấu trúc phản hồi của giao diện lập trình chấm điểm câu trả lời, thể hiện rõ sự tách biệt giữa ba khối đánh giá.

**Bảng A.2. Cấu trúc JSON đầu ra chấm điểm 3 khối**

| Khối dữ liệu và trường gốc | Các trường con chính | Kiểu dữ liệu | Ý nghĩa và quy tắc ràng buộc |
|---|---|---|---|
| Thông tin phiên và cổng tiền kiểm | session_mode, question_id, gate_decision, gate_reason, warnings | Chuỗi ký tự, giá trị rỗng, mảng chuỗi | Chế độ phiên STANDARD hoặc CUSTOM với question_id bằng rỗng ở chế độ CUSTOM; quyết định tiền kiểm gồm ANSWER, SKIP hoặc CLARIFY kèm cảnh báo phát sinh |
| Khối 1 content_evaluation: Điểm chuyên môn | content_score, relevance_score, keyword_score, completeness_score, final_score | Số thực từ 0,0 đến 100,0 | Các điểm thành phần và điểm tổng hợp chuyên môn do tầng Python quy đổi từ thang rời rạc từ 0 đến 4 và tính theo trọng số cố định |
| Khối 1 content_evaluation: Chi tiết và bằng chứng | criteria_scores, concept_checks, evidence, strengths, improvements, semantic_relevance_score, semantic_relevance_signal, is_follow_up, include_in_main_average | Mảng đối tượng, mảng chuỗi, số thực, chuỗi ký tự, giá trị luận lý | Chi tiết điểm từng tiêu chí, trạng thái khái niệm gồm COVERED, PARTIAL hoặc MISSING, trích dẫn lời thoại, tín hiệu ngữ nghĩa e5-base ở mức HIGH, MEDIUM, LOW hoặc UNAVAILABLE, cùng cờ loại trừ câu hỏi đào sâu khỏi điểm trung bình chính |
| Khối 2 delivery_metrics: Chỉ số trình bày | available, wpm, audio_duration_sec, speech_duration_sec, silence_ratio, long_pause_count, long_pause_duration_sec, filler_word_count, filler_word_ratio, pitch_mean_hz, pitch_std_hz, rms_mean, rms_std, observations | Giá trị luận lý, số thực, số nguyên, mảng chuỗi | Toàn bộ chỉ số âm thanh đo khách quan từ bộ phát hiện tiếng nói, thư viện Librosa và bộ đếm từ đệm; tách biệt hoàn toàn khỏi điểm chuyên môn và chỉ đưa ra nhận xét mô tả trung tính |
| Khối 3 communication_feedback: Nhận xét giao tiếp | structure_feedback, coherence_feedback, professional_tone_feedback, evidence | Chuỗi ký tự, mảng chuỗi | Nhận xét về cấu trúc trình bày, độ mạch lạc và ngôn ngữ chuyên nghiệp kèm bằng chứng từ lời thoại; cấu hình từ chối trường lạ nhằm ngăn chặn tuyệt đối nhãn suy diễn tính cách |
| Siêu dữ liệu truy vết | model_version, pipeline_version, prompt_version, rubric_version | Đối tượng siêu dữ liệu | Thông tin phiên bản mô hình, chuỗi xử lý, câu lệnh mẫu và bộ tiêu chí chấm điểm phục vụ kiểm toán và tái lập kết quả |

Cấu trúc dữ liệu trong Bảng A.2 bảo đảm ba nguyên tắc cốt lõi của hệ thống: không trộn chỉ số giọng nói vào điểm kiến thức chuyên môn, không suy diễn tâm lý hay tính cách của ứng viên, và mọi nhận định đánh giá đều gắn liền với bằng chứng trích xuất trực tiếp từ lời thoại.

---

# PHỤ LỤC B. HƯỚNG DẪN CÀI ĐẶT VÀ SỬ DỤNG HỆ THỐNG

## B.1. Yêu cầu môi trường cài đặt

Để triển khai và chạy thử nghiệm đầy đủ hệ thống Smart Interview System trên máy trạm cục bộ chạy hệ điều hành Windows hoặc Linux, môi trường cần đáp ứng các thành phần phần mềm và phần cứng sau:

- Cơ sở dữ liệu: Hệ quản trị cơ sở dữ liệu MySQL phiên bản 8.x đang hoạt động tại cổng mặc định 3306.
- Máy chủ Backend lõi: Bộ phát triển Java JDK phiên bản 21, sử dụng công cụ Maven Wrapper đi kèm sẵn trong mã nguồn dự án.
- Dịch vụ trí tuệ nhân tạo: Ngôn ngữ Python phiên bản 3.11 trở lên cùng thư viện xử lý âm thanh FFmpeg; khuyến nghị máy tính có card đồ họa NVIDIA hỗ trợ CUDA với tối thiểu 4 GB VRAM khi chạy mô hình nhận dạng tiếng nói cục bộ.
- Giao diện người dùng: Môi trường thực thi Node.js phiên bản 20 trở lên kèm trình quản lý gói npm.
- Cổng mô hình ngôn ngữ lớn: Khóa truy cập hợp lệ cho dịch vụ tương thích chuẩn OpenAI, mặc định kết nối tới FreeLLMAPI Gateway chạy cục bộ tại cổng 3001 hoặc nhà cung cấp thay thế được cấu hình qua tệp biến môi trường.

## B.2. Các bước cài đặt và khởi chạy hệ thống

Hệ thống bao gồm 4 thành phần chính cần được khởi tạo và vận hành theo đúng trình tự dưới đây để đảm bảo kết nối thông suốt giữa các tầng.

- Bước 1: Khởi tạo cơ sở dữ liệu MySQL. Người quản trị đăng nhập vào dịch vụ MySQL cục bộ, tạo cơ sở dữ liệu mang tên smart_interview_db và thực thi tệp kịch bản khởi tạo lược đồ có sẵn trong thư mục database của dự án để thiết lập đầy đủ các bảng dữ liệu cùng dữ liệu mẫu ban đầu.
- Bước 2: Cài đặt và cấu hình dịch vụ trí tuệ nhân tạo. Di chuyển vào thư mục ai, tạo môi trường ảo Python độc lập và cài đặt toàn bộ thư viện phụ thuộc từ tệp requirements.txt. Tiếp theo, sao chép tệp cấu hình mẫu thành tệp biến môi trường chính thức và điền các tham số cần thiết gồm khóa giao tiếp nội bộ, địa chỉ cổng mô hình ngôn ngữ lớn, khóa API và cấu hình thiết bị chạy mô hình nhúng cùng mô hình nhận dạng tiếng nói. Trong trường hợp cần xây dựng lại chỉ mục vector cho 255 câu hỏi, chạy kịch bản đồng bộ chỉ mục có sẵn trước khi khởi động dịch vụ.
- Bước 3: Cài đặt thư viện cho giao diện người dùng. Di chuyển vào thư mục frontend và tiến hành tải đầy đủ các gói thư viện giao diện bằng trình quản lý gói npm.
- Bước 4: Khởi chạy đồng thời 3 dịch vụ ứng dụng. Người dùng có thể thiết lập biến môi trường tài khoản cơ sở dữ liệu rồi chạy kịch bản khởi động nhanh đặt tại thư mục scripts của dự án để mở tự động cả ba dịch vụ. Ngoài ra, người dùng cũng có thể khởi chạy thủ công từng thành phần trên ba cửa sổ dòng lệnh riêng biệt theo thứ tự: đầu tiên khởi động dịch vụ trí tuệ nhân tạo FastAPI lắng nghe tại cổng 8000, tiếp theo khởi động máy chủ Backend Spring Boot lắng nghe tại cổng 8080, và cuối cùng khởi động giao diện người dùng Next.js tại cổng 3000.

## B.3. Luồng thao tác sử dụng cơ bản

Sau khi cả ba dịch vụ khởi động thành công, người dùng mở trình duyệt web, truy cập địa chỉ máy cục bộ tại cổng 3000 và thực hiện các thao tác theo trình tự sau:

1. Đăng ký và đăng nhập: Người dùng tạo tài khoản mới hoặc đăng nhập bằng tài khoản đã có để nhận mã phiên xác thực JWT và truy cập vào bảng điều khiển cá nhân.
2. Khám phá và đóng góp ngân hàng câu hỏi: Tại giao diện ngân hàng câu hỏi, người dùng có thể tìm kiếm và lọc câu hỏi theo lĩnh vực, vị trí, chủ đề hoặc độ khó, thực hiện đánh dấu yêu thích hoặc tham gia bình luận trao đổi. Khi đóng góp câu hỏi mới, người dùng nhập nội dung câu hỏi, kích hoạt chức năng trí tuệ nhân tạo gợi ý siêu dữ liệu, kiểm tra hoặc chỉnh sửa lại từng trường thông tin rồi gửi chờ quản trị viên phê duyệt.
3. Tải lên hồ sơ ứng viên: Ở bước tùy chọn trước khi luyện tập, ứng viên có thể tải lên tệp hồ sơ định dạng PDF hoặc DOCX để hệ thống tự động trích xuất kỹ năng, nhận diện khoảng trống kiến thức so với vị trí mục tiêu và cá nhân hóa danh sách câu hỏi phỏng vấn.
4. Thực hiện phiên phỏng vấn: Hệ thống cung cấp hai chế độ luyện tập linh hoạt. Với chế độ tiêu chuẩn STANDARD, ứng viên chọn vị trí, cấp bậc và chủ đề để bộ chọn câu hỏi tự động gợi ý danh sách câu hỏi phù hợp. Với chế độ tùy chỉnh CUSTOM, ứng viên tự nhập danh sách câu hỏi riêng và xác nhận nhanh bộ tiêu chí chấm điểm gợi ý từ trí tuệ nhân tạo để bắt đầu phiên luyện tập độc lập. Trong quá trình phỏng vấn, ứng viên trả lời từng câu hỏi bằng cách ghi âm trực tiếp qua micro để hệ thống chuyển giọng nói thành văn bản và phân tích âm thanh, hoặc nhập câu trả lời bằng văn bản trực tiếp.
5. Xem báo cáo kết quả và lộ trình ôn tập: Sau khi hoàn tất phiên phỏng vấn, hệ thống tổng hợp và hiển thị báo cáo chi tiết gồm 3 khối tách biệt là Điểm chuyên môn kèm bằng chứng trích dẫn, Chỉ số trình bày âm thanh và Nhận xét giao tiếp, cùng phần tổng kết điểm mạnh, điểm yếu và lộ trình ôn tập sắp xếp theo mức độ ưu tiên.
