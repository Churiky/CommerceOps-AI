"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, ArrowLeft, Clock3, RotateCcw } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { JobStatusBadge } from "@/components/jobs/JobStatusBadge";
import { formatJobDate, formatDuration, shortJobId } from "@/components/jobs/formatJob";
import { ApiError } from "@/services/apiClient";
import { backgroundJobService } from "@/services/backgroundJobService";
import type { JobDetailResponse, JobListItem } from "@/types";

const TERMINAL = new Set(["COMPLETED", "FAILED"]);

function retryErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) return "Không thể gửi yêu cầu retry. Hãy tải lại job trước khi thử lại.";
  switch (error.status) {
    case 403:
      return "Bạn không có quyền retry job này.";
    case 404:
      return "Job không còn tồn tại trong workspace hiện tại.";
    case 409:
      return "Job đã được retry hoặc không còn đủ điều kiện. Đang làm mới dữ liệu.";
    case 422:
      return error.message || "Không thể xác minh source của phiên bản tài liệu này.";
    case 503:
      return "Dịch vụ hiện chưa sẵn sàng để nhận retry. Job cũ vẫn được giữ lại.";
    default:
      return "Không thể gửi yêu cầu retry lúc này. Hãy làm mới trạng thái job.";
  }
}

function buildRetryChain(items: JobListItem[], selected: JobListItem): JobListItem[] {
  const byId = new Map(items.map((item) => [item.id, item]));
  const ancestors: JobListItem[] = [];
  let cursor = selected;
  const visited = new Set([selected.id]);
  while (cursor.retry_of_job_id) {
    const parent = byId.get(cursor.retry_of_job_id);
    if (!parent || visited.has(parent.id)) break;
    visited.add(parent.id);
    ancestors.unshift(parent);
    cursor = parent;
  }

  const descendants: JobListItem[] = [];
  cursor = selected;
  while (true) {
    const child = items.find((item) => item.retry_of_job_id === cursor.id);
    if (!child || visited.has(child.id)) break;
    visited.add(child.id);
    descendants.push(child);
    cursor = child;
  }
  return [...ancestors, selected, ...descendants];
}

export function JobDetailView({ jobId, retryAccepted }: { jobId: string; retryAccepted: boolean }) {
  const { activeWorkspace } = useAuth();
  const workspaceId = activeWorkspace?.id ?? "";
  const canRetry = activeWorkspace?.role === "OWNER" || activeWorkspace?.role === "ADMIN";
  const queryClient = useQueryClient();
  const router = useRouter();
  const [confirmOpen, setConfirmOpen] = useState(false);
  const dialogRef = useRef<HTMLDialogElement>(null);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;
    if (confirmOpen && !dialog.open) dialog.showModal();
    if (!confirmOpen && dialog.open) dialog.close();
  }, [confirmOpen]);

  const jobQuery = useQuery({
    queryKey: ["background-job-detail", workspaceId, jobId],
    queryFn: () => backgroundJobService.getJobDetail(workspaceId, jobId),
    enabled: Boolean(workspaceId && jobId),
    refetchInterval: (query) => {
      const current = query.state.data?.status;
      return current && !TERMINAL.has(current) ? 12_000 : false;
    },
  });
  const job = jobQuery.data;
  const ancestryQuery = useQuery({
    queryKey: ["background-job-ancestry", workspaceId, job?.resource_id],
    queryFn: () => backgroundJobService.getResourceJobs(workspaceId, job!.resource_id),
    enabled: Boolean(workspaceId && job?.resource_id),
    refetchInterval: (query) =>
      query.state.data?.some((item) => item.status === "PENDING" || item.status === "RUNNING")
        ? 12_000
        : false,
  });

  const retryMutation = useMutation({
    mutationFn: () => backgroundJobService.retryJob(workspaceId, jobId),
    onSuccess: async (result) => {
      setConfirmOpen(false);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["background-job-detail", workspaceId, jobId] }),
        queryClient.invalidateQueries({ queryKey: ["background-job-detail", workspaceId, result.child_job_id] }),
        queryClient.invalidateQueries({ queryKey: ["background-job-ancestry", workspaceId] }),
        queryClient.invalidateQueries({ queryKey: ["background-jobs", workspaceId] }),
        queryClient.invalidateQueries({ queryKey: ["background-jobs-summary", workspaceId] }),
      ]);
      router.push(`/jobs/${result.child_job_id}?accepted=1`);
    },
    onError: async (error) => {
      setConfirmOpen(false);
      if (error instanceof ApiError && error.status === 409) {
        await Promise.all([
          queryClient.invalidateQueries({ queryKey: ["background-job-detail", workspaceId, jobId] }),
          queryClient.invalidateQueries({ queryKey: ["background-job-ancestry", workspaceId] }),
          queryClient.invalidateQueries({ queryKey: ["background-jobs", workspaceId] }),
        ]);
      }
    },
  });

  const chain = useMemo(() => {
    if (!job || !ancestryQuery.data) return [];
    const current = ancestryQuery.data.find((item) => item.id === job.id) ?? job;
    return buildRetryChain(ancestryQuery.data, current);
  }, [ancestryQuery.data, job]);

  if (!activeWorkspace) {
    return <p className="rounded-lg border border-slate-200 bg-white p-6 text-sm text-slate-600">Vui lòng chọn workspace để xem job.</p>;
  }

  if (jobQuery.isLoading) {
    return <div className="space-y-4" role="status" aria-label="Đang tải chi tiết job"><div className="h-12 animate-pulse rounded bg-slate-200" /><div className="h-64 animate-pulse rounded-lg border border-slate-200 bg-white" /></div>;
  }

  if (jobQuery.isError || !job) {
    const status = jobQuery.error instanceof ApiError ? jobQuery.error.status : 0;
    return (
      <div className="rounded-lg border border-rose-200 bg-white p-8 text-center" role="alert">
        <h1 className="text-base font-semibold text-slate-900">{status === 403 ? "Không có quyền xem jobs" : status === 404 ? "Không tìm thấy job" : "Không tải được chi tiết job"}</h1>
        <p className="mt-2 text-sm text-slate-600">Kiểm tra workspace hiện tại hoặc thử tải lại.</p>
        <div className="mt-4 flex justify-center gap-3">
          <button type="button" onClick={() => void jobQuery.refetch()} className="rounded-md bg-indigo-600 px-3 py-2 text-sm font-medium text-white hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">Thử lại</button>
          <Link href="/jobs" className="rounded-md border border-slate-300 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50">Danh sách jobs</Link>
        </div>
      </div>
    );
  }

  const eligible =
    canRetry &&
    job.status === "FAILED" &&
    job.retry_child_count === 0 &&
    job.retry_count < 3 &&
    (job.job_type === "KNOWLEDGE_INDEX" || job.job_type === "KNOWLEDGE_REINDEX");

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <Link href="/jobs" className="inline-flex items-center gap-2 text-sm font-medium text-slate-600 hover:text-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Tất cả background jobs
      </Link>

      {retryAccepted && (
        <div role="status" className="rounded-md border border-indigo-200 bg-indigo-50 px-4 py-3 text-sm text-indigo-900">
          Yêu cầu retry đã được tiếp nhận. Job đang chờ hoặc đang thực thi; việc tiếp nhận chưa đảm bảo indexing hoàn tất.
        </div>
      )}
      {retryMutation.error && <div role="alert" className="rounded-md border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">{retryErrorMessage(retryMutation.error)}</div>}

      <section className="rounded-lg border border-slate-200 bg-white">
        <header className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-200 p-5">
          <div className="min-w-0">
            <p className="font-mono text-xs text-slate-500">Job {job.id}</p>
            <h1 className="mt-1 break-words text-xl font-semibold text-slate-900">
              {job.document_display_name || "Tài liệu không còn khả dụng"}
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              {job.job_type === "KNOWLEDGE_INDEX" ? "Index tài liệu" : "Re-index tài liệu"} · Phiên bản {job.document_version ?? "—"}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <JobStatusBadge status={job.status} />
            {eligible && (
              <button
                type="button"
                onClick={() => setConfirmOpen(true)}
                disabled={retryMutation.isPending}
                className="inline-flex min-h-10 items-center gap-2 rounded-md bg-indigo-600 px-3 text-sm font-medium text-white hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2 disabled:cursor-wait disabled:opacity-60"
              >
                <RotateCcw className="h-4 w-4" aria-hidden="true" /> Thử lại
              </button>
            )}
          </div>
        </header>

        {job.stale_suspected && (
          <div className="flex items-start gap-2 border-b border-amber-200 bg-amber-50 px-5 py-3 text-sm text-amber-900">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
            <p><strong>Cần kiểm tra hoạt động của job.</strong> Đây là cảnh báo heuristic do không có cập nhật gần đây, không xác nhận worker đã dừng.</p>
          </div>
        )}

        <dl className="grid gap-x-8 gap-y-5 p-5 sm:grid-cols-2 lg:grid-cols-3">
          <DetailValue label="Resource ID" value={job.resource_id} mono />
          <DetailValue label="Retry count" value={String(job.retry_count)} />
          <DetailValue label="Thời lượng" value={formatDuration(job.duration_seconds)} />
          <DetailValue label="Tạo lúc" value={formatJobDate(job.created_at)} />
          <DetailValue label="Bắt đầu" value={formatJobDate(job.started_at)} />
          <DetailValue label={job.status === "FAILED" ? "Kết thúc thất bại" : job.status === "COMPLETED" ? "Hoàn tất" : "Kết thúc"} value={formatJobDate(job.completed_at)} />
          <DetailValue label="Hoạt động gần nhất" value={formatJobDate(job.last_activity_at)} />
          <DetailValue label="Cập nhật lúc" value={formatJobDate(job.updated_at)} note="Thời điểm cập nhật gần nhất; không nhất thiết là chuyển trạng thái." />
          <DetailValue label="Retry cha" value={job.retry_of_job_id ? shortJobId(job.retry_of_job_id) : "Attempt gốc hoặc độc lập"} />
        </dl>
      </section>

      <section className="rounded-lg border border-slate-200 bg-white p-5">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Lịch sử retry</h2>
            <p className="mt-1 text-sm text-slate-500">Chỉ hiển thị attempt thực tế được lưu cho resource này.</p>
          </div>
          {ancestryQuery.isFetching && <span className="text-xs text-slate-500">Đang cập nhật trạng thái…</span>}
        </div>
        {ancestryQuery.isError ? (
          <p role="alert" className="mt-4 text-sm text-rose-700">Không tải được lịch sử retry. Chi tiết job hiện tại vẫn được giữ nguyên.</p>
        ) : ancestryQuery.isLoading ? (
          <div className="mt-4 h-20 animate-pulse rounded bg-slate-100" aria-label="Đang tải lịch sử retry" />
        ) : chain.length <= 1 ? (
          <p className="mt-4 rounded-md bg-slate-50 px-3 py-4 text-sm text-slate-600">Job này chưa có attempt cha hoặc con được ghi nhận.</p>
        ) : (
          <ol className="mt-4 divide-y divide-slate-200">
            {chain.map((attempt, index) => (
              <li key={attempt.id} className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0">
                <div className="flex min-w-0 items-center gap-3">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-slate-100 text-xs font-semibold tabular-nums text-slate-700">{index + 1}</span>
                  <div className="min-w-0">
                    <Link href={`/jobs/${attempt.id}`} className="font-mono text-sm font-semibold text-indigo-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">
                      {shortJobId(attempt.id)}
                    </Link>
                    <p className="text-xs text-slate-500">{attempt.retry_of_job_id ? `Retry ${attempt.retry_count}` : "Attempt gốc"} · {formatJobDate(attempt.created_at)}</p>
                  </div>
                </div>
                <div className="flex items-center gap-3"><JobStatusBadge status={attempt.status} />{attempt.id === job.id && <span className="text-xs font-medium text-slate-500">Đang xem</span>}</div>
              </li>
            ))}
          </ol>
        )}
      </section>

      {job.status === "FAILED" && (
        <section className="rounded-lg border border-rose-200 bg-white p-5">
          <h2 className="text-base font-semibold text-slate-900">Thông tin lỗi</h2>
          <p className="mt-1 text-xs text-slate-500">Chỉ hiển thị mã lỗi và thông điệp an toàn do API cung cấp.</p>
          <div className="mt-4 space-y-2">
            <DetailValue label="Error code" value={job.error_code || "INTERNAL_ERROR"} mono />
            <div>
              <dt className="text-xs font-medium text-slate-500">Thông điệp</dt>
              <dd className="mt-1 text-sm text-rose-800">{job.public_error_message || "Tác vụ không thể hoàn thành do lỗi hệ thống."}</dd>
            </div>
          </div>
        </section>
      )}

      <dialog
        ref={dialogRef}
        aria-labelledby="retry-dialog-title"
        aria-describedby="retry-dialog-description"
        onClose={() => setConfirmOpen(false)}
        className="w-[calc(100%-2rem)] max-w-lg rounded-lg border border-slate-200 bg-white p-0 text-slate-900 shadow-xl backdrop:bg-slate-950/40"
      >
        <div className="p-5">
          <h2 id="retry-dialog-title" className="text-lg font-semibold">Xác nhận retry indexing</h2>
          <p id="retry-dialog-description" className="mt-3 text-sm leading-6 text-slate-600">
            Tạo attempt mới cho <strong className="text-slate-900">{job.document_display_name || "tài liệu này"}</strong>, phiên bản <strong className="text-slate-900">v{job.document_version ?? "—"}</strong>.
            Hệ thống dùng lại source version đã lưu; attempt cũ được giữ nguyên. Việc tiếp nhận không đảm bảo indexing hoàn tất.
          </p>
          <p className="mt-3 text-xs text-slate-500">Lần thất bại hiện tại · Retry {job.retry_count} / tối đa 3</p>
          {retryMutation.isPending && <p className="mt-3 text-sm text-indigo-700" role="status"><Clock3 className="mr-1 inline h-4 w-4" />Đang gửi yêu cầu…</p>}
          <div className="mt-6 flex justify-end gap-2">
            <button type="button" onClick={() => setConfirmOpen(false)} disabled={retryMutation.isPending} className="min-h-10 rounded-md border border-slate-300 px-3 text-sm font-medium text-slate-700 hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:opacity-50">Hủy</button>
            <button type="button" onClick={() => retryMutation.mutate()} disabled={retryMutation.isPending} className="inline-flex min-h-10 items-center gap-2 rounded-md bg-indigo-600 px-3 text-sm font-medium text-white hover:bg-indigo-700 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 focus-visible:ring-offset-2 disabled:cursor-wait disabled:opacity-60">
              <RotateCcw className="h-4 w-4" aria-hidden="true" /> Xác nhận retry
            </button>
          </div>
        </div>
      </dialog>
    </div>
  );
}

function DetailValue({ label, value, mono = false, note }: { label: string; value: string; mono?: boolean; note?: string }) {
  return (
    <div className="min-w-0">
      <dt className="text-xs font-medium text-slate-500">{label}</dt>
      <dd className={`mt-1 break-words text-sm text-slate-900 ${mono ? "font-mono text-xs" : ""}`}>{value}</dd>
      {note && <p className="mt-1 text-xs text-slate-500">{note}</p>}
    </div>
  );
}
