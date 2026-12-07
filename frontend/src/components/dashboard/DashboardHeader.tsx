'use client';

import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { ArrowLeftRight, Bell, LogOut } from 'lucide-react';
import { useAuth } from '@/lib/auth-context';

function getInitials(fullName?: string | null): string {
  if (!fullName || !fullName.trim()) return 'SI';
  const parts = fullName.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export default function DashboardHeader() {
  const router = useRouter();
  const { user, isAdmin, logout } = useAuth();
  const displayName = user?.fullName || 'Ứng viên';
  const initials = getInitials(user?.fullName);
  const subtitle =
    user?.role === 'ADMIN'
      ? 'Quản trị viên'
      : user?.targetLevel
        ? `Ứng viên · ${user.targetLevel}`
        : 'Ứng viên';

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  return (
    <header className="mb-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-text-main sm:text-[26px]">
          Xin chào, {displayName}
        </h1>
        <p className="mt-1 text-sm text-text-muted">
          Sẵn sàng cho buổi luyện phỏng vấn tiếp theo?
        </p>
      </div>
      <div className="flex items-center gap-2.5">
        {isAdmin && (
          <Link
            href="/admin"
            className="inline-flex items-center gap-1.5 rounded-xl border border-border-soft bg-white px-3 py-2 text-xs font-semibold text-brand-primary transition hover:bg-[#F4F6FF]"
          >
            <ArrowLeftRight size={14} />
            Quản trị
          </Link>
        )}
        <button
          type="button"
          aria-label="Thông báo"
          className="flex h-9 w-9 items-center justify-center rounded-xl border border-border-soft bg-white text-text-muted transition hover:bg-[#F9FAFF]"
        >
          <Bell size={17} />
        </button>
        <Link
          href="/settings"
          title="Cài đặt tài khoản"
          className="flex items-center gap-2 rounded-xl px-2 py-1 text-left transition hover:bg-white"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#EEF1FF] text-xs font-bold text-brand-primary">
            {initials}
          </span>
          <span className="hidden leading-tight sm:block">
            <span className="block max-w-[140px] truncate text-xs font-bold text-text-main">
              {displayName}
            </span>
            <span className="block text-[10px] text-text-muted">{subtitle}</span>
          </span>
        </Link>
        <button
          type="button"
          onClick={handleLogout}
          title="Đăng xuất"
          aria-label="Đăng xuất"
          className="flex h-9 w-9 items-center justify-center rounded-xl border border-border-soft bg-white text-text-muted transition hover:border-rose-200 hover:bg-rose-50 hover:text-rose-600"
        >
          <LogOut size={16} />
        </button>
      </div>
    </header>
  );
}
