"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState, type FormEvent } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { TicketAiAssistant } from "@/components/tickets/TicketAiAssistant";
import { TicketRoutingPanel } from "@/components/tickets/TicketRoutingPanel";
import { Badge, statusVariant } from "@/components/ui/Badge";
import { ApiError } from "@/services/apiClient";
import { ticketService } from "@/services/ticketService";
import { workspaceService } from "@/services/workspaceService";
import type { TicketPriority, TicketStatus } from "@/types";

const TICKET_STATUSES: TicketStatus[] = ["OPEN", "IN_PROGRESS", "PENDING", "RESOLVED", "CLOSED"];
const TICKET_PRIORITIES: TicketPriority[] = ["LOW", "MEDIUM", "HIGH", "URGENT"];
const TICKET_CATEGORIES = [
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
const SENTIMENT_LABELS = ["POSITIVE", "NEUTRAL", "NEGATIVE"] as const;

export default function TicketDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { activeWorkspace } = useAuth();
  const queryClient = useQueryClient();
  const [content, setContent] = useState("");
  const [isInternal, setIsInternal] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const canAssign = activeWorkspace?.role !== "AGENT";

  const { data: ticket, isLoading } = useQuery({
    queryKey: ["ticket", activeWorkspace?.id, id],
    queryFn: () => ticketService.get(activeWorkspace!.id, id),
    enabled: Boolean(activeWorkspace?.id && id),
  });

  const { data: members } = useQuery({
    queryKey: ["workspace-members", activeWorkspace?.id],
    queryFn: () => workspaceService.members(activeWorkspace!.id),
    enabled: Boolean(activeWorkspace?.id && canAssign),
  });

  const { data: predictions } = useQuery({
    queryKey: ["ticket-predictions", activeWorkspace?.id, id],
    queryFn: () => ticketService.predictions(activeWorkspace!.id, id),
    enabled: Boolean(activeWorkspace?.id && id),
  });

  const refreshTicket = () => {
    queryClient.invalidateQueries({ queryKey: ["ticket", activeWorkspace?.id, id] });
    queryClient.invalidateQueries({ queryKey: ["ticket-predictions", activeWorkspace?.id, id] });
  };

  const classifyMutation = useMutation({
    mutationFn: () => ticketService.classify(activeWorkspace!.id, id),
    onSuccess: refreshTicket,
    onError: (err) => setActionError(err instanceof ApiError ? err.message : "AI Classification chưa sẵn sàng"),
  });

  const sentimentMutation = useMutation({
    mutationFn: () => ticketService.analyzeSentiment(activeWorkspace!.id, id),
    onSuccess: refreshTicket,
    onError: (err) => setActionError(err instanceof ApiError ? err.message : "Sentiment Analysis chưa sẵn sàng"),
  });

  const reviewMutation = useMutation({
    mutationFn: (payload: { category?: string; sentiment?: "POSITIVE" | "NEUTRAL" | "NEGATIVE" }) =>
      ticketService.manualAiReview(activeWorkspace!.id, id, payload),
    onSuccess: refreshTicket,
    onError: (err) => setActionError(err instanceof ApiError ? err.message : "Không thể cập nhật nhãn"),
  });

  const updateMutation = useMutation({
    mutationFn: (payload: Partial<{ status: TicketStatus; priority: TicketPriority }>) =>
      ticketService.update(activeWorkspace!.id, id, payload),
    onSuccess: refreshTicket,
    onError: (err) => setActionError(err instanceof ApiError ? err.message : "Không thể cập nhật"),
  });

  const assignMutation = useMutation({
    mutationFn: (assignedUserId: string | null) =>
      ticketService.assign(activeWorkspace!.id, id, assignedUserId),
    onSuccess: refreshTicket,
    onError: (err) => setActionError(err instanceof ApiError ? err.message : "Không thể phân công"),
  });

  const messageMutation = useMutation({
    mutationFn: () =>
      ticketService.addMessage(activeWorkspace!.id, id, {
        sender_type: "AGENT",
        content,
        is_internal: isInternal,
      }),
    onSuccess: () => {
      setContent("");
      setActionError(null);
      refreshTicket();
    },
    onError: (err) => setActionError(err instanceof ApiError ? err.message : "Không thể gửi tin nhắn"),
  });

  function handleSendMessage(e: FormEvent) {
    e.preventDefault();
    setActionError(null);
    if (!content.trim()) return;
    messageMutation.mutate();
  }

  if (isLoading || !ticket) {
    return <div className="p-4 text-sm text-slate-500">Đang tải chi tiết ticket...</div>;
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <Link href="/tickets" className="text-xs text-indigo-600 hover:underline">
            ← Quay lại Ticket Inbox
          </Link>
          <h1 className="mt-1 text-xl font-semibold text-slate-900">{ticket.subject}</h1>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant={statusVariant(ticket.priority)}>{ticket.priority}</Badge>
          <Badge variant={statusVariant(ticket.status)}>{ticket.status}</Badge>
        </div>
      </div>

      {actionError && (
        <div className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
          {actionError}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        {/* Main Conversation */}
        <div className="lg:col-span-2 space-y-4">
          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <p className="text-xs font-medium uppercase text-slate-400">Mô tả ban đầu</p>
            <p className="mt-2 whitespace-pre-wrap text-sm text-slate-800">{ticket.description}</p>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-3">
            <h2 className="text-sm font-semibold text-slate-900">Hội thoại &amp; Ghi chú nội bộ</h2>
            {ticket.messages.length === 0 ? (
              <p className="text-xs text-slate-500">Chưa có phản hồi nào.</p>
            ) : (
              <div className="space-y-3">
                {ticket.messages.map((m) => (
                  <div
                    key={m.id}
                    className={`rounded-md border p-3 text-sm ${
                      m.is_internal
                        ? "border-amber-200 bg-amber-50/70"
                        : "border-slate-200 bg-slate-50"
                    }`}
                  >
                    <div className="mb-1 flex items-center justify-between text-xs">
                      <span className="font-semibold text-slate-700">
                        {m.sender_type} {m.is_internal ? "· Ghi chú nội bộ" : ""}
                      </span>
                      <span className="text-slate-400">
                        {new Date(m.created_at).toLocaleString("vi-VN")}
                      </span>
                    </div>
                    <p className="whitespace-pre-wrap text-slate-800">{m.content}</p>
                  </div>
                ))}
              </div>
            )}

            <form onSubmit={handleSendMessage} className="pt-3 border-t border-slate-100 space-y-2">
              <textarea
                required
                rows={3}
                value={content}
                onChange={(e) => setContent(e.target.value)}
                placeholder={isInternal ? "Viết ghi chú nội bộ (khách hàng không thấy)..." : "Viết phản hồi tới khách hàng..."}
                className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
              <div className="flex items-center justify-between">
                <label className="flex items-center gap-2 text-xs text-slate-600">
                  <input
                    type="checkbox"
                    checked={isInternal}
                    onChange={(e) => setIsInternal(e.target.checked)}
                  />
                  Ghi chú nội bộ (Internal Note)
                </label>
                <button
                  type="submit"
                  disabled={messageMutation.isPending}
                  className="rounded-md bg-indigo-600 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
                >
                  {messageMutation.isPending ? "Đang gửi..." : "Gửi"}
                </button>
              </div>
            </form>
          </div>
        </div>

        {/* Context, Controls & Activity */}
        <div className="space-y-4">
          <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-3 text-sm">
            <h2 className="font-semibold text-slate-900">Thông tin xử lý</h2>
            <div>
              <label className="mb-1 block text-xs text-slate-500">Trạng thái</label>
              <select
                aria-label="Ticket status"
                value={ticket.status}
                onChange={(e) => updateMutation.mutate({ status: e.target.value as TicketStatus })}
                className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
              >
                {TICKET_STATUSES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs text-slate-500">Mức độ ưu tiên</label>
              <select
                aria-label="Ticket priority"
                value={ticket.priority}
                onChange={(e) =>
                  updateMutation.mutate({ priority: e.target.value as TicketPriority })
                }
                className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
              >
                {TICKET_PRIORITIES.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </select>
            </div>
            {canAssign && (
              <div>
                <label className="mb-1 block text-xs text-slate-500">Phân công nhân viên</label>
                <select
                  aria-label="Assign agent"
                  value={ticket.assigned_user_id || ""}
                  onChange={(e) => assignMutation.mutate(e.target.value || null)}
                  className="w-full rounded-md border border-slate-300 px-2.5 py-1.5 text-sm"
                >
                  <option value="">Chưa phân công</option>
                  {members?.map((m) => (
                    <option key={m.user_id} value={m.user_id}>
                      {m.full_name} ({m.role})
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>

          {canAssign && (
            <TicketRoutingPanel
              workspaceId={activeWorkspace!.id}
              ticketId={id}
              assignedUserId={ticket.assigned_user_id}
            />
          )}

          <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-2 text-sm">
            <h2 className="font-semibold text-slate-900">Ngữ cảnh khách hàng</h2>
            {ticket.customer ? (
              <>
                <Link
                  href={`/customers/${ticket.customer.id}`}
                  className="font-medium text-indigo-600 hover:underline"
                >
                  {ticket.customer.full_name}
                </Link>
                <p className="text-xs text-slate-500">{ticket.customer.email || "—"}</p>
                <p className="text-xs text-slate-500">{ticket.customer.phone || "—"}</p>
              </>
            ) : (
              <p className="text-xs text-slate-500">—</p>
            )}
            {ticket.order && (
              <div className="pt-2 border-t border-slate-100">
                <p className="text-xs text-slate-500">Đơn hàng liên quan:</p>
                <Link
                  href={`/orders/${ticket.order.id}`}
                  className="text-xs font-medium text-indigo-600 hover:underline"
                >
                  {ticket.order.order_number} ({ticket.order.status})
                </Link>
              </div>
            )}
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-3 text-xs">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-900">AI Classification &amp; Sentiment</h2>
              <button
                type="button"
                onClick={() => {
                  setActionError(null);
                  classifyMutation.mutate();
                  sentimentMutation.mutate();
                }}
                className="rounded bg-indigo-50 px-2 py-1 font-medium text-indigo-700 hover:bg-indigo-100"
              >
                Phân tích
              </button>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Category:</span>
                <span className="font-semibold text-slate-900">{ticket.category || "Chưa dự đoán"}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Sentiment:</span>
                <span className="font-semibold text-slate-900">{ticket.sentiment || "Chưa dự đoán"}</span>
              </div>
              {predictions && predictions[0] && (
                <div className="rounded bg-slate-50 p-2 text-[11px] text-slate-600">
                  <div>Model: {predictions[0].model_name} ({predictions[0].model_version})</div>
                  <div>
                    Trạng thái:{" "}
                    {predictions[0].manual_reviewed ? "Đã duyệt thủ công" : "Dự đoán tự động"}
                  </div>
                </div>
              )}
            </div>

            <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-100">
              <select
                aria-label="Manual category correction"
                value={ticket.category || ""}
                onChange={(e) => {
                  if (e.target.value) reviewMutation.mutate({ category: e.target.value });
                }}
                className="rounded border border-slate-300 px-2 py-1 text-xs"
              >
                <option value="">Sửa Category...</option>
                {TICKET_CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
              <select
                aria-label="Manual sentiment correction"
                value={ticket.sentiment || ""}
                onChange={(e) => {
                  if (e.target.value)
                    reviewMutation.mutate({
                      sentiment: e.target.value as "POSITIVE" | "NEUTRAL" | "NEGATIVE",
                    });
                }}
                className="rounded border border-slate-300 px-2 py-1 text-xs"
              >
                <option value="">Sửa Sentiment...</option>
                {SENTIMENT_LABELS.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </select>
            </div>
          </div>

          <TicketAiAssistant workspaceId={activeWorkspace!.id} ticketId={id} />

          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <h2 className="mb-2 text-sm font-semibold text-slate-900">Lịch sử hoạt động</h2>
            <div className="space-y-2">
              {ticket.events.map((ev) => (
                <div key={ev.id} className="text-xs text-slate-600">
                  <span className="font-medium text-slate-800">{ev.event_type}</span>
                  {ev.new_value ? ` → ${ev.new_value}` : ""}
                  <div className="text-[11px] text-slate-400">
                    {new Date(ev.created_at).toLocaleString("vi-VN")}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
