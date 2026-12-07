'use client';

import { useState } from 'react';
import Link from 'next/link';
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  MessageCircle,
  Search,
  Send,
  X,
} from 'lucide-react';
import { AppShell, Card, PageHeading, PrimaryButton } from '@/components/layout/AppShell';

const FAQS: { question: string; answer: string }[] = [
  {
    question: 'Làm sao để bắt đầu một buổi phỏng vấn?',
    answer:
      'Vào mục Phỏng vấn, chọn chế độ phỏng vấn chuẩn hoặc tự nhập câu hỏi, chọn vị trí và cấp độ mục tiêu rồi xác nhận cấu hình trước khi vào phòng phỏng vấn.',
  },
  {
    question: 'Tôi có bắt buộc phải tải CV lên không?',
    answer:
      'Không bắt buộc. Nếu bỏ qua CV, buổi luyện tập vẫn được thiết lập đầy đủ theo vị trí, cấp độ, chủ đề và mô tả công việc (JD) bạn cung cấp.',
  },
  {
    question: 'Tại sao một số câu trả lời chưa có chỉ số giọng nói?',
    answer:
      'Các chỉ số giọng nói chỉ hiển thị khi bạn trả lời bằng micro và bản ghi âm được hệ thống phân tích thành công. Nếu bạn nhập câu trả lời bằng văn bản, hệ thống sẽ tập trung chấm nội dung chuyên môn.',
  },
  {
    question: 'Tôi có thể xem lại kết quả và luyện lại các chủ đề yếu không?',
    answer:
      'Có. Mở mục Lịch sử hoặc Tiến bộ để xem báo cáo chi tiết từng buổi và chọn nút luyện ngay ở những chủ đề cần cải thiện.',
  },
  {
    question: 'Điểm số phỏng vấn được đánh giá như thế nào?',
    answer:
      'Mỗi câu trả lời được đánh giá dựa trên 3 nhóm tiêu chí: nội dung chuyên môn (độ chính xác, từ khóa, mức độ đầy đủ), phong thái giọng nói và kỹ năng giao tiếp.',
  },
];

const QUICK_GUIDES: { label: string; href: string }[] = [
  { label: 'Thiết lập buổi phỏng vấn', href: '/interview/setup' },
  { label: 'Quản lý CV của tôi', href: '/cv' },
  { label: 'Xem lịch sử & báo cáo', href: '/history' },
  { label: 'Theo dõi tiến bộ', href: '/progress' },
];

export default function SupportPage() {
  const [query, setQuery] = useState('');
  const [openIndex, setOpenIndex] = useState<number | null>(0);
  const [message, setMessage] = useState('');
  const [notice, setNotice] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const filteredFaqs = FAQS.map((item, idx) => ({ ...item, idx })).filter((item) =>
    `${item.question} ${item.answer}`.toLowerCase().includes(query.trim().toLowerCase())
  );

  const handleSubmit = () => {
    if (!message.trim()) {
      setNotice({ type: 'error', text: 'Vui lòng nhập nội dung cần hỗ trợ trước khi gửi.' });
      return;
    }
    setMessage('');
    setNotice({
      type: 'success',
      text: 'Đã ghi nhận yêu cầu hỗ trợ của bạn. Đội ngũ Smart Interview sẽ phản hồi sớm nhất.',
    });
  };

  return (
    <AppShell
      active="/support"
      title="Trung tâm hỗ trợ"
      description="Tìm câu trả lời nhanh và hướng dẫn sử dụng Smart Interview."
    >
      <PageHeading
        title="Chúng tôi có thể giúp gì cho bạn?"
        description="Tra cứu câu hỏi thường gặp hoặc truy cập nhanh hướng dẫn sử dụng các tính năng luyện phỏng vấn."
      />

      <label className="relative mb-5 block max-w-2xl">
        <Search size={16} className="absolute left-3.5 top-3 text-[#8793AD]" />
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Tìm theo từ khóa, ví dụ: CV, báo cáo, giọng nói, điểm số…"
          className="w-full rounded-xl border border-[#DFE6F5] bg-white py-2.5 pl-10 pr-9 text-sm text-[#18223F] outline-none transition focus:border-[#4557DB]"
        />
        {query && (
          <button
            type="button"
            onClick={() => setQuery('')}
            aria-label="Xóa từ khóa"
            className="absolute right-2.5 top-2.5 rounded-md p-1 text-[#8793AD] hover:bg-[#F0F3F8] hover:text-[#18223F]"
          >
            <X size={14} />
          </button>
        )}
      </label>

      <div className="grid gap-5 xl:grid-cols-[1.35fr_1fr]">
        <Card>
          <div className="mb-3 flex items-center gap-2">
            <span className="grid h-8 w-8 place-items-center rounded-xl bg-[#EEF1FF] text-[#4557DB]">
              <CircleHelp size={17} />
            </span>
            <h3 className="text-sm font-bold text-[#18223F]">Câu hỏi thường gặp</h3>
          </div>

          {filteredFaqs.length > 0 ? (
            <div className="divide-y divide-[#E9EDF7]">
              {filteredFaqs.map((item) => {
                const isOpen = openIndex === item.idx;
                return (
                  <div key={item.question} className="py-3.5">
                    <button
                      type="button"
                      onClick={() => setOpenIndex(isOpen ? null : item.idx)}
                      className="flex w-full items-center gap-3 text-left"
                    >
                      <span className="flex-1 text-xs font-semibold text-[#18223F] sm:text-sm">
                        {item.question}
                      </span>
                      <ChevronDown
                        size={16}
                        className={`shrink-0 text-[#8793AD] transition ${
                          isOpen ? 'rotate-180 text-[#4557DB]' : ''
                        }`}
                      />
                    </button>
                    {isOpen && (
                      <p className="mt-2.5 pr-6 text-xs leading-6 text-[#657493]">{item.answer}</p>
                    )}
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="py-8 text-center text-xs text-[#8793AD]">
              Không tìm thấy câu trả lời phù hợp. Hãy thử từ khóa khác.
            </p>
          )}
        </Card>

        <div className="space-y-5">
          <Card>
            <div className="flex items-center gap-2.5">
              <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#EEF1FF] text-[#4557DB]">
                <BookOpen size={18} />
              </span>
              <div>
                <h3 className="text-sm font-bold text-[#18223F]">Hướng dẫn nhanh</h3>
                <p className="text-[11px] text-[#8793AD]">Truy cập nhanh các khu vực chính</p>
              </div>
            </div>
            <div className="mt-4 space-y-2.5">
              {QUICK_GUIDES.map((guide) => (
                <Link
                  key={guide.href}
                  href={guide.href}
                  className="flex items-center justify-between rounded-xl border border-[#DFE6F5] px-3.5 py-2.5 text-xs font-semibold text-[#18223F] transition hover:border-[#B7C3F1] hover:bg-[#FAFBFF]"
                >
                  <span>{guide.label}</span>
                  <ArrowRight size={14} className="text-[#4557DB]" />
                </Link>
              ))}
            </div>
          </Card>

          <Card>
            <div className="flex items-center gap-2.5">
              <span className="grid h-9 w-9 place-items-center rounded-xl bg-[#E8F7F7] text-[#228A96]">
                <MessageCircle size={18} />
              </span>
              <div>
                <h3 className="text-sm font-bold text-[#18223F]">Gửi câu hỏi cho đội ngũ</h3>
                <p className="text-[11px] text-[#8793AD]">
                  Mô tả thắc mắc hoặc góp ý để chúng tôi hỗ trợ bạn.
                </p>
              </div>
            </div>

            <label className="mt-4 block text-xs font-semibold text-[#18223F]">
              Nội dung cần hỗ trợ
              <textarea
                value={message}
                onChange={(e) => {
                  setMessage(e.target.value);
                  if (notice) setNotice(null);
                }}
                rows={4}
                placeholder="Mô tả chi tiết vấn đề bạn đang gặp phải…"
                className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white p-3 text-xs font-normal leading-5 text-[#18223F] outline-none transition focus:border-[#4557DB]"
              />
            </label>

            <PrimaryButton className="mt-3 w-full" onClick={handleSubmit}>
              <Send size={14} /> Gửi yêu cầu
            </PrimaryButton>

            {notice && (
              <p
                className={`mt-3 flex items-start gap-1.5 rounded-xl p-2.5 text-xs ${
                  notice.type === 'success'
                    ? 'bg-[#E7F7F1] text-[#168267]'
                    : 'bg-[#FFF0F1] text-[#C94C5C]'
                }`}
              >
                {notice.type === 'success' && (
                  <CheckCircle2 size={14} className="mt-0.5 shrink-0" />
                )}
                <span>{notice.text}</span>
              </p>
            )}
          </Card>
        </div>
      </div>
    </AppShell>
  );
}
