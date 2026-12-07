'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  BookOpen,
  CircleHelp,
  FileText,
  History,
  LayoutDashboard,
  Mic,
  Search,
  Settings,
  TrendingUp,
} from 'lucide-react';

const navItems = [
  { label: 'Tổng quan', href: '/dashboard', icon: LayoutDashboard },
  { label: 'Phỏng vấn', href: '/interview/setup', icon: Mic },
  { label: 'Kho câu hỏi', href: '/questions', icon: Search },
  { label: 'CV của tôi', href: '/cv', icon: FileText },
  { label: 'Đóng góp câu hỏi', href: '/questions/contribute', icon: BookOpen },
  { label: 'Lịch sử', href: '/history', icon: History },
  { label: 'Tiến bộ', href: '/progress', icon: TrendingUp },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="flex w-full shrink-0 flex-col border-b border-[#DFE6F5] bg-white px-4 py-4 md:sticky md:top-0 md:h-screen md:w-[236px] md:border-b-0 md:border-r md:px-4 md:py-5">
      <Link href="/dashboard" className="mb-6 flex items-center gap-3 px-2 md:mb-8">
        <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-[#4557DB] text-white shadow-sm">
          <Mic size={21} />
        </span>
        <span className="block text-[15px] font-extrabold tracking-tight text-[#18223F]">
          Smart Interview
        </span>
      </Link>

      <div className="mb-3 hidden px-3 text-[10px] font-bold uppercase tracking-[.16em] text-[#9AA6BD] md:block">
        Không gian của bạn
      </div>

      <nav className="flex gap-1 overflow-x-auto md:flex-col md:gap-1">
        {navItems.map(({ label, href, icon: Icon }) => {
          const active =
            pathname === href ||
            (href !== '/dashboard' && href !== '/questions' && pathname.startsWith(href));
          return (
            <Link
              key={href}
              href={href}
              className={`relative flex min-w-fit items-center gap-3 rounded-xl px-3 py-3 text-[13px] font-medium transition ${
                active
                  ? 'bg-[#EEF1FF] text-brand-primary'
                  : 'text-text-muted hover:bg-slate-50 hover:text-text-main'
              }`}
            >
              <Icon size={18} strokeWidth={active ? 2.4 : 1.9} />
              <span>{label}</span>
              {active && (
                <span className="absolute right-3 top-1/2 hidden h-5 w-[3px] -translate-y-1/2 rounded-full bg-brand-primary md:block" />
              )}
            </Link>
          );
        })}
      </nav>

      <div className="my-4 hidden border-t border-border-soft md:block" />

      <nav className="hidden gap-1 md:flex md:flex-col">
        <Link
          href="/support"
          className="flex items-center gap-3 rounded-xl px-3 py-3 text-[13px] font-medium text-text-muted transition hover:bg-slate-50 hover:text-text-main"
        >
          <CircleHelp size={18} strokeWidth={1.9} />
          Hỗ trợ
        </Link>
        <Link
          href="/settings"
          className="flex items-center gap-3 rounded-xl px-3 py-3 text-[13px] font-medium text-text-muted transition hover:bg-slate-50 hover:text-text-main"
        >
          <Settings size={18} strokeWidth={1.9} />
          Cài đặt
        </Link>
      </nav>
    </aside>
  );
}
