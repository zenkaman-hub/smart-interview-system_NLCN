import React from "react";
import { Mic, Sparkles } from "lucide-react";
import BrandLogo from "@/components/ui/BrandLogo";

const soundwaves = [
  { height: "h-5", color: "bg-brand-teal" },
  { height: "h-7", color: "bg-brand-primary" },
  { height: "h-10", color: "bg-brand-primary" },
  { height: "h-8", color: "bg-brand-teal" },
  { height: "h-12", color: "bg-brand-primary" },
  { height: "h-14", color: "bg-brand-primary" },
  { height: "h-11", color: "bg-brand-teal" },
  { height: "h-14", color: "bg-brand-primary" },
  { height: "h-12", color: "bg-brand-primary" },
  { height: "h-9", color: "bg-brand-teal" },
  { height: "h-7", color: "bg-brand-primary" },
  { height: "h-6", color: "bg-brand-primary" },
  { height: "h-4", color: "bg-brand-teal" },
];

export default function AuthHero() {
  return (
    <div className="hidden min-h-screen select-none flex-col justify-between overflow-x-hidden border-r border-border-soft/80 bg-gradient-to-br from-[#EEF2FF] via-[#F7FAFF] to-[#F0FAFB] px-8 py-7 lg:flex xl:px-14 xl:py-10">
      {/* Logo */}
      <div className="shrink-0">
        <BrandLogo />
      </div>

      {/* Main content */}
      <div className="mx-auto flex w-full max-w-[480px] flex-1 flex-col items-center justify-center gap-7 py-6 text-center">
        <div className="flex flex-col items-center text-center">
          <span className="mb-4 inline-flex items-center rounded-full bg-brand-teal/10 px-3 py-1 text-[11px] font-bold uppercase tracking-[0.12em] text-brand-teal">
            AI Coach cho hành trình IT
          </span>

          <h2 className="text-3xl font-extrabold leading-[1.15] tracking-tight text-text-main xl:text-[38px]">
            Luyện phỏng vấn IT
            <br />
            <span className="text-brand-teal">thông minh cùng AI</span>
          </h2>

          <p className="mx-auto mt-3.5 max-w-[420px] text-sm leading-6 text-text-muted xl:text-[15px]">
            Luyện tập phỏng vấn bằng giọng nói, nhận phản hồi tự động và theo dõi sự tiến bộ qua
            từng buổi luyện tập.
          </p>
        </div>

        {/* Microphone & soundwave graphic */}
        <div className="relative flex w-full items-center justify-center pb-10 pt-8">
          <div className="relative flex h-[220px] w-[220px] shrink-0 items-center justify-center rounded-full border border-brand-primary/15 bg-gradient-to-b from-white/75 via-white/30 to-transparent xl:h-[248px] xl:w-[248px]">
            {/* Mic badge */}
            <div className="absolute -top-6 left-1/2 z-20 flex h-16 w-16 -translate-x-1/2 items-center justify-center rounded-2xl border border-border-soft bg-white text-brand-primary shadow-[0_8px_24px_rgba(69,87,219,0.08)] xl:h-[72px] xl:w-[72px]">
              <Mic size={30} strokeWidth={1.6} />
            </div>

            {/* Soundwaves */}
            <div className="z-10 flex h-14 items-center justify-center gap-[5px]">
              {soundwaves.map((item, idx) => (
                <span
                  key={idx}
                  className={`w-[4px] rounded-full ${item.height} ${item.color}`}
                />
              ))}
            </div>

            {/* AI preview card */}
            <div className="absolute -bottom-8 left-1/2 z-20 w-[316px] max-w-[calc(100vw-48px)] -translate-x-1/2 space-y-2 rounded-2xl border border-border-soft bg-white p-4 text-left shadow-[0_12px_32px_rgba(39,57,105,0.08)] xl:w-[350px]">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-brand-primary">
                <Sparkles size={15} strokeWidth={2} />
                <span>Smart AI · Người đồng hành của bạn</span>
              </div>

              <p className="text-[13px] font-bold leading-snug text-text-main xl:text-sm">
                “Bạn sẽ thiết kế một REST API như thế nào?”
              </p>

              <div className="flex flex-wrap items-center gap-2 pt-0.5">
                <span className="rounded-full bg-brand-primary/10 px-2.5 py-0.5 text-[11px] font-semibold text-brand-primary">
                  Nội dung 82%
                </span>
                <span className="rounded-full bg-brand-teal/10 px-2.5 py-0.5 text-[11px] font-semibold text-brand-teal">
                  Giọng nói 81%
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <p className="shrink-0 text-center text-xs text-text-muted/80">
        © 2026 Smart Interview · Từng buổi luyện tập, một bước tiến mới.
      </p>
    </div>
  );
}
