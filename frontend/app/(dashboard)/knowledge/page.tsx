"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { BookOpen, FileText, RefreshCw, Search, Trash2, Upload } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";

import { useAuth } from "@/components/providers/AppProviders";
import { knowledgeService } from "@/services/knowledgeService";
import type { KnowledgeDocument, KnowledgeSearchResponse } from "@/types";

const ALLOWED_EXT = [".md", ".txt", ".pdf", ".docx"];
const MAX_SIZE_BYTES = 10 * 1024 * 1024;

const STATUS_BADGE: Record<string, string> = {
  INDEXED: "bg-emerald-50 text-emerald-700 border-emerald-200",
  PROCESSING: "bg-amber-50 text-amber-700 border-amber-200",
  PENDING: "bg-slate-100 text-slate-700 border-slate-200",
  FAILED: "bg-rose-50 text-rose-700 border-rose-200",
};

export default function KnowledgeBasePage() {
  const { activeWorkspace } = useAuth();
  const queryClient = useQueryClient();
  const wsId = activeWorkspace?.id || "";
  const canManage =
    activeWorkspace?.role === "OWNER" ||
    activeWorkspace?.role === "ADMIN" ||
    activeWorkspace?.role === "MANAGER";

  const [docSearch, setDocSearch] = useState("");
  const [selectedDoc, setSelectedDoc] = useState<KnowledgeDocument | null>(null);
  const [activeJobId, setActiveJobId] = useState<string | null>(null);
  const [latestJobId, setLatestJobId] = useState<string | null>(null);
  const [uploadNotice, setUploadNotice] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [semanticQuery, setSemanticQuery] = useState("");
  const [searchResult, setSearchResult] = useState<KnowledgeSearchResponse | null>(null);

  const docsQuery = useQuery({
    queryKey: ["knowledge-docs", wsId, docSearch],
    queryFn: () => knowledgeService.listDocuments(wsId, { search: docSearch || undefined }),
    enabled: Boolean(wsId),
  });

  const jobQuery = useQuery({
    queryKey: ["knowledge-job", wsId, activeJobId],
    queryFn: () => knowledgeService.getJob(wsId, activeJobId!),
    enabled: Boolean(wsId && activeJobId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      if (status === "COMPLETED" || status === "FAILED") return false;
      return 1500;
    },
  });

  useEffect(() => {
    const job = jobQuery.data;
    if (!job) return;
    if (job.status === "COMPLETED") {
      setUploadNotice("Tài liệu đã được trích xuất, chunking và lưu vector thành công.");
      setActiveJobId(null);
      queryClient.invalidateQueries({ queryKey: ["knowledge-docs", wsId] });
    } else if (job.status === "FAILED") {
      setErrorMsg(job.error_message || "Xử lý tài liệu thất bại.");
      setActiveJobId(null);
      queryClient.invalidateQueries({ queryKey: ["knowledge-docs", wsId] });
    }
  }, [jobQuery.data, queryClient, wsId]);

  const uploadMutation = useMutation({
    mutationFn: (file: File) => knowledgeService.uploadDocument(wsId, file),
    onSuccess: (res) => {
      setErrorMsg(null);
      if (res.deduplicated) {
        setLatestJobId(null);
        setUploadNotice("Tài liệu trùng checksum đã được index trước đó (bỏ qua embedding trùng).");
      } else if (res.job) {
        setUploadNotice("Đã tải lên. Đang xử lý trích xuất & tạo Gemini Embedding...");
        setActiveJobId(res.job.id);
        setLatestJobId(res.job.id);
      } else {
        setLatestJobId(null);
      }
      queryClient.invalidateQueries({ queryKey: ["knowledge-docs", wsId] });
    },
    onError: (err: Error) => {
      setUploadNotice(null);
      setErrorMsg(err.message);
    },
  });

  const reindexMutation = useMutation({
    mutationFn: (docId: string) => knowledgeService.reindexDocument(wsId, docId),
    onSuccess: (job) => {
      setErrorMsg(null);
      setUploadNotice("Đã tạo tác vụ re-index tài liệu...");
      setActiveJobId(job.id);
      setLatestJobId(job.id);
    },
    onError: (err: Error) => setErrorMsg(err.message),
  });

  const deleteMutation = useMutation({
    mutationFn: (docId: string) => knowledgeService.deleteDocument(wsId, docId),
    onSuccess: () => {
      setSelectedDoc(null);
      queryClient.invalidateQueries({ queryKey: ["knowledge-docs", wsId] });
    },
    onError: (err: Error) => setErrorMsg(err.message),
  });

  const searchMutation = useMutation({
    mutationFn: () => knowledgeService.search(wsId, semanticQuery.trim(), 5),
    onSuccess: (res) => {
      setErrorMsg(null);
      setSearchResult(res);
    },
    onError: (err: Error) => setErrorMsg(err.message),
  });

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    const lower = file.name.toLowerCase();
    if (!ALLOWED_EXT.some((ext) => lower.endsWith(ext))) {
      setErrorMsg(`Định dạng không hỗ trợ. Chỉ chấp nhận: ${ALLOWED_EXT.join(", ")}`);
      return;
    }
    if (file.size === 0 || file.size > MAX_SIZE_BYTES) {
      setErrorMsg("File rỗng hoặc vượt quá giới hạn 10 MB.");
      return;
    }
    uploadMutation.mutate(file);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900 flex items-center gap-2">
            <BookOpen className="h-5 w-5 text-indigo-600" />
            Knowledge Base — {activeWorkspace?.name || "Workspace"}
          </h1>
          <p className="text-xs text-slate-500">
            Quản lý tài liệu chính sách, Gemini Embedding 1 (`gemini-embedding-001`) &amp; tìm kiếm ngữ nghĩa pgvector.
          </p>
        </div>
        {canManage && (
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-md bg-indigo-600 px-3 py-2 text-xs font-medium text-white hover:bg-indigo-700">
            <Upload className="h-4 w-4" />
            {uploadMutation.isPending ? "Đang tải lên..." : "Tải tài liệu (.md, .txt, .pdf, .docx)"}
            <input
              type="file"
              accept=".md,.txt,.pdf,.docx"
              onChange={handleFileChange}
              disabled={uploadMutation.isPending || !wsId}
              className="hidden"
            />
          </label>
        )}
      </div>

      {errorMsg && (
        <div className="rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
          {errorMsg}
        </div>
      )}
      {uploadNotice && (
        <div className="rounded-md border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs text-indigo-700">
          {uploadNotice}
          {jobQuery.data && ` (Trạng thái job: ${jobQuery.data.status})`}
          {latestJobId && (
            <Link href={`/jobs/${latestJobId}`} className="ml-2 inline-flex font-medium underline underline-offset-2 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500">
              Chi tiết background job
            </Link>
          )}
        </div>
      )}

      {/* Semantic Search Box */}
      <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-3">
        <h2 className="text-sm font-semibold text-slate-900">Tìm kiếm ngữ nghĩa (Semantic Search)</h2>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (semanticQuery.trim()) searchMutation.mutate();
          }}
          className="flex gap-2"
        >
          <input
            type="text"
            value={semanticQuery}
            onChange={(e) => setSemanticQuery(e.target.value)}
            placeholder="Nhập câu hỏi chính sách (vd: Đổi size trong bao nhiêu ngày?)..."
            className="flex-1 rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
          />
          <button
            type="submit"
            disabled={searchMutation.isPending || !semanticQuery.trim()}
            className="inline-flex items-center gap-1.5 rounded-md bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
          >
            <Search className="h-3.5 w-3.5" />
            {searchMutation.isPending ? "Đang tìm..." : "Tìm kiếm"}
          </button>
        </form>

        {searchResult && (
          <div className="space-y-2 pt-2 border-t border-slate-100">
            {searchResult.status === "NO_RELEVANT_CONTEXT" ? (
              <p className="text-xs text-amber-700 bg-amber-50 rounded p-2">
                Không tìm thấy đoạn chính sách nào đạt ngưỡng liên quan ({searchResult.similarity_threshold}).
              </p>
            ) : (
              searchResult.hits.map((hit) => (
                <div key={hit.chunk_id} className="rounded border border-slate-200 bg-slate-50 p-3 text-xs space-y-1">
                  <div className="flex items-center justify-between font-medium text-slate-900">
                    <span>
                      {hit.filename} {hit.heading ? `— ${hit.heading}` : ""}
                    </span>
                    <span className="rounded bg-indigo-100 px-1.5 py-0.5 text-[11px] text-indigo-800">
                      Similarity: {(hit.similarity_score * 100).toFixed(1)}%
                    </span>
                  </div>
                  <p className="text-slate-700 whitespace-pre-line">{hit.content}</p>
                </div>
              ))
            )}
          </div>
        )}
      </div>

      {/* Document List & Detail */}
      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-lg border border-slate-200 bg-white overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-200 p-3">
            <span className="text-sm font-semibold text-slate-900">
              Danh sách tài liệu ({docsQuery.data?.total ?? 0})
            </span>
            <input
              type="text"
              value={docSearch}
              onChange={(e) => setDocSearch(e.target.value)}
              placeholder="Lọc theo tên..."
              className="rounded border border-slate-300 px-2.5 py-1 text-xs"
            />
          </div>
          {docsQuery.isLoading ? (
            <div className="p-6 text-center text-xs text-slate-500">Đang tải tài liệu...</div>
          ) : !docsQuery.data?.items.length ? (
            <div className="p-6 text-center text-xs text-slate-500">
              Chưa có tài liệu nào trong workspace này.
            </div>
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 border-b border-slate-200">
                <tr>
                  <th className="px-3 py-2 font-medium">Tài liệu</th>
                  <th className="px-3 py-2 font-medium">Version</th>
                  <th className="px-3 py-2 font-medium">Chunks</th>
                  <th className="px-3 py-2 font-medium">Trạng thái</th>
                  <th className="px-3 py-2 font-medium text-right">Thao tác</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {docsQuery.data.items.map((doc) => (
                  <tr
                    key={doc.id}
                    onClick={() => setSelectedDoc(doc)}
                    className={`cursor-pointer hover:bg-slate-50 ${
                      selectedDoc?.id === doc.id ? "bg-indigo-50/40" : ""
                    }`}
                  >
                    <td className="px-3 py-2">
                      <div className="flex items-center gap-2 font-medium text-slate-900">
                        <FileText className="h-3.5 w-3.5 text-slate-400" />
                        {doc.display_name}
                      </div>
                      <div className="text-[11px] text-slate-400">
                        .{doc.file_type} · {(doc.file_size / 1024).toFixed(1)} KB
                      </div>
                    </td>
                    <td className="px-3 py-2">v{doc.version}</td>
                    <td className="px-3 py-2">{doc.chunk_count}</td>
                    <td className="px-3 py-2">
                      <span
                        className={`inline-block rounded border px-1.5 py-0.5 text-[10px] font-medium ${
                          STATUS_BADGE[doc.status] || "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {doc.status}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-right space-x-1" onClick={(e) => e.stopPropagation()}>
                      {canManage && (
                        <>
                          <button
                            type="button"
                            title="Re-index"
                            onClick={() => reindexMutation.mutate(doc.id)}
                            className="rounded p-1 text-slate-600 hover:bg-slate-100"
                          >
                            <RefreshCw className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            title="Xóa"
                            onClick={() => deleteMutation.mutate(doc.id)}
                            className="rounded p-1 text-rose-600 hover:bg-rose-50"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {/* Document Detail Panel */}
        <div className="rounded-lg border border-slate-200 bg-white p-4 space-y-2 text-xs">
          <h2 className="text-sm font-semibold text-slate-900">Chi tiết tài liệu</h2>
          {!selectedDoc ? (
            <p className="text-slate-500">Chọn một tài liệu để xem metadata và trạng thái indexing.</p>
          ) : (
            <div className="space-y-1.5">
              <div><span className="text-slate-500">Tên:</span> <span className="font-medium">{selectedDoc.display_name}</span></div>
              <div><span className="text-slate-500">Loại:</span> {selectedDoc.file_type.toUpperCase()} ({selectedDoc.mime_type})</div>
              <div><span className="text-slate-500">Version:</span> v{selectedDoc.version}</div>
              <div><span className="text-slate-500">Chunks:</span> {selectedDoc.chunk_count}</div>
              <div><span className="text-slate-500">Storage:</span> {selectedDoc.storage_provider}</div>
              <div className="break-all"><span className="text-slate-500">SHA-256:</span> {selectedDoc.checksum}</div>
              <div>
                <span className="text-slate-500">Indexed lúc:</span>{" "}
                {selectedDoc.indexed_at ? new Date(selectedDoc.indexed_at).toLocaleString("vi-VN") : "Chưa index"}
              </div>
              {selectedDoc.last_error && (
                <div className="rounded bg-rose-50 p-2 text-rose-700">{selectedDoc.last_error}</div>
              )}
              <Link
                href={`/jobs?resource_id=${encodeURIComponent(selectedDoc.id)}`}
                className="mt-3 inline-flex items-center rounded-md border border-slate-300 px-2.5 py-2 text-xs font-medium text-indigo-700 hover:bg-indigo-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
              >
                Xem jobs của tài liệu
              </Link>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
