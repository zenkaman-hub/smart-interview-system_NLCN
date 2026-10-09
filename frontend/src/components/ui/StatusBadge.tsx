import type { ReactNode } from "react";

export type StatusTone = "success" | "info" | "warning" | "teal";
export default function StatusBadge({ children, tone = "info" }: { children: ReactNode; tone?: StatusTone }) {
  const tones: Record<StatusTone, string> = { success: "bg-emerald-50 text-emerald-700", info: "bg-[#EEF1FF] text-brand-primary", warning: "bg-rose-50 text-rose-600", teal: "bg-[#EAF7F6] text-brand-teal" };
  return <span className={`inline-flex w-fit items-center rounded-full px-2.5 py-1 text-[10px] font-semibold ${tones[tone]}`}>{children}</span>;
}
