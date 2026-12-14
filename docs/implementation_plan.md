# Implementation Plan — CommerceOps AI (8 Weeks)

> **WEEK 2: HOÀN THÀNH — BACKEND FOUNDATION & MULTI-TENANT AUTHENTICATION**

## Hạng mục còn chờ (Cloud Storage)
- Neon Cloud PostgreSQL + `pgvector 0.8.7` đã kết nối và chạy thành công migrations `0001`–`0004`.
- Cloud Object Storage (Cloudflare R2 / S3) đang chờ cấu hình credentials (`STORAGE_PROVIDER=s3_compatible`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`) cho file upload trên production (hiện dùng `LocalDevStorageProvider` cho dev).

| Week | Milestone | Deliverables chính | Trạng thái |
|---|---|---|---|
| **1** | Product Discovery & Data Audit | Audit 4 bộ dữ liệu, `project_plan.md`, `prd.md`, `architecture.md`, `database_design.md`, `data_strategy.md`, minimal foundation | **Completed** |
| **2** | Backend Foundation | FastAPI app, SQLAlchemy 2.0 (`User`, `Organization`, `Membership`), Alembic `0001_initial_auth_workspaces`, Auth (Argon2 + JWT), Workspaces & RBAC, Pytest/HTTPX (9/9 unit tests passed) | **HOÀN THÀNH** *(chờ cấu hình Cloud PostgreSQL để chạy migration & integration tests)* |
| **3** | Full-Stack Core | Next.js + TypeScript + Tailwind + TanStack Query, Login/Register, Workspace switcher, Customers, Products, Orders, Tickets, CSV Import, Olist demo samples | **HOÀN THÀNH** *(15/15 Pytest passed, 2/2 Vitest passed, `next build` passed; migration `0002` chờ Cloud PostgreSQL)* |
| **4** | Machine Learning | Preprocessing + dedup + near-dup analysis, Sentiment TF-IDF (`Macro-F1=0.7968`), Classification exploratory weak-label baseline (`EXPERIMENTAL`), Joblib persistence, FastAPI `/classify` & `/analyze-sentiment`, Frontend Ticket Detail AI panel | **HOÀN THÀNH** *(Pipeline & Sentiment baseline hoàn thành; Classification đang ở trạng thái EXPERIMENTAL / PENDING GOLD ANNOTATION)* |
| **5** | Gemini Embedding & RAG | Gemini API (`gemini-embedding-001` 3072-dim + `gemini-2.5-flash`), Document ingestion (`BackgroundTasks`), `pgvector 0.8.7` retrieval theo tenant, Source citation, 12 policy docs ingested (27 chunks), 30-query RAG eval (`Recall@1=1.0`, `MRR=1.0`, 6/6 cross-tenant isolated) | **HOÀN THÀNH** *(Migration `0004` đã chạy trên Neon; Cloud Object Storage R2/S3 chờ credentials cho production uploads)* |
| **6** | Workflow & Analytics | Human-in-the-loop (Accept/Edit/Reject), `ticket_events`, Feedback loop, Analytics APIs & Dashboard, SLA monitoring | Pending |
| **7** | Testing & Optimization | Unit/Integration tests, Vitest + Playwright E2E, ML & RAG evaluation reports, Tenant isolation & Security review | Pending |
| **8** | Native Cloud Deployment | Production config (Vercel + Render/Railway + Supabase/Neon), GitHub Actions CI, `deployment_guide.md` verification, Portfolio assets | Pending |

**Ràng buộc xuyên suốt:** No Docker, No Redis/Celery, No PyTorch/Sentence Transformers local, Low-RAM Windows development.

## Week 6 Progress
- **Phase 1 — Analytics Foundation:** Hoàn thành (`/analytics`, 5 APIs dưới `/api/v1/workspaces/{workspace_id}/analytics/*`).
- **Phase 2 — SLA Monitoring:** Hoàn thành (`0005_sla_monitoring` đã áp dụng lên Neon PostgreSQL, `sla_configs` + 5 cột SLA trên `tickets`, `/sla` frontend, 26/26 backend tests, 5/5 frontend Vitest, 15/15 Next.js build). Chi tiết xem [sla_design.md](file:///d:/CV_Project/docs/sla_design.md).
- **Phase 3 — Smart Ticket Routing & Assignment:** Hoàn thành (`0006_smart_ticket_routing` đã áp dụng lên Neon PostgreSQL, `routing_configs`, rule-based workload/specialist routing, Suggest & Auto-assign mode, `/routing` + Ticket Inbox/Detail integration, 28/28 backend tests).
- **Phase 4 — AI Quality & Feedback Analytics + Phase 3 Hardening:** Hoàn thành (`GET /analytics/ai/performance` dùng `AiSuggestion` & `AiPrediction` không cần migration mới, tích hợp vào `/analytics`, projected workload + Membership lock + overwrite protection, 31/31 backend tests). Lưu ý: Acceptance Rate ≠ AI Accuracy; Manual Review Coverage ≠ Model Accuracy.
