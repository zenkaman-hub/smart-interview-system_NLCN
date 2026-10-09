import React from "react";
import { Mic, Sparkles } from "lucide-react";

export default function AuthHero() {
  const soundwaves = [
  { height: "h-6", color: "bg-[#228A96]" },
  { height: "h-8", color: "bg-[#4557DB]" },
  { height: "h-11", color: "bg-[#4557DB]" },
  { height: "h-9", color: "bg-[#228A96]" },
  { height: "h-14", color: "bg-[#4557DB]" },
  { height: "h-16", color: "bg-[#4557DB]" },
  { height: "h-12", color: "bg-[#228A96]" },
  { height: "h-15", color: "bg-[#4557DB]" },
  { height: "h-13", color: "bg-[#4557DB]" },
  { height: "h-10", color: "bg-[#228A96]" },
  { height: "h-8", color: "bg-[#4557DB]" },
  { height: "h-7", color: "bg-[#4557DB]" },
  { height: "h-5", color: "bg-[#228A96]" }
  ];

  return (
    <div className="hidden lg:flex min-h-screen h-full flex-col justify-between
      px-8 py-8 xl:px-[72px] xl:py-[52px]
      bg-gradient-to-br from-[#EEF2FF] via-[#F7FAFF] to-[#F4FAFC]
      border-r border-slate-100 overflow-x-hidden overflow-y-auto select-none">

      {/* Logo */}
      <div className="flex items-center gap-2.5 shrink-0">
        <div className="w-9 h-9 bg-[#4557DB] rounded-xl
          flex items-center justify-center text-white shadow-sm">
          <Mic size={21} strokeWidth={2} />
        </div>

        <span className="font-bold text-[21px] text-[#18223F] tracking-tight">
          Smart Interview
        </span>
      </div>

      {/* Nội dung chính */}
      <div className="w-full max-w-[720px] mx-auto flex-1 flex flex-col justify-center py-8 gap-7 text-left">
        {/* Tiêu đề và mô tả */}
        <div>
          <span className="inline-flex items-center text-[11px] font-semibold
            tracking-wide text-[#228A96] bg-[#228A96]/10
            px-2.5 py-1 rounded-full mb-5">
            AI COACH CHO HÀNH TRÌNH IT
          </span>

          <h1 className="text-[34px] xl:text-[44px] font-extrabold
            text-[#18223F] leading-[1.13] tracking-[-1.1px]">
            Luyện phỏng vấn{" "}
            <span className="text-[#228A96]">thông</span>
            <br />
            <span className="text-[#228A96]">minh cùng AI</span>
          </h1>

          <p className="text-[#5D6B89] text-[15px] xl:text-base
            mt-6 leading-[1.55] max-w-[500px]">
            Luyện tập phỏng vấn IT bằng giọng nói, nhận phản hồi tự động và
            theo dõi sự tiến bộ của bạn qua từng buổi luyện tập.
          </p>
        </div>

        {/* Đồ họa micro và sóng âm */}
        <div className="relative pt-10 pb-7 flex justify-center">
          <div className="relative w-[260px] h-[260px] xl:w-[290px] xl:h-[290px]
            shrink-0 rounded-full border border-[#4557DB]/15
            bg-gradient-to-b from-white/60 via-white/20 to-transparent
            flex items-center justify-center">

            {/* Hộp micro */}
            <div className="absolute -top-7 xl:-top-7 left-1/2
              -translate-x-1/2 w-[72px] h-[72px] xl:w-[94px] xl:h-[94px]
              rounded-[22px] bg-white shadow-[0_8px_24px_rgba(69,87,219,0.06)]
              border border-[#E0E6F5] flex items-center justify-center
              text-[#4557DB] z-20">
              <Mic size={34} strokeWidth={1.5} />
            </div>

            {/* Sóng âm */}
            <div className="flex items-center justify-center gap-[5px]
              h-16 pt-1 z-10">
              {soundwaves.map((item, idx) => (
                <span
                  key={idx}
                  className={`w-[4px] rounded-full ${item.height} ${item.color}`}
                />
              ))}
            </div>

            {/* Thẻ AI */}
            <div className="absolute -bottom-8 left-1/2 -translate-x-1/2
              w-[330px] xl:w-[380px] max-w-[calc(100vw-48px)]
              bg-white rounded-2xl p-4 xl:p-[17px]
              shadow-[0_12px_32px_rgba(39,57,105,0.07)]
              border border-[#E1E7F5] space-y-2 z-20 text-left">

              <div className="flex items-center gap-1.5
                text-[12px] font-semibold text-[#4557DB]">
                <Sparkles size={16} strokeWidth={2} />
                <span>Smart AI · Người đồng hành của bạn</span>
              </div>

              <p className="text-[13px] xl:text-sm font-bold
                text-[#18223F] leading-relaxed">
                “Bạn sẽ thiết kế một REST API như thế nào?”
              </p>

              <div className="flex items-center gap-2 pt-0.5 flex-wrap">
                <span className="text-[11px] font-semibold
                  bg-[#4557DB]/10 text-[#4557DB]
                  px-2.5 py-1 rounded-full">
                  Nội dung 82%
                </span>

                <span className="text-[11px] font-semibold
                  bg-[#228A96]/10 text-[#228A96]
                  px-2.5 py-1 rounded-full">
                  Giọng nói 81%
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <p className="text-[12px] text-[#7A89A7] text-left shrink-0">
        © 2026 Smart Interview · Từng buổi luyện tập, một bước tiến mới.
      </p>
    </div>
  );
}