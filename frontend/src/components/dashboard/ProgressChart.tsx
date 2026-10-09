const values = [64, 68, 70, 74, 76, 78];
export default function ProgressChart({ empty = false }: { empty?: boolean }) {
  if (empty) return <div className="flex min-h-[220px] flex-col items-center justify-center text-center"><div className="mb-3 text-3xl text-slate-400">↗</div><p className="text-sm font-semibold">Chưa có dữ liệu tiến bộ</p><p className="mt-2 text-xs text-text-muted">Hoàn thành buổi đầu tiên để bắt đầu theo dõi.</p></div>;
  const points = values.map((value, index) => `${48 + index * 108},${150 - (value - 60) * 4.2}`).join(" ");
  return <div className="w-full pt-3"><svg viewBox="0 0 620 210" className="h-auto w-full" role="img" aria-label="Biểu đồ điểm phỏng vấn tăng từ 64 lên 78">
    {[60, 70, 80, 90].map((v) => { const y = 150 - (v - 60) * 4.2; return <g key={v}><line x1="32" y1={y} x2="600" y2={y} stroke="#E5EAF5" strokeWidth="1"/><text x="4" y={y + 4} fontSize="10" fill="#8290AB">{v}</text></g>; })}
    <polygon points={`48,150 ${points} 588,150`} fill="#EEF1FF"/><polyline points={points} fill="none" stroke="#4557DB" strokeWidth="2.5" strokeLinejoin="round" strokeLinecap="round"/>
    {values.map((value, index) => { const x = 48 + index * 108; const y = 150 - (value - 60) * 4.2; return <g key={index}><circle cx={x} cy={y} r="3.5" fill="#4557DB" stroke="white" strokeWidth="1.5"/><text x={x} y={y - 12} textAnchor="middle" fontSize="11" fontWeight="600" fill="#4557DB">{value}</text><text x={x} y="176" textAnchor="middle" fontSize="10" fill="#8290AB">0{index + 1}</text></g>; })}
  </svg></div>;
}
