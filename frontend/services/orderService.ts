import { apiRequest, buildQuery } from "@/services/apiClient";
import type { Order, OrderDetail, OrderStatus, PaginatedList } from "@/types";

export const orderService = {
  list(
    workspaceId: string,
    params: { search?: string; status?: OrderStatus | ""; customer_id?: string; page?: number; page_size?: number } = {},
  ) {
    return apiRequest<PaginatedList<Order>>(
      `/workspaces/${workspaceId}/orders${buildQuery(params)}`,
    );
  },
  get(workspaceId: string, orderId: string) {
    return apiRequest<OrderDetail>(`/workspaces/${workspaceId}/orders/${orderId}`);
  },
  updateStatus(workspaceId: string, orderId: string, status: OrderStatus) {
    return apiRequest<OrderDetail>(`/workspaces/${workspaceId}/orders/${orderId}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    });
  },
};
