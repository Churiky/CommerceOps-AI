"use client";

import { useQuery } from "@tanstack/react-query";
import { Calendar, Clock, RefreshCw, TrendingUp, Users } from "lucide-react";
import { useState } from "react";

import { AiPerformanceSection } from "@/components/analytics/AiPerformanceSection";
import { useAuth } from "@/components/providers/AppProviders";
import { Badge } from "@/components/ui/Badge";
import { analyticsService, type AnalyticsFilterParams } from "@/services/analyticsService";
import type { AnalyticsPreset, DistributionBucket } from "@/types";

function formatMinutes(val: number | null): string {
  if (val === null || Number.isNaN(val)) return "—";
  if (val < 60) return `${val.toFixed(1)} phút`;
  const hours = Math.floor(val / 60);
  const mins = Math.round(val % 60);
  return `${hours}g ${mins}p`;
}

export default function OperationsAnalyticsPage() {
  const { activeWorkspace } = useAuth();
  const wsId = activeWorkspace?.id || "";
  const isManagerOrAbove =
    activeWorkspace?.role === "OWNER" ||
    activeWorkspace?.role === "ADMIN" ||
    activeWorkspace?.role === "MANAGER";

  const [preset, setPreset] = useState<AnalyticsPreset>("30d");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [groupBy, setGroupBy] = useState<"day" | "week">("day");

  const filterParams: AnalyticsFilterParams =
    preset === "custom" && startDate && endDate
      ? { preset: "custom", start_date: startDate, end_date: endDate, group_by: groupBy }
      : { preset: preset === "custom" ? "30d" : preset, group_by: groupBy };

  const customRangeIncomplete = preset === "custom" && (!startDate || !endDate);

  const overviewQuery = useQuery({
    queryKey: ["analytics-overview", wsId, filterParams],
    queryFn: () => analyticsService.overview(wsId, filterParams),
    enabled: Boolean(wsId) && !customRangeIncomplete,
  });

  const trendsQuery = useQuery({
    queryKey: ["analytics-trends", wsId, filterParams],
    queryFn: () => analyticsService.trends(wsId, filterParams),
    enabled: Boolean(wsId) && !customRangeIncomplete,
  });

  const distributionQuery = useQuery({
    queryKey: ["analytics-distribution", wsId, filterParams],
    queryFn: () => analyticsService.distribution(wsId, filterParams),
    enabled: Boolean(wsId) && !customRangeIncomplete,
  });

  const agentsQuery = useQuery({
    queryKey: ["analytics-agents", wsId, filterParams],
    queryFn: () => analyticsService.agentPerformance(wsId, filterParams),
    enabled: Boolean(wsId) && !customRangeIncomplete,
  });

  const customersQuery = useQuery({
    queryKey: ["analytics-customers", wsId, filterParams],
    queryFn: () => analyticsService.customerInsights(wsId, filterParams),
    enabled: Boolean(wsId) && isManagerOrAbove && !customRangeIncomplete,
  });

  const aiQuery = useQuery({
    queryKey: ["analytics-ai", wsId, filterParams],
    queryFn: () => analyticsService.aiPerformance(wsId, filterParams),
    enabled: Boolean(wsId) && !customRangeIncomplete,
  });

  if (!activeWorkspace) {
    return (
      <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
        Vui lòng chọn workspace để xem phân tích vận hành.
      </div>
    );
  }

  const isLoading =
    overviewQuery.isLoading || trendsQuery.isLoading || distributionQuery.isLoading || agentsQuery.isLoading;
  const firstError =
    overviewQuery.error || trendsQuery.error || distributionQuery.error || agentsQuery.error || customersQuery.error;

  const overview = overviewQuery.data;
  const trends = trendsQuery.data;
  const dist = distributionQuery.data;
  const agents = agentsQuery.data;
  const customers = customersQuery.data;

  const maxTrendValue = Math.max(
    1,
    ...(trends?.series.flatMap((p) => [p.created_count, p.resolved_count]) ?? [1]),
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Phân tích vận hành (Operations Analytics)</h1>
          <p className="text-sm text-slate-500">
            Chỉ số hiệu suất hỗ trợ khách hàng tính trực tiếp từ dữ liệu PostgreSQL (múi giờ UTC).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-md border border-slate-200 bg-white p-0.5 text-xs font-medium">
            {(["7d", "30d", "90d", "custom"] as const).map((item) => (
              <button
                key={item}
                type="button"
                onClick={() => setPreset(item)}
                className={`rounded px-2.5 py-1.5 transition-colors ${
                  preset === item ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-100"
                }`}
              >
                {item === "7d" ? "7 ngày" : item === "30d" ? "30 ngày" : item === "90d" ? "90 ngày" : "Tùy chọn"}
              </button>
            ))}
          </div>

          {preset === "custom" && (
            <div className="flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-2 py-1 text-xs">
              <Calendar className="h-3.5 w-3.5 text-slate-400" />
              <input
                aria-label="Từ ngày"
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="text-slate-700 focus:outline-none"
              />
              <span className="text-slate-400">→</span>
              <input
                aria-label="Đến ngày"
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="text-slate-700 focus:outline-none"
              />
            </div>
          )}

          <select
            aria-label="Nhóm xu hướng"
            value={groupBy}
            onChange={(e) => setGroupBy(e.target.value as "day" | "week")}
            className="rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700"
          >
            <option value="day">Theo ngày</option>
            <option value="week">Theo tuần</option>
          </select>

          <button
            type="button"
            onClick={() => {
              overviewQuery.refetch();
              trendsQuery.refetch();
              distributionQuery.refetch();
              agentsQuery.refetch();
              aiQuery.refetch();
              if (isManagerOrAbove) customersQuery.refetch();
            }}
            className="inline-flex items-center gap-1 rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Làm mới
          </button>
        </div>
      </div>

      {customRangeIncomplete && (
        <div className="rounded-md border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-800">
          Vui lòng chọn đủ ngày bắt đầu và ngày kết thúc để xem dữ liệu tùy chọn.
        </div>
      )}

      {firstError && (
        <div className="rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {(firstError as Error).message}
        </div>
      )}

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="h-28 animate-pulse rounded-lg border border-slate-200 bg-white" />
          ))}
        </div>
      ) : (
        overview && (
          <>
            {/* KPI Row */}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <KpiCard
                title="Tổng Tickets (trong kỳ)"
                value={String(overview.total_tickets)}
                subtitle={`Mở: ${overview.open_tickets} · Đang xử lý: ${overview.in_progress_tickets} · Chờ: ${overview.pending_tickets}`}
              />
              <KpiCard
                title="Backlog hiện tại"
                value={String(overview.current_backlog_tickets)}
                subtitle={`Chưa gán trong kỳ: ${overview.unassigned_tickets} · Mở lại: ${overview.reopened_tickets}`}
              />
              <KpiCard
                title="Phản hồi đầu tiên (Public)"
                value={`${overview.first_response_rate}%`}
                subtitle={`TB: ${formatMinutes(overview.avg_first_response_minutes)} (${overview.first_response_count} tickets)`}
                icon={<Clock className="h-4 w-4 text-indigo-600" />}
              />
              <KpiCard
                title="Tỷ lệ giải quyết"
                value={`${overview.resolution_rate}%`}
                subtitle={`TB: ${formatMinutes(overview.avg_resolution_minutes)} · Trung vị: ${formatMinutes(overview.median_resolution_minutes)}`}
                icon={<TrendingUp className="h-4 w-4 text-emerald-600" />}
              />
            </div>

            {/* Ticket Creation vs Resolution Trend */}
            <div className="rounded-lg border border-slate-200 bg-white p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">Xu hướng tạo &amp; giải quyết Ticket</h2>
                  <p className="text-xs text-slate-500">
                    Tạo mới tính theo <code className="text-slate-700">created_at</code>; giải quyết tính theo{" "}
                    <code className="text-slate-700">resolved_at</code>.
                  </p>
                </div>
                <div className="flex items-center gap-4 text-xs text-slate-600">
                  <span className="flex items-center gap-1.5">
                    <span className="inline-block h-2.5 w-2.5 rounded-sm bg-indigo-500" /> Tạo mới
                  </span>
                  <span className="flex items-center gap-1.5">
                    <span className="inline-block h-2.5 w-2.5 rounded-sm bg-emerald-500" /> Đã giải quyết
                  </span>
                </div>
              </div>

              {!trends || trends.series.length === 0 ? (
                <p className="py-8 text-center text-sm text-slate-500">Chưa có dữ liệu xu hướng trong khoảng thời gian này.</p>
              ) : (
                <div className="overflow-x-auto">
                  <div className="flex h-44 min-w-[520px] items-end gap-1.5 border-b border-slate-200 pb-2 pt-4">
                    {trends.series.map((point) => {
                      const createdH = Math.round((point.created_count / maxTrendValue) * 100);
                      const resolvedH = Math.round((point.resolved_count / maxTrendValue) * 100);
                      return (
                        <div
                          key={point.bucket}
                          title={`${point.bucket}: Tạo ${point.created_count}, Giải quyết ${point.resolved_count}`}
                          className="group flex flex-1 flex-col items-center justify-end gap-1 h-full"
                        >
                          <div className="flex w-full max-w-[26px] items-end justify-center gap-0.5 h-32">
                            <div
                              style={{ height: `${Math.max(createdH, point.created_count > 0 ? 6 : 0)}%` }}
                              className="w-1/2 rounded-t bg-indigo-500 transition-all group-hover:bg-indigo-600"
                            />
                            <div
                              style={{ height: `${Math.max(resolvedH, point.resolved_count > 0 ? 6 : 0)}%` }}
                              className="w-1/2 rounded-t bg-emerald-500 transition-all group-hover:bg-emerald-600"
                            />
                          </div>
                          <span className="text-[10px] text-slate-400 truncate max-w-full">
                            {point.bucket.slice(5)}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>

            {/* Distributions */}
            {dist && (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                <DistributionCard title="Theo trạng thái" buckets={dist.by_status} />
                <DistributionCard title="Theo mức ưu tiên" buckets={dist.by_priority} />
                <DistributionCard title="Theo phân loại (AI/Manual)" buckets={dist.by_category} />
                <DistributionCard title="Theo cảm xúc (Sentiment)" buckets={dist.by_sentiment} />
              </div>
            )}

            {/* Agent Performance */}
            {agents && (
              <div className="rounded-lg border border-slate-200 bg-white">
                <div className="flex items-center justify-between border-b border-slate-200 px-4 py-3">
                  <div>
                    <h2 className="text-sm font-semibold text-slate-900">Hiệu suất nhân viên hỗ trợ</h2>
                    <p className="text-xs text-slate-500">
                      Phân tách rõ ticket được gán (assignee) và phản hồi public đầu tiên (first responder).
                    </p>
                  </div>
                  <Badge variant="neutral">
                    {agents.scope === "OWN" ? "Phạm vi cá nhân" : `Chưa gán trong kỳ: ${agents.unassigned_tickets_in_range}`}
                  </Badge>
                </div>

                {agents.agents.length === 0 ? (
                  <p className="p-6 text-center text-sm text-slate-500">Không có dữ liệu nhân viên trong workspace.</p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                        <tr>
                          <th className="px-4 py-2.5">Thành viên</th>
                          <th className="px-4 py-2.5">Vai trò</th>
                          <th className="px-4 py-2.5 text-right">Được gán</th>
                          <th className="px-4 py-2.5 text-right">Đã giải quyết</th>
                          <th className="px-4 py-2.5 text-right">TB Giải quyết</th>
                          <th className="px-4 py-2.5 text-right">Phản hồi đầu</th>
                          <th className="px-4 py-2.5 text-right">TB Phản hồi đầu</th>
                          <th className="px-4 py-2.5 text-right">Đang xử lý</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {agents.agents.map((a) => (
                          <tr key={a.user_id} className="hover:bg-slate-50">
                            <td className="px-4 py-2.5 font-medium text-slate-900">{a.full_name}</td>
                            <td className="px-4 py-2.5 text-xs text-slate-600">{a.role}</td>
                            <td className="px-4 py-2.5 text-right">{a.assigned_tickets}</td>
                            <td className="px-4 py-2.5 text-right">{a.resolved_assigned_tickets}</td>
                            <td className="px-4 py-2.5 text-right text-slate-600">
                              {formatMinutes(a.avg_resolution_minutes_assigned)}
                            </td>
                            <td className="px-4 py-2.5 text-right">{a.first_responded_tickets}</td>
                            <td className="px-4 py-2.5 text-right text-slate-600">
                              {formatMinutes(a.avg_first_response_minutes)}
                            </td>
                            <td className="px-4 py-2.5 text-right font-medium text-indigo-700">
                              {a.active_assigned_tickets}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}

            {/* Customer Insights (Manager/Admin/Owner only) */}
            {isManagerOrAbove && customers && (
              <div className="rounded-lg border border-slate-200 bg-white p-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Users className="h-4 w-4 text-indigo-600" />
                    <h2 className="text-sm font-semibold text-slate-900">Thông tin khách hàng &amp; Liên hệ lặp lại</h2>
                  </div>
                  <div className="flex gap-4 text-xs text-slate-600">
                    <span>
                      Khách hàng phát sinh ticket: <strong>{customers.total_active_customers}</strong>
                    </span>
                    <span>
                      Liên hệ ≥ 2 lần: <strong>{customers.repeat_customers}</strong>
                    </span>
                    <span>
                      Repeat Contact Rate: <strong>{customers.repeat_contact_rate}%</strong>
                    </span>
                  </div>
                </div>

                {customers.top_customers.length === 0 ? (
                  <p className="py-4 text-center text-sm text-slate-500">Chưa có ticket khách hàng trong kỳ.</p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-sm">
                      <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                        <tr>
                          <th className="px-3 py-2">Khách hàng</th>
                          <th className="px-3 py-2 text-right">Tổng ticket trong kỳ</th>
                          <th className="px-3 py-2 text-right">Ticket đang mở</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {customers.top_customers.map((c) => (
                          <tr key={c.customer_id}>
                            <td className="px-3 py-2 font-medium text-slate-800">{c.full_name}</td>
                            <td className="px-3 py-2 text-right">{c.ticket_count}</td>
                            <td className="px-3 py-2 text-right text-amber-700">{c.open_tickets_count}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            )}

            <AiPerformanceSection
              data={aiQuery.data}
              isLoading={aiQuery.isLoading}
              error={(aiQuery.error as Error) ?? null}
            />
          </>
        )
      )}
    </div>
  );
}

function KpiCard({
  title,
  value,
  subtitle,
  icon,
}: {
  title: string;
  value: string;
  subtitle: string;
  icon?: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <div className="flex items-center justify-between">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{title}</p>
        {icon}
      </div>
      <p className="mt-1.5 text-2xl font-semibold text-slate-900">{value}</p>
      <p className="mt-1 text-xs text-slate-500">{subtitle}</p>
    </div>
  );
}

function DistributionCard({ title, buckets }: { title: string; buckets: DistributionBucket[] }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <h3 className="mb-3 text-sm font-semibold text-slate-900">{title}</h3>
      {buckets.length === 0 ? (
        <p className="text-xs text-slate-400">Không có dữ liệu.</p>
      ) : (
        <div className="space-y-2.5">
          {buckets.map((b) => (
            <div key={b.label} className="space-y-1">
              <div className="flex justify-between text-xs">
                <span className="font-medium text-slate-700">{b.label}</span>
                <span className="text-slate-500">
                  {b.count} ({b.percentage}%)
                </span>
              </div>
              <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                <div className="h-full rounded-full bg-indigo-500" style={{ width: `${b.percentage}%` }} />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
