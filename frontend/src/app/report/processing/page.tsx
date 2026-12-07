'use client';

import { Suspense, useCallback, useEffect, useState } from 'react';
import { useRouter, useSearchParams } from 'next/navigation';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileText,
  Loader2,
  RefreshCw,
  Sparkles,
} from 'lucide-react';
import {
  AppShell,
  Card,
  PrimaryButton,
  SecondaryButton,
} from '@/components/layout/AppShell';
import { ApiError, apiClient } from '@/lib/apiClient';
import type { SessionStatusResponse } from '@/lib/types';

function ReportProcessingContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const sessionId = searchParams.get('sessionId')?.trim() || '';

  const [statusData, setStatusData] = useState<SessionStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [polling, setPolling] = useState(true);
  const [retryCount, setRetryCount] = useState(0);

  const fetchStatus = useCallback(async (): Promise<boolean> => {
    if (!sessionId) return false;
    try {
      const data = await apiClient.get<SessionStatusResponse>(`/sessions/${sessionId}/status`);
      setStatusData(data);
      setError(null);

      if (data.reportReady || data.status === 'COMPLETED') {
        setPolling(false);
        router.replace(`/report/${sessionId}`);
        return false;
      }

      if (data.status === 'FAILED' || data.status === 'ABANDONED') {
        setPolling(false);
        return false;
      }

      return true;
    } catch (err) {
      const message =
        err instanceof ApiError
          ? err.message
          : 'Không thể kiểm tra trạng thái xử lý báo cáo. Vui lòng thử lại.';
      setError(message);
      setPolling(false);
      return false;
    }
  }, [router, sessionId]);

  useEffect(() => {
    if (!sessionId) {
      setPolling(false);
      return;
    }

    let cancelled = false;
    let timer: ReturnType<typeof setInterval> | null = null;

    const runInitial = async () => {
      const shouldContinue = await fetchStatus();
      if (!cancelled && shouldContinue) {
        timer = setInterval(async () => {
          const keepGoing = await fetchStatus();
          if (!keepGoing && timer) {
            clearInterval(timer);
            timer = null;
          }
        }, 2000);
      }
    };

    setPolling(true);
    void runInitial();

    return () => {
      cancelled = true;
      if (timer) {
        clearInterval(timer);
      }
    };
  }, [fetchStatus, retryCount, sessionId]);

  const handleRetry = () => {
    setError(null);
    setPolling(true);
    setRetryCount((c) => c + 1);
  };

  if (!sessionId) {
    return (
      <div className="mx-auto flex min-h-[65vh] max-w-2xl items-center justify-center">
        <Card className="w-full p-6 text-center md:p-8">
          <span className="mx-auto grid h-14 w-14 place-items-center rounded-2xl bg-[#FFF0F1] text-[#C94C5C]">
            <AlertTriangle size={26} />
          </span>
          <h1 className="mt-4 text-xl font-extrabold md:text-2xl">Không tìm thấy buổi phỏng vấn</h1>
          <p className="mx-auto mt-2.5 max-w-md text-sm leading-6 text-[#657493]">
            Đường dẫn không có mã buổi phỏng vấn hợp lệ. Vui lòng chọn một buổi từ trang lịch sử để
            xem trạng thái hoặc báo cáo.
          </p>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            <PrimaryButton href="/history">Về lịch sử phỏng vấn</PrimaryButton>
            <SecondaryButton href="/interview/setup">Tạo buổi luyện mới</SecondaryButton>
          </div>
        </Card>
      </div>
    );
  }

  const isFailed =
    Boolean(error) ||
    statusData?.status === 'FAILED' ||
    statusData?.status === 'ABANDONED';
  const isReady = Boolean(statusData?.reportReady || statusData?.status === 'COMPLETED');

  const evaluatedCount = statusData?.evaluatedCount ?? 0;
  const totalAnswered = statusData?.totalAnswered ?? 0;
  const progressPercent = isReady
    ? 100
    : totalAnswered > 0
      ? Math.min(95, Math.max(10, Math.round((evaluatedCount / totalAnswered) * 100)))
      : 15;

  const steps = [
    {
      title: 'Thu thập câu trả lời',
      detail:
        totalAnswered > 0
          ? `Đã ghi nhận ${totalAnswered} câu trả lời`
          : 'Đang kiểm tra dữ liệu phiên phỏng vấn',
      done: totalAnswered > 0 || isReady,
      active: !isFailed && totalAnswered === 0 && !isReady,
    },
    {
      title: 'Chấm điểm chuyên môn & phân tích giọng nói',
      detail:
        totalAnswered > 0
          ? `Đã chấm ${evaluatedCount}/${totalAnswered} câu hỏi`
          : 'Chờ hoàn tất bước thu thập',
      done: isReady || (totalAnswered > 0 && evaluatedCount >= totalAnswered),
      active:
        !isFailed &&
        !isReady &&
        totalAnswered > 0 &&
        evaluatedCount < totalAnswered,
    },
    {
      title: 'Tổng hợp báo cáo phỏng vấn',
      detail: isReady
        ? 'Báo cáo đã sẵn sàng, đang chuyển hướng...'
        : 'Tổng hợp điểm trung bình, điểm mạnh & đề xuất',
      done: isReady,
      active:
        !isFailed &&
        !isReady &&
        totalAnswered > 0 &&
        evaluatedCount >= totalAnswered,
    },
  ];

  return (
    <div className="mx-auto flex min-h-[65vh] max-w-2xl items-center justify-center">
      <Card className="w-full p-6 text-center md:p-8">
        <span
          className={`mx-auto grid h-14 w-14 place-items-center rounded-2xl ${
            isFailed
              ? 'bg-[#FFF0F1] text-[#C94C5C]'
              : isReady
                ? 'bg-[#E7F7F1] text-[#168267]'
                : 'bg-[#EEF1FF] text-[#4557DB]'
          }`}
        >
          {isFailed ? (
            <AlertTriangle size={26} />
          ) : isReady ? (
            <CheckCircle2 size={26} />
          ) : (
            <Sparkles size={26} className="animate-pulse" />
          )}
        </span>

        <h1 className="mt-4 text-xl font-extrabold md:text-2xl">
          {isFailed
            ? 'Chưa thể hoàn tất phân tích'
            : isReady
              ? 'Báo cáo đã sẵn sàng!'
              : 'Đang chuẩn bị báo cáo của bạn'}
        </h1>

        <p className="mx-auto mt-2.5 max-w-md text-sm leading-6 text-[#657493]">
          {isFailed
            ? error ||
              'Quá trình đánh giá buổi phỏng vấn gặp sự cố hoặc đã bị hủy. Bạn có thể thử lại hoặc quay về lịch sử.'
            : isReady
              ? 'Đang chuyển bạn đến trang báo cáo chi tiết.'
              : 'Vui lòng đợi trong giây lát, báo cáo sẽ tự động mở khi hoàn tất.'}
        </p>

        {!isFailed && (
          <div className="mx-auto mt-6 max-w-md">
            <div className="mb-2 flex items-center justify-between text-xs">
              <span className="font-semibold text-[#18223F]">
                Tiến độ đánh giá
              </span>
              <span className="font-bold text-[#4557DB]">
                {totalAnswered > 0
                  ? `${evaluatedCount}/${totalAnswered} câu (${progressPercent}%)`
                  : `${progressPercent}%`}
              </span>
            </div>
            <div className="h-2.5 overflow-hidden rounded-full bg-[#EEF1FF]">
              <div
                className="h-full rounded-full bg-[#4557DB] transition-all duration-500"
                style={{ width: `${progressPercent}%` }}
              />
            </div>

            <div className="mt-7 space-y-4 text-left">
              {steps.map((step) => (
                <div key={step.title} className="flex items-center gap-3">
                  <span
                    className={`grid h-8 w-8 shrink-0 place-items-center rounded-lg ${
                      step.done
                        ? 'bg-[#E7F7F1] text-[#168267]'
                        : step.active
                          ? 'bg-[#EEF1FF] text-[#4557DB]'
                          : 'bg-[#F0F3F8] text-[#8793AD]'
                    }`}
                  >
                    {step.done ? (
                      <CheckCircle2 size={16} />
                    ) : step.active ? (
                      <Loader2 size={16} className="animate-spin" />
                    ) : (
                      <FileText size={16} />
                    )}
                  </span>
                  <span className="min-w-0 flex-1">
                    <b className="block text-xs text-[#18223F]">{step.title}</b>
                    <small className="text-[11px] text-[#657493]">{step.detail}</small>
                  </span>
                  <span
                    className={`h-2 w-2 shrink-0 rounded-full ${
                      step.done
                        ? 'bg-[#168267]'
                        : step.active
                          ? 'animate-pulse bg-[#4557DB]'
                          : 'bg-[#CBD3E4]'
                    }`}
                  />
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="mt-8 flex flex-wrap justify-center gap-2">
          {isFailed ? (
            <>
              <PrimaryButton onClick={handleRetry}>
                <RefreshCw size={15} /> Thử kiểm tra lại
              </PrimaryButton>
              <SecondaryButton href="/history">Về lịch sử</SecondaryButton>
            </>
          ) : isReady ? (
            <PrimaryButton href={`/report/${sessionId}`}>
              Mở báo cáo ngay <ArrowRight size={15} />
            </PrimaryButton>
          ) : (
            <SecondaryButton href="/history">Về lịch sử</SecondaryButton>
          )}
        </div>
      </Card>
    </div>
  );
}

export default function ReportProcessingPage() {
  return (
    <AppShell
      active="/history"
      title="Đang tạo báo cáo"
      description="Theo dõi trạng thái xử lý kết quả buổi phỏng vấn."
    >
      <Suspense
        fallback={
          <div className="mx-auto flex min-h-[65vh] max-w-2xl items-center justify-center">
            <Card className="w-full p-10 text-center">
              <Loader2 size={28} className="mx-auto animate-spin text-[#4557DB]" />
              <p className="mt-4 text-sm font-semibold text-[#18223F]">
                Đang tải trạng thái xử lý báo cáo...
              </p>
            </Card>
          </div>
        }
      >
        <ReportProcessingContent />
      </Suspense>
    </AppShell>
  );
}
