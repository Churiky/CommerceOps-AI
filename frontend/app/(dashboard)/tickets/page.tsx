"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Search } from "lucide-react";
import Link from "next/link";
import { useState, type FormEvent } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { Badge, statusVariant } from "@/components/ui/Badge";
import { ApiError } from "@/services/apiClient";
import { customerService } from "@/services/customerService";
import { ticketService } from "@/services/ticketService";
import type { TicketPriority, TicketStatus } from "@/types";

const TICKET_STATUSES: TicketStatus[] = ["OPEN", "IN_PROGRESS", "PENDING", "RESOLVED", "CLOSED"];
const TICKET_PRIORITIES: TicketPriority[] = ["LOW", "MEDIUM", "HIGH", "URGENT"];

export default function TicketsPage() {
  const { activeWorkspace } = useAuth();
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<TicketStatus | "">("");
  const [priority, setPriority] = useState<TicketPriority | "">("");
  const [category, setCategory] = useState("");
  const [assignmentFilter, setAssignmentFilter] = useState<"" | "unassigned" | "mine">("");
  const [slaStatus, setSlaStatus] = useState<"" | "AT_RISK" | "BREACHED">("");
  const [sortDir, setSortDir] = useState<"desc" | "asc">("desc");
  const [page, setPage] = useState(1);

  const [showForm, setShowForm] = useState(false);
  const [customerId, setCustomerId] = useState("");
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [newPriority, setNewPriority] = useState<TicketPriority>("MEDIUM");
  const [formError, setFormError] = useState<string | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: [
      "tickets",
      activeWorkspace?.id,
      search,
      status,
      priority,
      category,
      assignmentFilter,
      slaStatus,
      sortDir,
      page,
    ],
    queryFn: () =>
      ticketService.list(activeWorkspace!.id, {
        search,
        status,
        priority,
        category: category || undefined,
        unassigned: assignmentFilter === "unassigned" || undefined,
        assigned_to_me: assignmentFilter === "mine" || undefined,
        sla_status: slaStatus || undefined,
        sort_dir: sortDir,
        page,
        page_size: 20,
      }),
    enabled: Boolean(activeWorkspace?.id),
  });

  const { data: customers } = useQuery({
    queryKey: ["customers-select", activeWorkspace?.id],
    queryFn: () => customerService.list(activeWorkspace!.id, { page_size: 100 }),
    enabled: Boolean(activeWorkspace?.id && showForm),
  });

  const createMutation = useMutation({
    mutationFn: () =>
      ticketService.create(activeWorkspace!.id, {
        customer_id: customerId,
        subject,
        description,
        priority: newPriority,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["tickets", activeWorkspace?.id] });
      setShowForm(false);
      setSubject("");
      setDescription("");
      setFormError(null);
    },
    onError: (err) => setFormError(err instanceof ApiError ? err.message : "Lỗi tạo ticket"),
  });

  function handleCreate(e: FormEvent) {
    e.preventDefault();
    setFormError(null);
    createMutation.mutate();
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Ticket Inbox</h1>
          <p className="text-sm text-slate-500">Tiếp nhận và xử lý yêu cầu hỗ trợ khách hàng.</p>
        </div>
        <button
          type="button"
          onClick={() => setShowForm((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-md bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white hover:bg-indigo-700"
        >
          <Plus className="h-4 w-4" /> Tạo Ticket
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="rounded-lg border border-slate-200 bg-white p-4 space-y-3">
          {formError && (
            <div className="rounded border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {formError}
            </div>
          )}
          <div className="grid gap-3 sm:grid-cols-3">
            <select
              required
              aria-label="Customer"
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            >
              <option value="">Chọn khách hàng *</option>
              {customers?.items.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.full_name} {c.email ? `(${c.email})` : ""}
                </option>
              ))}
            </select>
            <input
              required
              placeholder="Tiêu đề ticket *"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            />
            <select
              aria-label="Priority"
              value={newPriority}
              onChange={(e) => setNewPriority(e.target.value as TicketPriority)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
            >
              {TICKET_PRIORITIES.map((p) => (
                <option key={p} value={p}>
                  {p}
                </option>
              ))}
            </select>
          </div>
          <textarea
            required
            rows={3}
            placeholder="Nội dung yêu cầu của khách hàng..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
          />
          <div className="flex gap-2">
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="rounded-md bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white"
            >
              {createMutation.isPending ? "Đang tạo..." : "Tạo Ticket"}
            </button>
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="rounded-md border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600"
            >
              Hủy
            </button>
          </div>
        </form>
      )}

      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px] max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            placeholder="Tìm theo tiêu đề hoặc nội dung..."
            className="w-full rounded-md border border-slate-300 bg-white pl-9 pr-3 py-1.5 text-sm"
          />
        </div>
        <select
          aria-label="Filter ticket status"
          value={status}
          onChange={(e) => {
            setStatus(e.target.value as TicketStatus | "");
            setPage(1);
          }}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">Tất cả trạng thái</option>
          {TICKET_STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <select
          aria-label="Filter ticket priority"
          value={priority}
          onChange={(e) => {
            setPriority(e.target.value as TicketPriority | "");
            setPage(1);
          }}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">Tất cả ưu tiên</option>
          {TICKET_PRIORITIES.map((p) => (
            <option key={p} value={p}>
              {p}
            </option>
          ))}
        </select>
        <select
          aria-label="Filter ticket assignment"
          value={assignmentFilter}
          onChange={(e) => {
            setAssignmentFilter(e.target.value as "" | "unassigned" | "mine");
            setPage(1);
          }}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">Tất cả phân công</option>
          <option value="unassigned">Chưa phân công (Unassigned)</option>
          <option value="mine">Của tôi (Assigned to me)</option>
        </select>
        <select
          aria-label="Filter ticket SLA"
          value={slaStatus}
          onChange={(e) => {
            setSlaStatus(e.target.value as "" | "AT_RISK" | "BREACHED");
            setPage(1);
          }}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">Tất cả SLA</option>
          <option value="AT_RISK">SLA At Risk</option>
          <option value="BREACHED">SLA Breached</option>
        </select>
        <select
          aria-label="Filter ticket category"
          value={category}
          onChange={(e) => {
            setCategory(e.target.value);
            setPage(1);
          }}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm"
        >
          <option value="">Tất cả Category</option>
          {[
            "ORDER_STATUS",
            "PRODUCT_INQUIRY",
            "PAYMENT",
            "CANCELLATION",
            "RETURN_REFUND",
            "SHIPPING",
            "PRODUCT_DEFECT",
            "COMPLAINT",
            "OTHER",
          ].map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <button
          type="button"
          onClick={() => setSortDir((d) => (d === "desc" ? "asc" : "desc"))}
          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700"
        >
          Ngày tạo: {sortDir === "desc" ? "Mới nhất" : "Cũ nhất"}
        </button>
      </div>

      <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
        <table className="min-w-full divide-y divide-slate-200 text-sm">
          <thead className="bg-slate-50 text-left text-xs font-medium uppercase text-slate-500">
            <tr>
              <th className="px-4 py-3">Ticket</th>
              <th className="px-4 py-3">Khách hàng</th>
              <th className="px-4 py-3">Category (AI)</th>
              <th className="px-4 py-3">Ưu tiên</th>
              <th className="px-4 py-3">Trạng thái</th>
              <th className="px-4 py-3">Ngày tạo</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {isLoading ? (
              <tr>
                <td colSpan={6} className="px-4 py-6 text-center text-slate-500">
                  Đang tải tickets...
                </td>
              </tr>
            ) : data && data.items.length > 0 ? (
              data.items.map((t) => (
                <tr key={t.id} className="hover:bg-slate-50">
                  <td className="px-4 py-3 font-medium text-indigo-600">
                    <Link href={`/tickets/${t.id}`}>{t.subject}</Link>
                  </td>
                  <td className="px-4 py-3 text-slate-700">{t.customer_name || "—"}</td>
                  <td className="px-4 py-3 text-xs text-slate-400">
                    {t.category || "Chưa phân loại"}
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={statusVariant(t.priority)}>{t.priority}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant={statusVariant(t.status)}>{t.status}</Badge>
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {new Date(t.created_at).toLocaleDateString("vi-VN")}
                  </td>
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                  Chưa có ticket nào trong workspace.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
