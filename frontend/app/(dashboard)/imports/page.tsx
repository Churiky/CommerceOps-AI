"use client";

import { useMutation } from "@tanstack/react-query";
import { Upload } from "lucide-react";
import { useState } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { ApiError } from "@/services/apiClient";
import { ticketService } from "@/services/ticketService";
import type { CsvEntityType, CsvImportSummary } from "@/types";

const TEMPLATE_HINTS: Record<CsvEntityType, string> = {
  customers: "Bắt buộc: full_name. Tùy chọn: external_id, customer_code, email, phone, address, city, country, source",
  products: "Bắt buộc: name, price. Tùy chọn: sku, category, currency, description, is_active, external_id",
  orders: "Bắt buộc: order_number, customer_external_id, status, total_amount. Tùy chọn: currency, order_date",
  order_items: "Bắt buộc: order_number, product_sku, quantity, unit_price",
};

export default function ImportsPage() {
  const { activeWorkspace } = useAuth();
  const [entityType, setEntityType] = useState<CsvEntityType>("customers");
  const [file, setFile] = useState<File | null>(null);
  const [summary, setSummary] = useState<CsvImportSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  const canManage = activeWorkspace?.role !== "AGENT";

  const importMutation = useMutation({
    mutationFn: ({ dryRun }: { dryRun: boolean }) =>
      ticketService.importCsv(activeWorkspace!.id, entityType, file!, dryRun),
    onSuccess: (data) => {
      setSummary(data);
      setError(null);
    },
    onError: (err) => setError(err instanceof ApiError ? err.message : "Lỗi import CSV"),
  });

  if (!canManage) {
    return (
      <div className="rounded-lg border border-amber-200 bg-amber-50 p-6 text-sm text-amber-800">
        Chỉ OWNER, ADMIN hoặc MANAGER mới có quyền import dữ liệu CSV.
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Import dữ liệu CSV</h1>
        <p className="text-sm text-slate-500">
          Kiểm tra dữ liệu (Preview) trước khi ghi vào cơ sở dữ liệu workspace. Giới hạn tối đa 2 MB / 5.000 dòng.
        </p>
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-6 space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Loại dữ liệu</label>
            <select
              aria-label="Entity type"
              value={entityType}
              onChange={(e) => {
                setEntityType(e.target.value as CsvEntityType);
                setSummary(null);
              }}
              className="w-full rounded-md border border-slate-300 px-3 py-2 text-sm"
            >
              <option value="customers">Customers</option>
              <option value="products">Products</option>
              <option value="orders">Orders</option>
              <option value="order_items">Order Items</option>
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-slate-700">Chọn file CSV (UTF-8)</label>
            <input
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => {
                const f = e.target.files?.[0] || null;
                setFile(f);
                setSummary(null);
                setError(null);
              }}
              className="w-full text-sm text-slate-600"
            />
          </div>
        </div>

        <p className="rounded bg-slate-50 px-3 py-2 text-xs text-slate-600">
          {TEMPLATE_HINTS[entityType]}
        </p>

        {file && (
          <p className="text-xs text-slate-500">
            File: <span className="font-medium text-slate-800">{file.name}</span> (
            {(file.size / 1024).toFixed(1)} KB)
          </p>
        )}

        {error && (
          <div className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
            {error}
          </div>
        )}

        <div className="flex gap-3">
          <button
            type="button"
            disabled={!file || importMutation.isPending}
            onClick={() => importMutation.mutate({ dryRun: true })}
            className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
          >
            <Upload className="h-4 w-4" /> Kiểm tra &amp; Preview
          </button>
          <button
            type="button"
            disabled={!file || importMutation.isPending}
            onClick={() => importMutation.mutate({ dryRun: false })}
            className="rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-50"
          >
            {importMutation.isPending ? "Đang xử lý..." : "Xác nhận Import"}
          </button>
        </div>
      </div>

      {summary && (
        <div className="rounded-lg border border-slate-200 bg-white p-6 space-y-4">
          <h2 className="text-sm font-semibold text-slate-900">
            Kết quả {summary.dry_run ? "Preview (chưa ghi DB)" : "Import"}
          </h2>
          <div className="grid grid-cols-4 gap-3 text-center text-sm">
            <div className="rounded bg-slate-50 p-3">
              <div className="text-xs text-slate-500">Tổng dòng</div>
              <div className="font-semibold">{summary.total_rows}</div>
            </div>
            <div className="rounded bg-emerald-50 p-3">
              <div className="text-xs text-emerald-700">Đã import</div>
              <div className="font-semibold text-emerald-800">{summary.imported_rows}</div>
            </div>
            <div className="rounded bg-amber-50 p-3">
              <div className="text-xs text-amber-700">Bỏ qua (trùng)</div>
              <div className="font-semibold text-amber-800">{summary.skipped_rows}</div>
            </div>
            <div className="rounded bg-rose-50 p-3">
              <div className="text-xs text-rose-700">Lỗi</div>
              <div className="font-semibold text-rose-800">{summary.failed_rows}</div>
            </div>
          </div>

          {summary.errors.length > 0 && (
            <div className="space-y-1">
              <p className="text-xs font-medium text-rose-700">Chi tiết lỗi:</p>
              <ul className="max-h-40 overflow-y-auto rounded border border-rose-100 bg-rose-50/50 p-2 text-xs text-rose-700">
                {summary.errors.map((e, i) => (
                  <li key={i}>
                    Dòng {e.row_number}: {e.error}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
