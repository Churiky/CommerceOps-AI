import { apiRequest } from "@/services/apiClient";
import type {
  PriorityWeights,
  RoutingAssignResponse,
  RoutingConfig,
  RoutingSuggestion,
  WorkloadListResponse,
} from "@/types";

export const routingService = {
  getConfig(workspaceId: string): Promise<RoutingConfig> {
    return apiRequest<RoutingConfig>(`/api/v1/workspaces/${workspaceId}/routing/config`);
  },

  updateConfig(
    workspaceId: string,
    payload: {
      auto_assign_enabled: boolean;
      max_active_workload: number;
      priority_weights: PriorityWeights;
      category_specialist_map: Record<string, string[]>;
    },
  ): Promise<RoutingConfig> {
    return apiRequest<RoutingConfig>(`/api/v1/workspaces/${workspaceId}/routing/config`, {
      method: "PUT",
      body: JSON.stringify(payload),
    });
  },

  getWorkload(workspaceId: string): Promise<WorkloadListResponse> {
    return apiRequest<WorkloadListResponse>(`/api/v1/workspaces/${workspaceId}/routing/workload`);
  },

  suggest(workspaceId: string, ticketId: string): Promise<RoutingSuggestion> {
    return apiRequest<RoutingSuggestion>(
      `/api/v1/workspaces/${workspaceId}/tickets/${ticketId}/routing/suggest`,
      { method: "POST" },
    );
  },

  assign(
    workspaceId: string,
    ticketId: string,
    payload: { assigned_user_id: string },
  ): Promise<RoutingAssignResponse> {
    return apiRequest<RoutingAssignResponse>(
      `/api/v1/workspaces/${workspaceId}/tickets/${ticketId}/routing/assign`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    );
  },
};
