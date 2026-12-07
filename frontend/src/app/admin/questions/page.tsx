'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Eye,
  FileQuestion,
  Loader2,
  Plus,
  RefreshCw,
  RotateCcw,
  Search,
  Trash2,
  X,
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
  ReviewStatus,
  TopicItem,
} from '@/lib/types';

function statusTone(status: ReviewStatus): 'green' | 'amber' | 'red' | 'gray' {
  switch (status) {
    case 'APPROVED':
      return 'green';
    case 'PENDING_REVIEW':
      return 'amber';
    case 'REJECTED':
      return 'red';
    default:
      return 'gray';
  }
}

function formatStatus(status: ReviewStatus | string): string {
  switch (status) {
    case 'APPROVED':
      return 'Đã duyệt';
    case 'PENDING_REVIEW':
      return 'Chờ duyệt';
    case 'DRAFT':
      return 'Bản nháp';
    case 'REJECTED':
      return 'Từ chối';
    default:
      return status || '—';
  }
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

function formatQuestionType(type?: string | null): string {
  switch (type) {
    case 'TECHNICAL':
      return 'Kỹ thuật';
    case 'BEHAVIORAL':
      return 'Hành vi';
    case 'EXPERIENCE':
      return 'Kinh nghiệm';
    case 'SCENARIO':
      return 'Tình huống';
    case 'PROBLEM_SOLVING':
      return 'Giải quyết vấn đề';
    case 'SYSTEM_DESIGN':
      return 'Thiết kế hệ thống';
    case 'DEEP_DIVE':
      return 'Chuyên sâu';
    case 'CODING':
      return 'Lập trình';
    default:
      return type || '—';
  }
}

function formatSourceType(source?: string | null): string {
  switch (source) {
    case 'SEED':
      return 'Dữ liệu mẫu';
    case 'ADMIN':
      return 'Quản trị viên';
    case 'USER_CONTRIBUTED':
      return 'Người dùng đóng góp';
    case 'AI_GENERATED':
      return 'AI tạo';
    default:
      return source || '—';
  }
}

function formatDate(iso?: string | null): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('vi-VN');
}

export default function QuestionBankPage() {
  const router = useRouter();

  const [rows, setRows] = useState<QuestionItem[]>([]);
  const [positions, setPositions] = useState<PositionItem[]>([]);
  const [topics, setTopics] = useState<TopicItem[]>([]);

  const [q, setQ] = useState('');
  const [status, setStatus] = useState('ALL');
  const [difficulty, setDifficulty] = useState('ALL');
  const [positionId, setPositionId] = useState('ALL');
  const [topicId, setTopicId] = useState('ALL');

  const [page, setPage] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [totalElements, setTotalElements] = useState(0);

  const [loading, setLoading] = useState(true);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadFilters() {
      try {
        const [posData, topicData] = await Promise.all([
          apiClient.get<PositionItem[]>('/catalog/positions'),
          apiClient.get<TopicItem[]>('/catalog/topics'),
        ]);
        setPositions(Array.isArray(posData) ? posData : []);
        setTopics(Array.isArray(topicData) ? topicData : []);
      } catch {
        // Ignore filter preload error; main list handles error banner
      }
    }
    void loadFilters();
  }, []);

  const loadQuestions = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = new URLSearchParams({ page: String(page), size: '20' });
      if (q.trim()) params.set('q', q.trim());
      if (status !== 'ALL') params.set('status', status);
      if (difficulty !== 'ALL') params.set('difficulty', difficulty);
      if (positionId !== 'ALL') params.set('positionId', positionId);
      if (topicId !== 'ALL') params.set('topicId', topicId);

      const res = await apiClient.get<PageResponse<QuestionItem>>(
        `/admin/questions?${params.toString()}`
      );
      setRows(Array.isArray(res?.items) ? res.items : []);
      setTotalElements(res?.totalElements ?? 0);
      setTotalPages(Math.max(1, res?.totalPages ?? 1));
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : 'Không thể tải danh sách ngân hàng câu hỏi.'
      );
    } finally {
      setLoading(false);
    }
  }, [page, q, status, difficulty, positionId, topicId]);

  useEffect(() => {
    void loadQuestions();
  }, [loadQuestions]);

  const handleDelete = async (item: QuestionItem) => {
    if (!window.confirm(`Bạn có chắc muốn xóa câu hỏi "${item.questionCode || `#${item.id}`}"?`)) {
      return;
    }
    setDeletingId(item.id);
    setError('');
    setNotice('');
    try {
      await apiClient.delete<void>(`/admin/questions/${item.id}`);
      setNotice(`Đã xóa câu hỏi ${item.questionCode || `#${item.id}`}.`);
      await loadQuestions();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể xóa câu hỏi.');
    } finally {
      setDeletingId(null);
    }
  };

  const hasActiveFilters =
    q.trim().length > 0 ||
    status !== 'ALL' ||
    difficulty !== 'ALL' ||
    positionId !== 'ALL' ||
    topicId !== 'ALL';

  const resetFilters = () => {
    setQ('');
    setStatus('ALL');
    setDifficulty('ALL');
    setPositionId('ALL');
    setTopicId('ALL');
    setPage(0);
  };

  const selectClass =
    'rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs text-[#18223F] outline-none transition focus:border-[#4557DB] focus:ring-2 focus:ring-[#4557DB]/15';

  return (
    <AppShell
      active="/admin/questions"
      admin
      title="Ngân hàng câu hỏi"
      action={
        <PrimaryButton href="/admin/questions/new">
          <Plus size={15} /> Thêm câu hỏi
        </PrimaryButton>
      }
    >
      <PageHeading
        title="Ngân hàng câu hỏi"
        description="Quản lý toàn bộ câu hỏi phỏng vấn. Chỉ câu hỏi đã duyệt mới được đồng bộ vào bộ chọn câu hỏi."
      >
        <SecondaryButton onClick={() => void loadQuestions()} disabled={loading}>
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Làm mới
        </SecondaryButton>
      </PageHeading>

      {error && (
        <div className="mb-4 flex items-center gap-2 rounded-xl border border-[#F3CDD2] bg-[#FFF0F1] px-4 py-3 text-xs text-[#C94C5C]">
          <AlertTriangle size={15} className="shrink-0" />
          <span className="flex-1">{error}</span>
          <button
            type="button"
            onClick={() => setError('')}
            className="rounded-lg p-1 transition hover:bg-[#FCE1E4]"
            aria-label="Đóng thông báo lỗi"
          >
            <X size={14} />
          </button>
        </div>
      )}

      {notice && (
        <div className="mb-4 flex items-center gap-2 rounded-xl border border-[#CBECE0] bg-[#E7F7F1] px-4 py-3 text-xs text-[#168267]">
          <CheckCircle2 size={15} className="shrink-0" />
          <span className="flex-1">{notice}</span>
          <button
            type="button"
            onClick={() => setNotice('')}
            className="rounded-lg p-1 transition hover:bg-[#D5F0E6]"
            aria-label="Đóng thông báo"
          >
            <X size={14} />
          </button>
        </div>
      )}

      <Card className="overflow-hidden !p-0">
        <div className="border-b border-[#E9EDF7] bg-[#FAFBFF] px-4 py-3.5">
          <div className="grid gap-2.5 md:grid-cols-2 xl:grid-cols-[1.6fr_1fr_1fr_1fr_1fr]">
            <label className="relative">
              <Search size={14} className="absolute left-3 top-2.5 text-[#8793AD]" />
              <input
                value={q}
                onChange={(e) => {
                  setQ(e.target.value);
                  setPage(0);
                }}
                placeholder="Tìm nội dung, mã câu hỏi…"
                className="w-full rounded-xl border border-[#DFE6F5] bg-white py-2 pl-9 pr-3 text-xs text-[#18223F] outline-none transition focus:border-[#4557DB] focus:ring-2 focus:ring-[#4557DB]/15"
              />
            </label>

            <select
              value={status}
              onChange={(e) => {
                setStatus(e.target.value);
                setPage(0);
              }}
              className={selectClass}
            >
              <option value="ALL">Tất cả trạng thái</option>
              <option value="APPROVED">Đã duyệt</option>
              <option value="PENDING_REVIEW">Chờ duyệt</option>
              <option value="DRAFT">Bản nháp</option>
              <option value="REJECTED">Từ chối</option>
            </select>

            <select
              value={difficulty}
              onChange={(e) => {
                setDifficulty(e.target.value);
                setPage(0);
              }}
              className={selectClass}
            >
              <option value="ALL">Tất cả độ khó</option>
              <option value="EASY">Dễ</option>
              <option value="MEDIUM">Trung bình</option>
              <option value="HARD">Khó</option>
            </select>

            <select
              value={positionId}
              onChange={(e) => {
                setPositionId(e.target.value);
                setPage(0);
              }}
              className={selectClass}
            >
              <option value="ALL">Tất cả vị trí</option>
              {positions.map((p) => (
                <option key={p.id} value={String(p.id)}>
                  {p.positionName}
                </option>
              ))}
            </select>

            <select
              value={topicId}
              onChange={(e) => {
                setTopicId(e.target.value);
                setPage(0);
              }}
              className={selectClass}
            >
              <option value="ALL">Tất cả chủ đề</option>
              {topics.map((t) => (
                <option key={t.id} value={String(t.id)}>
                  {t.topicName}
                </option>
              ))}
            </select>
          </div>

          {hasActiveFilters && (
            <div className="mt-2.5 flex items-center justify-between text-[11px] text-[#657493]">
              <span>
                Đang lọc · <b className="text-[#18223F]">{totalElements.toLocaleString('vi-VN')}</b>{' '}
                kết quả
              </span>
              <button
                type="button"
                onClick={resetFilters}
                className="inline-flex items-center gap-1 font-semibold text-[#4557DB] hover:underline"
              >
                <RotateCcw size={12} /> Đặt lại bộ lọc
              </button>
            </div>
          )}
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-2 py-14 text-xs text-[#657493]">
            <Loader2 size={18} className="animate-spin text-[#4557DB]" />
            Đang tải ngân hàng câu hỏi...
          </div>
        ) : rows.length === 0 ? (
          <EmptyState
            icon={FileQuestion}
            title="Không có câu hỏi phù hợp"
            description="Thử thay đổi từ khóa, bộ lọc hoặc thêm câu hỏi mới vào ngân hàng."
            action={
              hasActiveFilters ? (
                <SecondaryButton onClick={resetFilters}>Đặt lại bộ lọc</SecondaryButton>
              ) : (
                <PrimaryButton href="/admin/questions/new">
                  <Plus size={14} /> Thêm câu hỏi
                </PrimaryButton>
              )
            }
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[980px] text-left">
                <thead className="border-b border-[#E9EDF7] bg-[#FAFBFF] text-[10px] uppercase tracking-wider text-[#8793AD]">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Câu hỏi</th>
                    <th className="px-4 py-3 font-semibold">Vị trí / Chủ đề</th>
                    <th className="px-4 py-3 font-semibold">Loại</th>
                    <th className="px-4 py-3 font-semibold">Độ khó</th>
                    <th className="px-4 py-3 font-semibold">Trạng thái</th>
                    <th className="px-4 py-3 font-semibold">Nguồn</th>
                    <th className="px-4 py-3 font-semibold">Ngày tạo</th>
                    <th className="px-4 py-3 text-right font-semibold">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EDF0F8]">
                  {rows.map((row) => (
                    <tr key={row.id} className="transition hover:bg-[#FAFBFF]">
                      <td className="max-w-[340px] px-4 py-3">
                        <span className="font-mono text-[10px] font-semibold text-[#8793AD]">
                          {row.questionCode || `#${row.id}`}
                        </span>
                        <p className="mt-0.5 line-clamp-2 text-xs font-semibold leading-5 text-[#18223F]">
                          {row.questionText}
                        </p>
                      </td>
                      <td className="max-w-[200px] px-4 py-3">
                        <p className="truncate text-[11px] font-semibold text-[#18223F]">
                          {row.positionNames?.join(', ') ||
                            `${row.positionIds?.length || 0} vị trí`}
                        </p>
                        <p className="mt-0.5 truncate text-[10px] text-[#8793AD]">
                          {row.topicNames?.join(', ') || `${row.topicIds?.length || 0} chủ đề`}
                        </p>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-xs text-[#273452]">
                        {formatQuestionType(row.questionType)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3">
                        <Badge
                          tone={
                            row.difficulty === 'HARD'
                              ? 'red'
                              : row.difficulty === 'MEDIUM'
                                ? 'amber'
                                : 'teal'
                          }
                        >
                          {formatDifficulty(row.difficulty)}
                        </Badge>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3">
                        <Badge tone={statusTone(row.status)}>{formatStatus(row.status)}</Badge>
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-xs text-[#657493]">
                        {formatSourceType(row.sourceType)}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-[11px] text-[#8793AD]">
                        {formatDate(row.createdAt)}
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-1">
                          <button
                            type="button"
                            title="Xem / chỉnh sửa"
                            aria-label="Xem / chỉnh sửa"
                            onClick={() => router.push(`/admin/questions/new?id=${row.id}`)}
                            className="rounded-lg p-1.5 text-[#657493] transition hover:bg-[#EEF1FF] hover:text-[#4557DB]"
                          >
                            <Eye size={15} />
                          </button>
                          <button
                            type="button"
                            title="Xóa câu hỏi"
                            aria-label="Xóa câu hỏi"
                            disabled={deletingId === row.id}
                            onClick={() => void handleDelete(row)}
                            className="rounded-lg p-1.5 text-[#657493] transition hover:bg-[#FFF0F1] hover:text-[#C94C5C] disabled:opacity-40"
                          >
                            {deletingId === row.id ? (
                              <Loader2 size={15} className="animate-spin" />
                            ) : (
                              <Trash2 size={15} />
                            )}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex items-center justify-between border-t border-[#E9EDF7] bg-[#FAFBFF] px-4 py-3">
              <span className="text-[11px] text-[#657493]">
                Trang <b className="text-[#18223F]">{page + 1}</b> / {totalPages} · Tổng{' '}
                <b className="text-[#18223F]">{totalElements.toLocaleString('vi-VN')}</b> câu hỏi
              </span>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  disabled={page === 0}
                  onClick={() => setPage((p) => Math.max(0, p - 1))}
                  className="rounded-lg border border-[#DFE6F5] bg-white p-1.5 text-[#18223F] transition hover:bg-[#F3F5FB] disabled:opacity-40"
                  aria-label="Trang trước"
                >
                  <ChevronLeft size={15} />
                </button>
                <span className="rounded-lg bg-[#EEF1FF] px-3 py-1.5 text-xs font-semibold text-[#4557DB]">
                  {page + 1}
                </span>
                <button
                  type="button"
                  disabled={page + 1 >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                  className="rounded-lg border border-[#DFE6F5] bg-white p-1.5 text-[#18223F] transition hover:bg-[#F3F5FB] disabled:opacity-40"
                  aria-label="Trang sau"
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
