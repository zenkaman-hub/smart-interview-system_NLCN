'use client';

import { useCallback, useEffect, useState } from 'react';
import {
  ArrowRight,
  BookOpen,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Eye,
  EyeOff,
  Flame,
  Lightbulb,
  Loader2,
  MessageSquare,
  RotateCcw,
  Search,
  Sparkles,
  Tag,
  Target,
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
import { QuestionCommentSection } from '@/components/questions/QuestionCommentSection';
import { QuestionStarRating } from '@/components/questions/QuestionStarRating';
import { apiClient, ApiError } from '@/lib/apiClient';
import type {
  Difficulty,
  PageResponse,
  PositionItem,
  QuestionBrowseItem,
  QuestionStarResponse,
  TopicItem,
} from '@/lib/types';

type DifficultyFilter = 'ALL' | Difficulty;
type SortOption = 'stars' | 'newest' | 'popular';

const PAGE_SIZE = 20;

function difficultyMeta(difficulty: Difficulty): {
  label: string;
  tone: 'green' | 'amber' | 'red';
} {
  if (difficulty === 'EASY') return { label: 'Dễ', tone: 'green' };
  if (difficulty === 'MEDIUM') return { label: 'Trung bình', tone: 'amber' };
  return { label: 'Khó', tone: 'red' };
}

function questionTypeLabel(type: string): string {
  const map: Record<string, string> = {
    TECHNICAL: 'Kỹ thuật',
    BEHAVIORAL: 'Hành vi',
    EXPERIENCE: 'Kinh nghiệm',
    SCENARIO: 'Tình huống',
    PROBLEM_SOLVING: 'Giải quyết vấn đề',
    SYSTEM_DESIGN: 'Thiết kế hệ thống',
    DEEP_DIVE: 'Đào sâu',
  };
  return map[type] || type;
}

function experienceLevelLabel(level: string): string {
  const map: Record<string, string> = {
    INTERN: 'Thực tập sinh',
    FRESHER: 'Fresher',
    JUNIOR: 'Junior',
    MIDDLE: 'Middle',
    SENIOR: 'Senior',
  };
  return map[level.toUpperCase()] || level;
}

export default function QuestionBankPage() {
  // Catalog options
  const [positions, setPositions] = useState<PositionItem[]>([]);
  const [topics, setTopics] = useState<TopicItem[]>([]);
  const [loadingTopics, setLoadingTopics] = useState(false);

  // Filters
  const [searchInput, setSearchInput] = useState('');
  const [debouncedQuery, setDebouncedQuery] = useState('');
  const [positionId, setPositionId] = useState<string>('');
  const [topicId, setTopicId] = useState<string>('');
  const [difficulty, setDifficulty] = useState<DifficultyFilter>('ALL');
  const [sort, setSort] = useState<SortOption>('stars');
  const [page, setPage] = useState<number>(0);

  // Browse results
  const [data, setData] = useState<PageResponse<QuestionBrowseItem> | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Detail drawer state
  const [selectedQuestion, setSelectedQuestion] = useState<QuestionBrowseItem | null>(
    null
  );
  const [showAnswerOutline, setShowAnswerOutline] = useState<boolean>(false);

  // Debounce search input
  useEffect(() => {
    const timer = window.setTimeout(() => {
      setDebouncedQuery(searchInput.trim());
      setPage(0);
    }, 300);
    return () => window.clearTimeout(timer);
  }, [searchInput]);

  // Load positions once
  useEffect(() => {
    let cancelled = false;
    const loadPositions = async () => {
      try {
        const res = await apiClient.get<PositionItem[]>('/catalog/positions');
        if (!cancelled) {
          setPositions(Array.isArray(res) ? res : []);
        }
      } catch {
        // Non-blocking
      }
    };
    void loadPositions();
    return () => {
      cancelled = true;
    };
  }, []);

  // Load topics whenever positionId changes
  useEffect(() => {
    let cancelled = false;
    const loadTopics = async () => {
      setLoadingTopics(true);
      try {
        const query = positionId ? `?positionId=${encodeURIComponent(positionId)}` : '';
        const res = await apiClient.get<TopicItem[]>(`/catalog/topics${query}`);
        if (!cancelled) {
          setTopics(Array.isArray(res) ? res : []);
        }
      } catch {
        if (!cancelled) setTopics([]);
      } finally {
        if (!cancelled) setLoadingTopics(false);
      }
    };
    void loadTopics();
    return () => {
      cancelled = true;
    };
  }, [positionId]);

  // Fetch questions list
  const fetchQuestions = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (debouncedQuery) params.set('q', debouncedQuery);
      if (positionId) params.set('positionId', positionId);
      if (topicId) params.set('topicId', topicId);
      if (difficulty !== 'ALL') params.set('difficulty', difficulty);
      params.set('sort', sort);
      params.set('page', String(page));
      params.set('size', String(PAGE_SIZE));

      const res = await apiClient.get<PageResponse<QuestionBrowseItem>>(
        `/questions/browse?${params.toString()}`
      );
      setData(res);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể tải danh sách câu hỏi. Vui lòng thử lại.'
      );
    } finally {
      setLoading(false);
    }
  }, [debouncedQuery, positionId, topicId, difficulty, sort, page]);

  useEffect(() => {
    void fetchQuestions();
  }, [fetchQuestions]);

  // Close drawer on Escape
  useEffect(() => {
    if (!selectedQuestion) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setSelectedQuestion(null);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [selectedQuestion]);

  const handleOpenDetail = (question: QuestionBrowseItem) => {
    setSelectedQuestion(question);
    setShowAnswerOutline(false);
  };

  const handleStarToggled = (
    questionId: number,
    res: QuestionStarResponse
  ) => {
    setData((prev) => {
      if (!prev) return prev;
      return {
        ...prev,
        items: prev.items.map((item) =>
          item.id === questionId
            ? {
                ...item,
                starredByMe: res.starred,
                starCount: res.starCount,
              }
            : item
        ),
      };
    });
    setSelectedQuestion((prev) =>
      prev && prev.id === questionId
        ? {
            ...prev,
            starredByMe: res.starred,
            starCount: res.starCount,
          }
        : prev
    );
  };

  const handleCommentCountChange = useCallback(
    (questionId: number, count: number) => {
      setData((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          items: prev.items.map((item) =>
            item.id === questionId ? { ...item, commentCount: count } : item
          ),
        };
      });
      setSelectedQuestion((prev) =>
        prev && prev.id === questionId ? { ...prev, commentCount: count } : prev
      );
    },
    []
  );

  const hasActiveFilters =
    Boolean(searchInput.trim()) ||
    Boolean(positionId) ||
    Boolean(topicId) ||
    difficulty !== 'ALL' ||
    sort !== 'stars';

  const handleResetFilters = () => {
    setSearchInput('');
    setDebouncedQuery('');
    setPositionId('');
    setTopicId('');
    setDifficulty('ALL');
    setSort('stars');
    setPage(0);
  };

  const items = data?.items ?? [];
  const totalElements = data?.totalElements ?? 0;
  const totalPages = data?.totalPages ?? 0;

  return (
    <AppShell
      active="/questions"
      title="Kho câu hỏi"
      description="Tra cứu, lọc theo vị trí & chủ đề, đánh dấu sao câu hỏi hay và ôn luyện trước khi phỏng vấn."
      action={
        <PrimaryButton href="/interview/setup">
          Bắt đầu phỏng vấn <ArrowRight size={15} />
        </PrimaryButton>
      }
    >
      <PageHeading
        title="Kho câu hỏi phỏng vấn"
        description="Tra cứu các câu hỏi đã kiểm duyệt, tự suy nghĩ trước khi mở gợi ý đáp án và đánh dấu câu hỏi hữu ích."
      >
        <SecondaryButton href="/questions/contribute">
          <BookOpen size={15} /> Đóng góp câu hỏi
        </SecondaryButton>
      </PageHeading>

      {/* Filter Bar */}
      <Card className="mb-4 !p-4">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-12">
          {/* Search input */}
          <div className="relative xl:col-span-4">
            <Search
              size={16}
              className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 text-[#8793AD]"
            />
            <input
              type="text"
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Tìm theo nội dung, từ khóa, mã câu..."
              className="h-10 w-full rounded-xl border border-[#DFE6F5] bg-[#FAFBFF] pl-10 pr-9 text-xs text-[#18223F] outline-none transition placeholder:text-[#9AA6BD] focus:border-[#4557DB] focus:bg-white"
            />
            {searchInput && (
              <button
                type="button"
                onClick={() => setSearchInput('')}
                aria-label="Xóa từ khóa tìm kiếm"
                className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-1 text-[#8793AD] hover:text-[#18223F]"
              >
                <X size={14} />
              </button>
            )}
          </div>

          {/* Position dropdown */}
          <div className="xl:col-span-2">
            <select
              aria-label="Lọc theo vị trí"
              value={positionId}
              onChange={(e) => {
                setPositionId(e.target.value);
                setTopicId('');
                setPage(0);
              }}
              className="h-10 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 text-xs font-medium text-[#18223F] outline-none transition focus:border-[#4557DB]"
            >
              <option value="">Tất cả vị trí</option>
              {positions.map((pos) => (
                <option key={pos.id} value={String(pos.id)}>
                  {pos.positionName}
                </option>
              ))}
            </select>
          </div>

          {/* Topic dropdown */}
          <div className="xl:col-span-2">
            <select
              aria-label="Lọc theo chủ đề"
              value={topicId}
              disabled={loadingTopics}
              onChange={(e) => {
                setTopicId(e.target.value);
                setPage(0);
              }}
              className="h-10 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 text-xs font-medium text-[#18223F] outline-none transition focus:border-[#4557DB] disabled:opacity-60"
            >
              <option value="">
                {loadingTopics ? 'Đang tải chủ đề...' : 'Tất cả chủ đề'}
              </option>
              {topics.map((topic) => (
                <option key={topic.id} value={String(topic.id)}>
                  {topic.topicName}
                </option>
              ))}
            </select>
          </div>

          {/* Difficulty selector */}
          <div className="xl:col-span-2">
            <select
              aria-label="Lọc theo độ khó"
              value={difficulty}
              onChange={(e) => {
                setDifficulty(e.target.value as DifficultyFilter);
                setPage(0);
              }}
              className="h-10 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 text-xs font-medium text-[#18223F] outline-none transition focus:border-[#4557DB]"
            >
              <option value="ALL">Tất cả độ khó</option>
              <option value="EASY">Dễ</option>
              <option value="MEDIUM">Trung bình</option>
              <option value="HARD">Khó</option>
            </select>
          </div>

          {/* Sort selector */}
          <div className="xl:col-span-2">
            <select
              aria-label="Sắp xếp câu hỏi"
              value={sort}
              onChange={(e) => {
                setSort(e.target.value as SortOption);
                setPage(0);
              }}
              className="h-10 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 text-xs font-medium text-[#18223F] outline-none transition focus:border-[#4557DB]"
            >
              <option value="stars">Nhiều sao nhất</option>
              <option value="newest">Mới nhất</option>
              <option value="popular">Phổ biến nhất</option>
            </select>
          </div>
        </div>
      </Card>

      {/* Results Header */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2 text-xs text-[#657493]">
        <span>
          {loading ? (
            'Đang tải danh sách câu hỏi...'
          ) : (
            <>
              Tìm thấy <b className="text-[#18223F]">{totalElements}</b> câu hỏi
              {totalPages > 1 && (
                <>
                  {' '}
                  · Trang <b className="text-[#18223F]">{page + 1}</b>/{totalPages}
                </>
              )}
            </>
          )}
        </span>
        {hasActiveFilters && (
          <button
            type="button"
            onClick={handleResetFilters}
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1 text-xs font-semibold text-[#4557DB] transition hover:bg-[#EEF1FF]"
          >
            <RotateCcw size={13} /> Đặt lại bộ lọc
          </button>
        )}
      </div>

      {/* Results Content */}
      {loading ? (
        <Card className="flex min-h-[280px] flex-col items-center justify-center text-center">
          <Loader2 size={28} className="animate-spin text-[#4557DB]" />
          <p className="mt-3 text-xs font-semibold text-[#657493]">
            Đang tải kho câu hỏi…
          </p>
        </Card>
      ) : error ? (
        <Card>
          <EmptyState
            icon={Search}
            title="Không thể tải kho câu hỏi"
            description={error}
            action={
              <PrimaryButton onClick={() => void fetchQuestions()}>
                Thử lại
              </PrimaryButton>
            }
          />
        </Card>
      ) : items.length === 0 ? (
        <Card>
          <EmptyState
            icon={BookOpen}
            title="Không tìm thấy câu hỏi phù hợp"
            description="Hãy thử thay đổi từ khóa, chọn lại vị trí hoặc đặt lại bộ lọc để xem thêm câu hỏi trong kho."
            action={
              hasActiveFilters ? (
                <SecondaryButton onClick={handleResetFilters}>
                  <RotateCcw size={14} /> Đặt lại bộ lọc
                </SecondaryButton>
              ) : undefined
            }
          />
        </Card>
      ) : (
        <>
          <div className="grid gap-4 xl:grid-cols-2">
            {items.map((question) => {
              const diff = difficultyMeta(question.difficulty);
              return (
                <article
                  key={question.id}
                  onClick={() => handleOpenDetail(question)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault();
                      handleOpenDetail(question);
                    }
                  }}
                  className="group flex cursor-pointer flex-col justify-between rounded-2xl border border-[#DFE6F5] bg-white p-5 shadow-[0_2px_10px_rgba(35,55,105,.02)] transition hover:border-[#B9C5F0] hover:shadow-[0_6px_20px_rgba(69,87,219,.07)] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#4557DB]"
                >
                  <div>
                    {/* Badges */}
                    <div className="mb-3 flex flex-wrap items-center gap-1.5">
                      <Badge tone={diff.tone}>{diff.label}</Badge>
                      <Badge tone="gray">
                        {questionTypeLabel(question.questionType)}
                      </Badge>
                      {question.topicNames.slice(0, 2).map((t) => (
                        <Badge key={t} tone="blue">
                          {t}
                        </Badge>
                      ))}
                      {question.topicNames.length > 2 && (
                        <Badge tone="gray">
                          +{question.topicNames.length - 2} chủ đề
                        </Badge>
                      )}
                      {question.positionNames.slice(0, 1).map((p) => (
                        <Badge key={p} tone="teal">
                          {p}
                        </Badge>
                      ))}
                      <span className="ml-auto text-[10px] font-semibold text-[#9AA6BD]">
                        {question.questionCode}
                      </span>
                    </div>

                    {/* Question text */}
                    <h3 className="line-clamp-3 text-[15px] font-bold leading-6 text-[#18223F] transition group-hover:text-[#4557DB]">
                      {question.questionText}
                    </h3>

                    {question.intent && (
                      <p className="mt-2 line-clamp-2 text-xs leading-5 text-[#657493]">
                        {question.intent}
                      </p>
                    )}
                  </div>

                  {/* Footer */}
                  <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-[#EDF0F8] pt-3.5">
                    <QuestionStarRating
                      questionId={question.id}
                      initialStarred={question.starredByMe}
                      initialStarCount={question.starCount}
                      compact
                      onToggled={(res) => handleStarToggled(question.id, res)}
                    />

                    <div className="flex items-center gap-3 text-[11px] font-medium text-[#7B88A3]">
                      <span
                        className="inline-flex items-center gap-1"
                        title="Số lượt góp ý"
                      >
                        <MessageSquare size={13} />
                        {question.commentCount}
                      </span>
                      <span
                        className="inline-flex items-center gap-1"
                        title="Số lượt xuất hiện trong phỏng vấn"
                      >
                        <Flame size={13} />
                        {question.usageCount}
                      </span>
                      <span className="inline-flex items-center gap-0.5 font-semibold text-[#4557DB]">
                        Chi tiết <ChevronRight size={13} />
                      </span>
                    </div>
                  </div>
                </article>
              );
            })}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="mt-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#DFE6F5] bg-white px-4 py-3">
              <p className="text-xs text-[#657493]">
                Hiển thị trang <b className="text-[#18223F]">{page + 1}</b> /{' '}
                {totalPages} ({totalElements} câu hỏi)
              </p>
              <div className="flex items-center gap-2">
                <SecondaryButton
                  onClick={() => setPage((p) => Math.max(0, p - 1))}
                  disabled={page <= 0}
                  className="!min-h-9 !px-3 !py-1.5 !text-xs"
                >
                  <ChevronLeft size={14} /> Trước
                </SecondaryButton>
                <SecondaryButton
                  onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
                  disabled={page >= totalPages - 1}
                  className="!min-h-9 !px-3 !py-1.5 !text-xs"
                >
                  Sau <ChevronRight size={14} />
                </SecondaryButton>
              </div>
            </div>
          )}
        </>
      )}

      {/* Detail Drawer */}
      {selectedQuestion && (
        <div
          className="fixed inset-0 z-50 flex justify-end bg-[#111A32]/45 backdrop-blur-[2px]"
          onClick={() => setSelectedQuestion(null)}
        >
          <div
            role="dialog"
            aria-modal="true"
            aria-label="Chi tiết câu hỏi"
            onClick={(e) => e.stopPropagation()}
            className="flex h-full w-full max-w-2xl flex-col bg-white shadow-2xl"
          >
            {/* Drawer Header */}
            <div className="flex items-center justify-between gap-3 border-b border-[#E6EBF6] px-5 py-4 md:px-6">
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone={difficultyMeta(selectedQuestion.difficulty).tone}>
                  {difficultyMeta(selectedQuestion.difficulty).label}
                </Badge>
                <Badge tone="gray">
                  {questionTypeLabel(selectedQuestion.questionType)}
                </Badge>
                <span className="text-xs font-semibold text-[#8793AD]">
                  {selectedQuestion.questionCode}
                </span>
              </div>
              <button
                type="button"
                onClick={() => setSelectedQuestion(null)}
                aria-label="Đóng chi tiết câu hỏi"
                className="rounded-xl border border-[#DFE6F5] p-2 text-[#657493] transition hover:bg-[#F7F9FF] hover:text-[#18223F]"
              >
                <X size={16} />
              </button>
            </div>

            {/* Drawer Body */}
            <div className="flex-1 space-y-6 overflow-y-auto px-5 py-5 md:px-6">
              {/* Question Text & Meta */}
              <div>
                <h2 className="text-lg font-extrabold leading-7 text-[#18223F] md:text-xl md:leading-8">
                  {selectedQuestion.questionText}
                </h2>

                <div className="mt-3 flex flex-wrap gap-1.5">
                  {selectedQuestion.topicNames.map((t) => (
                    <Badge key={`topic-${t}`} tone="blue">
                      {t}
                    </Badge>
                  ))}
                  {selectedQuestion.positionNames.map((p) => (
                    <Badge key={`pos-${p}`} tone="teal">
                      {p}
                    </Badge>
                  ))}
                  {selectedQuestion.applicableLevels.map((lvl) => (
                    <Badge key={`lvl-${lvl}`} tone="gray">
                      {experienceLevelLabel(lvl)}
                    </Badge>
                  ))}
                </div>
              </div>

              {/* Intent */}
              {selectedQuestion.intent && (
                <div className="rounded-2xl border border-[#E5EAF5] bg-[#F7F9FF] p-4">
                  <div className="flex items-center gap-2 text-xs font-bold text-[#18223F]">
                    <Target size={15} className="text-[#4557DB]" />
                    Mục tiêu đánh giá
                  </div>
                  <p className="mt-1.5 text-xs leading-6 text-[#4A5878]">
                    {selectedQuestion.intent}
                  </p>
                </div>
              )}

              {/* Core Concepts & Expected Keywords */}
              {(selectedQuestion.coreConcepts.length > 0 ||
                selectedQuestion.expectedKeywords.length > 0) && (
                <div className="grid gap-4 sm:grid-cols-2">
                  {selectedQuestion.coreConcepts.length > 0 && (
                    <div className="rounded-2xl border border-[#E5EAF5] bg-white p-4">
                      <div className="mb-2.5 flex items-center gap-2 text-xs font-bold text-[#18223F]">
                        <Sparkles size={14} className="text-[#4557DB]" />
                        Khái niệm cốt lõi
                      </div>
                      <ul className="space-y-1.5 text-xs leading-5 text-[#4A5878]">
                        {selectedQuestion.coreConcepts.map((concept, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#4557DB]" />
                            <span>{concept}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {selectedQuestion.expectedKeywords.length > 0 && (
                    <div className="rounded-2xl border border-[#E5EAF5] bg-white p-4">
                      <div className="mb-2.5 flex items-center gap-2 text-xs font-bold text-[#18223F]">
                        <Tag size={14} className="text-[#228A96]" />
                        Từ khóa kỳ vọng
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {selectedQuestion.expectedKeywords.map((kw, idx) => (
                          <span
                            key={idx}
                            className="rounded-lg bg-[#F0F3FF] px-2.5 py-1 text-[11px] font-semibold text-[#3C4EC9]"
                          >
                            {kw}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Collapsible Answer Outline (collapsed by default) */}
              <div className="rounded-2xl border border-[#DCE3FA] bg-[#FAFBFF] p-4">
                <button
                  type="button"
                  onClick={() => setShowAnswerOutline((prev) => !prev)}
                  className="flex w-full items-center justify-between gap-3 text-left"
                >
                  <span className="flex items-center gap-2 text-xs font-bold text-[#4557DB]">
                    {showAnswerOutline ? <EyeOff size={15} /> : <Eye size={15} />}
                    Xem gợi ý đáp án
                  </span>
                  <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#657493]">
                    {showAnswerOutline ? (
                      <>
                        Ẩn gợi ý <ChevronUp size={14} />
                      </>
                    ) : (
                      <>
                        Mở gợi ý <ChevronDown size={14} />
                      </>
                    )}
                  </span>
                </button>

                {!showAnswerOutline ? (
                  <p className="mt-2 flex items-center gap-1.5 text-[11px] text-[#7B88A3]">
                    <Lightbulb size={13} className="shrink-0 text-[#F59E0B]" />
                    Hãy tự phác thảo câu trả lời trong đầu trước khi mở gợi ý để luyện tập hiệu quả hơn.
                  </p>
                ) : (
                  <div className="mt-3 border-t border-[#E5EAF5] pt-3">
                    {selectedQuestion.answerOutline &&
                    selectedQuestion.answerOutline.trim().length > 0 ? (
                      <p className="whitespace-pre-wrap text-xs leading-6 text-[#273452]">
                        {selectedQuestion.answerOutline}
                      </p>
                    ) : (
                      <p className="text-xs text-[#8793AD]">
                        Câu hỏi này chưa có gợi ý đáp án chi tiết. Bạn có thể tham khảo các khái niệm cốt lõi và từ khóa kỳ vọng ở trên.
                      </p>
                    )}
                  </div>
                )}
              </div>

              {/* GitHub-style Star Toggle */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#E5EAF5] bg-white p-4">
                <div>
                  <p className="text-xs font-bold text-[#18223F]">
                    Câu hỏi này có hữu ích không?
                  </p>
                  <p className="mt-0.5 text-[11px] text-[#7B88A3]">
                    Đánh dấu hữu ích để lưu lại và giúp cộng đồng tìm thấy câu hỏi hay.
                  </p>
                </div>
                <QuestionStarRating
                  questionId={selectedQuestion.id}
                  initialStarred={selectedQuestion.starredByMe}
                  initialStarCount={selectedQuestion.starCount}
                  onToggled={(res) => handleStarToggled(selectedQuestion.id, res)}
                />
              </div>

              {/* Full Comment Section */}
              <div className="rounded-2xl border border-[#E5EAF5] bg-white p-4">
                <QuestionCommentSection
                  questionId={selectedQuestion.id}
                  onCountChange={(count) =>
                    handleCommentCountChange(selectedQuestion.id, count)
                  }
                />
              </div>
            </div>

            {/* Drawer Footer CTA */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E6EBF6] bg-[#F7F9FF] px-5 py-4 md:px-6">
              <SecondaryButton onClick={() => setSelectedQuestion(null)}>
                Đóng
              </SecondaryButton>
              <PrimaryButton
                href={
                  selectedQuestion.topicNames.length > 0
                    ? `/interview/setup?topic=${encodeURIComponent(
                        selectedQuestion.topicNames[0]
                      )}`
                    : '/interview/setup'
                }
              >
                Luyện chủ đề này <ArrowRight size={15} />
              </PrimaryButton>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
