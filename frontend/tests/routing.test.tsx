import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import RoutingManagementPage from "@/app/(dashboard)/routing/page";
import { TicketRoutingPanel } from "@/components/tickets/TicketRoutingPanel";
import { routingService } from "@/services/routingService";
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

vi.mock("@/services/routingService", () => ({
  routingService: {
    getConfig: vi.fn(),
    updateConfig: vi.fn(),
    getWorkload: vi.fn(),
    suggest: vi.fn(),
    assign: vi.fn(),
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

describe("Smart Routing UI", () => {
  afterEach(() => {
    cleanup();
  });
  it("renders workload dashboard and keeps routing config read-only for MANAGER", async () => {
    vi.mocked(routingService.getWorkload).mockResolvedValue({
      scope: "ALL",
      max_active_workload: 20,
      agents: [
        {
          user_id: "a1",
          full_name: "Agent Alpha",
          role: "AGENT",
          assigned_active_tickets: 2,
          weighted_workload: 6,
          max_workload: 20,
          remaining_capacity: 14,
          workload_percentage: 30,
          eligible: true,
        },
      ],
    });
    vi.mocked(routingService.getConfig).mockResolvedValue({
      id: "rc1",
      organization_id: "ws1",
      auto_assign_enabled: false,
      max_active_workload: 20,
      priority_weights: { URGENT: 4, HIGH: 3, MEDIUM: 2, LOW: 1 },
      category_specialist_map: {},
      updated_by_user_id: null,
      updated_at: null,
    });
    vi.mocked(workspaceService.members).mockResolvedValue([
      { user_id: "a1", email: "a1@example.com", full_name: "Agent Alpha", role: "AGENT", joined_at: "2026-01-01T00:00:00Z" },
    ]);

    renderWithQuery(<RoutingManagementPage />);

    await waitFor(() => {
      expect(screen.getAllByText("Agent Alpha").length).toBeGreaterThanOrEqual(1);
      expect(screen.getByText("6 / 20")).toBeInTheDocument();
    });
    expect(screen.queryByRole("button", { name: "Lưu cấu hình Routing" })).not.toBeInTheDocument();
  });

  it("suggests an agent and applies assignment in TicketRoutingPanel", async () => {
    vi.mocked(routingService.suggest).mockResolvedValue({
      ticket_id: "t1",
      recommendation_status: "RECOMMENDED",
      recommended_agent_id: "a1",
      recommended_agent_name: "Agent Alpha",
      routing_score: 95,
      workload_score: 85,
      specialist_bonus: 10,
      current_workload: 3,
      max_workload: 20,
      ticket_priority_weight: 3,
      effective_category: "SHIPPING",
      specialist_match: true,
      manual_approval_required: true,
      reasons: ["Khớp chuyên môn nhóm SHIPPING (+10 điểm ưu tiên)."],
      candidates: [],
    });
    vi.mocked(routingService.assign).mockResolvedValue({
      ticket_id: "t1",
      previous_assignee_id: null,
      new_assignee_id: "a1",
      assignment_source: "MANUAL",
      event_id: "ev1",
      ticket: {} as never,
    });

    renderWithQuery(<TicketRoutingPanel workspaceId="ws1" ticketId="t1" assignedUserId={null} />);

    fireEvent.click(screen.getByRole("button", { name: "Gợi ý phân công" }));
    await waitFor(() => {
      expect(screen.getByText("Đề xuất: Agent Alpha")).toBeInTheDocument();
      expect(screen.getByText("Score: 95/100")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Apply Assignment" }));
    await waitFor(() => {
      expect(routingService.assign).toHaveBeenCalledWith("ws1", "t1", { assigned_user_id: "a1" });
      expect(screen.getByText("Đã phân công ticket thành công và ghi nhận TicketEvent.")).toBeInTheDocument();
    });
  });

  it("displays NO_ELIGIBLE_AGENTS state clearly", async () => {
    vi.mocked(routingService.suggest).mockResolvedValue({
      ticket_id: "t2",
      recommendation_status: "NO_ELIGIBLE_AGENTS",
      recommended_agent_id: null,
      recommended_agent_name: null,
      routing_score: null,
      workload_score: null,
      specialist_bonus: null,
      current_workload: null,
      max_workload: 20,
      ticket_priority_weight: 2,
      effective_category: null,
      specialist_match: false,
      manual_approval_required: true,
      reasons: ["Tất cả AGENT đều đã đạt ngưỡng workload tối đa."],
      candidates: [],
    });

    renderWithQuery(<TicketRoutingPanel workspaceId="ws1" ticketId="t2" assignedUserId={null} />);
    fireEvent.click(screen.getByRole("button", { name: "Gợi ý phân công" }));
    await waitFor(() => {
      expect(screen.getByText("NO_ELIGIBLE_AGENTS")).toBeInTheDocument();
      expect(screen.getByText("Tất cả AGENT đều đã đạt ngưỡng workload tối đa.")).toBeInTheDocument();
    });
  });
});
