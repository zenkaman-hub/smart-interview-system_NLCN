import type { LucideIcon } from 'lucide-react';

export type StatTone = 'indigo' | 'teal' | 'amber' | 'green';

export interface StatCardProps {
  label: string;
  value: string;
  hint: string;
  icon: LucideIcon;
  positive?: boolean;
  tone?: StatTone;
}

const TONE_STYLES: Record<StatTone, { iconBox: string; hint: string }> = {
  indigo: { iconBox: 'bg-[#EEF1FF] text-[#4557DB]', hint: 'text-[#8793AD]' },
  teal: { iconBox: 'bg-[#E8F7F7] text-[#228A96]', hint: 'text-[#228A96]' },
  green: { iconBox: 'bg-[#E7F7F1] text-[#168267]', hint: 'text-[#168267]' },
  amber: { iconBox: 'bg-[#FFF5DE] text-[#B7791F]', hint: 'text-[#9B6B0B]' },
};

export default function StatCard({
  label,
  value,
  hint,
  icon: Icon,
  positive = false,
  tone,
}: StatCardProps) {
  const resolvedTone: StatTone = tone ?? (positive ? 'teal' : 'indigo');
  const style = TONE_STYLES[resolvedTone];

  return (
    <article className="rounded-2xl border border-[#DFE6F5] bg-white p-4 shadow-[0_2px_12px_rgba(24,34,63,.035)] transition duration-200 hover:-translate-y-0.5 hover:border-[#C5D1F0] hover:shadow-[0_8px_22px_rgba(24,34,63,.06)]">
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs font-medium text-[#657493]">{label}</p>
        <span
          className={`grid h-8 w-8 shrink-0 place-items-center rounded-xl ${style.iconBox}`}
        >
          <Icon size={16} />
        </span>
      </div>
      <p className="mt-2.5 text-2xl font-extrabold leading-none tracking-tight text-[#18223F]">
        {value}
      </p>
      <p className={`mt-2 text-[11px] font-medium ${positive ? style.hint : 'text-[#8793AD]'}`}>
        {hint}
      </p>
    </article>
  );
}
