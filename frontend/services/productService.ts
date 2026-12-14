import { apiRequest, buildQuery } from "@/services/apiClient";
import type { PaginatedList, Product } from "@/types";

export const productService = {
  list(
    workspaceId: string,
    params: { search?: string; category?: string; is_active?: boolean; page?: number; page_size?: number } = {},
  ) {
    return apiRequest<PaginatedList<Product>>(
      `/workspaces/${workspaceId}/products${buildQuery(params)}`,
    );
  },
  create(
    workspaceId: string,
    payload: { sku?: string; name: string; category?: string; price: string; currency?: string; is_active?: boolean },
  ) {
    return apiRequest<Product>(`/workspaces/${workspaceId}/products`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  update(
    workspaceId: string,
    productId: string,
    payload: Partial<{ sku: string; name: string; category: string; price: string; is_active: boolean }>,
  ) {
    return apiRequest<Product>(`/workspaces/${workspaceId}/products/${productId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
};
