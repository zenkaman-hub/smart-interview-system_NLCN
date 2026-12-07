'use client';

import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  CircleAlert,
  FileQuestion,
  Loader2,
  MessageSquare,
  RefreshCw,
  Search,
  ShieldCheck,
  X,
  XCircle,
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
import type { PageResponse, QuestionItem } from '@/lib/types';

const CHECKLIST_ITEMS = [
  'Câu hỏi rõ nghĩa và không mơ hồ',
  'Phù hợp với vị trí & chủ đề đã gắn',
  'Độ khó & cấp độ nhận thức phù hợp',
  'Không trùng lặp hoặc gần trùng trong ngân hàng câu hỏi',
  'Không có nội dung nhạy cảm / không phù hợp',
] as const;

interface SimilarQuestionView {
  id: string;
  similarity: number;
  similarityLevel: string;
  questionText: string;
  reviewStatus: string;
}

interface DuplicateCheckView {
  hasDuplicateWarning: boolean;
  highestSimilarity: number;
  similarQuestions: SimilarQuestionView[];
}

function formatStatus(status?: string | null): string {
  switch (status) {
    case 'APPROVED':
      return 'Đã duyệt';
    case 'PENDING_REVIEW':
    case 'PENDING':
      return 'Chờ duyệt';
    case 'DRAFT':
      return 'Bản nháp';
    case 'REJECTED':
      return 'Từ chối';
    case 'CHANGES_REQUESTED':
      return 'Yêu cầu chỉnh sửa';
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

function formatCognitiveLevel(level?: string | null): string {
  switch (level) {
    case 'REMEMBER':
      return 'Ghi nhớ';
    case 'UNDERSTAND':
      return 'Hiểu biết';
    case 'APPLY':
      return 'Vận dụng';
    case 'ANALYZE':
      return 'Phân tích';
    case 'EVALUATE':
      return 'Đánh giá';
    case 'CREATE':
      return 'Sáng tạo';
    default:
      return level || '—';
  }
}

function formatExperienceLevel(level: string): string {
  switch (level) {
    case 'INTERN':
      return 'Thực tập sinh';
    case 'FRESHER':
      return 'Fresher';
    case 'JUNIOR':
      return 'Junior';
    case 'MIDDLE':
      return 'Middle';
    case 'SENIOR':
      return 'Senior';
    default:
      return level;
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

function formatSimilarityLevel(level?: string | null): string {
  switch (level?.toUpperCase()) {
    case 'HIGH':
    case 'EXACT':
    case 'DUPLICATE':
      return 'Trùng lặp cao';
    case 'MEDIUM':
    case 'MODERATE':
    case 'SIMILAR':
      return 'Tương đồng vừa';
    case 'LOW':
      return 'Tương đồng thấp';
    default:
      return level || 'Tương đồng';
  }
}

function formatDecisionLabel(decision: 'APPROVED' | 'CHANGES_REQUESTED' | 'REJECTED'): string {
  switch (decision) {
    case 'APPROVED':
      return 'Phê duyệt';
    case 'CHANGES_REQUESTED':
      return 'Yêu cầu chỉnh sửa';
    case 'REJECTED':
      return 'Từ chối';
  }
}

const METADATA_KEY_LABELS: Record<string, string> = {
  question_type: 'Loại câu hỏi',
  questionType: 'Loại câu hỏi',
  difficulty: 'Độ khó',
  applicable_levels: 'Cấp độ áp dụng',
  applicableLevels: 'Cấp độ áp dụng',
  cognitive_level: 'Cấp độ nhận thức',
  cognitiveLevel: 'Cấp độ nhận thức',
  intent: 'Mục đích đánh giá',
  core_concepts: 'Khái niệm cốt lõi',
  coreConcepts: 'Khái niệm cốt lõi',
  expected_keywords: 'Từ khóa kỳ vọng',
  expectedKeywords: 'Từ khóa kỳ vọng',
  rubric_criteria: 'Tiêu chí chấm điểm',
  rubricCriteria: 'Tiêu chí chấm điểm',
  answer_outline: 'Dàn ý trả lời mẫu',
  answerOutline: 'Dàn ý trả lời mẫu',
  follow_up_questions: 'Câu hỏi đào sâu',
  followUpQuestions: 'Câu hỏi đào sâu',
};

function formatMetadataValue(key: string, value: unknown): string {
  if (value === null || value === undefined) return '—';
  if (Array.isArray(value)) {
    if (value.length === 0) return '—';
    if (key === 'applicable_levels' || key === 'applicableLevels') {
      return value.map((v) => formatExperienceLevel(String(v))).join(', ');
    }
    return value.map((v) => String(v)).join(', ');
  }
  if (typeof value === 'object') {
    return JSON.stringify(value);
  }
  const str = String(value).trim();
  if (!str) return '—';
  if (key === 'question_type' || key === 'questionType') return formatQuestionType(str);
  if (key === 'difficulty') return formatDifficulty(str);
  if (key === 'cognitive_level' || key === 'cognitiveLevel') return formatCognitiveLevel(str);
  return str;
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function normalizeDuplicateResponse(raw: unknown): DuplicateCheckView {
  const rec = asRecord(raw) || {};
  const listRaw = Array.isArray(rec.similar_questions)
    ? rec.similar_questions
    : Array.isArray(rec.similarQuestions)
      ? rec.similarQuestions
      : [];

  const similarQuestions: SimilarQuestionView[] = listRaw
    .map((item) => {
      const r = asRecord(item);
      if (!r) return null;
      return {
        id: String(r.id ?? ''),
        similarity: Number(r.similarity ?? 0),
        similarityLevel: String(r.similarity_level ?? r.similarityLevel ?? ''),
        questionText: String(r.question_text ?? r.questionText ?? ''),
        reviewStatus: String(r.review_status ?? r.reviewStatus ?? 'APPROVED'),
      };
    })
    .filter((x): x is SimilarQuestionView => x !== null);

  return {
    hasDuplicateWarning: Boolean(rec.has_duplicate_warning ?? rec.hasDuplicateWarning ?? false),
    highestSimilarity: Number(rec.highest_similarity ?? rec.highestSimilarity ?? 0),
    similarQuestions,
  };
}

function renderMetadataPreview(meta?: Record<string, unknown> | null) {
  if (!meta || Object.keys(meta).length === 0) {
    return <p className="text-xs text-[#8793AD]">Không có dữ liệu.</p>;
  }
  return (
    <div className="space-y-2 text-xs">
      {Object.entries(meta).map(([key, value]) => {
        const label = METADATA_KEY_LABELS[key] || key;
        const display = formatMetadataValue(key, value);
        return (
          <div key={key} className="rounded-lg border border-[#E9EDF7] bg-white px-3 py-2">
            <span className="text-[10px] font-semibold uppercase tracking-wide text-[#8793AD]">
              {label}
            </span>
            <p className="mt-0.5 leading-5 text-[#18223F]">{display}</p>
          </div>
        );
      })}
    </div>
  );
}

export default function QuestionReviewPage() {
  const [queue, setQueue] = useState<QuestionItem[]>([]);
  const [index, setIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  // Fixed 5-item boolean checklist matching CHECKLIST_ITEMS.length === 5
  const [checks, setChecks] = useState<boolean[]>([false, false, false, false, false]);
  const [note, setNote] = useState('');

  const [checkingDup, setCheckingDup] = useState(false);
  const [dupResult, setDupResult] = useState<DuplicateCheckView | null>(null);

  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const loadQueue = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await apiClient.get<PageResponse<QuestionItem>>(
        '/admin/review/queue?page=0&size=20'
      );
      const items = Array.isArray(res?.items) ? res.items : [];
      setQueue(items);
      setIndex(0);
      setChecks([false, false, false, false, false]);
      setNote('');
      setDupResult(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể tải hàng chờ kiểm duyệt.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadQueue();
  }, [loadQueue]);

  const current = queue[index] ?? null;
  const checkedCount = checks.filter(Boolean).length;

  const selectItem = (nextIndex: number) => {
    setIndex(nextIndex);
    setChecks([false, false, false, false, false]);
    setNote('');
    setDupResult(null);
    setError('');
  };

  const handleCheckDuplicates = async () => {
    if (!current) return;
    setCheckingDup(true);
    setError('');
    try {
      const res = await apiClient.post<unknown>('/questions/check-duplicates', {
        questionText: current.questionText,
        topK: 5,
      });
      setDupResult(normalizeDuplicateResponse(res));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể kiểm tra trùng lặp lúc này.');
    } finally {
      setCheckingDup(false);
    }
  };

  const handleDecision = async (decision: 'APPROVED' | 'CHANGES_REQUESTED' | 'REJECTED') => {
    if (!current) return;
    setError('');
    setNotice('');

    if (decision === 'APPROVED' && !checks.every(Boolean)) {
      setError('Vui lòng hoàn tất đủ 5 tiêu chí kiểm tra chất lượng trước khi phê duyệt.');
      return;
    }
    if ((decision === 'REJECTED' || decision === 'CHANGES_REQUESTED') && !note.trim()) {
      setError('Vui lòng nhập ghi chú kiểm duyệt khi từ chối hoặc yêu cầu chỉnh sửa.');
      return;
    }

    setSubmitting(true);
    try {
      await apiClient.post<void>(`/admin/review/${current.id}/decision`, {
        decision,
        notes: note.trim(),
      });
      const nextQueue = queue.filter((q) => q.id !== current.id);
      setQueue(nextQueue);
      setIndex((prev) => Math.min(prev, Math.max(0, nextQueue.length - 1)));
      setChecks([false, false, false, false, false]);
      setNote('');
      setDupResult(null);
      setNotice(
        `Đã xử lý câu hỏi ${current.questionCode || `#${current.id}`} (${formatDecisionLabel(decision)}).`
      );
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : 'Không thể gửi quyết định kiểm duyệt.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell active="/admin/review" admin title="Kiểm duyệt câu hỏi">
      <PageHeading
        title="Kiểm duyệt câu hỏi"
        description="Đối chiếu thông tin phân loại và kiểm tra trùng lặp trước khi phê duyệt. Người đóng góp không thể tự phê duyệt câu hỏi của chính mình."
      >
        <Badge tone="amber">{queue.length} chờ duyệt</Badge>
        <SecondaryButton onClick={() => void loadQueue()} disabled={loading}>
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

      {loading ? (
        <Card>
          <div className="flex items-center justify-center gap-2 py-14 text-xs text-[#657493]">
            <Loader2 size={18} className="animate-spin text-[#4557DB]" />
            Đang tải hàng chờ kiểm duyệt...
          </div>
        </Card>
      ) : !current ? (
        <Card>
          <EmptyState
            icon={ShieldCheck}
            title="Không còn câu hỏi chờ duyệt"
            description="Toàn bộ câu hỏi đóng góp trong hàng chờ đã được xử lý."
            action={
              <SecondaryButton onClick={() => void loadQueue()}>Kiểm tra lại</SecondaryButton>
            }
          />
        </Card>
      ) : (
        <div className="grid items-start gap-5 xl:grid-cols-[minmax(280px,.72fr)_minmax(0,1.65fr)]">
          {/* Left Queue Panel */}
          <Card className="!p-0 h-fit overflow-hidden xl:sticky xl:top-20">
            <div className="flex items-center justify-between border-b border-[#E9EDF7] bg-[#FAFBFF] px-4 py-3.5">
              <div>
                <h3 className="text-sm font-bold text-[#18223F]">Hàng chờ kiểm duyệt</h3>
                <p className="mt-0.5 text-[11px] text-[#8793AD]">{queue.length} câu đang chờ</p>
              </div>
              <Badge tone="amber">Chờ duyệt</Badge>
            </div>

            <div className="max-h-[560px] divide-y divide-[#E9EDF7] overflow-y-auto">
              {queue.map((item, i) => {
                const selected = index === i;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => selectItem(i)}
                    className={`w-full border-l-2 px-4 py-3.5 text-left transition ${
                      selected
                        ? 'border-l-[#4557DB] bg-[#EEF1FF]/70'
                        : 'border-l-transparent hover:bg-[#FAFBFF]'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-[10px] font-semibold text-[#8793AD]">
                        {item.questionCode || `#${item.id}`}
                      </span>
                      {selected && <span className="h-2 w-2 rounded-full bg-[#4557DB]" />}
                    </div>
                    <p className="mt-1.5 line-clamp-2 text-xs font-semibold leading-5 text-[#18223F]">
                      {item.questionText}
                    </p>
                    <div className="mt-2 flex flex-wrap gap-1.5">
                      <Badge tone="blue">{formatQuestionType(item.questionType)}</Badge>
                      <Badge tone="gray">{formatDifficulty(item.difficulty)}</Badge>
                    </div>
                    <p className="mt-1.5 text-[10px] text-[#8793AD]">
                      {item.contributorName || formatSourceType(item.sourceType)}
                    </p>
                  </button>
                );
              })}
            </div>

            <div className="flex items-center justify-between border-t border-[#E9EDF7] bg-[#FAFBFF] px-3 py-2.5">
              <button
                type="button"
                onClick={() => selectItem(Math.max(0, index - 1))}
                disabled={index === 0}
                className="rounded-lg border border-[#DFE6F5] bg-white p-1.5 text-[#18223F] transition hover:bg-[#F3F5FB] disabled:opacity-40"
                aria-label="Câu trước"
              >
                <ChevronLeft size={15} />
              </button>
              <span className="text-[11px] font-medium text-[#657493]">
                {index + 1} / {queue.length}
              </span>
              <button
                type="button"
                onClick={() => selectItem(Math.min(queue.length - 1, index + 1))}
                disabled={index >= queue.length - 1}
                className="rounded-lg border border-[#DFE6F5] bg-white p-1.5 text-[#18223F] transition hover:bg-[#F3F5FB] disabled:opacity-40"
                aria-label="Câu tiếp theo"
              >
                <ChevronRight size={15} />
              </button>
            </div>
          </Card>

          {/* Right Detail & Decision Panel */}
          <div className="space-y-5">
            <Card>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge tone="amber">{formatStatus(current.status)}</Badge>
                    <span className="font-mono text-[11px] font-semibold text-[#8793AD]">
                      {current.questionCode || `#${current.id}`}
                    </span>
                  </div>
                  <h3 className="mt-2.5 text-base font-bold text-[#18223F]">
                    Chi tiết câu hỏi đóng góp
                  </h3>
                  <p className="mt-1 text-xs text-[#657493]">
                    Nguồn: {current.contributorName || formatSourceType(current.sourceType)} · Ngày
                    gửi:{' '}
                    {current.createdAt
                      ? new Date(current.createdAt).toLocaleDateString('vi-VN')
                      : '—'}
                  </p>
                </div>
                <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#EEF1FF] text-[#4557DB]">
                  <FileQuestion size={18} />
                </span>
              </div>

              <div className="mt-4 rounded-xl border border-[#DFE6F5] bg-[#FAFBFF] p-4">
                <p className="text-[10px] font-semibold uppercase tracking-wider text-[#8793AD]">
                  Nội dung câu hỏi
                </p>
                <p className="mt-1.5 text-sm font-semibold leading-6 text-[#18223F]">
                  {current.questionText}
                </p>
              </div>

              <div className="mt-3.5 grid gap-3 sm:grid-cols-3">
                <div className="rounded-xl border border-[#E9EDF7] bg-[#F7F9FF] px-3.5 py-2.5">
                  <p className="text-[10px] font-medium text-[#8793AD]">Vị trí</p>
                  <p className="mt-0.5 text-xs font-semibold text-[#18223F]">
                    {current.positionNames?.join(', ') ||
                      `${current.positionIds?.length || 0} vị trí`}
                  </p>
                </div>
                <div className="rounded-xl border border-[#E9EDF7] bg-[#F7F9FF] px-3.5 py-2.5">
                  <p className="text-[10px] font-medium text-[#8793AD]">Chủ đề</p>
                  <p className="mt-0.5 text-xs font-semibold text-[#18223F]">
                    {current.topicNames?.join(', ') || `${current.topicIds?.length || 0} chủ đề`}
                  </p>
                </div>
                <div className="rounded-xl border border-[#E9EDF7] bg-[#F7F9FF] px-3.5 py-2.5">
                  <p className="text-[10px] font-medium text-[#8793AD]">Loại · Độ khó</p>
                  <p className="mt-0.5 text-xs font-semibold text-[#18223F]">
                    {formatQuestionType(current.questionType)} ·{' '}
                    {formatDifficulty(current.difficulty)}
                  </p>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-3">
                <SecondaryButton
                  onClick={() => void handleCheckDuplicates()}
                  disabled={checkingDup}
                  className="!min-h-9 !px-3.5 !py-2 !text-xs"
                >
                  {checkingDup ? (
                    <Loader2 size={14} className="animate-spin" />
                  ) : (
                    <Search size={14} />
                  )}
                  Kiểm tra trùng lặp bằng AI
                </SecondaryButton>
              </div>

              {dupResult && (
                <div
                  className={`mt-3.5 rounded-xl border p-3.5 text-xs ${
                    dupResult.hasDuplicateWarning
                      ? 'border-[#F1C98A] bg-[#FFFBEE] text-[#8A6415]'
                      : 'border-[#CBECE0] bg-[#F4FCF8] text-[#168267]'
                  }`}
                >
                  <b className="block">
                    {dupResult.hasDuplicateWarning
                      ? `Phát hiện cảnh báo trùng lặp (cao nhất ${(dupResult.highestSimilarity * 100).toFixed(1)}%)`
                      : 'Không phát hiện câu hỏi trùng lặp cao trong ngân hàng câu hỏi.'}
                  </b>
                  {dupResult.similarQuestions.length > 0 && (
                    <div className="mt-2.5 space-y-2">
                      {dupResult.similarQuestions.map((sim) => (
                        <div
                          key={sim.id}
                          className="rounded-lg border border-[#E6EBF7] bg-white p-2.5 text-[#2C3A5A]"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono font-semibold text-[#4557DB]">{sim.id}</span>
                            <Badge tone={sim.similarity >= 0.85 ? 'red' : 'amber'}>
                              {(sim.similarity * 100).toFixed(1)}% ·{' '}
                              {formatSimilarityLevel(sim.similarityLevel)}
                            </Badge>
                          </div>
                          <p className="mt-1 leading-5">{sim.questionText}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </Card>

            {/* Suggested vs Confirmed Metadata comparison */}
            <Card>
              <h3 className="text-sm font-bold text-[#18223F]">Đối chiếu thông tin phân loại</h3>
              <p className="mt-1 text-xs text-[#657493]">
                So sánh gợi ý gốc của AI với thông tin người đóng góp đã xác nhận.
              </p>

              <div className="mt-4 grid gap-4 lg:grid-cols-2">
                <div className="rounded-xl border border-[#E9EDF7] bg-[#F8FAFF] p-3.5">
                  <div className="mb-3 flex items-center justify-between">
                    <b className="text-xs text-[#18223F]">Gợi ý từ AI</b>
                    <Badge tone="gray">Gốc AI</Badge>
                  </div>
                  {renderMetadataPreview(current.suggestedMetadata)}
                </div>

                <div className="rounded-xl border border-[#D4EFE5] bg-[#F4FCF8] p-3.5">
                  <div className="mb-3 flex items-center justify-between">
                    <b className="text-xs text-[#18223F]">Người đóng góp xác nhận</b>
                    <Badge tone="green">Bản gửi duyệt</Badge>
                  </div>
                  {renderMetadataPreview(
                    current.confirmedMetadata || {
                      questionType: current.questionType,
                      difficulty: current.difficulty,
                      applicableLevels: current.applicableLevels,
                      cognitiveLevel: current.cognitiveLevel,
                      intent: current.intent,
                      coreConcepts: current.coreConcepts,
                      expectedKeywords: current.expectedKeywords,
                      rubricCriteria: current.rubricCriteria,
                      answerOutline: current.answerOutline,
                      followUpQuestions: current.followUpQuestions,
                    }
                  )}
                </div>
              </div>
            </Card>

            {/* Quality Checklist & Decision */}
            <Card>
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h3 className="text-sm font-bold text-[#18223F]">
                    Danh sách kiểm tra chất lượng
                  </h3>
                  <p className="mt-1 text-xs text-[#657493]">
                    Xác nhận đủ 5 tiêu chí trước khi phê duyệt vào ngân hàng câu hỏi.
                  </p>
                </div>
                <Badge tone={checkedCount === CHECKLIST_ITEMS.length ? 'green' : 'amber'}>
                  {checkedCount}/{CHECKLIST_ITEMS.length} tiêu chí
                </Badge>
              </div>

              <div className="mt-4 space-y-2">
                {CHECKLIST_ITEMS.map((label, i) => (
                  <label
                    key={label}
                    className={`flex cursor-pointer items-center gap-3 rounded-xl border px-3.5 py-2.5 text-xs transition ${
                      checks[i]
                        ? 'border-[#CBECE0] bg-[#F4FCF8] text-[#18223F]'
                        : 'border-[#E9EDF7] bg-white text-[#273452] hover:bg-[#FAFBFF]'
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={checks[i]}
                      onChange={(e) =>
                        setChecks((prev) =>
                          prev.map((val, j) => (j === i ? e.target.checked : val))
                        )
                      }
                      className="h-4 w-4 accent-[#4557DB]"
                    />
                    <span className="font-medium">{label}</span>
                  </label>
                ))}
              </div>

              <label className="mt-4 block text-xs font-semibold text-[#18223F]">
                Ghi chú kiểm duyệt
                <textarea
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  rows={3}
                  placeholder="Bắt buộc nếu từ chối hoặc yêu cầu chỉnh sửa…"
                  className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] p-3 text-xs font-normal text-[#18223F] outline-none transition focus:border-[#4557DB] focus:ring-2 focus:ring-[#4557DB]/15"
                />
              </label>

              <div className="mt-4 flex flex-wrap gap-2">
                <PrimaryButton
                  onClick={() => void handleDecision('APPROVED')}
                  disabled={submitting || !checks.every(Boolean)}
                >
                  {submitting ? (
                    <Loader2 size={15} className="animate-spin" />
                  ) : (
                    <CheckCircle2 size={15} />
                  )}
                  Phê duyệt
                </PrimaryButton>

                <SecondaryButton
                  onClick={() => void handleDecision('CHANGES_REQUESTED')}
                  disabled={submitting}
                >
                  <MessageSquare size={15} /> Yêu cầu chỉnh sửa
                </SecondaryButton>

                <button
                  type="button"
                  disabled={submitting}
                  onClick={() => void handleDecision('REJECTED')}
                  className="inline-flex min-h-10 items-center gap-2 rounded-xl border border-[#F1D6D9] bg-white px-4 py-2.5 text-sm font-semibold text-[#C94C5C] transition hover:bg-[#FFF5F6] disabled:opacity-45"
                >
                  <XCircle size={15} /> Từ chối
                </button>
              </div>

              {!checks.every(Boolean) && (
                <p className="mt-3 text-[11px] text-[#9B6B0B]">
                  <CircleAlert size={13} className="mr-1 inline" />
                  Cần hoàn tất đủ 5/5 tiêu chí trước khi phê duyệt.
                </p>
              )}
            </Card>
          </div>
        </div>
      )}
    </AppShell>
  );
}
