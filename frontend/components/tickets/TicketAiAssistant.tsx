"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Edit3, RefreshCw, Sparkles, X } from "lucide-react";
import { useState } from "react";

import { knowledgeService } from "@/services/knowledgeService";
import type { AiSuggestion } from "@/types";

export function TicketAiAssistant({
  workspaceId,
  ticketId,
}: {
  workspaceId: string;
  ticketId: string;
}) {
  const queryClient = useQueryClient();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [draftText, setDraftText] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const suggestionsQuery = useQuery({
    queryKey: ["ticket-suggestions", workspaceId, ticketId],
    queryFn: () => knowledgeService.listTicketSuggestions(workspaceId, ticketId),
    enabled: Boolean(workspaceId && ticketId),
  });

  const suggestMutation = useMutation({
    mutationFn: () => knowledgeService.suggestReply(workspaceId, ticketId),
    onSuccess: () => {
      setErrorMsg(null);
      setEditingId(null);
      queryClient.invalidateQueries({ queryKey: ["ticket-suggestions", workspaceId, ticketId] });
    },
    onError: (err: Error) => setErrorMsg(err.message),
  });

  const reviewMutation = useMutation({
    mutationFn: (vars: {
      suggestionId: string;
      action: "ACCEPT" | "EDIT" | "REJECT";
      edited_content?: string;
    }) =>
      knowledgeService.reviewSuggestion(workspaceId, ticketId, vars.suggestionId, {
        action: vars.action,
        edited_content: vars.edited_content,
      }),
    onSuccess: () => {
      setErrorMsg(null);
      setEditingId(null);
      queryClient.invalidateQueries({ queryKey: ["ticket-suggestions", workspaceId, ticketId] });
      queryClient.invalidateQueries({ queryKey: ["ticket", workspaceId, ticketId] });
    },
    onError: (err: Error) => setErrorMsg(err.message),
  });

  const latest: AiSuggestion | undefined = suggestionsQuery.data?.[0];

  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-slate-900 flex items-center gap-1.5">
          <Sparkles className="h-4 w-4 text-indigo-600" />
          AI Support Assistant (RAG)
        </h2>
        <button
          type="button"
          onClick={() => suggestMutation.mutate()}
          disabled={suggestMutation.isPending}
          className="inline-flex items-center gap-1 rounded bg-indigo-600 px-2.5 py-1 font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
        >
          <RefreshCw className={`h-3 w-3 ${suggestMutation.isPending ? "animate-spin" : ""}`} />
          {suggestMutation.isPending ? "Đang tạo..." : latest ? "Tạo lại" : "Đề xuất trả lời"}
        </button>
      </div>

      {errorMsg && (
        <div className="rounded bg-rose-50 p-2 text-rose-700">{errorMsg}</div>
      )}

      {suggestionsQuery.isLoading ? (
        <p className="text-slate-500">Đang tải đề xuất...</p>
      ) : !latest ? (
        <p className="text-slate-500">
          Nhấn &quot;Đề xuất trả lời&quot; để truy xuất chính sách cửa hàng và tạo bản nháp cho nhân viên duyệt.
        </p>
      ) : (
        <div className="space-y-3">
          <div className="flex items-center justify-between text-[11px] text-slate-500">
            <span>Trạng thái: <strong className="text-slate-800">{latest.status}</strong></span>
            <span>{latest.generation_model || latest.embedding_model}</span>
          </div>

          {latest.status === "NO_RELEVANT_CONTEXT" ? (
            <div className="rounded border border-amber-200 bg-amber-50 p-2.5 text-amber-800">
              {latest.suggestion_content}
            </div>
          ) : editingId === latest.id ? (
            <div className="space-y-2">
              <textarea
                rows={5}
                value={draftText}
                onChange={(e) => setDraftText(e.target.value)}
                className="w-full rounded border border-slate-300 p-2 text-xs text-slate-800"
              />
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() =>
                    reviewMutation.mutate({
                      suggestionId: latest.id,
                      action: "EDIT",
                      edited_content: draftText,
                    })
                  }
                  disabled={reviewMutation.isPending || !draftText.trim()}
                  className="rounded bg-indigo-600 px-2.5 py-1 font-medium text-white hover:bg-indigo-700"
                >
                  Lưu chỉnh sửa
                </button>
                <button
                  type="button"
                  onClick={() => setEditingId(null)}
                  className="rounded border border-slate-300 px-2.5 py-1 text-slate-700"
                >
                  Hủy
                </button>
              </div>
            </div>
          ) : (
            <div className="rounded border border-slate-200 bg-slate-50 p-2.5 text-slate-800 whitespace-pre-line">
              {latest.final_content || latest.suggestion_content}
            </div>
          )}

          {latest.status !== "NO_RELEVANT_CONTEXT" && editingId !== latest.id && (
            <div className="flex flex-wrap gap-1.5">
              <button
                type="button"
                onClick={() => reviewMutation.mutate({ suggestionId: latest.id, action: "ACCEPT" })}
                disabled={reviewMutation.isPending}
                className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2 py-1 text-[11px] font-medium text-white hover:bg-emerald-700"
              >
                <Check className="h-3 w-3" /> Chấp nhận
              </button>
              <button
                type="button"
                onClick={() => {
                  setEditingId(latest.id);
                  setDraftText(latest.final_content || latest.suggestion_content);
                }}
                className="inline-flex items-center gap-1 rounded border border-slate-300 bg-white px-2 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
              >
                <Edit3 className="h-3 w-3" /> Chỉnh sửa
              </button>
              <button
                type="button"
                onClick={() => reviewMutation.mutate({ suggestionId: latest.id, action: "REJECT" })}
                disabled={reviewMutation.isPending}
                className="inline-flex items-center gap-1 rounded border border-rose-200 bg-rose-50 px-2 py-1 text-[11px] font-medium text-rose-700 hover:bg-rose-100"
              >
                <X className="h-3 w-3" /> Từ chối
              </button>
            </div>
          )}

          {/* Verified Citations */}
          {latest.citations.length > 0 && (
            <div className="space-y-1.5 pt-2 border-t border-slate-100">
              <p className="font-semibold text-slate-700">Nguồn trích dẫn ({latest.citations.length}):</p>
              {latest.citations.map((c) => (
                <div key={c.chunk_id} className="rounded bg-slate-50 p-2 text-[11px] text-slate-600">
                  <div className="font-medium text-slate-800">
                    {c.filename} {c.heading ? `· ${c.heading}` : ""}
                    {c.page_number ? ` (Trang ${c.page_number})` : ""} — {(c.similarity_score * 100).toFixed(1)}%
                  </div>
                  <p className="mt-0.5 line-clamp-2">{c.excerpt}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
