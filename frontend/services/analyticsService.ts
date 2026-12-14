import { apiRequest } from "@/services/apiClient";
import type {
  AgentPerformanceResponse,
  AiPerformanceResponse,
  AnalyticsOverview,
  AnalyticsPreset,
  CustomerInsightsResponse,
  TicketDistributionResponse,
  TicketTrendsResponse,
} from "@/types";

export interface AnalyticsFilterParams {
  preset?: AnalyticsPreset;
  start_date?: string;
  end_date?: string;
  group_by?: "day" | "week";
}

function buildQuery(params: AnalyticsFilterParams): string {
  const qs = new URLSearchParams();
  if (params.preset && params.preset !== "custom") qs.set("preset", params.preset);
  if (params.start_date) qs.set("start_date", params.start_date);
  if (params.end_date) qs.set("end_date", params.end_date);
  if (params.group_by) qs.set("group_by", params.group_by);
  const s = qs.toString();
  return s ? `?${s}` : "";
}

export const analyticsService = {
  overview(workspaceId: string, params: AnalyticsFilterParams): Promise<AnalyticsOverview> {
    return apiRequest<AnalyticsOverview>(
      `/api/v1/workspaces/${workspaceId}/analytics/overview${buildQuery(params)}`,
    );
  },

  trends(workspaceId: string, params: AnalyticsFilterParams): Promise<TicketTrendsResponse> {
    return apiRequest<TicketTrendsResponse>(
      `/api/v1/workspaces/${workspaceId}/analytics/tickets/trends${buildQuery(params)}`,
    );
  },

  distribution(workspaceId: string, params: AnalyticsFilterParams): Promise<TicketDistributionResponse> {
    return apiRequest<TicketDistributionResponse>(
      `/api/v1/workspaces/${workspaceId}/analytics/tickets/distribution${buildQuery(params)}`,
    );
  },

  agentPerformance(workspaceId: string, params: AnalyticsFilterParams): Promise<AgentPerformanceResponse> {
    return apiRequest<AgentPerformanceResponse>(
      `/api/v1/workspaces/${workspaceId}/analytics/agents/performance${buildQuery(params)}`,
    );
  },

  customerInsights(workspaceId: string, params: AnalyticsFilterParams): Promise<CustomerInsightsResponse> {
    return apiRequest<CustomerInsightsResponse>(
      `/api/v1/workspaces/${workspaceId}/analytics/customers/insights${buildQuery(params)}`,
    );
  },

  aiPerformance(workspaceId: string, params: AnalyticsFilterParams): Promise<AiPerformanceResponse> {
    return apiRequest<AiPerformanceResponse>(
      `/api/v1/workspaces/${workspaceId}/analytics/ai/performance${buildQuery(params)}`,
    );
  },
};
