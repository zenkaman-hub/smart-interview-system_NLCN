export default function SectionHeading({ eyebrow, title, description, centered = false }: { eyebrow?: string; title: string; description?: string; centered?: boolean }) {
  return <div className={`${centered ? "mx-auto text-center" : "text-left"} max-w-3xl`}>
    {eyebrow && <p className="mb-3 text-xs font-bold uppercase tracking-[.18em] text-brand-primary">{eyebrow}</p>}
    <h2 className="text-2xl font-bold leading-tight tracking-tight text-text-main sm:text-3xl">{title}</h2>
    {description && <p className="mt-3 text-sm leading-7 text-text-muted sm:text-base">{description}</p>}
  </div>;
}
