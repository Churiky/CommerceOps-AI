import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import SlaMonitoringPage from "@/app/(dashboard)/sla/page";
import { slaService } from "@/services/slaService";
import { workspaceService } from "@/services/workspaceService";

vi.mock("@/components/providers/AppProviders", () => ({
  useAuth: () => ({
    user: { id: "u1", email: "mgr@example.com", full_name: "Manager" },
    workspaces: [{ id: "ws1", name: "TechGear VN", slug: "techgear-vn", business_type: "electronics", role: "MANAGER" }],
    activeWorkspace: { id: "ws1", name: "TechGear VN", slug: "techgear-vn", business_type: "electronics", role: "MANAGER" },
    isLoading: false,
    setSession: vi.fn(),
    logout: vi.fn(),
    selectWorkspace: vi.fn(),
    refreshWorkspaces: vi.fn(),
  }),
}));

vi.mock("@/services/slaService", () => ({
  slaService: {
    getConfig: vi.fn(),
    updateConfig: vi.fn(),
    getOverview: vi.fn(),
    listTickets: vi.fn(),
    getTicketSla: vi.fn(),
  },
}));

vi.mock("@/services/workspaceService", () => ({
  workspaceService: {
    members: vi.fn(),
  },
}));

function renderWithQuery(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>);
}

describe("SlaMonitoringPage", () => {
  it("renders SLA overview, ticket SLA table, and keeps config read-only for MANAGER", async () => {
    vi.mocked(slaService.getConfig).mockResolvedValue({
      id: "cfg1",
      organization_id: "ws1",
      enabled: true,
      active_backlog_without_sla: 0,
      updated_by_user_id: null,
      updated_at: null,
      targets: {
        URGENT: { first_response_minutes: 15, resolution_minutes: 240 },
        HIGH: { first_response_minutes: 60, resolution_minutes: 720 },
        MEDIUM: { first_response_minutes: 240, resolution_minutes: 1440 },
        LOW: { first_response_minutes: 480, resolution_minutes: 2880 },
      },
    });
    vi.mocked(slaService.getOverview).mockResolvedValue({
      enabled: true,
      total_tracked_tickets: 5,
      first_response_completed_count: 4,
      first_response_compliance_rate: 75,
      resolution_completed_count: 3,
      resolution_compliance_rate: 66.67,
      first_response_at_risk: 1,
      first_response_breached: 1,
      resolution_at_risk: 0,
      resolution_breached: 1,
      avg_first_response_minutes: 28,
      avg_resolution_minutes: 310,
    });
    vi.mocked(workspaceService.members).mockResolvedValue([]);
    vi.mocked(slaService.listTickets).mockResolvedValue({
      total: 1,
      page: 1,
      page_size: 20,
      items: [
        {
          ticket_id: "t1",
          subject: "Don hang giao tre",
          status: "OPEN",
          priority: "URGENT",
          assigned_user_id: null,
          assignee_name: null,
          customer_name: "Tran Van B",
          created_at: "2026-12-12T08:00:00Z",
          first_response_target_minutes: 15,
          resolution_target_minutes: 240,
          first_response_due_at: "2026-12-12T08:15:00Z",
          resolution_due_at: "2026-12-12T12:00:00Z",
          first_response_at: null,
          resolved_at: null,
          first_response_status: "BREACHED",
          resolution_status: "AT_RISK",
          overall_status: "BREACHED",
          first_response_remaining_seconds: -600,
          resolution_remaining_seconds: 1800,
        },
      ],
    });

    renderWithQuery(<SlaMonitoringPage />);

    await waitFor(() => {
      expect(screen.getByText("75%")).toBeInTheDocument();
      expect(screen.getByText("66.67%")).toBeInTheDocument();
      expect(screen.getByText("Don hang giao tre")).toBeInTheDocument();
      expect(screen.getByText("Quá hạn 10p")).toBeInTheDocument();
    });

    // MANAGER must NOT see the Save button for SLA config
    expect(screen.queryByRole("button", { name: "Lưu cấu hình SLA" })).not.toBeInTheDocument();
  });
});
