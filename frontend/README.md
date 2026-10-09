# Smart Interview — Full UI Prototype

Bộ giao diện desktop cho Smart Interview theo đặc tả `Dac_ta_hoan_chinh_giao_dien_Smart_Interview_Desktop.docx`, dùng Next.js App Router, React, TypeScript, Tailwind CSS 4 và `lucide-react`.

> **Phạm vi:** Đây là frontend prototype. Các tương tác chính (wizard, chọn/lọc dữ liệu mẫu, modal, checklist, trạng thái rỗng, form validation, giả lập ghi âm bằng MediaRecorder) hoạt động ở trình duyệt. Không có API/backend thật để lưu dữ liệu, phân tích AI, nhận dạng giọng nói, xác thực quyền Admin hoặc tạo báo cáo thực tế. Mọi dữ liệu minh họa được đánh dấu trong giao diện.

## Các route đã triển khai

### Landing và người dùng

| Route | Mục đích |
|---|---|
| `/` | Landing page hiện có, media/animation và video demo |
| `/dashboard` | Dashboard người dùng hiện có |
| `/interview` | Điều hướng tới bước thiết lập phỏng vấn |
| `/interview/setup` | Wizard 3 bước: CV/vị trí → cấu hình → xem trước câu hỏi |
| `/interview/room` | Phòng phỏng vấn tập trung, tiến độ câu hỏi, xin quyền microphone, ghi âm thử, transcript demo, modal thoát và màn hình hoàn tất |
| `/report/processing` | Trạng thái tạo báo cáo, có thể mô phỏng lỗi và thử lại |
| `/report/demo` hoặc `/report/[id]` | Tổng quan điểm, năng lực, chủ đề, AI feedback, phân tích giọng nói và accordion đánh giá từng câu |
| `/cv` | Quản lý CV mẫu, chọn file PDF, trạng thái phân tích, xem chi tiết, đổi tên, đặt mặc định và xóa |
| `/history` | Tìm kiếm/lọc lịch sử, trạng thái, điểm, mở chi tiết và report |
| `/history/[id]` | Chi tiết session, tabs, timeline câu hỏi và artifacts |
| `/progress` | KPI, xu hướng điểm, năng lực, chủ đề yếu, lọc thời gian và empty state |
| `/settings` | Tabs Hồ sơ/Bảo mật/Thông báo, validation, trạng thái dirty/saved và đăng xuất demo |
| `/support` | FAQ có tìm kiếm, hướng dẫn nhanh và form hỗ trợ demo |
| `/design-system` | Trang component specimens hiện có |

### Admin

| Route | Mục đích |
|---|---|
| `/admin` | Dashboard quản trị, KPI, hàng chờ và hoạt động gần đây |
| `/admin/catalog` | Tabs Lĩnh vực IT, Vị trí, Chủ đề, Phân bố chủ đề; thêm/sửa, đổi trạng thái và kiểm tra tổng weight mẫu |
| `/admin/questions` | Question Bank, tìm kiếm/lọc, chọn nhiều, đổi trạng thái, nhân bản, sửa |
| `/admin/questions/new` | Question Editor, metadata, core concepts, keywords, validation, lưu nháp/gửi kiểm duyệt |
| `/admin/review` | Queue kiểm duyệt, chi tiết câu, quality checklist, ghi chú, phê duyệt/yêu cầu sửa/từ chối |
| `/admin/users` | Quản lý người dùng, search/filter, xem chi tiết, khóa/mở khóa demo; chặn tự khóa tài khoản mẫu hiện tại |

## Cấu trúc chính

```text
src/
├── app/
│   ├── admin/                 # Dashboard và module quản trị
│   ├── cv/
│   ├── dashboard/
│   ├── history/               # List + session detail
│   ├── interview/             # Setup wizard + room
│   ├── progress/
│   ├── report/                # Processing + report detail
│   ├── settings/
│   ├── support/
│   ├── design-system/
│   ├── globals.css
│   ├── layout.tsx
│   └── page.tsx
└── components/
    ├── dashboard/             # Components landing/dashboard có sẵn
    ├── landing/
    ├── layout/AppShell.tsx    # Sidebar user/admin, header, card, buttons, badges, empty state
    └── ui/                    # Button/Input/Logo/SoundOrb dùng chung
```

## Chạy độc lập

Yêu cầu Node.js 20.9+ (khuyến nghị Node 22).

```bash
npm install
npm run dev
```

Mở `http://localhost:3000`.

Nếu dự án của bạn đã có `package.json`, `src/app/layout.tsx`, `globals.css`, `Button.tsx` hoặc `Input.tsx`, **không ghi đè tất cả một cách mù quáng**. Hãy sao lưu và ghép thay đổi cần thiết. `layout.tsx` trong gói là layout tối giản cho trường hợp dự án chưa có layout; nếu layout hiện tại đã có metadata/provider/font thì giữ layout hiện tại và chỉ đảm bảo nó import `./globals.css`.

Nếu đang tích hợp vào dự án hiện có:

1. Sao lưu `src/app` và `src/components`.
2. Chép các route mới và `src/components/layout/AppShell.tsx` vào dự án.
3. Giữ `Button.tsx`, `Input.tsx`, auth pages và các provider đang dùng của bạn; `AppShell` dùng component `Button` sẵn có cho button dùng chung.
4. Giữ token màu trong `globals.css` (`brand-primary`, `brand-hover`, `text-main`, `text-muted`, `border-soft`, `surface-bg`).
5. Đảm bảo alias `@/*` trỏ đến `src/*` trong `tsconfig.json`.
6. Đảm bảo có các package `next`, `react`, `react-dom`, `lucide-react`, `tailwindcss` v4 và `@tailwindcss/postcss`.
7. Chạy `npm run dev`, sau đó `npm run build` trong dự án của bạn.

## Các giới hạn cần biết trước khi kết nối backend

- CV picker hiện kiểm tra PDF và dung lượng ở client; file không được tải lên server hay lưu lâu dài.
- Wizard lưu lựa chọn trong state trang; chuyển bước trong cùng trang không mất cấu hình, nhưng chưa persist qua refresh và chưa gọi API tạo session.
- Phòng phỏng vấn xin quyền microphone và ghi âm bằng `MediaRecorder` nếu trình duyệt cho phép. Transcript hiện là demo, chưa chạy Whisper/STT; dữ liệu ghi âm không được upload.
- Report, History, Progress, Question Bank, Catalog và Users dùng dữ liệu mẫu trong component state, không phải dữ liệu backend.
- Các thao tác admin chỉ đổi state cục bộ, chưa có RBAC, audit log hoặc API.
- Nút xuất PDF, phân tích lại, khôi phục session và OAuth thật không được giả vờ là đã chạy thành công.
- Các route login/register/forgot-password trong dự án của bạn không bị xóa bởi gói này; hãy giữ các trang xác thực hiện tại.

## Màu và UX

- Primary: `#4557DB`
- Text: `#18223F`
- Teal: `#228A96`
- Background: `#F8FAFF` / `#F7F9FF`
- Border: `#DFE6F5`
- Desktop-first theo frame 1440×1024, responsive co lại ở màn hình nhỏ.
- Có empty state, loading/processing state, error/notice state, confirm modal cho hành động có rủi ro và nhãn phân biệt dữ liệu demo.
