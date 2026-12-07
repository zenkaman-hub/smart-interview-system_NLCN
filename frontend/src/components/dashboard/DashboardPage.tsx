'use client';

import { useCallback, useEffect, useState } from 'react';
import Link from 'next/link';
import {
  AlertTriangle,
  ArrowRight,
  Loader2,
  MessageSquareText,
  Mic,
  RefreshCw,
  Sparkles,
  Target,
  TrendingUp,
} from 'lucide-react';
import Sidebar from '@/components/dashboard/Sidebar';
import DashboardHeader from '@/components/dashboard/DashboardHeader';
import StatCard from '@/components/dashboard/StatCard';
import ProgressChart, { type ProgressChartPoint } from '@/components/dashboard/ProgressChart';
import SkillBars, { type SkillBarItem } from '@/components/dashboard/SkillBars';
import TopicCards, { type RecommendedTopicItem } from '@/components/dashboard/TopicCards';
import RecentHistory, {
  type DashboardRecentSession,
} from '@/components/dashboard/RecentHistory';
import SoundOrb from '@/components/ui/SoundOrb';
import { ApiError, apiClient } from '@/lib/apiClient';
import type { SessionStatus } from '@/lib/types';

interface RawDashboardSession {
  sessionId: number;
  title?: string | null;
  positionName?: string | null;
  level?: string | null;
  status: SessionStatus;
  score?: number | null;
  totalScore?: number | null;
  mainQuestionAverageScore?: number | null;
  createdAt: string;
}

interface RawSkillBar {
  label?: string;
  name?: string;
  value?: number;
  score?: number;
}

interface RawRecommendedTopic {
  topicName?: string;
  name?: string;
  averageScore?: number;
  score?: number;
  status?: string;
}

interface RawScoreTrendPoint {
  date?: string;
  label?: string;
  score: number;
}

interface DashboardSummaryResponse {
  totalSessions: number;
  averageScore?: number | null;
  totalQuestionsAnswered: number;
  bestScore?: number | null;
  practiceStreakDays?: number | null;
  recentSessions?: RawDashboardSession[];
  scoreTrend?: RawScoreTrendPoint[];
  skillBars?: RawSkillBar[];
  recommendedTopics?: RawRecommendedTopic[];
}

const LEVEL_LABELS: Record<string, string> = {
  INTERN: 'Intern',
  FRESHER: 'Fresher',
  JUNIOR: 'Junior',
  MIDDLE: 'Middle',
  SENIOR: 'Senior',
};

function formatLevel(level?: string | null): string | null {
  if (!level) return null;
  return LEVEL_LABELS[level.toUpperCase()] ?? level;
}

function formatShortDate(iso?: string | null): string {
  if (!iso) return '';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso.slice(0, 10);
  return d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' });
}

export default function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchSummary = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiClient.get<DashboardSummaryResponse>('/dashboard/summary');
      setSummary(data);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể tải dữ liệu tổng quan. Vui lòng thử lại.'
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchSummary();
  }, [fetchSummary]);

  const hasData = Boolean(summary && summary.totalSessions > 0);

  const recentSessions: DashboardRecentSession[] = (summary?.recentSessions ?? []).map(
    (item) => ({
      sessionId: item.sessionId,
      title: item.title,
      positionName: item.positionName,
      level: item.level,
      status: item.status,
      score: item.mainQuestionAverageScore ?? item.totalScore ?? item.score ?? null,
      createdAt: item.createdAt,
    })
  );

  const chartPoints: ProgressChartPoint[] =
    summary?.scoreTrend && summary.scoreTrend.length > 0
      ? summary.scoreTrend.map((pt, idx) => ({
          label: pt.label || formatShortDate(pt.date) || `0${idx + 1}`,
          score: pt.score,
        }))
      : [...recentSessions]
          .filter((s) => s.score != null)
          .reverse()
          .slice(-6)
          .map((s) => ({
            label: formatShortDate(s.createdAt),
            score: s.score as number,
          }));

  const skillBars: SkillBarItem[] = (summary?.skillBars ?? [])
    .map((s) => ({
      label: s.label || s.name || '',
      value: s.value ?? s.score ?? 0,
    }))
    .filter((s) => Boolean(s.label));

  const recommendedTopics: RecommendedTopicItem[] = (summary?.recommendedTopics ?? [])
    .map((t) => ({
      name: t.topicName || t.name || '',
      score: t.averageScore ?? t.score ?? 0,
      status: t.status,
    }))
    .filter((t) => Boolean(t.name));

  const latestSession = recentSessions[0] ?? null;
  const topRecommendedTopic = recommendedTopics[0] ?? null;

  return (
    <div className="si-workspace-bg min-h-screen text-[#18223F] md:flex">
      <Sidebar />
      <main className="min-w-0 flex-1 px-4 py-5 sm:px-6 lg:px-8 lg:py-6">
        <div className="si-page-enter mx-auto max-w-[1500px]">
          <DashboardHeader />

          {/* Hero Banner */}
          <section className="mb-5 flex flex-col justify-between gap-4 rounded-2xl border border-[#D9E0FF] bg-gradient-to-r from-[#EEF1FF] via-[#F2F5FF] to-[#EAF7F8] p-5 shadow-[0_4px_20px_rgba(69,87,219,.06)] sm:flex-row sm:items-center sm:px-6 sm:py-5">
            <div className="max-w-3xl">
              <p className="mb-1.5 text-[11px] font-bold uppercase tracking-wider text-[#4557DB]">
                {hasData ? 'LỘ TRÌNH CỦA BẠN' : 'BẮT ĐẦU HÀNH TRÌNH'}
              </p>
              <h2 className="text-xl font-extrabold tracking-tight text-[#18223F] sm:text-2xl">
                {hasData
                  ? 'Tiếp tục luyện tập phỏng vấn'
                  : 'Hãy bắt đầu buổi phỏng vấn đầu tiên'}
              </h2>
              {hasData && latestSession && (
                <p className="mt-1.5 flex flex-wrap items-center gap-2 text-sm font-semibold text-[#18223F]">
                  <span>{latestSession.positionName || latestSession.title || 'Buổi gần nhất'}</span>
                  {latestSession.level && (
                    <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-[#4557DB]">
                      {formatLevel(latestSession.level)}
                    </span>
                  )}
                </p>
              )}
              <p className="mt-2 text-xs leading-5 text-[#657493] sm:text-sm sm:leading-6">
                {hasData && latestSession
                  ? `Buổi gần nhất: ${formatShortDate(latestSession.createdAt)}${
                      latestSession.score != null
                        ? ` · Điểm đạt được: ${Math.round(latestSession.score)}/100`
                        : ''
                    }`
                  : 'Hoàn thành một buổi luyện tập để Smart Interview phân tích năng lực chuyên môn, giọng nói và gợi ý lộ trình phù hợp.'}
              </p>
              <div className="mt-4 flex flex-wrap gap-2.5">
                <Link
                  href="/interview/setup"
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-[#4557DB] px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#3848BE]"
                >
                  Bắt đầu phỏng vấn
                </Link>
                {hasData && (
                  <Link
                    href="/progress"
                    className="inline-flex items-center justify-center rounded-xl border border-[#DFE6F5] bg-white px-4 py-2.5 text-sm font-semibold text-[#18223F] transition hover:bg-[#FAFBFF]"
                  >
                    Xem tiến bộ chi tiết
                  </Link>
                )}
              </div>
            </div>
            <div className="hidden shrink-0 pr-2 sm:block">
              <SoundOrb size="lg" />
            </div>
          </section>

          {loading ? (
            <div className="flex min-h-[240px] flex-col items-center justify-center rounded-2xl border border-[#DFE6F5] bg-white p-8 text-center">
              <Loader2 size={26} className="animate-spin text-[#4557DB]" />
              <p className="mt-3 text-xs font-semibold text-[#657493]">
                Đang tải dữ liệu tổng quan...
              </p>
            </div>
          ) : error ? (
            <div className="flex min-h-[220px] flex-col items-center justify-center rounded-2xl border border-[#DFE6F5] bg-white p-8 text-center">
              <AlertTriangle size={26} className="text-[#C94C5C]" />
              <p className="mt-3 text-sm font-bold text-[#18223F]">
                Không thể tải tổng quan
              </p>
              <p className="mt-1 max-w-md text-xs text-[#657493]">{error}</p>
              <button
                type="button"
                onClick={() => void fetchSummary()}
                className="mt-4 inline-flex items-center gap-2 rounded-xl bg-[#4557DB] px-4 py-2 text-xs font-semibold text-white transition hover:bg-[#3848BE]"
              >
                <RefreshCw size={14} /> Thử lại
              </button>
            </div>
          ) : (
            <>
              {/* KPI Stat Cards */}
              <section className="mb-5 grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
                <StatCard
                  label="Tổng số buổi"
                  value={hasData ? String(summary!.totalSessions) : '--'}
                  hint={hasData ? 'Buổi phỏng vấn' : 'Chưa có dữ liệu'}
                  icon={Mic}
                  tone="indigo"
                />
                <StatCard
                  label="Điểm trung bình"
                  value={
                    hasData && summary?.averageScore != null
                      ? `${Math.round(summary.averageScore)}/100`
                      : '--'
                  }
                  hint={hasData ? 'Trung bình câu chính' : 'Chưa có dữ liệu'}
                  icon={TrendingUp}
                  tone="teal"
                  positive={hasData && (summary?.averageScore ?? 0) >= 70}
                />
                <StatCard
                  label="Câu hỏi đã trả lời"
                  value={hasData ? String(summary!.totalQuestionsAnswered) : '--'}
                  hint={hasData ? 'Tổng số câu đã luyện' : 'Chưa có dữ liệu'}
                  icon={MessageSquareText}
                  tone="green"
                />
                <StatCard
                  label="Chủ đề cần cải thiện"
                  value={hasData ? String(recommendedTopics.length) : '--'}
                  hint={hasData ? 'Chủ đề ưu tiên luyện' : 'Chưa có dữ liệu'}
                  icon={Target}
                  tone="amber"
                />
              </section>

              {/* Progress Chart + Skill Bars */}
              <section className="mb-5 grid gap-5 xl:grid-cols-[1.45fr_1fr]">
                <article className="rounded-2xl border border-[#DFE6F5] bg-white p-5 shadow-[0_2px_10px_rgba(35,55,105,.02)]">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h2 className="text-base font-bold text-[#18223F]">Tiến bộ của bạn</h2>
                      <p className="mt-1 text-xs text-[#657493]">
                        Điểm phỏng vấn trong các buổi gần đây
                      </p>
                    </div>
                    <span className="rounded-full bg-[#EEF1FF] px-3 py-1.5 text-[11px] font-semibold text-[#4557DB]">
                      {chartPoints.length > 0
                        ? `${chartPoints.length} buổi gần nhất`
                        : 'Chưa có dữ liệu'}
                    </span>
                  </div>
                  <ProgressChart empty={!hasData} points={chartPoints} />
                </article>

                <article className="rounded-2xl border border-[#DFE6F5] bg-white p-5 shadow-[0_2px_10px_rgba(35,55,105,.02)]">
                  <h2 className="mb-4 text-base font-bold text-[#18223F]">Năng lực phỏng vấn</h2>
                  <SkillBars empty={!hasData} skills={skillBars} />
                </article>
              </section>

              {/* Recommended Topics */}
              <div className="mb-5">
                <TopicCards empty={!hasData} topics={recommendedTopics} />
              </div>

              {/* Recent History */}
              <RecentHistory empty={!hasData} sessions={recentSessions} />

              {/* AI Recommendation Footer Card (only when user has practice data to avoid duplicate empty CTA) */}
              {hasData && (
                <section className="mt-5 flex flex-col items-start justify-between gap-4 rounded-2xl border border-[#DFE6F5] bg-white p-5 shadow-[0_2px_10px_rgba(35,55,105,.02)] sm:flex-row sm:items-center">
                  <div className="flex items-start gap-3">
                    <span className="rounded-xl bg-[#EEF1FF] p-2.5 text-[#4557DB]">
                      <Sparkles size={18} />
                    </span>
                    <div>
                      <h2 className="text-sm font-bold text-[#18223F]">AI đề xuất cho bạn</h2>
                      <p className="mt-1 text-xs leading-5 text-[#657493] sm:text-sm">
                        {topRecommendedTopic
                          ? `Hãy luyện thêm ${topRecommendedTopic.name} (${Math.round(topRecommendedTopic.score)}%) để cải thiện kết quả phỏng vấn tiếp theo.`
                          : 'Tiếp tục duy trì luyện tập đều đặn và thử nâng độ khó để mở rộng phạm vi kiến thức.'}
                      </p>
                    </div>
                  </div>
                  <Link
                    href={
                      topRecommendedTopic
                        ? `/interview/setup?topic=${encodeURIComponent(topRecommendedTopic.name)}`
                        : '/interview/setup'
                    }
                    className="inline-flex shrink-0 items-center gap-1.5 text-xs font-semibold text-[#4557DB] hover:underline sm:text-sm"
                  >
                    Luyện tập ngay <ArrowRight size={15} />
                  </Link>
                </section>
              )}
            </>
          )}

          <p className="mt-6 text-center text-xs text-[#8995AC]">
            © 2026 Smart Interview · Từng buổi luyện tập, một bước tiến mới.
          </p>
        </div>
      </main>
    </div>
  );
}
