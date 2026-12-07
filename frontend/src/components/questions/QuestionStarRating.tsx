'use client';

import { useEffect, useState } from 'react';
import { Loader2, Star } from 'lucide-react';
import { apiClient, ApiError } from '@/lib/apiClient';
import type { QuestionStarResponse } from '@/lib/types';

export interface QuestionStarRatingProps {
  questionId: number;
  initialStarred?: boolean;
  initialStarCount?: number;
  compact?: boolean;
  autoFetch?: boolean;
  onToggled?: (res: QuestionStarResponse) => void;
}

export function QuestionStarRating({
  questionId,
  initialStarred = false,
  initialStarCount = 0,
  compact = false,
  autoFetch = false,
  onToggled,
}: QuestionStarRatingProps) {
  const [starred, setStarred] = useState<boolean>(initialStarred);
  const [starCount, setStarCount] = useState<number>(initialStarCount);
  const [loading, setLoading] = useState<boolean>(autoFetch);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  // Sync props when not auto-fetching
  useEffect(() => {
    if (!autoFetch) {
      setStarred(initialStarred);
      setStarCount(initialStarCount);
      setError(null);
    }
  }, [autoFetch, questionId, initialStarred, initialStarCount]);

  // Auto-fetch star status when enabled
  useEffect(() => {
    if (!autoFetch || !questionId) return;
    let cancelled = false;

    const loadStar = async () => {
      setLoading(true);
      setError(null);
      try {
        const res = await apiClient.get<QuestionStarResponse>(
          `/questions/${questionId}/star`
        );
        if (cancelled || !res) return;
        setStarred(Boolean(res.starred));
        setStarCount(typeof res.starCount === 'number' ? res.starCount : 0);
      } catch {
        // Non-blocking: keep defaults if fetch fails
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    };

    void loadStar();
    return () => {
      cancelled = true;
    };
  }, [autoFetch, questionId]);

  const handleToggle = async () => {
    if (submitting || loading) return;

    const prevStarred = starred;
    const prevCount = starCount;
    const optimisticStarred = !prevStarred;
    const optimisticCount = Math.max(0, prevCount + (optimisticStarred ? 1 : -1));

    setStarred(optimisticStarred);
    setStarCount(optimisticCount);
    setSubmitting(true);
    setError(null);

    try {
      const res = await apiClient.post<QuestionStarResponse>(
        `/questions/${questionId}/star`
      );
      const nextStarred = res ? Boolean(res.starred) : optimisticStarred;
      const nextCount =
        res && typeof res.starCount === 'number' ? res.starCount : optimisticCount;

      setStarred(nextStarred);
      setStarCount(nextCount);

      if (res && onToggled) {
        onToggled(res);
      }
    } catch (err) {
      setStarred(prevStarred);
      setStarCount(prevCount);
      setError(
        err instanceof ApiError ? err.message : 'Không thể cập nhật trạng thái sao.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      className="inline-flex flex-wrap items-center gap-2"
      onClick={(e) => e.stopPropagation()}
    >
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          void handleToggle();
        }}
        disabled={submitting || loading}
        aria-pressed={starred}
        aria-label={starred ? 'Bỏ đánh dấu câu hỏi này' : 'Đánh dấu sao câu hỏi này'}
        className={`inline-flex items-center overflow-hidden rounded-xl border font-semibold transition focus:outline-none focus-visible:ring-2 focus-visible:ring-[#4557DB]/40 disabled:cursor-not-allowed disabled:opacity-60 ${
          compact ? 'text-[11px]' : 'text-xs'
        } ${
          starred
            ? 'border-[#F59E0B]/50 bg-[#FFFBEB] text-[#B45309] shadow-[0_1px_4px_rgba(245,158,11,.12)] hover:bg-[#FEF3C7]'
            : 'border-[#DFE6F5] bg-white text-[#273452] hover:border-[#B9C5F0] hover:bg-[#FAFBFF]'
        }`}
      >
        <span
          className={`inline-flex items-center gap-1.5 ${
            compact ? 'px-2.5 py-1.5' : 'px-3 py-2'
          }`}
        >
          {loading ? (
            <Loader2 size={compact ? 13 : 14} className="animate-spin text-[#8793AD]" />
          ) : (
            <Star
              size={compact ? 13 : 15}
              fill={starred ? '#F59E0B' : 'none'}
              className={starred ? 'text-[#F59E0B]' : 'text-[#7B88A3]'}
              strokeWidth={2}
            />
          )}
          <span>{starred ? 'Đã thích' : 'Hữu ích'}</span>
        </span>

        <span
          className={`inline-flex items-center border-l font-bold tabular-nums ${
            compact ? 'px-2 py-1.5' : 'px-2.5 py-2'
          } ${
            starred
              ? 'border-[#F59E0B]/30 bg-[#FEF3C7]/70 text-[#92400E]'
              : 'border-[#E6EBF6] bg-[#F7F9FF] text-[#4A5878]'
          }`}
        >
          {starCount}
        </span>
      </button>

      {error && (
        <span className="text-[11px] font-medium text-[#C94C5C]">{error}</span>
      )}
    </div>
  );
}
