"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { GitBranch, Sparkles, UserCheck } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/Badge";
import { ApiError } from "@/services/apiClient";
import { routingService } from "@/services/routingService";
import type { RoutingSuggestion } from "@/types";

export function TicketRoutingPanel({
  workspaceId,
  ticketId,
  assignedUserId,
}: {
  workspaceId: string;
  ticketId: string;
  assignedUserId: string | null;
}) {
  const queryClient = useQueryClient();
  const [suggestion, setSuggestion] = useState<RoutingSuggestion | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const suggestMutation = useMutation({
    mutationFn: () => routingService.suggest(workspaceId, ticketId),
    onSuccess: (data) => {
      setErrorMsg(null);
      setSuccessMsg(null);
      setSuggestion(data);
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiError ? err.message : "Không thể lấy gợi ý phân công.");
    },
  });

  const assignMutation = useMutation({
    mutationFn: (agentId: string) =>
      routingService.assign(workspaceId, ticketId, { assigned_user_id: agentId }),
    onSuccess: () => {
      setErrorMsg(null);
      setSuccessMsg("Đã phân công ticket thành công và ghi nhận TicketEvent.");
      setSuggestion(null);
      queryClient.invalidateQueries({ queryKey: ["ticket", workspaceId, ticketId] });
      queryClient.invalidateQueries({ queryKey: ["tickets", workspaceId] });
      queryClient.invalidateQueries({ queryKey: ["routing-workload", workspaceId] });
    },
    onError: (err) => {
      setSuccessMsg(null);
      setErrorMsg(err instanceof ApiError ? err.message : "Không thể áp dụng phân công.");
    },
  });

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-3 text-sm">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5 font-semibold text-slate-900">
          <GitBranch className="h-4 w-4 text-indigo-600" />
          <span>Smart Routing</span>
        </div>
        <button
          type="button"
          disabled={suggestMutation.isPending}
          onClick={() => suggestMutation.mutate()}
          className="inline-flex items-center gap-1 rounded-md border border-indigo-200 bg-indigo-50 px-2.5 py-1 text-xs font-medium text-indigo-700 hover:bg-indigo-100 disabled:opacity-60"
        >
          <Sparkles className="h-3.5 w-3.5" />
          {suggestMutation.isPending ? "Đang tính..." : "Gợi ý phân công"}
        </button>
      </div>

      {assignedUserId && !suggestion && (
        <p className="text-xs text-slate-500">Ticket đã có nhân viên phụ trách.</p>
      )}

      {errorMsg && (
        <div className="rounded border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs text-rose-700">
          {errorMsg}
        </div>
      )}

      {successMsg && (
        <div className="rounded border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs text-emerald-700">
          {successMsg}
        </div>
      )}

      {suggestion && (
        <div className="space-y-2.5 rounded-md border border-slate-200 bg-slate-50 p-3 text-xs">
          <div className="flex items-center justify-between">
            <Badge
              variant={
                suggestion.recommendation_status === "RECOMMENDED"
                  ? "success"
                  : suggestion.recommendation_status === "ALREADY_ASSIGNED"
                    ? "info"
                    : "warning"
              }
            >
              {suggestion.recommendation_status}
            </Badge>
            {suggestion.routing_score !== null && (
              <span className="font-semibold text-slate-700">Score: {suggestion.routing_score}/100</span>
            )}
          </div>

          {suggestion.recommendation_status === "RECOMMENDED" && suggestion.recommended_agent_name && (
            <div className="space-y-1">
              <div className="font-semibold text-slate-900">
                Đề xuất: {suggestion.recommended_agent_name}
              </div>
              <div className="text-slate-600">
                Workload: {suggestion.current_workload}/{suggestion.max_workload} · Specialist:{" "}
                {suggestion.specialist_match ? "Có" : "Không"}
              </div>
            </div>
          )}

          <ul className="list-disc pl-4 space-y-0.5 text-slate-600">
            {suggestion.reasons.map((r, idx) => (
              <li key={idx}>{r}</li>
            ))}
          </ul>

          {suggestion.recommendation_status === "RECOMMENDED" && suggestion.recommended_agent_id && (
            <button
              type="button"
              disabled={assignMutation.isPending}
              onClick={() => assignMutation.mutate(suggestion.recommended_agent_id!)}
              className="mt-1 inline-flex w-full items-center justify-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              <UserCheck className="h-3.5 w-3.5" />
              {assignMutation.isPending ? "Đang phân công..." : "Apply Assignment"}
            </button>
          )}
        </div>
      )}
    </div>
  );
}
