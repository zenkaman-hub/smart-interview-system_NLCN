"use client";

import { useState } from "react";
import { Image as ImageIcon } from "lucide-react";

type MediaSlotProps = {
  src: string;
  alt: string;
  label: string;
  aspect?: "video" | "wide" | "square";
  className?: string;
};

/** Image slot with a graceful fallback if the asset fails to load. */
export default function MediaSlot({ src, alt, label, aspect = "wide", className = "" }: MediaSlotProps) {
  const [failed, setFailed] = useState(false);
  const aspectClass = aspect === "video" ? "aspect-video" : aspect === "square" ? "aspect-square" : "aspect-[16/7]";

  return (
    <figure className={`group relative isolate overflow-hidden rounded-2xl border border-border-soft bg-gradient-to-br from-surface-soft via-white to-[#EAF7F6] shadow-sm ${aspectClass} ${className}`}>
      {!failed ? (
        <img
          src={src}
          alt={alt}
          loading="lazy"
          onError={() => setFailed(true)}
          className="absolute inset-0 h-full w-full object-cover transition duration-700 group-hover:scale-[1.03]"
        />
      ) : (
        <div className="absolute inset-0 flex flex-col items-center justify-center gap-2.5 p-5 text-center">
          <span className="rounded-2xl border border-white bg-white/90 p-3.5 text-brand-primary shadow-sm">
            <ImageIcon size={24} />
          </span>
          <div>
            <p className="text-sm font-semibold text-text-main">{label}</p>
            <p className="mt-1 text-xs text-text-muted">Hình ảnh minh họa đang được cập nhật.</p>
          </div>
        </div>
      )}
      {!failed && (
        <figcaption className="absolute bottom-3 left-3 inline-flex max-w-[calc(100%-1.5rem)] items-center gap-2 rounded-xl border border-white/70 bg-white/90 px-3 py-1.5 text-xs font-semibold text-text-main shadow-sm backdrop-blur-md">
          <span className="h-2 w-2 shrink-0 rounded-full bg-brand-primary" />
          <span className="truncate">{label}</span>
        </figcaption>
      )}
    </figure>
  );
}
