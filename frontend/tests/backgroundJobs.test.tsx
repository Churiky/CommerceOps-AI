import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import JobsPage from "@/app/(dashboard)/jobs/page";
import { JobDetailView } from "@/components/jobs/JobDetailView";
import { AppShell } from "@/components/layout/AppShell";
import { backgroundJobService } from "@/services/backgroundJobService";
import type { JobDetailResponse, JobListItem, JobListResponse, JobRetryResponse, UserRole, Workspace } from "@/types";

const mocks = vi.hoisted(() => ({
  auth: vi.fn(),
  location: { search: "" },
  push: vi.fn(),
  replace: vi.fn(),
}));

vi.mock("@/components/providers/AppProviders", () => ({ useAuth: mocks.auth }));
vi.mock("@/services/backgroundJobService", () => ({
  backgroundJobService: {
    getJobs: vi.fn(),
    getJobDetail: vi.fn(),
    getResourceJobs: vi.fn(),
    retryJob: vi.fn(),
  },
}));
vi.mock("next/link", () => ({
  default: ({ href, children, ...props }: React.AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) => (
    <a href={href} {...props}>{children}</a>
  ),
}));
vi.mock("next/navigation", () => ({
  usePathname: () => "/jobs",
  useSearchParams: () => new URLSearchParams(mocks.location.search),
  useRouter: () => ({
    push: mocks.push,
    replace: (url: string, options?: { scroll?: boolean }) => {
      mocks.location.search = url.includes("?") ? url.slice(url.indexOf("?") + 1) : "";
      mocks.replace(url, options);
    },
  }),
}));

const workspace: Workspace = {
  id: "workspace-a",
  name: "TechGear VN",
  slug: "techgear-vn",
  business_type: "Electronics",
  role: "OWNER",
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
};

function makeJob(overrides: Partial<JobListItem> = {}): JobListItem {
  return {
    id: "job-12345678",
    job_type: "KNOWLEDGE_INDEX",
    resource_id: "document-12345678",
    document_display_name: "Return policy",
    document_version: 2,
    status: "FAILED",
    retry_count: 0,
    retry_of_job_id: null,
    retry_child_count: 0,
    created_at: "2026-12-14T08:00:00Z",
    updated_at: "2026-12-14T08:15:00Z",
    started_at: "2026-12-14T08:01:00Z",
    completed_at: "2026-12-14T08:15:00Z",
    duration_seconds: 840,
    last_activity_at: "2026-12-14T08:15:00Z",
    stale_suspected: false,
    stale_reason: null,
    error_code: "EMBEDDING_PROVIDER_ERROR",
    public_error_message: "Dịch vụ embedding hiện không thể xử lý yêu cầu.",
    ...overrides,
  };
}

function makeDetail(overrides: Partial<JobDetailResponse> = {}): JobDetailResponse {
  return { ...makeJob(), retry_parent_status: null, ...overrides };
}

function makeList(items: JobListItem[], overrides: Partial<JobListResponse> = {}): JobListResponse {
  return { items, total: items.length, page: 1, page_size: 20, total_pages: 1, ...overrides };
}

function renderWithQuery(element: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { retry: false } },
  });
  return render(<QueryClientProvider client={client}>{element}</QueryClientProvider>);
}

beforeEach(() => {
  mocks.location.search = "";
  mocks.push.mockReset();
  mocks.replace.mockReset();
  mocks.auth.mockReturnValue({ activeWorkspace: workspace });
  vi.mocked(backgroundJobService.getJobs).mockReset();
  vi.mocked(backgroundJobService.getJobDetail).mockReset();
  vi.mocked(backgroundJobService.getResourceJobs).mockReset();
  vi.mocked(backgroundJobService.retryJob).mockReset();
  Object.defineProperty(HTMLDialogElement.prototype, "showModal", {
    configurable: true,
    value(this: HTMLDialogElement) { this.open = true; },
  });
  Object.defineProperty(HTMLDialogElement.prototype, "close", {
    configurable: true,
    value(this: HTMLDialogElement) { this.open = false; this.dispatchEvent(new Event("close")); },
  });
});

afterEach(() => {
  cleanup();
});

describe("Background Jobs dashboard", () => {
  it("shows API totals, server-paginated jobs and stale suspicion separately from status", async () => {
    const stale = makeJob({ stale_suspected: true, stale_reason: "RUNNING_NO_ACTIVITY_OVER_30_MINUTES", status: "RUNNING" });
    vi.mocked(backgroundJobService.getJobs).mockImplementation(async (_workspaceId, params) => {
      const totals: Record<string, number> = { PENDING: 2, RUNNING: 1, COMPLETED: 8, FAILED: 3 };
      if (params?.page_size === 1) {
        return makeList([], { total: params.status ? totals[params.status] : 14, page_size: 1 });
      }
      return makeList([stale], { total: 14, page: params?.page ?? 1, page_size: params?.page_size ?? 20, total_pages: 1 });
    });

    renderWithQuery(<JobsPage />);

    await screen.findAllByText("Return policy");
    const summary = screen.getByRole("region", { name: "Tổng số background jobs trong workspace" });
    expect(within(summary).getByText("14")).toBeInTheDocument();
    expect(within(summary).getByText("3")).toBeInTheDocument();
    expect(screen.getAllByText("Đang chạy").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Có thể đang bị chậm").length).toBeGreaterThan(0);
    expect(screen.getAllByText(/chưa xác nhận worker đã dừng/i).length).toBeGreaterThan(0);
    expect(backgroundJobService.getJobs).toHaveBeenCalledWith(
      "workspace-a",
      expect.objectContaining({ page: 1, page_size: 20, sort_by: "created_at", sort_order: "desc" }),
    );
  });

  it("keeps filters and server sort/pagination in the URL and resets page when filters change", async () => {
    const job = makeJob();
    vi.mocked(backgroundJobService.getJobs).mockImplementation(async (_workspaceId, params) =>
      makeList(params?.page_size === 1 ? [] : [job], {
        total: 37,
        page: params?.page ?? 1,
        page_size: params?.page_size ?? 20,
        total_pages: 2,
      }),
    );
    mocks.location.search = "page=2";
    const view = renderWithQuery(<JobsPage />);
    await screen.findAllByText("Return policy");

    fireEvent.change(screen.getByLabelText("Lọc theo trạng thái"), { target: { value: "FAILED" } });
    expect(mocks.replace).toHaveBeenCalledWith(expect.stringContaining("status=FAILED"), { scroll: false });
    expect(mocks.replace).toHaveBeenLastCalledWith(expect.stringContaining("page=1"), { scroll: false });
    view.unmount();
    mocks.location.search = "";
    mocks.replace.mockClear();
    renderWithQuery(<JobsPage />);
    await screen.findAllByText("Return policy");

    fireEvent.change(screen.getByLabelText("Sắp xếp jobs"), { target: { value: "status:asc" } });
    expect(mocks.replace).toHaveBeenLastCalledWith(expect.stringContaining("sort_by=status"), { scroll: false });
    fireEvent.click(screen.getByRole("button", { name: "Sau" }));
    expect(mocks.replace).toHaveBeenLastCalledWith(expect.stringContaining("page=2"), { scroll: false });
  });

  it("distinguishes an empty workspace from a filtered empty result", async () => {
    vi.mocked(backgroundJobService.getJobs).mockResolvedValue(makeList([]));
    const view = renderWithQuery(<JobsPage />);
    expect(await screen.findByText("Chưa có background job")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Mở Knowledge Base/ })).toHaveAttribute("href", "/knowledge");
    view.unmount();

    mocks.location.search = "status=FAILED";
    renderWithQuery(<JobsPage />);
    expect(await screen.findByText("Không có job phù hợp bộ lọc")).toBeInTheDocument();
  });

  it("shows a loading skeleton and a recoverable API error", async () => {
    vi.mocked(backgroundJobService.getJobs).mockImplementation(() => new Promise(() => {}));
    const view = renderWithQuery(<JobsPage />);
    expect(screen.getByRole("status", { name: "Đang tải danh sách jobs" })).toBeInTheDocument();
    view.unmount();

    vi.mocked(backgroundJobService.getJobs).mockRejectedValue(new Error("private provider response"));
    renderWithQuery(<JobsPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent("Không tải được danh sách background jobs.");
    expect(screen.queryByText("private provider response")).not.toBeInTheDocument();
  });
});

describe("Background Job detail and retry", () => {
  it("renders actual retry ancestry, safe error information and no storage details", async () => {
    const parent = makeJob({ id: "job-parent-0001", status: "FAILED", completed_at: "2026-12-13T08:00:00Z" });
    const current = makeDetail({
      ...makeJob({ id: "job-child-0002", retry_of_job_id: parent.id, retry_count: 1, retry_child_count: 0 }),
      retry_parent_status: "FAILED",
    });
    vi.mocked(backgroundJobService.getJobDetail).mockResolvedValue(current);
    vi.mocked(backgroundJobService.getResourceJobs).mockResolvedValue([parent, current]);

    renderWithQuery(<JobDetailView jobId={current.id} retryAccepted={false} />);

    expect((await screen.findAllByText(/Retry 1 ·/)).length).toBeGreaterThan(0);
    expect(screen.getByText("EMBEDDING_PROVIDER_ERROR")).toBeInTheDocument();
    expect(screen.getByText("Dịch vụ embedding hiện không thể xử lý yêu cầu.")).toBeInTheDocument();
    expect(screen.queryByText(/storage_path|bucket|claim_token|source_path/i)).not.toBeInTheDocument();
  });

  it("confirms retry, disables duplicate submission, and opens the accepted child", async () => {
    const failed = makeDetail();
    const childResult: JobRetryResponse = {
      parent_job_id: failed.id,
      child_job_id: "job-child-0002",
      status: "PENDING",
      job_type: "KNOWLEDGE_INDEX",
      resource_id: failed.resource_id,
      document_version: 2,
      retry_count: 1,
      message: "Tác vụ retry đã được tiếp nhận và đang chờ thực thi.",
    };
    vi.mocked(backgroundJobService.getJobDetail).mockResolvedValue(failed);
    vi.mocked(backgroundJobService.getResourceJobs).mockResolvedValue([failed]);
    vi.mocked(backgroundJobService.getJobs).mockResolvedValue(makeList([failed]));
    vi.mocked(backgroundJobService.retryJob).mockImplementation(
      () => new Promise((resolve) => setTimeout(() => resolve(childResult), 20)),
    );

    renderWithQuery(<JobDetailView jobId={failed.id} retryAccepted={false} />);
    fireEvent.click(await screen.findByRole("button", { name: "Thử lại" }));
    const dialog = await screen.findByRole("dialog", { name: "Xác nhận retry indexing" });
    expect(within(dialog).getByText(/phiên bản/)).toBeInTheDocument();
    expect(within(dialog).getByText(/attempt cũ được giữ nguyên/i)).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: "Hủy" }));
    expect(backgroundJobService.retryJob).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Thử lại" }));
    fireEvent.click(screen.getByRole("button", { name: "Xác nhận retry" }));
    await waitFor(() => expect(backgroundJobService.retryJob).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(mocks.push).toHaveBeenCalledWith("/jobs/job-child-0002?accepted=1"));
    expect(backgroundJobService.retryJob).toHaveBeenCalledWith("workspace-a", failed.id);
  });

  it("shows Manager read-only detail and does not render the retry action", async () => {
    const managerWorkspace = { ...workspace, role: "MANAGER" as UserRole };
    mocks.auth.mockReturnValue({ activeWorkspace: managerWorkspace });
    const failed = makeDetail();
    vi.mocked(backgroundJobService.getJobDetail).mockResolvedValue(failed);
    vi.mocked(backgroundJobService.getResourceJobs).mockResolvedValue([failed]);

    renderWithQuery(<JobDetailView jobId={failed.id} retryAccepted={false} />);

    await screen.findAllByText("Return policy");
    expect(screen.queryByRole("button", { name: "Thử lại" })).not.toBeInTheDocument();
  });

  it("shows Background Jobs navigation to managers and hides it from agents", () => {
    mocks.auth.mockReturnValue({
      user: { id: "user-1", email: "user@example.com", full_name: "Test User" },
      workspaces: [workspace],
      activeWorkspace: { ...workspace, role: "MANAGER" as UserRole },
      isLoading: false,
      logout: vi.fn(),
      selectWorkspace: vi.fn(),
    });
    const view = render(<AppShell><div>Dashboard content</div></AppShell>);
    expect(screen.getByRole("link", { name: "Background Jobs" })).toHaveAttribute("href", "/jobs");
    view.unmount();

    mocks.auth.mockReturnValue({
      user: { id: "user-1", email: "user@example.com", full_name: "Test User" },
      workspaces: [workspace],
      activeWorkspace: { ...workspace, role: "AGENT" as UserRole },
      isLoading: false,
      logout: vi.fn(),
      selectWorkspace: vi.fn(),
    });
    render(<AppShell><div>Dashboard content</div></AppShell>);
    expect(screen.queryByRole("link", { name: "Background Jobs" })).not.toBeInTheDocument();
  });
});
