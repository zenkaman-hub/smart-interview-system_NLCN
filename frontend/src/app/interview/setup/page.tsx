'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock3,
  FileText,
  Info,
  Layers3,
  Loader2,
  Plus,
  RefreshCw,
  RotateCcw,
  Sparkles,
  Target,
  Trash2,
  UploadCloud,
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
  CvItem,
  Difficulty,
  ExperienceLevel,
  InterviewSessionDetail,
  InterviewTypeItem,
  PositionItem,
  QuestionType,
  SessionMode,
  TopicItem,
} from '@/lib/types';

const LEVELS: { value: ExperienceLevel; label: string }[] = [
  { value: 'INTERN', label: 'Intern' },
  { value: 'FRESHER', label: 'Fresher' },
  { value: 'JUNIOR', label: 'Junior' },
  { value: 'MIDDLE', label: 'Middle' },
  { value: 'SENIOR', label: 'Senior' },
];

const DIFFICULTIES: { value: Difficulty; label: string; hint: string }[] = [
  { value: 'EASY', label: 'Dễ', hint: 'Cơ bản' },
  { value: 'MEDIUM', label: 'Trung bình', hint: 'Vừa sức' },
  { value: 'HARD', label: 'Khó', hint: 'Thử thách' },
];

const QUESTION_TYPES: QuestionType[] = [
  'TECHNICAL',
  'BEHAVIORAL',
  'EXPERIENCE',
  'SCENARIO',
  'PROBLEM_SOLVING',
  'SYSTEM_DESIGN',
  'DEEP_DIVE',
];

const QUESTION_TYPE_LABELS: Record<QuestionType, string> = {
  TECHNICAL: 'Kỹ thuật chuyên môn',
  BEHAVIORAL: 'Hành vi & kỹ năng mềm',
  EXPERIENCE: 'Kinh nghiệm thực tế',
  SCENARIO: 'Xử lý tình huống',
  PROBLEM_SOLVING: 'Giải quyết vấn đề',
  SYSTEM_DESIGN: 'Thiết kế hệ thống',
  DEEP_DIVE: 'Đào sâu chuyên môn',
};

function formatLevelLabel(lv: ExperienceLevel): string {
  return LEVELS.find((item) => item.value === lv)?.label ?? lv;
}

function formatDifficultyLabel(diff: Difficulty): string {
  return DIFFICULTIES.find((item) => item.value === diff)?.label ?? diff;
}

function formatInterviewTypeFallback(code: string): string {
  switch (code.toUpperCase()) {
    case 'TECHNICAL':
      return 'Tập trung đánh giá kiến thức kỹ thuật và chuyên môn.';
    case 'BEHAVIORAL':
      return 'Đánh giá tư duy phối hợp, xử lý tình huống và hành vi.';
    case 'EXPERIENCE':
      return 'Khai thác dự án thực tế và kinh nghiệm làm việc đã qua.';
    case 'MIXED':
      return 'Kết hợp hài hòa giữa kỹ thuật, kinh nghiệm và tình huống.';
    default:
      return 'Luyện tập phỏng vấn theo cấu trúc tiêu chuẩn.';
  }
}

const QUESTION_COUNTS = [5, 7, 10, 15] as const;
const MAX_CUSTOM_QUESTIONS = 10;

interface CustomQuestionDraft {
  localId: string;
  questionText: string;
  topicName: string;
  questionType: QuestionType;
  difficulty: Difficulty;
  coreConceptsText: string;
  expectedKeywordsText: string;
  rubricCriteriaText: string;
  answerOutline: string;
  rubricOpen: boolean;
  aiSuggested: boolean;
  suggesting: boolean;
}

function createEmptyCustomQuestion(defaultDifficulty: Difficulty = 'MEDIUM'): CustomQuestionDraft {
  return {
    localId: `cq-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    questionText: '',
    topicName: '',
    questionType: 'TECHNICAL',
    difficulty: defaultDifficulty,
    coreConceptsText: '',
    expectedKeywordsText: '',
    rubricCriteriaText: '',
    answerOutline: '',
    rubricOpen: false,
    aiSuggested: false,
    suggesting: false,
  };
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

function extractCvSkills(profile?: Record<string, unknown> | null): string[] {
  const root = asRecord(profile);
  if (!root) return [];
  const parsedCv = asRecord(root.parsed_cv) || asRecord(root.parsedCv) || root;
  const normalized = asRecord(root.normalized_skills) || asRecord(root.normalizedSkills);
  const candidates = [
    ...toStringArray(normalized?.canonical_skills),
    ...toStringArray(normalized?.canonicalSkills),
    ...toStringArray(parsedCv.skills),
    ...toStringArray(parsedCv.programming_languages_and_tech),
    ...toStringArray(parsedCv.programmingLanguagesAndTech),
  ];
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of candidates) {
    const key = item.toLowerCase();
    if (!seen.has(key)) {
      seen.add(key);
      out.push(item);
    }
  }
  return out;
}

function formatFileSize(bytes: number): string {
  if (!bytes || bytes <= 0) return '—';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatShortDate(iso?: string): string {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '';
  return d.toLocaleDateString('vi-VN');
}

function interviewTypeIcon(code: string): string {
  switch (code.toUpperCase()) {
    case 'TECHNICAL':
      return '</>';
    case 'BEHAVIORAL':
      return '↗';
    case 'EXPERIENCE':
      return '◫';
    case 'MIXED':
      return '✦';
    default:
      return '◆';
  }
}

export default function InterviewSetupPage() {
  const router = useRouter();

  // Top-level session mode
  const [sessionMode, setSessionMode] = useState<SessionMode>('STANDARD');

  // Shared notifications & submission state
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [submitting, setSubmitting] = useState(false);

  // STANDARD mode catalog & data
  const [loadingInit, setLoadingInit] = useState(true);
  const [loadingTopics, setLoadingTopics] = useState(false);
  const [cvs, setCvs] = useState<CvItem[]>([]);
  const [positions, setPositions] = useState<PositionItem[]>([]);
  const [interviewTypes, setInterviewTypes] = useState<InterviewTypeItem[]>([]);
  const [topics, setTopics] = useState<TopicItem[]>([]);

  // STANDARD mode wizard state
  const [step, setStep] = useState<1 | 2 | 3>(1);
  const [selectedCvId, setSelectedCvId] = useState<number | null>(null);
  const [selectedPositionId, setSelectedPositionId] = useState<number | null>(null);
  const [level, setLevel] = useState<ExperienceLevel>('JUNIOR');
  const [jdText, setJdText] = useState('');
  const [selectedInterviewTypeId, setSelectedInterviewTypeId] = useState<number | null>(null);
  const [difficulty, setDifficulty] = useState<Difficulty>('MEDIUM');
  const [totalQuestions, setTotalQuestions] = useState<number>(10);
  const [autoTopicDistribution, setAutoTopicDistribution] = useState<boolean>(true);
  const [selectedTopicIds, setSelectedTopicIds] = useState<number[]>([]);
  const [pendingTopicQuery, setPendingTopicQuery] = useState<string | null>(null);

  // CV Upload modal state
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [uploadingCv, setUploadingCv] = useState(false);
  const [uploadError, setUploadError] = useState('');

  // CUSTOM mode (DEC-008) state
  const [customTitle, setCustomTitle] = useState('');
  const [customLevel, setCustomLevel] = useState<ExperienceLevel>('JUNIOR');
  const [customDifficulty, setCustomDifficulty] = useState<Difficulty>('MEDIUM');
  const [customQuestions, setCustomQuestions] = useState<CustomQuestionDraft[]>([
    createEmptyCustomQuestion('MEDIUM'),
  ]);

  // Read optional ?topic= query param safely on client
  useEffect(() => {
    if (typeof window === 'undefined') return;
    const params = new URLSearchParams(window.location.search);
    const topicParam = params.get('topic');
    if (topicParam && topicParam.trim()) {
      setPendingTopicQuery(topicParam.trim().toLowerCase());
    }
    const modeParam = params.get('mode');
    if (modeParam && modeParam.toUpperCase() === 'CUSTOM') {
      setSessionMode('CUSTOM');
    }
  }, []);

  const loadInitialData = useCallback(async () => {
    setLoadingInit(true);
    setError('');
    try {
      const [cvData, posData, typeData] = await Promise.all([
        apiClient.get<CvItem[]>('/cvs').catch(() => [] as CvItem[]),
        apiClient.get<PositionItem[]>('/catalog/positions'),
        apiClient.get<InterviewTypeItem[]>('/catalog/interview-types'),
      ]);

      const safeCvs = Array.isArray(cvData) ? cvData : [];
      const safePositions = Array.isArray(posData) ? posData : [];
      const safeTypes = Array.isArray(typeData) ? typeData : [];

      setCvs(safeCvs);
      setPositions(safePositions);
      setInterviewTypes(safeTypes);

      if (safePositions.length > 0) {
        setSelectedPositionId((prev) => prev ?? safePositions[0].id);
      }
      if (safeTypes.length > 0) {
        const mixed = safeTypes.find((t) => t.typeCode.toUpperCase() === 'MIXED');
        setSelectedInterviewTypeId((prev) => prev ?? (mixed ? mixed.id : safeTypes[0].id));
      }
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể tải danh mục vị trí và loại phỏng vấn từ máy chủ.'
      );
    } finally {
      setLoadingInit(false);
    }
  }, []);

  useEffect(() => {
    void loadInitialData();
  }, [loadInitialData]);

  // Fetch topics whenever selectedPositionId changes
  useEffect(() => {
    if (!selectedPositionId) {
      setTopics([]);
      return;
    }
    let cancelled = false;
    const fetchTopics = async () => {
      setLoadingTopics(true);
      try {
        const data = await apiClient.get<TopicItem[]>(
          `/catalog/topics?positionId=${selectedPositionId}`
        );
        if (cancelled) return;
        const list = Array.isArray(data) ? data : [];
        setTopics(list);

        if (pendingTopicQuery) {
          const matched = list.find(
            (t) =>
              t.topicName.toLowerCase() === pendingTopicQuery ||
              t.topicCode.toLowerCase() === pendingTopicQuery
          );
          if (matched) {
            setSelectedTopicIds([matched.id]);
            setAutoTopicDistribution(false);
            setPendingTopicQuery(null);
            return;
          }
        }

        // Keep only topic IDs valid for this position
        setSelectedTopicIds((prev) => prev.filter((id) => list.some((t) => t.id === id)));
      } catch {
        if (!cancelled) setTopics([]);
      } finally {
        if (!cancelled) setLoadingTopics(false);
      }
    };
    void fetchTopics();
    return () => {
      cancelled = true;
    };
  }, [selectedPositionId, pendingTopicQuery]);

  const selectedCv = useMemo(
    () => cvs.find((c) => c.id === selectedCvId) ?? null,
    [cvs, selectedCvId]
  );

  const selectedPosition = useMemo(
    () => positions.find((p) => p.id === selectedPositionId) ?? null,
    [positions, selectedPositionId]
  );

  const selectedInterviewType = useMemo(
    () => interviewTypes.find((t) => t.id === selectedInterviewTypeId) ?? null,
    [interviewTypes, selectedInterviewTypeId]
  );

  const selectedTopics = useMemo(
    () => topics.filter((t) => selectedTopicIds.includes(t.id)),
    [topics, selectedTopicIds]
  );

  const standardDuration = Math.round(totalQuestions * 1.8);
  const customDuration = Math.max(2, Math.round(customQuestions.length * 1.8));

  const toggleTopic = (topicId: number) => {
    setAutoTopicDistribution(false);
    setSelectedTopicIds((prev) =>
      prev.includes(topicId) ? prev.filter((id) => id !== topicId) : [...prev, topicId]
    );
  };

  const handleCvUpload = async (file: File) => {
    setUploadError('');
    const lower = file.name.toLowerCase();
    if (!lower.endsWith('.pdf') && !lower.endsWith('.docx')) {
      setUploadError('Chỉ hỗ trợ file định dạng .pdf hoặc .docx.');
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setUploadError('Dung lượng file vượt quá giới hạn 5MB.');
      return;
    }

    setUploadingCv(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const uploaded = await apiClient.upload<CvItem>('/cvs/upload', formData);
      setCvs((prev) => [uploaded, ...prev.filter((item) => item.id !== uploaded.id)]);
      setSelectedCvId(uploaded.id);
      setShowUploadModal(false);
      setNotice(`Đã tải lên và chọn CV "${uploaded.fileName}".`);
    } catch (err) {
      setUploadError(err instanceof ApiError ? err.message : 'Tải CV lên thất bại.');
    } finally {
      setUploadingCv(false);
    }
  };

  const handleStandardNext = () => {
    setError('');
    setNotice('');
    if (step === 1) {
      if (!selectedPositionId) {
        setError('Vui lòng chọn vị trí mục tiêu trước khi tiếp tục.');
        return;
      }
      setStep(2);
      return;
    }
    if (step === 2) {
      if (!selectedInterviewTypeId) {
        setError('Vui lòng chọn loại phỏng vấn.');
        return;
      }
      if (!autoTopicDistribution && selectedTopicIds.length === 0) {
        setError('Hãy chọn ít nhất một chủ đề hoặc bật chế độ AI tự động phân bổ.');
        return;
      }
      setStep(3);
    }
  };

  const handleResetStandardStep2 = () => {
    const mixed = interviewTypes.find((t) => t.typeCode.toUpperCase() === 'MIXED');
    if (mixed) setSelectedInterviewTypeId(mixed.id);
    setDifficulty('MEDIUM');
    setTotalQuestions(10);
    setAutoTopicDistribution(true);
    setSelectedTopicIds([]);
    setNotice('Đã khôi phục cấu hình đề xuất.');
  };

  const startCreatedSession = async (created: InterviewSessionDetail) => {
    const raw = created as InterviewSessionDetail & { id?: number };
    const sessionId = raw.sessionId ?? raw.id;
    if (!sessionId) {
      throw new Error('Không nhận được mã phiên phỏng vấn từ máy chủ.');
    }
    await apiClient.post<InterviewSessionDetail>(`/sessions/${sessionId}/start`);
    router.push(`/interview/room?sessionId=${sessionId}`);
  };

  const handleStartStandard = async () => {
    setError('');
    setNotice('');
    if (!selectedPositionId || !selectedInterviewTypeId) {
      setError('Thiếu thông tin vị trí hoặc loại phỏng vấn.');
      return;
    }
    if (!autoTopicDistribution && selectedTopicIds.length === 0) {
      setError('Vui lòng chọn ít nhất một chủ đề hoặc bật AI tự động phân bổ.');
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        sessionMode: 'STANDARD' as const,
        positionId: selectedPositionId,
        interviewTypeId: selectedInterviewTypeId,
        level,
        difficulty,
        totalQuestions,
        cvId: selectedCvId ?? undefined,
        topicIds: autoTopicDistribution ? undefined : selectedTopicIds,
        autoTopicDistribution,
        jdText: jdText.trim() || undefined,
      };
      const created = await apiClient.post<InterviewSessionDetail>('/sessions', payload);
      await startCreatedSession(created);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : 'Không thể khởi tạo buổi phỏng vấn lúc này.'
      );
      setSubmitting(false);
    }
  };

  // CUSTOM mode helpers
  const updateCustomQuestion = (
    localId: string,
    patch: Partial<CustomQuestionDraft>
  ) => {
    setCustomQuestions((prev) =>
      prev.map((q) => (q.localId === localId ? { ...q, ...patch } : q))
    );
  };

  const addCustomQuestion = () => {
    if (customQuestions.length >= MAX_CUSTOM_QUESTIONS) {
      setError(`Tối đa ${MAX_CUSTOM_QUESTIONS} câu hỏi trong một buổi phỏng vấn tự nhập.`);
      return;
    }
    setError('');
    setCustomQuestions((prev) => [...prev, createEmptyCustomQuestion(customDifficulty)]);
  };

  const removeCustomQuestion = (localId: string) => {
    if (customQuestions.length <= 1) return;
    setCustomQuestions((prev) => prev.filter((q) => q.localId !== localId));
  };

  const handleSuggestCustomRubric = async (item: CustomQuestionDraft) => {
    setError('');
    setNotice('');
    if (item.questionText.trim().length < 5) {
      setError('Vui lòng nhập nội dung câu hỏi ít nhất 5 ký tự trước khi dùng AI gợi ý Rubric.');
      return;
    }

    updateCustomQuestion(item.localId, { suggesting: true });
    try {
      const res = await apiClient.post<Record<string, unknown>>('/questions/suggest-metadata', {
        questionText: item.questionText.trim(),
      });
      const meta =
        asRecord(res?.suggested_metadata) ||
        asRecord(res?.suggestedMetadata) ||
        asRecord(res) ||
        {};

      const rawType = String(meta.question_type ?? meta.questionType ?? item.questionType) as QuestionType;
      const nextType: QuestionType = QUESTION_TYPES.includes(rawType)
        ? rawType
        : item.questionType;

      const rawDiff = String(meta.difficulty ?? item.difficulty) as Difficulty;
      const nextDiff: Difficulty = ['EASY', 'MEDIUM', 'HARD'].includes(rawDiff)
        ? rawDiff
        : item.difficulty;

      const concepts = toStringArray(meta.core_concepts ?? meta.coreConcepts);
      const keywords = toStringArray(meta.expected_keywords ?? meta.expectedKeywords);
      const rubric = toStringArray(meta.rubric_criteria ?? meta.rubricCriteria);
      const outline =
        typeof (meta.answer_outline ?? meta.answerOutline) === 'string'
          ? String(meta.answer_outline ?? meta.answerOutline)
          : '';

      updateCustomQuestion(item.localId, {
        questionType: nextType,
        difficulty: nextDiff,
        coreConceptsText: concepts.join(', '),
        expectedKeywordsText: keywords.join(', '),
        rubricCriteriaText: rubric.join('\n'),
        answerOutline: outline,
        rubricOpen: true,
        aiSuggested: true,
        suggesting: false,
      });
      setNotice('AI đã gợi ý Rubric cho câu hỏi. Bạn có thể chỉnh sửa trước khi bắt đầu.');
    } catch (err) {
      updateCustomQuestion(item.localId, { suggesting: false });
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể gọi AI gợi ý Rubric lúc này. Bạn vẫn có thể tự nhập thủ công.'
      );
    }
  };

  const handleStartCustom = async () => {
    setError('');
    setNotice('');

    if (customQuestions.length === 0 || customQuestions.length > MAX_CUSTOM_QUESTIONS) {
      setError(`Vui lòng nhập từ 1 đến ${MAX_CUSTOM_QUESTIONS} câu hỏi.`);
      return;
    }

    const invalidIndex = customQuestions.findIndex((q) => q.questionText.trim().length < 5);
    if (invalidIndex !== -1) {
      setError(`Câu hỏi #${invalidIndex + 1} cần có ít nhất 5 ký tự.`);
      return;
    }

    setSubmitting(true);
    try {
      const payload = {
        sessionMode: 'CUSTOM' as const,
        title: customTitle.trim() || undefined,
        level: customLevel,
        difficulty: customDifficulty,
        customQuestions: customQuestions.map((q) => ({
          questionText: q.questionText.trim(),
          questionType: q.questionType,
          difficulty: q.difficulty,
          topicName: q.topicName.trim() || undefined,
          coreConcepts: splitList(q.coreConceptsText),
          expectedKeywords: splitList(q.expectedKeywordsText),
          rubricCriteria: splitLines(q.rubricCriteriaText),
          answerOutline: q.answerOutline.trim() || undefined,
        })),
      };
      const created = await apiClient.post<InterviewSessionDetail>('/sessions', payload);
      await startCreatedSession(created);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : err instanceof Error
            ? err.message
            : 'Không thể khởi tạo buổi phỏng vấn tự nhập lúc này.'
      );
      setSubmitting(false);
    }
  };

  const distributionTopics = useMemo(() => {
    if (autoTopicDistribution) {
      return topics.slice(0, Math.min(4, topics.length));
    }
    return selectedTopics;
  }, [autoTopicDistribution, topics, selectedTopics]);

  return (
    <AppShell
      active="/interview/setup"
      title="Thiết lập buổi phỏng vấn"
      description="Tạo một buổi luyện tập phù hợp với mục tiêu nghề nghiệp của bạn."
    >
      <PageHeading
        title="Thiết lập buổi phỏng vấn"
        description="Chọn chế độ luyện tập từ ngân hàng câu hỏi chuẩn hoặc tự nhập bộ câu hỏi riêng với AI gợi ý tiêu chí chấm điểm."
      />

      {/* Top-level Mode Switcher */}
      <div className="mb-5 grid gap-3 sm:grid-cols-2">
        <button
          type="button"
          onClick={() => {
            setSessionMode('STANDARD');
            setError('');
            setNotice('');
          }}
          className={`flex items-start gap-3.5 rounded-2xl border p-4 text-left transition ${
            sessionMode === 'STANDARD'
              ? 'border-[#4557DB] bg-[#EEF1FF] shadow-sm'
              : 'border-[#DFE6F5] bg-white hover:border-[#B7C3F1]'
          }`}
        >
          <span
            className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl ${
              sessionMode === 'STANDARD'
                ? 'bg-[#4557DB] text-white'
                : 'bg-[#F0F3F8] text-[#657493]'
            }`}
          >
            <Layers3 size={19} />
          </span>
          <span className="min-w-0 flex-1">
            <span className="flex flex-wrap items-center gap-2">
              <b className="text-sm text-[#18223F]">Phỏng vấn chuẩn</b>
              <Badge tone={sessionMode === 'STANDARD' ? 'blue' : 'gray'}>Ngân hàng câu hỏi</Badge>
            </span>
            <small className="mt-1 block text-xs leading-5 text-[#657493]">
              AI chọn câu hỏi theo vị trí, cấp độ, chủ đề, CV và mô tả công việc (JD).
            </small>
          </span>
        </button>

        <button
          type="button"
          onClick={() => {
            setSessionMode('CUSTOM');
            setError('');
            setNotice('');
          }}
          className={`flex items-start gap-3.5 rounded-2xl border p-4 text-left transition ${
            sessionMode === 'CUSTOM'
              ? 'border-[#4557DB] bg-[#EEF1FF] shadow-sm'
              : 'border-[#DFE6F5] bg-white hover:border-[#B7C3F1]'
          }`}
        >
          <span
            className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl ${
              sessionMode === 'CUSTOM'
                ? 'bg-[#4557DB] text-white'
                : 'bg-[#F0F3F8] text-[#657493]'
            }`}
          >
            <Sparkles size={19} />
          </span>
          <span className="min-w-0 flex-1">
            <span className="flex flex-wrap items-center gap-2">
              <b className="text-sm text-[#18223F]">Tự nhập câu hỏi riêng</b>
              <Badge tone={sessionMode === 'CUSTOM' ? 'teal' : 'gray'}>Tự thiết kế</Badge>
            </span>
            <small className="mt-1 block text-xs leading-5 text-[#657493]">
              Tự tạo 1–10 câu hỏi ôn tập riêng, dùng AI gợi ý tiêu chí chấm điểm tức thì.
            </small>
          </span>
        </button>
      </div>

      {error && (
        <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-[#F3CDD2] bg-[#FFF0F1] px-4 py-3 text-xs text-[#C94C5C]">
          <AlertTriangle size={15} className="mt-0.5 shrink-0" />
          <span className="flex-1">{error}</span>
          <button type="button" onClick={() => setError('')} aria-label="Đóng lỗi">
            <X size={14} />
          </button>
        </div>
      )}

      {notice && (
        <div className="mb-4 flex items-start gap-2.5 rounded-xl border border-[#CBECE0] bg-[#E7F7F1] px-4 py-3 text-xs text-[#168267]">
          <CheckCircle2 size={15} className="mt-0.5 shrink-0" />
          <span className="flex-1">{notice}</span>
          <button type="button" onClick={() => setNotice('')} aria-label="Đóng thông báo">
            <X size={14} />
          </button>
        </div>
      )}

      {/* ==================== STANDARD MODE ==================== */}
      {sessionMode === 'STANDARD' && (
        <>
          <div className="mb-7 grid grid-cols-3 gap-3">
            {[
              { n: 1 as const, t: 'Hồ sơ & vị trí', s: 'CV, JD và mục tiêu' },
              { n: 2 as const, t: 'Cấu hình', s: 'Loại, độ khó & chủ đề' },
              { n: 3 as const, t: 'Kiểm tra', s: 'Xác nhận & bắt đầu' },
            ].map((x) => (
              <button
                key={x.n}
                type="button"
                onClick={() => {
                  if (x.n < step) setStep(x.n);
                }}
                className={`flex items-center gap-3 rounded-2xl border p-4 text-left transition ${
                  step === x.n
                    ? 'border-[#4557DB] bg-[#EEF1FF]'
                    : 'border-[#DFE6F5] bg-white'
                } ${x.n > step ? 'cursor-default' : 'hover:border-[#B7C3F1]'}`}
              >
                <span
                  className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl text-sm font-bold ${
                    x.n < step
                      ? 'bg-[#DDF5EC] text-[#168267]'
                      : step === x.n
                        ? 'bg-[#4557DB] text-white'
                        : 'bg-[#F0F3F8] text-[#8793AD]'
                  }`}
                >
                  {x.n < step ? <Check size={17} /> : `0${x.n}`}
                </span>
                <span>
                  <b className="block text-xs md:text-sm">{x.t}</b>
                  <small className="mt-1 hidden text-[11px] text-[#7B88A3] sm:block">{x.s}</small>
                </span>
              </button>
            ))}
          </div>

          {loadingInit ? (
            <Card>
              <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-center">
                <Loader2 size={26} className="animate-spin text-[#4557DB]" />
                <p className="text-xs font-medium text-[#657493]">
                  Đang tải danh mục vị trí, loại phỏng vấn và hồ sơ CV của bạn…
                </p>
              </div>
            </Card>
          ) : positions.length === 0 ? (
            <Card>
              <div className="flex min-h-[220px] flex-col items-center justify-center gap-3 text-center">
                <AlertTriangle size={24} className="text-[#C94C5C]" />
                <p className="text-sm font-bold">Chưa tải được danh mục vị trí phỏng vấn</p>
                <p className="max-w-md text-xs text-[#7B88A3]">
                  Không thể kết nối máy chủ để tải danh mục. Vui lòng thử lại sau giây lát.
                </p>
                <SecondaryButton onClick={() => void loadInitialData()}>
                  <RefreshCw size={14} /> Thử tải lại
                </SecondaryButton>
              </div>
            </Card>
          ) : (
            <>
              {/* STEP 1: CV, Position, Level, Optional JD */}
              {step === 1 && (
                <div className="grid gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(280px,1fr)]">
                  <div className="space-y-5">
                    <Card>
                      <div className="mb-4 flex items-start justify-between">
                        <div>
                          <h3 className="font-bold">
                            Chọn CV của bạn{' '}
                            <span className="text-xs font-normal text-[#8793AD]">
                              (không bắt buộc)
                            </span>
                          </h3>
                          <p className="mt-1 text-xs text-[#7B88A3]">
                            Dùng CV để AI cá nhân hóa câu hỏi theo kỹ năng và dự án thực tế.
                          </p>
                        </div>
                        <FileText className="text-[#4557DB]" size={20} />
                      </div>

                      <div className="grid gap-3 md:grid-cols-2">
                        {cvs.map((item) => {
                          const isSelected = selectedCvId === item.id;
                          const skills = extractCvSkills(item.parsedProfile).slice(0, 4);
                          return (
                            <button
                              key={item.id}
                              type="button"
                              onClick={() => setSelectedCvId(isSelected ? null : item.id)}
                              className={`rounded-xl border p-4 text-left transition ${
                                isSelected
                                  ? 'border-[#4557DB] bg-[#F6F7FF]'
                                  : 'border-[#DFE6F5] hover:border-[#B7C3F1]'
                              }`}
                            >
                              <div className="flex items-start gap-3">
                                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-[#FFF0F1] text-[#D45D6A]">
                                  <FileText size={19} />
                                </span>
                                <span className="min-w-0 flex-1">
                                  <b className="block truncate text-xs">{item.fileName}</b>
                                  <small className="mt-1 block text-[10px] text-[#8793AD]">
                                    {formatShortDate(item.createdAt)} ·{' '}
                                    {formatFileSize(item.fileSize)}
                                  </small>
                                </span>
                                {isSelected && (
                                  <CheckCircle2 size={17} className="shrink-0 text-[#4557DB]" />
                                )}
                              </div>
                              {skills.length > 0 && (
                                <div className="mt-3 flex flex-wrap gap-1.5">
                                  {skills.map((sk) => (
                                    <Badge key={sk} tone="teal">
                                      {sk}
                                    </Badge>
                                  ))}
                                </div>
                              )}
                              <p
                                className={`mt-3 text-[11px] ${
                                  item.parseStatus === 'PARSED'
                                    ? 'text-[#168267]'
                                    : item.parseStatus === 'FAILED'
                                      ? 'text-[#C94C5C]'
                                      : 'text-[#9B6B0B]'
                                }`}
                              >
                                {item.parseStatus === 'PARSED'
                                  ? 'Đã phân tích'
                                  : item.parseStatus === 'FAILED'
                                    ? 'Lỗi phân tích'
                                    : 'Đang chờ phân tích'}
                              </p>
                            </button>
                          );
                        })}

                        <button
                          type="button"
                          onClick={() => {
                            setUploadError('');
                            setShowUploadModal(true);
                          }}
                          className="flex min-h-[124px] flex-col items-center justify-center rounded-xl border border-dashed border-[#BFC9E6] bg-[#FAFBFF] p-4 text-center transition hover:border-[#4557DB] hover:bg-[#F6F7FF]"
                        >
                          <UploadCloud size={22} className="mb-2 text-[#4557DB]" />
                          <b className="text-xs">Tải CV mới lên</b>
                          <small className="mt-1 text-[10px] text-[#8793AD]">
                            PDF hoặc DOCX, tối đa 5MB
                          </small>
                        </button>
                      </div>

                      <p className="mt-3 text-[11px] text-[#8793AD]">
                        CV không bắt buộc. Nếu bỏ qua, buổi luyện tập vẫn được cá nhân hóa theo vị
                        trí, cấp độ và chủ đề.
                      </p>
                    </Card>

                    <Card>
                      <div className="mb-4">
                        <h3 className="font-bold">Vị trí mục tiêu & cấp độ</h3>
                        <p className="mt-1 text-xs text-[#7B88A3]">
                          Chọn vai trò bạn đang hướng đến và cấp độ kinh nghiệm hiện tại.
                        </p>
                      </div>

                      <label className="mb-2 block text-xs font-semibold">Vị trí IT</label>
                      <div className="relative">
                        <select
                          value={selectedPositionId ?? ''}
                          onChange={(e) => setSelectedPositionId(Number(e.target.value))}
                          className="w-full appearance-none rounded-xl border border-[#DFE6F5] bg-white px-4 py-3 pr-10 text-sm outline-none focus:border-[#4557DB]"
                        >
                          {positions.map((p) => (
                            <option key={p.id} value={p.id}>
                              {p.positionName}
                              {p.fieldName ? ` (${p.fieldName})` : ''}
                            </option>
                          ))}
                        </select>
                        <ChevronDown
                          size={16}
                          className="pointer-events-none absolute right-4 top-3.5 text-[#8793AD]"
                        />
                      </div>

                      <div className="mt-5">
                        <label className="mb-3 block text-xs font-semibold">
                          Cấp độ hiện tại
                        </label>
                        <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
                          {LEVELS.map((lv) => (
                            <button
                              key={lv.value}
                              type="button"
                              onClick={() => setLevel(lv.value)}
                              className={`rounded-xl border px-3 py-2.5 text-xs font-semibold transition ${
                                level === lv.value
                                  ? 'border-[#4557DB] bg-[#EEF1FF] text-[#4557DB]'
                                  : 'border-[#DFE6F5] text-[#657493] hover:bg-[#FAFBFF]'
                              }`}
                            >
                              {lv.label}
                            </button>
                          ))}
                        </div>
                      </div>

                      <div className="mt-5">
                        <label className="mb-2 block text-xs font-semibold">
                          Mô tả công việc — JD{' '}
                          <span className="font-normal text-[#8793AD]">(không bắt buộc)</span>
                        </label>
                        <textarea
                          value={jdText}
                          onChange={(e) => setJdText(e.target.value)}
                          rows={3}
                          placeholder="Dán đoạn mô tả công việc (Job Description) nếu bạn muốn AI ưu tiên câu hỏi sát với yêu cầu tuyển dụng..."
                          className="w-full resize-y rounded-xl border border-[#DFE6F5] bg-white p-3 text-xs leading-5 outline-none focus:border-[#4557DB]"
                        />
                      </div>
                    </Card>
                  </div>

                  <div className="space-y-4">
                    <Card className="sticky top-28">
                      <div className="mb-4 flex items-center gap-2">
                        <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#EEF1FF] text-[#4557DB]">
                          <Target size={18} />
                        </span>
                        <h3 className="font-bold">Tóm tắt lựa chọn</h3>
                      </div>
                      <div className="space-y-4 text-xs">
                        <div>
                          <p className="text-[#8793AD]">CV được chọn</p>
                          <p className="mt-1 font-semibold">
                            {selectedCv ? selectedCv.fileName : 'Chưa chọn CV'}
                          </p>
                        </div>
                        <div>
                          <p className="text-[#8793AD]">Vị trí mục tiêu</p>
                          <p className="mt-1 font-semibold">
                            {selectedPosition?.positionName || '—'}
                          </p>
                        </div>
                        <div>
                          <p className="text-[#8793AD]">Cấp độ</p>
                          <p className="mt-1 font-semibold">{formatLevelLabel(level)}</p>
                        </div>
                        <div>
                          <p className="text-[#8793AD]">Mô tả công việc (JD)</p>
                          <p className="mt-1 font-semibold">
                            {jdText.trim() ? `Đã nhập (${jdText.trim().length} ký tự)` : 'Không có'}
                          </p>
                        </div>
                      </div>
                      <div className="mt-5 rounded-xl bg-[#F7F9FF] p-3 text-[11px] leading-5 text-[#657493]">
                        <Sparkles size={14} className="mb-1 inline text-[#4557DB]" />{' '}
                        {selectedCv
                          ? 'Hệ thống sẽ ưu tiên câu hỏi khớp với kỹ năng và dự án trích xuất từ CV.'
                          : 'AI sẽ chọn câu hỏi từ ngân hàng câu hỏi theo vị trí, cấp độ và chủ đề bạn chọn.'}
                      </div>
                    </Card>
                  </div>
                </div>
              )}

              {/* STEP 2: Interview Type, Difficulty, Topics, Question Count */}
              {step === 2 && (
                <div className="grid gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(280px,1fr)]">
                  <div className="space-y-5">
                    <Card>
                      <h3 className="font-bold">Loại phỏng vấn</h3>
                      <p className="mb-4 mt-1 text-xs text-[#7B88A3]">
                        Chọn mục tiêu chính cho buổi luyện tập.
                      </p>
                      <div className="grid gap-3 sm:grid-cols-2">
                        {interviewTypes.map((t) => {
                          const active = selectedInterviewTypeId === t.id;
                          return (
                            <button
                              key={t.id}
                              type="button"
                              onClick={() => setSelectedInterviewTypeId(t.id)}
                              className={`rounded-xl border p-4 text-left transition ${
                                active
                                  ? 'border-[#4557DB] bg-[#F5F6FF] ring-1 ring-[#4557DB]/15'
                                  : 'border-[#DFE6F5] hover:border-[#B7C3F1]'
                              }`}
                            >
                              <span className="mb-3 grid h-9 w-9 place-items-center rounded-lg bg-[#EEF1FF] font-bold text-[#4557DB]">
                                {interviewTypeIcon(t.typeCode)}
                              </span>
                              <b className="text-sm">{t.typeName}</b>
                              <p className="mt-1 text-[11px] leading-5 text-[#7B88A3]">
                                {t.description || formatInterviewTypeFallback(t.typeCode)}
                              </p>
                            </button>
                          );
                        })}
                      </div>

                      <div className="mt-5">
                        <label className="mb-3 block text-xs font-semibold">Độ khó</label>
                        <div className="grid grid-cols-3 gap-2">
                          {DIFFICULTIES.map((d) => (
                            <button
                              key={d.value}
                              type="button"
                              onClick={() => setDifficulty(d.value)}
                              className={`rounded-xl border px-4 py-3 text-xs font-semibold transition ${
                                difficulty === d.value
                                  ? 'border-[#4557DB] bg-[#EEF1FF] text-[#4557DB]'
                                  : 'border-[#DFE6F5] text-[#657493] hover:bg-[#FAFBFF]'
                              }`}
                            >
                              {d.label}
                              <small className="mt-1 block font-normal text-[#8793AD]">
                                {d.hint}
                              </small>
                            </button>
                          ))}
                        </div>
                      </div>
                    </Card>

                    <Card>
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div>
                          <h3 className="font-bold">Chủ đề luyện tập</h3>
                          <p className="mt-1 text-xs text-[#7B88A3]">
                            Chọn chủ đề cụ thể hoặc để AI tự động cân bằng theo vị trí.
                          </p>
                        </div>
                        <div className="flex rounded-xl bg-[#F0F3F8] p-1">
                          {[
                            { v: true, t: 'AI tự động' },
                            { v: false, t: 'Tự chọn' },
                          ].map((x) => (
                            <button
                              key={x.t}
                              type="button"
                              onClick={() => setAutoTopicDistribution(x.v)}
                              className={`rounded-lg px-3 py-2 text-[11px] font-semibold transition ${
                                autoTopicDistribution === x.v
                                  ? 'bg-white text-[#4557DB] shadow-sm'
                                  : 'text-[#7B88A3]'
                              }`}
                            >
                              {x.t}
                            </button>
                          ))}
                        </div>
                      </div>

                      {loadingTopics ? (
                        <div className="mt-4 flex items-center gap-2 text-xs text-[#7B88A3]">
                          <Loader2 size={15} className="animate-spin text-[#4557DB]" />
                          Đang tải danh sách chủ đề theo vị trí…
                        </div>
                      ) : topics.length === 0 ? (
                        <p className="mt-4 rounded-xl bg-[#F7F9FF] p-3 text-xs text-[#657493]">
                          Chưa có chủ đề riêng cho vị trí này. Chế độ AI tự động sẽ chọn câu hỏi phù
                          hợp từ ngân hàng câu hỏi.
                        </p>
                      ) : (
                        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                          {topics.map((t) => {
                            const on = selectedTopicIds.includes(t.id);
                            return (
                              <button
                                key={t.id}
                                type="button"
                                onClick={() => toggleTopic(t.id)}
                                className={`rounded-xl border p-3 text-left transition ${
                                  on
                                    ? 'border-[#4557DB] bg-[#F5F6FF]'
                                    : 'border-[#DFE6F5] hover:border-[#B7C3F1]'
                                }`}
                              >
                                <div className="flex items-center justify-between">
                                  <span className="grid h-8 w-8 place-items-center rounded-lg bg-[#EEF1FF] text-[#4557DB]">
                                    <Layers3 size={16} />
                                  </span>
                                  {on && <CheckCircle2 size={16} className="text-[#4557DB]" />}
                                </div>
                                <b className="mt-3 block text-xs">{t.topicName}</b>
                                <small className="mt-1 block line-clamp-2 text-[10px] text-[#8793AD]">
                                  {t.description || t.category || t.topicCode}
                                </small>
                              </button>
                            );
                          })}
                        </div>
                      )}

                      {!autoTopicDistribution && selectedTopicIds.length === 0 && (
                        <p className="mt-3 text-xs text-[#C94C5C]">
                          Hãy chọn ít nhất một chủ đề hoặc chuyển sang chế độ AI tự động.
                        </p>
                      )}
                    </Card>

                    <Card>
                      <h3 className="font-bold">Số lượng câu hỏi</h3>
                      <p className="mb-4 mt-1 text-xs text-[#7B88A3]">
                        Thời lượng là ước tính và có thể thay đổi theo độ dài câu trả lời của bạn.
                      </p>
                      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                        {QUESTION_COUNTS.map((n) => (
                          <button
                            key={n}
                            type="button"
                            onClick={() => setTotalQuestions(n)}
                            className={`rounded-xl border p-4 text-left transition ${
                              totalQuestions === n
                                ? 'border-[#4557DB] bg-[#F5F6FF]'
                                : 'border-[#DFE6F5] hover:border-[#B7C3F1]'
                            }`}
                          >
                            <b className="text-xl">{n}</b>
                            <span className="mt-1 block text-[11px] text-[#7B88A3]">câu hỏi</span>
                            <span className="mt-3 flex items-center gap-1 text-[10px] text-[#657493]">
                              <Clock3 size={12} />
                              {Math.round(n * 1.8)} phút
                            </span>
                          </button>
                        ))}
                      </div>
                    </Card>
                  </div>

                  <div>
                    <Card className="sticky top-28">
                      <h3 className="font-bold">Tóm tắt buổi luyện</h3>
                      <div className="mt-4 space-y-4 text-xs">
                        {[
                          ['Vị trí', selectedPosition?.positionName || '—'],
                          ['Cấp độ', formatLevelLabel(level)],
                          ['Loại phỏng vấn', selectedInterviewType?.typeName || '—'],
                          ['Độ khó', formatDifficultyLabel(difficulty)],
                          ['Số câu hỏi', `${totalQuestions} câu`],
                          ['Thời lượng dự kiến', `Khoảng ${standardDuration} phút`],
                        ].map(([k, v]) => (
                          <div key={k} className="flex justify-between gap-3">
                            <span className="text-[#8793AD]">{k}</span>
                            <b className="text-right">{v}</b>
                          </div>
                        ))}
                      </div>
                      <div className="mt-5 border-t border-[#E9EDF7] pt-4">
                        <p className="mb-2 text-[11px] text-[#8793AD]">
                          Chủ đề{' '}
                          {autoTopicDistribution
                            ? 'do AI tự động phân bổ'
                            : `đã chọn (${selectedTopics.length})`}
                        </p>
                        <div className="flex flex-wrap gap-1.5">
                          {distributionTopics.length > 0 ? (
                            distributionTopics.map((t) => <Badge key={t.id}>{t.topicName}</Badge>)
                          ) : (
                            <Badge tone="gray">Tự động theo vị trí</Badge>
                          )}
                        </div>
                      </div>
                    </Card>
                  </div>
                </div>
              )}

              {/* STEP 3: Review & Start */}
              {step === 3 && (
                <div className="space-y-5">
                  <Card className="bg-gradient-to-r from-[#F1F3FF] to-white">
                    <div className="flex flex-wrap items-center justify-between gap-4">
                      <div>
                        <Badge tone="blue">Cấu hình buổi phỏng vấn đã sẵn sàng</Badge>
                        <h3 className="mt-3 text-xl font-extrabold text-[#18223F]">
                          {selectedPosition?.positionName} · {formatLevelLabel(level)}
                        </h3>
                        <p className="mt-1 text-sm text-[#657493]">
                          {selectedInterviewType?.typeName} · {formatDifficultyLabel(difficulty)} ·{' '}
                          {totalQuestions} câu · khoảng {standardDuration} phút
                        </p>
                      </div>
                      <div className="grid h-14 w-14 place-items-center rounded-2xl bg-white text-[#4557DB] shadow-sm">
                        <Sparkles size={25} />
                      </div>
                    </div>
                  </Card>

                  <div className="grid gap-5 lg:grid-cols-2">
                    <Card>
                      <h3 className="font-bold">Phân bố chủ đề dự kiến</h3>
                      <p className="mt-1 text-xs text-[#7B88A3]">
                        Tổng số câu hỏi chính của buổi phỏng vấn là {totalQuestions} câu.
                      </p>
                      {distributionTopics.length > 0 ? (
                        <div className="mt-5 space-y-4">
                          {distributionTopics.map((t, i, arr) => {
                            const countForTopic =
                              Math.floor(totalQuestions / arr.length) +
                              (i < totalQuestions % arr.length ? 1 : 0);
                            return (
                              <div key={t.id}>
                                <div className="mb-2 flex justify-between text-xs">
                                  <span>{t.topicName}</span>
                                  <b>{countForTopic} câu</b>
                                </div>
                                <div className="h-2 overflow-hidden rounded-full bg-[#EEF1FF]">
                                  <div
                                    className="h-full rounded-full bg-[#4557DB]"
                                    style={{ width: `${(countForTopic / totalQuestions) * 100}%` }}
                                  />
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      ) : (
                        <p className="mt-4 rounded-xl bg-[#F7F9FF] p-3 text-xs text-[#657493]">
                          Hệ thống sẽ tự động phân bố {totalQuestions} câu hỏi phù hợp nhất theo vị
                          trí {selectedPosition?.positionName}.
                        </p>
                      )}
                    </Card>

                    <Card>
                      <h3 className="font-bold">Cá nhân hóa & cơ chế lựa chọn</h3>
                      <div className="mt-4 space-y-3">
                        <div className="rounded-xl bg-[#F7F9FF] p-4">
                          <p className="flex items-center gap-2 text-xs font-bold">
                            <Sparkles size={15} className="text-[#4557DB]" /> Cá nhân hóa theo hồ sơ
                          </p>
                          <p className="mt-2 text-xs leading-5 text-[#657493]">
                            {selectedCv
                              ? `Sử dụng CV "${selectedCv.fileName}" để ưu tiên câu hỏi khớp với kỹ năng và dự án của bạn.`
                              : 'Không sử dụng CV. Bộ câu hỏi sẽ được tối ưu theo vị trí, cấp độ và chủ đề đã chọn.'}
                          </p>
                          {jdText.trim() && (
                            <p className="mt-2 text-xs leading-5 text-[#4557DB]">
                              Đã đính kèm JD ({jdText.trim().length} ký tự) để ưu tiên ngữ cảnh tuyển
                              dụng.
                            </p>
                          )}
                        </div>
                        <div className="flex gap-3 text-xs leading-5 text-[#657493]">
                          <span className="mt-0.5 text-[#4557DB]">
                            <CheckCircle2 size={16} />
                          </span>
                          <span>
                            <b className="text-[#18223F]">Ngân hàng câu hỏi chuẩn:</b> Các câu hỏi đã
                            được kiểm duyệt, đi kèm tiêu chí chấm điểm và câu hỏi đào sâu.
                          </span>
                        </div>
                        <div className="flex gap-3 text-xs leading-5 text-[#657493]">
                          <span className="mt-0.5 text-[#228A96]">
                            <Sparkles size={16} />
                          </span>
                          <span>
                            <b className="text-[#18223F]">Không hiển thị điểm trong phòng thi:</b>{' '}
                            Báo cáo chi tiết 3 khối (Nội dung, Giọng nói, Giao tiếp) sẽ xuất hiện
                            ngay sau khi kết thúc.
                          </span>
                        </div>
                      </div>
                    </Card>
                  </div>
                </div>
              )}

              {/* Sticky Footer Actions for STANDARD */}
              <div className="sticky bottom-3 z-10 mt-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#DFE6F5] bg-white/95 p-3 shadow-lg shadow-[#26376D]/5 backdrop-blur">
                <SecondaryButton
                  onClick={() =>
                    step === 1
                      ? router.push('/dashboard')
                      : setStep((prev) => (prev === 3 ? 2 : 1))
                  }
                  disabled={submitting}
                >
                  <ArrowLeft size={15} />
                  {step === 1 ? 'Hủy' : 'Quay lại'}
                </SecondaryButton>

                <div className="flex items-center gap-2">
                  {step === 2 && (
                    <SecondaryButton onClick={handleResetStandardStep2} disabled={submitting}>
                      <RotateCcw size={14} /> Đặt lại
                    </SecondaryButton>
                  )}

                  {step < 3 ? (
                    <PrimaryButton onClick={handleStandardNext}>
                      Tiếp tục <ArrowRight size={15} />
                    </PrimaryButton>
                  ) : (
                    <PrimaryButton onClick={() => void handleStartStandard()} disabled={submitting}>
                      {submitting ? (
                        <>
                          <Loader2 size={15} className="animate-spin" /> Đang tạo buổi phỏng vấn…
                        </>
                      ) : (
                        <>
                          Bắt đầu phỏng vấn <ArrowRight size={15} />
                        </>
                      )}
                    </PrimaryButton>
                  )}
                </div>
              </div>
            </>
          )}
        </>
      )}

      {/* ==================== CUSTOM MODE (DEC-008) ==================== */}
      {sessionMode === 'CUSTOM' && (
        <div className="space-y-5">
          <div className="flex items-start gap-3 rounded-2xl border border-[#CFE4FF] bg-[#F2F7FF] p-3.5 text-xs leading-5 text-[#294980]">
            <Info size={16} className="mt-0.5 shrink-0 text-[#4557DB]" />
            <p>
              <b className="text-[#18223F]">Câu hỏi riêng tư:</b> Bộ câu hỏi bạn nhập chỉ dùng cho
              buổi luyện tập này và không đưa vào ngân hàng câu hỏi chung.
            </p>
          </div>

          <div className="grid gap-5 xl:grid-cols-[minmax(0,2fr)_minmax(280px,1fr)]">
            <div className="space-y-5">
              {/* Custom session info */}
              <Card>
                <h3 className="font-bold">Thông tin buổi phỏng vấn tự nhập</h3>
                <p className="mt-1 text-xs text-[#7B88A3]">
                  Đặt tiêu đề dễ nhớ và chọn cấp độ / độ khó chung cho buổi luyện tập.
                </p>

                <label className="mt-4 block text-xs font-semibold">
                  Tiêu đề buổi phỏng vấn
                  <input
                    value={customTitle}
                    onChange={(e) => setCustomTitle(e.target.value)}
                    placeholder="VD: Ôn tập phỏng vấn Backend Java — Vòng Technical"
                    className="mt-2 w-full rounded-xl border border-[#DFE6F5] bg-white px-4 py-2.5 text-sm font-normal outline-none focus:border-[#4557DB]"
                  />
                </label>

                <div className="mt-5">
                  <label className="mb-2.5 block text-xs font-semibold">Cấp độ mục tiêu</label>
                  <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
                    {LEVELS.map((lv) => (
                      <button
                        key={lv.value}
                        type="button"
                        onClick={() => setCustomLevel(lv.value)}
                        className={`rounded-xl border px-3 py-2.5 text-xs font-semibold transition ${
                          customLevel === lv.value
                            ? 'border-[#4557DB] bg-[#EEF1FF] text-[#4557DB]'
                            : 'border-[#DFE6F5] text-[#657493] hover:bg-[#FAFBFF]'
                        }`}
                      >
                        {lv.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="mt-5">
                  <label className="mb-2.5 block text-xs font-semibold">Độ khó chung</label>
                  <div className="grid grid-cols-3 gap-2">
                    {DIFFICULTIES.map((d) => (
                      <button
                        key={d.value}
                        type="button"
                        onClick={() => setCustomDifficulty(d.value)}
                        className={`rounded-xl border px-4 py-2.5 text-xs font-semibold transition ${
                          customDifficulty === d.value
                            ? 'border-[#4557DB] bg-[#EEF1FF] text-[#4557DB]'
                            : 'border-[#DFE6F5] text-[#657493] hover:bg-[#FAFBFF]'
                        }`}
                      >
                        {d.label}
                        <small className="mt-0.5 block font-normal text-[#8793AD]">{d.hint}</small>
                      </button>
                    ))}
                  </div>
                </div>
              </Card>

              {/* Custom Questions List */}
              <div className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-bold">
                      Danh sách câu hỏi ({customQuestions.length}/{MAX_CUSTOM_QUESTIONS})
                    </h3>
                    <p className="text-xs text-[#7B88A3]">
                      Nhập câu hỏi và nhấn &ldquo;AI gợi ý Rubric&rdquo; để AI điền nhanh tiêu chí
                      chấm điểm.
                    </p>
                  </div>
                  <SecondaryButton
                    onClick={addCustomQuestion}
                    disabled={customQuestions.length >= MAX_CUSTOM_QUESTIONS}
                  >
                    <Plus size={15} /> Thêm câu hỏi
                  </SecondaryButton>
                </div>

                {customQuestions.map((q, idx) => (
                  <Card key={q.localId}>
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="grid h-7 w-7 place-items-center rounded-lg bg-[#EEF1FF] text-xs font-bold text-[#4557DB]">
                          {String(idx + 1).padStart(2, '0')}
                        </span>
                        <span className="text-xs font-bold">Câu hỏi #{idx + 1}</span>
                        {q.aiSuggested && <Badge tone="green">Đã gợi ý AI</Badge>}
                      </div>

                      <div className="flex items-center gap-2">
                        <SecondaryButton
                          onClick={() => void handleSuggestCustomRubric(q)}
                          disabled={q.suggesting || q.questionText.trim().length < 5}
                          className="!min-h-8 !px-3 !py-1.5 !text-xs"
                        >
                          {q.suggesting ? (
                            <Loader2 size={13} className="animate-spin" />
                          ) : (
                            <Sparkles size={13} className="text-[#4557DB]" />
                          )}
                          AI gợi ý Rubric
                        </SecondaryButton>

                        {customQuestions.length > 1 && (
                          <button
                            type="button"
                            onClick={() => removeCustomQuestion(q.localId)}
                            title="Xóa câu hỏi"
                            aria-label={`Xóa câu hỏi ${idx + 1}`}
                            className="grid h-8 w-8 place-items-center rounded-lg border border-[#F0D6D9] text-[#C94C5C] transition hover:bg-[#FFF0F1]"
                          >
                            <Trash2 size={14} />
                          </button>
                        )}
                      </div>
                    </div>

                    <div className="mt-4 space-y-3">
                      <label className="block text-xs font-semibold">
                        Nội dung câu hỏi <span className="text-[#C94C5C]">*</span>
                        <textarea
                          value={q.questionText}
                          onChange={(e) =>
                            updateCustomQuestion(q.localId, { questionText: e.target.value })
                          }
                          rows={3}
                          placeholder="VD: Hãy giải thích cách hoạt động của Database Indexing và khi nào nên tránh dùng index?"
                          className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white p-3 text-sm font-normal leading-6 outline-none focus:border-[#4557DB]"
                        />
                      </label>

                      <div className="grid gap-3 sm:grid-cols-3">
                        <label className="text-xs font-semibold">
                          Chủ đề (tùy chọn)
                          <input
                            value={q.topicName}
                            onChange={(e) =>
                              updateCustomQuestion(q.localId, { topicName: e.target.value })
                            }
                            placeholder="VD: Database, OOP..."
                            className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs font-normal outline-none focus:border-[#4557DB]"
                          />
                        </label>

                        <label className="text-xs font-semibold">
                          Loại câu hỏi
                          <select
                            value={q.questionType}
                            onChange={(e) =>
                              updateCustomQuestion(q.localId, {
                                questionType: e.target.value as QuestionType,
                              })
                            }
                            className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs font-normal outline-none focus:border-[#4557DB]"
                          >
                            {QUESTION_TYPES.map((t) => (
                              <option key={t} value={t}>
                                {QUESTION_TYPE_LABELS[t]}
                              </option>
                            ))}
                          </select>
                        </label>

                        <label className="text-xs font-semibold">
                          Độ khó câu hỏi
                          <select
                            value={q.difficulty}
                            onChange={(e) =>
                              updateCustomQuestion(q.localId, {
                                difficulty: e.target.value as Difficulty,
                              })
                            }
                            className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs font-normal outline-none focus:border-[#4557DB]"
                          >
                            {DIFFICULTIES.map((d) => (
                              <option key={d.value} value={d.value}>
                                {d.label}
                              </option>
                            ))}
                          </select>
                        </label>
                      </div>

                      <button
                        type="button"
                        onClick={() =>
                          updateCustomQuestion(q.localId, { rubricOpen: !q.rubricOpen })
                        }
                        className="flex items-center gap-1.5 text-xs font-semibold text-[#4557DB] hover:underline"
                      >
                        {q.rubricOpen ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                        {q.rubricOpen
                          ? 'Ẩn tiêu chí chấm điểm & dàn ý đáp án'
                          : 'Chỉnh sửa tiêu chí chấm điểm, khái niệm cốt lõi & dàn ý đáp án'}
                      </button>

                      {q.rubricOpen && (
                        <div className="space-y-3 rounded-xl border border-[#E6EBF7] bg-[#F8FAFF] p-4">
                          <div className="grid gap-3 md:grid-cols-2">
                            <label className="text-xs font-semibold">
                              Khái niệm cốt lõi (cách nhau bởi dấu phẩy)
                              <textarea
                                value={q.coreConceptsText}
                                onChange={(e) =>
                                  updateCustomQuestion(q.localId, {
                                    coreConceptsText: e.target.value,
                                  })
                                }
                                rows={2}
                                placeholder="B-Tree index, write overhead, cardinality..."
                                className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white p-2.5 text-xs font-normal outline-none focus:border-[#4557DB]"
                              />
                            </label>

                            <label className="text-xs font-semibold">
                              Từ khóa kỳ vọng (cách nhau bởi dấu phẩy)
                              <textarea
                                value={q.expectedKeywordsText}
                                onChange={(e) =>
                                  updateCustomQuestion(q.localId, {
                                    expectedKeywordsText: e.target.value,
                                  })
                                }
                                rows={2}
                                placeholder="EXPLAIN, composite index, full table scan..."
                                className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white p-2.5 text-xs font-normal outline-none focus:border-[#4557DB]"
                              />
                            </label>
                          </div>

                          <label className="block text-xs font-semibold">
                            Tiêu chí chấm điểm (mỗi tiêu chí một dòng)
                            <textarea
                              value={q.rubricCriteriaText}
                              onChange={(e) =>
                                updateCustomQuestion(q.localId, {
                                  rubricCriteriaText: e.target.value,
                                })
                              }
                              rows={3}
                              placeholder={
                                'Giải thích rõ cấu trúc dữ liệu của index\nPhân tích được trade-off giữa đọc và ghi'
                              }
                              className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white p-2.5 text-xs font-normal outline-none focus:border-[#4557DB]"
                            />
                          </label>

                          <label className="block text-xs font-semibold">
                            Dàn ý đáp án tham khảo
                            <textarea
                              value={q.answerOutline}
                              onChange={(e) =>
                                updateCustomQuestion(q.localId, {
                                  answerOutline: e.target.value,
                                })
                              }
                              rows={3}
                              placeholder="Tóm tắt các ý chính mà câu trả lời tốt nên đề cập..."
                              className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white p-2.5 text-xs font-normal leading-5 outline-none focus:border-[#4557DB]"
                            />
                          </label>
                        </div>
                      )}
                    </div>
                  </Card>
                ))}
              </div>
            </div>

            {/* Sticky summary for CUSTOM mode */}
            <div>
              <Card className="sticky top-28">
                <div className="mb-4 flex items-center gap-2">
                  <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#E8F7F7] text-[#228A96]">
                    <Sparkles size={18} />
                  </span>
                  <h3 className="font-bold">Tóm tắt buổi tự nhập</h3>
                </div>

                <div className="space-y-3.5 text-xs">
                  <div className="flex justify-between gap-3">
                    <span className="text-[#8793AD]">Tiêu đề</span>
                    <b className="max-w-[160px] truncate text-right">
                      {customTitle.trim() || 'Buổi tự nhập'}
                    </b>
                  </div>
                  <div className="flex justify-between gap-3">
                    <span className="text-[#8793AD]">Cấp độ</span>
                    <b>{formatLevelLabel(customLevel)}</b>
                  </div>
                  <div className="flex justify-between gap-3">
                    <span className="text-[#8793AD]">Độ khó</span>
                    <b>{formatDifficultyLabel(customDifficulty)}</b>
                  </div>
                  <div className="flex justify-between gap-3">
                    <span className="text-[#8793AD]">Số câu hỏi</span>
                    <b>
                      {customQuestions.length} / {MAX_CUSTOM_QUESTIONS} câu
                    </b>
                  </div>
                  <div className="flex justify-between gap-3">
                    <span className="text-[#8793AD]">Đã có gợi ý AI</span>
                    <b>
                      {customQuestions.filter((q) => q.aiSuggested).length} /{' '}
                      {customQuestions.length}
                    </b>
                  </div>
                  <div className="flex justify-between gap-3">
                    <span className="text-[#8793AD]">Thời lượng dự kiến</span>
                    <b>Khoảng {customDuration} phút</b>
                  </div>
                </div>

                <div className="mt-5 rounded-xl bg-[#F7F9FF] p-3 text-[11px] leading-5 text-[#657493]">
                  Mẹo: Nhấn <b>AI gợi ý Rubric</b> ở từng câu hỏi để AI tự động tạo tiêu chí chấm
                  điểm chi tiết trước khi vào phòng phỏng vấn.
                </div>
              </Card>
            </div>
          </div>

          {/* Sticky Footer Actions for CUSTOM */}
          <div className="sticky bottom-3 z-10 mt-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#DFE6F5] bg-white/95 p-3 shadow-lg shadow-[#26376D]/5 backdrop-blur">
            <SecondaryButton onClick={() => router.push('/dashboard')} disabled={submitting}>
              <ArrowLeft size={15} /> Hủy
            </SecondaryButton>

            <PrimaryButton onClick={() => void handleStartCustom()} disabled={submitting}>
              {submitting ? (
                <>
                  <Loader2 size={15} className="animate-spin" /> Đang khởi tạo…
                </>
              ) : (
                <>
                  Bắt đầu phỏng vấn <ArrowRight size={15} />
                </>
              )}
            </PrimaryButton>
          </div>
        </div>
      )}

      {/* ==================== CV UPLOAD MODAL ==================== */}
      {showUploadModal && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-[#101A35]/35 p-4">
          <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-lg font-bold">Tải CV lên</h3>
                <p className="mt-1 text-xs text-[#7B88A3]">
                  Chọn file PDF hoặc DOCX (tối đa 5MB). Hệ thống sẽ tự động phân tích kỹ năng để cá
                  nhân hóa buổi phỏng vấn.
                </p>
              </div>
              <button
                type="button"
                onClick={() => !uploadingCv && setShowUploadModal(false)}
                aria-label="Đóng"
                className="rounded-lg p-1 text-[#8793AD] hover:bg-[#F3F5FA]"
              >
                <X size={20} />
              </button>
            </div>

            {uploadError && (
              <div className="mt-4 flex items-start gap-2 rounded-xl border border-[#F3CDD2] bg-[#FFF0F1] p-3 text-xs text-[#C94C5C]">
                <AlertTriangle size={15} className="mt-0.5 shrink-0" />
                <span>{uploadError}</span>
              </div>
            )}

            <label
              className={`mt-5 flex flex-col items-center rounded-xl border border-dashed border-[#BFC9E6] bg-[#FAFBFF] px-5 py-8 text-center transition ${
                uploadingCv
                  ? 'cursor-wait opacity-70'
                  : 'cursor-pointer hover:border-[#4557DB] hover:bg-[#F6F7FF]'
              }`}
            >
              {uploadingCv ? (
                <>
                  <Loader2 size={28} className="mb-2 animate-spin text-[#4557DB]" />
                  <b className="text-sm">Đang tải lên và phân tích CV…</b>
                  <span className="mt-1 text-xs text-[#8793AD]">Vui lòng đợi trong giây lát</span>
                </>
              ) : (
                <>
                  <UploadCloud size={28} className="mb-2 text-[#4557DB]" />
                  <b className="text-sm">Chọn file PDF hoặc DOCX</b>
                  <span className="mt-1 text-xs text-[#8793AD]">
                    Dung lượng tối đa 5MB · Tự động lưu vào CV của tôi
                  </span>
                </>
              )}
              <input
                type="file"
                accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                disabled={uploadingCv}
                className="sr-only"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) void handleCvUpload(file);
                  e.target.value = '';
                }}
              />
            </label>

            <div className="mt-5 flex justify-end">
              <SecondaryButton
                onClick={() => setShowUploadModal(false)}
                disabled={uploadingCv}
              >
                Đóng
              </SecondaryButton>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
