'use client';

import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Loader2, MessageSquare, Send, Trash2 } from 'lucide-react';
import { apiClient, ApiError } from '@/lib/apiClient';
import type { PageResponse, QuestionCommentItem } from '@/lib/types';

export interface QuestionCommentSectionProps {
  questionId: number;
  compact?: boolean;
  onCountChange?: (count: number) => void;
}

function formatCommentDate(iso?: string | null): string {
  if (!iso) return '';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function getInitials(name?: string | null): string {
  if (!name || !name.trim()) return 'U';
  const parts = name.trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export function QuestionCommentSection({
  questionId,
  compact = false,
  onCountChange,
}: QuestionCommentSectionProps) {
  const [comments, setComments] = useState<QuestionCommentItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const [content, setContent] = useState<string>('');
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);

  const loadComments = useCallback(async () => {
    if (!questionId) return;
    setLoading(true);
    setError(null);
    try {
      const res = await apiClient.get<
        QuestionCommentItem[] | PageResponse<QuestionCommentItem>
      >(`/questions/${questionId}/comments`);
      const list = Array.isArray(res) ? res : (res?.items ?? []);
      setComments(list);
      onCountChange?.(list.length);
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : 'Không thể tải danh sách góp ý cho câu hỏi này.'
      );
    } finally {
      setLoading(false);
    }
  }, [questionId, onCountChange]);

  useEffect(() => {
    void loadComments();
  }, [loadComments]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const trimmed = content.trim();
    if (!trimmed || submitting) return;

    setSubmitting(true);
    setSubmitError(null);
    try {
      const created = await apiClient.post<QuestionCommentItem>(
        `/questions/${questionId}/comments`,
        { content: trimmed }
      );
      setComments((prev) => {
        const next = [created, ...prev];
        onCountChange?.(next.length);
        return next;
      });
      setContent('');
    } catch (err) {
      setSubmitError(
        err instanceof ApiError
          ? err.message
          : 'Không thể gửi góp ý. Vui lòng thử lại.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (commentId: number) => {
    if (deletingId !== null) return;
    setDeletingId(commentId);
    setSubmitError(null);
    try {
      await apiClient.delete<unknown>(
        `/questions/${questionId}/comments/${commentId}`
      );
      setComments((prev) => {
        const next = prev.filter((c) => c.id !== commentId);
        onCountChange?.(next.length);
        return next;
      });
    } catch (err) {
      setSubmitError(
        err instanceof ApiError
          ? err.message
          : 'Không thể xóa bình luận lúc này.'
      );
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className={compact ? 'space-y-3' : 'space-y-4'}>
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <MessageSquare size={compact ? 14 : 16} className="text-[#4557DB]" />
          <h4 className={`font-bold text-[#18223F] ${compact ? 'text-xs' : 'text-sm'}`}>
            Góp ý & thảo luận ({comments.length})
          </h4>
        </div>
      </div>

      {/* New comment form */}
      <form onSubmit={handleSubmit} className="space-y-2">
        <textarea
          value={content}
          onChange={(e) => setContent(e.target.value)}
          rows={compact ? 2 : 3}
          maxLength={1000}
          placeholder="Chia sẻ nhận xét về độ rõ ràng, độ khó hoặc gợi ý cải thiện câu hỏi..."
          className={`w-full resize-y rounded-xl border border-[#DFE6F5] bg-white px-3 py-2.5 text-[#18223F] outline-none transition placeholder:text-[#9AA6BD] focus:border-[#4557DB] ${
            compact ? 'text-xs leading-5' : 'text-sm leading-6'
          }`}
        />
        {submitError && (
          <p className="text-xs font-medium text-[#C94C5C]">{submitError}</p>
        )}
        <div className="flex items-center justify-between gap-2">
          <span className="text-[10px] text-[#8793AD]">
            {content.trim().length}/1000 ký tự
          </span>
          <button
            type="submit"
            disabled={submitting || !content.trim()}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#4557DB] px-3.5 py-2 text-xs font-semibold text-white shadow-xs transition hover:bg-[#3848BE] disabled:cursor-not-allowed disabled:opacity-45"
          >
            {submitting ? (
              <Loader2 size={13} className="animate-spin" />
            ) : (
              <Send size={13} />
            )}
            Gửi góp ý
          </button>
        </div>
      </form>

      {/* Comment list */}
      {loading ? (
        <div className="flex items-center justify-center gap-2 py-6 text-xs text-[#8793AD]">
          <Loader2 size={15} className="animate-spin text-[#4557DB]" />
          Đang tải góp ý…
        </div>
      ) : error ? (
        <div className="rounded-xl border border-[#F0C9CE] bg-[#FFF5F6] p-3 text-xs text-[#B34A58]">
          {error}
        </div>
      ) : comments.length === 0 ? (
        <p className="rounded-xl border border-dashed border-[#DFE6F5] bg-[#FAFBFF] px-4 py-5 text-center text-xs text-[#8793AD]">
          Chưa có góp ý nào. Hãy là người đầu tiên chia sẻ nhận xét.
        </p>
      ) : (
        <div className={compact ? 'space-y-2' : 'space-y-2.5'}>
          {comments.map((comment) => (
            <div
              key={comment.id}
              className={`rounded-xl border border-[#E7ECF7] bg-[#FAFBFF] ${
                compact ? 'p-3' : 'p-3.5'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div className="flex min-w-0 items-center gap-2">
                  <span className="grid h-7 w-7 shrink-0 place-items-center rounded-full bg-[#EEF1FF] text-[10px] font-bold text-[#4557DB]">
                    {getInitials(comment.authorName)}
                  </span>
                  <div className="min-w-0">
                    <p className="truncate text-xs font-bold text-[#18223F]">
                      {comment.authorName || 'Ứng viên'}
                    </p>
                    <p className="text-[10px] text-[#8793AD]">
                      {formatCommentDate(comment.createdAt)}
                    </p>
                  </div>
                </div>

                {comment.canDelete && (
                  <button
                    type="button"
                    onClick={() => void handleDelete(comment.id)}
                    disabled={deletingId === comment.id}
                    aria-label="Xóa bình luận"
                    title="Xóa bình luận"
                    className="rounded-lg p-1.5 text-[#8793AD] transition hover:bg-[#FFF0F1] hover:text-[#C94C5C] disabled:opacity-45"
                  >
                    {deletingId === comment.id ? (
                      <Loader2 size={13} className="animate-spin" />
                    ) : (
                      <Trash2 size={13} />
                    )}
                  </button>
                )}
              </div>

              <p
                className={`mt-2 whitespace-pre-wrap text-[#3A4866] ${
                  compact ? 'text-xs leading-5' : 'text-[13px] leading-6'
                }`}
              >
                {comment.content}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
