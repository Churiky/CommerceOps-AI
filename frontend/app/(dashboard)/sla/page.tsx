"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Clock, RefreshCw, ShieldAlert } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { Badge, statusVariant } from "@/components/ui/Badge";
import { ApiError } from "@/services/apiClient";
import { slaService } from "@/services/slaService";
import { workspaceService } from "@/services/workspaceService";
import type { SlaStatus, SlaTargetsMap, TicketPriority } from "@/types";

const PRIORITIES: TicketPriority[] = ["URGENT", "HIGH", "MEDIUM", "LOW"];
const SLA_STATUSES: SlaStatus[] = ["ON_TRACK", "AT_RISK", "BREACHED", "COMPLETED", "NOT_APPLICABLE"];

function slaVariant(status: SlaStatus): "success" | "warning" | "danger" | "neutral" | "info" {
  switch (status) {
    case "COMPLETED":
      return "success";
    case "ON_TRACK":
      return "info";
    case "AT_RISK":
      return "warning";
    case "BREACHED":
      return "danger";
    default:
      return "neutral";
  }
}

function formatRemaining(seconds: number | null): string {
  if (seconds === null) return "—";
  const abs = Math.abs(seconds);
  const hours = Math.floor(abs / 3600);
  const mins = Math.floor((abs % 3600) / 60);
  const label = hours > 0 ? `${hours}g ${mins}p` : `${mins}p`;
  return seconds < 0 ? `Quá hạn ${label}` : `Còn ${label}`;
}

export default function SlaMonitoringPage() {
  const { activeWorkspace } = useAuth();
  const queryClient = useQueryClient();
  const wsId = activeWorkspace?.id || "";
  const role = activeWorkspace?.role;
  const canViewOrgSla = role === "OWNER" || role === "ADMIN" || role === "MANAGER";
  const canEditConfig = role === "OWNER" || role === "ADMIN";

  const [priorityFilter, setPriorityFilter] = useState<TicketPriority | "">("");
  const [assigneeFilter, setAssigneeFilter] = useState("");
  const [frStatusFilter, setFrStatusFilter] = useState<SlaStatus | "">("");
  const [resStatusFilter, setResStatusFilter] = useState<SlaStatus | "">("");
  const [page, setPage] = useState(1);

  const [draftEnabled, setDraftEnabled] = useState(false);
  const [draftTargets, setDraftTargets] = useState<SlaTargetsMap | null>(null);
  const [initBacklog, setInitBacklog] = useState(true);
  const [confirmEnableOpen, setConfirmEnableOpen] = useState(false);
  const [configError, setConfigError] = useState<string | null>(null);
  const [configNotice, setConfigNotice] = useState<string | null>(null);

  const configQuery = useQuery({
    queryKey: ["sla-config", wsId],
    queryFn: () => slaService.getConfig(wsId),
    enabled: Boolean(wsId && canViewOrgSla),
  });

  useEffect(() => {
    if (configQuery.data) {
      setDraftEnabled(configQuery.data.enabled);
      setDraftTargets(configQuery.data.targets);
    }
  }, [configQuery.data]);

  const overviewQuery = useQuery({
    queryKey: ["sla-overview", wsId],
    queryFn: () => slaService.getOverview(wsId),
    enabled: Boolean(wsId && canViewOrgSla),
    refetchInterval: 60_000,
  });

  const membersQuery = useQuery({
    queryKey: ["workspace-members", wsId],
    queryFn: () => workspaceService.members(wsId),
    enabled: Boolean(wsId && canViewOrgSla),
  });

  const ticketsQuery = useQuery({
    queryKey: ["sla-tickets", wsId, priorityFilter, assigneeFilter, frStatusFilter, resStatusFilter, page],
    queryFn: () =>
      slaService.listTickets(wsId, {
        priority: priorityFilter,
        assignee_id: assigneeFilter || undefined,
        first_response_status: frStatusFilter,
        resolution_status: resStatusFilter,
        page,
        page_size: 20,
      }),
    enabled: Boolean(wsId),
    refetchInterval: 60_000,
  });

  const saveConfigMutation = useMutation({
    mutationFn: () =>
      slaService.updateConfig(wsId, {
        enabled: draftEnabled,
        targets: draftTargets!,
        initialize_active_backlog: initBacklog,
      }),
    onSuccess: () => {
      setConfigError(null);
      setConfigNotice("Đã lưu cấu hình SLA.");
      setConfirmEnableOpen(false);
      queryClient.invalidateQueries({ queryKey: ["sla-config", wsId] });
      queryClient.invalidateQueries({ queryKey: ["sla-overview", wsId] });
      queryClient.invalidateQueries({ queryKey: ["sla-tickets", wsId] });
    },
    onError: (err) => {
      setConfigNotice(null);
      setConfigError(err instanceof ApiError ? err.message : "Không thể lưu cấu hình SLA.");
    },
  });

  if (!activeWorkspace) {
    return (
      <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
        Vui lòng chọn workspace để xem SLA Monitoring.
      </div>
    );
  }

  function handleSaveConfigClick() {
    if (!draftTargets) return;
    setConfigError(null);
    setConfigNotice(null);
    const turningOn = !configQuery.data?.enabled && draftEnabled;
    if (turningOn && (configQuery.data?.active_backlog_without_sla ?? 0) > 0 && initBacklog) {
      setConfirmEnableOpen(true);
      return;
    }
    saveConfigMutation.mutate();
  }

  const overview = overviewQuery.data;
  const cfg = configQuery.data;
  const ticketsData = ticketsQuery.data;
  const totalPages = Math.max(1, Math.ceil((ticketsData?.total ?? 0) / 20));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">SLA Monitoring &amp; Breach Detection</h1>
          <p className="text-sm text-slate-500">
            Theo dõi First Response &amp; Resolution SLA (24/7 elapsed time, múi giờ UTC, tự làm mới mỗi 60 giây).
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            if (canViewOrgSla) {
              overviewQuery.refetch();
              configQuery.refetch();
            }
            ticketsQuery.refetch();
          }}
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Làm mới
        </button>
      </div>

      {/* Disabled SLA banner */}
      {canViewOrgSla && cfg && !cfg.enabled && (
        <div className="flex items-start gap-2.5 rounded-lg border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <div>
            <p className="font-medium">SLA Monitoring đang tắt cho workspace này.</p>
            <p className="text-xs text-amber-800">
              {canEditConfig
                ? "Hãy kiểm tra mục tiêu từng priority bên dưới và bật SLA để bắt đầu theo dõi."
                : "Liên hệ Owner hoặc Admin để bật cấu hình SLA."}
            </p>
          </div>
        </div>
      )}

      {/* Overview KPIs (Owner / Admin / Manager) */}
      {canViewOrgSla && (
        <>
          {overviewQuery.isError && (
            <div className="rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
              {(overviewQuery.error as Error).message}
            </div>
          )}
          {overviewQuery.isLoading ? (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <div key={i} className="h-24 animate-pulse rounded-lg border border-slate-200 bg-white" />
              ))}
            </div>
          ) : (
            overview && (
              <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
                <SlaKpiCard
                  label="First Response Compliance"
                  value={overview.first_response_compliance_rate !== null ? `${overview.first_response_compliance_rate}%` : "—"}
                  sub={`${overview.first_response_completed_count} đã phản hồi`}
                  icon={<CheckCircle2 className="h-4 w-4 text-emerald-600" />}
                />
                <SlaKpiCard
                  label="Resolution Compliance"
                  value={overview.resolution_compliance_rate !== null ? `${overview.resolution_compliance_rate}%` : "—"}
                  sub={`${overview.resolution_completed_count} đã giải quyết`}
                  icon={<CheckCircle2 className="h-4 w-4 text-indigo-600" />}
                />
                <SlaKpiCard
                  label="FR At Risk"
                  value={String(overview.first_response_at_risk)}
                  sub="Còn ≤ 20% target"
                  icon={<Clock className="h-4 w-4 text-amber-600" />}
                />
                <SlaKpiCard
                  label="FR Breached"
                  value={String(overview.first_response_breached)}
                  sub="Quá hạn phản hồi"
                  icon={<ShieldAlert className="h-4 w-4 text-rose-600" />}
                />
                <SlaKpiCard
                  label="Resolution At Risk"
                  value={String(overview.resolution_at_risk)}
                  sub="Còn ≤ 20% target"
                  icon={<Clock className="h-4 w-4 text-amber-600" />}
                />
                <SlaKpiCard
                  label="Resolution Breached"
                  value={String(overview.resolution_breached)}
                  sub="Quá hạn giải quyết"
                  icon={<ShieldAlert className="h-4 w-4 text-rose-600" />}
                />
              </div>
            )
          )}
        </>
      )}

      {/* Ticket SLA Table */}
      <div className="rounded-lg border border-slate-200 bg-white">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 p-4">
          <h2 className="text-sm font-semibold text-slate-900">
            {canViewOrgSla ? "Danh sách SLA theo Ticket" : "SLA các Ticket được gán cho bạn"}
          </h2>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select
              aria-label="Lọc priority"
              value={priorityFilter}
              onChange={(e) => {
                setPriorityFilter(e.target.value as TicketPriority | "");
                setPage(1);
              }}
              className="rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-slate-700"
            >
              <option value="">Tất cả Priority</option>
              {PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>

            {canViewOrgSla && membersQuery.data && (
              <select
                aria-label="Lọc assignee"
                value={assigneeFilter}
                onChange={(e) => {
                  setAssigneeFilter(e.target.value);
                  setPage(1);
                }}
                className="rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-slate-700"
              >
                <option value="">Tất cả Assignee</option>
                {membersQuery.data.map((m) => (
                  <option key={m.user_id} value={m.user_id}>
                    {m.full_name}
                  </option>
                ))}
              </select>
            )}

            <select
              aria-label="Lọc First Response SLA"
              value={frStatusFilter}
              onChange={(e) => {
                setFrStatusFilter(e.target.value as SlaStatus | "");
                setPage(1);
              }}
              className="rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-slate-700"
            >
              <option value="">FR SLA: Tất cả</option>
              {SLA_STATUSES.map((s) => (
                <option key={s} value={s}>
                  FR: {s}
                </option>
              ))}
            </select>

            <select
              aria-label="Lọc Resolution SLA"
              value={resStatusFilter}
              onChange={(e) => {
                setResStatusFilter(e.target.value as SlaStatus | "");
                setPage(1);
              }}
              className="rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-slate-700"
            >
              <option value="">Resolution SLA: Tất cả</option>
              {SLA_STATUSES.map((s) => (
                <option key={s} value={s}>
                  Res: {s}
                </option>
              ))}
            </select>
          </div>
        </div>

        {ticketsQuery.isError ? (
          <div className="p-4 text-sm text-rose-700">{(ticketsQuery.error as Error).message}</div>
        ) : ticketsQuery.isLoading ? (
          <div className="p-6 space-y-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-10 animate-pulse rounded bg-slate-100" />
            ))}
          </div>
        ) : !ticketsData || ticketsData.items.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">Không có ticket nào khớp bộ lọc SLA.</div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-4 py-2.5">Ticket</th>
                    <th className="px-4 py-2.5">Priority</th>
                    <th className="px-4 py-2.5">Assignee</th>
                    <th className="px-4 py-2.5">First Response SLA</th>
                    <th className="px-4 py-2.5">FR Thời hạn</th>
                    <th className="px-4 py-2.5">Resolution SLA</th>
                    <th className="px-4 py-2.5">Res Thời hạn</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {ticketsData.items.map((item) => (
                    <tr key={item.ticket_id} className="hover:bg-slate-50">
                      <td className="px-4 py-2.5">
                        <Link
                          href={`/tickets/${item.ticket_id}`}
                          className="font-medium text-indigo-600 hover:underline"
                        >
                          {item.subject}
                        </Link>
                        <div className="text-xs text-slate-500">{item.customer_name || "—"}</div>
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge variant={statusVariant(item.priority)}>{item.priority}</Badge>
                      </td>
                      <td className="px-4 py-2.5 text-slate-700">{item.assignee_name || "Chưa gán"}</td>
                      <td className="px-4 py-2.5">
                        <Badge variant={slaVariant(item.first_response_status)}>
                          {item.first_response_status}
                        </Badge>
                      </td>
                      <td className="px-4 py-2.5 text-xs text-slate-600">
                        {item.first_response_due_at
                          ? item.first_response_remaining_seconds !== null
                            ? formatRemaining(item.first_response_remaining_seconds)
                            : "Đã phản hồi"
                          : "—"}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge variant={slaVariant(item.resolution_status)}>{item.resolution_status}</Badge>
                      </td>
                      <td className="px-4 py-2.5 text-xs text-slate-600">
                        {item.resolution_due_at
                          ? item.resolution_remaining_seconds !== null
                            ? formatRemaining(item.resolution_remaining_seconds)
                            : "Đã giải quyết"
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {totalPages > 1 && (
              <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3 text-xs text-slate-600">
                <span>
                  Trang {page} / {totalPages} (Tổng {ticketsData.total})
                </span>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={page <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    className="rounded border border-slate-200 px-2.5 py-1 disabled:opacity-50"
                  >
                    Trước
                  </button>
                  <button
                    type="button"
                    disabled={page >= totalPages}
                    onClick={() => setPage((p) => p + 1)}
                    className="rounded border border-slate-200 px-2.5 py-1 disabled:opacity-50"
                  >
                    Sau
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* SLA Configuration (Owner / Admin edit, Manager read-only) */}
      {canViewOrgSla && draftTargets && (
        <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Cấu hình SLA theo Priority (phút)</h2>
              <p className="text-xs text-slate-500">
                Thay đổi cấu hình chỉ áp dụng cho ticket mới (ticket cũ giữ nguyên snapshot deadline).
              </p>
            </div>
            <label className="flex items-center gap-2 text-sm font-medium text-slate-700">
              <input
                type="checkbox"
                checked={draftEnabled}
                disabled={!canEditConfig}
                onChange={(e) => setDraftEnabled(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-indigo-600"
              />
              Bật SLA Monitoring
            </label>
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {PRIORITIES.map((prio) => (
              <div key={prio} className="rounded-md border border-slate-200 p-3 space-y-2">
                <div className="text-xs font-semibold text-slate-800">{prio}</div>
                <label className="block text-xs text-slate-600">
                  First Response (phút)
                  <input
                    type="number"
                    min={1}
                    max={43200}
                    disabled={!canEditConfig}
                    value={draftTargets[prio].first_response_minutes}
                    onChange={(e) =>
                      setDraftTargets({
                        ...draftTargets,
                        [prio]: { ...draftTargets[prio], first_response_minutes: Number(e.target.value) || 1 },
                      })
                    }
                    className="mt-1 w-full rounded border border-slate-200 px-2 py-1 text-sm text-slate-900 disabled:bg-slate-50"
                  />
                </label>
                <label className="block text-xs text-slate-600">
                  Resolution (phút)
                  <input
                    type="number"
                    min={1}
                    max={129600}
                    disabled={!canEditConfig}
                    value={draftTargets[prio].resolution_minutes}
                    onChange={(e) =>
                      setDraftTargets({
                        ...draftTargets,
                        [prio]: { ...draftTargets[prio], resolution_minutes: Number(e.target.value) || 1 },
                      })
                    }
                    className="mt-1 w-full rounded border border-slate-200 px-2 py-1 text-sm text-slate-900 disabled:bg-slate-50"
                  />
                </label>
              </div>
            ))}
          </div>

          {canEditConfig && (
            <div className="space-y-3">
              {!cfg?.enabled && draftEnabled && (cfg?.active_backlog_without_sla ?? 0) > 0 && (
                <label className="flex items-center gap-2 text-xs text-amber-800">
                  <input
                    type="checkbox"
                    checked={initBacklog}
                    onChange={(e) => setInitBacklog(e.target.checked)}
                    className="h-3.5 w-3.5"
                  />
                  Khởi tạo SLA cho {cfg?.active_backlog_without_sla} ticket đang mở chưa có SLA (tính từ created_at; một số ticket cũ có thể quá hạn ngay).
                </label>
              )}

              {configError && (
                <div className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                  {configError}
                </div>
              )}
              {configNotice && (
                <div className="rounded border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-700">
                  {configNotice}
                </div>
              )}

              {confirmEnableOpen ? (
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
                  <span>
                    Xác nhận bật SLA và áp dụng cho {cfg?.active_backlog_without_sla} ticket active? Các ticket tạo lâu có thể chuyển sang BREACHED ngay lập tức.
                  </span>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => setConfirmEnableOpen(false)}
                      className="rounded border border-slate-300 bg-white px-2.5 py-1 text-slate-700"
                    >
                      Hủy
                    </button>
                    <button
                      type="button"
                      disabled={saveConfigMutation.isPending}
                      onClick={() => saveConfigMutation.mutate()}
                      className="rounded bg-indigo-600 px-3 py-1 font-medium text-white hover:bg-indigo-700"
                    >
                      Xác nhận bật SLA
                    </button>
                  </div>
                </div>
              ) : (
                <button
                  type="button"
                  disabled={saveConfigMutation.isPending}
                  onClick={handleSaveConfigClick}
                  className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
                >
                  {saveConfigMutation.isPending ? "Đang lưu..." : "Lưu cấu hình SLA"}
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function SlaKpiCard({
  label,
  value,
  sub,
  icon,
}: {
  label: string;
  value: string;
  sub: string;
  icon: React.ReactNode;
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-medium uppercase tracking-wider text-slate-500">{label}</span>
        {icon}
      </div>
      <p className="mt-1.5 text-xl font-semibold text-slate-900">{value}</p>
      <p className="mt-0.5 text-xs text-slate-500">{sub}</p>
    </div>
  );
}
