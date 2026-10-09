"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Mic, ShieldCheck } from "lucide-react";
import AuthHero from "@/components/layout/AuthHero";
import { Button, Input } from "@/components/ui";

type RegisterErrors = {
  fullName?: string;
  email?: string;
  password?: string;
  confirmPassword?: string;
  terms?: string;
  form?: string;
  pin?: string;
};

export default function RegisterPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [acceptedTerms, setAcceptedTerms] = useState(false);
  const [pin, setPin] = useState(["", "", "", "", "", ""]);
  const [step, setStep] = useState<"register" | "verify">("register");
  const [errors, setErrors] = useState<RegisterErrors>({});
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);

  function clearMessages() {
    setErrors({});
    setSuccess("");
  }

  async function handleRegister(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    clearMessages();

    const nextErrors: RegisterErrors = {};
    if (!fullName.trim()) nextErrors.fullName = "Vui lòng nhập họ và tên.";
    if (!email.trim()) nextErrors.email = "Vui lòng nhập email.";
    else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) nextErrors.email = "Email chưa đúng định dạng.";
    if (password.length < 8) nextErrors.password = "Mật khẩu phải có ít nhất 8 ký tự.";
    if (confirmPassword !== password) nextErrors.confirmPassword = "Mật khẩu xác nhận chưa khớp.";
    if (!acceptedTerms) nextErrors.terms = "Bạn cần đồng ý với điều khoản sử dụng.";

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    setLoading(true);
    try {
      // TODO: Gọi API đăng ký và gửi PIN xác thực email.
      // Chỉ chuyển sang bước PIN sau khi backend xác nhận đã gửi mã.
      await Promise.resolve();
      setStep("verify");
      setPin(["", "", "", "", "", ""]);
      setSuccess("Thông tin hợp lệ. Luồng gửi email hiện chưa kết nối backend.");
    } catch {
      setErrors({ form: "Không thể tạo tài khoản lúc này. Vui lòng thử lại." });
    } finally {
      setLoading(false);
    }
  }

  function changePin(index: number, value: string) {
    const digit = value.replace(/\D/g, "").slice(-1);
    setPin((current) => current.map((old, i) => (i === index ? digit : old)));
    setErrors((current) => ({ ...current, pin: undefined }));
    setSuccess("");
  }

  async function handleVerify(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    clearMessages();
    if (pin.some((digit) => !digit)) {
      setErrors({ pin: "Vui lòng nhập đủ mã PIN gồm 6 chữ số." });
      return;
    }

    setLoading(true);
    try {
      // TODO: Gửi email + PIN lên backend để xác thực.
      await Promise.resolve();
      setSuccess("Đã nhập đủ PIN. Cần API backend để xác thực mã và kích hoạt tài khoản.");
    } catch {
      setErrors({ pin: "Không thể xác thực mã lúc này. Vui lòng thử lại." });
    } finally {
      setLoading(false);
    }
  }

  async function resendPin() {
    clearMessages();
    setLoading(true);
    try {
      // TODO: Gọi API gửi lại PIN, có giới hạn tần suất gửi.
      await Promise.resolve();
      setPin(["", "", "", "", "", ""]);
      setSuccess("Yêu cầu gửi lại PIN đã được ghi nhận ở giao diện demo.");
    } catch {
      setErrors({ pin: "Không gửi lại được mã. Vui lòng thử lại." });
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen w-full bg-surface-bg lg:grid lg:grid-cols-2">
      <AuthHero />
      <section className="flex min-h-screen items-center justify-center bg-white px-6 py-10 sm:px-12">
        <div className="w-full max-w-sm space-y-6">
          <div className="flex flex-col items-center space-y-3 text-center">
            <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-brand-primary text-white shadow-md"><Mic size={24} /></div>
            <span className="text-lg font-bold text-text-main">Smart Interview</span>
          </div>

          {step === "register" ? (
            <>
              <header>
                <h1 className="text-2xl font-bold text-text-main">Tạo tài khoản</h1>
                <p className="mt-1 text-sm text-slate-500">Bắt đầu hành trình luyện phỏng vấn cùng AI.</p>
              </header>

              <form onSubmit={handleRegister} noValidate className="space-y-4">
                <Input label="Họ và tên" name="fullName" autoComplete="name" placeholder="Nhập họ và tên" value={fullName} onChange={(e) => { setFullName(e.target.value); setErrors((s) => ({ ...s, fullName: undefined })); setSuccess(""); }} error={errors.fullName} disabled={loading} />
                <Input label="Email" name="email" type="email" autoComplete="email" placeholder="Nhập email" value={email} onChange={(e) => { setEmail(e.target.value); setErrors((s) => ({ ...s, email: undefined })); setSuccess(""); }} error={errors.email} disabled={loading} />
                <Input label="Mật khẩu" name="password" type="password" autoComplete="new-password" placeholder="Tạo mật khẩu (ít nhất 8 ký tự)" value={password} onChange={(e) => { setPassword(e.target.value); setErrors((s) => ({ ...s, password: undefined })); setSuccess(""); }} error={errors.password} disabled={loading} />
                <Input label="Xác nhận mật khẩu" name="confirmPassword" type="password" autoComplete="new-password" placeholder="Nhập lại mật khẩu" value={confirmPassword} onChange={(e) => { setConfirmPassword(e.target.value); setErrors((s) => ({ ...s, confirmPassword: undefined })); setSuccess(""); }} error={errors.confirmPassword} disabled={loading} />

                <div>
                  <label className="flex items-start gap-2.5 text-xs leading-5 text-slate-600">
                    <input type="checkbox" checked={acceptedTerms} onChange={(e) => { setAcceptedTerms(e.target.checked); setErrors((s) => ({ ...s, terms: undefined })); }} disabled={loading} className="mt-0.5 h-4 w-4 rounded border-slate-300 accent-brand-primary" />
                    <span>Tôi đồng ý với <Link href="/terms" className="text-brand-primary hover:underline">Điều khoản sử dụng</Link> và <Link href="/privacy" className="text-brand-primary hover:underline">Chính sách bảo mật</Link>.</span>
                  </label>
                  {errors.terms && <p role="alert" className="mt-1 text-xs text-red-600">{errors.terms}</p>}
                </div>

                {errors.form && <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-600">{errors.form}</p>}
                {success && <p role="status" className="rounded-lg bg-emerald-50 px-3 py-2 text-sm leading-5 text-emerald-700">{success}</p>}

                <Button type="submit" disabled={loading} className="disabled:cursor-not-allowed disabled:opacity-60">
                  {loading ? "Đang tạo tài khoản..." : "Tạo tài khoản"}
                </Button>
              </form>

              <div className="relative flex items-center justify-center">
                <div className="w-full border-t border-slate-200" /><span className="absolute bg-white px-3 text-xs text-slate-400">hoặc</span>
              </div>

              <Button type="button" variant="outline" disabled={loading} onClick={() => setErrors({ form: "Đăng ký Google chưa được kết nối OAuth." })}>
                <svg aria-hidden="true" className="h-5 w-5 shrink-0" viewBox="0 0 48 48">
                  <path fill="#4285F4" d="M43.6 24.5c0-1.4-.1-2.8-.4-4.1H24v7.8h11c-.5 2.5-1.9 4.6-4.1 6v5h6.6c3.9-3.6 6.1-8.8 6.1-14.7z"/>
                  <path fill="#34A853" d="M24 44c5.5 0 10.1-1.8 13.5-4.8l-6.6-5c-1.8 1.2-4.1 2-6.9 2-5.3 0-9.8-3.6-11.4-8.4H5.8v5.2C9.2 39.6 16.1 44 24 44z"/>
                  <path fill="#FBBC05" d="M12.6 26.8a12 12 0 0 1 0-7.6V14H5.8a20 20 0 0 0 0 18z"/>
                  <path fill="#EA4335" d="M24 12c3 0 5.7 1 7.8 3l5.8-5.8C34.1 5.9 29.5 4 24 4 16.1 4 9.2 8.4 5.8 14l6.8 5.2C14.2 15.6 18.7 12 24 12z"/>
                </svg>
                Đăng ký với Google
              </Button>

              <p className="text-center text-sm text-slate-500">Đã có tài khoản? <Link href="/login" className="font-semibold text-brand-primary hover:underline">Đăng nhập</Link></p>
            </>
          ) : (
            <>
              <button type="button" onClick={() => { setStep("register"); clearMessages(); }} className="inline-flex items-center gap-2 text-sm font-medium text-slate-500 hover:text-brand-primary"><ArrowLeft size={16} /> Quay lại đăng ký</button>
              <div>
                <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-primary/10 text-brand-primary"><ShieldCheck size={24} /></div>
                <h1 className="text-2xl font-bold text-text-main">Xác thực email</h1>
                <p className="mt-2 text-sm leading-6 text-slate-500">Nhập mã PIN 6 chữ số được gửi đến <strong>{email}</strong>.</p>
              </div>
              <form onSubmit={handleVerify} className="space-y-4">
                <div className="grid grid-cols-6 gap-2">
                  {pin.map((digit, index) => (
                    <input key={index} aria-label={`Chữ số PIN ${index + 1}`} inputMode="numeric" autoComplete={index === 0 ? "one-time-code" : "off"} maxLength={1} value={digit} onChange={(e) => changePin(index, e.target.value)} disabled={loading} className="h-12 min-w-0 w-full rounded-xl border border-slate-200 text-center text-xl font-bold text-text-main outline-none focus:border-brand-primary focus:ring-2 focus:ring-brand-primary/10" />
                  ))}
                </div>
                {errors.pin && <p role="alert" className="text-xs text-red-600">{errors.pin}</p>}
                {success && <p role="status" className="rounded-lg bg-emerald-50 px-3 py-2 text-sm leading-5 text-emerald-700">{success}</p>}
                <Button type="submit" disabled={loading} className="disabled:cursor-not-allowed disabled:opacity-60">{loading ? "Đang xác thực..." : "Xác thực tài khoản"}</Button>
                <Button type="button" variant="outline" disabled={loading} onClick={resendPin}>{loading ? "Đang gửi..." : "Gửi lại mã PIN"}</Button>
              </form>
            </>
          )}
        </div>
      </section>
    </main>
  );
}
