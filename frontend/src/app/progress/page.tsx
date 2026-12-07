'use client';

import { useCallback, useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  AlertTriangle,
  ArrowRight,
  ChartNoAxesCombined,
  Flame,
  Lightbulb,
  Loader2,
  RefreshCw,
  Trophy,
} from 'lucide-react';
import {
  AppShell,
  Badge,
  Card,
  EmptyState,
  PageHeading,
  PrimaryButton,
} from '@/components/layout/AppShell';
import { ApiError, apiClient } from '@/lib/apiClient';

interface ScoreTrendPoint {
  sessionId?: number;
  date: string;
  label?: string;
  score: number;
  positionName?: string | null;
}

interface TopicMasteryItem {
  topicName: string;
  averageScore: number;
  questionCount?: number;
  sessionCount?: number;
}

interface WeakestTopicItem {
  topicName: string;
  averageScore: number;
  questionCount?: number;
  recommendation?: string | null;
}

interface ProgressResponse {
  days?: number;
  totalSessions: number;
  averageScore?: number | null;
  bestScore?: number | null;
  practiceStreakDays: number;
  scoreTrend?: ScoreTrendPoint[];
  topicMastery?: TopicMasteryItem[];
  weakestTopics?: WeakestTopicItem[];
}

const DAY_OPTIONS = [
  { value: 7, label: '7 ngày' },
  { value: 30, label: '30 ngày' },
  { value: 90, label: '90 ngày' },
] as const;

function formatShortDate(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso.slice(0, 10);
  return d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' });
}

export default function ProgressPage() {
  const router = useRouter();
  const [days, setDays] = useState<7 | 30 | 90>(30);
  const [data, setData] = useState<ProgressResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchProgress = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get<ProgressResponse>(`/progress?days=${days}`);
      setData(res);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể tải dữ liệu tiến bộ. Vui lòng thử lại.'
      );
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    void fetchProgress();
  }, [fetchProgress]);

  const trend = data?.scoreTrend ?? [];
  const topicMastery = data?.topicMastery ?? [];
  const weakestTopics = data?.weakestTopics ?? [];
  const hasData = Boolean(data && data.totalSessions > 0);

  return (
    <AppShell
      active="/progress"
      title="Tiến bộ của bạn"
      description="Theo dõi xu hướng điểm số, mức độ thành thạo chủ đề và kế hoạch luyện tập."
      action={
        <PrimaryButton href="/interview/setup">
          Tạo buổi luyện <ArrowRight size={15} />
        </PrimaryButton>
      }
    >
      <PageHeading
        title="Tiến bộ của bạn"
        description={`Tổng hợp kết quả luyện tập trong ${days} ngày gần đây để xác định chủ đề nên ưu tiên.`}
      >
        <div className="inline-flex rounded-xl border border-[#DFE6F5] bg-white p-1">
          {DAY_OPTIONS.map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => setDays(opt.value)}
              className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                days === opt.value
                  ? 'bg-[#4557DB] text-white'
                  : 'text-[#657493] hover:text-[#18223F]'
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </PageHeading>

      {loading ? (
        <Card className="flex min-h-[300px] flex-col items-center justify-center text-center">
          <Loader2 size={26} className="animate-spin text-[#4557DB]" />
          <p className="mt-3 text-xs font-semibold text-[#657493]">
            Đang tải dữ liệu tiến bộ...
          </p>
        </Card>
      ) : error ? (
        <Card>
          <EmptyState
            icon={AlertTriangle}
            title="Không thể tải dữ liệu tiến bộ"
            description={error}
            action={
              <PrimaryButton onClick={() => void fetchProgress()}>
                <RefreshCw size={15} /> Thử lại
              </PrimaryButton>
            }
          />
        </Card>
      ) : !hasData ? (
        <Card>
          <EmptyState
            icon={ChartNoAxesCombined}
            title="Chưa có dữ liệu tiến bộ"
            description={`Bạn chưa hoàn thành buổi phỏng vấn nào trong ${days} ngày qua. Hãy bắt đầu buổi luyện tập đầu tiên để theo dõi xu hướng điểm số.`}
            action={
              <PrimaryButton href="/interview/setup">Bắt đầu buổi đầu tiên</PrimaryButton>
            }
          />
        </Card>
      ) : (
        <>
          {/* KPI Stats */}
          <div className="mb-5 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <Card>
              <p className="text-xs text-[#8793AD]">Buổi hoàn thành</p>
              <b className="mt-2 block text-2xl">{data!.totalSessions}</b>
              <p className="mt-2 text-[10px] leading-4 text-[#8793AD]">
                Trong {days} ngày gần đây
              </p>
            </Card>
            <Card>
              <p className="text-xs text-[#8793AD]">Điểm trung bình</p>
              <b className="mt-2 block text-2xl">
                {data!.averageScore != null ? `${Math.round(data!.averageScore)}/100` : '—'}
              </b>
              <p className="mt-2 text-[10px] leading-4 text-[#8793AD]">
                Điểm trung bình câu hỏi chính
              </p>
            </Card>
            <Card>
              <div className="flex items-center justify-between">
                <p className="text-xs text-[#8793AD]">Điểm cao nhất</p>
                <Trophy size={15} className="text-[#4557DB]" />
              </div>
              <b className="mt-2 block text-2xl">
                {data!.bestScore != null ? `${Math.round(data!.bestScore)}/100` : '—'}
              </b>
              <p className="mt-2 text-[10px] leading-4 text-[#8793AD]">
                Thành tích tốt nhất trong kỳ
              </p>
            </Card>
            <Card>
              <div className="flex items-center justify-between">
                <p className="text-xs text-[#8793AD]">Chuỗi luyện tập</p>
                <Flame size={15} className="text-[#D97706]" />
              </div>
              <b className="mt-2 block text-2xl">{data!.practiceStreakDays} ngày</b>
              <p className="mt-2 text-[10px] leading-4 text-[#8793AD]">
                Số ngày luyện tập liên tiếp
              </p>
            </Card>
          </div>

          {/* Score Trend + Topic Mastery */}
          <div className="grid gap-5 xl:grid-cols-[1.4fr_1fr]">
            <Card>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <h3 className="font-bold">Xu hướng điểm phỏng vấn</h3>
                  <p className="mt-1 text-xs text-[#8793AD]">
                    Điểm tổng theo các buổi đã hoàn thành · {days} ngày gần đây
                  </p>
                </div>
                <Badge tone="blue">{trend.length} buổi</Badge>
              </div>

              {trend.length === 0 ? (
                <div className="flex min-h-[240px] flex-col items-center justify-center text-center">
                  <p className="text-sm font-semibold text-[#18223F]">
                    Chưa có điểm số trong khoảng thời gian này
                  </p>
                  <p className="mt-1 text-xs text-[#8793AD]">
                    Thử chọn khung thời gian dài hơn hoặc hoàn thành buổi phỏng vấn mới.
                  </p>
                </div>
              ) : trend.length === 1 ? (
                <div className="flex min-h-[260px] flex-col items-center justify-center">
                  <div className="grid h-24 w-24 place-items-center rounded-full border-[7px] border-[#4557DB] text-2xl font-extrabold">
                    {Math.round(trend[0].score)}
                  </div>
                  <p className="mt-4 text-sm font-bold">Một buổi đã hoàn thành</p>
                  <p className="mt-1 text-xs text-[#8793AD]">
                    {formatShortDate(trend[0].date)} · Hoàn thành thêm buổi nữa để xem đường xu hướng.
                  </p>
                </div>
              ) : (
                <div className="mt-5">
                  {(() => {
                    const width = 640;
                    const height = 270;
                    const padLeft = 46;
                    const padRight = 24;
                    const padTop = 32;
                    const padBottom = 34;
                    const innerW = width - padLeft - padRight;
                    const innerH = height - padTop - padBottom;
                    const stepX = innerW / Math.max(1, trend.length - 1);

                    const coords = trend.map((pt, idx) => {
                      const clamped = Math.max(0, Math.min(100, pt.score));
                      return {
                        x: padLeft + idx * stepX,
                        y: padTop + innerH - (clamped / 100) * innerH,
                        score: Math.round(clamped),
                        label: pt.label || formatShortDate(pt.date),
                      };
                    });

                    const polyPoints = coords.map((c) => `${c.x},${c.y}`).join(' ');
                    const areaPath = `M ${coords
                      .map((c) => `${c.x} ${c.y}`)
                      .join(' L ')} L ${coords[coords.length - 1].x} ${
                      padTop + innerH
                    } L ${coords[0].x} ${padTop + innerH} Z`;

                    return (
                      <svg
                        viewBox={`0 0 ${width} ${height}`}
                        className="w-full"
                        role="img"
                        aria-label="Biểu đồ xu hướng điểm phỏng vấn"
                      >
                        {[0, 25, 50, 75, 100].map((v) => {
                          const y = padTop + innerH - (v / 100) * innerH;
                          return (
                            <g key={v}>
                              <line
                                x1={padLeft}
                                y1={y}
                                x2={width - padRight}
                                y2={y}
                                stroke="#E8EDF7"
                                strokeWidth="1"
                              />
                              <text x="6" y={y + 4} fill="#8793AD" fontSize="11">
                                {v}
                              </text>
                            </g>
                          );
                        })}
                        <path d={areaPath} fill="#EEF1FF" />
                        <polyline
                          points={polyPoints}
                          fill="none"
                          stroke="#4557DB"
                          strokeWidth="3"
                          strokeLinecap="round"
                          strokeLinejoin="round"
                        />
                        {coords.map((c, idx) => {
                          const labelStep = coords.length > 10 ? Math.ceil(coords.length / 8) : 1;
                          const showLabel = idx % labelStep === 0 || idx === coords.length - 1;
                          return (
                            <g key={idx}>
                              <circle
                                cx={c.x}
                                cy={c.y}
                                r="4"
                                fill="#4557DB"
                                stroke="white"
                                strokeWidth="2"
                              />
                              {showLabel && (
                                <>
                                  <text
                                    x={c.x}
                                    y={Math.max(16, c.y - 12)}
                                    textAnchor="middle"
                                    fill="#4557DB"
                                    fontSize="11"
                                    fontWeight="700"
                                  >
                                    {c.score}
                                  </text>
                                  <text
                                    x={c.x}
                                    y={height - 10}
                                    textAnchor="middle"
                                    fill="#8793AD"
                                    fontSize="10"
                                  >
                                    {c.label}
                                  </text>
                                </>
                              )}
                            </g>
                          );
                        })}
                      </svg>
                    );
                  })()}
                </div>
              )}
            </Card>

            <Card>
              <h3 className="font-bold">Mức độ thành thạo theo chủ đề</h3>
              <p className="mt-1 text-xs text-[#8793AD]">
                Điểm trung bình theo từng chủ đề bạn đã luyện tập.
              </p>

              {topicMastery.length > 0 ? (
                <div className="mt-5 space-y-4">
                  {topicMastery.map((topic) => {
                    const score = Math.max(0, Math.min(100, Math.round(topic.averageScore)));
                    return (
                      <div key={topic.topicName}>
                        <div className="mb-1.5 flex items-center justify-between gap-2 text-xs">
                          <span className="truncate text-[#657493]">
                            {topic.topicName}
                            {topic.questionCount != null && (
                              <span className="ml-1 text-[10px] text-[#8793AD]">
                                ({topic.questionCount} câu)
                              </span>
                            )}
                          </span>
                          <b className="shrink-0">{score}%</b>
                        </div>
                        <div className="h-2 rounded-full bg-[#EEF1FF]">
                          <div
                            className="h-full rounded-full bg-[#4557DB]"
                            style={{ width: `${score}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <p className="mt-5 rounded-xl bg-[#F7F9FF] p-4 text-xs text-[#8793AD]">
                  Chưa có dữ liệu phân theo chủ đề trong khoảng thời gian này.
                </p>
              )}

              {trend.length > 0 && trend[trend.length - 1].sessionId && (
                <button
                  type="button"
                  onClick={() =>
                    router.push(`/report/${trend[trend.length - 1].sessionId}`)
                  }
                  className="mt-5 inline-flex items-center gap-1 text-xs font-semibold text-[#4557DB] hover:underline"
                >
                  Xem báo cáo gần nhất <ArrowRight size={14} />
                </button>
              )}
            </Card>
          </div>

          {/* Weakest Topics */}
          {weakestTopics.length > 0 && (
            <div className="mt-5">
              <div className="mb-4">
                <h3 className="text-lg font-bold">Chủ đề nên ưu tiên luyện thêm</h3>
                <p className="mt-1 text-xs text-[#8793AD]">
                  Các chủ đề có điểm trung bình thấp nhất dựa trên lịch sử phỏng vấn của bạn.
                </p>
              </div>
              <div className="grid gap-4 md:grid-cols-3">
                {weakestTopics.map((topic) => {
                  const score = Math.round(topic.averageScore);
                  return (
                    <Card key={topic.topicName}>
                      <div className="flex items-start justify-between gap-2">
                        <h4 className="font-bold text-[#18223F]">{topic.topicName}</h4>
                        <b className="text-xl text-[#4557DB]">{score}%</b>
                      </div>
                      <div className="mt-3">
                        <Badge tone={score < 60 ? 'red' : 'amber'}>
                          {score < 60 ? 'Cần ưu tiên' : 'Nên luyện thêm'}
                        </Badge>
                      </div>
                      <p className="mt-3 text-xs leading-5 text-[#657493]">
                        {topic.recommendation ||
                          `Đã trả lời ${topic.questionCount ?? 0} câu hỏi thuộc chủ đề này. Luyện thêm để nâng điểm trung bình.`}
                      </p>
                      <PrimaryButton
                        className="mt-4 w-full"
                        href={`/interview/setup?topic=${encodeURIComponent(topic.topicName)}`}
                      >
                        Luyện chủ đề này <ArrowRight size={14} />
                      </PrimaryButton>
                    </Card>
                  );
                })}
              </div>
            </div>
          )}

          {/* Action Plan CTA */}
          <Card className="mt-5 !border-[#DCE3FA] !bg-[#EEF1FF]">
            <div className="flex flex-col gap-4 md:flex-row md:items-center">
              <span className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-white text-[#4557DB]">
                <Lightbulb size={21} />
              </span>
              <div className="flex-1">
                <h3 className="font-bold">Gợi ý kế hoạch luyện tập</h3>
                <p className="mt-1 text-xs leading-5 text-[#657493]">
                  {weakestTopics.length > 0
                    ? `Tập trung luyện một buổi phỏng vấn ngắn về ${weakestTopics
                        .slice(0, 2)
                        .map((t) => t.topicName)
                        .join(' và ')}, sau đó kiểm tra lại báo cáo để theo dõi mức độ cải thiện.`
                    : 'Duy trì nhịp độ luyện tập đều đặn để giữ chuỗi luyện tập và nâng cao điểm trung bình.'}
                </p>
              </div>
              <PrimaryButton
                href={
                  weakestTopics.length > 0
                    ? `/interview/setup?topic=${encodeURIComponent(weakestTopics[0].topicName)}`
                    : '/interview/setup'
                }
              >
                {weakestTopics.length > 0
                  ? `Luyện ${weakestTopics[0].topicName}`
                  : 'Luyện tập ngay'}{' '}
                <ArrowRight size={15} />
              </PrimaryButton>
            </div>
          </Card>
        </>
      )}
    </AppShell>
  );
}
