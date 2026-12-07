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

<!-- AUTO_TOC_TABLES_FIGURES -->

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
