"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowUpDown, GitBranch, RefreshCw, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { Badge } from "@/components/ui/Badge";
import { ApiError } from "@/services/apiClient";
import { routingService } from "@/services/routingService";
import { workspaceService } from "@/services/workspaceService";
import type { PriorityWeights, TicketPriority } from "@/types";

const PRIORITIES: TicketPriority[] = ["URGENT", "HIGH", "MEDIUM", "LOW"];
const CATEGORIES = [
  "ORDER_STATUS",
  "PRODUCT_INQUIRY",
  "PAYMENT",
  "CANCELLATION",
  "RETURN_REFUND",
  "SHIPPING",
  "PRODUCT_DEFECT",
  "COMPLAINT",
  "OTHER",
];

export default function RoutingManagementPage() {
  const { activeWorkspace } = useAuth();
  const queryClient = useQueryClient();
  const wsId = activeWorkspace?.id || "";
  const role = activeWorkspace?.role;
  const canViewConfig = role === "OWNER" || role === "ADMIN" || role === "MANAGER";
  const canEditConfig = role === "OWNER" || role === "ADMIN";

  const [sortAsc, setSortAsc] = useState(false);
  const [draftAutoAssign, setDraftAutoAssign] = useState(false);
  const [draftMaxWorkload, setDraftMaxWorkload] = useState(20);
  const [draftWeights, setDraftWeights] = useState<PriorityWeights | null>(null);
  const [draftSpecialists, setDraftSpecialists] = useState<Record<string, string[]>>({});
  const [confirmAutoOpen, setConfirmAutoOpen] = useState(false);
  const [configError, setConfigError] = useState<string | null>(null);
  const [configNotice, setConfigNotice] = useState<string | null>(null);

  const workloadQuery = useQuery({
    queryKey: ["routing-workload", wsId],
    queryFn: () => routingService.getWorkload(wsId),
    enabled: Boolean(wsId),
  });

  const configQuery = useQuery({
    queryKey: ["routing-config", wsId],
    queryFn: () => routingService.getConfig(wsId),
    enabled: Boolean(wsId && canViewConfig),
  });

  const membersQuery = useQuery({
    queryKey: ["workspace-members", wsId],
    queryFn: () => workspaceService.members(wsId),
    enabled: Boolean(wsId && canViewConfig),
  });

  useEffect(() => {
    if (configQuery.data) {
      setDraftAutoAssign(configQuery.data.auto_assign_enabled);
      setDraftMaxWorkload(configQuery.data.max_active_workload);
      setDraftWeights(configQuery.data.priority_weights);
      setDraftSpecialists(configQuery.data.category_specialist_map || {});
    }
  }, [configQuery.data]);

  const saveMutation = useMutation({
    mutationFn: () =>
      routingService.updateConfig(wsId, {
        auto_assign_enabled: draftAutoAssign,
        max_active_workload: draftMaxWorkload,
        priority_weights: draftWeights!,
        category_specialist_map: draftSpecialists,
      }),
    onSuccess: () => {
      setConfigError(null);
      setConfigNotice("Đã lưu cấu hình Smart Routing.");
      setConfirmAutoOpen(false);
      queryClient.invalidateQueries({ queryKey: ["routing-config", wsId] });
      queryClient.invalidateQueries({ queryKey: ["routing-workload", wsId] });
    },
    onError: (err) => {
      setConfigNotice(null);
      setConfigError(err instanceof ApiError ? err.message : "Không thể lưu cấu hình routing.");
    },
  });

  if (!activeWorkspace) {
    return (
      <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
        Vui lòng chọn workspace để xem Smart Routing.
      </div>
    );
  }

  const agents = [...(workloadQuery.data?.agents || [])].sort((a, b) =>
    sortAsc ? a.weighted_workload - b.weighted_workload : b.weighted_workload - a.weighted_workload,
  );
  const agentMembers = (membersQuery.data || []).filter((m) => m.role === "AGENT");

  function toggleSpecialist(category: string, userId: string) {
    const current = draftSpecialists[category] || [];
    const next = current.includes(userId)
      ? current.filter((id) => id !== userId)
      : [...current, userId];
    setDraftSpecialists({ ...draftSpecialists, [category]: next });
  }

  function handleSaveClick() {
    if (!draftWeights) return;
    setConfigError(null);
    setConfigNotice(null);
    const turningOnAuto = !configQuery.data?.auto_assign_enabled && draftAutoAssign;
    if (turningOnAuto) {
      setConfirmAutoOpen(true);
      return;
    }
    saveMutation.mutate();
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Smart Ticket Routing &amp; Workload</h1>
          <p className="text-sm text-slate-500">
            Phân bổ ticket theo trọng số priority, chuyên môn category và ngưỡng workload thực tế.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            workloadQuery.refetch();
            if (canViewConfig) configQuery.refetch();
          }}
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className="h-3.5 w-3.5" /> Làm mới
        </button>
      </div>

      {/* Workload Dashboard */}
      <div className="rounded-lg border border-slate-200 bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-4 py-3">
          <div className="flex items-center gap-2">
            <GitBranch className="h-4 w-4 text-indigo-600" />
            <h2 className="text-sm font-semibold text-slate-900">
              {workloadQuery.data?.scope === "OWN"
                ? "Workload hiện tại của bạn"
                : "Phân bổ Workload của các AGENT"}
            </h2>
          </div>
          <button
            type="button"
            onClick={() => setSortAsc((v) => !v)}
            className="inline-flex items-center gap-1 rounded border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 hover:bg-slate-50"
          >
            <ArrowUpDown className="h-3.5 w-3.5" />
            Workload: {sortAsc ? "Thấp → Cao" : "Cao → Thấp"}
          </button>
        </div>

        {workloadQuery.isError ? (
          <div className="p-4 text-sm text-rose-700">{(workloadQuery.error as Error).message}</div>
        ) : workloadQuery.isLoading ? (
          <div className="p-4 space-y-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-10 animate-pulse rounded bg-slate-100" />
            ))}
          </div>
        ) : agents.length === 0 ? (
          <div className="p-6 text-center text-sm text-slate-500">
            Chưa có thành viên vai trò AGENT trong workspace này.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2.5">Agent</th>
                  <th className="px-4 py-2.5 text-right">Active Tickets</th>
                  <th className="px-4 py-2.5 text-right">Weighted Workload</th>
                  <th className="px-4 py-2.5">Capacity</th>
                  <th className="px-4 py-2.5">Trạng thái nhận ticket</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {agents.map((a) => (
                  <tr key={a.user_id} className="hover:bg-slate-50">
                    <td className="px-4 py-2.5 font-medium text-slate-900">{a.full_name}</td>
                    <td className="px-4 py-2.5 text-right">{a.assigned_active_tickets}</td>
                    <td className="px-4 py-2.5 text-right font-medium">
                      {a.weighted_workload} / {a.max_workload}
                    </td>
                    <td className="px-4 py-2.5 w-48">
                      <div className="flex items-center gap-2">
                        <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                          <div
                            className={`h-full rounded-full ${
                              a.workload_percentage >= 100
                                ? "bg-rose-500"
                                : a.workload_percentage >= 75
                                  ? "bg-amber-500"
                                  : "bg-indigo-500"
                            }`}
                            style={{ width: `${a.workload_percentage}%` }}
                          />
                        </div>
                        <span className="text-xs text-slate-500">{a.workload_percentage}%</span>
                      </div>
                    </td>
                    <td className="px-4 py-2.5">
                      <Badge variant={a.eligible ? "success" : "danger"}>
                        {a.eligible ? `Sẵn sàng (còn ${a.remaining_capacity})` : "Đạt ngưỡng tối đa"}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Routing Configuration (Owner / Admin edit, Manager read-only) */}
      {canViewConfig && draftWeights && (
        <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-indigo-600" />
              <div>
                <h2 className="text-sm font-semibold text-slate-900">Cấu hình Smart Routing</h2>
                <p className="text-xs text-slate-500">
                  Mặc định Suggest mode. Auto-assign chỉ áp dụng cho ticket mới chưa có người phụ trách.
                </p>
              </div>
            </div>
            <label className="flex items-center gap-2 text-sm font-medium text-slate-700">
              <input
                type="checkbox"
                checked={draftAutoAssign}
                disabled={!canEditConfig}
                onChange={(e) => setDraftAutoAssign(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-indigo-600"
              />
              Bật Auto-assign cho ticket mới
            </label>
          </div>

          <div className="grid gap-4 sm:grid-cols-5">
            <label className="block text-xs font-medium text-slate-700">
              Max Active Workload
              <input
                type="number"
                min={1}
                max={500}
                disabled={!canEditConfig}
                value={draftMaxWorkload}
                onChange={(e) => setDraftMaxWorkload(Number(e.target.value) || 1)}
                className="mt-1 w-full rounded border border-slate-200 px-2.5 py-1.5 text-sm text-slate-900 disabled:bg-slate-50"
              />
            </label>
            {PRIORITIES.map((p) => (
              <label key={p} className="block text-xs font-medium text-slate-700">
                Trọng số {p}
                <input
                  type="number"
                  min={1}
                  max={100}
                  disabled={!canEditConfig}
                  value={draftWeights[p]}
                  onChange={(e) =>
                    setDraftWeights({ ...draftWeights, [p]: Number(e.target.value) || 1 })
                  }
                  className="mt-1 w-full rounded border border-slate-200 px-2.5 py-1.5 text-sm text-slate-900 disabled:bg-slate-50"
                />
              </label>
            ))}
          </div>

          <div className="space-y-2">
            <p className="text-xs font-semibold text-slate-700">Category Specialists (chỉ chọn thành viên AGENT)</p>
            {agentMembers.length === 0 ? (
              <p className="text-xs text-slate-500">Không có thành viên AGENT nào để gán specialist.</p>
            ) : (
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {CATEGORIES.map((cat) => {
                  const selected = draftSpecialists[cat] || [];
                  return (
                    <div key={cat} className="rounded border border-slate-200 p-2.5 text-xs space-y-1.5">
                      <div className="font-semibold text-slate-800">{cat}</div>
                      <div className="flex flex-wrap gap-2">
                        {agentMembers.map((m) => (
                          <label key={m.user_id} className="inline-flex items-center gap-1 text-slate-600">
                            <input
                              type="checkbox"
                              disabled={!canEditConfig}
                              checked={selected.includes(m.user_id)}
                              onChange={() => toggleSpecialist(cat, m.user_id)}
                            />
                            {m.full_name}
                          </label>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {canEditConfig && (
            <div className="space-y-2">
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

              {confirmAutoOpen ? (
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
                  <span>
                    Xác nhận bật Auto-assign? Hệ thống sẽ tự động phân công ticket mới chưa có assignee dựa trên rule hiện hành (không thay đổi ticket cũ).
                  </span>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => setConfirmAutoOpen(false)}
                      className="rounded border border-slate-300 bg-white px-2.5 py-1 text-slate-700"
                    >
                      Hủy
                    </button>
                    <button
                      type="button"
                      disabled={saveMutation.isPending}
                      onClick={() => saveMutation.mutate()}
                      className="rounded bg-indigo-600 px-3 py-1 font-medium text-white"
                    >
                      Xác nhận bật Auto-assign
                    </button>
                  </div>
                </div>
              ) : (
                <button
                  type="button"
                  disabled={saveMutation.isPending}
                  onClick={handleSaveClick}
                  className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
                >
                  {saveMutation.isPending ? "Đang lưu..." : "Lưu cấu hình Routing"}
                </button>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
