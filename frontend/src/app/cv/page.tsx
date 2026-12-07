'use client';

import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import {
  AlertTriangle,
  BriefcaseBusiness,
  CheckCircle2,
  Eye,
  FileText,
  FolderGit2,
  GraduationCap,
  Loader2,
  Plus,
  RefreshCw,
  Search,
  Trash2,
  UploadCloud,
  X,
} from 'lucide-react';
import {
  AppShell,
  Badge,
  Card,
  EmptyState,
  PageHeading,
  PrimaryButton,
  SecondaryButton,
} from '@/components/layout/AppShell';
import { apiClient, ApiError } from '@/lib/apiClient';
import type { CvItem } from '@/lib/types';

interface ExtractedProject {
  name: string;
  role?: string;
  description?: string;
  technologies: string[];
}

interface ExtractedExperience {
  company?: string;
  role?: string;
  startDate?: string;
  endDate?: string;
  technologies: string[];
}

interface ExtractedEducation {
  school?: string;
  degree?: string;
  major?: string;
}

interface ParsedCvSummaryView {
  summary: string | null;
  skills: string[];
  projects: ExtractedProject[];
  workExperience: ExtractedExperience[];
  education: ExtractedEducation[];
  totalExperienceMonths: number | null;
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function asStringArray(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value
    .filter((item): item is string => typeof item === 'string' && item.trim().length > 0)
    .map((item) => item.trim());
}

function extractParsedProfile(profile?: Record<string, unknown> | null): ParsedCvSummaryView {
  const root = asRecord(profile);
  if (!root) {
    return {
      summary: null,
      skills: [],
      projects: [],
      workExperience: [],
      education: [],
      totalExperienceMonths: null,
    };
  }

  const parsedCv = asRecord(root.parsed_cv) || asRecord(root.parsedCv) || root;
  const normalizedSkills =
    asRecord(root.normalized_skills) || asRecord(root.normalizedSkills);

  const skillCandidates = [
    ...asStringArray(normalizedSkills?.canonical_skills),
    ...asStringArray(normalizedSkills?.canonicalSkills),
    ...asStringArray(parsedCv.skills),
    ...asStringArray(parsedCv.programming_languages_and_tech),
    ...asStringArray(parsedCv.programmingLanguagesAndTech),
  ];
  const seen = new Set<string>();
  const skills: string[] = [];
  for (const s of skillCandidates) {
    const key = s.toLowerCase();
    if (!seen.has(key)) {
      seen.add(key);
      skills.push(s);
    }
  }

  const rawProjects = Array.isArray(parsedCv.projects) ? parsedCv.projects : [];
  const projects: ExtractedProject[] = rawProjects
    .map((item): ExtractedProject | null => {
      const rec = asRecord(item);
      if (!rec) return null;
      const name = typeof rec.name === 'string' ? rec.name.trim() : '';
      if (!name) return null;
      return {
        name,
        role: typeof rec.role === 'string' ? rec.role : undefined,
        description: typeof rec.description === 'string' ? rec.description : undefined,
        technologies: asStringArray(rec.technologies),
      };
    })
    .filter((p): p is ExtractedProject => p !== null);

  const rawExp = Array.isArray(parsedCv.work_experience)
    ? parsedCv.work_experience
    : Array.isArray(parsedCv.workExperience)
      ? parsedCv.workExperience
      : [];
  const workExperience: ExtractedExperience[] = rawExp
    .map((item): ExtractedExperience | null => {
      const rec = asRecord(item);
      if (!rec) return null;
      return {
        company: typeof rec.company === 'string' ? rec.company : undefined,
        role: typeof rec.role === 'string' ? rec.role : undefined,
        startDate:
          typeof rec.start_date === 'string'
            ? rec.start_date
            : typeof rec.startDate === 'string'
              ? rec.startDate
              : undefined,
        endDate:
          typeof rec.end_date === 'string'
            ? rec.end_date
            : typeof rec.endDate === 'string'
              ? rec.endDate
              : undefined,
        technologies: asStringArray(rec.technologies),
      };
    })
    .filter((e): e is ExtractedExperience => e !== null);

  const rawEdu = Array.isArray(parsedCv.education) ? parsedCv.education : [];
  const education: ExtractedEducation[] = rawEdu
    .map((item): ExtractedEducation | null => {
      const rec = asRecord(item);
      if (!rec) return null;
      return {
        school: typeof rec.school === 'string' ? rec.school : undefined,
        degree: typeof rec.degree === 'string' ? rec.degree : undefined,
        major: typeof rec.major === 'string' ? rec.major : undefined,
      };
    })
    .filter((e): e is ExtractedEducation => e !== null);

  const summary =
    typeof parsedCv.summary === 'string' && parsedCv.summary.trim()
      ? parsedCv.summary.trim()
      : null;

  const totalMonthsRaw =
    parsedCv.total_experience_months ?? parsedCv.totalExperienceMonths ?? null;
  const totalExperienceMonths =
    typeof totalMonthsRaw === 'number' && Number.isFinite(totalMonthsRaw)
      ? totalMonthsRaw
      : null;

  return {
    summary,
    skills,
    projects,
    workExperience,
    education,
    totalExperienceMonths,
  };
}

function formatFileSize(bytes: number): string {
  if (!Number.isFinite(bytes) || bytes <= 0) return '0 KB';
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

function formatDate(iso?: string | null): string {
  if (!iso) return '—';
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleDateString('vi-VN');
}

function statusBadge(status: CvItem['parseStatus']): {
  label: string;
  tone: 'green' | 'amber' | 'red';
} {
  switch (status) {
    case 'PARSED':
      return { label: 'Đã phân tích', tone: 'green' };
    case 'PENDING':
      return { label: 'Đang phân tích', tone: 'amber' };
    case 'FAILED':
      return { label: 'Lỗi phân tích', tone: 'red' };
  }
}

const MAX_CV_BYTES = 5 * 1024 * 1024;
const ALLOWED_MIME = [
  'application/pdf',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
];

export default function CVPage() {
  const [items, setItems] = useState<CvItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [deleting, setDeleting] = useState(false);

  const [query, setQuery] = useState('');
  const [modal, setModal] = useState<'upload' | 'detail' | 'delete' | null>(null);
  const [selected, setSelected] = useState<CvItem | null>(null);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const inputRef = useRef<HTMLInputElement>(null);

  const loadCvs = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const data = await apiClient.get<CvItem[]>('/cvs');
      setItems(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể tải danh sách CV.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadCvs();
  }, [loadCvs]);

  const handleUploadFile = async (file?: File) => {
    if (!file) return;
    setError('');
    setNotice('');

    const lowerName = file.name.toLowerCase();
    const validExt = lowerName.endsWith('.pdf') || lowerName.endsWith('.docx');
    if (!validExt && !ALLOWED_MIME.includes(file.type)) {
      setError('Chỉ hỗ trợ tệp định dạng .pdf hoặc .docx.');
      return;
    }
    if (file.size > MAX_CV_BYTES) {
      setError('Kích thước tệp vượt quá giới hạn 5 MB.');
      return;
    }

    const formData = new FormData();
    formData.append('file', file);

    setUploading(true);
    try {
      const created = await apiClient.upload<CvItem>('/cvs/upload', formData);
      setItems((prev) => [created, ...prev]);
      setModal(null);
      setNotice(
        `Đã tải lên CV "${created.fileName}" — ${statusBadge(created.parseStatus).label.toLowerCase()}.`
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể tải CV lên lúc này.');
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = '';
    }
  };

  const handleDelete = async () => {
    if (!selected) return;
    setDeleting(true);
    setError('');
    try {
      await apiClient.delete<void>(`/cvs/${selected.id}`);
      setItems((prev) => prev.filter((item) => item.id !== selected.id));
      setNotice(`Đã xóa CV "${selected.fileName}".`);
      setModal(null);
      setSelected(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể xóa CV.');
    } finally {
      setDeleting(false);
    }
  };

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter((cv) => {
      const parsed = extractParsedProfile(cv.parsedProfile);
      const haystack = [
        cv.fileName,
        parsed.summary || '',
        ...parsed.skills,
        ...parsed.projects.map((p) => p.name),
      ]
        .join(' ')
        .toLowerCase();
      return haystack.includes(q);
    });
  }, [items, query]);

  const selectedParsed = useMemo(
    () => (selected ? extractParsedProfile(selected.parsedProfile) : null),
    [selected]
  );

  return (
    <AppShell
      active="/cv"
      title="CV của tôi"
      description="Quản lý hồ sơ dùng để cá nhân hóa các buổi phỏng vấn."
      action={
        <PrimaryButton onClick={() => setModal('upload')}>
          <Plus size={16} /> Tải CV lên
        </PrimaryButton>
      }
    >
      <PageHeading
        eyebrow="PROFILE LIBRARY"
        title="CV của tôi"
        description="Tải lên CV (.pdf hoặc .docx ≤ 5 MB) để hệ thống trích xuất kỹ năng, dự án và cá nhân hóa câu hỏi phỏng vấn."
      >
        <SecondaryButton onClick={() => void loadCvs()} disabled={loading}>
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Làm mới
        </SecondaryButton>
      </PageHeading>

      {error && (
        <div className="mb-4 flex items-start gap-2 rounded-xl border border-[#F3CDD2] bg-[#FFF0F1] p-3 text-xs text-[#C94C5C]">
          <AlertTriangle size={15} className="mt-0.5 shrink-0" />
          <span className="flex-1">{error}</span>
          <button type="button" onClick={() => setError('')} aria-label="Đóng lỗi">
            <X size={14} />
          </button>
        </div>
      )}

      {notice && (
        <div className="mb-4 flex items-start gap-2 rounded-xl border border-[#CBECE0] bg-[#E7F7F1] p-3 text-xs text-[#168267]">
          <CheckCircle2 size={15} className="mt-0.5 shrink-0" />
          <span className="flex-1">{notice}</span>
          <button type="button" onClick={() => setNotice('')} aria-label="Đóng thông báo">
            <X size={14} />
          </button>
        </div>
      )}

      <div className="mb-5 flex flex-wrap gap-3">
        <label className="relative min-w-[240px] flex-1">
          <Search size={15} className="absolute left-3.5 top-3 text-[#8793AD]" />
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Tìm theo tên CV, kỹ năng hoặc tên dự án…"
            className="w-full rounded-xl border border-[#DFE6F5] bg-white py-2.5 pl-9 pr-9 text-xs text-[#18223F] outline-none transition focus:border-[#4557DB]"
          />
          {query && (
            <button
              type="button"
              onClick={() => setQuery('')}
              aria-label="Xóa từ khóa"
              className="absolute right-2.5 top-2.5 rounded-md p-0.5 text-[#8793AD] hover:bg-[#F0F3F8] hover:text-[#18223F]"
            >
              <X size={14} />
            </button>
          )}
        </label>
      </div>

      {loading ? (
        <Card>
          <div className="flex items-center justify-center gap-2 py-16 text-xs text-[#657493]">
            <Loader2 size={18} className="animate-spin text-[#4557DB]" />
            Đang tải danh sách CV...
          </div>
        </Card>
      ) : items.length === 0 ? (
        <Card>
          <EmptyState
            icon={FileText}
            title="Bạn chưa có CV nào"
            description="Tải CV PDF hoặc DOCX để hệ thống trích xuất kỹ năng, dự án và cá nhân hóa buổi luyện tập."
            action={
              <PrimaryButton onClick={() => setModal('upload')}>
                <UploadCloud size={15} /> Tải CV đầu tiên
              </PrimaryButton>
            }
          />
        </Card>
      ) : filtered.length === 0 ? (
        <Card>
          <EmptyState
            icon={Search}
            title="Không tìm thấy CV phù hợp"
            description="Thử thay đổi từ khóa tìm kiếm hoặc xóa bộ lọc."
            action={<SecondaryButton onClick={() => setQuery('')}>Xóa tìm kiếm</SecondaryButton>}
          />
        </Card>
      ) : (
        <div className="grid gap-4 xl:grid-cols-2">
          {filtered.map((cv) => {
            const parsed = extractParsedProfile(cv.parsedProfile);
            const badge = statusBadge(cv.parseStatus);
            return (
              <Card key={cv.id} className="transition hover:-translate-y-0.5 hover:shadow-md">
                <div className="flex items-start gap-3">
                  <span className="grid h-12 w-12 shrink-0 place-items-center rounded-xl bg-[#EEF1FF] text-[#4557DB]">
                    <FileText size={22} />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="truncate text-sm font-bold">{cv.fileName}</h3>
                      <Badge tone={badge.tone}>{badge.label}</Badge>
                    </div>
                    <p className="mt-1 text-[11px] text-[#8793AD]">
                      {formatFileSize(cv.fileSize)} · Tải lên {formatDate(cv.createdAt)}
                      {parsed.totalExperienceMonths !== null &&
                        ` · ~${parsed.totalExperienceMonths} tháng kinh nghiệm`}
                    </p>
                  </div>
                </div>

                {parsed.summary && (
                  <p className="mt-4 line-clamp-2 rounded-xl bg-[#F8FAFF] p-3 text-xs leading-5 text-[#4D5D7D]">
                    {parsed.summary}
                  </p>
                )}

                <div className="mt-4 border-t border-[#E9EDF7] pt-4">
                  <p className="mb-2 text-[10px] font-semibold uppercase tracking-wider text-[#8793AD]">
                    Kỹ năng trích xuất ({parsed.skills.length})
                  </p>
                  {parsed.skills.length > 0 ? (
                    <div className="flex flex-wrap gap-1.5">
                      {parsed.skills.slice(0, 10).map((skill) => (
                        <Badge key={skill} tone="teal">
                          {skill}
                        </Badge>
                      ))}
                      {parsed.skills.length > 10 && (
                        <Badge tone="gray">+{parsed.skills.length - 10}</Badge>
                      )}
                    </div>
                  ) : (
                    <p className="text-xs text-[#8793AD]">
                      {cv.parseStatus === 'PARSED'
                        ? 'Không tìm thấy kỹ năng rõ ràng trong CV.'
                        : 'Chưa có dữ liệu kỹ năng trích xuất.'}
                    </p>
                  )}
                </div>

                {parsed.projects.length > 0 && (
                  <div className="mt-3 text-[11px] text-[#657493]">
                    <FolderGit2 size={13} className="mr-1.5 inline text-[#4557DB]" />
                    Dự án: {parsed.projects.map((p) => p.name).slice(0, 3).join(', ')}
                    {parsed.projects.length > 3 ? ` (+${parsed.projects.length - 3})` : ''}
                  </div>
                )}

                <div className="mt-5 flex flex-wrap gap-2">
                  <SecondaryButton
                    onClick={() => {
                      setSelected(cv);
                      setModal('detail');
                    }}
                  >
                    <Eye size={14} /> Xem chi tiết
                  </SecondaryButton>
                  <button
                    type="button"
                    onClick={() => {
                      setSelected(cv);
                      setModal('delete');
                    }}
                    className="ml-auto rounded-xl px-3 py-2 text-xs font-semibold text-[#C94C5C] hover:bg-[#FFF0F1]"
                  >
                    <Trash2 size={14} className="mr-1 inline" /> Xóa
                  </button>
                </div>
              </Card>
            );
          })}
        </div>
      )}

      {modal && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-[#111A32]/40 p-4">
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h3 className="text-lg font-bold">
                  {modal === 'upload'
                    ? 'Tải CV lên'
                    : modal === 'detail'
                      ? 'Chi tiết CV đã phân tích'
                      : 'Xóa CV'}
                </h3>
                <p className="mt-1 text-xs text-[#7B88A3]">
                  {modal === 'upload'
                    ? 'Chọn tệp PDF hoặc DOCX (tối đa 5 MB) để hệ thống tự động phân tích.'
                    : selected?.fileName}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setModal(null)}
                disabled={uploading || deleting}
                aria-label="Đóng"
                className="rounded-lg p-1 text-[#8793AD] transition hover:bg-[#F3F5FA] hover:text-[#18223F]"
              >
                <X size={19} />
              </button>
            </div>

            {modal === 'upload' && (
              <div className="mt-5">
                <button
                  type="button"
                  disabled={uploading}
                  onClick={() => inputRef.current?.click()}
                  className="flex w-full flex-col items-center rounded-xl border border-dashed border-[#BFC9E6] bg-[#FAFBFF] p-8 text-center transition hover:border-[#4557DB] disabled:opacity-60"
                >
                  {uploading ? (
                    <>
                      <Loader2 size={28} className="mb-2 animate-spin text-[#4557DB]" />
                      <b className="text-sm">Đang tải lên & phân tích CV bằng AI...</b>
                      <span className="mt-1 text-xs text-[#8793AD]">
                        Quá trình trích xuất có thể mất vài giây.
                      </span>
                    </>
                  ) : (
                    <>
                      <UploadCloud size={28} className="mb-2 text-[#4557DB]" />
                      <b className="text-sm">Chọn CV từ máy tính</b>
                      <span className="mt-1 text-xs text-[#8793AD]">
                        Hỗ trợ .pdf, .docx · tối đa 5 MB
                      </span>
                    </>
                  )}
                </button>
                <input
                  ref={inputRef}
                  type="file"
                  accept=".pdf,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document"
                  className="hidden"
                  onChange={(e) => void handleUploadFile(e.target.files?.[0])}
                />
              </div>
            )}

            {modal === 'detail' && selected && selectedParsed && (
              <div className="mt-5 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-[#F7F9FF] p-4">
                  <div>
                    <p className="text-xs font-bold">{selected.fileName}</p>
                    <p className="mt-1 text-[11px] text-[#657493]">
                      {formatFileSize(selected.fileSize)} · Tải lên {formatDate(selected.createdAt)}
                    </p>
                  </div>
                  <Badge tone={statusBadge(selected.parseStatus).tone}>
                    {statusBadge(selected.parseStatus).label}
                  </Badge>
                </div>

                {selectedParsed.summary && (
                  <div>
                    <h4 className="text-xs font-bold uppercase tracking-wider text-[#8793AD]">
                      Tóm tắt hồ sơ
                    </h4>
                    <p className="mt-2 rounded-xl border border-[#E6EBF7] p-3 text-xs leading-6 text-[#3E4C6A]">
                      {selectedParsed.summary}
                    </p>
                  </div>
                )}

                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-[#8793AD]">
                    Kỹ năng đã trích xuất ({selectedParsed.skills.length})
                  </h4>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {selectedParsed.skills.length > 0 ? (
                      selectedParsed.skills.map((skill) => (
                        <Badge key={skill} tone="teal">
                          {skill}
                        </Badge>
                      ))
                    ) : (
                      <span className="text-xs text-[#8793AD]">
                        Chưa có kỹ năng được trích xuất.
                      </span>
                    )}
                  </div>
                </div>

                {selectedParsed.projects.length > 0 && (
                  <div>
                    <h4 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#8793AD]">
                      <FolderGit2 size={14} className="text-[#4557DB]" />
                      Dự án ({selectedParsed.projects.length})
                    </h4>
                    <div className="space-y-3">
                      {selectedParsed.projects.map((proj, idx) => (
                        <div
                          key={`${proj.name}-${idx}`}
                          className="rounded-xl border border-[#E6EBF7] p-3"
                        >
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <b className="text-xs">{proj.name}</b>
                            {proj.role && <Badge tone="blue">{proj.role}</Badge>}
                          </div>
                          {proj.description && (
                            <p className="mt-1.5 text-xs leading-5 text-[#657493]">
                              {proj.description}
                            </p>
                          )}
                          {proj.technologies.length > 0 && (
                            <div className="mt-2 flex flex-wrap gap-1">
                              {proj.technologies.map((tech) => (
                                <Badge key={tech} tone="gray">
                                  {tech}
                                </Badge>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {selectedParsed.workExperience.length > 0 && (
                  <div>
                    <h4 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#8793AD]">
                      <BriefcaseBusiness size={14} className="text-[#4557DB]" />
                      Kinh nghiệm làm việc
                    </h4>
                    <div className="space-y-2">
                      {selectedParsed.workExperience.map((exp, idx) => (
                        <div key={idx} className="rounded-xl border border-[#E6EBF7] p-3 text-xs">
                          <b className="block">
                            {exp.role || 'Chưa rõ vị trí'}
                            {exp.company ? ` · ${exp.company}` : ''}
                          </b>
                          {(exp.startDate || exp.endDate) && (
                            <p className="mt-0.5 text-[11px] text-[#8793AD]">
                              {exp.startDate || '?'} — {exp.endDate || 'Hiện tại'}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {selectedParsed.education.length > 0 && (
                  <div>
                    <h4 className="mb-2 flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#8793AD]">
                      <GraduationCap size={14} className="text-[#4557DB]" />
                      Học vấn
                    </h4>
                    <div className="space-y-2">
                      {selectedParsed.education.map((edu, idx) => (
                        <div key={idx} className="rounded-xl border border-[#E6EBF7] p-3 text-xs">
                          <b>{edu.school || 'Chưa rõ trường'}</b>
                          <p className="mt-0.5 text-[11px] text-[#657493]">
                            {[edu.degree, edu.major].filter(Boolean).join(' · ') || '—'}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {modal === 'delete' && selected && (
              <div className="mt-5">
                <div className="rounded-xl bg-[#FFF8E8] p-3 text-xs leading-5 text-[#8A6415]">
                  <AlertTriangle size={15} className="mr-1.5 inline" />
                  Bạn có chắc muốn xóa CV <b>{selected.fileName}</b>? Tệp sẽ bị xóa khỏi thư viện hồ
                  sơ của bạn.
                </div>
                <div className="mt-5 flex justify-end gap-2">
                  <SecondaryButton onClick={() => setModal(null)} disabled={deleting}>
                    Hủy
                  </SecondaryButton>
                  <button
                    type="button"
                    disabled={deleting}
                    onClick={() => void handleDelete()}
                    className="inline-flex items-center gap-2 rounded-xl bg-[#D94E62] px-4 py-2.5 text-sm font-semibold text-white hover:bg-[#BE3E51] disabled:opacity-50"
                  >
                    {deleting && <Loader2 size={14} className="animate-spin" />}
                    Xóa CV
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
