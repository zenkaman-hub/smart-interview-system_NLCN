import Link from "next/link";
import { Mic } from "lucide-react";

export default function BrandLogo({ href = "/", compact = false }: { href?: string; compact?: boolean }) {
  return (
    <Link href={href} className="inline-flex w-fit items-center gap-2.5 rounded-lg no-underline">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-primary text-white shadow-sm">
        <Mic size={21} strokeWidth={2} />
      </span>
      {!compact && <span className="text-[19px] font-bold tracking-tight text-text-main">Smart Interview</span>}
    </Link>
  );
}
