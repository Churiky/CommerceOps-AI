import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import OperationsAnalyticsPage from "@/app/(dashboard)/analytics/page";
import { analyticsService } from "@/services/analyticsService";

vi.mock("@/components/providers/AppProviders", () => ({
  useAuth: () => ({
    user: { id: "u1", email: "owner@example.com", full_name: "Owner" },
    workspaces: [{ id: "ws1", name: "TechGear VN", slug: "techgear-vn", business_type: "electronics", role: "OWNER" }],
    activeWorkspace: { id: "ws1", name: "TechGear VN", slug: "techgear-vn", business_type: "electronics", role: "OWNER" },
    isLoading: false,
    setSession: vi.fn(),
    logout: vi.fn(),
    selectWorkspace: vi.fn(),
    refreshWorkspaces: vi.fn(),
  }),
}));

vi.mock("@/services/analyticsService", () => ({
  analyticsService: {
    overview: vi.fn(),
    trends: vi.fn(),
    distribution: vi.fn(),
    agentPerformance: vi.fn(),
    customerInsights: vi.fn(),
    aiPerformance: vi.fn(),
  },
}));

function renderWithQuery(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

describe("OperationsAnalyticsPage", () => {
  it("renders analytics KPIs, distributions, agent performance and updates date filter", async () => {
    const meta = {
      preset: "30d",
      start_date: "2026-11-12T00:00:00Z",
      end_date: "2026-12-12T23:59:59Z",
      timezone: "UTC",
    };
    vi.mocked(analyticsService.overview).mockResolvedValue({
      date_range: meta,
      total_tickets: 12,
      open_tickets: 4,
      pending_tickets: 2,
      in_progress_tickets: 1,
      resolved_tickets: 4,
      closed_tickets: 1,
      reopened_tickets: 1,
      unassigned_tickets: 2,
      current_backlog_tickets: 7,
      first_response_count: 10,
      first_response_rate: 83.33,
      avg_first_response_minutes: 25.5,
      resolved_with_timestamp_count: 5,
      resolution_rate: 41.67,
      avg_resolution_minutes: 140,
      median_resolution_minutes: 120,
    });
    vi.mocked(analyticsService.trends).mockResolvedValue({
      date_range: meta,
      group_by: "day",
      series: [{ bucket: "2026-12-11", created_count: 3, resolved_count: 2 }],
    });
    vi.mocked(analyticsService.distribution).mockResolvedValue({
      date_range: meta,
      total_tickets: 12,
      by_status: [{ label: "OPEN", count: 4, percentage: 33.33 }],
      by_priority: [{ label: "HIGH", count: 6, percentage: 50 }],
      by_category: [{ label: "SHIPPING", count: 5, percentage: 41.67 }],
      by_sentiment: [{ label: "NEGATIVE", count: 3, percentage: 25 }],
    });
    vi.mocked(analyticsService.agentPerformance).mockResolvedValue({
      date_range: meta,
      scope: "ALL",
      unassigned_tickets_in_range: 2,
      agents: [
        {
          user_id: "a1",
          full_name: "Nguyen Van A",
          role: "AGENT",
          assigned_tickets: 6,
          resolved_assigned_tickets: 4,
          avg_resolution_minutes_assigned: 130,
          first_responded_tickets: 5,
          avg_first_response_minutes: 22,
          active_assigned_tickets: 2,
        },
      ],
    });
    vi.mocked(analyticsService.customerInsights).mockResolvedValue({
      date_range: meta,
      total_active_customers: 8,
      repeat_customers: 2,
      repeat_contact_rate: 25,
      top_customers: [{ customer_id: "c1", full_name: "Khach VIP", ticket_count: 4, open_tickets_count: 1 }],
    });
    vi.mocked(analyticsService.aiPerformance).mockResolvedValue({
      date_range: meta,
      scope: "ALL",
      summary: {
        total_suggestions: 6,
        actionable_suggestions: 5,
        reviewed_suggestions: 4,
        pending_suggestions: 1,
        accepted_suggestions: 3,
        edited_suggestions: 1,
        rejected_suggestions: 0,
        no_relevant_context_count: 1,
        review_rate: 80,
        acceptance_rate: 75,
        edit_rate: 25,
        rejection_rate: 0,
      },
      by_category: [],
      by_sentiment: [],
      prediction_review: {
        total_predictions: 4,
        total_classification_predictions: 2,
        total_sentiment_predictions: 2,
        manually_reviewed_predictions: 2,
        pending_review_predictions: 2,
        manual_review_coverage: 50,
        classification_reviewed_count: 1,
        classification_review_coverage: 50,
        sentiment_reviewed_count: 1,
        sentiment_review_coverage: 50,
      },
      review_time: {
        reviewed_with_valid_timestamp_count: 4,
        avg_review_minutes: 12.5,
        median_review_minutes: 10,
        by_outcome: { ACCEPTED: 10, EDITED: 20, REJECTED: null },
      },
      metric_definition: "Created-cohort outcome",
      limitations: ["Acceptance Rate != AI Accuracy"],
    });

    renderWithQuery(<OperationsAnalyticsPage />);

    await waitFor(() => {
      expect(screen.getByText("12")).toBeInTheDocument();
      expect(screen.getByText("83.33%")).toBeInTheDocument();
      expect(screen.getByText("Nguyen Van A")).toBeInTheDocument();
      expect(screen.getByText("Khach VIP")).toBeInTheDocument();
      expect(screen.getByText("AI Performance & Quality Analytics")).toBeInTheDocument();
      expect(screen.getByText("3 / 4 reviewed")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "7 ngày" }));
    await waitFor(() => {
      expect(analyticsService.overview).toHaveBeenCalledWith("ws1", expect.objectContaining({ preset: "7d" }));
    });
  });

  it("renders error state when API fails", async () => {
    vi.mocked(analyticsService.overview).mockRejectedValue(new Error("Analytics API failed"));
    vi.mocked(analyticsService.trends).mockResolvedValue({
      date_range: { preset: "30d", start_date: "", end_date: "", timezone: "UTC" },
      group_by: "day",
      series: [],
    });
    vi.mocked(analyticsService.distribution).mockResolvedValue({
      date_range: { preset: "30d", start_date: "", end_date: "", timezone: "UTC" },
      total_tickets: 0,
      by_status: [],
      by_priority: [],
      by_category: [],
      by_sentiment: [],
    });
    vi.mocked(analyticsService.agentPerformance).mockResolvedValue({
      date_range: { preset: "30d", start_date: "", end_date: "", timezone: "UTC" },
      scope: "ALL",
      unassigned_tickets_in_range: 0,
      agents: [],
    });
    vi.mocked(analyticsService.customerInsights).mockResolvedValue({
      date_range: { preset: "30d", start_date: "", end_date: "", timezone: "UTC" },
      total_active_customers: 0,
      repeat_customers: 0,
      repeat_contact_rate: 0,
      top_customers: [],
    });
    vi.mocked(analyticsService.aiPerformance).mockResolvedValue({
      date_range: { preset: "30d", start_date: "", end_date: "", timezone: "UTC" },
      scope: "ALL",
      summary: {
        total_suggestions: 0,
        actionable_suggestions: 0,
        reviewed_suggestions: 0,
        pending_suggestions: 0,
        accepted_suggestions: 0,
        edited_suggestions: 0,
        rejected_suggestions: 0,
        no_relevant_context_count: 0,
        review_rate: null,
        acceptance_rate: null,
        edit_rate: null,
        rejection_rate: null,
      },
      by_category: [],
      by_sentiment: [],
      prediction_review: {
        total_predictions: 0,
        total_classification_predictions: 0,
        total_sentiment_predictions: 0,
        manually_reviewed_predictions: 0,
        pending_review_predictions: 0,
        manual_review_coverage: null,
        classification_reviewed_count: 0,
        classification_review_coverage: null,
        sentiment_reviewed_count: 0,
        sentiment_review_coverage: null,
      },
      review_time: {
        reviewed_with_valid_timestamp_count: 0,
        avg_review_minutes: null,
        median_review_minutes: null,
        by_outcome: { ACCEPTED: null, EDITED: null, REJECTED: null },
      },
      metric_definition: "Created-cohort",
      limitations: [],
    });

    renderWithQuery(<OperationsAnalyticsPage />);

    await waitFor(() => {
      expect(screen.getByText("Analytics API failed")).toBeInTheDocument();
    });
  });
});
