'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Clock,
  Loader2,
  Play,
  RefreshCw,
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
import type { InterviewSessionDetail, SessionReportResponse } from '@/lib/types';

function formatDuration(seconds?: number | null): string {
  if (seconds == null || Number.isNaN(seconds) || seconds <= 0) return '—';
  const total = Math.round(seconds);
  const mins = Math.floor(total / 60);
  const secs = total % 60;
  return `${mins}m ${String(secs).padStart(2, '0')}s`;
}

function formatDate(iso?: string | null): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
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

function sessionStatusMeta(status: string): {
  label: string;
  tone: 'green' | 'blue' | 'amber' | 'red' | 'gray';
} {
  switch (status.toUpperCase()) {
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

export default function SessionDetailPage() {
  const params = useParams();
  const id = String(params.id || '');

  const [report, setReport] = useState<SessionReportResponse | null>(null);
  const [session, setSession] = useState<InterviewSessionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeIndex, setActiveIndex] = useState(0);

  const loadData = useCallback(async () => {
    if (!id) return;
    setLoading(true);
    setError(null);
    try {
      const reportData = await apiClient.get<SessionReportResponse>(`/reports/${id}`);
      setReport(reportData);
      setSession(null);
    } catch {
      try {
        const sessionData = await apiClient.get<InterviewSessionDetail>(`/sessions/${id}`);
        setSession(sessionData);
        setReport(null);
      } catch (err) {
        setError(
          err instanceof ApiError
            ? err.message
            : 'Không thể tải chi tiết buổi phỏng vấn.'
        );
      }
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  if (loading) {
    return (
      <AppShell
        active="/history"
        title="Chi tiết buổi phỏng vấn"
        description="Xem tổng quan cấu hình và danh sách câu hỏi trong phiên."
      >
        <Card className="flex min-h-[300px] flex-col items-center justify-center text-center">
          <Loader2 size={26} className="animate-spin text-[#4557DB]" />
          <p className="mt-3 text-xs font-semibold text-[#657493]">
            Đang tải chi tiết buổi phỏng vấn #{id}...
          </p>
        </Card>
      </AppShell>
    );
  }

  if (error || (!report && !session)) {
    return (
      <AppShell
        active="/history"
        title="Chi tiết buổi phỏng vấn"
        description="Xem tổng quan cấu hình và danh sách câu hỏi trong phiên."
      >
        <Card>
          <EmptyState
            icon={AlertTriangle}
            title="Không thể tải buổi phỏng vấn"
            description={error || 'Không tìm thấy thông tin phiên phỏng vấn.'}
            action={
              <div className="flex flex-wrap justify-center gap-2">
                <PrimaryButton onClick={() => void loadData()}>
                  <RefreshCw size={15} /> Thử lại
                </PrimaryButton>
                <SecondaryButton href="/history">Về lịch sử</SecondaryButton>
              </div>
            }
          />
        </Card>
      </AppShell>
    );
  }

  if (report) {
    return (
      <AppShell
        active="/history"
        title="Chi tiết buổi phỏng vấn"
        description="Tóm tắt cấu hình, điểm số và các câu hỏi đã trả lời."
        action={
          <SecondaryButton href="/history">
            <ArrowLeft size={15} /> Lịch sử
          </SecondaryButton>
        }
      >
        <div className="mb-5 text-xs text-[#8793AD]">
          <Link href="/history" className="hover:text-[#4557DB]">
            Lịch sử
          </Link>{' '}
          / Chi tiết buổi phỏng vấn / <b className="text-[#4557DB]">#{report.sessionId}</b>
        </div>

        <PageHeading
          title={report.title || report.positionName || `Buổi phỏng vấn #${report.sessionId}`}
          description={[
            report.sessionMode === 'CUSTOM' ? 'Phỏng vấn tự tạo' : 'Phỏng vấn chuẩn',
            report.positionName,
            experienceLevelLabel(report.level),
            report.interviewTypeName,
            formatDate(report.generatedAt),
          ]
            .filter(Boolean)
            .join(' · ')}
        >
          <PrimaryButton href={`/report/${report.sessionId}`}>
            Mở báo cáo chi tiết <ArrowRight size={15} />
          </PrimaryButton>
          <SecondaryButton href="/interview/setup">
            Luyện buổi mới <RefreshCw size={14} />
          </SecondaryButton>
        </PageHeading>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <Card>
            <p className="text-xs text-[#8793AD]">Điểm trung bình câu chính</p>
            <b className="mt-2 block text-2xl">
              {Math.round(report.mainQuestionAverageScore)}/100
            </b>
            <p className="mt-2 text-[10px] text-[#8793AD]">Không tính câu hỏi đào sâu</p>
          </Card>
          <Card>
            <p className="text-xs text-[#8793AD]">Câu đã trả lời</p>
            <b className="mt-2 block text-2xl">
              {report.totalQuestionsAnswered}/{report.totalQuestions}
            </b>
            <p className="mt-2 text-[10px] text-[#8793AD]">Bao gồm các câu trong phiên</p>
          </Card>
          <Card>
            <p className="text-xs text-[#8793AD]">Thời lượng</p>
            <b className="mt-2 block text-2xl">{formatDuration(report.durationSeconds)}</b>
            <p className="mt-2 text-[10px] text-[#8793AD]">Tổng thời gian thực hiện</p>
          </Card>
          <Card>
            <p className="text-xs text-[#8793AD]">Chủ đề đánh giá</p>
            <b className="mt-2 block text-2xl">{report.topicBreakdown?.length ?? 0}</b>
            <p className="mt-2 text-[10px] text-[#8793AD]">Nhóm kiến thức trong buổi</p>
          </Card>
        </div>

        <Card className="mt-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-bold">Tóm tắt câu hỏi & câu trả lời</h3>
              <p className="mt-1 text-xs text-[#8793AD]">
                Chọn từng câu để xem nhanh nội dung trả lời hoặc mở báo cáo chi tiết ở trên.
              </p>
            </div>
            <Badge tone="blue">{report.items.length} câu hỏi</Badge>
          </div>

          <div className="space-y-3">
            {report.items.map((item, idx) => (
              <button
                key={item.sessionQuestionId}
                type="button"
                onClick={() => setActiveIndex(idx)}
                className={`flex w-full items-start gap-3 rounded-xl border p-4 text-left transition ${
                  activeIndex === idx
                    ? 'border-[#4557DB] bg-[#F7F8FF]'
                    : 'border-[#DFE6F5] hover:bg-[#FAFBFF]'
                }`}
              >
                <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#EEF1FF] text-xs font-bold text-[#4557DB]">
                  {String(item.sequenceNumber || idx + 1).padStart(2, '0')}
                </span>
                <span className="min-w-0 flex-1">
                  <span className="flex flex-wrap items-center gap-2">
                    <b className="text-xs md:text-sm">{item.questionText}</b>
                    {item.isFollowUp && <Badge tone="amber">Câu hỏi đào sâu</Badge>}
                  </span>
                  <span className="mt-1 block text-[10px] text-[#8793AD]">
                    {[item.topicName || 'Tổng hợp', difficultyLabel(item.difficulty)]
                      .filter(Boolean)
                      .join(' · ')}
                  </span>
                  {activeIndex === idx && (
                    <span className="mt-3 block rounded-lg bg-white p-3 text-xs leading-5 text-[#657493]">
                      {item.transcript && item.transcript.trim().length > 0
                        ? item.transcript
                        : 'Chưa có nội dung trả lời cho câu hỏi này.'}
                    </span>
                  )}
                </span>
                <span className="shrink-0 text-right">
                  <Badge tone={item.transcript ? 'green' : 'amber'}>
                    {item.transcript ? 'Đã trả lời' : 'Chưa trả lời'}
                  </Badge>
                  <b className="mt-2 block text-sm">
                    {item.contentEvaluation
                      ? `${Math.round(item.contentEvaluation.finalScore)}/100`
                      : '—'}
                  </b>
                </span>
              </button>
            ))}
          </div>
        </Card>
      </AppShell>
    );
  }

  // Fallback: session is not yet completed (IN_PROGRESS / PROCESSING / PENDING / FAILED)
  const s = session!;
  const sessionStatus = sessionStatusMeta(s.status);
  return (
    <AppShell
      active="/history"
      title="Chi tiết buổi phỏng vấn"
      description="Thông tin phiên phỏng vấn chưa hoàn tất báo cáo."
      action={
        <SecondaryButton href="/history">
          <ArrowLeft size={15} /> Lịch sử
        </SecondaryButton>
      }
    >
      <div className="mb-5 text-xs text-[#8793AD]">
        <Link href="/history" className="hover:text-[#4557DB]">
          Lịch sử
        </Link>{' '}
        / Chi tiết buổi phỏng vấn / <b className="text-[#4557DB]">#{s.sessionId}</b>
      </div>

      <PageHeading
        title={s.title || s.positionName || `Buổi phỏng vấn #${s.sessionId}`}
        description={[
          s.sessionMode === 'CUSTOM' ? 'Phỏng vấn tự tạo' : 'Phỏng vấn chuẩn',
          s.positionName,
          experienceLevelLabel(s.level),
          difficultyLabel(s.difficulty),
          formatDate(s.createdAt),
        ]
          .filter(Boolean)
          .join(' · ')}
      >
        {(s.status === 'IN_PROGRESS' || s.status === 'PENDING') && (
          <PrimaryButton href={`/interview/room?sessionId=${s.sessionId}`}>
            <Play size={15} /> Tiếp tục phỏng vấn
          </PrimaryButton>
        )}
        {s.status === 'PROCESSING' && (
          <PrimaryButton href={`/report/processing?sessionId=${s.sessionId}`}>
            <Clock size={15} /> Theo dõi tiến trình chấm điểm
          </PrimaryButton>
        )}
      </PageHeading>

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-bold">Danh sách câu hỏi ({s.questions?.length ?? 0})</h3>
          <Badge tone={sessionStatus.tone}>{sessionStatus.label}</Badge>
        </div>

        <div className="mt-4 space-y-3">
          {(s.questions ?? []).map((q, idx) => (
            <div
              key={q.sessionQuestionId}
              className="flex items-start gap-3 rounded-xl border border-[#DFE6F5] p-4"
            >
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#EEF1FF] text-xs font-bold text-[#4557DB]">
                {String(q.sequenceNumber || idx + 1).padStart(2, '0')}
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="text-xs font-semibold text-[#18223F]">{q.questionText}</p>
                  {q.isFollowUp && <Badge tone="amber">Câu hỏi đào sâu</Badge>}
                </div>
                <p className="mt-1 text-[10px] text-[#8793AD]">
                  {[q.topicName || 'Tổng hợp', difficultyLabel(q.difficulty)]
                    .filter(Boolean)
                    .join(' · ')}
                </p>
              </div>
              <Badge tone={q.answered ? 'green' : 'gray'}>
                {q.answered ? 'Đã trả lời' : 'Chưa trả lời'}
              </Badge>
            </div>
          ))}
        </div>
      </Card>
    </AppShell>
  );
}
