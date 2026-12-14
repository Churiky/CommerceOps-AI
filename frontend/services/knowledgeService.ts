import { apiRequest } from "@/services/apiClient";
import type {
  AiSuggestion,
  BackgroundJob,
  KnowledgeDocument,
  KnowledgeDocumentListResponse,
  KnowledgeSearchResponse,
  KnowledgeUploadResponse,
} from "@/types";

export const knowledgeService = {
  listDocuments: (
    workspaceId: string,
    params?: { search?: string; status?: string; page?: number; page_size?: number }
  ) => {
    const q = new URLSearchParams();
    if (params?.search) q.set("search", params.search);
    if (params?.status) q.set("status", params.status);
    if (params?.page) q.set("page", String(params.page));
    if (params?.page_size) q.set("page_size", String(params.page_size));
    const qs = q.toString();
    return apiRequest<KnowledgeDocumentListResponse>(
      `/workspaces/${workspaceId}/knowledge/documents${qs ? `?${qs}` : ""}`
    );
  },

  getDocument: (workspaceId: string, documentId: string) =>
    apiRequest<KnowledgeDocument>(
      `/workspaces/${workspaceId}/knowledge/documents/${documentId}`
    ),

  uploadDocument: (workspaceId: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiRequest<KnowledgeUploadResponse>(
      `/workspaces/${workspaceId}/knowledge/documents`,
      { method: "POST", body: formData }
    );
  },

  deleteDocument: (workspaceId: string, documentId: string) =>
    apiRequest<void>(`/workspaces/${workspaceId}/knowledge/documents/${documentId}`, {
      method: "DELETE",
    }),

  reindexDocument: (workspaceId: string, documentId: string) =>
    apiRequest<BackgroundJob>(
      `/workspaces/${workspaceId}/knowledge/documents/${documentId}/reindex`,
      { method: "POST" }
    ),

  getJob: (workspaceId: string, jobId: string) =>
    apiRequest<BackgroundJob>(`/workspaces/${workspaceId}/knowledge/jobs/${jobId}`),

  search: (workspaceId: string, query: string, topK = 5) =>
    apiRequest<KnowledgeSearchResponse>(`/workspaces/${workspaceId}/knowledge/search`, {
      method: "POST",
      body: JSON.stringify({ query, top_k: topK }),
    }),

  suggestReply: (workspaceId: string, ticketId: string, customQuery?: string) =>
    apiRequest<AiSuggestion>(
      `/workspaces/${workspaceId}/tickets/${ticketId}/suggest-reply`,
      {
        method: "POST",
        body: JSON.stringify({ custom_query: customQuery || null, top_k: 5 }),
      }
    ),

  listTicketSuggestions: (workspaceId: string, ticketId: string) =>
    apiRequest<AiSuggestion[]>(
      `/workspaces/${workspaceId}/tickets/${ticketId}/ai-suggestions`
    ),

  reviewSuggestion: (
    workspaceId: string,
    ticketId: string,
    suggestionId: string,
    payload: { action: "ACCEPT" | "EDIT" | "REJECT"; edited_content?: string }
  ) =>
    apiRequest<AiSuggestion>(
      `/workspaces/${workspaceId}/tickets/${ticketId}/ai-suggestions/${suggestionId}/review`,
      { method: "POST", body: JSON.stringify(payload) }
    ),
};
