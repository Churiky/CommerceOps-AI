"use client";

import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { Badge, statusVariant } from "@/components/ui/Badge";
import { orderService } from "@/services/orderService";
import type { OrderStatus } from "@/types";

const ORDER_STATUSES: OrderStatus[] = [
  "PENDING",
  "CONFIRMED",
  "PROCESSING",
  "SHIPPED",
  "DELIVERED",
  "CANCELLED",
  "RETURNED",
];

export default function OrdersPage() {
  const { activeWorkspace } = useAuth();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<OrderStatus | "">("");

  const { data, isLoading } = useQuery({
    queryKey: ["orders", activeWorkspace?.id, search, status],
    queryFn: () => orderService.list(activeWorkspace!.id, { search, status, page_size: 20 }),
    enabled: Boolean(activeWorkspace?.id),
  });

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Đơn hàng</h1>
        <p className="text-sm text-slate-500">Tra cứu đơn hàng và trạng thái giao nhận.</p>
      </div>

      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Tìm mã đơn hàng..."
            className="w-full rounded-md border border-slate-300 bg-white pl-9 pr-3 py-1.5 text-sm"
          />
        </div>
        <select
          aria-label="Filter order status"
          value={status}
          onChange={(e) => setStatus(e.target.value as OrderStatus | "")}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">Tất cả trạng thái</option>
          {ORDER_STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-medium uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Mã đơn</th>
              <th className="px-4 py-3">Khách hàng</th>
              <th className="px-4 py-3">Trạng thái</th>
              <th className="px-4 py-3">Tổng tiền</th>
              <th className="px-4 py-3">Ngày đặt</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {isLoading ? (
              <tr>
                <td colSpan={5} className="px-4 py-6 text-center text-slate-500">
                  Đang tải đơn hàng...
                </td>
              </tr>
            ) : data && data.items.length > 0 ? (
              data.items.map((o) => (
                <tr key={o.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-indigo-600">
                    <Link href={`/orders/${o.id}`}>{o.order_number}</Link>
                  </td>
                  <td className="px-4 py-3 text-slate-700">{o.customer_name || "—"}</td>
                  <td className="px-4 py-3">
                    <Badge variant={statusVariant(o.status)}>{o.status}</Badge>
                  </td>
                  <td className="px-4 py-3 tabular-nums text-slate-800">
                    {o.total_amount} {o.currency}
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {new Date(o.order_date).toLocaleDateString("vi-VN")}
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                  Chưa có đơn hàng nào.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
