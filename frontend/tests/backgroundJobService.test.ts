import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { API_BASE_URL, setStoredToken } from "@/services/apiClient";
import { backgroundJobService } from "@/services/backgroundJobService";

const responseBody = {
  items: [],
  total: 0,
  page: 1,
  page_size: 20,
  total_pages: 0,
};

describe("backgroundJobService", () => {
  const fetchMock = vi.fn<typeof fetch>();

  beforeEach(() => {
    fetchMock.mockReset();
    vi.stubGlobal("fetch", fetchMock);
    setStoredToken("test-session-token");
    fetchMock.mockResolvedValue(new Response(JSON.stringify(responseBody), { status: 200 }));
  });

  afterEach(() => {
    setStoredToken(null);
    vi.unstubAllGlobals();
  });

  it("sends all supported filters, sorting and pagination through the authenticated client", async () => {
    await backgroundJobService.getJobs("workspace-1", {
      status: "FAILED",
      job_type: "KNOWLEDGE_REINDEX",
      resource_id: "resource-1",
      start_date: "2026-12-01T00:00:00Z",
      end_date: "2026-12-14T23:59:59Z",
      page: 2,
      page_size: 50,
      sort_by: "updated_at",
      sort_order: "asc",
    });

    const [url, init] = fetchMock.mock.calls[0];
    expect(String(url)).toBe(
      `${API_BASE_URL}/workspaces/workspace-1/jobs?status=FAILED&job_type=KNOWLEDGE_REINDEX&resource_id=resource-1&start_date=2026-12-01T00%3A00%3A00Z&end_date=2026-12-14T23%3A59%3A59Z&page=2&page_size=50&sort_by=updated_at&sort_order=asc`,
    );
    expect(new Headers(init?.headers).get("Authorization")).toBe("Bearer test-session-token");
  });

  it("requests job details and posts retry without a request body", async () => {
    const retry = {
      parent_job_id: "job-1",
      child_job_id: "job-2",
      status: "PENDING",
      job_type: "KNOWLEDGE_INDEX",
      resource_id: "doc-1",
      document_version: 1,
      retry_count: 1,
      message: "Tác vụ retry đã được tiếp nhận và đang chờ thực thi.",
    };
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify({ id: "job-1" }), { status: 200 }));
    await backgroundJobService.getJobDetail("workspace-1", "job-1");
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(retry), { status: 202 }));
    await expect(backgroundJobService.retryJob("workspace-1", "job-1")).resolves.toMatchObject(retry);

    expect(fetchMock.mock.calls[0][0]).toBe(`${API_BASE_URL}/workspaces/workspace-1/jobs/job-1`);
    const [retryUrl, retryInit] = fetchMock.mock.calls[1];
    expect(retryUrl).toBe(`${API_BASE_URL}/workspaces/workspace-1/jobs/job-1/retry`);
    expect(retryInit?.method).toBe("POST");
    expect(retryInit?.body).toBeUndefined();
    expect(new Headers(retryInit?.headers).get("Authorization")).toBe("Bearer test-session-token");
  });

  it("preserves backend status codes for safe retry error handling", async () => {
    fetchMock.mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Tác vụ hiện không đủ điều kiện để thử lại." }), { status: 409 }),
    );

    await expect(backgroundJobService.retryJob("workspace-1", "job-1")).rejects.toMatchObject({
      status: 409,
      message: "Tác vụ hiện không đủ điều kiện để thử lại.",
    });
  });
});
