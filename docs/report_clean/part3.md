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
