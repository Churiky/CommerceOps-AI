import { apiRequest, buildQuery } from "@/services/apiClient";
import type {
  JobDetailResponse,
  JobListParams,
  JobListResponse,
  JobRetryResponse,
} from "@/types";

function getJobs(workspaceId: string, params: JobListParams = {}) {
  return apiRequest<JobListResponse>(
    `/workspaces/${workspaceId}/jobs${buildQuery({ ...params })}`,
  );
}

export const backgroundJobService = {
  getJobs,

  getJobDetail(workspaceId: string, jobId: string) {
    return apiRequest<JobDetailResponse>(`/workspaces/${workspaceId}/jobs/${jobId}`);
  },

  retryJob(workspaceId: string, jobId: string) {
    return apiRequest<JobRetryResponse>(
      `/workspaces/${workspaceId}/jobs/${jobId}/retry`,
      { method: "POST" },
    );
  },

  async getResourceJobs(workspaceId: string, resourceId: string) {
    const firstPage = await getJobs(workspaceId, {
      resource_id: resourceId,
      page: 1,
      page_size: 100,
      sort_by: "created_at",
      sort_order: "asc",
    });
    if (firstPage.total_pages <= 1) return firstPage.items;

    const remainingPages = await Promise.all(
      Array.from({ length: firstPage.total_pages - 1 }, (_, index) =>
        getJobs(workspaceId, {
          resource_id: resourceId,
          page: index + 2,
          page_size: 100,
          sort_by: "created_at",
          sort_order: "asc",
        }),
      ),
    );
    return [...firstPage.items, ...remainingPages.flatMap((page) => page.items)];
  },
};
