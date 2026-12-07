"use client";

import { useEffect } from "react";
import Link from "next/link";
import {
  ArrowRight,
  AudioLines,
  BrainCircuit,
  Briefcase,
  CheckCircle2,
  ChevronRight,
  ClipboardCheck,
  Code2,
  Database,
  FileText,
  Layers3,
  MessageSquareText,
  Mic,
  PlayCircle,
  ShieldCheck,
  Target,
  TrendingUp,
} from "lucide-react";
import BrandLogo from "@/components/ui/BrandLogo";
import SectionHeading from "@/components/ui/SectionHeading";
import MediaSlot from "@/components/landing/MediaSlot";

const features = [
  {
    icon: Mic,
    title: "Phỏng vấn bằng giọng nói",
    body: "Trả lời tự nhiên như một buổi phỏng vấn thật, không chỉ chọn đáp án trắc nghiệm.",
  },
  {
    icon: BrainCircuit,
    title: "Phân tích bằng AI",
    body: "Đánh giá nội dung, mức độ liên quan và từ khóa quan trọng trong câu trả lời.",
  },
  {
    icon: TrendingUp,
    title: "Theo dõi tiến bộ",
    body: "Quan sát điểm số qua từng buổi và nhận gợi ý cụ thể để cải thiện kỹ năng.",
  },
  {
    icon: FileText,
    title: "Câu hỏi theo CV và JD",
    body: "Tạo trải nghiệm luyện tập sát với vị trí và kinh nghiệm bạn đang hướng đến.",
  },
  {
    icon: AudioLines,
    title: "Phản hồi giọng nói",
    body: "Theo dõi độ trôi chảy, nhịp nói và khoảng lặng để luyện cách trình bày mạch lạc.",
  },
  {
    icon: ShieldCheck,
    title: "Luyện tập chủ động",
    body: "Luyện bất cứ lúc nào, xem lại nhận xét chi tiết và tự xây dựng lộ trình phù hợp.",
  },
];

const highlights = [
  { icon: Mic, title: "Luyện giọng nói tự nhiên" },
  { icon: BrainCircuit, title: "Chấm điểm đa tiêu chí" },
  { icon: FileText, title: "Câu hỏi sát CV & JD" },
  { icon: TrendingUp, title: "Theo dõi tiến bộ rõ ràng" },
];

const steps = [
  {
    title: "Tải CV và chọn vị trí",
    desc: "Chọn vị trí mục tiêu, cấp độ kinh nghiệm và cung cấp thông tin cần thiết.",
  },
  {
    title: "AI chuẩn bị câu hỏi",
    desc: "Hệ thống lựa chọn bộ câu hỏi phù hợp theo vai trò và chủ đề trọng tâm.",
  },
  {
    title: "Trả lời bằng giọng nói",
    desc: "Thực hành trả lời trực tiếp bằng micro theo nhịp độ thoải mái của bạn.",
  },
  {
    title: "Xem báo cáo và cải thiện",
    desc: "Nhận điểm chi tiết, góp ý theo từng ý trả lời và định hướng luyện tiếp.",
  },
];

const topics = [
  "Java & OOP",
  "REST API",
  "Database",
  "System Design",
  "Data Structures",
  "Operating Systems",
  "Networking",
  "Git & Workflow",
  "Testing",
  "Cloud Fundamentals",
  "Behavioral",
  "Problem Solving",
];

const reportMetrics = [
  { name: "Nội dung", v: 82 },
  { name: "Mức độ liên quan", v: 86 },
  { name: "Bao phủ từ khóa", v: 74 },
  { name: "Trình bày", v: 79 },
];

export default function LandingPage() {
  useEffect(() => {
    const items = document.querySelectorAll<HTMLElement>(".si-reveal");
    if (!("IntersectionObserver" in window)) {
      items.forEach((item) => item.classList.add("si-visible"));
      return;
    }
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("si-visible");
            observer.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );
    items.forEach((item) => observer.observe(item));
    return () => observer.disconnect();
  }, []);

  return (
    <main className="overflow-x-hidden bg-white text-text-main">
      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-border-soft/80 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-3.5 sm:px-8">
          <BrandLogo />
          <nav className="hidden items-center gap-7 text-sm font-medium text-text-muted lg:flex">
            <a href="#features" className="transition hover:text-brand-primary">
              Tính năng
            </a>
            <a href="#process" className="transition hover:text-brand-primary">
              Quy trình
            </a>
            <a href="#topics" className="transition hover:text-brand-primary">
              Chủ đề
            </a>
            <a href="#reports" className="transition hover:text-brand-primary">
              Báo cáo
            </a>
          </nav>
          <div className="flex items-center gap-2">
            <Link
              href="/login"
              className="inline-flex whitespace-nowrap rounded-xl px-3 py-2 text-xs font-semibold text-text-main transition hover:bg-slate-100 sm:px-4 sm:py-2.5 sm:text-sm"
            >
              Đăng nhập
            </Link>
            <Link
              href="/register"
              className="inline-flex whitespace-nowrap items-center justify-center rounded-xl bg-brand-primary px-3.5 py-2 text-xs font-semibold text-white shadow-sm transition hover:bg-brand-hover sm:px-4 sm:py-2.5 sm:text-sm"
            >
              Bắt đầu miễn phí
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative bg-gradient-to-br from-[#EEF2FF] via-[#F8FAFF] to-[#F0FAFB]">
        <div className="mx-auto grid max-w-7xl items-center gap-10 px-5 py-14 sm:px-8 sm:py-18 lg:grid-cols-[.95fr_1.05fr] lg:gap-12 lg:py-20">
          <div className="si-reveal si-from-left relative z-10">
            <span className="inline-flex rounded-full bg-brand-primary/10 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.14em] text-brand-primary">
              AI Coach cho hành trình IT
            </span>
            <h1 className="mt-4 max-w-xl text-3xl font-extrabold leading-[1.12] tracking-tight sm:text-5xl xl:text-[52px]">
              Luyện phỏng vấn IT{" "}
              <span className="text-brand-teal">thông minh cùng AI</span>
            </h1>
            <p className="mt-4 max-w-lg text-sm leading-7 text-text-muted sm:text-base">
              Luyện tập phỏng vấn bằng giọng nói, nhận phản hồi chi tiết tự động và theo dõi sự
              tiến bộ của bạn qua từng buổi luyện tập.
            </p>
            <div className="mt-7 flex flex-wrap gap-3">
              <Link
                href="/register"
                className="si-pulse-glow inline-flex items-center justify-center gap-2 rounded-xl bg-brand-primary px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:-translate-y-0.5 hover:bg-brand-hover"
              >
                Bắt đầu luyện tập <ArrowRight size={16} />
              </Link>
              <a
                href="#demo"
                className="inline-flex items-center justify-center gap-2 rounded-xl border border-border-soft bg-white px-5 py-3 text-sm font-semibold text-text-main transition hover:bg-slate-50"
              >
                <PlayCircle size={16} className="text-brand-primary" />
                Xem video demo
              </a>
            </div>
            <div className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-xs font-medium text-text-muted">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 size={15} className="text-brand-teal" />
                Luyện theo tốc độ của bạn
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 size={15} className="text-brand-teal" />
                Phản hồi có định hướng
              </span>
            </div>
          </div>

          <div className="si-hero-art si-reveal si-from-right relative mx-auto w-full max-w-[600px]">
            <div className="si-hero-halo absolute inset-[8%] rounded-full bg-gradient-to-br from-indigo-300/35 via-sky-200/30 to-teal-200/30 blur-3xl" />
            <div className="si-hero-image-wrap relative overflow-hidden rounded-[26px] border border-white/80 bg-white/75 p-2 shadow-[0_24px_70px_rgba(55,74,155,0.16)] backdrop-blur sm:p-2.5">
              <img
                src="/images/landing/ai-interview-hero.webp"
                alt="Minh họa giao diện phỏng vấn AI và bảng đánh giá"
                className="si-hero-image aspect-[16/10] w-full rounded-[20px] object-cover"
              />
              <div className="absolute inset-x-4 bottom-4 flex items-center justify-between gap-3 rounded-2xl border border-white/80 bg-white/92 px-4 py-3 shadow-md backdrop-blur-md sm:inset-x-6 sm:bottom-6">
                <div className="flex items-center gap-3">
                  <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-surface-soft text-brand-primary">
                    <Mic size={18} />
                  </span>
                  <div>
                    <p className="text-xs font-bold text-text-main">AI đang lắng nghe</p>
                    <p className="mt-0.5 text-[11px] text-text-muted">
                      Phân tích câu trả lời theo thời gian thực
                    </p>
                  </div>
                </div>
                <div className="si-wave-mini shrink-0" aria-label="Sóng âm đang chuyển động">
                  {Array.from({ length: 11 }, (_, i) => (
                    <span key={i} className="si-wave-bar" />
                  ))}
                </div>
              </div>
            </div>

            <div className="si-float si-float-two absolute -right-2 top-[14%] hidden rounded-2xl border border-white bg-white/95 p-3.5 shadow-lg sm:block">
              <p className="text-[11px] font-medium text-text-muted">Điểm nội dung</p>
              <p className="mt-0.5 text-xl font-extrabold text-brand-primary">
                82<span className="text-xs font-semibold text-text-muted">/100</span>
              </p>
              <div className="mt-2 h-1.5 w-24 overflow-hidden rounded-full bg-indigo-100">
                <div className="si-score-fill h-full rounded-full bg-brand-primary" />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Highlights strip */}
      <section className="si-reveal border-y border-border-soft bg-white">
        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-4 px-5 py-5 sm:px-8 md:grid-cols-4">
          {highlights.map(({ icon: Icon, title }) => (
            <div key={title} className="flex items-center gap-3 text-xs font-semibold text-text-main sm:text-sm">
              <span className="shrink-0 rounded-xl bg-surface-soft p-2.5 text-brand-primary">
                <Icon size={17} />
              </span>
              <span>{title}</span>
            </div>
          ))}
        </div>
      </section>

      {/* Visual Showcase */}
      <section className="si-reveal bg-white px-5 py-14 sm:px-8 sm:py-16">
        <div className="mx-auto max-w-7xl">
          <SectionHeading
            eyebrow="Trải nghiệm trực quan"
            title="Không chỉ đọc câu trả lời — hãy nhìn thấy hành trình tiến bộ"
            description="Giao diện luyện tập gọn gàng, phản hồi rõ ràng theo từng tiêu chí và bảng thống kê giúp bạn dễ dàng theo dõi sự cải thiện sau mỗi buổi."
            centered
          />
          <div className="mt-9 grid gap-4 md:grid-cols-12">
            <div className="si-reveal si-delay-1 md:col-span-7">
              <MediaSlot
                src="/images/landing/interview-workspace.webp"
                alt="Giao diện buổi phỏng vấn Smart Interview"
                label="Giao diện phỏng vấn trực tiếp"
                aspect="video"
                className="h-full min-h-[240px]"
              />
            </div>
            <div className="grid gap-4 md:col-span-5">
              <MediaSlot
                src="/images/landing/ai-feedback.webp"
                alt="Báo cáo phản hồi chi tiết từ AI"
                label="Phản hồi & chấm điểm AI"
                aspect="wide"
                className="si-reveal si-delay-2 min-h-[148px]"
              />
              <MediaSlot
                src="/images/landing/progress-dashboard.webp"
                alt="Bảng theo dõi tiến bộ qua từng buổi luyện tập"
                label="Theo dõi tiến bộ qua từng buổi"
                aspect="wide"
                className="si-reveal si-delay-3 min-h-[148px]"
              />
            </div>
          </div>
        </div>
      </section>

      {/* Video Demo */}
      <section
        id="demo"
        className="si-reveal relative overflow-hidden bg-gradient-to-br from-[#EEF2FF] via-[#F8FAFF] to-[#F0FAFB] px-5 py-14 sm:px-8 sm:py-18"
      >
        <div className="pointer-events-none absolute -right-20 top-8 h-64 w-64 rounded-full bg-teal-200/30 blur-3xl" />
        <div className="relative mx-auto grid max-w-7xl items-center gap-8 lg:grid-cols-[.85fr_1.15fr] lg:gap-10">
          <div className="si-reveal si-from-left">
            <SectionHeading
              eyebrow="Xem demo thực tế"
              title="Một buổi luyện phỏng vấn diễn ra như thế nào?"
              description="Xem nhanh quy trình từ lúc chọn vị trí, trả lời câu hỏi bằng giọng nói đến khi nhận báo cáo đánh giá chi tiết từ AI."
            />
            <div className="mt-6 flex flex-wrap gap-2.5 text-xs font-medium text-text-main">
              <span className="rounded-full border border-border-soft bg-white px-3.5 py-2 shadow-2xs">
                01 · Chọn vị trí
              </span>
              <span className="rounded-full border border-border-soft bg-white px-3.5 py-2 shadow-2xs">
                02 · Trả lời bằng giọng nói
              </span>
              <span className="rounded-full border border-border-soft bg-white px-3.5 py-2 shadow-2xs">
                03 · Xem báo cáo AI
              </span>
            </div>
          </div>

          <div className="si-reveal si-from-right rounded-3xl border border-white bg-white p-2 shadow-[0_20px_60px_rgba(40,58,110,0.14)] sm:p-2.5">
            <video
              className="si-demo-video aspect-video w-full rounded-2xl bg-[#18223F] object-cover"
              controls
              preload="metadata"
              playsInline
              poster="/images/landing/video-poster.webp"
              aria-label="Video giới thiệu Smart Interview"
            >
              <source src="/videos/smart-interview-demo.mp4" type="video/mp4" />
              Trình duyệt của bạn không hỗ trợ video HTML5.
            </video>
          </div>
        </div>
      </section>

      {/* Pain Points */}
      <section className="si-reveal mx-auto max-w-7xl px-5 py-14 sm:px-8 sm:py-18">
        <div className="grid items-center gap-10 lg:grid-cols-[.9fr_1.1fr]">
          <div>
            <SectionHeading
              eyebrow="Thấu hiểu khó khăn"
              title="Bạn đang gặp khó khăn khi tự luyện phỏng vấn?"
              description="Không biết câu trả lời đã đủ ý chưa, cần cải thiện phần nào hay nên bắt đầu luyện từ đâu? Smart Interview giúp bạn có một lộ trình rõ ràng hơn."
            />
            <div className="mt-6 space-y-3">
              {[
                "Không có người luyện tập phỏng vấn cùng",
                "Khó tự đánh giá mức độ đầy đủ của câu trả lời",
                "Chưa biết nên ưu tiên cải thiện kỹ năng nào",
              ].map((text) => (
                <div
                  key={text}
                  className="flex items-center gap-3 rounded-xl border border-border-soft bg-white p-3.5 text-sm font-medium text-text-main shadow-2xs"
                >
                  <span className="shrink-0 rounded-lg bg-surface-soft p-2 text-brand-primary">
                    <Target size={16} />
                  </span>
                  {text}
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-3xl bg-gradient-to-br from-surface-soft to-[#F1FAFB] p-5 sm:p-9">
            <div className="mx-auto max-w-md rounded-2xl border border-border-soft bg-white p-5 shadow-sm sm:p-6">
              <div className="flex items-center gap-3">
                <span className="rounded-xl bg-surface-soft p-2.5 text-brand-primary">
                  <MessageSquareText size={20} />
                </span>
                <div>
                  <p className="text-sm font-bold text-text-main">Phản hồi sau buổi luyện tập</p>
                  <p className="mt-0.5 text-xs text-text-muted">Minh họa nhận xét từ AI</p>
                </div>
              </div>
              <p className="mt-4 rounded-xl bg-surface-bg p-3.5 text-sm leading-6 text-text-muted">
                “Bạn đã nêu được mục đích của REST API. Hãy bổ sung thêm cách chọn HTTP method, mã
                trạng thái và cách xử lý lỗi để câu trả lời thuyết phục hơn.”
              </p>
              <div className="mt-4 grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-surface-soft p-3">
                  <p className="text-xs font-medium text-text-muted">Nội dung</p>
                  <p className="mt-1 text-xl font-bold text-brand-primary">82%</p>
                </div>
                <div className="rounded-xl bg-[#EAF7F6] p-3">
                  <p className="text-xs font-medium text-text-muted">Giọng nói</p>
                  <p className="mt-1 text-xl font-bold text-brand-teal">81%</p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Process */}
      <section id="process" className="si-reveal bg-surface-bg px-5 py-14 sm:px-8 sm:py-18">
        <div className="mx-auto max-w-7xl">
          <SectionHeading
            eyebrow="Quy trình đơn giản"
            title="Luyện phỏng vấn chỉ với 4 bước"
            description="Bắt đầu nhanh, luyện tập có mục tiêu và xem lại kết quả sau mỗi buổi."
            centered
          />
          <div className="mt-9 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {steps.map((step, index) => (
              <article
                key={step.title}
                className="si-lift-card rounded-2xl border border-border-soft bg-white p-5"
              >
                <div className="flex items-center justify-between">
                  <span className="text-2xl font-extrabold text-brand-primary/75">
                    0{index + 1}
                  </span>
                  <ChevronRight size={17} className="text-brand-primary/60" />
                </div>
                <h3 className="mt-4 text-base font-bold text-text-main">{step.title}</h3>
                <p className="mt-2 text-xs leading-6 text-text-muted">{step.desc}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="si-reveal mx-auto max-w-7xl px-5 py-14 sm:px-8 sm:py-18">
        <SectionHeading
          eyebrow="Nền tảng luyện tập"
          title="Một nền tảng cho toàn bộ quá trình luyện phỏng vấn"
          description="Từ chuẩn bị câu hỏi đến theo dõi tiến bộ, mọi thứ được sắp xếp trong một trải nghiệm thống nhất."
        />
        <div className="mt-9 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {features.map(({ icon: Icon, title, body }) => (
            <article
              key={title}
              className="si-lift-card rounded-2xl border border-border-soft bg-white p-5 transition duration-300 hover:border-brand-primary/30"
            >
              <span className="inline-flex rounded-xl bg-surface-soft p-3 text-brand-primary">
                <Icon size={20} />
              </span>
              <h3 className="mt-4 text-base font-bold text-text-main">{title}</h3>
              <p className="mt-2 text-sm leading-6 text-text-muted">{body}</p>
            </article>
          ))}
        </div>
      </section>

      {/* Reports */}
      <section id="reports" className="si-reveal bg-surface-bg px-5 py-14 sm:px-8 sm:py-18">
        <div className="mx-auto grid max-w-7xl items-center gap-10 lg:grid-cols-2">
          <div className="rounded-2xl border border-border-soft bg-white p-5 shadow-sm sm:p-7">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-sm font-bold text-text-main">Báo cáo phỏng vấn</p>
                <p className="mt-0.5 text-xs text-text-muted">Minh họa kết quả sau buổi luyện</p>
              </div>
              <span className="rounded-full bg-surface-soft px-3 py-1 text-[11px] font-semibold text-brand-primary">
                AI đánh giá
              </span>
            </div>
            <div className="mt-6 grid gap-6 sm:grid-cols-[136px_1fr] sm:items-center">
              <div className="mx-auto flex h-32 w-32 flex-col items-center justify-center rounded-full border-[7px] border-brand-primary text-center sm:mx-0">
                <span className="text-3xl font-extrabold text-text-main">84</span>
                <span className="text-[11px] text-text-muted">/100 điểm</span>
              </div>
              <div className="space-y-3.5">
                {reportMetrics.map((metric) => (
                  <div key={metric.name}>
                    <div className="mb-1 flex justify-between text-xs">
                      <span className="text-text-muted">{metric.name}</span>
                      <span className="font-semibold text-text-main">{metric.v}%</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-surface-soft">
                      <div
                        className="h-1.5 rounded-full bg-brand-primary"
                        style={{ width: `${metric.v}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="mt-6 rounded-xl bg-[#EAF7F2] p-4 text-xs leading-5 text-emerald-800">
              <strong className="font-semibold">Điểm mạnh:</strong> Câu trả lời có cấu trúc rõ ràng.{" "}
              <strong className="font-semibold">Gợi ý:</strong> Bổ sung ví dụ thực tế để tăng độ
              thuyết phục.
            </div>
          </div>

          <div>
            <SectionHeading
              eyebrow="Báo cáo rõ ràng"
              title="Không chỉ chấm câu trả lời — AI phân tích cách bạn phỏng vấn"
              description="Xem điểm số theo từng tiêu chí, nhận biết điểm mạnh và xác định chủ đề cần luyện thêm thay vì chỉ nhận một con số tổng."
            />
            <div className="mt-6 space-y-4">
              {[
                {
                  icon: ClipboardCheck,
                  title: "Phản hồi có định hướng",
                  body: "Nhận góp ý cụ thể gắn liền với nội dung câu trả lời của bạn.",
                },
                {
                  icon: Target,
                  title: "Phát hiện điểm cần cải thiện",
                  body: "Ưu tiên những chủ đề còn thiếu ý hoặc đang có điểm thấp.",
                },
                {
                  icon: TrendingUp,
                  title: "Theo dõi qua từng buổi",
                  body: "So sánh kết quả giữa các lần luyện để thấy rõ sự tiến bộ.",
                },
              ].map(({ icon: Icon, title, body }) => (
                <div key={title} className="flex items-start gap-3.5">
                  <span className="shrink-0 rounded-xl border border-border-soft bg-white p-2.5 text-brand-primary shadow-2xs">
                    <Icon size={18} />
                  </span>
                  <div>
                    <h3 className="text-sm font-bold text-text-main">{title}</h3>
                    <p className="mt-0.5 text-xs leading-5 text-text-muted">{body}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Topics */}
      <section id="topics" className="si-reveal mx-auto max-w-7xl px-5 py-14 sm:px-8 sm:py-18">
        <SectionHeading
          eyebrow="Theo vị trí IT"
          title="Luyện tập theo chủ đề bạn hướng đến"
          description="Bắt đầu từ kiến thức nền tảng và mở rộng dần theo mục tiêu nghề nghiệp của bạn."
        />
        <div className="mt-8 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          {topics.map((topic, index) => (
            <Link
              href="/register"
              key={topic}
              className="si-lift-card group flex items-center justify-between rounded-xl border border-border-soft bg-white p-3.5 transition hover:border-brand-primary/40 hover:bg-[#F8F9FF] sm:p-4"
            >
              <span className="flex items-center gap-2.5 text-xs font-semibold text-text-main sm:gap-3 sm:text-sm">
                <span className="shrink-0 rounded-lg bg-surface-soft p-2 text-brand-primary">
                  {index % 3 === 0 ? (
                    <Code2 size={16} />
                  ) : index % 3 === 1 ? (
                    <Database size={16} />
                  ) : (
                    <Layers3 size={16} />
                  )}
                </span>
                <span>{topic}</span>
              </span>
              <ChevronRight
                size={15}
                className="shrink-0 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-brand-primary"
              />
            </Link>
          ))}
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="si-reveal px-5 pb-14 sm:px-8 sm:pb-18">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-6 rounded-3xl bg-surface-soft px-6 py-9 text-center sm:px-10 lg:flex-row lg:text-left">
          <div>
            <span className="inline-flex rounded-full bg-white p-2.5 text-brand-primary shadow-2xs">
              <Briefcase size={18} />
            </span>
            <h2 className="mt-3 text-2xl font-bold text-text-main">
              Sẵn sàng cho buổi phỏng vấn tiếp theo?
            </h2>
            <p className="mt-1.5 text-sm text-text-muted">
              Bắt đầu luyện tập ngay hôm nay để từng bước tự tin hơn trước nhà tuyển dụng.
            </p>
          </div>
          <div className="flex flex-wrap justify-center gap-3">
            <Link
              href="/register"
              className="inline-flex items-center justify-center rounded-xl bg-brand-primary px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-hover"
            >
              Bắt đầu miễn phí
            </Link>
            <Link
              href="/login"
              className="inline-flex items-center justify-center rounded-xl border border-border-soft bg-white px-5 py-3 text-sm font-semibold text-text-main transition hover:bg-slate-50"
            >
              Đăng nhập
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border-soft bg-white">
        <div className="mx-auto flex max-w-7xl flex-col gap-5 px-5 py-8 sm:px-8 md:flex-row md:items-center md:justify-between">
          <div>
            <BrandLogo />
            <p className="mt-2.5 max-w-sm text-xs leading-5 text-text-muted">
              Luyện phỏng vấn IT thông minh cùng AI. Từng buổi luyện tập, một bước tiến mới.
            </p>
          </div>
          <div className="flex flex-wrap gap-x-6 gap-y-2 text-xs font-medium text-text-muted">
            <a href="#features" className="transition hover:text-brand-primary">
              Tính năng
            </a>
            <a href="#process" className="transition hover:text-brand-primary">
              Quy trình
            </a>
            <a href="#topics" className="transition hover:text-brand-primary">
              Chủ đề
            </a>
            <Link href="/login" className="transition hover:text-brand-primary">
              Đăng nhập
            </Link>
            <Link href="/register" className="transition hover:text-brand-primary">
              Tạo tài khoản
            </Link>
          </div>
          <p className="text-xs text-slate-400">© 2026 Smart Interview</p>
        </div>
      </footer>
    </main>
  );
}
