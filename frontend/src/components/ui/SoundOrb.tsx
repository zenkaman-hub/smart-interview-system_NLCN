import { Mic } from "lucide-react";

const bars = [12, 20, 28, 18, 32, 42, 26, 38, 30, 22, 14, 20, 12];
export default function SoundOrb({ size = "md" }: { size?: "sm" | "md" | "lg" }) {
  const dimensions = size === "lg" ? "h-52 w-52" : size === "sm" ? "h-28 w-28" : "h-40 w-40";
  const mic = size === "lg" ? "h-16 w-16" : size === "sm" ? "h-11 w-11" : "h-14 w-14";
  return (
    <div className={`relative flex ${dimensions} items-center justify-center rounded-full border border-brand-primary/15 bg-white/40`}>
      <div className={`absolute top-1/2 flex -translate-y-[125%] items-center justify-center rounded-2xl border border-border-soft bg-white text-brand-primary shadow-sm ${mic}`}><Mic size={size === "lg" ? 29 : 23} strokeWidth={1.6} /></div>
      <div className="mt-7 flex h-12 items-center justify-center gap-1">
        {bars.map((height, index) => <span key={index} className={`w-1 rounded-full ${index % 3 === 0 ? "bg-brand-teal" : "bg-brand-primary"}`} style={{ height: `${height}px` }} />)}
      </div>
    </div>
  );
}
