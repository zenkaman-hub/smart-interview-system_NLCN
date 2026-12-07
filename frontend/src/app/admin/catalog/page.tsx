'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Loader2,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  Tags,
  Trash2,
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
import type { FieldItem, InterviewTypeItem, PositionItem, TopicItem } from '@/lib/types';

type CatalogTabKey = 'fields' | 'positions' | 'topics' | 'interview-types' | 'distribution';

interface InterviewTopicItem {
  id: number;
  positionId: number;
  positionName?: string;
  topicId: number;
  topicName?: string;
  weight?: number | null;
  minQuestions?: number | null;
  maxQuestions?: number | null;
  isActive?: boolean;
}

const TABS: { key: CatalogTabKey; label: string }[] = [
  { key: 'fields', label: 'Lĩnh vực IT' },
  { key: 'positions', label: 'Vị trí' },
  { key: 'topics', label: 'Chủ đề' },
  { key: 'interview-types', label: 'Loại phỏng vấn' },
  { key: 'distribution', label: 'Phân bố chủ đề' },
];

function formatActiveStatus(active: boolean): string {
  return active ? 'Đang hoạt động' : 'Tạm ngưng';
}

export default function CatalogPage() {
  const [tab, setTab] = useState<CatalogTabKey>('fields');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [fields, setFields] = useState<FieldItem[]>([]);
  const [positions, setPositions] = useState<PositionItem[]>([]);
  const [topics, setTopics] = useState<TopicItem[]>([]);
  const [interviewTypes, setInterviewTypes] = useState<InterviewTypeItem[]>([]);
  const [distributions, setDistributions] = useState<InterviewTopicItem[]>([]);

  const [q, setQ] = useState('');
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  // Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState('');
  const [fieldId, setFieldId] = useState<number>(0);
  const [positionId, setPositionId] = useState<number>(0);
  const [topicId, setTopicId] = useState<number>(0);
  const [weight, setWeight] = useState('25');
  const [minQuestions, setMinQuestions] = useState('1');
  const [maxQuestions, setMaxQuestions] = useState('4');
  const [isActive, setIsActive] = useState(true);

  useEffect(() => {
    const key = new URLSearchParams(window.location.search).get('tab');
    if (
      key === 'fields' ||
      key === 'positions' ||
      key === 'topics' ||
      key === 'interview-types' ||
      key === 'distribution'
    ) {
      setTab(key);
    }
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [fData, pData, tData, itData] = await Promise.all([
        apiClient.get<FieldItem[]>('/catalog/fields'),
        apiClient.get<PositionItem[]>('/catalog/positions'),
        apiClient.get<TopicItem[]>('/catalog/topics'),
        apiClient.get<InterviewTypeItem[]>('/catalog/interview-types'),
      ]);
      setFields(Array.isArray(fData) ? fData : []);
      setPositions(Array.isArray(pData) ? pData : []);
      setTopics(Array.isArray(tData) ? tData : []);
      setInterviewTypes(Array.isArray(itData) ? itData : []);

      try {
        const distData = await apiClient.get<InterviewTopicItem[]>(
          '/admin/catalog/interview-topics'
        );
        setDistributions(Array.isArray(distData) ? distData : []);
      } catch {
        setDistributions([]);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể tải danh mục IT.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const openCreateModal = () => {
    setEditingId(null);
    setCode('');
    setName('');
    setDescription('');
    setCategory('');
    setFieldId(fields[0]?.id ?? 0);
    setPositionId(positions[0]?.id ?? 0);
    setTopicId(topics[0]?.id ?? 0);
    setWeight('25');
    setMinQuestions('1');
    setMaxQuestions('4');
    setIsActive(true);
    setModalOpen(true);
  };

  const openEditField = (item: FieldItem) => {
    setEditingId(item.id);
    setCode(item.fieldCode);
    setName(item.fieldName);
    setDescription(item.description || '');
    setIsActive(item.isActive);
    setModalOpen(true);
  };

  const openEditPosition = (item: PositionItem) => {
    setEditingId(item.id);
    setFieldId(item.fieldId);
    setCode(item.positionCode);
    setName(item.positionName);
    setDescription(item.description || '');
    setIsActive(item.isActive);
    setModalOpen(true);
  };

  const openEditTopic = (item: TopicItem) => {
    setEditingId(item.id);
    setCode(item.topicCode);
    setName(item.topicName);
    setCategory(item.category || '');
    setDescription(item.description || '');
    setIsActive(item.isActive);
    setModalOpen(true);
  };

  const openEditInterviewType = (item: InterviewTypeItem) => {
    setEditingId(item.id);
    setCode(item.typeCode);
    setName(item.typeName);
    setDescription(item.description || '');
    setIsActive(item.isActive);
    setModalOpen(true);
  };

  const openEditDistribution = (item: InterviewTopicItem) => {
    setEditingId(item.id);
    setPositionId(item.positionId);
    setTopicId(item.topicId);
    setWeight(String(item.weight ?? 25));
    setMinQuestions(String(item.minQuestions ?? 1));
    setMaxQuestions(String(item.maxQuestions ?? 4));
    setIsActive(item.isActive ?? true);
    setModalOpen(true);
  };

  const handleSave = async () => {
    setError('');
    setNotice('');
    setSaving(true);
    try {
      if (tab === 'fields') {
        if (!code.trim() || !name.trim()) {
          setError('Mã lĩnh vực và tên lĩnh vực là bắt buộc.');
          return;
        }
        const payload = {
          fieldCode: code.trim().toUpperCase(),
          fieldName: name.trim(),
          description: description.trim() || null,
          isActive,
        };
        if (editingId) {
          await apiClient.put(`/admin/catalog/fields/${editingId}`, payload);
        } else {
          await apiClient.post('/admin/catalog/fields', payload);
        }
      } else if (tab === 'positions') {
        if (!code.trim() || !name.trim() || !fieldId) {
          setError('Lĩnh vực cha, mã vị trí và tên vị trí là bắt buộc.');
          return;
        }
        const payload = {
          fieldId,
          positionCode: code.trim().toUpperCase(),
          positionName: name.trim(),
          description: description.trim() || null,
          isActive,
        };
        if (editingId) {
          await apiClient.put(`/admin/catalog/positions/${editingId}`, payload);
        } else {
          await apiClient.post('/admin/catalog/positions', payload);
        }
      } else if (tab === 'topics') {
        if (!code.trim() || !name.trim()) {
          setError('Mã chủ đề và tên chủ đề là bắt buộc.');
          return;
        }
        const payload = {
          topicCode: code.trim().toUpperCase(),
          topicName: name.trim(),
          category: category.trim() || null,
          description: description.trim() || null,
          isActive,
        };
        if (editingId) {
          await apiClient.put(`/admin/catalog/topics/${editingId}`, payload);
        } else {
          await apiClient.post('/admin/catalog/topics', payload);
        }
      } else if (tab === 'interview-types') {
        if (!code.trim() || !name.trim()) {
          setError('Mã loại và tên loại phỏng vấn là bắt buộc.');
          return;
        }
        const payload = {
          typeCode: code.trim().toUpperCase(),
          typeName: name.trim(),
          description: description.trim() || null,
          isActive,
        };
        if (editingId) {
          await apiClient.put(`/admin/catalog/interview-types/${editingId}`, payload);
        } else {
          await apiClient.post('/admin/catalog/interview-types', payload);
        }
      } else {
        if (!positionId || !topicId) {
          setError('Vui lòng chọn vị trí và chủ đề.');
          return;
        }
        const payload = {
          positionId,
          topicId,
          weight: Number(weight),
          minQuestions: Number(minQuestions),
          maxQuestions: Number(maxQuestions),
          isActive,
        };
        if (editingId) {
          await apiClient.put(`/admin/catalog/interview-topics/${editingId}`, payload);
        } else {
          await apiClient.post('/admin/catalog/interview-topics', payload);
        }
      }

      setModalOpen(false);
      setNotice(editingId ? 'Đã cập nhật danh mục thành công.' : 'Đã thêm danh mục mới thành công.');
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể lưu danh mục.');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (endpoint: string, id: number, label: string) => {
    if (!window.confirm(`Bạn có chắc muốn xóa "${label}"?`)) return;
    setError('');
    setNotice('');
    try {
      await apiClient.delete(`/admin/catalog/${endpoint}/${id}`);
      setNotice(`Đã xóa "${label}".`);
      await loadAll();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể xóa mục này.');
    }
  };

  const lowerQ = q.trim().toLowerCase();

  const filteredFields = useMemo(
    () =>
      fields.filter((x) =>
        `${x.fieldCode} ${x.fieldName} ${x.description || ''}`.toLowerCase().includes(lowerQ)
      ),
    [fields, lowerQ]
  );

  const filteredPositions = useMemo(
    () =>
      positions.filter((x) =>
        `${x.positionCode} ${x.positionName} ${x.fieldName || ''} ${x.description || ''}`
          .toLowerCase()
          .includes(lowerQ)
      ),
    [positions, lowerQ]
  );

  const filteredTopics = useMemo(
    () =>
      topics.filter((x) =>
        `${x.topicCode} ${x.topicName} ${x.category || ''} ${x.description || ''}`
          .toLowerCase()
          .includes(lowerQ)
      ),
    [topics, lowerQ]
  );

  const filteredInterviewTypes = useMemo(
    () =>
      interviewTypes.filter((x) =>
        `${x.typeCode} ${x.typeName} ${x.description || ''}`.toLowerCase().includes(lowerQ)
      ),
    [interviewTypes, lowerQ]
  );

  const filteredDistributions = useMemo(
    () =>
      distributions.filter((x) => {
        const pName =
          x.positionName || positions.find((p) => p.id === x.positionId)?.positionName || '';
        const tName = x.topicName || topics.find((t) => t.id === x.topicId)?.topicName || '';
        return `${pName} ${tName}`.toLowerCase().includes(lowerQ);
      }),
    [distributions, positions, topics, lowerQ]
  );

  const tabCounts: Record<CatalogTabKey, number> = {
    fields: fields.length,
    positions: positions.length,
    topics: topics.length,
    'interview-types': interviewTypes.length,
    distribution: distributions.length,
  };

  const currentTabLabel = TABS.find((t) => t.key === tab)?.label || 'Danh mục';

  const inputClass =
    'mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs font-normal text-[#18223F] outline-none transition focus:border-[#4557DB] focus:ring-2 focus:ring-[#4557DB]/15';

  return (
    <AppShell
      active={`/admin/catalog?tab=${tab}`}
      admin
      title="Danh mục IT"
      action={
        <PrimaryButton onClick={openCreateModal}>
          <Plus size={15} /> Thêm mới
        </PrimaryButton>
      }
    >
      <PageHeading
        title="Danh mục IT"
        description="Cấu hình lĩnh vực, vị trí, chủ đề, loại phỏng vấn và phân bố câu hỏi dùng cho ngân hàng câu hỏi và thiết lập phỏng vấn."
      >
        <SecondaryButton onClick={() => void loadAll()} disabled={loading}>
          <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Làm mới
        </SecondaryButton>
      </PageHeading>

      {error && (
        <div className="mb-4 flex items-center gap-2 rounded-xl border border-[#F3CDD2] bg-[#FFF0F1] px-4 py-3 text-xs text-[#C94C5C]">
          <AlertTriangle size={15} className="shrink-0" />
          <span className="flex-1">{error}</span>
          <button
            type="button"
            onClick={() => setError('')}
            className="rounded-lg p-1 transition hover:bg-[#FCE1E4]"
            aria-label="Đóng thông báo lỗi"
          >
            <X size={14} />
          </button>
        </div>
      )}

      {notice && (
        <div className="mb-4 flex items-center gap-2 rounded-xl border border-[#CBECE0] bg-[#E7F7F1] px-4 py-3 text-xs text-[#168267]">
          <CheckCircle2 size={15} className="shrink-0" />
          <span className="flex-1">{notice}</span>
          <button
            type="button"
            onClick={() => setNotice('')}
            className="rounded-lg p-1 transition hover:bg-[#D5F0E6]"
            aria-label="Đóng thông báo"
          >
            <X size={14} />
          </button>
        </div>
      )}

      <Card className="overflow-hidden !p-0">
        <div className="flex flex-col gap-3 border-b border-[#E9EDF7] bg-[#FAFBFF] px-4 py-3.5 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-1.5">
            {TABS.map((t) => {
              const active = tab === t.key;
              return (
                <button
                  key={t.key}
                  type="button"
                  onClick={() => {
                    setTab(t.key);
                    setQ('');
                  }}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-semibold transition ${
                    active
                      ? 'bg-[#4557DB] text-white shadow-sm'
                      : 'border border-[#DFE6F5] bg-white text-[#657493] hover:border-[#C7D2F0] hover:text-[#18223F]'
                  }`}
                >
                  <span>{t.label}</span>
                  <span
                    className={`rounded-full px-1.5 py-0.5 text-[10px] font-bold ${
                      active ? 'bg-white/20 text-white' : 'bg-[#F0F3F8] text-[#657493]'
                    }`}
                  >
                    {tabCounts[t.key]}
                  </span>
                </button>
              );
            })}
          </div>

          <label className="relative block w-full lg:w-72">
            <Search size={14} className="absolute left-3 top-2.5 text-[#8793AD]" />
            <input
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder={`Tìm trong ${currentTabLabel.toLowerCase()}…`}
              className="w-full rounded-xl border border-[#DFE6F5] bg-white py-2 pl-9 pr-8 text-xs text-[#18223F] outline-none transition focus:border-[#4557DB] focus:ring-2 focus:ring-[#4557DB]/15"
            />
            {q && (
              <button
                type="button"
                onClick={() => setQ('')}
                className="absolute right-2.5 top-2 rounded p-0.5 text-[#8793AD] hover:text-[#18223F]"
                aria-label="Xóa từ khóa"
              >
                <X size={13} />
              </button>
            )}
          </label>
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-2 py-14 text-xs text-[#657493]">
            <Loader2 size={18} className="animate-spin text-[#4557DB]" />
            Đang tải dữ liệu danh mục...
          </div>
        ) : (
          <>
            {tab === 'fields' &&
              (filteredFields.length === 0 ? (
                <EmptyState
                  icon={Tags}
                  title="Chưa có lĩnh vực IT"
                  description="Thêm lĩnh vực mới để phân loại vị trí và câu hỏi phỏng vấn."
                  action={
                    <PrimaryButton onClick={openCreateModal}>
                      <Plus size={14} /> Thêm mới
                    </PrimaryButton>
                  }
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[680px] text-left">
                    <thead className="border-b border-[#E9EDF7] bg-[#FAFBFF] text-[10px] uppercase tracking-wider text-[#8793AD]">
                      <tr>
                        <th className="px-4 py-3 font-semibold">Mã</th>
                        <th className="px-4 py-3 font-semibold">Tên lĩnh vực</th>
                        <th className="px-4 py-3 font-semibold">Mô tả</th>
                        <th className="px-4 py-3 font-semibold">Trạng thái</th>
                        <th className="px-4 py-3 text-right font-semibold">Thao tác</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EDF0F8]">
                      {filteredFields.map((row) => (
                        <tr key={row.id} className="transition hover:bg-[#FAFBFF]">
                          <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-medium text-[#4557DB]">
                            {row.fieldCode}
                          </td>
                          <td className="px-4 py-3 text-xs font-semibold text-[#18223F]">
                            {row.fieldName}
                          </td>
                          <td className="max-w-[340px] px-4 py-3 text-xs text-[#657493]">
                            <span className="line-clamp-2">{row.description || '—'}</span>
                          </td>
                          <td className="whitespace-nowrap px-4 py-3">
                            <Badge tone={row.isActive ? 'green' : 'gray'}>
                              {formatActiveStatus(row.isActive)}
                            </Badge>
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex justify-end gap-1.5">
                              <button
                                type="button"
                                onClick={() => openEditField(row)}
                                className="rounded-lg border border-[#DFE6F5] p-1.5 text-[#4557DB] transition hover:bg-[#EEF1FF]"
                                title="Chỉnh sửa"
                                aria-label="Chỉnh sửa"
                              >
                                <Pencil size={14} />
                              </button>
                              <button
                                type="button"
                                onClick={() => void handleDelete('fields', row.id, row.fieldName)}
                                className="rounded-lg border border-[#F3CDD2] p-1.5 text-[#C94C5C] transition hover:bg-[#FFF0F1]"
                                title="Xóa"
                                aria-label="Xóa"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}

            {tab === 'positions' &&
              (filteredPositions.length === 0 ? (
                <EmptyState
                  icon={Tags}
                  title="Chưa có vị trí nào"
                  description="Thêm vị trí tuyển dụng thuộc các lĩnh vực IT."
                  action={
                    <PrimaryButton onClick={openCreateModal}>
                      <Plus size={14} /> Thêm mới
                    </PrimaryButton>
                  }
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[720px] text-left">
                    <thead className="border-b border-[#E9EDF7] bg-[#FAFBFF] text-[10px] uppercase tracking-wider text-[#8793AD]">
                      <tr>
                        <th className="px-4 py-3 font-semibold">Mã</th>
                        <th className="px-4 py-3 font-semibold">Tên vị trí</th>
                        <th className="px-4 py-3 font-semibold">Lĩnh vực</th>
                        <th className="px-4 py-3 font-semibold">Trạng thái</th>
                        <th className="px-4 py-3 text-right font-semibold">Thao tác</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EDF0F8]">
                      {filteredPositions.map((row) => (
                        <tr key={row.id} className="transition hover:bg-[#FAFBFF]">
                          <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-medium text-[#4557DB]">
                            {row.positionCode}
                          </td>
                          <td className="px-4 py-3 text-xs font-semibold text-[#18223F]">
                            {row.positionName}
                          </td>
                          <td className="px-4 py-3 text-xs text-[#657493]">
                            {row.fieldName ||
                              fields.find((f) => f.id === row.fieldId)?.fieldName ||
                              `#${row.fieldId}`}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3">
                            <Badge tone={row.isActive ? 'green' : 'gray'}>
                              {formatActiveStatus(row.isActive)}
                            </Badge>
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex justify-end gap-1.5">
                              <button
                                type="button"
                                onClick={() => openEditPosition(row)}
                                className="rounded-lg border border-[#DFE6F5] p-1.5 text-[#4557DB] transition hover:bg-[#EEF1FF]"
                                title="Chỉnh sửa"
                                aria-label="Chỉnh sửa"
                              >
                                <Pencil size={14} />
                              </button>
                              <button
                                type="button"
                                onClick={() =>
                                  void handleDelete('positions', row.id, row.positionName)
                                }
                                className="rounded-lg border border-[#F3CDD2] p-1.5 text-[#C94C5C] transition hover:bg-[#FFF0F1]"
                                title="Xóa"
                                aria-label="Xóa"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}

            {tab === 'topics' &&
              (filteredTopics.length === 0 ? (
                <EmptyState
                  icon={Tags}
                  title="Chưa có chủ đề nào"
                  description="Thêm chủ đề kỹ thuật hoặc hành vi cho ngân hàng câu hỏi."
                  action={
                    <PrimaryButton onClick={openCreateModal}>
                      <Plus size={14} /> Thêm mới
                    </PrimaryButton>
                  }
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[720px] text-left">
                    <thead className="border-b border-[#E9EDF7] bg-[#FAFBFF] text-[10px] uppercase tracking-wider text-[#8793AD]">
                      <tr>
                        <th className="px-4 py-3 font-semibold">Mã</th>
                        <th className="px-4 py-3 font-semibold">Tên chủ đề</th>
                        <th className="px-4 py-3 font-semibold">Nhóm</th>
                        <th className="px-4 py-3 font-semibold">Trạng thái</th>
                        <th className="px-4 py-3 text-right font-semibold">Thao tác</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EDF0F8]">
                      {filteredTopics.map((row) => (
                        <tr key={row.id} className="transition hover:bg-[#FAFBFF]">
                          <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-medium text-[#4557DB]">
                            {row.topicCode}
                          </td>
                          <td className="px-4 py-3 text-xs font-semibold text-[#18223F]">
                            {row.topicName}
                          </td>
                          <td className="px-4 py-3 text-xs text-[#657493]">
                            {row.category || '—'}
                          </td>
                          <td className="whitespace-nowrap px-4 py-3">
                            <Badge tone={row.isActive ? 'green' : 'gray'}>
                              {formatActiveStatus(row.isActive)}
                            </Badge>
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex justify-end gap-1.5">
                              <button
                                type="button"
                                onClick={() => openEditTopic(row)}
                                className="rounded-lg border border-[#DFE6F5] p-1.5 text-[#4557DB] transition hover:bg-[#EEF1FF]"
                                title="Chỉnh sửa"
                                aria-label="Chỉnh sửa"
                              >
                                <Pencil size={14} />
                              </button>
                              <button
                                type="button"
                                onClick={() => void handleDelete('topics', row.id, row.topicName)}
                                className="rounded-lg border border-[#F3CDD2] p-1.5 text-[#C94C5C] transition hover:bg-[#FFF0F1]"
                                title="Xóa"
                                aria-label="Xóa"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}

            {tab === 'interview-types' &&
              (filteredInterviewTypes.length === 0 ? (
                <EmptyState
                  icon={Tags}
                  title="Chưa có loại phỏng vấn"
                  description="Thêm các hình thức phỏng vấn như kỹ thuật, hành vi hoặc tổng hợp."
                  action={
                    <PrimaryButton onClick={openCreateModal}>
                      <Plus size={14} /> Thêm mới
                    </PrimaryButton>
                  }
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[680px] text-left">
                    <thead className="border-b border-[#E9EDF7] bg-[#FAFBFF] text-[10px] uppercase tracking-wider text-[#8793AD]">
                      <tr>
                        <th className="px-4 py-3 font-semibold">Mã</th>
                        <th className="px-4 py-3 font-semibold">Tên loại phỏng vấn</th>
                        <th className="px-4 py-3 font-semibold">Mô tả</th>
                        <th className="px-4 py-3 font-semibold">Trạng thái</th>
                        <th className="px-4 py-3 text-right font-semibold">Thao tác</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EDF0F8]">
                      {filteredInterviewTypes.map((row) => (
                        <tr key={row.id} className="transition hover:bg-[#FAFBFF]">
                          <td className="whitespace-nowrap px-4 py-3 font-mono text-xs font-medium text-[#4557DB]">
                            {row.typeCode}
                          </td>
                          <td className="px-4 py-3 text-xs font-semibold text-[#18223F]">
                            {row.typeName}
                          </td>
                          <td className="max-w-[340px] px-4 py-3 text-xs text-[#657493]">
                            <span className="line-clamp-2">{row.description || '—'}</span>
                          </td>
                          <td className="whitespace-nowrap px-4 py-3">
                            <Badge tone={row.isActive ? 'green' : 'gray'}>
                              {formatActiveStatus(row.isActive)}
                            </Badge>
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex justify-end gap-1.5">
                              <button
                                type="button"
                                onClick={() => openEditInterviewType(row)}
                                className="rounded-lg border border-[#DFE6F5] p-1.5 text-[#4557DB] transition hover:bg-[#EEF1FF]"
                                title="Chỉnh sửa"
                                aria-label="Chỉnh sửa"
                              >
                                <Pencil size={14} />
                              </button>
                              <button
                                type="button"
                                onClick={() =>
                                  void handleDelete('interview-types', row.id, row.typeName)
                                }
                                className="rounded-lg border border-[#F3CDD2] p-1.5 text-[#C94C5C] transition hover:bg-[#FFF0F1]"
                                title="Xóa"
                                aria-label="Xóa"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}

            {tab === 'distribution' &&
              (filteredDistributions.length === 0 ? (
                <EmptyState
                  icon={Tags}
                  title="Chưa có cấu hình phân bố chủ đề"
                  description="Ánh xạ vị trí với chủ đề kèm trọng số để hệ thống phân bổ câu hỏi hợp lý."
                  action={
                    <PrimaryButton onClick={openCreateModal}>
                      <Plus size={14} /> Thêm phân bố
                    </PrimaryButton>
                  }
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[700px] text-left">
                    <thead className="border-b border-[#E9EDF7] bg-[#FAFBFF] text-[10px] uppercase tracking-wider text-[#8793AD]">
                      <tr>
                        <th className="px-4 py-3 font-semibold">Vị trí</th>
                        <th className="px-4 py-3 font-semibold">Chủ đề</th>
                        <th className="px-4 py-3 font-semibold">Trọng số</th>
                        <th className="px-4 py-3 font-semibold">Số câu (tối thiểu – tối đa)</th>
                        <th className="px-4 py-3 text-right font-semibold">Thao tác</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EDF0F8]">
                      {filteredDistributions.map((row) => {
                        const pName =
                          row.positionName ||
                          positions.find((p) => p.id === row.positionId)?.positionName ||
                          `#${row.positionId}`;
                        const tName =
                          row.topicName ||
                          topics.find((t) => t.id === row.topicId)?.topicName ||
                          `#${row.topicId}`;
                        return (
                          <tr key={row.id} className="transition hover:bg-[#FAFBFF]">
                            <td className="px-4 py-3 text-xs font-semibold text-[#18223F]">
                              {pName}
                            </td>
                            <td className="px-4 py-3 text-xs text-[#657493]">{tName}</td>
                            <td className="whitespace-nowrap px-4 py-3">
                              <Badge tone="blue">{row.weight ?? 0}%</Badge>
                            </td>
                            <td className="whitespace-nowrap px-4 py-3 text-xs text-[#657493]">
                              {row.minQuestions ?? 0} – {row.maxQuestions ?? 0} câu
                            </td>
                            <td className="px-4 py-3">
                              <div className="flex justify-end gap-1.5">
                                <button
                                  type="button"
                                  onClick={() => openEditDistribution(row)}
                                  className="rounded-lg border border-[#DFE6F5] p-1.5 text-[#4557DB] transition hover:bg-[#EEF1FF]"
                                  title="Chỉnh sửa"
                                  aria-label="Chỉnh sửa"
                                >
                                  <Pencil size={14} />
                                </button>
                                <button
                                  type="button"
                                  onClick={() =>
                                    void handleDelete(
                                      'interview-topics',
                                      row.id,
                                      `${pName} · ${tName}`
                                    )
                                  }
                                  className="rounded-lg border border-[#F3CDD2] p-1.5 text-[#C94C5C] transition hover:bg-[#FFF0F1]"
                                  title="Xóa"
                                  aria-label="Xóa"
                                >
                                  <Trash2 size={14} />
                                </button>
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              ))}
          </>
        )}
      </Card>

      {modalOpen && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-[#111A32]/45 p-4 backdrop-blur-[2px]">
          <div className="w-full max-w-md rounded-2xl border border-[#DFE6F5] bg-white shadow-2xl">
            <div className="flex items-center justify-between border-b border-[#E9EDF7] px-5 py-4">
              <h3 className="text-base font-bold text-[#18223F]">
                {editingId ? 'Cập nhật' : 'Thêm mới'} · {currentTabLabel}
              </h3>
              <button
                type="button"
                onClick={() => setModalOpen(false)}
                aria-label="Đóng"
                className="rounded-lg p-1.5 text-[#657493] transition hover:bg-[#F3F5FB] hover:text-[#18223F]"
              >
                <X size={18} />
              </button>
            </div>

            <div className="space-y-3.5 px-5 py-4">
              {tab === 'distribution' ? (
                <>
                  <label className="block text-xs font-semibold text-[#18223F]">
                    Vị trí
                    <select
                      value={positionId}
                      onChange={(e) => setPositionId(Number(e.target.value))}
                      className={inputClass}
                    >
                      {positions.map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.positionName}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="block text-xs font-semibold text-[#18223F]">
                    Chủ đề
                    <select
                      value={topicId}
                      onChange={(e) => setTopicId(Number(e.target.value))}
                      className={inputClass}
                    >
                      {topics.map((t) => (
                        <option key={t.id} value={t.id}>
                          {t.topicName}
                        </option>
                      ))}
                    </select>
                  </label>
                  <div className="grid grid-cols-3 gap-3">
                    <label className="block text-xs font-semibold text-[#18223F]">
                      Trọng số (%)
                      <input
                        type="number"
                        min="0"
                        max="100"
                        value={weight}
                        onChange={(e) => setWeight(e.target.value)}
                        className={inputClass}
                      />
                    </label>
                    <label className="block text-xs font-semibold text-[#18223F]">
                      Tối thiểu
                      <input
                        type="number"
                        min="0"
                        value={minQuestions}
                        onChange={(e) => setMinQuestions(e.target.value)}
                        className={inputClass}
                      />
                    </label>
                    <label className="block text-xs font-semibold text-[#18223F]">
                      Tối đa
                      <input
                        type="number"
                        min="1"
                        value={maxQuestions}
                        onChange={(e) => setMaxQuestions(e.target.value)}
                        className={inputClass}
                      />
                    </label>
                  </div>
                </>
              ) : (
                <>
                  {tab === 'positions' && (
                    <label className="block text-xs font-semibold text-[#18223F]">
                      Lĩnh vực IT
                      <select
                        value={fieldId}
                        onChange={(e) => setFieldId(Number(e.target.value))}
                        className={inputClass}
                      >
                        {fields.map((f) => (
                          <option key={f.id} value={f.id}>
                            {f.fieldName}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}

                  <label className="block text-xs font-semibold text-[#18223F]">
                    Mã định danh
                    <input
                      value={code}
                      onChange={(e) => setCode(e.target.value)}
                      placeholder="VD: BACKEND_DEVELOPER"
                      className={inputClass}
                    />
                  </label>

                  <label className="block text-xs font-semibold text-[#18223F]">
                    Tên hiển thị
                    <input
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="Nhập tên danh mục"
                      className={inputClass}
                    />
                  </label>

                  {tab === 'topics' && (
                    <label className="block text-xs font-semibold text-[#18223F]">
                      Nhóm chủ đề
                      <input
                        value={category}
                        onChange={(e) => setCategory(e.target.value)}
                        placeholder="VD: Kiến thức nền tảng, Backend, Kỹ năng mềm"
                        className={inputClass}
                      />
                    </label>
                  )}

                  <label className="block text-xs font-semibold text-[#18223F]">
                    Mô tả
                    <textarea
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      rows={3}
                      placeholder="Mô tả ngắn gọn về mục này…"
                      className={inputClass}
                    />
                  </label>
                </>
              )}

              <label className="flex cursor-pointer items-center gap-2 pt-1 text-xs font-medium text-[#18223F]">
                <input
                  type="checkbox"
                  checked={isActive}
                  onChange={(e) => setIsActive(e.target.checked)}
                  className="h-4 w-4 accent-[#4557DB]"
                />
                Kích hoạt sử dụng
              </label>
            </div>

            <div className="flex justify-end gap-2 border-t border-[#E9EDF7] bg-[#FAFBFF] px-5 py-3.5 rounded-b-2xl">
              <SecondaryButton onClick={() => setModalOpen(false)} disabled={saving}>
                Hủy
              </SecondaryButton>
              <PrimaryButton onClick={() => void handleSave()} disabled={saving}>
                {saving && <Loader2 size={14} className="animate-spin" />}
                Lưu danh mục
              </PrimaryButton>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
