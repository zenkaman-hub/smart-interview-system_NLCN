'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Loader2,
  Save,
  Search,
  Send,
  Sparkles,
  X,
} from 'lucide-react';
import {
  AppShell,
  Badge,
  Card,
  PageHeading,
  PrimaryButton,
  SecondaryButton,
} from '@/components/layout/AppShell';
import { apiClient, ApiError } from '@/lib/apiClient';
import type {
  Difficulty,
  ExperienceLevel,
  PositionItem,
  QuestionItem,
  QuestionType,
  ReviewStatus,
  TopicItem,
} from '@/lib/types';

type CognitiveLevel = 'REMEMBER' | 'UNDERSTAND' | 'APPLY' | 'ANALYZE' | 'EVALUATE' | 'CREATE';

const QUESTION_TYPES: QuestionType[] = [
  'TECHNICAL',
  'BEHAVIORAL',
  'EXPERIENCE',
  'SCENARIO',
  'PROBLEM_SOLVING',
  'SYSTEM_DESIGN',
  'DEEP_DIVE',
];
const DIFFICULTIES: Difficulty[] = ['EASY', 'MEDIUM', 'HARD'];
const LEVELS: ExperienceLevel[] = ['INTERN', 'FRESHER', 'JUNIOR', 'MIDDLE', 'SENIOR'];
const COGNITIVE_LEVELS: CognitiveLevel[] = [
  'REMEMBER',
  'UNDERSTAND',
  'APPLY',
  'ANALYZE',
  'EVALUATE',
  'CREATE',
];

function formatStatus(status: ReviewStatus): string {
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
      return status;
  }
}

function formatQuestionType(type: QuestionType): string {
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
    default:
      return type;
  }
}

function formatDifficulty(difficulty: Difficulty): string {
  switch (difficulty) {
    case 'EASY':
      return 'Dễ';
    case 'MEDIUM':
      return 'Trung bình';
    case 'HARD':
      return 'Khó';
    default:
      return difficulty;
  }
}

function formatCognitiveLevel(level: CognitiveLevel): string {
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
      return level;
  }
}

function formatExperienceLevel(level: ExperienceLevel): string {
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

interface SimilarQuestionView {
  id: string;
  similarity: number;
  similarityLevel: string;
  questionText: string;
}

interface DuplicateCheckView {
  hasDuplicateWarning: boolean;
  highestSimilarity: number;
  similarQuestions: SimilarQuestionView[];
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function toStringArray(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value
    .filter((v): v is string => typeof v === 'string' && v.trim().length > 0)
    .map((v) => v.trim());
}

function splitList(raw: string): string[] {
  return raw
    .split(/[\n,]/)
    .map((s) => s.trim())
    .filter(Boolean);
}

function splitLines(raw: string): string[] {
  return raw
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean);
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
      };
    })
    .filter((x): x is SimilarQuestionView => x !== null);

  return {
    hasDuplicateWarning: Boolean(rec.has_duplicate_warning ?? rec.hasDuplicateWarning ?? false),
    highestSimilarity: Number(rec.highest_similarity ?? rec.highestSimilarity ?? 0),
    similarQuestions,
  };
}

export default function QuestionEditorPage() {
  const router = useRouter();
  const [editId, setEditId] = useState<string | null>(null);
  const [loadingInit, setLoadingInit] = useState(true);

  const [positions, setPositions] = useState<PositionItem[]>([]);
  const [topics, setTopics] = useState<TopicItem[]>([]);

  const [questionText, setQuestionText] = useState('');
  const [positionIds, setPositionIds] = useState<number[]>([]);
  const [topicIds, setTopicIds] = useState<number[]>([]);
  const [questionType, setQuestionType] = useState<QuestionType>('TECHNICAL');
  const [difficulty, setDifficulty] = useState<Difficulty>('MEDIUM');
  const [applicableLevels, setApplicableLevels] = useState<ExperienceLevel[]>([
    'FRESHER',
    'JUNIOR',
  ]);
  const [cognitiveLevel, setCognitiveLevel] = useState<CognitiveLevel>('UNDERSTAND');
  const [intent, setIntent] = useState('');
  const [coreConceptsText, setCoreConceptsText] = useState('');
  const [expectedKeywordsText, setExpectedKeywordsText] = useState('');
  const [rubricCriteriaText, setRubricCriteriaText] = useState('');
  const [answerOutline, setAnswerOutline] = useState('');
  const [followUpText, setFollowUpText] = useState('');
  const [status, setStatus] = useState<ReviewStatus>('APPROVED');

  const [suggestedRaw, setSuggestedRaw] = useState<Record<string, unknown> | null>(null);
  const [duplicateResult, setDuplicateResult] = useState<DuplicateCheckView | null>(null);

  const [suggesting, setSuggesting] = useState(false);
  const [checkingDup, setCheckingDup] = useState(false);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const loadInit = useCallback(async () => {
    setLoadingInit(true);
    setError('');
    try {
      const idParam = new URLSearchParams(window.location.search).get('id');
      setEditId(idParam);

      const [posData, topicData] = await Promise.all([
        apiClient.get<PositionItem[]>('/catalog/positions'),
        apiClient.get<TopicItem[]>('/catalog/topics'),
      ]);
      setPositions(Array.isArray(posData) ? posData : []);
      setTopics(Array.isArray(topicData) ? topicData : []);

      if (idParam) {
        const existing = await apiClient.get<QuestionItem>(`/admin/questions/${idParam}`);
        if (existing) {
          setQuestionText(existing.questionText || '');
          setPositionIds(existing.positionIds || []);
          setTopicIds(existing.topicIds || []);
          setQuestionType(existing.questionType || 'TECHNICAL');
          setDifficulty(existing.difficulty || 'MEDIUM');
          setApplicableLevels(
            existing.applicableLevels?.length ? existing.applicableLevels : ['FRESHER']
          );
          if (
            existing.cognitiveLevel &&
            COGNITIVE_LEVELS.includes(existing.cognitiveLevel as CognitiveLevel)
          ) {
            setCognitiveLevel(existing.cognitiveLevel as CognitiveLevel);
          }
          setIntent(existing.intent || '');
          setCoreConceptsText((existing.coreConcepts || []).join(', '));
          setExpectedKeywordsText((existing.expectedKeywords || []).join(', '));
          setRubricCriteriaText((existing.rubricCriteria || []).join('\n'));
          setAnswerOutline(existing.answerOutline || '');
          setFollowUpText((existing.followUpQuestions || []).join('\n'));
          setStatus(existing.status || 'APPROVED');
          setSuggestedRaw(existing.suggestedMetadata || null);
        }
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể tải dữ liệu câu hỏi.');
    } finally {
      setLoadingInit(false);
    }
  }, []);

  useEffect(() => {
    void loadInit();
  }, [loadInit]);

  const firstPositionCode = useMemo(
    () => positions.find((p) => p.id === positionIds[0])?.positionCode,
    [positions, positionIds]
  );
  const firstTopicCode = useMemo(
    () => topics.find((t) => t.id === topicIds[0])?.topicCode,
    [topics, topicIds]
  );

  const toggleId = (id: number, list: number[], setter: (next: number[]) => void) => {
    setter(list.includes(id) ? list.filter((x) => x !== id) : [...list, id]);
  };

  const toggleLevel = (level: ExperienceLevel) => {
    setApplicableLevels((prev) =>
      prev.includes(level) ? prev.filter((x) => x !== level) : [...prev, level]
    );
  };

  const handleSuggestMetadata = async () => {
    setError('');
    setNotice('');
    if (questionText.trim().length < 5) {
      setError('Vui lòng nhập nội dung câu hỏi trước khi gọi AI gợi ý.');
      return;
    }
    setSuggesting(true);
    try {
      const res = await apiClient.post<Record<string, unknown>>('/questions/suggest-metadata', {
        questionText: questionText.trim(),
        positionCode: firstPositionCode,
        topicCode: firstTopicCode,
      });
      const meta =
        asRecord(res?.suggested_metadata) || asRecord(res?.suggestedMetadata) || asRecord(res) || {};
      setSuggestedRaw(meta);

      const qType = String(meta.question_type ?? meta.questionType ?? 'TECHNICAL') as QuestionType;
      if (QUESTION_TYPES.includes(qType)) setQuestionType(qType);

      const diff = String(meta.difficulty ?? 'MEDIUM') as Difficulty;
      if (DIFFICULTIES.includes(diff)) setDifficulty(diff);

      const levels = toStringArray(meta.applicable_levels ?? meta.applicableLevels).filter(
        (lv): lv is ExperienceLevel => LEVELS.includes(lv as ExperienceLevel)
      );
      if (levels.length > 0) setApplicableLevels(levels);

      const cog = String(
        meta.cognitive_level ?? meta.cognitiveLevel ?? 'UNDERSTAND'
      ) as CognitiveLevel;
      if (COGNITIVE_LEVELS.includes(cog)) setCognitiveLevel(cog);

      setIntent(typeof meta.intent === 'string' ? meta.intent : '');
      setCoreConceptsText(toStringArray(meta.core_concepts ?? meta.coreConcepts).join(', '));
      setExpectedKeywordsText(
        toStringArray(meta.expected_keywords ?? meta.expectedKeywords).join(', ')
      );
      setRubricCriteriaText(
        toStringArray(meta.rubric_criteria ?? meta.rubricCriteria).join('\n')
      );
      setAnswerOutline(
        typeof (meta.answer_outline ?? meta.answerOutline) === 'string'
          ? String(meta.answer_outline ?? meta.answerOutline)
          : ''
      );
      setFollowUpText(
        toStringArray(meta.follow_up_questions ?? meta.followUpQuestions).join('\n')
      );
      setNotice('AI đã điền gợi ý phân loại và tiêu chí. Hãy kiểm tra lại trước khi lưu.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể gợi ý thông tin lúc này.');
    } finally {
      setSuggesting(false);
    }
  };

  const handleCheckDuplicates = async () => {
    setError('');
    setNotice('');
    if (questionText.trim().length < 5) {
      setError('Vui lòng nhập nội dung câu hỏi trước khi kiểm tra trùng lặp.');
      return;
    }
    setCheckingDup(true);
    try {
      const res = await apiClient.post<unknown>('/questions/check-duplicates', {
        questionText: questionText.trim(),
        topK: 5,
      });
      const parsed = normalizeDuplicateResponse(res);
      setDuplicateResult(parsed);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể kiểm tra trùng lặp lúc này.');
    } finally {
      setCheckingDup(false);
    }
  };

  const handleSave = async (targetStatus: ReviewStatus) => {
    setError('');
    setNotice('');

    const coreConcepts = splitList(coreConceptsText);
    const expectedKeywords = splitList(expectedKeywordsText);
    const rubricCriteria = splitLines(rubricCriteriaText);
    const followUpQuestions = splitLines(followUpText);

    if (questionText.trim().length < 5) {
      setError('Nội dung câu hỏi phải có ít nhất 5 ký tự.');
      return;
    }
    if (positionIds.length === 0 || topicIds.length === 0) {
      setError('Vui lòng chọn ít nhất một vị trí và một chủ đề.');
      return;
    }
    if (coreConcepts.length === 0) {
      setError('Vui lòng nhập ít nhất một khái niệm cốt lõi.');
      return;
    }

    const payload = {
      questionText: questionText.trim(),
      positionIds,
      topicIds,
      questionType,
      difficulty,
      applicableLevels,
      cognitiveLevel,
      intent: intent.trim() || null,
      coreConcepts,
      expectedKeywords,
      rubricCriteria,
      answerOutline: answerOutline.trim() || null,
      followUpQuestions,
      status: targetStatus,
      suggestedMetadata: suggestedRaw,
      confirmedMetadata: {
        questionType,
        difficulty,
        applicableLevels,
        cognitiveLevel,
        intent: intent.trim() || null,
        coreConcepts,
        expectedKeywords,
        rubricCriteria,
        answerOutline: answerOutline.trim() || null,
        followUpQuestions,
      },
    };

    setSaving(true);
    try {
      if (editId) {
        await apiClient.put<QuestionItem>(`/admin/questions/${editId}`, payload);
        setNotice(`Đã cập nhật câu hỏi (${formatStatus(targetStatus)}).`);
      } else {
        await apiClient.post<QuestionItem>('/admin/questions', payload);
        setNotice(`Đã tạo câu hỏi mới (${formatStatus(targetStatus)}).`);
        router.push('/admin/questions');
      }
      setStatus(targetStatus);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể lưu câu hỏi.');
    } finally {
      setSaving(false);
    }
  };

  const fieldClass =
    'mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs font-normal text-[#18223F] outline-none transition focus:border-[#4557DB] focus:ring-2 focus:ring-[#4557DB]/15';

  return (
    <AppShell
      active="/admin/questions"
      admin
      title={editId ? 'Chỉnh sửa câu hỏi' : 'Thêm câu hỏi'}
      action={
        <SecondaryButton href="/admin/questions">
          <ArrowLeft size={15} /> Ngân hàng câu hỏi
        </SecondaryButton>
      }
    >
      <PageHeading
        title={editId ? `Chỉnh sửa câu hỏi #${editId}` : 'Thêm câu hỏi mới'}
        description="Câu hỏi sau khi phê duyệt sẽ tự động được đồng bộ vào hệ thống chọn câu hỏi phỏng vấn."
      >
        <Badge
          tone={
            status === 'APPROVED'
              ? 'green'
              : status === 'PENDING_REVIEW'
                ? 'amber'
                : status === 'REJECTED'
                  ? 'red'
                  : 'gray'
          }
        >
          {formatStatus(status)}
        </Badge>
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

      {loadingInit ? (
        <Card>
          <div className="flex items-center justify-center gap-2 py-14 text-xs text-[#657493]">
            <Loader2 size={18} className="animate-spin text-[#4557DB]" />
            Đang tải dữ liệu...
          </div>
        </Card>
      ) : (
        <div className="space-y-5">
          <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.6fr)_minmax(320px,1fr)]">
            <div className="space-y-5">
              <Card>
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E9EDF7] pb-3.5">
                  <h3 className="text-sm font-bold text-[#18223F]">Nội dung & tiêu chí đánh giá</h3>
                  <div className="flex flex-wrap gap-2">
                    <PrimaryButton
                      onClick={() => void handleSuggestMetadata()}
                      disabled={suggesting || questionText.trim().length < 5}
                      className="!min-h-8 !px-3 !py-1.5 !text-xs"
                    >
                      {suggesting ? (
                        <Loader2 size={13} className="animate-spin" />
                      ) : (
                        <Sparkles size={13} />
                      )}
                      Gợi ý AI
                    </PrimaryButton>
                    <SecondaryButton
                      onClick={() => void handleCheckDuplicates()}
                      disabled={checkingDup || questionText.trim().length < 5}
                      className="!min-h-8 !px-3 !py-1.5 !text-xs"
                    >
                      {checkingDup ? (
                        <Loader2 size={13} className="animate-spin" />
                      ) : (
                        <Search size={13} />
                      )}
                      Kiểm tra trùng lặp
                    </SecondaryButton>
                  </div>
                </div>

                <label className="mt-4 block text-xs font-semibold text-[#18223F]">
                  Nội dung câu hỏi <span className="text-[#C94C5C]">*</span>
                  <textarea
                    value={questionText}
                    onChange={(e) => setQuestionText(e.target.value)}
                    rows={3}
                    placeholder="Nhập nội dung câu hỏi phỏng vấn…"
                    className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] p-3 text-sm font-normal leading-6 text-[#18223F] outline-none transition focus:border-[#4557DB] focus:ring-2 focus:ring-[#4557DB]/15"
                  />
                </label>

                {duplicateResult && (
                  <div
                    className={`mt-3.5 rounded-xl border p-3 text-xs ${
                      duplicateResult.hasDuplicateWarning
                        ? 'border-[#F1C98A] bg-[#FFFBEE] text-[#8A6415]'
                        : 'border-[#CBECE0] bg-[#F4FCF8] text-[#168267]'
                    }`}
                  >
                    <b className="block">
                      {duplicateResult.hasDuplicateWarning
                        ? `Cảnh báo trùng lặp (${(duplicateResult.highestSimilarity * 100).toFixed(1)}%)`
                        : 'Không phát hiện trùng lặp cao trong ngân hàng câu hỏi.'}
                    </b>
                    {duplicateResult.similarQuestions.length > 0 && (
                      <ul className="mt-2 space-y-1.5">
                        {duplicateResult.similarQuestions.map((sim) => (
                          <li
                            key={sim.id}
                            className="rounded-lg border border-[#E9EDF7] bg-white/90 px-2.5 py-2 text-[#2C3A5A]"
                          >
                            <b className="text-[#4557DB]">
                              {sim.id} ({(sim.similarity * 100).toFixed(1)}%)
                            </b>
                            : {sim.questionText}
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                )}

                <label className="mt-4 block text-xs font-semibold text-[#18223F]">
                  Mục đích đánh giá
                  <input
                    value={intent}
                    onChange={(e) => setIntent(e.target.value)}
                    placeholder="VD: Đánh giá khả năng hiểu sâu về cơ chế xử lý bất đồng bộ…"
                    className={fieldClass}
                  />
                </label>

                <div className="mt-4 grid gap-3.5 md:grid-cols-2">
                  <label className="block text-xs font-semibold text-[#18223F]">
                    Khái niệm cốt lõi <span className="text-[#C94C5C]">*</span>
                    <textarea
                      value={coreConceptsText}
                      onChange={(e) => setCoreConceptsText(e.target.value)}
                      rows={3}
                      placeholder="Phân tách bằng dấu phẩy…"
                      className={fieldClass}
                    />
                  </label>
                  <label className="block text-xs font-semibold text-[#18223F]">
                    Từ khóa kỳ vọng
                    <textarea
                      value={expectedKeywordsText}
                      onChange={(e) => setExpectedKeywordsText(e.target.value)}
                      rows={3}
                      placeholder="Phân tách bằng dấu phẩy…"
                      className={fieldClass}
                    />
                  </label>
                </div>

                <div className="mt-4 grid gap-3.5 md:grid-cols-2">
                  <label className="block text-xs font-semibold text-[#18223F]">
                    Tiêu chí chấm điểm (mỗi dòng 1 tiêu chí)
                    <textarea
                      value={rubricCriteriaText}
                      onChange={(e) => setRubricCriteriaText(e.target.value)}
                      rows={4}
                      placeholder="Nhập mỗi tiêu chí đánh giá trên một dòng…"
                      className={fieldClass}
                    />
                  </label>
                  <label className="block text-xs font-semibold text-[#18223F]">
                    Câu hỏi đào sâu (mỗi dòng 1 câu)
                    <textarea
                      value={followUpText}
                      onChange={(e) => setFollowUpText(e.target.value)}
                      rows={4}
                      placeholder="Nhập mỗi câu hỏi tiếp nối trên một dòng…"
                      className={fieldClass}
                    />
                  </label>
                </div>

                <label className="mt-4 block text-xs font-semibold text-[#18223F]">
                  Dàn ý câu trả lời mẫu
                  <textarea
                    value={answerOutline}
                    onChange={(e) => setAnswerOutline(e.target.value)}
                    rows={4}
                    placeholder="Tóm tắt các ý chính mà câu trả lời tốt cần có…"
                    className={`${fieldClass} leading-5`}
                  />
                </label>
              </Card>
            </div>

            <div className="space-y-5 xl:sticky xl:top-20">
              <Card>
                <h3 className="border-b border-[#E9EDF7] pb-3.5 text-sm font-bold text-[#18223F]">
                  Phân loại câu hỏi
                </h3>

                <div className="mt-4 space-y-4">
                  <div>
                    <p className="mb-1.5 text-xs font-semibold text-[#18223F]">
                      Vị trí ({positionIds.length} đã chọn) <span className="text-[#C94C5C]">*</span>
                    </p>
                    <div className="flex max-h-36 flex-wrap gap-1.5 overflow-y-auto rounded-xl border border-[#E6EBF7] bg-[#FAFBFF] p-2.5">
                      {positions.map((pos) => {
                        const active = positionIds.includes(pos.id);
                        return (
                          <button
                            key={pos.id}
                            type="button"
                            onClick={() => toggleId(pos.id, positionIds, setPositionIds)}
                            className={`rounded-lg px-2.5 py-1 text-[11px] font-medium transition ${
                              active
                                ? 'bg-[#4557DB] text-white shadow-sm'
                                : 'bg-white text-[#536280] ring-1 ring-[#DFE6F5] hover:bg-[#EEF1FF] hover:text-[#4557DB]'
                            }`}
                          >
                            {pos.positionName}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  <div>
                    <p className="mb-1.5 text-xs font-semibold text-[#18223F]">
                      Chủ đề ({topicIds.length} đã chọn) <span className="text-[#C94C5C]">*</span>
                    </p>
                    <div className="flex max-h-36 flex-wrap gap-1.5 overflow-y-auto rounded-xl border border-[#E6EBF7] bg-[#FAFBFF] p-2.5">
                      {topics.map((topic) => {
                        const active = topicIds.includes(topic.id);
                        return (
                          <button
                            key={topic.id}
                            type="button"
                            onClick={() => toggleId(topic.id, topicIds, setTopicIds)}
                            className={`rounded-lg px-2.5 py-1 text-[11px] font-medium transition ${
                              active
                                ? 'bg-[#228A96] text-white shadow-sm'
                                : 'bg-white text-[#536280] ring-1 ring-[#DFE6F5] hover:bg-[#E8F7F7] hover:text-[#228A96]'
                            }`}
                          >
                            {topic.topicName}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <label className="block text-xs font-semibold text-[#18223F]">
                      Loại câu hỏi
                      <select
                        value={questionType}
                        onChange={(e) => setQuestionType(e.target.value as QuestionType)}
                        className={fieldClass}
                      >
                        {QUESTION_TYPES.map((t) => (
                          <option key={t} value={t}>
                            {formatQuestionType(t)}
                          </option>
                        ))}
                      </select>
                    </label>

                    <label className="block text-xs font-semibold text-[#18223F]">
                      Độ khó
                      <select
                        value={difficulty}
                        onChange={(e) => setDifficulty(e.target.value as Difficulty)}
                        className={fieldClass}
                      >
                        {DIFFICULTIES.map((d) => (
                          <option key={d} value={d}>
                            {formatDifficulty(d)}
                          </option>
                        ))}
                      </select>
                    </label>
                  </div>

                  <label className="block text-xs font-semibold text-[#18223F]">
                    Cấp độ nhận thức
                    <select
                      value={cognitiveLevel}
                      onChange={(e) => setCognitiveLevel(e.target.value as CognitiveLevel)}
                      className={fieldClass}
                    >
                      {COGNITIVE_LEVELS.map((c) => (
                        <option key={c} value={c}>
                          {formatCognitiveLevel(c)}
                        </option>
                      ))}
                    </select>
                  </label>

                  <div>
                    <p className="mb-1.5 text-xs font-semibold text-[#18223F]">Cấp độ áp dụng</p>
                    <div className="flex flex-wrap gap-1.5">
                      {LEVELS.map((lv) => {
                        const active = applicableLevels.includes(lv);
                        return (
                          <button
                            key={lv}
                            type="button"
                            onClick={() => toggleLevel(lv)}
                            className={`rounded-lg px-2.5 py-1 text-[11px] font-semibold transition ${
                              active
                                ? 'bg-[#4557DB] text-white shadow-sm'
                                : 'border border-[#DFE6F5] bg-white text-[#657493] hover:border-[#B9C5F0] hover:text-[#18223F]'
                            }`}
                          >
                            {formatExperienceLevel(lv)}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                </div>
              </Card>
            </div>
          </div>

          <div className="sticky bottom-3 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#DFE6F5] bg-white/95 px-4 py-3 shadow-lg backdrop-blur">
            <span className="text-xs text-[#657493]">
              Lưu và phê duyệt sẽ đưa câu hỏi vào ngân hàng phỏng vấn.
            </span>
            <div className="flex flex-wrap gap-2">
              <SecondaryButton href="/admin/questions">Hủy</SecondaryButton>
              <SecondaryButton disabled={saving} onClick={() => void handleSave('DRAFT')}>
                <Save size={14} /> Lưu bản nháp
              </SecondaryButton>
              <PrimaryButton disabled={saving} onClick={() => void handleSave('APPROVED')}>
                {saving ? <Loader2 size={14} className="animate-spin" /> : <Send size={14} />}
                Lưu & Phê duyệt
              </PrimaryButton>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
