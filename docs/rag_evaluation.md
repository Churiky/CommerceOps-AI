# CommerceOps AI — RAG Evaluation Report (Week 5)

## 1. Initial Knowledge Base Ingestion (12 Demo Policy Files)
Thực thi qua `python -m ai.rag.ingest --all-workspaces` trên Neon PostgreSQL (`pgvector 0.8.7`, `gemini-embedding-001`, 3072 dims):

| Workspace | Tài liệu indexed | Chunks | Idempotency re-run |
|---|---:|---:|---|
| TechGear VN (`techgear-vn`) | 4 | 10 | 4 skipped, 0 API calls |
| Aura Fashion (`aura-fashion`) | 4 | 9 | 4 skipped, 0 API calls |
| GlowSkin Cosmetics (`glowskin-cosmetics`) | 4 | 8 | 4 skipped, 0 API calls |
| **Tổng cộng** | **12** | **27** | **12 skipped, 0 API calls** |

Thống kê độ dài chunk: min = `61` từ, avg = `174.0` từ, max = `249` từ.

## 2. Retrieval Evaluation (30 Queries — Neon pgvector Live)
Bộ test `ai/rag/eval_dataset.json` (10 câu/workspace), cấu hình `TOP_K = 5`, `RAG_SIMILARITY_THRESHOLD = 0.65`:

| Workspace | Queries | Recall@1 | Recall@3 | Recall@5 | MRR | Top-1 Sim Min | Top-1 Sim Avg |
|---|---:|---:|---:|---:|---:|---:|---:|
| TechGear VN | 10 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.6976 | 0.7678 |
| Aura Fashion | 10 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.7304 | 0.7749 |
| GlowSkin Cosmetics | 10 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.7248 | 0.7952 |
| **Tổng thể** | **30** | **1.0000** | **1.0000** | **1.0000** | **1.0000** | **0.6976** | **0.7793** |

*Ghi chú hiệu chỉnh ngưỡng:* Qua thử nghiệm thực tế, các câu hỏi ngoài phạm vi có cosine similarity tối đa `0.6066`, trong khi câu hỏi chính sách thật có min `0.6976`. Ngưỡng `0.65` phân tách sạch cả hai nhóm.

## 3. Cross-Tenant Isolation & No-Context Handling
- **Cross-tenant isolation (6/6 cặp chéo trên Neon DB):** `cross_tenant_leak = false` ở 100% cặp truy vấn chéo giữa 3 workspace.
- **No-context handling (3/3 câu hỏi ngoài phạm vi):** Đều trả về `NO_RELEVANT_CONTEXT` (`hits_count = 0`), không gọi Gemini Generation.
- **Live Generation & Citation Verification (3/3 mẫu đại diện):** `gemini-2.5-flash` sinh câu trả lời tiếng Việt bám sát điều khoản chính sách, `citations_verified_in_org = true` cho tất cả nguồn trích dẫn.
