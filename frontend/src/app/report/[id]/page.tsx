'use client';

import { useCallback, useEffect, useRef, useState } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  AudioLines,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Lightbulb,
  Loader2,
  MessageSquare,
  MessageSquareText,
  Printer,
  RefreshCw,
  Sparkles,
  Target,
  Volume2,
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
import { ApiError, apiClient, getAccessToken } from '@/lib/apiClient';
import type {
  ConceptCheck,
  DeliveryMetrics,
  ReportQuestionItem,
  SessionReportResponse,
} from '@/lib/types';

function formatDuration(seconds?: number | null): string {
  if (seconds == null || Number.isNaN(seconds) || seconds <= 0) return '—';
  const total = Math.round(seconds);
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  if (mins >= 60) {
    const hrs = Math.floor(mins / 60);
    const remMins = mins % 60;
    return `${hrs}h ${remMins}m`;
  }
  return `${mins}m ${String(secs).padStart(2, '0')}s`;
}

function formatDateTime(iso?: string | null): string {
  if (!iso) return '—';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function formatScoreBadge(score: number): {
  label: string;
  tone: 'green' | 'teal' | 'amber' | 'red';
} {
  if (score >= 85) return { label: 'Xuất sắc', tone: 'green' };
  if (score >= 70) return { label: 'Khá tốt', tone: 'teal' };
  if (score >= 55) return { label: 'Trung bình', tone: 'amber' };
  return { label: 'Cần cải thiện', tone: 'red' };
}

function conceptMeta(status: ConceptCheck['status']): {
  label: string;
  tone: 'green' | 'amber' | 'red';
} {
  if (status === 'COVERED') return { label: 'Đã nêu đủ', tone: 'green' };
  if (status === 'PARTIAL') return { label: 'Nêu một phần', tone: 'amber' };
  return { label: 'Còn thiếu', tone: 'red' };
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

function gateDecisionLabel(decision: string): string {
  switch (decision.toUpperCase()) {
    case 'REJECT':
    case 'FAIL':
    case 'FAILED':
      return 'Chưa đạt kiểm tra ban đầu';
    case 'EMPTY':
      return 'Chưa ghi nhận nội dung trả lời';
    case 'WARN':
    case 'WARNING':
    case 'LOW_QUALITY':
      return 'Lưu ý về nội dung trả lời';
    default:
      return 'Lưu ý kiểm tra ban đầu';
  }
}

function formatRatioPercent(value?: number | null): string {
  if (value == null || Number.isNaN(value)) return '—';
  const pct = value <= 1 ? value * 100 : value;
  return `${pct.toFixed(1)}%`;
}

function formatNumber(value?: number | null, digits = 1, unit = ''): string {
  if (value == null || Number.isNaN(value)) return '—';
  return `${Number(value).toFixed(digits)}${unit}`;
}

function buildAudioFetchUrl(audioUrl: string): string {
  if (/^https?:\/\//i.test(audioUrl)) return audioUrl;
  const base = apiClient.baseUrl.replace(/\/$/, '');
  if (audioUrl.startsWith('/api/v1/')) {
    const origin = base.replace(/\/api\/v1$/, '');
    return `${origin}${audioUrl}`;
  }
  const normalizedPath = audioUrl.startsWith('/') ? audioUrl : `/${audioUrl}`;
  return `${base}${normalizedPath}`;
}

function DeliveryMetricsGrid({ metrics }: { metrics?: DeliveryMetrics | null }) {
  if (!metrics || !metrics.available) {
    return (
      <div className="flex min-h-[120px] flex-col items-center justify-center rounded-xl border border-dashed border-[#DFE6F5] bg-[#FAFBFF] p-5 text-center">
        <AudioLines size={22} className="text-[#8793AD]" />
        <p className="mt-2 text-xs font-semibold text-[#18223F]">Không có dữ liệu giọng nói</p>
        <p className="mt-1 text-[11px] text-[#8793AD]">
          Câu trả lời này không có bản ghi âm hoặc không đủ tín hiệu để phân tích giọng nói.
        </p>
      </div>
    );
  }

  const statItems = [
    {
      label: 'Tốc độ nói',
      value: metrics.wpm != null ? `${Math.round(metrics.wpm)} từ/phút` : '—',
    },
    {
      label: 'Thời lượng ghi âm / nói',
      value: `${formatNumber(metrics.audioDurationSec, 1, 's')} / ${formatNumber(metrics.speechDurationSec, 1, 's')}`,
    },
    {
      label: 'Tỷ lệ im lặng',
      value: formatRatioPercent(metrics.silenceRatio),
    },
    {
      label: 'Ngập ngừng dài',
      value:
        metrics.longPauseCount != null
          ? `${metrics.longPauseCount} lần (${formatNumber(metrics.longPauseDurationSec, 1, 's')})`
          : '—',
    },
    {
      label: 'Từ đệm',
      value:
        metrics.fillerWordCount != null
          ? `${metrics.fillerWordCount} (${formatRatioPercent(metrics.fillerWordRatio)})`
          : '—',
    },
    {
      label: 'Cao độ giọng nói',
      value:
        metrics.pitchMeanHz != null
          ? `${formatNumber(metrics.pitchMeanHz, 1, ' Hz')} ± ${formatNumber(metrics.pitchStdHz, 1, ' Hz')}`
          : '—',
    },
    {
      label: 'Cường độ giọng nói',
      value:
        metrics.rmsMean != null
          ? `${formatNumber(metrics.rmsMean, 3)} ± ${formatNumber(metrics.rmsStd, 3)}`
          : '—',
    },
  ];

  return (
    <div className="space-y-3">
      <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
        {statItems.map((item) => (
          <div
            key={item.label}
            className="rounded-xl border border-[#E5EAF5] bg-[#FAFBFF] p-3"
          >
            <p className="text-[10px] font-medium text-[#8793AD]">{item.label}</p>
            <p className="mt-1 text-xs font-bold text-[#18223F]">{item.value}</p>
          </div>
        ))}
      </div>
      {metrics.observations && metrics.observations.length > 0 && (
        <div className="rounded-xl bg-[#F7F9FF] p-3">
          <p className="text-[11px] font-bold text-[#18223F]">Nhận xét trình bày giọng nói</p>
          <ul className="mt-1.5 space-y-1 text-xs leading-5 text-[#657493]">
            {metrics.observations.map((obs, idx) => (
              <li key={idx}>• {obs}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export default function ReportPage() {
  const params = useParams();
  const id = String(params.id || '');

  const [report, setReport] = useState<SessionReportResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState<number | null>(0);
  const [openComments, setOpenComments] = useState<Record<number, boolean>>({});

  const [audioUrls, setAudioUrls] = useState<Record<number, string>>({});
  const [audioLoading, setAudioLoading] = useState<Record<number, boolean>>({});
  const [audioErrors, setAudioErrors] = useState<Record<number, string>>({});
  const createdUrlsRef = useRef<string[]>([]);

  const fetchReport = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.get<SessionReportResponse>(`/reports/${id}`);
      setReport(data);
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError('Không thể tải báo cáo buổi phỏng vấn. Vui lòng thử lại.');
      }
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    void fetchReport();
  }, [fetchReport]);

  useEffect(() => {
    return () => {
      createdUrlsRef.current.forEach((url) => URL.revokeObjectURL(url));
      createdUrlsRef.current = [];
    };
  }, []);

  const handleLoadAudio = async (item: ReportQuestionItem) => {
    if (!item.audioUrl) return;
    const key = item.sessionQuestionId;
    if (audioUrls[key] || audioLoading[key]) return;

    setAudioLoading((prev) => ({ ...prev, [key]: true }));
    setAudioErrors((prev) => {
      const next = { ...prev };
      delete next[key];
      return next;
    });

    try {
      const token = getAccessToken();
      const headers: HeadersInit = {};
      if (token) {
        headers['Authorization'] = `Bearer ${token}`;
      }
      const response = await fetch(buildAudioFetchUrl(item.audioUrl), {
        method: 'GET',
        headers,
      });
      if (!response.ok) {
        throw new Error(`Không thể tải bản ghi âm (mã lỗi ${response.status})`);
      }
      const blob = await response.blob();
      const objectUrl = URL.createObjectURL(blob);
      createdUrlsRef.current.push(objectUrl);
      setAudioUrls((prev) => ({ ...prev, [key]: objectUrl }));
    } catch (err) {
      setAudioErrors((prev) => ({
        ...prev,
        [key]: err instanceof Error ? err.message : 'Không thể tải bản ghi âm.',
      }));
    } finally {
      setAudioLoading((prev) => ({ ...prev, [key]: false }));
    }
  };

  if (loading) {
    return (
      <AppShell
        active="/history"
        title="Kết quả phỏng vấn"
        description="Báo cáo phân tích nội dung và cách thể hiện trong buổi luyện tập."
      >
        <Card className="flex min-h-[340px] flex-col items-center justify-center text-center">
          <Loader2 size={28} className="animate-spin text-[#4557DB]" />
          <p className="mt-4 text-sm font-semibold text-[#18223F]">
            Đang tải báo cáo phỏng vấn #{id}...
          </p>
        </Card>
      </AppShell>
    );
  }

  if (error || !report) {
    return (
      <AppShell
        active="/history"
        title="Kết quả phỏng vấn"
        description="Báo cáo phân tích nội dung và cách thể hiện trong buổi luyện tập."
      >
        <Card>
          <EmptyState
            icon={AlertTriangle}
            title="Không thể tải báo cáo"
            description={
              error ||
              'Báo cáo có thể đang được xử lý hoặc buổi phỏng vấn chưa hoàn tất đánh giá.'
            }
            action={
              <div className="flex flex-wrap justify-center gap-2">
                <PrimaryButton onClick={() => void fetchReport()}>
                  <RefreshCw size={15} /> Thử lại
                </PrimaryButton>
                <SecondaryButton href={`/report/processing?sessionId=${id}`}>
                  Kiểm tra trạng thái xử lý
                </SecondaryButton>
                <SecondaryButton href="/history">Về lịch sử</SecondaryButton>
              </div>
            }
          />
        </Card>
      </AppShell>
    );
  }

  const overallScore = Math.max(
    0,
    Math.min(100, Math.round(report.mainQuestionAverageScore ?? 0))
  );
  const scoreBadge = formatScoreBadge(overallScore);
  const followUpCount = report.items.filter((i) => i.isFollowUp).length;
  const weakestTopic =
    report.topicBreakdown && report.topicBreakdown.length > 0
      ? [...report.topicBreakdown].sort((a, b) => a.averageScore - b.averageScore)[0]
      : null;

  return (
    <AppShell
      active="/history"
      title="Kết quả phỏng vấn"
      description="Báo cáo phân tích nội dung, trình bày giọng nói và giao tiếp."
      action={
        <SecondaryButton onClick={() => window.print()}>
          <Printer size={15} /> In báo cáo
        </SecondaryButton>
      }
    >
      <div className="mb-5 flex items-center gap-2 text-xs text-[#8793AD]">
        <Link href="/history" className="hover:text-[#4557DB]">
          Lịch sử
        </Link>
        <span>/</span>
        <span>Báo cáo #{report.sessionId}</span>
      </div>

      <PageHeading
        title={report.title || report.positionName || `Báo cáo phỏng vấn #${report.sessionId}`}
        description={[
          report.sessionMode === 'CUSTOM' ? 'Phỏng vấn tự tạo' : 'Phỏng vấn chuẩn',
          report.positionName,
          experienceLevelLabel(report.level),
          report.interviewTypeName,
          formatDateTime(report.generatedAt),
        ]
          .filter(Boolean)
          .join(' · ')}
      >
        <SecondaryButton href="/history">
          <ArrowLeft size={15} /> Lịch sử
        </SecondaryButton>
        <PrimaryButton href="/interview/setup">
          Luyện lại <RefreshCw size={15} />
        </PrimaryButton>
      </PageHeading>

      {/* Top Row: Overall Score + Topic Breakdown */}
      <div className="grid gap-5 xl:grid-cols-[.95fr_1.35fr]">
        <Card className="relative overflow-hidden bg-gradient-to-br from-white to-[#F0F3FF]">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#EEF1FF] text-[#4557DB]">
                <Target size={18} />
              </span>
              <span className="text-sm font-bold">Điểm trung bình câu chính</span>
            </div>
            <Badge tone={scoreBadge.tone}>{scoreBadge.label}</Badge>
          </div>

          <div className="mt-6 flex flex-col items-start gap-5 sm:flex-row sm:items-center">
            <div
              className="relative grid h-32 w-32 shrink-0 place-items-center rounded-full"
              style={{
                background: `conic-gradient(#4557DB 0 ${overallScore}%, #E7EBF7 ${overallScore}% 100%)`,
              }}
            >
              <div className="grid h-[106px] w-[106px] place-items-center rounded-full bg-white">
                <div className="text-center">
                  <b className="text-4xl tracking-tight">{overallScore}</b>
                  <span className="block text-[10px] text-[#8793AD]">/ 100</span>
                </div>
              </div>
            </div>
            <div className="min-w-0 flex-1">
              <p className="text-xs leading-6 text-[#657493]">
                {report.overallFeedback ||
                  'Hệ thống đã hoàn tất đánh giá các câu trả lời trong buổi phỏng vấn.'}
              </p>
              <p className="mt-2.5 rounded-lg border border-[#DCE3FA] bg-white/80 px-2.5 py-2 text-[11px] leading-4 text-[#4557DB]">
                {followUpCount > 0
                  ? `Điểm tổng chỉ tính trên câu hỏi chính (${followUpCount} câu đào sâu được đánh giá riêng).`
                  : 'Điểm tổng tính trung bình trên các câu hỏi chính trong buổi.'}
              </p>
            </div>
          </div>

          <div className="mt-6 grid grid-cols-2 gap-3">
            <div className="rounded-xl border border-[#DFE6F5] bg-white p-3">
              <p className="text-[10px] text-[#8793AD]">Câu đã trả lời</p>
              <b className="mt-1 block text-xl">
                {report.totalQuestionsAnswered}/{report.totalQuestions}
              </b>
            </div>
            <div className="rounded-xl border border-[#DFE6F5] bg-white p-3">
              <p className="text-[10px] text-[#8793AD]">Thời lượng</p>
              <b className="mt-1 block text-xl">{formatDuration(report.durationSeconds)}</b>
            </div>
          </div>
        </Card>

        <Card>
          <div className="mb-4 flex items-center justify-between gap-3">
            <div>
              <h3 className="font-bold">Hiệu suất theo chủ đề</h3>
              <p className="mt-1 text-xs text-[#8793AD]">
                Phân bổ điểm trung bình theo từng chủ đề trong phiên phỏng vấn.
              </p>
            </div>
            <MessageSquareText size={19} className="text-[#4557DB]" />
          </div>

          {report.topicBreakdown && report.topicBreakdown.length > 0 ? (
            <div className="space-y-3.5">
              {report.topicBreakdown.map((topic) => {
                const score = Math.round(topic.averageScore);
                const badge = formatScoreBadge(score);
                return (
                  <div key={topic.topicName} className="flex items-center gap-3">
                    <div className="min-w-0 flex-1">
                      <div className="mb-1.5 flex items-center justify-between text-xs">
                        <span className="font-semibold text-[#18223F]">
                          {topic.topicName}{' '}
                          <span className="font-normal text-[#8793AD]">
                            ({topic.questionCount} câu)
                          </span>
                        </span>
                        <b>{score}/100</b>
                      </div>
                      <div className="h-2 rounded-full bg-[#EEF1FF]">
                        <div
                          className="h-full rounded-full bg-[#4557DB]"
                          style={{ width: `${Math.min(100, Math.max(0, score))}%` }}
                        />
                      </div>
                    </div>
                    <Badge tone={badge.tone}>{badge.label}</Badge>
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="rounded-xl bg-[#F7F9FF] p-4 text-xs text-[#657493]">
              Chưa có phân nhóm chủ đề cho buổi phỏng vấn này.
            </p>
          )}

          {report.communicationSummary && (
            <div className="mt-5 rounded-xl border border-[#E5EAF5] bg-[#F7F9FF] p-3.5">
              <p className="text-[11px] font-bold text-[#18223F]">Tổng quan giao tiếp</p>
              <p className="mt-1 text-xs leading-5 text-[#657493]">
                {report.communicationSummary}
              </p>
            </div>
          )}

          {weakestTopic && (
            <SecondaryButton
              className="mt-5 w-full"
              href={`/interview/setup?topic=${encodeURIComponent(weakestTopic.topicName)}`}
            >
              Luyện thêm {weakestTopic.topicName} <ArrowRight size={15} />
            </SecondaryButton>
          )}
        </Card>
      </div>

      {/* Strengths / Weaknesses / Recommendations */}
      <div className="mt-5 grid gap-5 lg:grid-cols-3">
        <Card>
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#E7F7F1] text-[#168267]">
            <CheckCircle2 size={18} />
          </span>
          <h3 className="mt-3 font-bold">Điểm mạnh</h3>
          {report.strengths && report.strengths.length > 0 ? (
            <ul className="mt-3 space-y-2 text-xs leading-5 text-[#657493]">
              {report.strengths.map((item, idx) => (
                <li key={idx}>• {item}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-xs text-[#8793AD]">Chưa có ghi nhận điểm mạnh.</p>
          )}
        </Card>

        <Card>
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#FFF5DE] text-[#9B6B0B]">
            <Lightbulb size={18} />
          </span>
          <h3 className="mt-3 font-bold">Điểm cần cải thiện</h3>
          {report.weaknesses && report.weaknesses.length > 0 ? (
            <ul className="mt-3 space-y-2 text-xs leading-5 text-[#657493]">
              {report.weaknesses.map((item, idx) => (
                <li key={idx}>• {item}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-xs text-[#8793AD]">Chưa có điểm cần cải thiện nổi bật.</p>
          )}
        </Card>

        <Card>
          <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#EEF1FF] text-[#4557DB]">
            <Sparkles size={18} />
          </span>
          <h3 className="mt-3 font-bold">Đề xuất luyện tập</h3>
          {report.recommendations && report.recommendations.length > 0 ? (
            <ul className="mt-3 space-y-2 text-xs leading-5 text-[#657493]">
              {report.recommendations.map((item, idx) => (
                <li key={idx}>• {item}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-xs text-[#8793AD]">
              Tiếp tục luyện tập đều đặn để theo dõi tiến bộ theo thời gian.
            </p>
          )}
        </Card>
      </div>

      {/* Per-Question 3-Block DEC-007 Evaluation */}
      <Card className="mt-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="font-bold">Đánh giá chi tiết từng câu hỏi</h3>
            <p className="mt-1 text-xs text-[#8793AD]">
              Mỗi câu hỏi hiển thị tách biệt 3 khối: Chuyên môn, Trình bày giọng nói và Nhận xét giao tiếp.
            </p>
          </div>
          <Badge tone="blue">{report.items.length} câu hỏi</Badge>
        </div>

        {report.items.length === 0 ? (
          <EmptyState
            title="Chưa có câu hỏi nào trong báo cáo"
            description="Buổi phỏng vấn này chưa ghi nhận câu trả lời nào."
          />
        ) : (
          <div className="divide-y divide-[#E9EDF7]">
            {report.items.map((item, idx) => {
              const isOpen = expanded === idx;
              const ce = item.contentEvaluation;
              const cf = item.communicationFeedback;
              const audioUrl = audioUrls[item.sessionQuestionId];
              const isAudioLoading = audioLoading[item.sessionQuestionId];
              const audioError = audioErrors[item.sessionQuestionId];

              return (
                <div key={item.sessionQuestionId} className="py-4">
                  <button
                    type="button"
                    onClick={() => setExpanded(isOpen ? null : idx)}
                    className="flex w-full items-center gap-3 text-left"
                  >
                    <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#F0F3FF] text-xs font-bold text-[#4557DB]">
                      {String(item.sequenceNumber || idx + 1).padStart(2, '0')}
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="flex flex-wrap items-center gap-2">
                        <b className="text-xs md:text-sm">{item.questionText}</b>
                        {item.isFollowUp && <Badge tone="amber">Câu hỏi đào sâu</Badge>}
                      </span>
                      <span className="mt-1 block text-[11px] text-[#8793AD]">
                        {[
                          item.topicName || 'Tổng hợp',
                          difficultyLabel(item.difficulty),
                          item.isFollowUp && !item.includeInMainAverage
                            ? 'Không tính vào điểm TB chính'
                            : null,
                        ]
                          .filter(Boolean)
                          .join(' · ')}
                      </span>
                    </span>
                    <span className="mr-1 rounded-lg bg-[#EEF1FF] px-2.5 py-1.5 text-xs font-bold text-[#4557DB]">
                      {ce ? `${Math.round(ce.finalScore)}/100` : '—'}
                    </span>
                    <ChevronDown
                      size={16}
                      className={`shrink-0 text-[#8793AD] transition ${isOpen ? 'rotate-180' : ''}`}
                    />
                  </button>

                  {isOpen && (
                    <div className="mt-4 space-y-5 pl-0 md:pl-12">
                      {/* Transcript & Audio Playback */}
                      <div className="rounded-xl border border-[#E5EAF5] bg-[#F7F9FF] p-4">
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <p className="text-xs font-bold text-[#18223F]">
                            Nội dung câu trả lời
                          </p>
                          {item.audioUrl && !audioUrl && (
                            <button
                              type="button"
                              onClick={() => void handleLoadAudio(item)}
                              disabled={isAudioLoading}
                              className="inline-flex items-center gap-1.5 rounded-lg bg-white px-3 py-1.5 text-xs font-semibold text-[#4557DB] shadow-xs ring-1 ring-[#DCE3FA] transition hover:bg-[#EEF1FF] disabled:opacity-50"
                            >
                              {isAudioLoading ? (
                                <Loader2 size={14} className="animate-spin" />
                              ) : (
                                <Volume2 size={14} />
                              )}
                              Nghe lại câu trả lời
                            </button>
                          )}
                        </div>

                        <p className="mt-2 whitespace-pre-wrap text-xs leading-6 text-[#4A5878]">
                          {item.transcript && item.transcript.trim().length > 0
                            ? item.transcript
                            : 'Chưa có nội dung trả lời cho câu hỏi này.'}
                        </p>

                        {item.gateReason && item.gateDecision && item.gateDecision !== 'PASS' && (
                          <p className="mt-2.5 rounded-lg bg-[#FFF5DE] px-3 py-2 text-[11px] text-[#9B6B0B]">
                            {gateDecisionLabel(item.gateDecision)}: {item.gateReason}
                          </p>
                        )}

                        {audioError && (
                          <p className="mt-2 text-xs text-[#C94C5C]">{audioError}</p>
                        )}

                        {audioUrl && (
                          <div className="mt-3">
                            <audio controls src={audioUrl} className="w-full" />
                          </div>
                        )}
                      </div>

                      {/* BLOCK 1: Content Evaluation */}
                      <div className="rounded-2xl border border-[#DCE3FA] bg-white p-4">
                        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="h-2 w-2 rounded-full bg-[#4557DB]" />
                            <h4 className="text-xs font-bold uppercase tracking-wider text-[#4557DB]">
                              1. Đánh giá chuyên môn
                            </h4>
                          </div>
                          {item.isFollowUp && <Badge tone="amber">Tiêu chí câu đào sâu</Badge>}
                        </div>

                        {ce ? (
                          <div className="space-y-4">
                            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
                              {[
                                ['Điểm tổng', ce.finalScore],
                                ['Nội dung', ce.contentScore],
                                ['Độ bám đề', ce.relevanceScore],
                                ['Từ khóa', ce.keywordScore],
                                ['Độ đầy đủ', ce.completenessScore],
                              ].map(([label, val]) => (
                                <div
                                  key={String(label)}
                                  className="rounded-xl bg-[#F7F9FF] p-3 text-center"
                                >
                                  <p className="text-[10px] text-[#8793AD]">{label}</p>
                                  <b className="mt-1 block text-base text-[#18223F]">
                                    {Math.round(Number(val ?? 0))}/100
                                  </b>
                                </div>
                              ))}
                            </div>

                            {/* Criteria Scores */}
                            {ce.criteriaScores && ce.criteriaScores.length > 0 && (
                              <div>
                                <p className="mb-2 text-xs font-bold text-[#18223F]">
                                  Chi tiết theo tiêu chí (thang 0–4)
                                </p>
                                <div className="space-y-2">
                                  {ce.criteriaScores.map((c) => (
                                    <div
                                      key={c.criterionKey}
                                      className="rounded-xl border border-[#EDF0F8] bg-[#FAFBFF] p-3"
                                    >
                                      <div className="flex flex-wrap items-center justify-between gap-2">
                                        <span className="text-xs font-semibold text-[#18223F]">
                                          {c.criterionName}
                                        </span>
                                        <span className="text-xs font-bold text-[#4557DB]">
                                          {c.score0To4}/4 ({Math.round(c.score0To100)}/100)
                                        </span>
                                      </div>
                                      {c.justification && (
                                        <p className="mt-1 text-xs leading-5 text-[#657493]">
                                          {c.justification}
                                        </p>
                                      )}
                                    </div>
                                  ))}
                                </div>
                              </div>
                            )}

                            {/* Concept Checks */}
                            {ce.conceptChecks && ce.conceptChecks.length > 0 && (
                              <div>
                                <p className="mb-2 text-xs font-bold text-[#18223F]">
                                  Đối chiếu khái niệm cốt lõi
                                </p>
                                <div className="space-y-2">
                                  {ce.conceptChecks.map((cc, cIdx) => {
                                    const concept = conceptMeta(cc.status);
                                    return (
                                      <div
                                        key={`${cc.concept}-${cIdx}`}
                                        className="flex flex-col gap-1.5 rounded-xl border border-[#EDF0F8] p-3 sm:flex-row sm:items-start sm:justify-between"
                                      >
                                        <div className="min-w-0 flex-1">
                                          <p className="text-xs font-semibold text-[#18223F]">
                                            {cc.concept}
                                          </p>
                                          {cc.evidence && (
                                            <p className="mt-1 text-[11px] leading-5 text-[#657493]">
                                              {cc.evidence}
                                            </p>
                                          )}
                                        </div>
                                        <Badge tone={concept.tone}>{concept.label}</Badge>
                                      </div>
                                    );
                                  })}
                                </div>
                              </div>
                            )}

                            {/* Evidence, Strengths, Improvements */}
                            <div className="grid gap-3 md:grid-cols-3">
                              <div className="rounded-xl bg-[#F7F9FF] p-3">
                                <p className="text-[11px] font-bold text-[#18223F]">
                                  Dẫn chứng từ câu trả lời
                                </p>
                                {ce.evidence && ce.evidence.length > 0 ? (
                                  <ul className="mt-1.5 space-y-1 text-xs leading-5 text-[#657493]">
                                    {ce.evidence.map((ev, eIdx) => (
                                      <li key={eIdx}>• {ev}</li>
                                    ))}
                                  </ul>
                                ) : (
                                  <p className="mt-1.5 text-xs text-[#8793AD]">—</p>
                                )}
                              </div>

                              <div className="rounded-xl bg-[#F2FBF7] p-3">
                                <p className="text-[11px] font-bold text-[#168267]">Điểm tốt</p>
                                {ce.strengths && ce.strengths.length > 0 ? (
                                  <ul className="mt-1.5 space-y-1 text-xs leading-5 text-[#4A5878]">
                                    {ce.strengths.map((s, sIdx) => (
                                      <li key={sIdx}>• {s}</li>
                                    ))}
                                  </ul>
                                ) : (
                                  <p className="mt-1.5 text-xs text-[#8793AD]">—</p>
                                )}
                              </div>

                              <div className="rounded-xl bg-[#FFFBF0] p-3">
                                <p className="text-[11px] font-bold text-[#9B6B0B]">
                                  Gợi ý cải thiện
                                </p>
                                {ce.improvements && ce.improvements.length > 0 ? (
                                  <ul className="mt-1.5 space-y-1 text-xs leading-5 text-[#4A5878]">
                                    {ce.improvements.map((imp, iIdx) => (
                                      <li key={iIdx}>• {imp}</li>
                                    ))}
                                  </ul>
                                ) : (
                                  <p className="mt-1.5 text-xs text-[#8793AD]">—</p>
                                )}
                              </div>
                            </div>
                          </div>
                        ) : (
                          <p className="text-xs text-[#8793AD]">
                            Chưa có dữ liệu đánh giá chuyên môn cho câu hỏi này.
                          </p>
                        )}
                      </div>

                      {/* BLOCK 2: Delivery Metrics */}
                      <div className="rounded-2xl border border-[#DFE6F5] bg-white p-4">
                        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="h-2 w-2 rounded-full bg-[#228A96]" />
                            <h4 className="text-xs font-bold uppercase tracking-wider text-[#228A96]">
                              2. Chỉ số trình bày giọng nói
                            </h4>
                          </div>
                          <Badge tone="gray">Tách riêng khỏi điểm chuyên môn</Badge>
                        </div>
                        <DeliveryMetricsGrid metrics={item.deliveryMetrics} />
                      </div>

                      {/* BLOCK 3: Communication Feedback */}
                      <div className="rounded-2xl border border-[#DFE6F5] bg-white p-4">
                        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className="h-2 w-2 rounded-full bg-[#657493]" />
                            <h4 className="text-xs font-bold uppercase tracking-wider text-[#18223F]">
                              3. Nhận xét giao tiếp & tác phong
                            </h4>
                          </div>
                          <Badge tone="gray">Không gán nhãn tính cách</Badge>
                        </div>

                        {cf ? (
                          <div className="space-y-3">
                            <div className="grid gap-3 md:grid-cols-3">
                              <div className="rounded-xl bg-[#FAFBFF] p-3">
                                <p className="text-[11px] font-bold text-[#18223F]">
                                  Cấu trúc trình bày
                                </p>
                                <p className="mt-1 text-xs leading-5 text-[#657493]">
                                  {cf.structureFeedback || '—'}
                                </p>
                              </div>
                              <div className="rounded-xl bg-[#FAFBFF] p-3">
                                <p className="text-[11px] font-bold text-[#18223F]">Độ mạch lạc</p>
                                <p className="mt-1 text-xs leading-5 text-[#657493]">
                                  {cf.coherenceFeedback || '—'}
                                </p>
                              </div>
                              <div className="rounded-xl bg-[#FAFBFF] p-3">
                                <p className="text-[11px] font-bold text-[#18223F]">
                                  Ngôn ngữ chuyên nghiệp
                                </p>
                                <p className="mt-1 text-xs leading-5 text-[#657493]">
                                  {cf.professionalToneFeedback || '—'}
                                </p>
                              </div>
                            </div>
                            {cf.evidence && cf.evidence.length > 0 && (
                              <div className="rounded-xl bg-[#F7F9FF] p-3">
                                <p className="text-[11px] font-bold text-[#18223F]">
                                  Dẫn chứng giao tiếp
                                </p>
                                <ul className="mt-1.5 space-y-1 text-xs leading-5 text-[#657493]">
                                  {cf.evidence.map((ev, eIdx) => (
                                    <li key={eIdx}>• {ev}</li>
                                  ))}
                                </ul>
                              </div>
                            )}
                          </div>
                        ) : (
                          <p className="text-xs text-[#8793AD]">
                            Chưa có nhận xét giao tiếp cho câu hỏi này.
                          </p>
                        )}

                        <p className="mt-3 flex items-start gap-1.5 text-[10px] leading-4 text-[#8793AD]">
                          <CircleHelp size={13} className="mt-0.5 shrink-0" />
                          Nhận xét giao tiếp chỉ phản ánh cấu trúc và cách diễn đạt trong nội dung trả lời của buổi phỏng vấn, không phải đánh giá cố định về tính cách.
                        </p>
                      </div>

                      {/* Question Bank Rating & Comments Footer */}
                      {item.questionId != null && (
                        <div className="rounded-2xl border border-[#DFE6F5] bg-[#FAFBFF] p-4">
                          <div className="flex flex-wrap items-center justify-between gap-3">
                            <div className="flex flex-wrap items-center gap-3">
                              <span className="text-xs font-bold text-[#18223F]">
                                Đánh giá & góp ý câu hỏi
                              </span>
                              <QuestionStarRating
                                questionId={item.questionId}
                                compact
                                autoFetch
                              />
                            </div>

                            <button
                              type="button"
                              onClick={() =>
                                setOpenComments((prev) => ({
                                  ...prev,
                                  [item.sessionQuestionId]: !prev[item.sessionQuestionId],
                                }))
                              }
                              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                                openComments[item.sessionQuestionId]
                                  ? 'border-[#4557DB] bg-[#EEF1FF] text-[#4557DB]'
                                  : 'border-[#DFE6F5] bg-white text-[#273452] hover:border-[#B9C5F0] hover:text-[#4557DB]'
                              }`}
                            >
                              <MessageSquare size={13} />
                              {openComments[item.sessionQuestionId]
                                ? 'Ẩn góp ý câu hỏi'
                                : 'Góp ý cho câu hỏi'}
                            </button>
                          </div>

                          {openComments[item.sessionQuestionId] && (
                            <div className="mt-4 border-t border-[#E5EAF5] pt-4">
                              <QuestionCommentSection
                                questionId={item.questionId}
                                compact
                              />
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </AppShell>
  );
}
