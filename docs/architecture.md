# System Architecture — CommerceOps AI

## 1. Kiến trúc tổng thể
CommerceOps AI áp dụng kiến trúc phân tách Frontend / Backend / Cloud Database, triển khai native trên cloud (không sử dụng Docker).

```text
[Next.js + TypeScript Frontend (Vercel)]
                 │ HTTPS / REST (/api/v1)
                 ▼
[FastAPI + Uvicorn Backend (Render / Railway)]
   ├── Auth & RBAC Middleware (JWT + organization_id isolation)
   ├── Core Services (Customers, Orders, Tickets, Analytics)
   ├── ML Inference Service (TF-IDF + Scikit-learn .joblib)
   ├── RAG Service (Gemini Embedding 1 + Gemini Generation)
   └── BackgroundTasks (Ingestion, Chunking, Embedding)
                 │
       ┌─────────┴──────────┐
       ▼                    ▼
[Cloud PostgreSQL + pgvector]   [Cloud Object Storage]
 (Supabase / Neon)               (Supabase Storage)
```

## 2. Quyết định kỹ thuật cốt lõi
- **Frontend:** Next.js (App Router), TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, React Hook Form, Zod.
- **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy 2.0, Alembic, Pydantic v2.
- **Database:** Cloud PostgreSQL + `pgvector` (ưu tiên Supabase để dùng chung Postgres và Storage; Neon là phương án thay thế).
- **AI/ML:**
  - Classification & Sentiment: TF-IDF + LogisticRegression / LinearSVC (Scikit-learn), lưu bằng Joblib.
  - Embeddings: **Gemini Embedding 1** (`gemini-embedding-001`) qua Gemini API. Dimension xác nhận thực tế qua API trước khi khóa schema `pgvector`.
  - Generation: Gemini generation model (`GEMINI_GENERATION_MODEL`).
- **Background Processing:** FastAPI `BackgroundTasks` kết hợp bảng `background_jobs` trong PostgreSQL để theo dõi trạng thái, hỗ trợ idempotency và retry thủ công. Không dùng Redis/Celery trong MVP.
- **Infrastructure:** Không Docker ở mọi môi trường.

## 3. Bảo mật & Multi-tenancy
- Mọi endpoint nghiệp vụ xác thực JWT (`get_current_user` trong `app/core/dependencies.py`) và kiểm tra `Membership` hợp lệ của user với `organization_id` (`get_workspace_membership`, `require_workspace_role`).
- Password được hash bằng Argon2 (`argon2-cffi`); JWT ký bằng `PyJWT` với `JWT_SECRET_KEY` từ biến môi trường (không hardcode).
- Kết nối Cloud PostgreSQL dùng SQLAlchemy 2.0 sync engine với `pool_pre_ping=True`, `pool_size=5`, `max_overflow=10`, `connect_timeout=10`.
- Truy vấn DB luôn lọc theo `organization_id`, kể cả vector similarity search trên `knowledge_chunks`.
- API keys (`GEMINI_API_KEY`, `JWT_SECRET_KEY`, `DATABASE_URL`) chỉ lưu ở backend environment variables.

## 4. Cấu trúc Backend (Week 2–4)
`backend/app/` được tổ chức theo module: `core/` (`config.py`, `database.py`, `security.py`, `dependencies.py`), `models/` (`user.py`, `organization.py`, `membership.py`, `customer.py`, `product.py`, `order.py`, `order_item.py`, `ticket.py`, `ticket_message.py`, `ticket_event.py`, `ai_prediction.py`), `schemas/`, `services/` (bao gồm `csv_import_service.py`, `dashboard_service.py`, `ai_inference_service.py` load Joblib 1 lần qua `@lru_cache`), `api/v1/`, và `migrations/` (`0001`, `0002`, `0003`).

## 5. Cấu trúc Frontend (Week 3)
`frontend/` sử dụng Next.js App Router (`app/(auth)/login`, `app/(dashboard)/{dashboard,workspaces,customers,products,orders,tickets,imports}`), `components/` (`AppShell`, `AppProviders`, `Badge`), `services/` (`apiClient.ts` đọc `NEXT_PUBLIC_API_URL`, lưu JWT tại `sessionStorage` cho MVP — có rủi ro XSS nếu không có CSP chặt ở production), và `types/`.
