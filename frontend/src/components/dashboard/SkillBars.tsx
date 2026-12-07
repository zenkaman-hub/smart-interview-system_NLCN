import Link from 'next/link';

export interface SkillBarItem {
  label: string;
  value: number;
}

const DEFAULT_EMPTY_SKILLS = [
  'Nội dung chuyên môn',
  'Độ sát câu hỏi',
  'Độ phủ từ khóa',
  'Mức độ đầy đủ',
];

const SKILL_LABEL_MAP: Record<string, string> = {
  content: 'Nội dung chuyên môn',
  'content score': 'Nội dung chuyên môn',
  relevance: 'Độ sát câu hỏi',
  'keyword coverage': 'Độ phủ từ khóa',
  keyword_coverage: 'Độ phủ từ khóa',
  completeness: 'Mức độ đầy đủ',
  clarity: 'Độ rõ ràng',
  confidence: 'Sự tự tin',
  communication: 'Kỹ năng giao tiếp',
  'technical depth': 'Chiều sâu kỹ thuật',
  technical_depth: 'Chiều sâu kỹ thuật',
  structure: 'Cấu trúc trình bày',
  fluency: 'Độ trôi chảy',
};

function formatSkillLabel(raw: string): string {
  const key = raw.trim().toLowerCase();
  return SKILL_LABEL_MAP[key] ?? raw;
}

export default function SkillBars({
  empty = false,
  skills = [],
}: {
  empty?: boolean;
  skills?: SkillBarItem[];
}) {
  const showEmpty = empty || skills.length === 0;
  const rows = showEmpty
    ? DEFAULT_EMPTY_SKILLS.map((label) => ({ label, value: 0 }))
    : skills.map((s) => ({ label: formatSkillLabel(s.label), value: s.value }));

  return (
    <div className="space-y-4">
      {rows.map((skill) => {
        const clamped = Math.max(0, Math.min(100, Math.round(skill.value)));
        return (
          <div key={skill.label}>
            <div className="mb-1.5 flex items-center justify-between gap-3 text-xs">
              <span className="truncate font-medium text-[#657493]">{skill.label}</span>
              <span className="shrink-0 font-bold text-[#18223F]">
                {showEmpty ? '--' : `${clamped}%`}
              </span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-[#EEF1FF]">
              <div
                className="h-full rounded-full bg-[#4557DB] transition-all"
                style={{ width: `${showEmpty ? 0 : clamped}%` }}
              />
            </div>
          </div>
        );
      })}
      {showEmpty ? (
        <p className="pt-1 text-xs text-[#8793AD]">
          Kết quả phân tích năng lực sẽ hiển thị sau buổi phỏng vấn đầu tiên.
        </p>
      ) : (
        <Link
          href="/progress"
          className="inline-block pt-1 text-xs font-semibold text-[#4557DB] hover:underline"
        >
          Xem báo cáo chi tiết →
        </Link>
      )}
    </div>
  );
}
