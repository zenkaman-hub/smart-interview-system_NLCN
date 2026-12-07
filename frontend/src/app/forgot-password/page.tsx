"use client";

import { ClipboardEvent, FormEvent, useRef, useState } from "react";
import Link from "next/link";
import { AlertCircle, ArrowLeft, CheckCircle2, Info, LockKeyhole, Mail, ShieldCheck } from "lucide-react";
import { Button, Input } from "@/components/ui";
import BrandLogo from "@/components/ui/BrandLogo";

type Step = "email" | "pin" | "reset" | "done";
type MessageState = { type: "info" | "error"; text: string } | null;

const STEP_ORDER: { key: Exclude<Step, "done">; label: string }[] = [
  { key: "email", label: "Email" },
  { key: "pin", label: "Mã PIN" },
  { key: "reset", label: "Mật khẩu mới" },
];

export default function ForgotPasswordPage() {
  const [step, setStep] = useState<Step>("email");
  const [email, setEmail] = useState("");
  const [pin, setPin] = useState(["", "", "", "", "", ""]);
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState<MessageState>(null);
  const pinRefs = useRef<Array<HTMLInputElement | null>>([]);

  function requestPin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage(null);

    const trimmedEmail = email.trim();
    if (!trimmedEmail) {
      setMessage({ type: "error", text: "Vui lòng nhập email đã đăng ký." });
      return;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      setMessage({ type: "error", text: "Email chưa đúng định dạng." });
      return;
    }

    // TODO: Gọi API yêu cầu gửi PIN đặt lại mật khẩu đến email.
    setEmail(trimmedEmail);
    setPin(["", "", "", "", "", ""]);
    setStep("pin");
    setMessage({
      type: "info",
      text: "Chế độ xem trước: tính năng gửi mã PIN qua email đang được hoàn thiện. Bạn có thể nhập 6 chữ số bất kỳ để tiếp tục.",
    });
  }

  function updatePin(index: number, value: string) {
    const digit = value.replace(/\D/g, "").slice(-1);
    setPin((current) => {
      const next = [...current];
      next[index] = digit;
      return next;
    });
    if (message?.type === "error") setMessage(null);
    if (digit && index < 5) pinRefs.current[index + 1]?.focus();
  }

  function handlePinPaste(event: ClipboardEvent<HTMLInputElement>) {
    event.preventDefault();
    const digits = event.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6).split("");
    if (digits.length === 0) return;

    const next = ["", "", "", "", "", ""];
    digits.forEach((d, idx) => {
      next[idx] = d;
    });
    setPin(next);
    if (message?.type === "error") setMessage(null);

    const focusIndex = Math.min(digits.length, 5);
    pinRefs.current[focusIndex]?.focus();
  }

  function handlePinKeyDown(index: number, key: string) {
    if (key === "Backspace" && !pin[index] && index > 0) {
      pinRefs.current[index - 1]?.focus();
    }
  }

  function verifyPin(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pin.some((digit) => !digit)) {
      setMessage({ type: "error", text: "Vui lòng nhập đủ mã PIN gồm 6 chữ số." });
      return;
    }
    // TODO: Backend xác thực PIN, hạn sử dụng và số lần thử trước khi cho đổi mật khẩu.
    setMessage(null);
    setStep("reset");
  }

  function resetPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setMessage(null);
    if (password.length < 8) {
      setMessage({ type: "error", text: "Mật khẩu phải có ít nhất 8 ký tự." });
      return;
    }
    if (password !== confirmPassword) {
      setMessage({ type: "error", text: "Mật khẩu xác nhận chưa khớp." });
      return;
    }
    // TODO: Gửi PIN/token đã xác thực cùng mật khẩu mới lên backend.
    setStep("done");
  }

  function resendPin() {
    setPin(["", "", "", "", "", ""]);
    setMessage({
      type: "info",
      text: "Đã tạo yêu cầu gửi lại mã PIN (chế độ xem trước).",
    });
    pinRefs.current[0]?.focus();
    // TODO: Gọi API gửi lại PIN và áp dụng thời gian chờ/giới hạn gửi.
  }

  const currentStepIdx = STEP_ORDER.findIndex((item) => item.key === step);

  const stepContent = {
    email: {
      icon: <Mail size={26} strokeWidth={1.7} />,
      title: "Quên mật khẩu?",
      description: "Nhập email đã đăng ký. Chúng tôi sẽ gửi mã PIN 6 chữ số để bạn đặt lại mật khẩu.",
    },
    pin: {
      icon: <ShieldCheck size={26} strokeWidth={1.7} />,
      title: "Xác thực mã PIN",
      description: `Nhập mã PIN 6 chữ số đã gửi đến ${email}.`,
    },
    reset: {
      icon: <LockKeyhole size={26} strokeWidth={1.7} />,
      title: "Tạo mật khẩu mới",
      description: "Chọn mật khẩu mới có ít nhất 8 ký tự để bảo vệ tài khoản của bạn.",
    },
    done: {
      icon: <CheckCircle2 size={26} strokeWidth={1.7} />,
      title: "Đổi mật khẩu thành công",
      description: "Quy trình đặt lại mật khẩu đã hoàn tất.",
    },
  }[step];

  return (
    <main className="flex min-h-screen flex-col items-center justify-between bg-surface-bg px-5 py-8 sm:px-8">
      <div className="shrink-0">
        <BrandLogo />
      </div>

      <section className="my-6 w-full max-w-[460px]">
        <div className="rounded-2xl border border-border-soft bg-white px-6 py-8 shadow-[0_8px_28px_rgba(39,57,105,0.05)] sm:px-9 sm:py-9">
          {step !== "done" && (
            <div className="mb-6 flex items-center justify-center gap-2">
              {STEP_ORDER.map((item, idx) => {
                const isActive = idx === currentStepIdx;
                const isDone = idx < currentStepIdx;
                return (
                  <div key={item.key} className="flex items-center gap-2">
                    <span
                      className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                        isActive
                          ? "bg-surface-soft text-brand-primary"
                          : isDone
                            ? "bg-emerald-50 text-emerald-700"
                            : "text-text-muted/70"
                      }`}
                    >
                      <span>{idx + 1}.</span>
                      <span>{item.label}</span>
                    </span>
                    {idx < STEP_ORDER.length - 1 && (
                      <span className="h-px w-3 bg-border-soft" aria-hidden="true" />
                    )}
                  </div>
                );
              })}
            </div>
          )}

          <div
            className={`mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl ${
              step === "done"
                ? "bg-emerald-50 text-emerald-600"
                : "bg-surface-soft text-brand-primary"
            }`}
          >
            {stepContent.icon}
          </div>

          <h1 className="text-center text-2xl font-bold tracking-tight text-text-main">
            {stepContent.title}
          </h1>
          <p className="mx-auto mt-2 max-w-[360px] text-center text-sm leading-6 text-text-muted">
            {stepContent.description}
          </p>

          {step === "email" && (
            <form onSubmit={requestPin} noValidate className="mt-6 space-y-4">
              <Input
                id="email"
                label="Email"
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => {
                  setEmail(e.target.value);
                  if (message) setMessage(null);
                }}
                placeholder="name@example.com"
              />
              {message && (
                <div
                  role={message.type === "error" ? "alert" : "status"}
                  className={`flex items-start gap-2 rounded-xl border px-3.5 py-2.5 text-xs leading-5 ${
                    message.type === "error"
                      ? "border-red-200 bg-red-50 text-red-700"
                      : "border-brand-primary/15 bg-surface-soft/70 text-brand-primary"
                  }`}
                >
                  {message.type === "error" ? (
                    <AlertCircle size={15} className="mt-0.5 shrink-0" />
                  ) : (
                    <Info size={15} className="mt-0.5 shrink-0" />
                  )}
                  <span>{message.text}</span>
                </div>
              )}
              <Button type="submit" variant="primary">
                Gửi mã PIN đặt lại mật khẩu
              </Button>
            </form>
          )}

          {step === "pin" && (
            <form onSubmit={verifyPin} noValidate className="mt-6">
              <div className="grid grid-cols-6 gap-2 sm:gap-2.5">
                {pin.map((digit, index) => (
                  <input
                    key={index}
                    ref={(element) => {
                      pinRefs.current[index] = element;
                    }}
                    aria-label={`Chữ số PIN ${index + 1}`}
                    inputMode="numeric"
                    autoComplete={index === 0 ? "one-time-code" : "off"}
                    maxLength={1}
                    value={digit}
                    onChange={(e) => updatePin(index, e.target.value)}
                    onPaste={handlePinPaste}
                    onKeyDown={(e) => handlePinKeyDown(index, e.key)}
                    className="h-12 w-full min-w-0 rounded-xl border border-border-soft text-center text-lg font-bold text-text-main outline-none transition focus:border-brand-primary focus:ring-4 focus:ring-brand-primary/10"
                  />
                ))}
              </div>
              {message && (
                <div
                  role={message.type === "error" ? "alert" : "status"}
                  className={`mt-4 flex items-start gap-2 rounded-xl border px-3.5 py-2.5 text-xs leading-5 ${
                    message.type === "error"
                      ? "border-red-200 bg-red-50 text-red-700"
                      : "border-brand-primary/15 bg-surface-soft/70 text-brand-primary"
                  }`}
                >
                  {message.type === "error" ? (
                    <AlertCircle size={15} className="mt-0.5 shrink-0" />
                  ) : (
                    <Info size={15} className="mt-0.5 shrink-0" />
                  )}
                  <span>{message.text}</span>
                </div>
              )}
              <Button type="submit" variant="primary" className="mt-5">
                Xác thực mã PIN
              </Button>
              <button
                type="button"
                onClick={resendPin}
                className="mt-4 w-full text-sm font-semibold text-brand-primary hover:underline"
              >
                Chưa nhận được mã? Gửi lại PIN
              </button>
              <button
                type="button"
                onClick={() => {
                  setStep("email");
                  setMessage(null);
                }}
                className="mt-3.5 flex w-full items-center justify-center gap-1.5 text-sm font-medium text-text-muted transition hover:text-brand-primary"
              >
                <ArrowLeft size={15} /> Đổi email khác
              </button>
            </form>
          )}

          {step === "reset" && (
            <form onSubmit={resetPassword} noValidate className="mt-6 space-y-4">
              <Input
                id="newPassword"
                label="Mật khẩu mới"
                type="password"
                autoComplete="new-password"
                value={password}
                onChange={(e) => {
                  setPassword(e.target.value);
                  if (message) setMessage(null);
                }}
                placeholder="Nhập mật khẩu mới (ít nhất 8 ký tự)"
              />
              <Input
                id="confirmPassword"
                label="Xác nhận mật khẩu mới"
                type="password"
                autoComplete="new-password"
                value={confirmPassword}
                onChange={(e) => {
                  setConfirmPassword(e.target.value);
                  if (message) setMessage(null);
                }}
                placeholder="Nhập lại mật khẩu mới"
              />
              {message && (
                <div
                  role="alert"
                  className="flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs leading-5 text-red-700"
                >
                  <AlertCircle size={15} className="mt-0.5 shrink-0" />
                  <span>{message.text}</span>
                </div>
              )}
              <Button type="submit" variant="primary">
                Lưu mật khẩu mới
              </Button>
            </form>
          )}

          {step === "done" && (
            <div className="mt-6 space-y-5">
              <p className="rounded-xl border border-emerald-200/70 bg-emerald-50 p-4 text-center text-xs leading-5 text-emerald-800">
                Chế độ xem trước: bạn có thể quay lại trang đăng nhập ngay bây giờ.
              </p>
              <Link
                href="/login"
                className="flex w-full items-center justify-center rounded-xl bg-brand-primary px-4 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-brand-hover"
              >
                Quay lại đăng nhập
              </Link>
            </div>
          )}

          {step !== "done" && step !== "pin" && (
            <Link
              href="/login"
              className="mt-5 flex items-center justify-center gap-1.5 text-sm font-semibold text-brand-primary hover:underline"
            >
              <ArrowLeft size={15} /> Quay lại đăng nhập
            </Link>
          )}

          {step === "pin" && (
            <p className="mt-4 text-center text-xs text-text-muted/80">
              Mã PIN chỉ có hiệu lực trong thời gian ngắn và dùng một lần.
            </p>
          )}
        </div>
      </section>

      <footer className="shrink-0 px-4 text-center text-xs text-text-muted/80">
        © 2026 Smart Interview · Luyện tập tự tin, tiến bộ mỗi ngày.
      </footer>
    </main>
  );
}
