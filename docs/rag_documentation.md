# CommerceOps AI — RAG & Knowledge Base Documentation (Week 5)

## 1. Kiến trúc tổng quan
- **Embedding Model:** Google Gemini Embedding 1 (`gemini-embedding-001`), vector dimension thực tế **3072** (đã xác minh trực tiếp qua Gemini API `v1beta`).
- **Generation Model:** `gemini-2.5-flash` (`generateContent`), tách biệt hoàn toàn với embedding model.
- **Vector Store:** Neon Cloud PostgreSQL + `pgvector 0.8.7` (`knowledge_chunks.embedding VECTOR(3072)`).
- **Similarity Metric:** Cosine distance (`<=>`) chuyển đổi sang cosine similarity `1 - distance`. Ngưỡng mặc định sau evaluation: `RAG_SIMILARITY_THRESHOLD = 0.65`, `TOP_K = 5`.
- **Background Processing:** `FastAPI BackgroundTasks` + bảng `background_jobs` trong PostgreSQL (không Redis, không Celery, không Docker).

## 2. Database Schema (Migration `0004_knowledge_base_rag`)
- `knowledge_documents`: metadata tài liệu, SHA-256 `checksum`, `version`, `is_active_version`, `status` (`PENDING`, `PROCESSING`, `INDEXED`, `FAILED`, `DELETED`), `storage_provider`, `source_path`.
- `knowledge_chunks`: `organization_id`, `document_id` (FK composite `(document_id, organization_id)`), `document_version`, `heading`, `content`, `content_hash`, `embedding VECTOR(3072)`, `embedding_model`, `embedding_dimension`, `metadata`.
- `background_jobs`: theo dõi `PENDING`, `RUNNING`, `COMPLETED`, `FAILED`, `retry_count`, `error_message`.
- `ai_suggestions`: lưu bản nháp trả lời RAG, `source_references` (citations thật từ DB), `status` (`GENERATED`, `ACCEPTED`, `EDITED`, `REJECTED`, `NO_RELEVANT_CONTEXT`), `approved_by`, `approved_at`.

## 3. Document Ingestion & Storage
- **Định dạng hỗ trợ:** `.md`, `.txt`, `.pdf` (`pypdf`), `.docx` (`python-docx`), giới hạn 10 MB, chống path traversal, từ chối file rỗng hoặc PDF scan không có text.
- **Chunking:** Paragraph-aware chunking giữ nguyên dấu tiếng Việt, giữ heading Markdown và chia theo ngưỡng từ (~280 từ/chunk, overlap ~50 từ).
- **Idempotency & Versioning:** Kiểm tra SHA-256 `checksum` theo `organization_id` để không gọi Gemini Embedding trùng lặp; khi nội dung thay đổi sẽ tạo `version + 1` và chỉ chuyển `is_active_version` sau khi index xong.
- **Storage Provider (`backend/app/services/storage_provider.py`):** Tách biệt khỏi Neon DB. Hỗ trợ `LocalDevStorageProvider` cho development và `S3CompatibleStorageProvider` cho Cloudflare R2 / S3 (đang chờ cấu hình credentials cloud cho production uploads).

## 4. Security, Prompt Injection & Human-in-the-loop
- Mọi truy vấn vector đều lọc `organization_id` trực tiếp trong SQL.
- Internal notes (`is_internal=True`) của nhân viên không bao giờ được đưa vào prompt gửi Gemini.
- Nội dung tài liệu truy xuất được bọc trong `<retrieved_policy_data>` với chỉ thị hệ thống không thực thi lệnh bên trong.
- Citations (`document_id`, `chunk_id`, `filename`, `heading`, `page_number`) được backend tạo trực tiếp từ kết quả truy vấn DB; LLM không tự sinh ID.
- Nhân viên phải `ACCEPT`, `EDIT`, hoặc `REJECT` trước khi sử dụng; hệ thống không tự động gửi tin nhắn ra ngoài.
