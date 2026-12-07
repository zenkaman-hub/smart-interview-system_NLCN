import { TrendingUp } from 'lucide-react';

export interface ProgressChartPoint {
  label: string;
  score: number;
}

export default function ProgressChart({
  empty = false,
  points = [],
}: {
  empty?: boolean;
  points?: ProgressChartPoint[];
}) {
  if (empty || points.length === 0) {
    return (
      <div className="flex min-h-[200px] flex-col items-center justify-center text-center">
        <span className="mb-3 grid h-11 w-11 place-items-center rounded-2xl bg-[#EEF1FF] text-[#4557DB]">
          <TrendingUp size={20} />
        </span>
        <p className="text-sm font-bold text-[#18223F]">Chưa có dữ liệu tiến bộ</p>
        <p className="mt-1.5 text-xs text-[#657493]">
          Hoàn thành buổi đầu tiên để bắt đầu theo dõi xu hướng điểm số.
        </p>
      </div>
    );
  }

  if (points.length === 1) {
    const singleScore = Math.max(0, Math.min(100, Math.round(points[0].score)));
    return (
      <div className="flex min-h-[200px] flex-col items-center justify-center text-center">
        <div className="grid h-20 w-20 place-items-center rounded-full border-[6px] border-[#4557DB] text-xl font-extrabold text-[#18223F]">
          {singleScore}
        </div>
        <p className="mt-3 text-sm font-bold text-[#18223F]">Buổi đầu tiên ({points[0].label})</p>
        <p className="mt-1 text-xs text-[#657493]">
          Hoàn thành thêm buổi luyện tập để quan sát xu hướng điểm số.
        </p>
      </div>
    );
  }

  const width = 620;
  const height = 210;
  const padLeft = 36;
  const padRight = 22;
  const padTop = 24;
  const padBottom = 34;
  const innerW = width - padLeft - padRight;
  const innerH = height - padTop - padBottom;
  const stepX = innerW / Math.max(1, points.length - 1);

  const coords = points.map((pt, idx) => {
    const score = Math.max(0, Math.min(100, pt.score));
    return {
      x: padLeft + idx * stepX,
      y: padTop + innerH - (score / 100) * innerH,
      score: Math.round(score),
      label: pt.label,
    };
  });

  const polyline = coords.map((c) => `${c.x},${c.y}`).join(' ');
  const baselineY = padTop + innerH;

  return (
    <div className="w-full pt-3">
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="h-auto w-full"
        role="img"
        aria-label="Biểu đồ điểm phỏng vấn gần đây"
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
                stroke="#E5EAF5"
                strokeWidth="1"
              />
              <text x="4" y={y + 4} fontSize="10" fill="#8290AB">
                {v}
              </text>
            </g>
          );
        })}
        <polygon
          points={`${coords[0].x},${baselineY} ${polyline} ${coords[coords.length - 1].x},${baselineY}`}
          fill="#EEF1FF"
        />
        <polyline
          points={polyline}
          fill="none"
          stroke="#4557DB"
          strokeWidth="2.5"
          strokeLinejoin="round"
          strokeLinecap="round"
        />
        {coords.map((c, index) => (
          <g key={index}>
            <circle cx={c.x} cy={c.y} r="3.5" fill="#4557DB" stroke="white" strokeWidth="1.5" />
            <text
              x={c.x}
              y={Math.max(14, c.y - 10)}
              textAnchor="middle"
              fontSize="11"
              fontWeight="600"
              fill="#4557DB"
            >
              {c.score}
            </text>
            <text x={c.x} y={height - 10} textAnchor="middle" fontSize="10" fill="#8290AB">
              {c.label}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}
