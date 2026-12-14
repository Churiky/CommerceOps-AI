"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";

import { useAuth } from "@/components/providers/AppProviders";
import { Badge, statusVariant } from "@/components/ui/Badge";
import { orderService } from "@/services/orderService";

export default function OrderDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { activeWorkspace } = useAuth();

  const { data: order, isLoading } = useQuery({
    queryKey: ["order", activeWorkspace?.id, id],
    queryFn: () => orderService.get(activeWorkspace!.id, id),
    enabled: Boolean(activeWorkspace?.id && id),
  });

  if (isLoading || !order) {
    return <div className="p-4 text-sm text-slate-500">Đang tải chi tiết đơn hàng...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <Link href="/orders" className="text-xs text-indigo-600 hover:underline">
            ← Quay lại danh sách đơn hàng
          </Link>
          <h1 className="mt-2 text-xl font-semibold text-slate-900">Đơn hàng {order.order_number}</h1>
        </div>
        <Badge variant={statusVariant(order.status)}>{order.status}</Badge>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-2 text-sm">
          <h2 className="font-semibold text-slate-900">Khách hàng</h2>
          <p className="text-slate-700">{order.customer?.full_name || "—"}</p>
          <p className="text-xs text-slate-500">{order.customer?.email || "—"}</p>
          <p className="text-xs text-slate-500">{order.customer?.phone || "—"}</p>
          <hr className="my-2 border-slate-100" />
          <p className="text-xs text-slate-500">
            Ngày đặt: {new Date(order.order_date).toLocaleString("vi-VN")}
          </p>
          <p className="text-sm font-semibold text-slate-900">
            Tổng cộng: {order.total_amount} {order.currency}
          </p>
        </div>

        <div className="lg:col-span-2 rounded-lg border border-slate-200 bg-white overflow-hidden">
          <div className="border-b border-slate-200 px-4 py-3">
            <h2 className="text-sm font-semibold text-slate-900">Sản phẩm trong đơn</h2>
          </div>
          <table className="min-w-full divide-y divide-slate-200 text-sm">
            <thead className="bg-slate-50 text-left text-xs font-medium uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Sản phẩm</th>
                <th className="px-4 py-2.5">SL</th>
                <th className="px-4 py-2.5">Đơn giá</th>
                <th className="px-4 py-2.5">Thành tiền</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {order.items.map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-2.5 font-medium text-slate-900">
                    {item.product_name || item.product_id}
                  </td>
                  <td className="px-4 py-2.5 tabular-nums">{item.quantity}</td>
                  <td className="px-4 py-2.5 tabular-nums">{item.unit_price}</td>
                  <td className="px-4 py-2.5 tabular-nums font-medium">{item.subtotal}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
