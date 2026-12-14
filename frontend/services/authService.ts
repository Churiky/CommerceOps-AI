import { apiRequest } from "@/services/apiClient";
import type { TokenResponse, User } from "@/types";

export const authService = {
  register(payload: { email: string; password: string; full_name: string }) {
    return apiRequest<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  login(payload: { email: string; password: string }) {
    return apiRequest<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  me() {
    return apiRequest<User>("/auth/me");
  },
};
