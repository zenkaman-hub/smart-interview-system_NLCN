"use client";

import { FormEvent, useRef, useState } from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, LockKeyhole, Mail, Mic, ShieldCheck } from "lucide-react";
import { Button, Input } from "@/components/ui";

type Step = "email" | "pin" | "reset" | "done";

export default function ForgotPasswordPage() {
  const [step, setStep] = useState<Step>("email");
  const [email, setEmail] = useState("");
  const [pin, setPin] = useState(["", "", "", "", "", ""]);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState("");
  const pinRefs = useRef<Array<HTMLInputElement | null>>([]);

  function requestPin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    // TODO: Gọi API yêu cầu gửi PIN đặt lại mật khẩu đến email.
    setPin(["", "", "", "", "", ""]);
    setStep("pin");
    setMessage("Giao diện demo: mã PIN thật cần được gửi từ backend.");
  }

  function updatePin(index: number, value: string) {
    const digit = value.replace(/\D/g, "").slice(-1);
    setPin((current) => {
      const next = [...current];
      next[index] = digit;
      return next;
    });
    if (digit && index < 5) pinRefs.current[index + 1]?.focus();
  }

  function handlePinKeyDown(index: number, key: string) {
    if (key === "Backspace" && !pin[index] && index > 0) pinRefs.current[index - 1]?.focus();
  }

  function verifyPin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pin.some((digit) => !digit)) {
      setMessage("Vui lòng nhập đủ mã PIN gồm 6 chữ số.");
      return;
    }
    // TODO: Backend xác thực PIN, hạn sử dụng và số lần thử trước khi cho đổi mật khẩu.
    setMessage("");
    setStep("reset");
  }

  function resetPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage("");
    if (password.length < 8) {
      setMessage("Mật khẩu phải có ít nhất 8 ký tự.");
      return;
    }
    if (password !== confirmPassword) {
      setMessage("Mật khẩu xác nhận chưa khớp.");
      return;
    }
    // TODO: Gửi PIN/token đã xác thực cùng mật khẩu mới lên backend.
    setStep("done");
  }

  function resendPin() {
    setPin(["", "", "", "", "", ""]);
    setMessage("Đã yêu cầu gửi lại mã PIN (demo giao diện).");
    pinRefs.current[0]?.focus();
    // TODO: Gọi API gửi lại PIN và áp dụng thời gian chờ/giới hạn gửi.
  }

  const stepContent = {
    email: {
      icon: <Mail size={28} strokeWidth={1.6} />,
      title: "Quên mật khẩu?",
      description: "Nhập email đã đăng ký. Chúng tôi sẽ gửi cho bạn mã PIN để đặt lại mật khẩu.",
    },
    pin: {
      icon: <ShieldCheck size={28} strokeWidth={1.6} />,
      title: "Xác thực mã PIN",
      description: `Nhập mã PIN 6 chữ số đã gửi đến ${email}.`,
    },
    reset: {
      icon: <LockKeyhole size={28} strokeWidth={1.6} />,
      title: "Tạo mật khẩu mới",
      description: "Hãy chọn mật khẩu mới có ít nhất 8 ký tự.",
    },
    done: {
      icon: <CheckCircle2 size={28} strokeWidth={1.6} />,
      title: "Đổi mật khẩu thành công",
      description: "Mật khẩu của bạn đã được cập nhật trong giao diện demo.",
    },
  }[step];

  return (
    <main className="relative flex min-h-screen flex-col items-center bg-[#F7F9FE] px-5 pb-20 pt-10 sm:px-8">
      <Link href="/login" className="flex items-center gap-2.5 text-xl font-bold tracking-tight text-[#18223F]">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#4557DB] text-white"><Mic size={20} /></span>
        Smart Interview
      </Link>

      <section className="my-auto w-full max-w-[560px] py-10">
        <div className="rounded-2xl border border-[#DFE6F5] bg-white px-6 py-8 shadow-[0_8px_28px_rgba(39,57,105,0.04)] sm:px-10 sm:py-10">
          <div className="mx-auto mb-6 flex h-[88px] w-[88px] items-center justify-center rounded-[28px] bg-[#EEF1FF] text-[#4557DB]">
            {stepContent.icon}
          </div>
          <h1 className="text-center text-2xl font-bold tracking-tight text-[#18223F] sm:text-[28px]">{stepContent.title}</h1>
          <p className="mx-auto mt-3 max-w-[440px] text-center text-sm leading-6 text-[#5D6B89]">{stepContent.description}</p>

          {step === "email" && (
            <form onSubmit={requestPin} className="mt-7">
              <Input
                id="email"
                label="Email"
                type="email"
                autoComplete="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Nhập email của bạn"
              />
              {message && <p role="status" className="mt-3 rounded-lg bg-[#4557DB]/5 px-3 py-2 text-sm leading-5 text-[#4557DB]">{message}</p>}
              <Button type="submit" variant="primary" className="mt-6 h-12">
                Gửi mã PIN đặt lại mật khẩu
              </Button>
            </form>
          )}

          {step === "pin" && (
            <form onSubmit={verifyPin} className="mt-7">
              <div className="flex justify-between gap-2 sm:gap-3">
                {pin.map((digit, index) => (
                  <input
                    key={index}
                    ref={(element) => { pinRefs.current[index] = element; }}
                    aria-label={`Chữ số PIN ${index + 1}`}
                    inputMode="numeric"
                    autoComplete={index === 0 ? "one-time-code" : "off"}
                    maxLength={1}
                    value={digit}
                    onChange={(e) => updatePin(index, e.target.value)}
                    onKeyDown={(e) => handlePinKeyDown(index, e.key)}
                    className="h-12 min-w-0 w-full rounded-xl border border-[#DDE4F2] text-center text-xl font-bold text-[#18223F] outline-none focus:border-[#4557DB] focus:ring-4 focus:ring-[#4557DB]/10"
                  />
                ))}
              </div>
              {message && <p role="status" className="mt-4 rounded-lg bg-[#4557DB]/5 px-3 py-2 text-sm leading-5 text-[#4557DB]">{message}</p>}
              <Button type="submit" variant="primary" className="mt-6 h-12">
                Xác thực mã PIN
              </Button>
              <button type="button" onClick={resendPin} className="mt-4 w-full text-sm font-semibold text-[#4557DB] hover:underline">Chưa nhận được mã? Gửi lại PIN</button>
              <button type="button" onClick={() => { setStep("email"); setMessage(""); }} className="mt-5 flex w-full items-center justify-center gap-2 text-sm font-medium text-slate-500 hover:text-[#4557DB]"><ArrowLeft size={16} /> Đổi email</button>
            </form>
          )}

          {step === "reset" && (
            <form onSubmit={resetPassword} className="mt-7 space-y-4">
              <Input
                id="newPassword"
                label="Mật khẩu mới"
                type="password"
                autoComplete="new-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Nhập mật khẩu mới"
              />
              <Input
                id="confirmPassword"
                label="Xác nhận mật khẩu mới"
                type="password"
                autoComplete="new-password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Nhập lại mật khẩu mới"
              />
              {message && <p role="status" className="rounded-lg bg-rose-50 px-3 py-2 text-sm leading-5 text-rose-700">{message}</p>}
              <Button type="submit" variant="primary" className="h-12">
                Lưu mật khẩu mới
              </Button>
            </form>
          )}

          {step === "done" && (
            <div className="mt-7">
              <p className="rounded-xl bg-emerald-50 p-4 text-center text-sm leading-6 text-emerald-800">Bạn có thể quay lại đăng nhập bằng mật khẩu mới sau khi đã kết nối API backend.</p>
              <Link href="/login" className="mt-6 flex h-12 w-full items-center justify-center rounded-xl bg-[#4557DB] text-sm font-semibold text-white transition hover:bg-[#3547CB]">Quay lại đăng nhập</Link>
            </div>
          )}

          {step !== "done" && step !== "pin" && (
            <Link href="/login" className="mt-6 flex items-center justify-center gap-2 text-sm font-semibold text-[#4557DB] hover:underline">
              <ArrowLeft size={16} /> Quay lại đăng nhập
            </Link>
          )}
          {step === "pin" && (
            <p className="mt-5 text-center text-xs leading-5 text-slate-400">Mã PIN nên có thời hạn và chỉ được sử dụng một lần.</p>
          )}
        </div>
      </section>

      <footer className="absolute bottom-6 px-4 text-center text-xs text-[#7A89A7]">
        © 2026 Smart Interview · Luyện tập tự tin, tiến bộ mỗi ngày.
      </footer>
    </main>
  );
}
