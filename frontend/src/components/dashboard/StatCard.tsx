import type { LucideIcon } from "lucide-react";
export default function StatCard({ label, value, hint, icon: Icon, positive = false }: { label: string; value: string; hint: string; icon: LucideIcon; positive?: boolean }) {
  return <article className="rounded-2xl border border-border-soft bg-white p-4 sm:p-[18px]"><div className="flex items-start justify-between gap-2"><p className="text-xs text-text-muted sm:text-[13px]">{label}</p><Icon size={18} className="shrink-0 text-brand-primary"/></div><p className="mt-3 text-[27px] font-bold leading-none tracking-tight text-text-main">{value}</p><p className={`mt-3 text-[11px] ${positive ? "text-brand-teal" : "text-text-muted"}`}>{hint}</p></article>;
}
