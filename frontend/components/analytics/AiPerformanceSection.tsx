"use client";

import { Bot, Clock, Info } from "lucide-react";

import { Badge } from "@/components/ui/Badge";
import type { AiBreakdownRow, AiPerformanceResponse } from "@/types";

function fmtRate(rate: number | null, num: number, den: number): string {
  if (rate === null || den === 0) return `— (${num}/${den})`;
  return `${rate}% (${num}/${den})`;
}

export function AiPerformanceSection({
  data,
  isLoading,
  error,
}: {
  data?: AiPerformanceResponse;
  isLoading: boolean;
  error: Error | null;
}) {
  if (error) {
    return (
      <div className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
        Lỗi tải AI Quality Analytics: {error.message}
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="h-6 w-48 animate-pulse rounded bg-slate-200" />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg border border-slate-200 bg-white" />
          ))}
        </div>
      </div>
    );
  }

  if (!data) return null;

  const { summary: s, prediction_review: pr, review_time: rt } = data;
  const insufficientSample = s.reviewed_suggestions > 0 && s.reviewed_suggestions < 5;

  return (
    <section className="space-y-4 pt-2 border-t border-slate-200">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Bot className="h-5 w-5 text-indigo-600" />
          <div>
            <h2 className="text-base font-semibold text-slate-900">AI Performance &amp; Quality Analytics</h2>
            <p className="text-xs text-slate-500">{data.metric_definition}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {insufficientSample && <Badge variant="warning">Insufficient Sample (&lt; 5 reviewed)</Badge>}
          <Badge variant="neutral">
            {data.scope === "OWN" ? "Phạm vi cá nhân (OWN)" : "Toàn Workspace (ALL)"}
          </Badge>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <AiKpiCard
          title="Tổng Suggestions"
          value={String(s.total_suggestions)}
          sub={`Actionable: ${s.actionable_suggestions} · No context: ${s.no_relevant_context_count}`}
        />
        <AiKpiCard
          title="Review Rate"
          value={s.review_rate !== null ? `${s.review_rate}%` : "—"}
          sub={`${s.reviewed_suggestions} / ${s.actionable_suggestions} actionable`}
        />
        <AiKpiCard
          title="Acceptance Rate"
          value={s.acceptance_rate !== null ? `${s.acceptance_rate}%` : "—"}
          sub={`${s.accepted_suggestions} / ${s.reviewed_suggestions} reviewed`}
        />
        <AiKpiCard
          title="Edit Rate"
          value={s.edit_rate !== null ? `${s.edit_rate}%` : "—"}
          sub={`${s.edited_suggestions} / ${s.reviewed_suggestions} reviewed`}
        />
        <AiKpiCard
          title="Rejection Rate"
          value={s.rejection_rate !== null ? `${s.rejection_rate}%` : "—"}
          sub={`${s.rejected_suggestions} / ${s.reviewed_suggestions} reviewed`}
        />
        <AiKpiCard
          title="Pending Review"
          value={String(s.pending_suggestions)}
          sub="Trạng thái GENERATED"
        />
      </div>

      {s.total_suggestions === 0 && pr.total_predictions === 0 ? (
        <div className="rounded-lg border border-dashed border-slate-300 bg-white p-8 text-center text-sm text-slate-500">
          Chưa có dữ liệu AI Suggestions hoặc AI Predictions trong khoảng thời gian này.
        </div>
      ) : (
        <>
          {/* Chart 1 (Suggestion Outcomes) + Chart 4 (Prediction Review Coverage) */}
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-900">Phân bổ kết quả AI Suggestions</h3>
                <span className="text-xs text-slate-500">
                  NO_RELEVANT_CONTEXT: {s.no_relevant_context_count}
                </span>
              </div>
              {s.actionable_suggestions === 0 ? (
                <p className="text-xs text-slate-500">Chưa có actionable suggestions.</p>
              ) : (
                <div className="space-y-2.5">
                  {[
                    { label: "ACCEPTED", count: s.accepted_suggestions, color: "bg-emerald-500" },
                    { label: "EDITED", count: s.edited_suggestions, color: "bg-indigo-500" },
                    { label: "REJECTED", count: s.rejected_suggestions, color: "bg-rose-500" },
                    { label: "PENDING (GENERATED)", count: s.pending_suggestions, color: "bg-amber-400" },
                  ].map((item) => {
                    const pct = Math.round((item.count / s.actionable_suggestions) * 100);
                    return (
                      <div key={item.label} className="space-y-1">
                        <div className="flex justify-between text-xs">
                          <span className="font-medium text-slate-700">{item.label}</span>
                          <span className="text-slate-600">
                            {item.count} / {s.actionable_suggestions} ({pct}%)
                          </span>
                        </div>
                        <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                          <div className={`h-full rounded-full ${item.color}`} style={{ width: `${pct}%` }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-900">
                  Prediction Manual Review Coverage
                </h3>
                <span className="text-xs text-slate-500">Tổng: {pr.total_predictions}</span>
              </div>
              <p className="text-[11px] text-slate-500">
                Tỷ lệ bản ghi đã được nhân viên xác nhận/chỉnh sửa thủ công (không phải Model Accuracy).
              </p>
              <div className="space-y-2.5">
                {[
                  {
                    label: "Classification Review Coverage",
                    cov: pr.classification_review_coverage,
                    rev: pr.classification_reviewed_count,
                    tot: pr.total_classification_predictions,
                  },
                  {
                    label: "Sentiment Review Coverage",
                    cov: pr.sentiment_review_coverage,
                    rev: pr.sentiment_reviewed_count,
                    tot: pr.total_sentiment_predictions,
                  },
                  {
                    label: "Tổng Manual Review Coverage",
                    cov: pr.manual_review_coverage,
                    rev: pr.manually_reviewed_predictions,
                    tot: pr.total_predictions,
                  },
                ].map((row) => (
                  <div key={row.label} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="font-medium text-slate-700">{row.label}</span>
                      <span className="text-slate-600">
                        {fmtRate(row.cov, row.rev, row.tot)}
                      </span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                      <div
                        className="h-full rounded-full bg-indigo-500"
                        style={{ width: `${row.cov ?? 0}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Chart 2 (Category Breakdown) & Chart 3 (Sentiment Breakdown) */}
          <div className="grid gap-4 lg:grid-cols-2">
            <BreakdownTable title="Kết quả theo Category (metadata hiện tại)" rows={data.by_category} />
            <BreakdownTable title="Kết quả theo Sentiment (metadata hiện tại)" rows={data.by_sentiment} />
          </div>

          {/* Review Time (only when valid timestamps exist) */}
          {rt.reviewed_with_valid_timestamp_count > 0 && (
            <div className="rounded-lg border border-slate-200 bg-white p-4 flex flex-wrap items-center justify-between gap-4 text-xs">
              <div className="flex items-center gap-2 font-semibold text-slate-800">
                <Clock className="h-4 w-4 text-indigo-600" />
                <span>Thời gian Review Suggestion ({rt.reviewed_with_valid_timestamp_count} mẫu hợp lệ)</span>
              </div>
              <div className="flex flex-wrap gap-4 text-slate-600">
                <span>Trung bình: <strong>{rt.avg_review_minutes ?? "—"} phút</strong></span>
                <span>Trung vị: <strong>{rt.median_review_minutes ?? "—"} phút</strong></span>
                <span>Accepted: <strong>{rt.by_outcome.ACCEPTED ?? "—"}p</strong></span>
                <span>Edited: <strong>{rt.by_outcome.EDITED ?? "—"}p</strong></span>
                <span>Rejected: <strong>{rt.by_outcome.REJECTED ?? "—"}p</strong></span>
              </div>
            </div>
          )}
        </>
      )}

      {/* Limitations */}
      <div className="rounded-md border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600 space-y-1">
        <div className="flex items-center gap-1.5 font-medium text-slate-700">
          <Info className="h-3.5 w-3.5 text-slate-500" /> Lưu ý diễn giải số liệu
        </div>
        <ul className="list-disc pl-5 space-y-0.5">
          {data.limitations.map((lim, i) => (
            <li key={i}>{lim}</li>
          ))}
        </ul>
      </div>
    </section>
  );
}

function AiKpiCard({ title, value, sub }: { title: string; value: string; sub: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-3.5">
      <p className="text-[11px] font-medium uppercase tracking-wider text-slate-500">{title}</p>
      <p className="mt-1 text-xl font-semibold text-slate-900">{value}</p>
      <p className="mt-0.5 text-[11px] text-slate-500">{sub}</p>
    </div>
  );
}

function BreakdownTable({ title, rows }: { title: string; rows: AiBreakdownRow[] }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <h3 className="mb-3 text-sm font-semibold text-slate-900">{title}</h3>
      {rows.length === 0 ? (
        <p className="text-xs text-slate-500">Chưa có dữ liệu.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 text-slate-500 uppercase">
              <tr>
                <th className="px-2.5 py-2">Nhóm</th>
                <th className="px-2.5 py-2 text-right">Reviewed</th>
                <th className="px-2.5 py-2 text-right">Accept</th>
                <th className="px-2.5 py-2 text-right">Edit</th>
                <th className="px-2.5 py-2 text-right">Reject</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r) => (
                <tr key={r.label}>
                  <td className="px-2.5 py-2 font-medium text-slate-800">{r.label}</td>
                  <td className="px-2.5 py-2 text-right text-slate-600">{r.sample_size}</td>
                  <td className="px-2.5 py-2 text-right text-emerald-700">
                    {fmtRate(r.acceptance_rate, r.accepted, r.reviewed)}
                  </td>
                  <td className="px-2.5 py-2 text-right text-indigo-700">
                    {fmtRate(r.edit_rate, r.edited, r.reviewed)}
                  </td>
                  <td className="px-2.5 py-2 text-right text-rose-700">
                    {fmtRate(r.rejection_rate, r.rejected, r.reviewed)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
