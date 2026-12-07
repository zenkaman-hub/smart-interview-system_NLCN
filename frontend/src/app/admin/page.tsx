'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  AlertTriangle,
  ArrowRight,
  Clock3,
  FileQuestion,
  Loader2,
  Plus,
  RefreshCw,
  ShieldCheck,
  Tags,
  Users,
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
import { apiClient, ApiError } from '@/lib/apiClient';
import type {
  PageResponse,
  PositionItem,
  QuestionItem,
  TopicItem,
  UserProfile,
} from '@/lib/types';

interface AdminSummary {
  totalQuestions: number;
  pendingReviewCount: number;
  totalUsers: number;
  positionsCount: number;
  topicsCount: number;
  pendingItems: QuestionItem[];
}

function formatDifficulty(difficulty?: string | null): string {
  switch (difficulty) {
    case 'EASY':
      return 'Dễ';
    case 'MEDIUM':
      return 'Trung bình';
    case 'HARD':
      return 'Khó';
    default:
      return difficulty || '—';
  }
}

export default function AdminDashboardPage() {
  const router = useRouter();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [summary, setSummary] = useState<AdminSummary>({
    totalQuestions: 0,
    pendingReviewCount: 0,
    totalUsers: 0,
    positionsCount: 0,
    topicsCount: 0,
    pendingItems: [],
  });

  const loadSummary = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [questionsPage, reviewPage, usersPage, positions, topics] = await Promise.all([
        apiClient.get<PageResponse<QuestionItem>>('/admin/questions?page=0&size=1'),
        apiClient.get<PageResponse<QuestionItem>>('/admin/review/queue?page=0&size=5'),
        apiClient.get<PageResponse<UserProfile>>('/admin/users?page=0&size=1'),
        apiClient.get<PositionItem[]>('/catalog/positions'),
        apiClient.get<TopicItem[]>('/catalog/topics'),
      ]);

      setSummary({
        totalQuestions: questionsPage?.totalElements ?? 0,
        pendingReviewCount: reviewPage?.totalElements ?? 0,
        totalUsers: usersPage?.totalElements ?? 0,
        positionsCount: Array.isArray(positions) ? positions.length : 0,
        topicsCount: Array.isArray(topics) ? topics.length : 0,
        pendingItems: Array.isArray(reviewPage?.items) ? reviewPage.items : [],
      });
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : 'Không thể tải dữ liệu tổng quan quản trị.'
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadSummary();
  }, [loadSummary]);

  const kpis = [
    {
      title: 'Tổng câu hỏi',
      value: summary.totalQuestions.toLocaleString('vi-VN'),
      sub: 'Ngân hàng câu hỏi',
      icon: FileQuestion,
      iconStyle: 'bg-[#EEF1FF] text-[#4557DB]',
    },
    {
      title: 'Chờ kiểm duyệt',
      value: summary.pendingReviewCount.toLocaleString('vi-VN'),
      sub: 'Đang chờ xử lý',
      icon: Clock3,
      iconStyle: 'bg-[#FFF5DE] text-[#B7791F]',
    },
    {
      title: 'Người dùng',
      value: summary.totalUsers.toLocaleString('vi-VN'),
      sub: 'Tài khoản hệ thống',
      icon: Users,
      iconStyle: 'bg-[#E8F7F7] text-[#228A96]',
    },
    {
      title: 'Danh mục IT',
      value: `${summary.positionsCount} vị trí · ${summary.topicsCount} chủ đề`,
      sub: 'Đang hoạt động',
      icon: Tags,
      iconStyle: 'bg-[#E7F7F1] text-[#168267]',
      compactValue: true,
    },
  ];

  return (
    <AppShell
      active="/admin"
      admin
      title="Tổng quan quản trị"
      action={
        <PrimaryButton href="/admin/questions/new">
          <Plus size={15} /> Thêm câu hỏi
        </PrimaryButton>
      }
    >
      <PageHeading
        title="Tổng quan quản trị"
        description="Theo dõi ngân hàng câu hỏi, danh mục IT và các tác vụ kiểm duyệt đang chờ xử lý."
      >
        <SecondaryButton onClick={() => void loadSummary()} disabled={loading}>
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Làm mới
        </SecondaryButton>
      </PageHeading>

      {error && (
        <div className="mb-5 flex items-center gap-2 rounded-xl border border-[#F3CDD2] bg-[#FFF0F1] px-4 py-3 text-xs text-[#C94C5C]">
          <AlertTriangle size={15} className="shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Card
              key={kpi.title}
              className="transition duration-200 hover:-translate-y-0.5 hover:border-[#C5D1F0] hover:shadow-[0_8px_22px_rgba(24,34,63,.06)]"
            >
              <div className="flex items-start justify-between">
                <p className="text-xs font-medium text-[#8793AD]">{kpi.title}</p>
                <span className={`grid h-9 w-9 place-items-center rounded-xl ${kpi.iconStyle}`}>
                  <Icon size={18} />
                </span>
              </div>
              <b
                className={`mt-3 block tracking-tight text-[#18223F] ${
                  kpi.compactValue ? 'text-xl leading-9' : 'text-3xl'
                }`}
              >
                {loading ? <Loader2 size={22} className="animate-spin text-[#4557DB]" /> : kpi.value}
              </b>
              <p className="mt-2 text-[11px] text-[#8793AD]">{kpi.sub}</p>
            </Card>
          );
        })}
      </div>

      <div className="mt-5">
        <Card className="!p-0 overflow-hidden">
          <div className="flex items-center justify-between border-b border-[#E9EDF7] p-5">
            <div>
              <h2 className="text-base font-bold text-[#18223F]">Câu hỏi chờ kiểm duyệt</h2>
              <p className="mt-1 text-xs text-[#8793AD]">
                Xem nội dung và thông tin phân loại trước khi phê duyệt vào ngân hàng câu hỏi.
              </p>
            </div>
            <button
              type="button"
              onClick={() => router.push('/admin/review')}
              className="shrink-0 text-xs font-semibold text-[#4557DB] hover:underline"
            >
              Xem tất cả <ArrowRight size={13} className="inline" />
            </button>
          </div>

          {loading ? (
            <div className="flex items-center justify-center gap-2 py-12 text-xs text-[#657493]">
              <Loader2 size={16} className="animate-spin text-[#4557DB]" />
              Đang tải hàng chờ kiểm duyệt...
            </div>
          ) : summary.pendingItems.length === 0 ? (
            <EmptyState
              icon={ShieldCheck}
              title="Không có câu hỏi chờ kiểm duyệt"
              description="Tất cả câu hỏi đóng góp hiện đã được xử lý."
            />
          ) : (
            <div className="divide-y divide-[#E9EDF7]">
              {summary.pendingItems.map((q) => (
                <div key={q.id} className="flex items-start gap-3 px-5 py-4">
                  <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#FFF5DE] text-[#9B6B0B]">
                    <Clock3 size={17} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="line-clamp-2 text-xs font-semibold leading-5">{q.questionText}</p>
                    <div className="mt-1.5 flex flex-wrap items-center gap-1.5 text-[10px] text-[#8793AD]">
                      <span>{q.questionCode || `#${q.id}`}</span>
                      <span>·</span>
                      <Badge tone="gray">{formatDifficulty(q.difficulty)}</Badge>
                      {q.contributorName && <span>· {q.contributorName}</span>}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => router.push('/admin/review')}
                    className="shrink-0 rounded-lg border border-[#DFE6F5] px-3 py-2 text-[11px] font-semibold text-[#18223F] transition hover:bg-[#F7F9FF]"
                  >
                    Kiểm duyệt
                  </button>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
