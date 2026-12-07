'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Loader2,
  RefreshCw,
  Search,
  Send,
  Sparkles,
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
  Difficulty,
  ExperienceLevel,
  PositionItem,
  QuestionItem,
  QuestionType,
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

function statusMeta(status: string): {
  label: string;
  tone: 'green' | 'amber' | 'red' | 'gray';
} {
  switch (status.toUpperCase()) {
    case 'APPROVED':
      return { label: 'Đã duyệt', tone: 'green' };
    case 'PENDING_REVIEW':
      return { label: 'Chờ kiểm duyệt', tone: 'amber' };
    case 'REJECTED':
      return { label: 'Từ chối', tone: 'red' };
    case 'DRAFT':
      return { label: 'Bản nháp', tone: 'gray' };
    case 'ARCHIVED':
      return { label: 'Đã lưu trữ', tone: 'gray' };
    default:
      return { label: status, tone: 'gray' };
  }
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
  return map[type.toUpperCase()] || type;
}

function difficultyMeta(difficulty: string): {
  label: string;
  tone: 'green' | 'amber' | 'red' | 'gray';
} {
  switch (difficulty.toUpperCase()) {
    case 'EASY':
      return { label: 'Dễ', tone: 'green' };
    case 'MEDIUM':
      return { label: 'Trung bình', tone: 'amber' };
    case 'HARD':
      return { label: 'Khó', tone: 'red' };
    default:
      return { label: difficulty, tone: 'gray' };
  }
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

function cognitiveLevelLabel(level: CognitiveLevel): string {
  const map: Record<CognitiveLevel, string> = {
    REMEMBER: 'Ghi nhớ',
    UNDERSTAND: 'Hiểu',
    APPLY: 'Vận dụng',
    ANALYZE: 'Phân tích',
    EVALUATE: 'Đánh giá',
    CREATE: 'Sáng tạo',
  };
  return map[level] || level;
}

function similarityLevelLabel(level: string): string {
  const map: Record<string, string> = {
    DUPLICATE: 'Trùng lặp',
    VERY_HIGH: 'Rất cao',
    HIGH: 'Cao',
    MEDIUM: 'Trung bình',
    MODERATE: 'Trung bình',
    LOW: 'Thấp',
  };
  return map[level.toUpperCase()] || level;
}

export default function ContributeQuestionPage() {
  const [activeTab, setActiveTab] = useState<'contribute' | 'mine'>('contribute');

  const [positions, setPositions] = useState<PositionItem[]>([]);
  const [topics, setTopics] = useState<TopicItem[]>([]);
  const [loadingCatalog, setLoadingCatalog] = useState(true);

  const [myContributions, setMyContributions] = useState<QuestionItem[]>([]);
  const [loadingMine, setLoadingMine] = useState(false);

  // Step 1 inputs
  const [questionText, setQuestionText] = useState('');
  const [selectedPositionIds, setSelectedPositionIds] = useState<number[]>([]);
  const [selectedTopicIds, setSelectedTopicIds] = useState<number[]>([]);

  // AI suggestion & duplicate check states
  const [suggesting, setSuggesting] = useState(false);
  const [checkingDup, setCheckingDup] = useState(false);
  const [suggestedRaw, setSuggestedRaw] = useState<Record<string, unknown> | null>(null);
  const [duplicateResult, setDuplicateResult] = useState<DuplicateCheckView | null>(null);

  // Step 2 editable confirmed metadata
  const [questionType, setQuestionType] = useState<QuestionType>('TECHNICAL');
  const [difficulty, setDifficulty] = useState<Difficulty>('MEDIUM');
  const [applicableLevels, setApplicableLevels] = useState<ExperienceLevel[]>(['FRESHER', 'JUNIOR']);
  const [cognitiveLevel, setCognitiveLevel] = useState<CognitiveLevel>('UNDERSTAND');
  const [intent, setIntent] = useState('');
  const [coreConceptsText, setCoreConceptsText] = useState('');
  const [expectedKeywordsText, setExpectedKeywordsText] = useState('');
  const [rubricCriteriaText, setRubricCriteriaText] = useState('');
  const [answerOutline, setAnswerOutline] = useState('');
  const [followUpText, setFollowUpText] = useState('');
  const [confirmedCheck, setConfirmedCheck] = useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const loadCatalog = useCallback(async () => {
    setLoadingCatalog(true);
    try {
      const [posData, topicData] = await Promise.all([
        apiClient.get<PositionItem[]>('/catalog/positions'),
        apiClient.get<TopicItem[]>('/catalog/topics'),
      ]);
      setPositions(Array.isArray(posData) ? posData : []);
      setTopics(Array.isArray(topicData) ? topicData : []);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể tải danh mục vị trí/chủ đề.');
    } finally {
      setLoadingCatalog(false);
    }
  }, []);

  const loadMyContributions = useCallback(async () => {
    setLoadingMine(true);
    try {
      const data = await apiClient.get<QuestionItem[]>('/questions/my-contributions');
      setMyContributions(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể tải danh sách đóng góp của bạn.');
    } finally {
      setLoadingMine(false);
    }
  }, []);

  useEffect(() => {
    void loadCatalog();
    void loadMyContributions();
  }, [loadCatalog, loadMyContributions]);

  const firstPositionCode = useMemo(() => {
    if (selectedPositionIds.length === 0) return undefined;
    return positions.find((p) => p.id === selectedPositionIds[0])?.positionCode;
  }, [positions, selectedPositionIds]);

  const firstTopicCode = useMemo(() => {
    if (selectedTopicIds.length === 0) return undefined;
    return topics.find((t) => t.id === selectedTopicIds[0])?.topicCode;
  }, [topics, selectedTopicIds]);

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
      setError('Vui lòng nhập nội dung câu hỏi ít nhất 5 ký tự trước khi dùng AI gợi ý.');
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

      const cog = String(meta.cognitive_level ?? meta.cognitiveLevel ?? 'UNDERSTAND') as CognitiveLevel;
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
      setConfirmedCheck(false);
      setNotice('AI đã gợi ý thông tin phân loại. Vui lòng rà soát, chỉnh sửa và xác nhận trước khi gửi.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể gợi ý thông tin bằng AI lúc này.');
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
      if (parsed.hasDuplicateWarning) {
        setNotice(
          `Phát hiện câu hỏi tương tự (độ tương đồng cao nhất ${(parsed.highestSimilarity * 100).toFixed(1)}%). Vui lòng kiểm tra kỹ trước khi gửi.`
        );
      } else {
        setNotice('Không phát hiện cảnh báo trùng lặp nghiêm trọng.');
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể kiểm tra trùng lặp lúc này.');
    } finally {
      setCheckingDup(false);
    }
  };

  const handleSubmit = async () => {
    setError('');
    setNotice('');

    const coreConcepts = splitList(coreConceptsText);
    const expectedKeywords = splitList(expectedKeywordsText);
    const rubricCriteria = splitLines(rubricCriteriaText);
    const followUpQuestions = splitLines(followUpText);

    if (questionText.trim().length < 5) {
      setError('Nội dung câu hỏi cần ít nhất 5 ký tự.');
      return;
    }
    if (selectedPositionIds.length === 0) {
      setError('Vui lòng chọn ít nhất một vị trí phù hợp.');
      return;
    }
    if (selectedTopicIds.length === 0) {
      setError('Vui lòng chọn ít nhất một chủ đề phù hợp.');
      return;
    }
    if (applicableLevels.length === 0) {
      setError('Vui lòng chọn ít nhất một cấp độ áp dụng.');
      return;
    }
    if (coreConcepts.length === 0) {
      setError('Vui lòng nhập ít nhất một khái niệm cốt lõi.');
      return;
    }
    if (!confirmedCheck) {
      setError('Vui lòng tích xác nhận rằng bạn đã rà soát đầy đủ thông tin câu hỏi.');
      return;
    }

    const confirmedMetadata = {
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
    };

    setSubmitting(true);
    try {
      await apiClient.post<QuestionItem>('/questions/contribute', {
        questionText: questionText.trim(),
        positionIds: selectedPositionIds,
        topicIds: selectedTopicIds,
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
        suggestedMetadata: suggestedRaw,
        confirmedMetadata,
      });

      setQuestionText('');
      setSelectedPositionIds([]);
      setSelectedTopicIds([]);
      setSuggestedRaw(null);
      setDuplicateResult(null);
      setIntent('');
      setCoreConceptsText('');
      setExpectedKeywordsText('');
      setRubricCriteriaText('');
      setAnswerOutline('');
      setFollowUpText('');
      setConfirmedCheck(false);
      setNotice('Đã gửi câu hỏi đóng góp thành công! Câu hỏi đang chờ kiểm duyệt.');
      await loadMyContributions();
      setActiveTab('mine');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể gửi câu hỏi đóng góp.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell
      active="/questions/contribute"
      title="Đóng góp câu hỏi"
      description="Đề xuất câu hỏi mới cho kho câu hỏi với sự hỗ trợ phân loại từ AI."
    >
      <PageHeading
        title="Đóng góp câu hỏi"
        description="Nhập câu hỏi, dùng AI gợi ý phân loại & kiểm tra trùng lặp, sau đó xác nhận để gửi duyệt."
      >
        <div className="flex gap-2">
          <button
            type="button"
            onClick={() => setActiveTab('contribute')}
            className={`rounded-xl px-4 py-2.5 text-xs font-semibold transition ${
              activeTab === 'contribute'
                ? 'bg-[#4557DB] text-white'
                : 'border border-[#DFE6F5] bg-white text-[#657493] hover:bg-[#F8FAFF]'
            }`}
          >
            Đóng góp câu hỏi mới
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('mine')}
            className={`rounded-xl px-4 py-2.5 text-xs font-semibold transition ${
              activeTab === 'mine'
                ? 'bg-[#4557DB] text-white'
                : 'border border-[#DFE6F5] bg-white text-[#657493] hover:bg-[#F8FAFF]'
            }`}
          >
            Đóng góp của tôi ({myContributions.length})
          </button>
        </div>
      </PageHeading>

      {error && (
        <div className="mb-4 flex items-start gap-2 rounded-xl border border-[#F3CDD2] bg-[#FFF0F1] p-3 text-xs text-[#C94C5C]">
          <AlertTriangle size={15} className="mt-0.5 shrink-0" />
          <span className="flex-1">{error}</span>
          <button type="button" onClick={() => setError('')} aria-label="Đóng lỗi">
            <X size={14} />
          </button>
        </div>
      )}

      {notice && (
        <div className="mb-4 flex items-start gap-2 rounded-xl border border-[#CBECE0] bg-[#E7F7F1] p-3 text-xs text-[#168267]">
          <CheckCircle2 size={15} className="mt-0.5 shrink-0" />
          <span className="flex-1">{notice}</span>
          <button type="button" onClick={() => setNotice('')} aria-label="Đóng thông báo">
            <X size={14} />
          </button>
        </div>
      )}

      {activeTab === 'contribute' ? (
        <div className="space-y-5">
          {/* Step 1 */}
          <Card>
            <div className="flex items-center justify-between gap-2">
              <div>
                <Badge tone="blue">Bước 1 / 3</Badge>
                <h3 className="mt-2 font-bold">Nội dung câu hỏi & phân loại cơ bản</h3>
              </div>
              {loadingCatalog && <Loader2 size={16} className="animate-spin text-[#4557DB]" />}
            </div>

            <label className="mt-4 block text-xs font-semibold">
              Nội dung câu hỏi <span className="text-[#C94C5C]">*</span>
              <textarea
                value={questionText}
                onChange={(e) => setQuestionText(e.target.value)}
                rows={4}
                placeholder="VD: Giải thích sự khác biệt giữa Optimistic Locking và Pessimistic Locking trong cơ sở dữ liệu quan hệ..."
                className="mt-2 w-full rounded-xl border border-[#DFE6F5] p-3 text-sm font-normal leading-6 outline-none focus:border-[#4557DB]"
              />
            </label>

            <div className="mt-5 grid gap-5 lg:grid-cols-2">
              <div>
                <p className="mb-2 text-xs font-semibold">
                  Vị trí áp dụng <span className="text-[#C94C5C]">*</span> ({selectedPositionIds.length}{' '}
                  đã chọn)
                </p>
                <div className="flex max-h-40 flex-wrap gap-1.5 overflow-y-auto rounded-xl border border-[#E6EBF7] p-3">
                  {positions.map((pos) => {
                    const checked = selectedPositionIds.includes(pos.id);
                    return (
                      <button
                        key={pos.id}
                        type="button"
                        onClick={() =>
                          toggleId(pos.id, selectedPositionIds, setSelectedPositionIds)
                        }
                        className={`rounded-lg px-2.5 py-1.5 text-[11px] font-medium transition ${
                          checked
                            ? 'bg-[#4557DB] text-white'
                            : 'bg-[#F3F5FB] text-[#536280] hover:bg-[#E7ECFA]'
                        }`}
                      >
                        {pos.positionName}
                      </button>
                    );
                  })}
                  {!loadingCatalog && positions.length === 0 && (
                    <span className="text-xs text-[#8793AD]">Chưa có dữ liệu vị trí.</span>
                  )}
                </div>
              </div>

              <div>
                <p className="mb-2 text-xs font-semibold">
                  Chủ đề liên quan <span className="text-[#C94C5C]">*</span> ({selectedTopicIds.length}{' '}
                  đã chọn)
                </p>
                <div className="flex max-h-40 flex-wrap gap-1.5 overflow-y-auto rounded-xl border border-[#E6EBF7] p-3">
                  {topics.map((topic) => {
                    const checked = selectedTopicIds.includes(topic.id);
                    return (
                      <button
                        key={topic.id}
                        type="button"
                        onClick={() => toggleId(topic.id, selectedTopicIds, setSelectedTopicIds)}
                        className={`rounded-lg px-2.5 py-1.5 text-[11px] font-medium transition ${
                          checked
                            ? 'bg-[#228A96] text-white'
                            : 'bg-[#F3F5FB] text-[#536280] hover:bg-[#E7ECFA]'
                        }`}
                      >
                        {topic.topicName}
                      </button>
                    );
                  })}
                  {!loadingCatalog && topics.length === 0 && (
                    <span className="text-xs text-[#8793AD]">Chưa có dữ liệu chủ đề.</span>
                  )}
                </div>
              </div>
            </div>

            <div className="mt-5 flex flex-wrap gap-3">
              <PrimaryButton
                onClick={() => void handleSuggestMetadata()}
                disabled={suggesting || questionText.trim().length < 5}
              >
                {suggesting ? (
                  <Loader2 size={15} className="animate-spin" />
                ) : (
                  <Sparkles size={15} />
                )}
                Gợi ý phân loại bằng AI
              </PrimaryButton>
              <SecondaryButton
                onClick={() => void handleCheckDuplicates()}
                disabled={checkingDup || questionText.trim().length < 5}
              >
                {checkingDup ? (
                  <Loader2 size={15} className="animate-spin" />
                ) : (
                  <Search size={15} />
                )}
                Kiểm tra trùng lặp
              </SecondaryButton>
            </div>
          </Card>

          {/* Duplicate warning banner */}
          {duplicateResult && (
            <Card
              className={
                duplicateResult.hasDuplicateWarning
                  ? '!border-[#F1C98A] !bg-[#FFFBEE]'
                  : '!border-[#CBECE0] !bg-[#F4FCF8]'
              }
            >
              <div className="flex items-start gap-3">
                {duplicateResult.hasDuplicateWarning ? (
                  <AlertTriangle size={18} className="mt-0.5 shrink-0 text-[#B46E09]" />
                ) : (
                  <CheckCircle2 size={18} className="mt-0.5 shrink-0 text-[#168267]" />
                )}
                <div className="min-w-0 flex-1">
                  <h4 className="text-xs font-bold">
                    {duplicateResult.hasDuplicateWarning
                      ? `Cảnh báo khả năng trùng lặp (cao nhất ${(duplicateResult.highestSimilarity * 100).toFixed(1)}%)`
                      : 'Không phát hiện câu hỏi trùng lặp trong kho'}
                  </h4>
                  {duplicateResult.similarQuestions.length > 0 && (
                    <div className="mt-3 space-y-2">
                      {duplicateResult.similarQuestions.map((sim) => {
                        const simStatus = statusMeta(sim.reviewStatus);
                        return (
                          <div
                            key={sim.id}
                            className="rounded-xl border border-[#E6EBF7] bg-white p-3 text-xs"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <span className="font-semibold text-[#4557DB]">{sim.id}</span>
                              <div className="flex gap-1.5">
                                <Badge tone={sim.similarity >= 0.85 ? 'red' : 'amber'}>
                                  {(sim.similarity * 100).toFixed(1)}%
                                  {sim.similarityLevel
                                    ? ` · ${similarityLevelLabel(sim.similarityLevel)}`
                                    : ''}
                                </Badge>
                                <Badge tone={simStatus.tone}>{simStatus.label}</Badge>
                              </div>
                            </div>
                            <p className="mt-1.5 leading-5 text-[#3E4C6A]">{sim.questionText}</p>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            </Card>
          )}

          {/* Step 2: Editable Metadata */}
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <Badge tone="teal">Bước 2 / 3</Badge>
                <h3 className="mt-2 font-bold">Xác nhận & chỉnh sửa thông tin phân loại</h3>
                <p className="mt-1 text-xs text-[#8793AD]">
                  Kiểm tra và điều chỉnh thông tin phân loại trước khi gửi vào hàng chờ kiểm duyệt.
                </p>
              </div>
              {suggestedRaw && <Badge tone="green">Đã nhận gợi ý AI</Badge>}
            </div>

            <div className="mt-5 grid gap-4 md:grid-cols-3">
              <label className="text-xs font-semibold">
                Loại câu hỏi
                <select
                  value={questionType}
                  onChange={(e) => setQuestionType(e.target.value as QuestionType)}
                  className="mt-2 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2.5 text-xs font-normal outline-none focus:border-[#4557DB]"
                >
                  {QUESTION_TYPES.map((t) => (
                    <option key={t} value={t}>
                      {questionTypeLabel(t)}
                    </option>
                  ))}
                </select>
              </label>

              <label className="text-xs font-semibold">
                Độ khó
                <select
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value as Difficulty)}
                  className="mt-2 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2.5 text-xs font-normal outline-none focus:border-[#4557DB]"
                >
                  {DIFFICULTIES.map((d) => (
                    <option key={d} value={d}>
                      {difficultyMeta(d).label}
                    </option>
                  ))}
                </select>
              </label>

              <label className="text-xs font-semibold">
                Mức độ tư duy
                <select
                  value={cognitiveLevel}
                  onChange={(e) => setCognitiveLevel(e.target.value as CognitiveLevel)}
                  className="mt-2 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2.5 text-xs font-normal outline-none focus:border-[#4557DB]"
                >
                  {COGNITIVE_LEVELS.map((c) => (
                    <option key={c} value={c}>
                      {cognitiveLevelLabel(c)}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <div className="mt-4">
              <p className="mb-2 text-xs font-semibold">
                Cấp độ ứng viên phù hợp <span className="text-[#C94C5C]">*</span>
              </p>
              <div className="flex flex-wrap gap-2">
                {LEVELS.map((lv) => {
                  const active = applicableLevels.includes(lv);
                  return (
                    <button
                      key={lv}
                      type="button"
                      onClick={() => toggleLevel(lv)}
                      className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                        active
                          ? 'bg-[#4557DB] text-white'
                          : 'border border-[#DFE6F5] bg-white text-[#657493] hover:bg-[#F7F9FF]'
                      }`}
                    >
                      {experienceLevelLabel(lv)}
                    </button>
                  );
                })}
              </div>
            </div>

            <label className="mt-4 block text-xs font-semibold">
              Mục tiêu đánh giá
              <input
                value={intent}
                onChange={(e) => setIntent(e.target.value)}
                placeholder="VD: Kiểm tra hiểu biết về cơ chế xử lý đồng thời trong giao dịch SQL"
                className="mt-2 w-full rounded-xl border border-[#DFE6F5] px-3 py-2.5 text-xs font-normal outline-none focus:border-[#4557DB]"
              />
            </label>

            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <label className="text-xs font-semibold">
                Khái niệm cốt lõi <span className="text-[#C94C5C]">*</span> (phân tách bằng dấu phẩy
                hoặc xuống dòng)
                <textarea
                  value={coreConceptsText}
                  onChange={(e) => setCoreConceptsText(e.target.value)}
                  rows={3}
                  placeholder="optimistic locking, version column, pessimistic locking, deadlock..."
                  className="mt-2 w-full rounded-xl border border-[#DFE6F5] p-3 text-xs font-normal outline-none focus:border-[#4557DB]"
                />
              </label>

              <label className="text-xs font-semibold">
                Từ khóa kỳ vọng (phân tách bằng dấu phẩy hoặc xuống dòng)
                <textarea
                  value={expectedKeywordsText}
                  onChange={(e) => setExpectedKeywordsText(e.target.value)}
                  rows={3}
                  placeholder="SELECT FOR UPDATE, @Version, contention, rollback..."
                  className="mt-2 w-full rounded-xl border border-[#DFE6F5] p-3 text-xs font-normal outline-none focus:border-[#4557DB]"
                />
              </label>
            </div>

            <div className="mt-4 grid gap-4 md:grid-cols-2">
              <label className="text-xs font-semibold">
                Tiêu chí chấm điểm (mỗi tiêu chí một dòng)
                <textarea
                  value={rubricCriteriaText}
                  onChange={(e) => setRubricCriteriaText(e.target.value)}
                  rows={4}
                  placeholder="Giải thích chính xác cơ chế hoạt động của từng loại khóa&#10;Nêu được trade-off và tình huống áp dụng thực tế"
                  className="mt-2 w-full rounded-xl border border-[#DFE6F5] p-3 text-xs font-normal outline-none focus:border-[#4557DB]"
                />
              </label>

              <label className="text-xs font-semibold">
                Câu hỏi đào sâu gợi ý (mỗi câu một dòng)
                <textarea
                  value={followUpText}
                  onChange={(e) => setFollowUpText(e.target.value)}
                  rows={4}
                  placeholder="Nếu xảy ra xung đột phiên bản liên tục thì hệ thống nên xử lý retry thế nào?"
                  className="mt-2 w-full rounded-xl border border-[#DFE6F5] p-3 text-xs font-normal outline-none focus:border-[#4557DB]"
                />
              </label>
            </div>

            <label className="mt-4 block text-xs font-semibold">
              Dàn ý đáp án tham khảo
              <textarea
                value={answerOutline}
                onChange={(e) => setAnswerOutline(e.target.value)}
                rows={4}
                placeholder="Trình bày khái niệm, so sánh cơ chế khóa, phân tích ưu nhược điểm và ví dụ sử dụng..."
                className="mt-2 w-full rounded-xl border border-[#DFE6F5] p-3 text-xs font-normal leading-5 outline-none focus:border-[#4557DB]"
              />
            </label>

            {/* Step 3: Confirmation & Submit */}
            <div className="mt-5 rounded-xl border border-[#DFE6F5] bg-[#F8FAFF] p-4">
              <label className="flex cursor-pointer items-start gap-2.5 text-xs leading-5 text-[#2C3A5A]">
                <input
                  type="checkbox"
                  checked={confirmedCheck}
                  onChange={(e) => setConfirmedCheck(e.target.checked)}
                  className="mt-0.5 h-4 w-4 accent-[#4557DB]"
                />
                <span>
                  Tôi đã rà soát và xác nhận nội dung câu hỏi cùng thông tin phân loại trên trước khi
                  gửi vào hàng chờ kiểm duyệt.
                </span>
              </label>

              <div className="mt-4 flex flex-wrap justify-end gap-2">
                <PrimaryButton
                  onClick={() => void handleSubmit()}
                  disabled={submitting || !confirmedCheck}
                >
                  {submitting ? (
                    <Loader2 size={15} className="animate-spin" />
                  ) : (
                    <Send size={15} />
                  )}
                  Gửi câu hỏi đóng góp
                </PrimaryButton>
              </div>
            </div>
          </Card>
        </div>
      ) : (
        <Card className="!p-0 overflow-hidden">
          <div className="flex items-center justify-between border-b border-[#E9EDF7] p-5">
            <div>
              <h3 className="font-bold">Đóng góp của tôi</h3>
              <p className="mt-1 text-xs text-[#8793AD]">
                Theo dõi trạng thái kiểm duyệt và phản hồi từ quản trị viên.
              </p>
            </div>
            <SecondaryButton onClick={() => void loadMyContributions()} disabled={loadingMine}>
              <RefreshCw size={14} className={loadingMine ? 'animate-spin' : ''} /> Làm mới
            </SecondaryButton>
          </div>

          {loadingMine ? (
            <div className="flex items-center justify-center gap-2 py-14 text-xs text-[#657493]">
              <Loader2 size={16} className="animate-spin text-[#4557DB]" />
              Đang tải danh sách đóng góp...
            </div>
          ) : myContributions.length === 0 ? (
            <EmptyState
              icon={BookOpen}
              title="Bạn chưa đóng góp câu hỏi nào"
              description="Đóng góp câu hỏi phỏng vấn chất lượng để cộng đồng cùng luyện tập."
              action={
                <PrimaryButton onClick={() => setActiveTab('contribute')}>
                  Tạo đóng góp đầu tiên
                </PrimaryButton>
              }
            />
          ) : (
            <div className="divide-y divide-[#EDF0F8]">
              {myContributions.map((item) => {
                const status = statusMeta(item.status);
                const diff = difficultyMeta(item.difficulty);
                return (
                  <div key={item.id} className="p-5 hover:bg-[#FAFBFF]">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-[11px] font-semibold text-[#8793AD]">
                          {item.questionCode || `#${item.id}`}
                        </span>
                        <Badge tone={status.tone}>{status.label}</Badge>
                        <Badge tone={diff.tone}>{diff.label}</Badge>
                        <Badge tone="blue">{questionTypeLabel(item.questionType)}</Badge>
                      </div>
                      <span className="text-[11px] text-[#8793AD]">
                        {item.createdAt ? new Date(item.createdAt).toLocaleDateString('vi-VN') : '—'}
                      </span>
                    </div>

                    <p className="mt-2.5 text-sm font-semibold leading-6">{item.questionText}</p>

                    {(item.positionNames?.length || item.topicNames?.length) && (
                      <div className="mt-2.5 flex flex-wrap gap-1.5">
                        {item.positionNames?.map((name) => (
                          <Badge key={`pos-${name}`} tone="teal">
                            {name}
                          </Badge>
                        ))}
                        {item.topicNames?.map((name) => (
                          <Badge key={`top-${name}`} tone="gray">
                            {name}
                          </Badge>
                        ))}
                      </div>
                    )}

                    {item.reviewNotes && (
                      <div className="mt-3 rounded-xl bg-[#F8FAFF] p-3 text-xs text-[#4C5C7D]">
                        <b className="text-[#18223F]">Ghi chú kiểm duyệt:</b> {item.reviewNotes}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      )}
    </AppShell>
  );
}
