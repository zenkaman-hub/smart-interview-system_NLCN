# Smart Interview UI pages

Bộ giao diện Next.js App Router + TypeScript + Tailwind CSS v4, dựa theo các ảnh tham chiếu của Smart Interview.

## Routes
- `/` — Landing page
- `/dashboard` — Dashboard có dữ liệu mẫu và nút đổi sang trạng thái trống
- `/design-system` — Trang kiểm tra component và token giao diện

## Cài vào dự án hiện tại
Chép các thư mục `src/app` và `src/components` vào thư mục `src` của dự án. Trước khi ghi đè, hãy sao lưu các file trùng tên. `src/app/globals.css` trong gói là bản đề xuất cập nhật dựa trên file globals bạn đã gửi.

Bộ code tái sử dụng `Button` và `Input` từ `src/components/ui`. Hai file này được kèm theo ZIP để tiện đối chiếu; nếu bản trong dự án của bạn đã được chỉnh sửa, giữ bản của bạn và chỉ kiểm tra tương thích.

## Yêu cầu
- Next.js App Router
- React + TypeScript
- Tailwind CSS v4
- `lucide-react`
- Alias `@/*` trỏ đến `src/*` trong `tsconfig.json`

Nếu thiếu icon package: `npm install lucide-react`.

## Font Inter
Trong `src/app/layout.tsx`, nếu chưa tải Inter, có thể cấu hình:

```tsx
import { Inter } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin", "vietnamese"], variable: "--font-inter" });

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="vi">
      <body className={inter.variable}>{children}</body>
    </html>
  );
}
```

Nếu `layout.tsx` hiện tại đã có metadata hoặc provider, không thay toàn bộ file: chỉ ghép phần import Inter, khai báo `inter` và `className={inter.variable}` vào body hiện có.

## Lưu ý
Các trang sử dụng dữ liệu mẫu cho mục đích dựng UI. Các liên kết tới những trang chưa có như `/interview`, `/cv`, `/history`, `/progress`, `/settings` là điểm điều hướng mẫu; cần triển khai route tương ứng sau. Không có API đăng nhập, dữ liệu người dùng hoặc biểu đồ backend được kết nối trong bộ giao diện này.


## Landing page: chèn ảnh, video và hiệu ứng
Trang `/` có các vị trí ảnh và video để bạn thay bằng tài nguyên của dự án. Tạo các thư mục sau trong dự án:

```text
public/
├── images/
│   └── landing/
│       ├── interview-workspace.webp
│       ├── ai-feedback.webp
│       ├── progress-dashboard.webp
│       └── video-poster.webp
└── videos/
    └── smart-interview-demo.mp4
```

- `interview-workspace.webp`: ảnh giao diện phòng phỏng vấn hoặc ảnh người đang luyện tập.
- `ai-feedback.webp`: ảnh báo cáo phản hồi AI.
- `progress-dashboard.webp`: ảnh dashboard/biểu đồ tiến bộ.
- `video-poster.webp`: ảnh bìa video, tỷ lệ 16:9.
- `smart-interview-demo.mp4`: video quay màn hình demo sản phẩm, khuyến nghị 10–60 giây, 16:9.

Bộ v3 đã kèm sẵn các ảnh minh họa WebP và video demo MP4 16:9 để trang hiển thị sinh động ngay sau khi chạy. Bạn có thể thay các file trong `public/images/landing/` và `public/videos/smart-interview-demo.mp4` bằng tài nguyên của mình, giữ nguyên tên file hoặc sửa đường dẫn trong `src/components/landing/LandingPage.tsx`. Hiệu ứng gồm reveal khi cuộn, thẻ nổi nhẹ, sóng âm chuyển động, điểm số chạy vào và hiệu ứng hover; các animation tôn trọng cài đặt `prefers-reduced-motion`. Video không tự phát; người xem chủ động bấm play.
