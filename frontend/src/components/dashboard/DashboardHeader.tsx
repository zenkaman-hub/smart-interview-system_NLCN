import { Bell, ChevronDown } from "lucide-react";
export default function DashboardHeader() {
  return <header className="mb-5 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
    <div><h1 className="text-2xl font-bold tracking-tight text-text-main sm:text-[27px]">Xin chào, Nguyễn Văn A 👋</h1><p className="mt-1.5 text-sm text-text-muted">Sẵn sàng cho buổi luyện phỏng vấn tiếp theo?</p></div>
    <div className="flex items-center gap-3"><button aria-label="Thông báo" className="relative flex h-10 w-10 items-center justify-center rounded-xl border border-border-soft bg-white text-text-muted"><Bell size={19}/><span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-brand-primary"/></button><button className="flex items-center gap-2.5 rounded-xl p-1.5 text-left hover:bg-white"><span className="flex h-9 w-9 items-center justify-center rounded-full bg-[#EEF1FF] text-xs font-bold text-brand-primary">NA</span><span className="hidden sm:block"><span className="block text-xs font-semibold">Nguyễn Văn A</span><span className="block text-[11px] text-text-muted">Backend Developer</span></span><ChevronDown size={15} className="text-text-muted"/></button></div>
  </header>;
}
