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

type LoginErrors = {
  email?: string;
  password?: string;
  form?: string;
};

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [rememberMe, setRememberMe] = useState(false);
  const [errors, setErrors] = useState<LoginErrors>({});
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrors({});

    const nextErrors: LoginErrors = {};
    if (!email.trim()) {
      nextErrors.email = 'Vui lòng nhập email.';
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = 'Email chưa đúng định dạng.';
    }
    if (!password) {
      nextErrors.password = 'Vui lòng nhập mật khẩu.';
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    setLoading(true);
    try {
      const user = await login(email.trim(), password);
      router.push(user.role === 'ADMIN' ? '/admin' : '/dashboard');
    } catch (err) {
      if (err instanceof ApiError) {
        setErrors({ form: err.message });
      } else {
        setErrors({ form: 'Không thể kết nối đến máy chủ. Vui lòng thử lại.' });
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen w-full bg-surface-bg lg:grid lg:grid-cols-2">
      <AuthHero />
      <section className="relative flex min-h-screen items-center justify-center bg-white px-6 py-10 sm:px-12">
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
            <h1 className="text-2xl font-bold tracking-tight text-text-main">
              Chào mừng trở lại
            </h1>
            <p className="mt-1.5 text-sm text-text-muted">
              Đăng nhập để tiếp tục luyện tập phỏng vấn cùng AI.
            </p>
          </header>

          <form onSubmit={handleSubmit} noValidate className="space-y-4">
            <Input
              label="Email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="name@example.com"
              value={email}
              onChange={(event) => {
                setEmail(event.target.value);
                setErrors((current) => ({ ...current, email: undefined, form: undefined }));
              }}
              error={errors.email}
              disabled={loading}
            />

            <Input
              label="Mật khẩu"
              name="password"
              type="password"
              autoComplete="current-password"
              placeholder="Nhập mật khẩu"
              value={password}
              onChange={(event) => {
                setPassword(event.target.value);
                setErrors((current) => ({
                  ...current,
                  password: undefined,
                  form: undefined,
                }));
              }}
              error={errors.password}
              disabled={loading}
            />

            <div className="flex items-center justify-between gap-3 pt-0.5 text-xs">
              <label className="flex cursor-pointer select-none items-center gap-2 text-text-muted">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(event) => setRememberMe(event.target.checked)}
                  disabled={loading}
                  className="h-4 w-4 rounded border-slate-300 accent-brand-primary"
                />
                <span>Ghi nhớ đăng nhập</span>
              </label>
              <Link
                href="/forgot-password"
                className="font-semibold text-brand-primary hover:underline"
              >
                Quên mật khẩu?
              </Link>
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
              className="mt-1 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading && <Loader2 size={16} className="animate-spin" />}
              {loading ? 'Đang đăng nhập...' : 'Đăng nhập'}
            </Button>
          </form>

          <p className="text-center text-sm text-text-muted">
            Chưa có tài khoản?{' '}
            <Link href="/register" className="font-semibold text-brand-primary hover:underline">
              Đăng ký ngay
            </Link>
          </p>
        </div>
      </section>
    </main>
  );
}
