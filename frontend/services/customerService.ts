import { apiRequest, buildQuery } from "@/services/apiClient";
import type { Customer, PaginatedList } from "@/types";

export const customerService = {
  list(workspaceId: string, params: { search?: string; page?: number; page_size?: number } = {}) {
    return apiRequest<PaginatedList<Customer>>(
      `/workspaces/${workspaceId}/customers${buildQuery(params)}`,
    );
  },
  get(workspaceId: string, customerId: string) {
    return apiRequest<Customer>(`/workspaces/${workspaceId}/customers/${customerId}`);
  },
  create(
    workspaceId: string,
    payload: { full_name: string; email?: string; phone?: string; city?: string; address?: string },
  ) {
    return apiRequest<Customer>(`/workspaces/${workspaceId}/customers`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  update(
    workspaceId: string,
    customerId: string,
    payload: Partial<{ full_name: string; email: string; phone: string; city: string; address: string }>,
  ) {
    return apiRequest<Customer>(`/workspaces/${workspaceId}/customers/${customerId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
};
