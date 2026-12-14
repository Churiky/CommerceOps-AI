# Infrastructure — Native Cloud (No Docker)

CommerceOps AI **không sử dụng Docker** ở bất kỳ môi trường nào.
- **Frontend:** Vercel (Next.js native runtime)
- **Backend:** Render hoặc Railway (Python native runtime với `uvicorn app.main:app --host 0.0.0.0 --port $PORT`)
- **Database & Storage:** Supabase hoặc Neon (Cloud PostgreSQL + `pgvector`)

Xem hướng dẫn chi tiết tại [docs/deployment_guide.md](file:///d:/CV_Project/docs/deployment_guide.md).
