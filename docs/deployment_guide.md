# Deployment Guide — CommerceOps AI (Native Cloud, No Docker)

Tài liệu hướng dẫn triển khai thủ công lên Internet bằng native runtime của từng nền tảng (không sử dụng Docker).

## 1. Chuẩn bị GitHub Repository
Đẩy mã nguồn lên GitHub, đảm bảo `.gitignore` loại trừ `.env`, `.venv/`, `node_modules/`, `.next/`, `data/raw/`.

## 2. Chuẩn bị Cloud PostgreSQL & Object Storage
1. Tạo database **Neon PostgreSQL** và bật extension `pgvector` bằng `CREATE EXTENSION IF NOT EXISTS vector;`.
2. Lấy `DATABASE_URL` (chế độ SSL `sslmode=require`).
3. Production document uploads hiện chưa sẵn sàng: S3/R2 provider trong source chưa có client runtime; LocalDevStorage chỉ dành cho development. Hoàn thiện và kiểm thử provider trước khi bật Knowledge Base uploads trên production.

## 3. Deploy Backend (Render hoặc Railway)
1. Tạo Web Service mới kết nối tới GitHub repo, đặt **Root Directory** là `backend`.
2. **Runtime:** Python 3 native (không chọn Docker).
3. **Build Command:** `pip install -r requirements.txt`
4. **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Cấu hình Environment Variables: `APP_ENV=production` (hoặc `ENVIRONMENT=production`), `DATABASE_URL`, `JWT_SECRET_KEY`, `GEMINI_API_KEY`, `GEMINI_EMBEDDING_MODEL=gemini-embedding-001`, `GEMINI_EMBEDDING_DIMENSION=3072`, `GEMINI_GENERATION_MODEL`, `CORS_ORIGINS=https://<your-vercel-domain>`. Không bật Knowledge Base uploads trên production cho đến khi S3/R2 provider hoàn thiện.
6. Chạy Alembic migrations (từ local hoặc shell của hosting): `alembic upgrade head`.

## 4. Deploy Frontend (Vercel)
1. Import GitHub repo vào **Vercel**, đặt **Root Directory** là `frontend`.
2. Framework Preset: **Next.js**.
3. Cấu hình Environment Variable: `NEXT_PUBLIC_API_URL=https://<your-backend-domain>/api/v1`.
4. Deploy và kiểm tra lại `CORS_ORIGINS` ở backend khớp với domain Vercel.

## 5. Kiểm tra sau triển khai (Checklist)
1. `GET https://<backend>/api/v1/health` trả về HTTP 200.
2. Đăng ký/đăng nhập user và chuyển workspace hoạt động.
3. Kiểm tra Gemini Embedding 1 & Generation hoạt động (không rò rỉ key ra frontend).
4. Kiểm tra tenant isolation giữa 2 workspace khác nhau.
