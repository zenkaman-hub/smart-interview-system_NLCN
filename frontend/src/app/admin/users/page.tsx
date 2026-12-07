'use client';

import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Eye,
  Loader2,
  LockKeyhole,
  RefreshCw,
  RotateCcw,
  Search,
  ShieldCheck,
  UnlockKeyhole,
  UserCheck,
  UserX,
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
import { useAuth } from '@/lib/auth-context';
import type { PageResponse, UserProfile, UserRole, UserStatus } from '@/lib/types';

function formatDate(iso?: string | null): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('vi-VN');
}

function getInitial(name?: string | null): string {
  if (!name || !name.trim()) return 'U';
  const parts = name.trim().split(/\s+/);
  return parts[parts.length - 1][0].toUpperCase();
}

function formatRole(role: UserRole | string): string {
  switch (role) {
    case 'ADMIN':
      return 'Quản trị viên';
    case 'USER':
      return 'Ứng viên';
    default:
      return role || '—';
  }
}

function formatUserStatus(status: UserStatus | string): string {
  switch (status) {
    case 'ACTIVE':
      return 'Đang hoạt động';
    case 'LOCKED':
      return 'Đã khóa';
    case 'INACTIVE':
      return 'Chưa kích hoạt';
    default:
      return status || '—';
  }
}

function formatTargetLevel(level?: string | null): string {
  switch (level) {
    case 'INTERN':
      return 'Thực tập sinh';
    case 'FRESHER':
      return 'Fresher';
    case 'JUNIOR':
      return 'Junior';
    case 'MIDDLE':
      return 'Middle';
    case 'SENIOR':
      return 'Senior';
    default:
      return level || '—';
  }
}

export default function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const [rows, setRows] = useState<UserProfile[]>([]);
  const [page, setPage] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [totalElements, setTotalElements] = useState(0);

  const [q, setQ] = useState('');
  const [roleFilter, setRoleFilter] = useState('ALL');
  const [statusFilter, setStatusFilter] = useState('ALL');

  const [loading, setLoading] = useState(true);
  const [updating, setUpdating] = useState(false);
  const [selected, setSelected] = useState<UserProfile | null>(null);
  const [editRole, setEditRole] = useState<UserRole>('USER');
  const [editStatus, setEditStatus] = useState<UserStatus>('ACTIVE');

  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = new URLSearchParams({ page: String(page), size: '20' });
      if (q.trim()) params.set('q', q.trim());
      if (roleFilter !== 'ALL') params.set('role', roleFilter);
      if (statusFilter !== 'ALL') params.set('status', statusFilter);

      const res = await apiClient.get<PageResponse<UserProfile>>(
        `/admin/users?${params.toString()}`
      );
      setRows(Array.isArray(res?.items) ? res.items : []);
      setTotalElements(res?.totalElements ?? 0);
      setTotalPages(Math.max(1, res?.totalPages ?? 1));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể tải danh sách người dùng.');
    } finally {
      setLoading(false);
    }
  }, [page, q, roleFilter, statusFilter]);

  useEffect(() => {
    void loadUsers();
  }, [loadUsers]);

  const filtered = useMemo(() => {
    const query = q.trim().toLowerCase();
    return rows.filter(
      (u) =>
        (!query || `${u.fullName} ${u.email}`.toLowerCase().includes(query)) &&
        (roleFilter === 'ALL' || u.role === roleFilter) &&
        (statusFilter === 'ALL' || u.status === statusFilter)
    );
  }, [rows, q, roleFilter, statusFilter]);

  const openModal = (u: UserProfile) => {
    setSelected(u);
    setEditRole(u.role);
    setEditStatus(u.status);
  };

  const handlePatchUser = async (
    target: UserProfile,
    payload: { status?: UserStatus; role?: UserRole }
  ) => {
    if (currentUser && target.id === currentUser.id) {
      setError('Không thể tự khóa hoặc thay đổi vai trò của tài khoản đang đăng nhập.');
      return;
    }
    setUpdating(true);
    setError('');
    setNotice('');
    try {
      const updated = await apiClient.patch<UserProfile>(`/admin/users/${target.id}`, payload);
      setRows((prev) => prev.map((u) => (u.id === target.id ? { ...u, ...updated } : u)));
      setNotice(`Đã cập nhật tài khoản ${target.fullName}.`);
      setSelected(null);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Không thể cập nhật người dùng.');
    } finally {
      setUpdating(false);
    }
  };

  const activeCount = rows.filter((u) => u.status === 'ACTIVE').length;
  const lockedCount = rows.filter((u) => u.status === 'LOCKED').length;
  const hasActiveFilters = q.trim().length > 0 || roleFilter !== 'ALL' || statusFilter !== 'ALL';

  const resetFilters = () => {
    setQ('');
    setRoleFilter('ALL');
    setStatusFilter('ALL');
    setPage(0);
  };

  const selectClass =
    'rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs text-[#18223F] outline-none transition focus:border-[#4557DB] focus:ring-2 focus:ring-[#4557DB]/15';

  return (
    <AppShell active="/admin/users" admin title="Người dùng">
      <PageHeading
        title="Người dùng"
        description="Quản trị tài khoản ứng viên và quản trị viên. Bản ghi và âm thanh phỏng vấn riêng tư không hiển thị tại đây."
      >
        <SecondaryButton onClick={() => void loadUsers()} disabled={loading}>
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

      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        {[
          {
            label: 'Tổng tài khoản',
            value: totalElements.toLocaleString('vi-VN'),
            sub: 'Toàn hệ thống',
            icon: UserCheck,
            iconBg: 'bg-[#EEF1FF] text-[#4557DB]',
          },
          {
            label: 'Đang hoạt động',
            value: activeCount.toLocaleString('vi-VN'),
            sub: 'Trong trang hiện tại',
            icon: ShieldCheck,
            iconBg: 'bg-[#E7F7F1] text-[#168267]',
          },
          {
            label: 'Đã khóa',
            value: lockedCount.toLocaleString('vi-VN'),
            sub: 'Trong trang hiện tại',
            icon: UserX,
            iconBg: 'bg-[#FFF0F1] text-[#C94C5C]',
          },
        ].map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Card key={kpi.label} className="!p-4 md:!p-5">
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-xs font-medium text-[#8793AD]">{kpi.label}</p>
                  <b className="mt-2 block text-2xl tracking-tight text-[#18223F]">{kpi.value}</b>
                  <p className="mt-1 text-[11px] text-[#8793AD]">{kpi.sub}</p>
                </div>
                <span className={`grid h-9 w-9 place-items-center rounded-xl ${kpi.iconBg}`}>
                  <Icon size={18} />
                </span>
              </div>
            </Card>
          );
        })}
      </div>

      <Card className="overflow-hidden !p-0">
        <div className="border-b border-[#E9EDF7] bg-[#FAFBFF] px-4 py-3.5">
          <div className="grid gap-2.5 md:grid-cols-[1.6fr_1fr_1fr]">
            <label className="relative">
              <Search size={14} className="absolute left-3 top-2.5 text-[#8793AD]" />
              <input
                value={q}
                onChange={(e) => {
                  setQ(e.target.value);
                  setPage(0);
                }}
                placeholder="Tìm tên hoặc email…"
                className="w-full rounded-xl border border-[#DFE6F5] bg-white py-2 pl-9 pr-3 text-xs text-[#18223F] outline-none transition focus:border-[#4557DB] focus:ring-2 focus:ring-[#4557DB]/15"
              />
            </label>
            <select
              value={roleFilter}
              onChange={(e) => {
                setRoleFilter(e.target.value);
                setPage(0);
              }}
              className={selectClass}
            >
              <option value="ALL">Tất cả vai trò</option>
              <option value="USER">Ứng viên</option>
              <option value="ADMIN">Quản trị viên</option>
            </select>
            <select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(0);
              }}
              className={selectClass}
            >
              <option value="ALL">Tất cả trạng thái</option>
              <option value="ACTIVE">Đang hoạt động</option>
              <option value="LOCKED">Đã khóa</option>
              <option value="INACTIVE">Chưa kích hoạt</option>
            </select>
          </div>

          {hasActiveFilters && (
            <div className="mt-2.5 flex items-center justify-between text-[11px] text-[#657493]">
              <span>
                Đang lọc · <b className="text-[#18223F]">{filtered.length}</b> tài khoản hiển thị
              </span>
              <button
                type="button"
                onClick={resetFilters}
                className="inline-flex items-center gap-1 font-semibold text-[#4557DB] hover:underline"
              >
                <RotateCcw size={12} /> Đặt lại bộ lọc
              </button>
            </div>
          )}
        </div>

        {loading ? (
          <div className="flex items-center justify-center gap-2 py-14 text-xs text-[#657493]">
            <Loader2 size={18} className="animate-spin text-[#4557DB]" />
            Đang tải danh sách người dùng...
          </div>
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={Search}
            title="Không tìm thấy người dùng"
            description="Thay đổi từ khóa hoặc bộ lọc để tìm tài khoản."
            action={<SecondaryButton onClick={resetFilters}>Đặt lại bộ lọc</SecondaryButton>}
          />
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[820px] text-left">
                <thead className="border-b border-[#E9EDF7] bg-[#FAFBFF] text-[10px] uppercase tracking-wider text-[#8793AD]">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Người dùng</th>
                    <th className="px-4 py-3 font-semibold">Vai trò</th>
                    <th className="px-4 py-3 font-semibold">Trạng thái</th>
                    <th className="px-4 py-3 font-semibold">Cấp độ mục tiêu</th>
                    <th className="px-4 py-3 font-semibold">Ngày tạo</th>
                    <th className="px-4 py-3 text-right font-semibold">Thao tác</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#EDF0F8]">
                  {filtered.map((u) => {
                    const isSelf = currentUser?.id === u.id;
                    return (
                      <tr key={u.id} className="transition hover:bg-[#FAFBFF]">
                        <td className="px-4 py-3">
                          <div className="flex items-center gap-3">
                            <span className="grid h-8 w-8 shrink-0 place-items-center rounded-full bg-[#EEF1FF] text-xs font-bold text-[#4557DB]">
                              {getInitial(u.fullName)}
                            </span>
                            <div className="min-w-0">
                              <div className="flex items-center gap-1.5">
                                <b className="truncate text-xs text-[#18223F]">{u.fullName}</b>
                                {isSelf && <Badge tone="blue">Bạn</Badge>}
                              </div>
                              <span className="mt-0.5 block truncate text-[11px] text-[#8793AD]">
                                {u.email}
                              </span>
                            </div>
                          </div>
                        </td>
                        <td className="whitespace-nowrap px-4 py-3">
                          <Badge tone={u.role === 'ADMIN' ? 'blue' : 'gray'}>
                            {formatRole(u.role)}
                          </Badge>
                        </td>
                        <td className="whitespace-nowrap px-4 py-3">
                          <Badge
                            tone={
                              u.status === 'ACTIVE'
                                ? 'green'
                                : u.status === 'LOCKED'
                                  ? 'red'
                                  : 'gray'
                            }
                          >
                            {formatUserStatus(u.status)}
                          </Badge>
                        </td>
                        <td className="whitespace-nowrap px-4 py-3 text-xs text-[#657493]">
                          {formatTargetLevel(u.targetLevel)}
                        </td>
                        <td className="whitespace-nowrap px-4 py-3 text-[11px] text-[#8793AD]">
                          {formatDate(u.createdAt)}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex justify-end gap-1">
                            <button
                              type="button"
                              onClick={() => openModal(u)}
                              className="rounded-lg p-1.5 text-[#657493] transition hover:bg-[#EEF1FF] hover:text-[#4557DB]"
                              title="Chỉnh sửa vai trò / trạng thái"
                              aria-label="Chỉnh sửa vai trò / trạng thái"
                            >
                              <Eye size={15} />
                            </button>
                            {!isSelf && (
                              <button
                                type="button"
                                disabled={updating}
                                onClick={() =>
                                  void handlePatchUser(u, {
                                    status: u.status === 'ACTIVE' ? 'LOCKED' : 'ACTIVE',
                                  })
                                }
                                className="rounded-lg p-1.5 text-[#657493] transition hover:bg-[#FFF0F1] hover:text-[#C94C5C] disabled:opacity-40"
                                title={
                                  u.status === 'ACTIVE' ? 'Khóa tài khoản' : 'Mở khóa tài khoản'
                                }
                                aria-label={
                                  u.status === 'ACTIVE' ? 'Khóa tài khoản' : 'Mở khóa tài khoản'
                                }
                              >
                                {u.status === 'ACTIVE' ? (
                                  <LockKeyhole size={15} />
                                ) : (
                                  <UnlockKeyhole size={15} />
                                )}
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            <div className="flex items-center justify-between border-t border-[#E9EDF7] bg-[#FAFBFF] px-4 py-3">
              <span className="text-[11px] text-[#657493]">
                Trang <b className="text-[#18223F]">{page + 1}</b> / {totalPages} · Tổng{' '}
                <b className="text-[#18223F]">{totalElements.toLocaleString('vi-VN')}</b> người dùng
              </span>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  disabled={page === 0}
                  onClick={() => setPage((p) => Math.max(0, p - 1))}
                  className="rounded-lg border border-[#DFE6F5] bg-white p-1.5 text-[#18223F] transition hover:bg-[#F3F5FB] disabled:opacity-40"
                  aria-label="Trang trước"
                >
                  <ChevronLeft size={15} />
                </button>
                <span className="rounded-lg bg-[#EEF1FF] px-3 py-1.5 text-xs font-semibold text-[#4557DB]">
                  {page + 1}
                </span>
                <button
                  type="button"
                  disabled={page + 1 >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                  className="rounded-lg border border-[#DFE6F5] bg-white p-1.5 text-[#18223F] transition hover:bg-[#F3F5FB] disabled:opacity-40"
                  aria-label="Trang sau"
                >
                  <ChevronRight size={15} />
                </button>
              </div>
            </div>
          </>
        )}
      </Card>

      {selected && (
        <div className="fixed inset-0 z-50 grid place-items-center bg-[#111A32]/45 p-4 backdrop-blur-[2px]">
          <div className="w-full max-w-md rounded-2xl border border-[#DFE6F5] bg-white shadow-2xl">
            <div className="flex items-start justify-between border-b border-[#E9EDF7] px-5 py-4">
              <div>
                <h3 className="text-base font-bold text-[#18223F]">{selected.fullName}</h3>
                <p className="mt-0.5 text-xs text-[#8793AD]">{selected.email}</p>
              </div>
              <button
                type="button"
                onClick={() => setSelected(null)}
                aria-label="Đóng"
                className="rounded-lg p-1.5 text-[#657493] transition hover:bg-[#F3F5FB] hover:text-[#18223F]"
              >
                <X size={18} />
              </button>
            </div>

            <div className="px-5 py-4">
              {currentUser?.id === selected.id && (
                <div className="mb-3.5 rounded-xl border border-[#DFE6F5] bg-[#F7F9FF] px-3 py-2.5 text-[11px] text-[#657493]">
                  Bạn không thể tự thay đổi vai trò hoặc khóa tài khoản đang đăng nhập.
                </div>
              )}

              <div className="grid grid-cols-2 gap-3.5">
                <label className="block text-xs font-semibold text-[#18223F]">
                  Vai trò
                  <select
                    value={editRole}
                    disabled={currentUser?.id === selected.id}
                    onChange={(e) => setEditRole(e.target.value as UserRole)}
                    className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs font-normal text-[#18223F] outline-none transition focus:border-[#4557DB] disabled:bg-[#F7F9FF] disabled:text-[#8793AD]"
                  >
                    <option value="USER">Ứng viên</option>
                    <option value="ADMIN">Quản trị viên</option>
                  </select>
                </label>

                <label className="block text-xs font-semibold text-[#18223F]">
                  Trạng thái
                  <select
                    value={editStatus}
                    disabled={currentUser?.id === selected.id}
                    onChange={(e) => setEditStatus(e.target.value as UserStatus)}
                    className="mt-1.5 w-full rounded-xl border border-[#DFE6F5] bg-white px-3 py-2 text-xs font-normal text-[#18223F] outline-none transition focus:border-[#4557DB] disabled:bg-[#F7F9FF] disabled:text-[#8793AD]"
                  >
                    <option value="ACTIVE">Đang hoạt động</option>
                    <option value="LOCKED">Đã khóa</option>
                    <option value="INACTIVE">Chưa kích hoạt</option>
                  </select>
                </label>
              </div>
            </div>

            <div className="flex justify-end gap-2 rounded-b-2xl border-t border-[#E9EDF7] bg-[#FAFBFF] px-5 py-3.5">
              <SecondaryButton onClick={() => setSelected(null)} disabled={updating}>
                Đóng
              </SecondaryButton>
              {currentUser?.id !== selected.id && (
                <PrimaryButton
                  disabled={updating}
                  onClick={() =>
                    void handlePatchUser(selected, { role: editRole, status: editStatus })
                  }
                >
                  {updating && <Loader2 size={14} className="animate-spin" />}
                  Lưu thay đổi
                </PrimaryButton>
              )}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
