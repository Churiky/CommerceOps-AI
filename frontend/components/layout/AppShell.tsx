"use client";

import {
  BarChart3,
  BookOpen,
  Building2,
  Clock,
  GitBranch,
  Inbox,
  LayoutDashboard,
  ListChecks,
  LogOut,
  Menu,
  Package,
  ShoppingCart,
  Upload,
  Users,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";

import { useAuth } from "@/components/providers/AppProviders";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Tổng quan", icon: LayoutDashboard },
  { href: "/analytics", label: "Phân tích vận hành", icon: BarChart3 },
  { href: "/sla", label: "SLA Monitoring", icon: Clock },
  { href: "/routing", label: "Smart Routing", icon: GitBranch },
  { href: "/tickets", label: "Tickets", icon: Inbox },
  { href: "/customers", label: "Khách hàng", icon: Users },
  { href: "/products", label: "Sản phẩm", icon: Package },
  { href: "/orders", label: "Đơn hàng", icon: ShoppingCart },
  { href: "/knowledge", label: "Knowledge Base", icon: BookOpen },
  { href: "/jobs", label: "Background Jobs", icon: ListChecks },
  { href: "/imports", label: "Import CSV", icon: Upload },
];

export function AppShell({ children }: { children: ReactNode }) {
  const { user, workspaces, activeWorkspace, isLoading, selectWorkspace, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (!isLoading && !user) {
      router.replace("/login");
    }
  }, [isLoading, user, router]);

  if (isLoading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50">
        <div className="space-y-2 text-center">
          <div className="h-6 w-36 animate-pulse rounded bg-slate-200 mx-auto" />
          <p className="text-xs text-slate-500">Đang tải phiên làm việc...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-30 w-60 border-r border-slate-200 bg-white transition-transform duration-150 lg:static lg:translate-x-0 ${
          mobileOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-14 items-center justify-between border-b border-slate-200 px-4">
          <Link href="/dashboard" className="flex items-center gap-2 font-semibold text-slate-900">
            <span className="flex h-7 w-7 items-center justify-center rounded-md bg-indigo-600 text-xs font-bold text-white">
              CO
            </span>
            <span className="text-sm tracking-tight">CommerceOps AI</span>
          </Link>
          <button
            type="button"
            className="rounded p-1 text-slate-500 lg:hidden"
            onClick={() => setMobileOpen(false)}
            aria-label="Close navigation"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Workspace Switcher */}
        <div className="border-b border-slate-200 p-3">
          <label className="mb-1 flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-slate-500">
            <Building2 className="h-3 w-3" /> Workspace
          </label>
          {workspaces.length > 0 ? (
            <select
              aria-label="Workspace switcher"
              value={activeWorkspace?.id || ""}
              onChange={(e) => selectWorkspace(e.target.value)}
              className="w-full rounded-md border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-sm font-medium text-slate-800 focus:border-indigo-500 focus:outline-none"
            >
              {workspaces.map((ws) => (
                <option key={ws.id} value={ws.id}>
                  {ws.name} ({ws.role})
                </option>
              ))}
            </select>
          ) : (
            <Link
              href="/workspaces"
              className="block rounded-md border border-dashed border-indigo-300 bg-indigo-50 px-2.5 py-1.5 text-xs font-medium text-indigo-700"
            >
              + Tạo Workspace đầu tiên
            </Link>
          )}
        </div>

        <nav className="space-y-1 p-3">
          {NAV_ITEMS.map((item) => {
            if (item.href === "/jobs" && activeWorkspace?.role === "AGENT") return null;
            const Icon = item.icon;
            const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-2.5 rounded-md px-2.5 py-2 text-sm font-medium transition-colors ${
                  active
                    ? "bg-indigo-50 text-indigo-700"
                    : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="absolute bottom-0 left-0 right-0 border-t border-slate-200 p-3">
          <Link
            href="/workspaces"
            className="mb-2 block rounded-md px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100"
          >
            Quản lý Workspaces
          </Link>
          <div className="flex items-center justify-between px-2.5 py-1">
            <div className="min-w-0">
              <p className="truncate text-xs font-medium text-slate-900">{user.full_name}</p>
              <p className="truncate text-[11px] text-slate-500">{user.email}</p>
            </div>
            <button
              type="button"
              onClick={() => {
                logout();
                router.push("/login");
              }}
              className="rounded p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
              title="Đăng xuất"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-slate-200 bg-white px-4 lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="text-sm font-medium text-slate-700">
              {activeWorkspace ? `${activeWorkspace.name} · ${activeWorkspace.business_type}` : "Chưa chọn Workspace"}
            </span>
          </div>
          <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
            Week 3 Core MVP
          </span>
        </header>

        <main className="flex-1 p-4 lg:p-6">{children}</main>
      </div>
    </div>
  );
}
