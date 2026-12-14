"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Search } from "lucide-react";
import Link from "next/link";
import { useState, type FormEvent } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { ApiError } from "@/services/apiClient";
import { customerService } from "@/services/customerService";

export default function CustomersPage() {
  const { activeWorkspace } = useAuth();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [showForm, setShowForm] = useState(false);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [city, setCity] = useState("");
  const [formError, setFormError] = useState<string | null>(null);

  const canManage = activeWorkspace?.role !== "AGENT";

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["customers", activeWorkspace?.id, search, page],
    queryFn: () => customerService.list(activeWorkspace!.id, { search, page, page_size: 20 }),
    enabled: Boolean(activeWorkspace?.id),
  });

  const createMutation = useMutation({
    mutationFn: (payload: { full_name: string; email?: string; phone?: string; city?: string }) =>
      customerService.create(activeWorkspace!.id, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["customers", activeWorkspace?.id] });
      setShowForm(false);
      setFullName("");
      setEmail("");
      setPhone("");
      setCity("");
      setFormError(null);
    },
    onError: (err) => setFormError(err instanceof ApiError ? err.message : "Lỗi tạo khách hàng"),
  });

  function handleCreate(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    createMutation.mutate({
      full_name: fullName,
      email: email || undefined,
      phone: phone || undefined,
      city: city || undefined,
    });
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Khách hàng</h1>
          <p className="text-sm text-slate-500">Quản lý hồ sơ khách hàng trong workspace.</p>
        </div>
        {canManage && (
          <button
            type="button"
            onClick={() => setShowForm((v) => !v)}
            className="inline-flex items-center gap-1.5 rounded-md bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-indigo-700"
          >
            <Plus className="h-4 w-4" /> Thêm khách hàng
          </button>
        )}
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="rounded-lg border border-slate-200 bg-white p-4 space-y-3">
          {formError && (
            <div className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {formError}
            </div>
          )}
          <div className="grid gap-3 sm:grid-cols-4">
            <input
              required
              placeholder="Họ và tên *"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
            <input
              type="email"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
            <input
              placeholder="Số điện thoại"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
            <input
              placeholder="Thành phố"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>
          <div className="flex gap-2">
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white"
            >
              {createMutation.isPending ? "Đang lưu..." : "Lưu khách hàng"}
            </button>
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="rounded-md border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600"
            >
              Hủy
            </button>
          </div>
        </form>
      )}

      <div className="relative max-w-sm">
        <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
        <input
          value={search}
          onChange={(e) => {
            setSearch(e.target.value);
            setPage(1);
          }}
          placeholder="Tìm theo tên, email, SĐT..."
          className="w-full rounded-md border border-slate-300 bg-white pl-9 pr-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
        />
      </div>

      {isError && (
        <div className="rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {(error as Error).message}
        </div>
      )}

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-medium uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Khách hàng</th>
              <th className="px-4 py-3">Email</th>
              <th className="px-4 py-3">SĐT</th>
              <th className="px-4 py-3">Thành phố</th>
              <th className="px-4 py-3">Nguồn</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {isLoading ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                  Đang tải danh sách khách hàng...
                </td>
              </tr>
            ) : data && data.items.length > 0 ? (
              data.items.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-indigo-600">
                    <Link href={`/customers/${c.id}`}>{c.full_name}</Link>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{c.email || "—"}</td>
                  <td className="px-4 py-3 text-slate-600">{c.phone || "—"}</td>
                  <td className="px-4 py-3 text-slate-600">{c.city || "—"}</td>
                  <td className="px-4 py-3 text-xs text-slate-500">{c.source}</td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                  Chưa có khách hàng nào.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {data && data.total > 20 && (
        <div className="flex items-center justify-between text-xs text-slate-500">
          <span>Tổng: {data.total}</span>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
              className="rounded border border-slate-200 bg-white px-2.5 py-1 disabled:opacity-50"
            >
              Trước
            </button>
            <button
              type="button"
              disabled={page * 20 >= data.total}
              onClick={() => setPage((p) => p + 1)}
              className="rounded border border-slate-200 bg-white px-2.5 py-1 disabled:opacity-50"
            >
              Sau
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
