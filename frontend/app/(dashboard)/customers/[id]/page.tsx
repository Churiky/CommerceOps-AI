"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { Badge, statusVariant } from "@/components/ui/Badge";
import { customerService } from "@/services/customerService";
import { orderService } from "@/services/orderService";
import { ticketService } from "@/services/ticketService";

export default function CustomerDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { activeWorkspace } = useAuth();
  const queryClient = useQueryClient();
  const [phone, setPhone] = useState("");
  const [city, setCity] = useState("");
  const [saved, setSaved] = useState(false);

  const canManage = activeWorkspace?.role !== "AGENT";

  const { data: customer, isLoading } = useQuery({
    queryKey: ["customer", activeWorkspace?.id, id],
    queryFn: () => customerService.get(activeWorkspace!.id, id),
    enabled: Boolean(activeWorkspace?.id && id),
  });

  const { data: orders } = useQuery({
    queryKey: ["customer-orders", activeWorkspace?.id, id],
    queryFn: () => orderService.list(activeWorkspace!.id, { customer_id: id, page_size: 20 }),
    enabled: Boolean(activeWorkspace?.id && id),
  });

  const { data: tickets } = useQuery({
    queryKey: ["customer-tickets", activeWorkspace?.id, id],
    queryFn: () => ticketService.list(activeWorkspace!.id, { customer_id: id, page_size: 20 }),
    enabled: Boolean(activeWorkspace?.id && id),
  });

  useEffect(() => {
    if (customer) {
      setPhone(customer.phone || "");
      setCity(customer.city || "");
    }
  }, [customer]);

  const updateMutation = useMutation({
    mutationFn: () => customerService.update(activeWorkspace!.id, id, { phone, city }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["customer", activeWorkspace?.id, id] });
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
    },
  });

  function handleSave(e: FormEvent) {
    e.preventDefault();
    updateMutation.mutate();
  }

  if (isLoading || !customer) {
    return <div className="p-4 text-sm text-slate-500">Đang tải hồ sơ khách hàng...</div>;
  }

  return (
    <div className="space-y-6">
      <div>
        <Link href="/customers" className="text-xs text-indigo-600 hover:underline">
          ← Quay lại danh sách khách hàng
        </Link>
        <h1 className="mt-2 text-xl font-semibold text-slate-900">{customer.full_name}</h1>
        <p className="text-sm text-slate-500">{customer.email || "Không có email"}</p>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={handleSave} className="rounded-lg border border-slate-200 bg-white p-4 space-y-3">
          <h2 className="text-sm font-semibold text-slate-900">Thông tin liên hệ</h2>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Số điện thoại</label>
            <input
              disabled={!canManage}
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm disabled:bg-slate-50"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Thành phố</label>
            <input
              disabled={!canManage}
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="w-full rounded-md border border-slate-300 px-3 py-1.5 text-sm disabled:bg-slate-50"
            />
          </div>
          {canManage && (
            <button
              type="submit"
              disabled={updateMutation.isPending}
              className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white"
            >
              {saved ? "Đã lưu" : updateMutation.isPending ? "Đang lưu..." : "Cập nhật"}
            </button>
          )}
        </form>

        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">
            Lịch sử đơn hàng ({orders?.total ?? 0})
          </h2>
          <div className="space-y-2">
            {orders?.items.length ? (
              orders.items.map((o) => (
                <Link
                  key={o.id}
                  href={`/orders/${o.id}`}
                  className="flex items-center justify-between rounded border border-slate-100 p-2.5 text-xs hover:bg-slate-50"
                >
                  <span className="font-medium text-indigo-600">{o.order_number}</span>
                  <Badge variant={statusVariant(o.status)}>{o.status}</Badge>
                </Link>
              ))
            ) : (
              <p className="text-xs text-slate-500">Chưa có đơn hàng nào.</p>
            )}
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">
            Lịch sử Tickets ({tickets?.total ?? 0})
          </h2>
          <div className="space-y-2">
            {tickets?.items.length ? (
              tickets.items.map((t) => (
                <Link
                  key={t.id}
                  href={`/tickets/${t.id}`}
                  className="flex items-center justify-between rounded border border-slate-100 p-2.5 text-xs hover:bg-slate-50"
                >
                  <span className="truncate font-medium text-slate-800">{t.subject}</span>
                  <Badge variant={statusVariant(t.status)}>{t.status}</Badge>
                </Link>
              ))
            ) : (
              <p className="text-xs text-slate-500">Chưa có ticket nào.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
