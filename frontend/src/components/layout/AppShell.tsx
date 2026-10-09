import Link from 'next/link';
import { Activity, ArrowUpRight, Bell, BookOpen, BriefcaseBusiness, ChartNoAxesCombined, CircleHelp, FileText, History, LayoutDashboard, Mic, Settings, ShieldCheck, Tags, Users } from 'lucide-react';
import type { ReactNode } from 'react';
import { Button } from '@/components/ui/Button';

const userNav = [
  { href: '/dashboard', label: 'Tổng quan', icon: LayoutDashboard },
  { href: '/interview/setup', label: 'Phỏng vấn', icon: Mic },
  { href: '/cv', label: 'CV của tôi', icon: FileText },
  { href: '/history', label: 'Lịch sử', icon: History },
  { href: '/progress', label: 'Tiến bộ', icon: ChartNoAxesCombined },
  { href: '/support', label: 'Hỗ trợ', icon: CircleHelp, divider: true },
  { href: '/settings', label: 'Cài đặt', icon: Settings },
];
const adminNav = [
  { href: '/admin', label: 'Tổng quan', icon: LayoutDashboard },
  { href: '/admin/catalog?tab=fields', label: 'Lĩnh vực IT', icon: Tags },
  { href: '/admin/catalog?tab=positions', label: 'Vị trí', icon: BriefcaseBusiness },
  { href: '/admin/catalog?tab=topics', label: 'Chủ đề', icon: BookOpen },
  { href: '/admin/catalog?tab=distribution', label: 'Phân bố chủ đề', icon: Activity },
  { href: '/admin/questions', label: 'Question Bank', icon: BookOpen },
  { href: '/admin/review', label: 'Kiểm duyệt câu hỏi', icon: ShieldCheck },
  { href: '/admin/users', label: 'Người dùng', icon: Users },
];

export function AppShell({ children, active, admin = false, title, description, action }: { children: ReactNode; active: string; admin?: boolean; title?: string; description?: string; action?: ReactNode }) {
  const nav = admin ? adminNav : userNav;
  return <div className="min-h-screen bg-[#F7F9FF] text-[#18223F]">
    <aside className="fixed inset-y-0 left-0 z-30 hidden w-[236px] flex-col border-r border-[#DFE6F5] bg-white px-4 py-5 lg:flex">
      <Link href={admin ? '/admin' : '/dashboard'} className="mb-8 flex items-center gap-3 px-2">
        <span className="grid h-10 w-10 place-items-center rounded-xl bg-[#4557DB] text-white shadow-sm"><Mic size={21}/></span>
        <span><span className="block text-[15px] font-extrabold tracking-tight">Smart Interview</span>{admin && <span className="text-[10px] font-semibold uppercase tracking-[.14em] text-[#657493]">Admin workspace</span>}</span>
      </Link>
      <div className="mb-3 px-3 text-[10px] font-bold uppercase tracking-[.16em] text-[#9AA6BD]">{admin ? 'Quản trị hệ thống' : 'Không gian của bạn'}</div>
      <nav className="flex-1 space-y-1">
        {nav.map(item => { const Icon = item.icon; const selected = active === item.href || (item.href !== '/dashboard' && item.href !== '/admin' && active.startsWith(item.href)); return <div key={item.href} className={item.divider ? 'mt-4 border-t border-[#E7ECF7] pt-4' : ''}><Link href={item.href} className={`group flex items-center gap-3 rounded-xl px-3 py-3 text-[13px] font-medium transition ${selected ? 'bg-[#EEF1FF] text-[#4557DB]' : 'text-[#657493] hover:bg-[#F7F8FC] hover:text-[#18223F]'}`}><Icon size={18} strokeWidth={selected ? 2.4 : 1.9}/>{item.label}{selected && <span className="ml-auto h-5 w-[3px] rounded-full bg-[#4557DB]"/>}</Link></div> })}
      </nav>
      <div className="mb-4 rounded-2xl border border-[#E4E9F7] bg-[#F8FAFF] p-3"><div className="mb-1 flex items-center gap-2 text-xs font-bold"><span className="h-2 w-2 rounded-full bg-[#228A96]"/> {admin ? 'Quyền quản trị' : 'Mục tiêu tuần'}</div><p className="text-[11px] leading-5 text-[#657493]">{admin ? 'Quản lý Question Bank và nội dung phỏng vấn.' : 'Luyện tập đều đặn để theo dõi sự tiến bộ của bạn.'}</p>{!admin && <Link href="/progress" className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-[#4557DB]">Xem tiến bộ <ArrowUpRight size={13}/></Link>}</div>
      <div className="flex items-center gap-3 border-t border-[#E7ECF7] px-2 pt-4"><div className="grid h-9 w-9 place-items-center rounded-full bg-[#EEF1FF] text-xs font-bold text-[#4557DB]">NA</div><div className="min-w-0 flex-1"><p className="truncate text-xs font-bold">Nguyễn Văn A</p><p className="text-[10px] text-[#8491AA]">{admin ? 'Administrator' : 'Backend Developer'}</p></div><Link href="/settings" aria-label="Cài đặt tài khoản"><Settings size={16} className="text-[#8491AA]"/></Link></div>
    </aside>
    <div className="lg:pl-[236px]">
      <header className="sticky top-0 z-20 flex min-h-[76px] items-center justify-between border-b border-[#E6EBF6] bg-[#F7F9FF]/90 px-5 backdrop-blur-xl md:px-8 xl:px-12">
        <div className="min-w-0"><p className="text-[10px] font-semibold uppercase tracking-[.14em] text-[#8793AD]">{admin ? 'Administration' : 'Workspace'}</p>{title && <h1 className="mt-1 truncate text-lg font-bold tracking-tight md:text-xl">{title}</h1>}{description && <p className="mt-0.5 hidden text-xs text-[#657493] md:block">{description}</p>}</div>
        <div className="flex items-center gap-3">{action}<button className="relative grid h-10 w-10 place-items-center rounded-xl border border-[#DFE6F5] bg-white text-[#657493] hover:bg-[#F9FAFF]" aria-label="Thông báo"><Bell size={18}/><span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-[#4557DB]"/></button><div className="hidden items-center gap-2 sm:flex"><div className="grid h-9 w-9 place-items-center rounded-full bg-[#EEF1FF] text-xs font-bold text-[#4557DB]">NA</div><div><p className="text-xs font-bold">Nguyễn Văn A</p><p className="text-[10px] text-[#8491AA]">{admin ? 'Admin' : 'Backend Developer'}</p></div></div></div>
      </header>
      <main className="mx-auto max-w-[1600px] p-5 md:p-8 xl:px-12 xl:py-9">{children}<footer className="mt-10 flex flex-wrap items-center justify-between gap-3 border-t border-[#E5EAF5] py-5 text-[11px] text-[#8995AC]"><span>© 2026 Smart Interview · Luyện tập tự tin, tiến bộ mỗi ngày.</span><span className="flex gap-4"><Link href="/support" className="hover:text-[#4557DB]">Trung tâm hỗ trợ</Link><Link href="/settings" className="hover:text-[#4557DB]">Cài đặt tài khoản</Link></span></footer></main>
    </div>
  </div>;
}

export function PageHeading({ eyebrow, title, description, children }: { eyebrow?: string; title: string; description?: string; children?: ReactNode }) { return <div className="mb-7 flex flex-col justify-between gap-4 md:flex-row md:items-end"><div>{eyebrow && <p className="mb-2 text-[10px] font-bold uppercase tracking-[.16em] text-[#4557DB]">{eyebrow}</p>}<h2 className="text-2xl font-extrabold tracking-tight md:text-[28px]">{title}</h2>{description && <p className="mt-2 max-w-3xl text-sm leading-6 text-[#657493]">{description}</p>}</div>{children && <div className="flex flex-wrap items-center gap-2">{children}</div>}</div> }

export function Card({ children, className = '' }: { children: ReactNode; className?: string }) { return <section className={`rounded-2xl border border-[#DFE6F5] bg-white p-5 shadow-[0_2px_10px_rgba(35,55,105,.02)] md:p-6 ${className}`}>{children}</section> }
export function PrimaryButton({ children, onClick, href, disabled = false, type = 'button', className = '' }: { children: ReactNode; onClick?: () => void; href?: string; disabled?: boolean; type?: 'button'|'submit'; className?: string }) { const cls = `!w-auto min-h-10 rounded-xl px-4 py-2.5 text-sm shadow-sm disabled:cursor-not-allowed disabled:opacity-45 ${className}`; return href ? <Link href={href} aria-disabled={disabled} className={`inline-flex items-center justify-center gap-2 rounded-xl bg-[#4557DB] px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-[#3848BE] ${disabled?'pointer-events-none opacity-45':''} ${className}`}>{children}</Link> : <Button variant="primary" type={type} onClick={onClick} disabled={disabled} className={cls}>{children}</Button> }
export function SecondaryButton({ children, onClick, href, className = '' }: { children: ReactNode; onClick?: () => void; href?: string; className?: string }) { const cls = `!w-auto min-h-10 rounded-xl border-[#DFE6F5] px-4 py-2.5 text-sm font-semibold text-[#273452] hover:border-[#B9C5F0] hover:bg-[#FAFBFF] ${className}`; return href ? <Link href={href} className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-xl border border-[#DFE6F5] bg-white px-4 py-2.5 text-sm font-semibold text-[#273452] transition hover:border-[#B9C5F0] hover:bg-[#FAFBFF] ${className}`}>{children}</Link> : <Button variant="outline" type="button" onClick={onClick} className={cls}>{children}</Button> }
export function Badge({ children, tone = 'blue' }: { children: ReactNode; tone?: 'blue'|'green'|'amber'|'red'|'gray'|'teal' }) { const tones = { blue: 'bg-[#EEF1FF] text-[#4557DB]', green: 'bg-[#E7F7F1] text-[#168267]', amber: 'bg-[#FFF5DE] text-[#9B6B0B]', red: 'bg-[#FFF0F1] text-[#C94C5C]', gray: 'bg-[#F0F3F8] text-[#66738D]', teal: 'bg-[#E8F7F7] text-[#228A96]' }; return <span className={`inline-flex items-center rounded-full px-2.5 py-1 text-[10px] font-semibold ${tones[tone]}`}>{children}</span> }
export function EmptyState({ icon: Icon = Activity, title, description, action }: { icon?: any; title: string; description: string; action?: ReactNode }) { return <div className="flex min-h-[230px] flex-col items-center justify-center px-5 py-10 text-center"><span className="mb-4 grid h-12 w-12 place-items-center rounded-2xl bg-[#F0F3FF] text-[#4557DB]"><Icon size={22}/></span><h3 className="text-sm font-bold">{title}</h3><p className="mt-2 max-w-md text-xs leading-5 text-[#7B88A3]">{description}</p>{action && <div className="mt-5">{action}</div>}</div> }
