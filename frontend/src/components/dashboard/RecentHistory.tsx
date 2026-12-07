import Link from 'next/link';
import { ArrowRight, History } from 'lucide-react';
import type { SessionStatus } from '@/lib/types';

export interface DashboardRecentSession {
  sessionId: number;
  title?: string | null;
  positionName?: string | null;
  level?: string | null;
  status: SessionStatus;
  score?: number | null;
  createdAt: string;
}

function formatDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  });
}

const LEVEL_LABELS: Record<string, string> = {
  INTERN: 'Intern',
  FRESHER: 'Fresher',
  JUNIOR: 'Junior',
  MIDDLE: 'Middle',
  SENIOR: 'Senior',
};

function formatLevel(level?: string | null): string | null {
  if (!level) return null;
  return LEVEL_LABELS[level.toUpperCase()] ?? level;
}

function statusPill(status: SessionStatus): { label: string; className: string } {
  switch (status) {
    case 'COMPLETED':
      return { label: 'Hoàn thành', className: 'bg-[#E7F7F1] text-[#168267]' };
    case 'PROCESSING':
      return { label: 'Đang chấm điểm', className: 'bg-[#EEF1FF] text-[#4557DB]' };
    case 'IN_PROGRESS':
      return { label: 'Đang thực hiện', className: 'bg-[#FFF5DE] text-[#9B6B0B]' };
    case 'PENDING':
      return { label: 'Chưa bắt đầu', className: 'bg-[#F0F3F8] text-[#66738D]' };
    case 'FAILED':
      return { label: 'Lỗi xử lý', className: 'bg-[#FFF0F1] text-[#C94C5C]' };
    default:
      return { label: 'Đã hủy', className: 'bg-[#FFF0F1] text-[#C94C5C]' };
  }
}

function sessionHref(session: DashboardRecentSession): string {
  if (session.status === 'COMPLETED') return `/report/${session.sessionId}`;
  if (session.status === 'PROCESSING') {
    return `/report/processing?sessionId=${session.sessionId}`;
  }
  if (session.status === 'IN_PROGRESS' || session.status === 'PENDING') {
    return `/interview/room?sessionId=${session.sessionId}`;
  }
  return `/history/${session.sessionId}`;
}

export default function RecentHistory({
  empty = false,
  sessions = [],
}: {
  empty?: boolean;
  sessions?: DashboardRecentSession[];
}) {
  const showEmpty = empty || sessions.length === 0;

  return (
    <section className="rounded-2xl border border-[#DFE6F5] bg-white p-5 shadow-[0_2px_10px_rgba(35,55,105,.02)]">
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-base font-bold text-[#18223F]">Lịch sử gần đây</h2>
        <Link
          href="/history"
          className="inline-flex items-center gap-1 text-xs font-semibold text-[#4557DB] hover:underline"
        >
          Xem tất cả <ArrowRight size={14} />
        </Link>
      </div>

      {showEmpty ? (
        <div className="flex min-h-[120px] flex-col items-center justify-center text-center">
          <span className="mb-2.5 grid h-10 w-10 place-items-center rounded-xl bg-[#F0F3FF] text-[#4557DB]">
            <History size={20} />
          </span>
          <p className="text-sm font-bold text-[#18223F]">Chưa có buổi phỏng vấn nào</p>
          <p className="mt-1 text-xs text-[#657493]">
            Buổi luyện tập đầu tiên của bạn sẽ xuất hiện tại đây.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[500px] text-left text-sm">
            <thead>
              <tr className="border-b border-[#DFE6F5] text-xs text-[#8793AD]">
                <th className="pb-2.5 font-semibold">Buổi luyện tập</th>
                <th className="pb-2.5 font-semibold">Ngày</th>
                <th className="pb-2.5 font-semibold">Điểm</th>
                <th className="pb-2.5 font-semibold">Trạng thái</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((session, idx) => {
                const pill = statusPill(session.status);
                const label =
                  session.title ||
                  [session.positionName, formatLevel(session.level)].filter(Boolean).join(' · ') ||
                  `Buổi #${session.sessionId}`;

                return (
                  <tr
                    key={session.sessionId}
                    className={`transition hover:bg-[#F7F9FF]/70 ${
                      idx < sessions.length - 1 ? 'border-b border-[#EEF2FA]' : ''
                    }`}
                  >
                    <td className="py-3 font-semibold text-[#18223F]">
                      <Link
                        href={sessionHref(session)}
                        className="hover:text-[#4557DB] hover:underline"
                      >
                        {label}
                      </Link>
                    </td>
                    <td className="py-3 text-xs text-[#657493]">{formatDate(session.createdAt)}</td>
                    <td className="py-3 font-bold text-[#18223F]">
                      {session.score != null ? `${Math.round(session.score)}/100` : '—'}
                    </td>
                    <td className="py-3">
                      <span
                        className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${pill.className}`}
                      >
                        {pill.label}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
