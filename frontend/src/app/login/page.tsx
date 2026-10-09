"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { Mic } from "lucide-react";
import AuthHero from "@/components/layout/AuthHero";
import { Button, Input } from "@/components/ui";

type LoginErrors = {
  email?: string;
  password?: string;
  form?: string;
};

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [errors, setErrors] = useState<LoginErrors>({});
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrors({});
    setSuccess("");

    const nextErrors: LoginErrors = {};
    if (!email.trim()) {
      nextErrors.email = "Vui lòng nhập email.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = "Email chưa đúng định dạng.";
    }
    if (!password) {
      nextErrors.password = "Vui lòng nhập mật khẩu.";
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    setLoading(true);
    try {
      // TODO: Gọi API đăng nhập, ví dụ POST /api/auth/login.
      // Không đánh dấu đăng nhập thành công cho đến khi backend xác thực.
      await Promise.resolve();
      setSuccess("Dữ liệu hợp lệ. Hãy kết nối API backend để xác thực tài khoản.");
      console.info("Login form valid", { email: email.trim(), rememberMe });
    } catch {
      setErrors({ form: "Không thể đăng nhập lúc này. Vui lòng thử lại." });
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen w-full bg-surface-bg lg:grid lg:grid-cols-2">
      <AuthHero />
      <section className="flex min-h-screen items-center justify-center bg-white px-6 py-10 sm:px-12">
        <div className="w-full max-w-sm space-y-7">
          <header className="flex flex-col items-center space-y-3 text-center">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-primary text-white shadow-md">
              <Mic size={24} />
            </div>
            <span className="text-lg font-bold text-text-main">Smart Interview</span>
            <div className="pt-1">
              <h1 className="text-2xl font-bold text-text-main">Chào mừng trở lại!</h1>
              <p className="mt-1 text-xs text-slate-400">Đăng nhập để tiếp tục luyện tập phỏng vấn.</p>
            </div>
          </header>

          <form onSubmit={handleSubmit} noValidate className="space-y-4">
            <Input
              label="Email"
              name="email"
              type="email"
              autoComplete="email"
              placeholder="Nhập email của bạn"
              value={email}
              onChange={(event) => {
                setEmail(event.target.value);
                setErrors((current) => ({ ...current, email: undefined, form: undefined }));
                setSuccess("");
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
                setErrors((current) => ({ ...current, password: undefined, form: undefined }));
                setSuccess("");
              }}
              error={errors.password}
              disabled={loading}
            />

            <div className="flex items-center justify-between gap-3 pt-1 text-xs">
              <label className="flex cursor-pointer select-none items-center gap-2 text-slate-600">
                <input
                  type="checkbox"
                  checked={rememberMe}
                  onChange={(event) => setRememberMe(event.target.checked)}
                  disabled={loading}
                  className="h-4 w-4 rounded border-slate-300 accent-brand-primary"
                />
                <span>Ghi nhớ đăng nhập</span>
              </label>
              <Link href="/forgot-password" className="font-semibold text-brand-primary hover:underline">
                Quên mật khẩu?
              </Link>
            </div>

            {errors.form && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-600">{errors.form}</p>}
            {success && <p role="status" className="rounded-lg bg-emerald-50 px-3 py-2 text-sm leading-5 text-emerald-700">{success}</p>}

            <Button type="submit" disabled={loading} className="mt-2 disabled:cursor-not-allowed disabled:opacity-60">
              {loading ? "Đang xử lý..." : "Đăng nhập"}
            </Button>
          </form>

          <div className="relative my-4 flex items-center justify-center">
            <div className="w-full border-t border-slate-200" />
            <span className="absolute bg-white px-3 text-xs text-slate-400">hoặc</span>
          </div>

          <Button
            type="button"
            variant="outline"
            onClick={() => setErrors({ form: "Đăng nhập Google chưa được kết nối OAuth." })}
            disabled={loading}
          >
            <svg aria-hidden="true" className="h-5 w-5 shrink-0" viewBox="0 0 48 48">
              <path fill="#4285F4" d="M43.6 24.5c0-1.4-.1-2.8-.4-4.1H24v7.8h11c-.5 2.5-1.9 4.6-4.1 6v5h6.6c3.9-3.6 6.1-8.8 6.1-14.7z"/>
              <path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.5-4.8l-6.6-5c-1.8 1.2-4.1 2-6.9 2-5.3 0-9.8-3.6-11.4-8.4H5.8v5.2C9.2 39.6 16.1 44 24 44z"/>
              <path fill="#FBBC05" d="M12.6 26.8a12 12 0 0 1 0-7.6V14H5.8a20 20 0 0 0 0 18z"/>
              <path fill="#EA4335" d="M24 12c3 0 5.7 1 7.8 3l5.8-5.8C34.1 5.9 29.5 4 24 4 16.1 4 9.2 8.4 5.8 14l6.8 5.2C14.2 15.6 18.7 12 24 12z"/>
            </svg>
            Tiếp tục với Google
          </Button>

          <p className="text-center text-xs text-slate-500">
            Chưa có tài khoản?{" "}
            <Link href="/register" className="font-semibold text-brand-primary hover:underline">Đăng ký ngay</Link>
          </p>
          <p className="text-center text-[11px] text-slate-400">Thông tin của bạn luôn được bảo mật.</p>
        </div>
      </section>
    </main>
  );
}
