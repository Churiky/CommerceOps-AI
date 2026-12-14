# Development Guide — CommerceOps AI

Hướng dẫn phát triển trực tiếp trên Windows (không dùng Docker).

## 1. Yêu cầu môi trường
- **Python:** 3.11+ (hiện tại đang dùng Python 3.15.2)
- **Node.js:** 20+ (hiện tại v22.14.0, npm 10.9.2)
- **Database:** Cloud PostgreSQL + `pgvector` (Supabase hoặc Neon) — không cần cài PostgreSQL local.

## 2. Cấu hình biến môi trường
Sao chép `.env.example` ở thư mục gốc thành `backend/.env` và `frontend/.env.local`, điền `DATABASE_URL`, `JWT_SECRET_KEY`, `GEMINI_API_KEY`, và `NEXT_PUBLIC_API_URL`. Không commit file `.env`.

## 3. Chạy Backend (FastAPI)
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Kiểm tra health endpoint: `http://localhost:8000/api/v1/health` (liveness) và `http://localhost:8000/api/v1/health/ready` (readiness).

### Chạy Alembic Migrations & Tests
```powershell
cd backend
alembic upgrade head
pytest -v
```

### Chạy Frontend Tests & Production Build
```powershell
cd frontend
npm test
npm run build
```

### Sinh dữ liệu mẫu Olist cho 3 workspace
```powershell
python data/scripts/prepare_olist_demo.py
```

## 4. Chạy Frontend (Next.js)
```powershell
cd frontend
npm install
npm run dev
```
Truy cập: `http://localhost:3000`.

## 5. Quy tắc Low-RAM
- Không cài `torch`, `sentence-transformers`, `transformers`, `redis`, `celery`.
- Luôn dùng `gemini-embedding-001` qua Gemini API và `scikit-learn` + `joblib` cho classification/sentiment.
