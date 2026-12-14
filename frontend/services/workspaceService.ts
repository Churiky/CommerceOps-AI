import { apiRequest } from "@/services/apiClient";
import type { DashboardSummary, Workspace, WorkspaceMember } from "@/types";

export const workspaceService = {
  list() {
    return apiRequest<Workspace[]>("/workspaces");
  },
  create(payload: { name: string; slug: string; business_type: string }) {
    return apiRequest<Workspace>("/workspaces", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  get(workspaceId: string) {
    return apiRequest<Workspace>(`/workspaces/${workspaceId}`);
  },
  members(workspaceId: string) {
    return apiRequest<WorkspaceMember[]>(`/workspaces/${workspaceId}/members`);
  },
  dashboardSummary(workspaceId: string) {
    return apiRequest<DashboardSummary>(`/workspaces/${workspaceId}/dashboard/summary`);
  },
};
