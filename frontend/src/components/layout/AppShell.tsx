'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import {
  Activity,
  ArrowLeftRight,
  Bell,
  BookOpen,
  BriefcaseBusiness,
  ChartNoAxesCombined,
  ChevronRight,
  CircleHelp,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  Mic,
  Search,
  Settings,
  ShieldCheck,
  Tags,
  Users,
  type LucideIcon,
} from 'lucide-react';
import type { ReactNode } from 'react';
import { Button } from '@/components/ui/Button';
import { useAuth } from '@/lib/auth-context';

type NavItem = {
  href: string;
  label: string;
  icon: LucideIcon;
  divider?: boolean;
};

const userNav: NavItem[] = [
  { href: '/dashboard', label: 'Tổng quan', icon: LayoutDashboard },
  { href: '/interview/setup', label: 'Phỏng vấn', icon: Mic },
  { href: '/questions', label: 'Kho câu hỏi', icon: Search },
  { href: '/cv', label: 'CV của tôi', icon: FileText },
  { href: '/questions/contribute', label: 'Đóng góp câu hỏi', icon: BookOpen },
  { href: '/history', label: 'Lịch sử', icon: History },
  { href: '/progress', label: 'Tiến bộ', icon: ChartNoAxesCombined },
  { href: '/support', label: 'Hỗ trợ', icon: CircleHelp, divider: true },
  { href: '/settings', label: 'Cài đặt', icon: Settings },
];

const adminNav: NavItem[] = [
  { href: '/admin', label: 'Tổng quan', icon: LayoutDashboard },
  { href: '/admin/catalog?tab=fields', label: 'Lĩnh vực IT', icon: Tags },
  { href: '/admin/catalog?tab=positions', label: 'Vị trí', icon: BriefcaseBusiness },
  { href: '/admin/catalog?tab=topics', label: 'Chủ đề', icon: BookOpen },
  { href: '/admin/catalog?tab=distribution', label: 'Phân bố chủ đề', icon: Activity },
  { href: '/admin/questions', label: 'Ngân hàng câu hỏi', icon: BookOpen },
  { href: '/admin/review', label: 'Kiểm duyệt câu hỏi', icon: ShieldCheck },
  { href: '/admin/users', label: 'Người dùng', icon: Users },
];

function getInitials(fullName?: string | null): string {
  if (!fullName || !fullName.trim()) return 'SI';
  const parts = fullName.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function AppShell({
  children,
  active,
  admin = false,
  title,
  action,
}: {
  children: ReactNode;
  active: string;
  admin?: boolean;
  title?: string;
  description?: string;
  action?: ReactNode;
}) {
  const router = useRouter();
  const { user, isAdmin, logout } = useAuth();
  const nav = admin ? adminNav : userNav;

  const displayName = user?.fullName || 'Khách';
  const initials = getInitials(user?.fullName);
  const roleLabel =
    user?.role === 'ADMIN'
      ? 'Quản trị viên'
      : user?.targetLevel
        ? `Ứng viên · ${user.targetLevel}`
        : user
          ? 'Ứng viên'
          : 'Chưa đăng nhập';

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  return (
    <div className="si-workspace-bg min-h-screen text-[#18223F]">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-[236px] flex-col border-r border-[#DFE6F5] bg-white px-4 py-5 lg:flex">
        <Link
          href={admin ? '/admin' : '/dashboard'}
          className="mb-8 flex items-center gap-3 px-2"
        >
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-[#4557DB] text-white shadow-sm">
            <Mic size={21} />
          </span>
          <span>
            <span className="block text-[15px] font-extrabold tracking-tight">
              Smart Interview
            </span>
            {admin && (
              <span className="text-[10px] font-semibold uppercase tracking-[.14em] text-[#657493]">
                Quản trị
              </span>
            )}
          </span>
        </Link>

        <div className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[.16em] text-[#9AA6BD]">
          {admin ? 'Quản trị hệ thống' : 'Không gian của bạn'}
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto pr-1">
          {nav.map((item) => {
            const Icon = item.icon;
            const selected =
              active === item.href ||
              (item.href !== '/dashboard' &&
                item.href !== '/admin' &&
                item.href !== '/questions' &&
                active.startsWith(item.href));
            return (
              <div
                key={item.href}
                className={item.divider ? 'mt-4 border-t border-[#E7ECF7] pt-4' : ''}
              >
                <Link
                  href={item.href}
                  className={`group flex items-center gap-3 rounded-xl px-3 py-3 text-[13px] font-medium transition ${
                    selected
                      ? 'bg-[#EEF1FF] text-[#4557DB]'
                      : 'text-[#657493] hover:bg-[#F7F8FC] hover:text-[#18223F]'
                  }`}
                >
                  <Icon size={18} strokeWidth={selected ? 2.4 : 1.9} />
                  {item.label}
                  {selected && (
                    <span className="ml-auto h-5 w-[3px] rounded-full bg-[#4557DB]" />
                  )}
                </Link>
              </div>
            );
          })}
        </nav>
      </aside>

      <div className="lg:pl-[236px]">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-[#E6EBF6] bg-[#F7F9FF]/90 px-5 backdrop-blur-xl md:px-8 xl:px-12">
          <div className="flex min-w-0 items-center gap-1.5 text-xs text-[#8793AD]">
            <span className="shrink-0 font-medium">
              {admin ? 'Quản trị' : 'Ứng viên'}
            </span>
            {title && (
              <>
                <ChevronRight size={14} className="shrink-0 text-[#B0BACF]" />
                <span className="truncate font-semibold text-[#18223F]">{title}</span>
              </>
            )}
          </div>

          <div className="flex items-center gap-2.5">
            {action}
            {isAdmin && (
              <Link
                href={admin ? '/dashboard' : '/admin'}
                className="hidden items-center gap-1.5 rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs font-semibold text-[#4557DB] transition hover:bg-[#F4F6FF] md:inline-flex"
              >
                <ArrowLeftRight size={14} />
                {admin ? 'Ứng viên' : 'Quản trị'}
              </Link>
            )}
            <button
              type="button"
              className="grid h-9 w-9 place-items-center rounded-xl border border-[#DFE6F5] bg-white text-[#657493] transition hover:bg-[#F9FAFF]"
              aria-label="Thông báo"
            >
              <Bell size={17} />
            </button>
            <Link
              href="/settings"
              title="Cài đặt tài khoản"
              className="hidden items-center gap-2 rounded-xl px-2 py-1 transition hover:bg-white sm:flex"
            >
              <div className="grid h-8 w-8 place-items-center rounded-full bg-[#EEF1FF] text-xs font-bold text-[#4557DB]">
                {initials}
              </div>
              <div className="leading-tight">
                <p className="max-w-[140px] truncate text-xs font-bold text-[#18223F]">
                  {displayName}
                </p>
                <p className="text-[10px] text-[#8491AA]">{roleLabel}</p>
              </div>
            </Link>
            <button
              type="button"
              onClick={handleLogout}
              title="Đăng xuất"
              aria-label="Đăng xuất"
              className="grid h-9 w-9 place-items-center rounded-xl border border-[#DFE6F5] bg-white text-[#657493] transition hover:border-[#F3CDD2] hover:bg-[#FFF0F1] hover:text-[#C94C5C]"
            >
              <LogOut size={16} />
            </button>
          </div>
        </header>

        <main className="mx-auto max-w-[1600px] p-5 md:p-8 xl:px-12 xl:py-9">
          <div key={active} className="si-page-enter">
            {children}
          </div>
          <footer className="mt-10 flex flex-wrap items-center justify-between gap-3 border-t border-[#E5EAF5] py-5 text-[11px] text-[#8995AC]">
            <span>© 2026 Smart Interview · Luyện tập tự tin, tiến bộ mỗi ngày.</span>
            <span className="flex gap-4">
              <Link href="/support" className="hover:text-[#4557DB]">
                Trung tâm hỗ trợ
              </Link>
              <Link href="/settings" className="hover:text-[#4557DB]">
                Cài đặt tài khoản
              </Link>
            </span>
          </footer>
        </main>
      </div>
    </div>
  );
}

export function PageHeading({
  title,
  description,
  children,
}: {
  eyebrow?: string;
  title: string;
  description?: string;
  children?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col justify-between gap-4 md:flex-row md:items-end">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-[#18223F] md:text-[26px]">
          {title}
        </h1>
        {description && (
          <p className="mt-1.5 max-w-3xl text-sm leading-6 text-[#657493]">{description}</p>
        )}
      </div>
      {children && <div className="flex flex-wrap items-center gap-2">{children}</div>}
    </div>
  );
}

export function Card({
  children,
  className = '',
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-2xl border border-[#DFE6F5] bg-white p-5 shadow-[0_2px_12px_rgba(24,34,63,.035)] transition-[border-color,box-shadow] duration-200 md:p-6 ${className}`}
    >
      {children}
    </section>
  );
}

export function PrimaryButton({
  children,
  onClick,
  href,
  disabled = false,
  type = 'button',
  className = '',
}: {
  children: ReactNode;
  onClick?: () => void;
  href?: string;
  disabled?: boolean;
  type?: 'button' | 'submit';
  className?: string;
}) {
  const cls = `!w-auto min-h-10 rounded-xl px-4 py-2.5 text-sm shadow-sm active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-45 ${className}`;
  return href ? (
    <Link
      href={href}
      aria-disabled={disabled}
      className={`inline-flex items-center justify-center gap-2 rounded-xl bg-[#4557DB] px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition active:scale-[0.98] hover:bg-[#3848BE] ${
        disabled ? 'pointer-events-none opacity-45' : ''
      } ${className}`}
    >
      {children}
    </Link>
  ) : (
    <Button
      variant="primary"
      type={type}
      onClick={onClick}
      disabled={disabled}
      className={cls}
    >
      {children}
    </Button>
  );
}

export function SecondaryButton({
  children,
  onClick,
  href,
  disabled = false,
  className = '',
}: {
  children: ReactNode;
  onClick?: () => void;
  href?: string;
  disabled?: boolean;
  className?: string;
}) {
  const cls = `!w-auto min-h-10 rounded-xl border-[#DFE6F5] px-4 py-2.5 text-sm font-semibold text-[#273452] hover:border-[#B9C5F0] hover:bg-[#FAFBFF] active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-45 ${className}`;
  return href ? (
    <Link
      href={href}
      aria-disabled={disabled}
      className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-xl border border-[#DFE6F5] bg-white px-4 py-2.5 text-sm font-semibold text-[#273452] transition active:scale-[0.98] hover:border-[#B9C5F0] hover:bg-[#FAFBFF] ${
        disabled ? 'pointer-events-none opacity-45' : ''
      } ${className}`}
    >
      {children}
    </Link>
  ) : (
    <Button
      variant="outline"
      type="button"
      onClick={onClick}
      disabled={disabled}
      className={cls}
    >
      {children}
    </Button>
  );
}

export function Badge({
  children,
  tone = 'blue',
}: {
  children: ReactNode;
  tone?: 'blue' | 'green' | 'amber' | 'red' | 'gray' | 'teal';
}) {
  const tones = {
    blue: 'bg-[#EEF1FF] text-[#4557DB]',
    green: 'bg-[#E7F7F1] text-[#168267]',
    amber: 'bg-[#FFF5DE] text-[#9B6B0B]',
    red: 'bg-[#FFF0F1] text-[#C94C5C]',
    gray: 'bg-[#F0F3F8] text-[#66738D]',
    teal: 'bg-[#E8F7F7] text-[#228A96]',
  };
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-1 text-[10px] font-semibold ${tones[tone]}`}
    >
      {children}
    </span>
  );
}

export function EmptyState({
  icon: Icon = Activity,
  title,
  description,
  action,
}: {
  icon?: LucideIcon;
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex min-h-[230px] flex-col items-center justify-center px-5 py-10 text-center">
      <span className="mb-4 grid h-12 w-12 place-items-center rounded-2xl bg-[#F0F3FF] text-[#4557DB]">
        <Icon size={22} />
      </span>
      <h3 className="text-sm font-bold">{title}</h3>
      <p className="mt-2 max-w-md text-xs leading-5 text-[#7B88A3]">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
