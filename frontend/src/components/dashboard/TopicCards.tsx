import Link from 'next/link';

export interface RecommendedTopicItem {
  name: string;
  score: number;
  status?: string;
}

const TOPIC_STATUS_MAP: Record<string, string> = {
  PRIORITY: 'Cần ưu tiên',
  HIGH_PRIORITY: 'Cần ưu tiên',
  WEAK: 'Cần ưu tiên',
  NEEDS_IMPROVEMENT: 'Cần cải thiện',
  NEED_IMPROVEMENT: 'Cần cải thiện',
  IMPROVE: 'Cần cải thiện',
  AVERAGE: 'Trung bình',
  MODERATE: 'Trung bình',
  STABLE: 'Ổn định',
  GOOD: 'Tốt',
  STRONG: 'Vững vàng',
};

function formatTopicStatus(status: string | undefined, score: number): string {
  if (status) {
    const key = status.trim().toUpperCase().replace(/\s+/g, '_');
    if (TOPIC_STATUS_MAP[key]) return TOPIC_STATUS_MAP[key];
    // If backend already returns Vietnamese text, preserve it
    if (!/^[A-Z0-9_]+$/.test(status.trim())) return status.trim();
  }
  if (score < 60) return 'Cần ưu tiên';
  if (score < 75) return 'Cần cải thiện';
  return 'Ổn định';
}

export default function TopicCards({
  empty = false,
  topics = [],
}: {
  empty?: boolean;
  topics?: RecommendedTopicItem[];
}) {
  if (empty || topics.length === 0) {
    return (
      <div className="rounded-2xl border border-[#DFE6F5] bg-white p-5 shadow-[0_2px_10px_rgba(35,55,105,.02)]">
        <h2 className="text-base font-bold text-[#18223F]">Chủ đề nên luyện thêm</h2>
        <p className="mt-1.5 text-xs text-[#657493]">
          Chủ đề gợi ý sẽ xuất hiện sau khi bạn hoàn thành buổi phỏng vấn đầu tiên.
        </p>
      </div>
    );
  }

  return (
    <section>
      <h2 className="mb-3 text-base font-bold text-[#18223F]">Chủ đề nên luyện thêm</h2>
      <div className="grid gap-3 md:grid-cols-3">
        {topics.map((topic) => {
          const score = Math.max(0, Math.min(100, Math.round(topic.score)));
          const statusLabel = formatTopicStatus(topic.status, score);
          const pillTone =
            score < 60
              ? 'bg-[#FFF0F1] text-[#C94C5C]'
              : score < 75
                ? 'bg-[#FFF5DE] text-[#9B6B0B]'
                : 'bg-[#E8F7F7] text-[#228A96]';
          return (
            <article
              key={topic.name}
              className="rounded-2xl border border-[#DFE6F5] bg-white p-4 shadow-[0_2px_10px_rgba(35,55,105,.02)] transition hover:border-[#C5D1F0]"
            >
              <div className="flex items-center justify-between gap-3">
                <h3 className="truncate text-sm font-bold text-[#18223F]">{topic.name}</h3>
                <span className="shrink-0 text-base font-extrabold text-[#4557DB]">{score}%</span>
              </div>
              <div className="mt-3.5 flex items-center justify-between gap-2">
                <span className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${pillTone}`}>
                  {statusLabel}
                </span>
                <Link
                  href={`/interview/setup?topic=${encodeURIComponent(topic.name)}`}
                  className="text-xs font-semibold text-[#4557DB] hover:underline"
                >
                  Luyện ngay →
                </Link>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
