import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import LoginPage from "@/app/(auth)/login/page";
import { Badge, statusVariant } from "@/components/ui/Badge";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/login",
}));

vi.mock("@/components/providers/AppProviders", () => ({
  useAuth: () => ({
    user: null,
    workspaces: [],
    activeWorkspace: null,
    isLoading: false,
    setSession: vi.fn(),
    logout: vi.fn(),
    selectWorkspace: vi.fn(),
    refreshWorkspaces: vi.fn(),
  }),
}));

describe("CommerceOps Frontend UI", () => {
  it("renders LoginPage with email, password and submit button", () => {
    render(<LoginPage />);
    expect(screen.getByText("Đăng nhập hệ thống")).toBeInTheDocument();
    expect(screen.getByLabelText("Email")).toBeInTheDocument();
    expect(screen.getByLabelText("Mật khẩu")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Đăng nhập" })).toBeInTheDocument();
  });

  it("maps ticket/order statuses to semantic Badge variants", () => {
    expect(statusVariant("OPEN")).toBe("warning");
    expect(statusVariant("RESOLVED")).toBe("success");
    expect(statusVariant("URGENT")).toBe("danger");
    render(<Badge variant="success">RESOLVED</Badge>);
    expect(screen.getByText("RESOLVED")).toBeInTheDocument();
  });
});
