"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LayoutDashboard, Mic, FileText, History, TrendingUp, CircleHelp, Settings, ChevronDown } from "lucide-react";
import BrandLogo from "@/components/ui/BrandLogo";

const navItems = [
  { label: "Tổng quan", href: "/dashboard", icon: LayoutDashboard },
  { label: "Phỏng vấn", href: "/interview", icon: Mic },
  { label: "CV của tôi", href: "/cv", icon: FileText },
  { label: "Lịch sử", href: "/history", icon: History },
  { label: "Tiến bộ", href: "/progress", icon: TrendingUp },
];
export default function Sidebar() {
  const pathname = usePathname();
  return <aside className="flex w-full shrink-0 flex-col border-b border-border-soft bg-white px-4 py-4 md:sticky md:top-0 md:h-screen md:w-[252px] md:border-b-0 md:border-r md:px-[18px] md:py-8">
    <div className="mb-7 flex items-center justify-between md:mb-8"><BrandLogo /><span className="rounded-md bg-surface-bg px-2 py-1 text-[10px] text-text-muted md:hidden">MENU</span></div>
    <nav className="flex gap-1 overflow-x-auto md:flex-col md:gap-1.5">
      {navItems.map(({ label, href, icon: Icon }) => {
        const active = pathname === href;
        return <Link key={href} href={href} className={`relative flex min-w-fit items-center gap-3 rounded-xl px-3.5 py-3 text-sm font-medium transition ${active ? "bg-[#EEF1FF] text-brand-primary" : "text-text-muted hover:bg-slate-50 hover:text-text-main"}`}>
          <Icon size={19} strokeWidth={active ? 2.4 : 2} /><span>{label}</span>{active && <span className="absolute right-3 top-1/2 hidden h-5 w-1 -translate-y-1/2 rounded-full bg-brand-primary md:block" />}
        </Link>;
      })}
    </nav>
    <div className="my-5 hidden border-t border-border-soft md:block" />
    <nav className="hidden gap-1.5 md:flex md:flex-col">
      <Link href="/support" className="flex items-center gap-3 rounded-xl px-3.5 py-3 text-sm text-text-muted hover:bg-slate-50"><CircleHelp size={19}/>Hỗ trợ</Link>
      <Link href="/settings" className="flex items-center gap-3 rounded-xl px-3.5 py-3 text-sm text-text-muted hover:bg-slate-50"><Settings size={19}/>Cài đặt</Link>
    </nav>
    <div className="mt-auto hidden border-t border-border-soft pt-5 md:block">
      <button className="flex w-full items-center gap-3 rounded-xl p-2 text-left hover:bg-slate-50">
        <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#EEF1FF] text-xs font-bold text-brand-primary">NA</span>
        <span className="min-w-0 flex-1"><span className="block truncate text-xs font-semibold">Nguyễn Văn A</span><span className="block text-[11px] text-text-muted">Backend Developer</span></span><ChevronDown size={15} className="text-text-muted"/>
      </button>
    </div>
  </aside>;
}
