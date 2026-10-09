"use client";

import { useState } from "react";
import { Image as ImageIcon, ImageOff } from "lucide-react";

type MediaSlotProps = {
  src: string;
  alt: string;
  label: string;
  aspect?: "video" | "wide" | "square";
  className?: string;
};

/** Image slot with a friendly fallback until the developer adds the image under /public. */
export default function MediaSlot({ src, alt, label, aspect = "wide", className = "" }: MediaSlotProps) {
  const [failed, setFailed] = useState(false);
  const aspectClass = aspect === "video" ? "aspect-video" : aspect === "square" ? "aspect-square" : "aspect-[16/7]";

  return (
    <figure className={`group relative isolate overflow-hidden rounded-3xl border border-border-soft bg-gradient-to-br from-[#EEF1FF] via-white to-[#EAF7F6] ${aspectClass} ${className}`}>
      {!failed ? (
        <img
          src={src}
          alt={alt}
          loading="lazy"
          onError={() => setFailed(true)}
          className="absolute inset-0 h-full w-full object-cover transition duration-700 group-hover:scale-[1.04]"
        />
      ) : (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 p-5 text-center">
          <span className="rounded-2xl border border-white bg-white/90 p-4 text-brand-primary shadow-sm"><ImageIcon size={28} /></span>
          <div>
            <p className="text-sm font-bold text-text-main">Chỗ chèn hình ảnh</p>
            <p className="mt-1 max-w-xs text-xs leading-5 text-text-muted">Thêm file <code>{src.replace(/^\//, "")}</code> vào thư mục <code>public/</code>.</p>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full bg-white/90 px-3 py-1.5 text-[10px] font-semibold text-text-muted"><ImageOff size={12}/>{label}</span>
        </div>
      )}
      {!failed && <figcaption className="absolute inset-x-3 bottom-3 flex items-center gap-2 rounded-xl bg-white/90 px-3 py-2 text-xs font-semibold text-text-main shadow-sm backdrop-blur"><ImageIcon size={14} className="shrink-0 text-brand-primary"/>{label}</figcaption>}
    </figure>
  );
}
