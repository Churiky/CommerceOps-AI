"use client";

import { useMutation } from "@tanstack/react-query";
import { Building2, Check, Plus } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { ApiError } from "@/services/apiClient";
import { workspaceService } from "@/services/workspaceService";

export default function WorkspacesPage() {
  const { workspaces, activeWorkspace, selectWorkspace, refreshWorkspaces } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [slug, setSlug] = useState("");
  const [businessType, setBusinessType] = useState("Electronics & Technology");
  const [error, setError] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: workspaceService.create,
    onSuccess: async (ws) => {
      await refreshWorkspaces();
      selectWorkspace(ws.id);
      router.push("/dashboard");
    },
    onError: (err) => {
      setError(err instanceof ApiError ? err.message : "Không thể tạo workspace.");
    },
  });

  function handleCreate(e: FormEvent) {
    e.preventDefault();
    setError(null);
    createMutation.mutate({ name, slug, business_type: businessType });
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Workspaces</h1>
        <p className="mt-1 text-sm text-slate-500">
          Chọn workspace bạn là thành viên hoặc tạo workspace mới.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        {workspaces.map((ws) => {
          const isActive = activeWorkspace?.id === ws.id;
          return (
            <button
              key={ws.id}
              type="button"
              onClick={() => {
                selectWorkspace(ws.id);
                router.push("/dashboard");
              }}
              className={`flex items-start justify-between rounded-lg border p-4 text-left transition-colors ${
                isActive
                  ? "border-indigo-500 bg-indigo-50/40"
                  : "border-slate-200 bg-white hover:border-slate-300"
              }`}
            >
              <div>
                <div className="flex items-center gap-2 font-medium text-slate-900">
                  <Building2 className="h-4 w-4 text-indigo-600" />
                  {ws.name}
                </div>
                <p className="mt-1 text-xs text-slate-500">
                  {ws.business_type} · Role: <span className="font-medium">{ws.role}</span>
                </p>
              </div>
              {isActive && <Check className="h-4 w-4 text-indigo-600" />}
            </button>
          );
        })}
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-6">
        <h2 className="flex items-center gap-2 text-base font-medium text-slate-900">
          <Plus className="h-4 w-4" /> Tạo Workspace mới
        </h2>
        {error && (
          <div className="mt-3 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
            {error}
          </div>
        )}
        <form onSubmit={handleCreate} className="mt-4 grid gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Tên cửa hàng</label>
            <input
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="TechGear VN"
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Slug (a-z, 0-9, -)</label>
            <input
              required
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="techgear-vn"
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Lĩnh vực</label>
            <input
              required
              value={businessType}
              onChange={(e) => setBusinessType(e.target.value)}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>
          <div className="sm:col-span-3">
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              {createMutation.isPending ? "Đang tạo..." : "Tạo Workspace"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
