"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";

import { useAuth } from "@/components/providers/AppProviders";
import { Badge, statusVariant } from "@/components/ui/Badge";
import { workspaceService } from "@/services/workspaceService";

export default function DashboardPage() {
  const { activeWorkspace } = useAuth();

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ["dashboard-summary", activeWorkspace?.id],
    queryFn: () => workspaceService.dashboardSummary(activeWorkspace!.id),
    enabled: Boolean(activeWorkspace?.id),
  });

  if (!activeWorkspace) {
    return (
      <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center">
        <p className="text-sm text-slate-600">Bạn chưa chọn workspace nào.</p>
        <Link
          href="/workspaces"
          className="mt-3 inline-block rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white"
        >
          Chọn hoặc tạo Workspace
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Tổng quan vận hành</h1>
          <p className="text-sm text-slate-500">Số liệu thời gian thực từ cơ sở dữ liệu workspace.</p>
        </div>
        <Link
          href="/tickets"
          className="rounded-md bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-indigo-700"
        >
          Mở Ticket Inbox
        </Link>
      </div>

      {isError && (
        <div className="rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {(error as Error).message}
        </div>
      )}

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg border border-slate-200 bg-white" />
          ))}
        </div>
      ) : (
        data && (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
              <StatCard label="Khách hàng" value={data.customers_count} />
              <StatCard label="Sản phẩm" value={data.products_count} />
              <StatCard label="Đơn hàng" value={data.orders_count} />
              <StatCard label="Tickets đang mở" value={data.open_tickets_count} />
              <StatCard label="Đã giải quyết" value={data.resolved_tickets_count} />
            </div>

            <div className="rounded-lg border border-slate-200 bg-white">
              <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
                <h2 className="text-sm font-semibold text-slate-900">Tickets gần đây</h2>
                <Link href="/tickets" className="text-xs font-medium text-indigo-600 hover:underline">
                  Xem tất cả
                </Link>
              </div>
              {data.recent_tickets.length === 0 ? (
                <div className="p-6 text-center text-sm text-slate-500">
                  Chưa có ticket nào. Hãy tạo ticket đầu tiên hoặc import dữ liệu mẫu qua CSV.
                </div>
              ) : (
                <div className="divide-y divide-slate-100">
                  {data.recent_tickets.map((t) => (
                    <Link
                      key={t.id}
                      href={`/tickets/${t.id}`}
                      className="flex items-center justify-between px-4 py-3 hover:bg-slate-50"
                    >
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-slate-900">{t.subject}</p>
                        <p className="text-xs text-slate-500">{t.customer_name || "Khách hàng"}</p>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant={statusVariant(t.priority)}>{t.priority}</Badge>
                        <Badge variant={statusVariant(t.status)}>{t.status}</Badge>
                      </div>
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </>
        )
      )}
    </div>
  );
}

function StatCard({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <p className="text-xs font-medium text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-semibold tabular-nums text-slate-900">{value}</p>
    </div>
  );
}
