# CommerceOps AI

**AI-Powered Customer Support & Operations Platform** — Nền tảng SaaS hỗ trợ vận hành chăm sóc khách hàng cho doanh nghiệp thương mại điện tử, kết hợp quản lý ticket, ngữ cảnh đơn hàng, phân loại & phân tích cảm xúc (TF-IDF + Scikit-learn), và trợ lý RAG có dẫn nguồn (Gemini Embedding 1 + PostgreSQL `pgvector` + Human-in-the-loop).

## Kiến trúc & Công nghệ
- **Frontend:** Next.js, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query, React Hook Form, Zod
- **Backend:** Python, FastAPI, Uvicorn, SQLAlchemy, Alembic, Pydantic
- **Database & Vector:** Cloud PostgreSQL + `pgvector` (Supabase / Neon)
- **AI/ML:** TF-IDF + Scikit-learn (`LogisticRegression`, `LinearSVC`, `Joblib`), Gemini Embedding 1 (`gemini-embedding-001`), Gemini API
- **Infrastructure:** Native Cloud Deployment (Vercel + Render/Railway + Supabase/Neon) — **Không sử dụng Docker, Redis, Celery, PyTorch local**

## Cấu trúc thư mục
- `ai/`: Modules phân loại, sentiment, embeddings, RAG, analytics, evaluation
- `backend/`: FastAPI REST API, models, schemas, services, migrations, tests
- `frontend/`: Next.js App Router application
- `data/`: `raw/` (bất biến), `manifest/` (data dictionary & audit metadata), `interim/`, `processed/`
- `docs/`: Tài liệu kỹ thuật (`project_plan.md`, `prd.md`, `architecture.md`, `database_design.md`, `data_strategy.md`, `implementation_plan.md`, `development_guide.md`, `deployment_guide.md`)
- `infrastructure/`: Cấu hình triển khai native cloud

## Tài liệu
Xem chi tiết định hướng và lộ trình tại [docs/project_plan.md](file:///d:/CV_Project/docs/project_plan.md) và [docs/development_guide.md](file:///d:/CV_Project/docs/development_guide.md).
