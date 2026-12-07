'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import {
  AlertTriangle,
  CalendarDays,
  ChevronLeft,
  ChevronRight,
  Clock,
  Eye,
  FileText,
  Filter,
  Loader2,
  Play,
  RefreshCw,
  Search,
} from 'lucide-react';
import {
  AppShell,
  Badge,
  Card,
  EmptyState,
  PageHeading,
  PrimaryButton,
  SecondaryButton,
} from '@/components/layout/AppShell';
import { ApiError, apiClient } from '@/lib/apiClient';
import type { PageResponse, SessionMode, SessionStatus } from '@/lib/types';

interface HistorySessionItem {
  sessionId: number;
  sessionMode: SessionMode;
  title?: string | null;
  positionName?: string | null;
  interviewTypeName?: string | null;
  level?: string | null;
  difficulty?: string | null;
  status: SessionStatus;
  totalQuestions?: number | null;
  totalQuestionsAnswered?: number | null;
  answeredQuestions?: number | null;
  totalScore?: number | null;
  mainQuestionAverageScore?: number | null;
  durationSeconds?: number | null;
  startedAt?: string | null;
  endedAt?: string | null;
  createdAt: string;
}

const PAGE_SIZE = 20;

function formatDuration(seconds?: number | null): string {
  if (seconds == null || Number.isNaN(seconds) || seconds <= 0) return '—';
  const total = Math.round(seconds);
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  if (mins >= 60) {
    const hrs = Math.floor(mins / 60);
    return `${hrs}h ${mins % 60}m`;
  }
  return `${mins}m ${String(secs).padStart(2, '0')}s`;
}

function formatDateParts(iso?: string | null): { date: string; time: string } {
  if (!iso) return { date: '—', time: '' };
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return { date: iso, time: '' };
  return {
    date: d.toLocaleDateString('vi-VN', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
    }),
    time: d.toLocaleTimeString('vi-VN', {
      hour: '2-digit',
      minute: '2-digit',
    }),
  };
}

function sessionModeLabel(mode: SessionMode): string {
  return mode === 'CUSTOM' ? 'Tự tạo' : 'Chuẩn';
}

function difficultyLabel(difficulty?: string | null): string | null {
  if (!difficulty) return null;
  const map: Record<string, string> = {
    EASY: 'Dễ',
    MEDIUM: 'Trung bình',
    HARD: 'Khó',
  };
  return map[difficulty.toUpperCase()] || difficulty;
}

function experienceLevelLabel(level?: string | null): string | null {
  if (!level) return null;
  const map: Record<string, string> = {
    INTERN: 'Thực tập sinh',
    FRESHER: 'Fresher',
    JUNIOR: 'Junior',
    MIDDLE: 'Middle',
    SENIOR: 'Senior',
  };
  return map[level.toUpperCase()] || level;
}

function statusMeta(status: SessionStatus): {
  label: string;
  tone: 'green' | 'amber' | 'red' | 'blue' | 'gray';
} {
  switch (status) {
    case 'COMPLETED':
      return { label: 'Hoàn thành', tone: 'green' };
    case 'PROCESSING':
      return { label: 'Đang chấm điểm', tone: 'blue' };
    case 'IN_PROGRESS':
      return { label: 'Đang thực hiện', tone: 'amber' };
    case 'PENDING':
      return { label: 'Chưa bắt đầu', tone: 'gray' };
    case 'FAILED':
      return { label: 'Lỗi xử lý', tone: 'red' };
    case 'ABANDONED':
      return { label: 'Đã hủy', tone: 'red' };
    default:
      return { label: status, tone: 'gray' };
  }
}

function getPrimaryLink(item: HistorySessionItem): { href: string; label: string } {
  if (item.status === 'COMPLETED') {
    return { href: `/report/${item.sessionId}`, label: 'Xem báo cáo' };
  }
  if (item.status === 'IN_PROGRESS' || item.status === 'PENDING') {
    return { href: `/interview/room?sessionId=${item.sessionId}`, label: 'Tiếp tục' };
  }
  if (item.status === 'PROCESSING') {
    return { href: `/report/processing?sessionId=${item.sessionId}`, label: 'Xem tiến trình' };
  }
  return { href: `/history/${item.sessionId}`, label: 'Chi tiết' };
}

export default function HistoryPage() {
  const [items, setItems] = useState<HistorySessionItem[]>([]);
  const [page, setPage] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [totalElements, setTotalElements] = useState(0);
  const [sessionMode, setSessionMode] = useState<'ALL' | SessionMode>('ALL');
  const [statusFilter, setStatusFilter] = useState<'ALL' | SessionStatus>('ALL');
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchHistory = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({
        page: String(page),
        size: String(PAGE_SIZE),
      });
      if (sessionMode !== 'ALL') {
        params.set('sessionMode', sessionMode);
      }
      const res = await apiClient.get<PageResponse<HistorySessionItem>>(
        `/history?${params.toString()}`
      );
      setItems(res?.items ?? []);
      setTotalPages(res?.totalPages ?? 0);
      setTotalElements(res?.totalElements ?? 0);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể tải lịch sử phỏng vấn. Vui lòng thử lại.'
      );
    } finally {
      setLoading(false);
    }
  }, [page, sessionMode]);

  useEffect(() => {
    void fetchHistory();
  }, [fetchHistory]);

  const filteredItems = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return items.filter((row) => {
      const matchesStatus = statusFilter === 'ALL' || row.status === statusFilter;
      if (!matchesStatus) return false;
      if (!q) return true;
      const haystack = [
        String(row.sessionId),
        row.title || '',
        row.positionName || '',
        row.interviewTypeName || '',
        row.level || '',
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(q);
    });
  }, [items, searchQuery, statusFilter]);

  const handleModeChange = (mode: 'ALL' | SessionMode) => {
    setSessionMode(mode);
    setPage(0);
  };

  const resetFilters = () => {
    setSearchQuery('');
    setSessionMode('ALL');
    setStatusFilter('ALL');
    setPage(0);
  };

  return (
    <AppShell
      active="/history"
      title="Lịch sử phỏng vấn"
      description="Tìm lại buổi luyện tập, tiếp tục phiên dở dang và mở báo cáo chi tiết."
      action={<PrimaryButton href="/interview/setup">Bắt đầu phỏng vấn</PrimaryButton>}
    >
      <PageHeading
        title="Lịch sử phỏng vấn"
        description="Danh sách các buổi phỏng vấn bạn đã thực hiện cùng trạng thái xử lý và điểm tổng."
      >
        <SecondaryButton onClick={() => void fetchHistory()} disabled={loading}>
          <RefreshCw size={15} className={loading ? 'animate-spin' : ''} /> Làm mới
        </SecondaryButton>
      </PageHeading>

      <Card className="mb-4 !p-4">
        <div className="grid gap-3 md:grid-cols-[1.6fr_1fr_1fr]">
          <label className="relative">
            <Search size={15} className="absolute left-3 top-3 text-[#8793AD]" />
            <input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Tìm theo vị trí, tiêu đề, mã buổi…"
              className="w-full rounded-xl border border-[#DFE6F5] py-2.5 pl-9 pr-3 text-xs outline-none focus:border-[#4557DB]"
            />
          </label>

          <select
            aria-label="Lọc theo chế độ phỏng vấn"
            value={sessionMode}
            onChange={(e) => handleModeChange(e.target.value as 'ALL' | SessionMode)}
            className="rounded-xl border border-[#DFE6F5] bg-white px-3 py-2.5 text-xs outline-none focus:border-[#4557DB]"
          >
            <option value="ALL">Tất cả chế độ</option>
            <option value="STANDARD">Phỏng vấn chuẩn</option>
            <option value="CUSTOM">Phỏng vấn tự tạo</option>
          </select>

          <select
            aria-label="Lọc theo trạng thái buổi"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as 'ALL' | SessionStatus)}
            className="rounded-xl border border-[#DFE6F5] bg-white px-3 py-2.5 text-xs outline-none focus:border-[#4557DB]"
          >
            <option value="ALL">Tất cả trạng thái</option>
            <option value="COMPLETED">Hoàn thành</option>
            <option value="PROCESSING">Đang chấm điểm</option>
            <option value="IN_PROGRESS">Đang thực hiện</option>
            <option value="PENDING">Chưa bắt đầu</option>
            <option value="FAILED">Lỗi xử lý</option>
            <option value="ABANDONED">Đã hủy</option>
          </select>
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-[#E9EDF7] pt-2.5">
          <span className="text-[11px] text-[#8793AD]">
            <Filter size={13} className="mr-1 inline" />
            Hiển thị {filteredItems.length} / {totalElements} buổi
          </span>
          {(searchQuery || sessionMode !== 'ALL' || statusFilter !== 'ALL') && (
            <button
              type="button"
              onClick={resetFilters}
              className="text-[11px] font-semibold text-[#4557DB] hover:underline"
            >
              Xóa bộ lọc
            </button>
          )}
        </div>
      </Card>

      <Card className="overflow-hidden !p-0">
        {loading ? (
          <div className="flex min-h-[260px] flex-col items-center justify-center p-8 text-center">
            <Loader2 size={26} className="animate-spin text-[#4557DB]" />
            <p className="mt-3 text-xs font-semibold text-[#657493]">
              Đang tải lịch sử phỏng vấn...
            </p>
          </div>
        ) : error ? (
          <EmptyState
            icon={AlertTriangle}
            title="Không thể tải dữ liệu"
            description={error}
            action={
              <PrimaryButton onClick={() => void fetchHistory()}>
                <RefreshCw size={15} /> Thử lại
              </PrimaryButton>
            }
          />
        ) : totalElements === 0 && sessionMode === 'ALL' ? (
          <EmptyState
            icon={CalendarDays}
            title="Chưa có buổi phỏng vấn nào"
            description="Buổi luyện tập đầu tiên sẽ xuất hiện tại đây sau khi bạn tạo hoặc hoàn thành phỏng vấn."
            action={<PrimaryButton href="/interview/setup">Bắt đầu phỏng vấn</PrimaryButton>}
          />
        ) : filteredItems.length === 0 ? (
          <EmptyState
            icon={Search}
            title="Không tìm thấy kết quả"
            description="Không có buổi phỏng vấn phù hợp với bộ lọc hiện tại."
            action={<SecondaryButton onClick={resetFilters}>Xóa bộ lọc</SecondaryButton>}
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[920px] text-left">
                <thead className="bg-[#FAFBFF] text-[10px] uppercase tracking-wider text-[#8793AD]">
                  <tr>
                    {[
                      'Ngày thực hiện',
                      'Buổi phỏng vấn',
                      'Chế độ & Loại',
                      'Câu hỏi',
                      'Thời lượng',
                      'Điểm',
                      'Trạng thái',
                      'Hành động',
                    ].map((header) => (
                      <th key={header} className="px-5 py-4 font-semibold">
                        {header}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EDF0F8]">
                  {filteredItems.map((row) => {
                    const { date, time } = formatDateParts(row.startedAt || row.createdAt);
                    const score =
                      row.mainQuestionAverageScore ?? row.totalScore ?? null;
                    const answered =
                      row.totalQuestionsAnswered ?? row.answeredQuestions ?? null;
                    const badge = statusMeta(row.status);
                    const primary = getPrimaryLink(row);

                    return (
                      <tr key={row.sessionId} className="hover:bg-[#FAFBFF]">
                        <td className="whitespace-nowrap px-5 py-4">
                          <p className="text-xs font-semibold text-[#18223F]">{date}</p>
                          <p className="mt-1 text-[10px] text-[#8793AD]">
                            {time ? `${time} · ` : ''}#{row.sessionId}
                          </p>
                        </td>
                        <td className="px-5 py-4">
                          <p className="text-xs font-semibold text-[#18223F]">
                            {row.title || row.positionName || `Phiên #${row.sessionId}`}
                          </p>
                          <p className="mt-1 text-[10px] text-[#8793AD]">
                            {[
                              row.positionName,
                              experienceLevelLabel(row.level),
                              difficultyLabel(row.difficulty),
                            ]
                              .filter(Boolean)
                              .join(' · ') || '—'}
                          </p>
                        </td>
                        <td className="px-5 py-4">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <Badge tone={row.sessionMode === 'CUSTOM' ? 'teal' : 'blue'}>
                              {sessionModeLabel(row.sessionMode)}
                            </Badge>
                            {row.interviewTypeName && (
                              <Badge tone="gray">{row.interviewTypeName}</Badge>
                            )}
                          </div>
                        </td>
                        <td className="px-5 py-4 text-xs text-[#657493]">
                          {answered != null && row.totalQuestions != null
                            ? `${answered}/${row.totalQuestions}`
                            : row.totalQuestions != null
                              ? `${row.totalQuestions} câu`
                              : '—'}
                        </td>
                        <td className="px-5 py-4 text-xs text-[#657493]">
                          {formatDuration(row.durationSeconds)}
                        </td>
                        <td className="px-5 py-4 text-sm font-bold text-[#18223F]">
                          {score != null ? `${Math.round(score)}/100` : '—'}
                        </td>
                        <td className="px-5 py-4">
                          <Badge tone={badge.tone}>{badge.label}</Badge>
                        </td>
                        <td className="px-5 py-4">
                          <div className="flex items-center gap-2">
                            <Link
                              href={primary.href}
                              className="inline-flex items-center gap-1.5 rounded-lg bg-[#EEF1FF] px-3 py-1.5 text-xs font-semibold text-[#4557DB] transition hover:bg-[#DFE5FF]"
                            >
                              {row.status === 'COMPLETED' ? (
                                <FileText size={13} />
                              ) : row.status === 'IN_PROGRESS' || row.status === 'PENDING' ? (
                                <Play size={13} />
                              ) : row.status === 'PROCESSING' ? (
                                <Clock size={13} />
                              ) : (
                                <Eye size={13} />
                              )}
                              {primary.label}
                            </Link>
                            {row.status === 'COMPLETED' && (
                              <Link
                                href={`/history/${row.sessionId}`}
                                title="Xem tóm tắt phiên"
                                className="rounded-lg p-1.5 text-[#657493] hover:bg-[#EEF1FF] hover:text-[#4557DB]"
                              >
                                <Eye size={15} />
                              </Link>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E9EDF7] px-5 py-4">
              <span className="text-[11px] text-[#8793AD]">
                Trang {page + 1} / {Math.max(1, totalPages)} · Tổng {totalElements} buổi
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setPage((p) => Math.max(0, p - 1))}
                  disabled={page === 0}
                  className="rounded-lg border border-[#DFE6F5] p-2 disabled:opacity-40"
                >
                  <ChevronLeft size={15} />
                </button>
                <span className="rounded-lg bg-[#EEF1FF] px-3 py-2 text-xs font-semibold text-[#4557DB]">
                  {page + 1}
                </span>
                <button
                  type="button"
                  onClick={() => setPage((p) => p + 1)}
                  disabled={page + 1 >= totalPages}
                  className="rounded-lg border border-[#DFE6F5] p-2 disabled:opacity-40"
                >
                  <ChevronRight size={15} />
                </button>
              </div>
            </div>
          </>
        )}
      </Card>
    </AppShell>
  );
}
