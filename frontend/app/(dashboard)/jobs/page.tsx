"use client";

import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ArrowRight, RefreshCw, Search } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { JobStatusBadge } from "@/components/jobs/JobStatusBadge";
import { formatJobDate, formatDuration, shortJobId } from "@/components/jobs/formatJob";
import { backgroundJobService } from "@/services/backgroundJobService";
import type { JobListItem, JobListParams, JobStatus, JobType } from "@/types";

const JOB_STATUSES: JobStatus[] = ["PENDING", "RUNNING", "COMPLETED", "FAILED"];

function dateToIso(value: string, endOfDay = false): string | undefined {
  if (!value) return undefined;
  return `${value}T${endOfDay ? "23:59:59" : "00:00:00"}Z`;
}

function dateInputValue(value: string | null): string {
  return value ? value.slice(0, 10) : "";
}

function JobsDashboard() {
  const { activeWorkspace } = useAuth();
  const workspaceId = activeWorkspace?.id ?? "";
  const searchParams = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const queryString = searchParams.toString();
  const page = Math.max(1, Number(searchParams.get("page") || 1) || 1);
  const requestedPageSize = Number(searchParams.get("page_size") || 20);
  const pageSize = [10, 20, 50, 100].includes(requestedPageSize) ? requestedPageSize : 20;
  const statusValue = searchParams.get("status");
  const status = JOB_STATUSES.includes(statusValue as JobStatus) ? (statusValue as JobStatus) : undefined;
  const typeValue = searchParams.get("job_type");
  const jobType =
    typeValue === "KNOWLEDGE_INDEX" || typeValue === "KNOWLEDGE_REINDEX"
      ? (typeValue as JobType)
      : undefined;
  const resourceId = searchParams.get("resource_id") || undefined;
  const startDate = searchParams.get("start_date") || undefined;
  const endDate = searchParams.get("end_date") || undefined;
  const sortByValue = searchParams.get("sort_by");
  const sortBy: NonNullable<JobListParams["sort_by"]> =
    sortByValue === "updated_at" ||
    sortByValue === "started_at" ||
    sortByValue === "completed_at" ||
    sortByValue === "status"
      ? sortByValue
      : "created_at";
  const sortOrder = searchParams.get("sort_order") === "asc" ? "asc" : "desc";
  const [resourceDraft, setResourceDraft] = useState(resourceId || "");
  const [startDraft, setStartDraft] = useState(dateInputValue(startDate || null));
  const [endDraft, setEndDraft] = useState(dateInputValue(endDate || null));

  useEffect(() => {
    setResourceDraft(resourceId || "");
    setStartDraft(dateInputValue(startDate || null));
    setEndDraft(dateInputValue(endDate || null));
  }, [resourceId, startDate, endDate]);

  function updateUrl(values: Record<string, string | undefined>, resetPage = false) {
    const next = new URLSearchParams(queryString);
    for (const [key, value] of Object.entries(values)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    if (resetPage) next.set("page", "1");
    const query = next.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
  }

  const listParams: JobListParams = {
    status,
    job_type: jobType,
    resource_id: resourceId,
    start_date: startDate || undefined,
    end_date: endDate || undefined,
    page,
    page_size: pageSize,
    sort_by: sortBy,
    sort_order: sortOrder,
  };

  const jobsQuery = useQuery({
    queryKey: ["background-jobs", workspaceId, listParams],
    queryFn: () => backgroundJobService.getJobs(workspaceId, listParams),
    enabled: Boolean(workspaceId),
    refetchInterval: (query) =>
      query.state.data?.items.some((job) => job.status === "PENDING" || job.status === "RUNNING")
        ? 12_000
        : false,
  });

  const summaryParams = { job_type: jobType, resource_id: resourceId, start_date: startDate, end_date: endDate };
  const summaryQuery = useQuery({
    queryKey: ["background-jobs-summary", workspaceId, summaryParams],
    queryFn: async () => {
      const [all, ...counts] = await Promise.all([
        backgroundJobService.getJobs(workspaceId, { ...summaryParams, page: 1, page_size: 1 }),
        ...JOB_STATUSES.map((jobStatus) =>
          backgroundJobService.getJobs(workspaceId, {
            ...summaryParams,
            status: jobStatus,
            page: 1,
            page_size: 1,
          }),
        ),
      ]);
      return {
        total: all.total,
        pending: counts[0].total,
        running: counts[1].total,
        completed: counts[2].total,
        failed: counts[3].total,
      };
    },
    enabled: Boolean(workspaceId),
    refetchInterval: (query) =>
      query.state.data && query.state.data.pending + query.state.data.running > 0 ? 15_000 : false,
  });

  if (!activeWorkspace) {
    return (
      <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-600">
        Vui lòng chọn workspace để xem các background jobs.
      </div>
    );
  }

  const data = jobsQuery.data;
  const hasFilters = Boolean(status || jobType || resourceId || startDate || endDate);
  const rangeStart = data?.total ? (page - 1) * pageSize + 1 : 0;
  const rangeEnd = Math.min(page * pageSize, data?.total ?? 0);

  return (
    <div className="mx-auto max-w-[1440px] space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Background Jobs</h1>
          <p className="mt-1 text-sm text-slate-500">
            Theo dõi các lần lập chỉ mục trong {activeWorkspace.name}.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            void jobsQuery.refetch();
            void summaryQuery.refetch();
          }}
          disabled={jobsQuery.isFetching || summaryQuery.isFetching}
          className="inline-flex min-h-10 items-center gap-2 rounded-md border border-slate-200 bg-white px-3 text-sm font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:cursor-wait disabled:opacity-60"
        >
          <RefreshCw className={`h-4 w-4 ${jobsQuery.isFetching ? "animate-spin" : ""}`} />
          Làm mới
        </button>
      </header>

      <section aria-label="Tổng số background jobs trong workspace" className="overflow-hidden rounded-lg border border-slate-200 bg-white">
        <div className="grid grid-cols-2 divide-x divide-y divide-slate-200 sm:grid-cols-5 sm:divide-y-0">
          <SummaryValue label="Tổng jobs" value={summaryQuery.data?.total} loading={summaryQuery.isLoading} />
          <SummaryValue label="Đang chờ" value={summaryQuery.data?.pending} loading={summaryQuery.isLoading} />
          <SummaryValue label="Đang chạy" value={summaryQuery.data?.running} loading={summaryQuery.isLoading} />
          <SummaryValue label="Hoàn tất" value={summaryQuery.data?.completed} loading={summaryQuery.isLoading} />
          <SummaryValue label="Thất bại" value={summaryQuery.data?.failed} loading={summaryQuery.isLoading} />
        </div>
        {summaryQuery.isError && (
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-rose-200 bg-rose-50 px-4 py-2 text-sm text-rose-800">
            <span>Không tải được tổng quan jobs.</span>
            <button type="button" className="font-medium underline underline-offset-2" onClick={() => void summaryQuery.refetch()}>
              Thử lại
            </button>
          </div>
        )}
      </section>

      <section aria-label="Bộ lọc background jobs" className="rounded-lg border border-slate-200 bg-white p-4">
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-6">
          <label className="space-y-1 text-xs font-medium text-slate-600">
            Trạng thái
            <select
              aria-label="Lọc theo trạng thái"
              value={status || ""}
              onChange={(event) => updateUrl({ status: event.target.value || undefined }, true)}
              className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-sm text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            >
              <option value="">Tất cả trạng thái</option>
              <option value="PENDING">Đang chờ</option>
              <option value="RUNNING">Đang chạy</option>
              <option value="COMPLETED">Hoàn tất</option>
              <option value="FAILED">Thất bại</option>
            </select>
          </label>
          <label className="space-y-1 text-xs font-medium text-slate-600">
            Loại job
            <select
              aria-label="Lọc theo loại job"
              value={jobType || ""}
              onChange={(event) => updateUrl({ job_type: event.target.value || undefined }, true)}
              className="w-full rounded-md border border-slate-300 bg-white px-2.5 py-2 text-sm text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            >
              <option value="">Tất cả loại</option>
              <option value="KNOWLEDGE_INDEX">Index tài liệu</option>
              <option value="KNOWLEDGE_REINDEX">Re-index tài liệu</option>
            </select>
          </label>
          <label className="space-y-1 text-xs font-medium text-slate-600">
            Resource ID
            <input
              aria-label="Lọc theo resource ID"
              value={resourceDraft}
              onChange={(event) => setResourceDraft(event.target.value)}
              placeholder="ID tài liệu"
              className="w-full rounded-md border border-slate-300 px-2.5 py-2 text-sm text-slate-800 placeholder:text-slate-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            />
          </label>
          <label className="space-y-1 text-xs font-medium text-slate-600">
            Từ ngày
            <input
              aria-label="Từ ngày"
              type="date"
              value={startDraft}
              onChange={(event) => setStartDraft(event.target.value)}
              className="w-full rounded-md border border-slate-300 px-2.5 py-2 text-sm text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            />
          </label>
          <label className="space-y-1 text-xs font-medium text-slate-600">
            Đến ngày
            <input
              aria-label="Đến ngày"
              type="date"
              value={endDraft}
              onChange={(event) => setEndDraft(event.target.value)}
              className="w-full rounded-md border border-slate-300 px-2.5 py-2 text-sm text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            />
          </label>
          <div className="flex items-end gap-2">
            <label className="min-w-0 flex-1 space-y-1 text-xs font-medium text-slate-600">
              Sắp xếp
              <select
                aria-label="Sắp xếp jobs"
                value={`${sortBy}:${sortOrder}`}
                onChange={(event) => {
                  const [nextSort, nextOrder] = event.target.value.split(":");
                  updateUrl({ sort_by: nextSort, sort_order: nextOrder, page: "1" });
                }}
                className="w-full rounded-md border border-slate-300 bg-white px-2 py-2 text-sm text-slate-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
              >
                <option value="created_at:desc">Mới nhất</option>
                <option value="created_at:asc">Cũ nhất</option>
                <option value="updated_at:desc">Hoạt động gần đây</option>
                <option value="started_at:desc">Bắt đầu gần đây</option>
                <option value="completed_at:desc">Hoàn tất gần đây</option>
                <option value="status:asc">Theo trạng thái</option>
              </select>
            </label>
          </div>
        </div>
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-slate-500">Bộ lọc và phân trang được xử lý bởi API.</p>
          <div className="flex flex-wrap gap-2">
            <label className="sr-only" htmlFor="job-page-size">Số jobs mỗi trang</label>
            <select
              id="job-page-size"
              aria-label="Số jobs mỗi trang"
              value={pageSize}
              onChange={(event) => updateUrl({ page_size: event.target.value, page: "1" })}
              className="rounded-md border border-slate-300 bg-white px-2.5 py-2 text-sm text-slate-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            >
              {[10, 20, 50, 100].map((size) => <option key={size} value={size}>{size} / trang</option>)}
            </select>
            <button
              type="button"
              onClick={() => updateUrl({
                resource_id: resourceDraft.trim() || undefined,
                start_date: dateToIso(startDraft),
                end_date: dateToIso(endDraft, true),
              }, true)}
              className="inline-flex min-h-10 items-center gap-2 rounded-md bg-indigo-600 px-3 text-sm font-medium text-white hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2"
            >
              <Search className="h-4 w-4" /> Áp dụng lọc
            </button>
            {hasFilters && (
              <button
                type="button"
                onClick={() => {
                  setResourceDraft("");
                  setStartDraft("");
                  setEndDraft("");
                  router.replace(pathname, { scroll: false });
                }}
                className="min-h-10 rounded-md border border-slate-300 px-3 text-sm font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
              >
                Xóa lọc
              </button>
            )}
          </div>
        </div>
      </section>

      <section aria-label="Danh sách jobs" className="overflow-hidden rounded-lg border border-slate-200 bg-white">
        {jobsQuery.isLoading ? (
          <div className="space-y-3 p-5" aria-label="Đang tải danh sách jobs" role="status">
            {[0, 1, 2, 3].map((item) => <div key={item} className="h-12 animate-pulse rounded bg-slate-100" />)}
          </div>
        ) : jobsQuery.isError ? (
          <div className="p-8 text-center" role="alert">
            <p className="text-sm font-medium text-rose-800">Không tải được danh sách background jobs.</p>
            <button type="button" onClick={() => void jobsQuery.refetch()} className="mt-3 text-sm font-medium text-indigo-700 underline underline-offset-2">
              Thử tải lại
            </button>
          </div>
        ) : !data?.items.length ? (
          <div className="px-6 py-12 text-center">
            <h2 className="text-base font-semibold text-slate-900">
              {hasFilters ? "Không có job phù hợp bộ lọc" : "Chưa có background job"}
            </h2>
            <p className="mx-auto mt-2 max-w-lg text-sm text-slate-600">
              {hasFilters
                ? "Thử đổi trạng thái, khoảng ngày hoặc resource ID để tìm các lần xử lý khác."
                : "Tải lên hoặc re-index tài liệu trong Knowledge Base để theo dõi quá trình xử lý tại đây."}
            </p>
            {!hasFilters && (
              <Link href="/knowledge" className="mt-4 inline-flex items-center gap-2 rounded-md bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2">
                Mở Knowledge Base <ArrowRight className="h-4 w-4" />
              </Link>
            )}
          </div>
        ) : (
          <>
            <div className="hidden overflow-x-auto md:block">
              <table className="w-full min-w-[1040px] text-left text-sm">
                <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th scope="col" className="px-4 py-3 font-medium">Job ID</th>
                    <th scope="col" className="px-4 py-3 font-medium">Loại job</th>
                    <th scope="col" className="px-4 py-3 font-medium">Tài liệu</th>
                    <th scope="col" className="px-4 py-3 font-medium">Trạng thái</th>
                    <th scope="col" className="px-4 py-3 font-medium">Tạo lúc</th>
                    <th scope="col" className="px-4 py-3 font-medium">Thời lượng</th>
                    <th scope="col" className="px-4 py-3 font-medium">Retry</th>
                    <th scope="col" className="px-4 py-3 font-medium">Hoạt động</th>
                    <th scope="col" className="px-4 py-3 text-right font-medium">Chi tiết</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.items.map((job) => <JobTableRow key={job.id} job={job} />)}
                </tbody>
              </table>
            </div>
            <ul className="divide-y divide-slate-200 md:hidden">
              {data.items.map((job) => (
                <li key={job.id} className="space-y-3 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <Link href={`/jobs/${job.id}`} className="font-mono text-sm font-semibold text-indigo-700 underline-offset-2 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">
                      {shortJobId(job.id)}
                    </Link>
                    <JobStatusBadge status={job.status} />
                  </div>
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium text-slate-900">{job.document_display_name || "Tài liệu không còn khả dụng"}</p>
                      <p className="mt-1 text-xs text-slate-500">{job.job_type === "KNOWLEDGE_INDEX" ? "Index tài liệu" : "Re-index tài liệu"} · v{job.document_version ?? "—"}</p>
                    </div>
                    <span className="shrink-0 text-xs text-slate-600">Retry {job.retry_count}</span>
                  </div>
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                    <span>Tạo {formatJobDate(job.created_at)}</span>
                    <span>{formatDuration(job.duration_seconds)}</span>
                  </div>
                  {job.stale_suspected && <StaleNotice />}
                </li>
              ))}
            </ul>
            <footer className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 px-4 py-3">
              <p className="text-xs text-slate-600" aria-live="polite">
                {rangeStart}–{rangeEnd} / {data.total} jobs
              </p>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={page <= 1 || jobsQuery.isFetching}
                  onClick={() => updateUrl({ page: String(page - 1) })}
                  className="min-h-9 rounded-md border border-slate-300 px-3 text-sm text-slate-700 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:opacity-50"
                >
                  Trước
                </button>
                <span className="px-1 text-xs text-slate-600">Trang {data.page} / {Math.max(1, data.total_pages)}</span>
                <button
                  type="button"
                  disabled={page >= data.total_pages || jobsQuery.isFetching}
                  onClick={() => updateUrl({ page: String(page + 1) })}
                  className="min-h-9 rounded-md border border-slate-300 px-3 text-sm text-slate-700 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:opacity-50"
                >
                  Sau
                </button>
              </div>
            </footer>
          </>
        )}
      </section>
    </div>
  );
}

function SummaryValue({ label, value, loading }: { label: string; value: number | undefined; loading: boolean }) {
  return (
    <div className="px-4 py-3 sm:py-4">
      <p className="text-xs font-medium text-slate-500">{label}</p>
      {loading ? <div className="mt-2 h-7 w-12 animate-pulse rounded bg-slate-100" /> : <p className="mt-1 text-2xl font-semibold tabular-nums text-slate-900">{value ?? "—"}</p>}
    </div>
  );
}

function StaleNotice() {
  return (
    <span
      title="Đây là cảnh báo dựa trên thời gian không có cập nhật; không xác nhận worker đã dừng."
      className="inline-flex items-center gap-1.5 text-xs font-medium text-amber-800"
    >
      <AlertTriangle className="h-4 w-4" aria-hidden="true" />
      Có thể đang bị chậm
      <span className="sr-only">Cảnh báo heuristic, chưa xác nhận worker đã dừng.</span>
    </span>
  );
}

function JobTableRow({ job }: { job: JobListItem }) {
  return (
    <tr className="align-middle hover:bg-slate-50">
      <td className="whitespace-nowrap px-4 py-3">
        <Link href={`/jobs/${job.id}`} className="font-mono text-xs font-semibold text-indigo-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">
          {shortJobId(job.id)}
        </Link>
      </td>
      <td className="whitespace-nowrap px-4 py-3 text-slate-700">{job.job_type === "KNOWLEDGE_INDEX" ? "Index" : "Re-index"}</td>
      <td className="max-w-56 px-4 py-3">
        <p className="truncate font-medium text-slate-900">{job.document_display_name || "Tài liệu không còn khả dụng"}</p>
        <p className="text-xs text-slate-500">Resource {shortJobId(job.resource_id)} · v{job.document_version ?? "—"}</p>
      </td>
      <td className="px-4 py-3">
        <div className="space-y-1"><JobStatusBadge status={job.status} />{job.stale_suspected && <StaleNotice />}</div>
      </td>
      <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-600">{formatJobDate(job.created_at)}</td>
      <td className="whitespace-nowrap px-4 py-3 text-xs tabular-nums text-slate-600">{formatDuration(job.duration_seconds)}</td>
      <td className="px-4 py-3 text-sm tabular-nums text-slate-700">{job.retry_count}</td>
      <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-600">{formatJobDate(job.last_activity_at)}</td>
      <td className="px-4 py-3 text-right">
        <Link href={`/jobs/${job.id}`} className="inline-flex min-h-9 items-center gap-1 rounded px-2 text-sm font-medium text-indigo-700 hover:bg-indigo-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">
          Mở <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
      </td>
    </tr>
  );
}

export default function JobsPage() {
  return (
    <Suspense fallback={<div className="h-64 animate-pulse rounded-lg border border-slate-200 bg-white" aria-label="Đang tải jobs" />}>
      <JobsDashboard />
    </Suspense>
  );
}
