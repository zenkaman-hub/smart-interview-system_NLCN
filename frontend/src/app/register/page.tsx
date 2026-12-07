'use client';

import { FormEvent, useState } from 'react';
import Link from 'next/link';
import { useRouter } from 'next/navigation';
import { AlertCircle, ArrowLeft, Loader2 } from 'lucide-react';
import AuthHero from '@/components/layout/AuthHero';
import { Button, Input } from '@/components/ui';
import BrandLogo from '@/components/ui/BrandLogo';
import { ApiError } from '@/lib/apiClient';
import { useAuth } from '@/lib/auth-context';
import type { ExperienceLevel } from '@/lib/types';

type RegisterErrors = {
  fullName?: string;
  email?: string;
  password?: string;
  confirmPassword?: string;
  terms?: string;
  form?: string;
};

const LEVEL_OPTIONS: { value: ExperienceLevel; label: string }[] = [
  { value: 'INTERN', label: 'Intern (Thực tập sinh)' },
  { value: 'FRESHER', label: 'Fresher (Mới ra trường)' },
  { value: 'JUNIOR', label: 'Junior (1–2 năm kinh nghiệm)' },
  { value: 'MIDDLE', label: 'Middle (2–4 năm kinh nghiệm)' },
  { value: 'SENIOR', label: 'Senior (Trên 4 năm kinh nghiệm)' },
];

export default function RegisterPage() {
  const router = useRouter();
  const { register } = useAuth();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [targetLevel, setTargetLevel] = useState<ExperienceLevel>('FRESHER');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [errors, setErrors] = useState<RegisterErrors>({});
  const [loading, setLoading] = useState(false);

  async function handleRegister(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrors({});

    const nextErrors: RegisterErrors = {};
    if (!fullName.trim()) nextErrors.fullName = 'Vui lòng nhập họ và tên.';
    if (!email.trim()) nextErrors.email = 'Vui lòng nhập email.';
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = 'Email chưa đúng định dạng.';
    }
    if (password.length < 8) nextErrors.password = 'Mật khẩu phải có ít nhất 8 ký tự.';
    if (confirmPassword !== password) nextErrors.confirmPassword = 'Mật khẩu xác nhận chưa khớp.';
    if (!acceptedTerms) nextErrors.terms = 'Bạn cần đồng ý với điều khoản sử dụng.';

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    setLoading(true);
    try {
      const user = await register({
        fullName: fullName.trim(),
        email: email.trim(),
        password,
        targetLevel,
      });
      router.push(user.role === 'ADMIN' ? '/admin' : '/dashboard');
    } catch (err) {
      if (err instanceof ApiError) {
        setErrors({ form: err.message });
      } else {
        setErrors({ form: 'Không thể tạo tài khoản lúc này. Vui lòng thử lại.' });
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen w-full bg-surface-bg lg:grid lg:grid-cols-2">
      <AuthHero />
      <section className="relative flex min-h-screen items-center justify-center bg-white px-6 py-14 sm:px-12 sm:py-12">
        <Link
          href="/"
          className="absolute left-6 top-6 inline-flex items-center gap-1.5 rounded-xl border border-border-soft bg-white px-3 py-1.5 text-xs font-semibold text-text-muted transition hover:border-brand-primary/30 hover:bg-surface-bg hover:text-brand-primary sm:left-8 sm:top-8"
        >
          <ArrowLeft size={14} />
          Về trang giới thiệu
        </Link>
        <div className="w-full max-w-[400px] space-y-6">
          <div className="flex justify-center lg:hidden">
            <BrandLogo />
          </div>

          <header className="text-center lg:text-left">
            <h1 className="text-2xl font-bold tracking-tight text-text-main">Tạo tài khoản</h1>
            <p className="mt-1.5 text-sm text-text-muted">
              Bắt đầu hành trình luyện phỏng vấn IT cùng AI.
            </p>
          </header>

          <form onSubmit={handleRegister} noValidate className="space-y-4">
            <Input
              label="Họ và tên"
              name="fullName"
              autoComplete="name"
              placeholder="Nguyễn Văn A"
              value={fullName}
              onChange={(e) => {
                setFullName(e.target.value);
                setErrors((s) => ({ ...s, fullName: undefined, form: undefined }));
              }}
              error={errors.fullName}
              disabled={loading}
            />

            <Input
              label="Email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="name@example.com"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setErrors((s) => ({ ...s, email: undefined, form: undefined }));
              }}
              error={errors.email}
              disabled={loading}
            />

            <div className="w-full space-y-1.5 text-left">
              <label
                htmlFor="targetLevel"
                className="block text-sm font-semibold text-text-main"
              >
                Cấp độ mục tiêu
              </label>
              <select
                id="targetLevel"
                value={targetLevel}
                onChange={(e) => setTargetLevel(e.target.value as ExperienceLevel)}
                disabled={loading}
                className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-text-main outline-none transition focus:border-brand-primary focus:ring-2 focus:ring-brand-primary/10 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {LEVEL_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>

            <Input
              label="Mật khẩu"
              name="password"
              type="password"
              autoComplete="new-password"
              placeholder="Tạo mật khẩu (ít nhất 8 ký tự)"
              value={password}
              onChange={(e) => {
                setPassword(e.target.value);
                setErrors((s) => ({ ...s, password: undefined, form: undefined }));
              }}
              error={errors.password}
              disabled={loading}
            />

            <Input
              label="Xác nhận mật khẩu"
              name="confirmPassword"
              type="password"
              autoComplete="new-password"
              placeholder="Nhập lại mật khẩu"
              value={confirmPassword}
              onChange={(e) => {
                setConfirmPassword(e.target.value);
                setErrors((s) => ({ ...s, confirmPassword: undefined, form: undefined }));
              }}
              error={errors.confirmPassword}
              disabled={loading}
            />

            <div>
              <label className="flex cursor-pointer items-start gap-2.5 text-xs leading-5 text-text-muted">
                <input
                  type="checkbox"
                  checked={acceptedTerms}
                  onChange={(e) => {
                    setAcceptedTerms(e.target.checked);
                    setErrors((s) => ({ ...s, terms: undefined }));
                  }}
                  disabled={loading}
                  className="mt-0.5 h-4 w-4 rounded border-slate-300 accent-brand-primary"
                />
                <span>
                  Tôi đồng ý với{' '}
                  <Link href="/terms" className="font-medium text-brand-primary hover:underline">
                    Điều khoản sử dụng
                  </Link>{' '}
                  và{' '}
                  <Link href="/privacy" className="font-medium text-brand-primary hover:underline">
                    Chính sách bảo mật
                  </Link>
                  .
                </span>
              </label>
              {errors.terms && (
                <p role="alert" className="mt-1 text-xs text-red-500">
                  {errors.terms}
                </p>
              )}
            </div>

            {errors.form && (
              <div
                role="alert"
                className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-sm text-red-700"
              >
                <AlertCircle size={16} className="mt-0.5 shrink-0" />
                <span>{errors.form}</span>
              </div>
            )}

            <Button
              type="submit"
              disabled={loading}
              className="disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading && <Loader2 size={16} className="animate-spin" />}
              {loading ? 'Đang tạo tài khoản...' : 'Tạo tài khoản'}
            </Button>
          </form>

          <p className="text-center text-sm text-text-muted">
            Đã có tài khoản?{' '}
            <Link href="/login" className="font-semibold text-brand-primary hover:underline">
              Đăng nhập
            </Link>
          </p>
        </div>
      </section>
    </main>
  );
}
