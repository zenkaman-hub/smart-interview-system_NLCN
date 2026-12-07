'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  BellRing,
  Check,
  Eye,
  EyeOff,
  Loader2,
  LockKeyhole,
  LogOut,
  Save,
  ShieldCheck,
  UserRound,
} from 'lucide-react';
import {
  AppShell,
  Badge,
  Card,
  PageHeading,
  PrimaryButton,
  SecondaryButton,
} from '@/components/layout/AppShell';
import { apiClient, ApiError } from '@/lib/apiClient';
import { useAuth } from '@/lib/auth-context';
import type { ExperienceLevel, UserProfile } from '@/lib/types';

type SettingsTab = 'Hồ sơ' | 'Bảo mật' | 'Thông báo';

const LEVELS: { value: ExperienceLevel; label: string }[] = [
  { value: 'INTERN', label: 'Intern — Thực tập sinh' },
  { value: 'FRESHER', label: 'Fresher — Mới ra trường' },
  { value: 'JUNIOR', label: 'Junior — 1–2 năm kinh nghiệm' },
  { value: 'MIDDLE', label: 'Middle — 2–4 năm kinh nghiệm' },
  { value: 'SENIOR', label: 'Senior — Trên 4 năm kinh nghiệm' },
];

function formatRoleLabel(role?: string | null): string {
  switch (role?.toUpperCase()) {
    case 'ADMIN':
      return 'Quản trị viên';
    case 'USER':
    case 'CANDIDATE':
      return 'Ứng viên';
    default:
      return 'Ứng viên';
  }
}

function formatAccountStatus(status?: string | null): {
  label: string;
  tone: 'green' | 'amber' | 'red' | 'gray';
} {
  switch (status?.toUpperCase()) {
    case 'ACTIVE':
      return { label: 'Đang hoạt động', tone: 'green' };
    case 'INACTIVE':
    case 'PENDING':
      return { label: 'Chưa kích hoạt', tone: 'amber' };
    case 'LOCKED':
    case 'SUSPENDED':
    case 'BANNED':
      return { label: 'Tạm khóa', tone: 'red' };
    default:
      return { label: 'Đang hoạt động', tone: 'green' };
  }
}

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'SI';
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export default function SettingsPage() {
  const router = useRouter();
  const { refreshUser, logout } = useAuth();

  const [tab, setTab] = useState<SettingsTab>('Hồ sơ');
  const [loadingProfile, setLoadingProfile] = useState(true);
  const [saving, setSaving] = useState(false);

  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [targetLevel, setTargetLevel] = useState<ExperienceLevel>('FRESHER');

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const [emailReminder, setEmailReminder] = useState(true);
  const [reportNotice, setReportNotice] = useState(true);
  const [recommendation, setRecommendation] = useState(false);

  const [dirty, setDirty] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function loadProfile() {
      setLoadingProfile(true);
      try {
        const me = await apiClient.get<UserProfile>('/users/me');
        if (!active) return;
        setProfile(me);
        setFullName(me.fullName || '');
        setEmail(me.email || '');
        setTargetLevel(me.targetLevel || 'FRESHER');
      } catch (err) {
        if (!active) return;
        setError(err instanceof ApiError ? err.message : 'Không thể tải thông tin tài khoản.');
      } finally {
        if (active) setLoadingProfile(false);
      }
    }
    void loadProfile();
    return () => {
      active = false;
    };
  }, []);

  const tabs = [
    { key: 'Hồ sơ' as const, icon: UserRound, desc: 'Thông tin cá nhân và mục tiêu' },
    { key: 'Bảo mật' as const, icon: LockKeyhole, desc: 'Mật khẩu và tài khoản' },
    { key: 'Thông báo' as const, icon: BellRing, desc: 'Tùy chọn nhận thông báo' },
  ];

  const handleReset = () => {
    setError('');
    setNotice('');
    if (tab === 'Hồ sơ' && profile) {
      setFullName(profile.fullName || '');
      setTargetLevel(profile.targetLevel || 'FRESHER');
    } else if (tab === 'Bảo mật') {
      setCurrentPassword('');
      setNewPassword('');
      setConfirmPassword('');
    }
    setDirty(false);
  };

  const handleSave = async () => {
    setError('');
    setNotice('');

    if (tab === 'Hồ sơ') {
      if (!fullName.trim()) {
        setError('Vui lòng nhập họ và tên.');
        return;
      }
      setSaving(true);
      try {
        const updated = await apiClient.put<UserProfile>('/users/me', {
          fullName: fullName.trim(),
          targetLevel,
        });
        setProfile(updated);
        setFullName(updated.fullName);
        setTargetLevel(updated.targetLevel || 'FRESHER');
        await refreshUser();
        setDirty(false);
        setNotice('Đã cập nhật hồ sơ thành công.');
      } catch (err) {
        setError(err instanceof ApiError ? err.message : 'Không thể cập nhật hồ sơ.');
      } finally {
        setSaving(false);
      }
      return;
    }

    if (tab === 'Bảo mật') {
      if (!currentPassword) {
        setError('Vui lòng nhập mật khẩu hiện tại.');
        return;
      }
      if (newPassword.length < 8) {
        setError('Mật khẩu mới cần tối thiểu 8 ký tự.');
        return;
      }
      if (newPassword !== confirmPassword) {
        setError('Mật khẩu xác nhận chưa khớp.');
        return;
      }
      setSaving(true);
      try {
        await apiClient.put<void>('/users/me/password', {
          currentPassword,
          newPassword,
        });
        setCurrentPassword('');
        setNewPassword('');
        setConfirmPassword('');
        setDirty(false);
        setNotice('Đã đổi mật khẩu thành công.');
      } catch (err) {
        setError(err instanceof ApiError ? err.message : 'Không thể đổi mật khẩu.');
      } finally {
        setSaving(false);
      }
      return;
    }

    setDirty(false);
    setNotice('Đã lưu tùy chọn thông báo trên thiết bị này.');
  };

  return (
    <AppShell
      active="/settings"
      title="Cài đặt"
      description="Quản lý thông tin cá nhân, bảo mật và tùy chọn thông báo."
    >
      <PageHeading
        eyebrow="ACCOUNT PREFERENCES"
        title="Cài đặt"
        description="Tùy chỉnh hồ sơ và trải nghiệm luyện tập của bạn."
      />

      <div className="grid gap-5 lg:grid-cols-[240px_minmax(0,1fr)]">
        <Card className="h-fit !p-3">
          <div className="space-y-1">
            {tabs.map((item) => {
              const Icon = item.icon;
              const activeTab = tab === item.key;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => {
                    if (
                      dirty &&
                      !window.confirm('Bạn có thay đổi chưa lưu. Tiếp tục chuyển tab?')
                    ) {
                      return;
                    }
                    setTab(item.key);
                    setDirty(false);
                    setError('');
                    setNotice('');
                  }}
                  className={`flex w-full items-start gap-3 rounded-xl p-3 text-left transition ${
                    activeTab
                      ? 'bg-[#EEF1FF] text-[#4557DB]'
                      : 'text-[#657493] hover:bg-[#F8FAFF]'
                  }`}
                >
                  <Icon size={18} className="mt-0.5 shrink-0" />
                  <span>
                    <b className="block text-xs">{item.key}</b>
                    <small
                      className={`mt-1 block text-[10px] ${
                        activeTab ? 'text-[#6574CE]' : 'text-[#8793AD]'
                      }`}
                    >
                      {item.desc}
                    </small>
                  </span>
                </button>
              );
            })}
          </div>

          <div className="mt-4 rounded-xl bg-[#F7F9FF] p-3">
            <ShieldCheck size={17} className="text-[#228A96]" />
            <p className="mt-2 text-xs font-semibold">Tài khoản của bạn</p>
            <p className="mt-1 text-[10px] leading-4 text-[#8793AD]">
              Mật khẩu được mã hóa an toàn trên máy chủ và không bao giờ hiển thị dạng văn bản rõ.
            </p>
          </div>
        </Card>

        <div className="space-y-5">
          <Card>
            <div className="mb-5 flex items-start justify-between gap-3">
              <div>
                <h3 className="font-bold">
                  {tab === 'Hồ sơ'
                    ? 'Thông tin cá nhân'
                    : tab === 'Bảo mật'
                      ? 'Bảo mật tài khoản'
                      : 'Tùy chọn thông báo'}
                </h3>
                <p className="mt-1 text-xs text-[#8793AD]">
                  {tab === 'Hồ sơ'
                    ? 'Cập nhật họ tên và cấp độ mục tiêu dùng trong phỏng vấn.'
                    : tab === 'Bảo mật'
                      ? 'Dùng mật khẩu mạnh và không chia sẻ thông tin đăng nhập.'
                      : 'Chọn loại thông báo bạn muốn nhận.'}
                </p>
              </div>
              <Badge tone={dirty ? 'amber' : 'green'}>
                {dirty ? 'Chưa lưu' : 'Đã đồng bộ'}
              </Badge>
            </div>

            {loadingProfile && tab === 'Hồ sơ' ? (
              <div className="flex items-center gap-2 py-8 text-xs text-[#657493]">
                <Loader2 size={16} className="animate-spin text-[#4557DB]" />
                Đang tải thông tin tài khoản...
              </div>
            ) : (
              <>
                {tab === 'Hồ sơ' && (
                  <div className="space-y-5">
                    <div className="flex flex-wrap items-center gap-4 rounded-xl border border-[#E9EDF7] bg-[#F8FAFF] p-4">
                      <div className="grid h-12 w-12 shrink-0 place-items-center rounded-full bg-[#EEF1FF] text-base font-bold text-[#4557DB]">
                        {getInitials(fullName)}
                      </div>
                      <div className="min-w-0 flex-1">
                        <b className="block truncate text-sm text-[#18223F]">
                          {fullName || 'Chưa có tên'}
                        </b>
                        <div className="mt-1.5 flex flex-wrap items-center gap-2">
                          <Badge tone="blue">{formatRoleLabel(profile?.role)}</Badge>
                          <Badge tone={formatAccountStatus(profile?.status).tone}>
                            {formatAccountStatus(profile?.status).label}
                          </Badge>
                        </div>
                      </div>
                    </div>

                    <div className="grid gap-4 md:grid-cols-2">
                      <label className="text-xs font-semibold text-[#18223F]">
                        Họ và tên
                        <input
                          value={fullName}
                          onChange={(e) => {
                            setFullName(e.target.value);
                            setDirty(true);
                          }}
                          className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white px-3.5 py-2.5 text-sm font-normal text-[#18223F] outline-none transition focus:border-[#4557DB]"
                        />
                      </label>

                      <label className="text-xs font-semibold text-[#18223F]">
                        Email
                        <input
                          value={email}
                          disabled
                          className="mt-1.5 w-full cursor-not-allowed rounded-xl border border-[#DFE6F5] bg-[#F7F9FF] px-3.5 py-2.5 text-sm font-normal text-[#657493]"
                        />
                        <span className="mt-1 block text-[11px] font-normal text-[#8793AD]">
                          Email đăng nhập không thể thay đổi trực tiếp.
                        </span>
                      </label>

                      <label className="text-xs font-semibold text-[#18223F] md:col-span-2">
                        Cấp độ mục tiêu
                        <select
                          value={targetLevel}
                          onChange={(e) => {
                            setTargetLevel(e.target.value as ExperienceLevel);
                            setDirty(true);
                          }}
                          className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white px-3.5 py-2.5 text-sm font-normal text-[#18223F] outline-none transition focus:border-[#4557DB]"
                        >
                          {LEVELS.map((lv) => (
                            <option key={lv.value} value={lv.value}>
                              {lv.label}
                            </option>
                          ))}
                        </select>
                      </label>
                    </div>
                  </div>
                )}

                {tab === 'Bảo mật' && (
                  <div className="space-y-4">
                    {[
                      {
                        label: 'Mật khẩu hiện tại',
                        value: currentPassword,
                        setter: setCurrentPassword,
                      },
                      {
                        label: 'Mật khẩu mới (tối thiểu 8 ký tự)',
                        value: newPassword,
                        setter: setNewPassword,
                      },
                      {
                        label: 'Xác nhận mật khẩu mới',
                        value: confirmPassword,
                        setter: setConfirmPassword,
                      },
                    ].map((field) => (
                      <label key={field.label} className="block text-xs font-semibold text-[#18223F]">
                        {field.label}
                        <div className="relative mt-1.5">
                          <input
                            type={showPassword ? 'text' : 'password'}
                            value={field.value}
                            onChange={(e) => {
                              field.setter(e.target.value);
                              setDirty(true);
                            }}
                            placeholder={field.label}
                            className="w-full rounded-xl border border-[#DFE6F5] bg-white px-3.5 py-2.5 pr-11 text-sm font-normal text-[#18223F] outline-none transition focus:border-[#4557DB]"
                          />
                          <button
                            type="button"
                            onClick={() => setShowPassword((prev) => !prev)}
                            className="absolute right-3 top-2.5 text-[#8793AD] hover:text-[#4557DB]"
                            aria-label="Hiện/ẩn mật khẩu"
                          >
                            {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
                          </button>
                        </div>
                      </label>
                    ))}
                  </div>
                )}

                {tab === 'Thông báo' && (
                  <div className="space-y-3">
                    {[
                      {
                        title: 'Nhắc luyện tập qua email',
                        desc: 'Nhận lời nhắc nhẹ nhàng để duy trì thói quen.',
                        value: emailReminder,
                        setter: setEmailReminder,
                      },
                      {
                        title: 'Thông báo khi báo cáo hoàn tất',
                        desc: 'Thông báo khi hệ thống hoàn thành phân tích buổi phỏng vấn.',
                        value: reportNotice,
                        setter: setReportNotice,
                      },
                      {
                        title: 'Gợi ý chủ đề luyện tập',
                        desc: 'Nhận gợi ý dựa trên kết quả và lịch sử luyện tập.',
                        value: recommendation,
                        setter: setRecommendation,
                      },
                    ].map((item) => (
                      <label
                        key={item.title}
                        className="flex cursor-pointer items-start justify-between gap-4 rounded-xl border border-[#DFE6F5] p-4"
                      >
                        <span>
                          <b className="text-xs">{item.title}</b>
                          <span className="mt-1 block text-[11px] leading-5 text-[#8793AD]">
                            {item.desc}
                          </span>
                        </span>
                        <input
                          type="checkbox"
                          checked={item.value}
                          onChange={(e) => {
                            item.setter(e.target.checked);
                            setDirty(true);
                          }}
                          className="mt-1 h-4 w-4 accent-[#4557DB]"
                        />
                      </label>
                    ))}
                  </div>
                )}
              </>
            )}

            {error && (
              <p className="mt-4 rounded-xl bg-[#FFF0F1] p-3 text-xs text-[#C94C5C]">{error}</p>
            )}
            {notice && (
              <p className="mt-4 rounded-xl bg-[#E7F7F1] p-3 text-xs text-[#168267]">
                <Check size={14} className="mr-1 inline" />
                {notice}
              </p>
            )}

            <div className="mt-5 flex flex-wrap items-center justify-end gap-2 border-t border-[#E9EDF7] pt-4">
              <SecondaryButton onClick={handleReset} disabled={saving || !dirty}>
                Hủy thay đổi
              </SecondaryButton>
              <PrimaryButton onClick={() => void handleSave()} disabled={saving}>
                {saving ? <Loader2 size={15} className="animate-spin" /> : <Save size={15} />}
                {tab === 'Bảo mật' ? 'Cập nhật mật khẩu' : 'Lưu thay đổi'}
              </PrimaryButton>
            </div>
          </Card>

          <Card className="flex flex-wrap items-center justify-between gap-3 !p-4">
            <div>
              <p className="text-xs font-bold text-[#18223F]">Phiên đăng nhập</p>
              <p className="mt-0.5 text-[11px] text-[#657493]">
                Kết thúc phiên làm việc hiện tại trên thiết bị này.
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                if (window.confirm('Bạn có chắc muốn đăng xuất?')) {
                  logout();
                  router.push('/login');
                }
              }}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#F3CDD2] bg-[#FFF0F1] px-3.5 py-2 text-xs font-semibold text-[#C94C5C] transition hover:bg-[#FFE3E6]"
            >
              <LogOut size={14} /> Đăng xuất tài khoản
            </button>
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
