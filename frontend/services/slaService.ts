import { apiRequest } from "@/services/apiClient";
import type {
  SlaConfig,
  SlaOverview,
  SlaStatus,
  SlaTargetsMap,
  TicketPriority,
  TicketSlaItem,
  TicketSlaListResponse,
} from "@/types";

export const slaService = {
  getConfig(workspaceId: string): Promise<SlaConfig> {
    return apiRequest<SlaConfig>(`/api/v1/workspaces/${workspaceId}/sla/config`);
  },

  updateConfig(
    workspaceId: string,
    payload: { enabled: boolean; targets: SlaTargetsMap; initialize_active_backlog: boolean },
  ): Promise<SlaConfig> {
    return apiRequest<SlaConfig>(`/api/v1/workspaces/${workspaceId}/sla/config`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  getOverview(workspaceId: string): Promise<SlaOverview> {
    return apiRequest<SlaOverview>(`/api/v1/workspaces/${workspaceId}/sla/overview`);
  },

  listTickets(
    workspaceId: string,
    params: {
      priority?: TicketPriority | "";
      assignee_id?: string;
      first_response_status?: SlaStatus | "";
      resolution_status?: SlaStatus | "";
      page?: number;
      page_size?: number;
    } = {},
  ): Promise<TicketSlaListResponse> {
    const qs = new URLSearchParams();
    if (params.priority) qs.set("priority", params.priority);
    if (params.assignee_id) qs.set("assignee_id", params.assignee_id);
    if (params.first_response_status) qs.set("first_response_status", params.first_response_status);
    if (params.resolution_status) qs.set("resolution_status", params.resolution_status);
    if (params.page) qs.set("page", String(params.page));
    if (params.page_size) qs.set("page_size", String(params.page_size));
    const q = qs.toString();
    return apiRequest<TicketSlaListResponse>(`/api/v1/workspaces/${workspaceId}/sla/tickets${q ? `?${q}` : ""}`);
  },

  getTicketSla(workspaceId: string, ticketId: string): Promise<TicketSlaItem> {
    return apiRequest<TicketSlaItem>(`/api/v1/workspaces/${workspaceId}/sla/tickets/${ticketId}`);
  },
};
