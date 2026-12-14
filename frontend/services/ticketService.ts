import { apiRequest, buildQuery } from "@/services/apiClient";
import type {
  AiPrediction,
  CsvEntityType,
  CsvImportSummary,
  PaginatedList,
  SenderType,
  Ticket,
  TicketAnalyzeResponse,
  TicketDetail,
  TicketMessage,
  TicketPriority,
  TicketStatus,
} from "@/types";

export const ticketService = {
  list(
    workspaceId: string,
    params: {
      search?: string;
      status?: TicketStatus | "";
      priority?: TicketPriority | "";
      category?: string;
      unassigned?: boolean;
      assigned_to_me?: boolean;
      sla_status?: "AT_RISK" | "BREACHED" | "";
      customer_id?: string;
      sort_by?: "created_at" | "updated_at";
      sort_dir?: "asc" | "desc";
      page?: number;
      page_size?: number;
    } = {},
  ) {
    return apiRequest<PaginatedList<Ticket>>(
      `/workspaces/${workspaceId}/tickets${buildQuery(params)}`,
    );
  },
  get(workspaceId: string, ticketId: string) {
    return apiRequest<TicketDetail>(`/workspaces/${workspaceId}/tickets/${ticketId}`);
  },
  create(
    workspaceId: string,
    payload: {
      customer_id: string;
      order_id?: string;
      subject: string;
      description: string;
      priority: TicketPriority;
    },
  ) {
    return apiRequest<TicketDetail>(`/workspaces/${workspaceId}/tickets`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  update(
    workspaceId: string,
    ticketId: string,
    payload: Partial<{ status: TicketStatus; priority: TicketPriority; subject: string }>,
  ) {
    return apiRequest<TicketDetail>(`/workspaces/${workspaceId}/tickets/${ticketId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
  assign(workspaceId: string, ticketId: string, assigned_user_id: string | null) {
    return apiRequest<TicketDetail>(`/workspaces/${workspaceId}/tickets/${ticketId}/assign`, {
      method: "POST",
      body: JSON.stringify({ assigned_user_id }),
    });
  },
  addMessage(
    workspaceId: string,
    ticketId: string,
    payload: { sender_type: SenderType; content: string; is_internal: boolean },
  ) {
    return apiRequest<TicketMessage>(`/workspaces/${workspaceId}/tickets/${ticketId}/messages`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  importCsv(workspaceId: string, entityType: CsvEntityType, file: File, dryRun: boolean) {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest<CsvImportSummary>(
      `/workspaces/${workspaceId}/imports/csv${buildQuery({ entity_type: entityType, dry_run: dryRun })}`,
      { method: "POST", body: formData },
    );
  },
  classify(workspaceId: string, ticketId: string) {
    return apiRequest<AiPrediction>(`/workspaces/${workspaceId}/tickets/${ticketId}/classify`, {
      method: "POST",
    });
  },
  analyzeSentiment(workspaceId: string, ticketId: string) {
    return apiRequest<AiPrediction>(
      `/workspaces/${workspaceId}/tickets/${ticketId}/analyze-sentiment`,
      { method: "POST" },
    );
  },
  analyzeAll(workspaceId: string, ticketId: string) {
    return apiRequest<TicketAnalyzeResponse>(
      `/workspaces/${workspaceId}/tickets/${ticketId}/analyze`,
      { method: "POST" },
    );
  },
  predictions(workspaceId: string, ticketId: string) {
    return apiRequest<AiPrediction[]>(
      `/workspaces/${workspaceId}/tickets/${ticketId}/predictions`,
    );
  },
  manualAiReview(
    workspaceId: string,
    ticketId: string,
    payload: { category?: string; sentiment?: "POSITIVE" | "NEUTRAL" | "NEGATIVE" },
  ) {
    return apiRequest<AiPrediction[]>(
      `/workspaces/${workspaceId}/tickets/${ticketId}/ai-review`,
      { method: "PATCH", body: JSON.stringify(payload) },
    );
  },
};
