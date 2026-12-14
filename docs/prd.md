# Product Requirements Document (PRD) — CommerceOps AI

## 1. Mục tiêu sản phẩm
CommerceOps AI là nền tảng SaaS hỗ trợ quản lý vận hành chăm sóc khách hàng cho các cửa hàng/doanh nghiệp thương mại điện tử vừa và nhỏ, kết hợp quản lý ticket, tra cứu đơn hàng, phân tích AI/ML (classification, sentiment, priority) và trợ lý RAG có dẫn nguồn với cơ chế Human-in-the-loop.

## 2. Workspaces & Multi-tenancy
Hệ thống hỗ trợ đa workspace, cô lập dữ liệu nghiêm ngặt theo `organization_id` tại backend và database:
- **TechGear VN:** Electronics & Technology
- **Aura Fashion:** Fashion & Apparel
- **GlowSkin Cosmetics:** Beauty & Cosmetics

Vai trò người dùng (RBAC): `OWNER`, `ADMIN`, `MANAGER`, `AGENT`.

## 3. Functional Requirements (MVP)
1. **Authentication & Workspace:** Đăng ký, đăng nhập (JWT + refresh), chuyển workspace, quản lý thành viên & phân quyền.
2. **Customer & Order Context:** CRUD khách hàng, tìm kiếm, import đơn hàng từ CSV, xem chi tiết đơn hàng/sản phẩm/thanh toán/giao nhận. LLM không được tự ý sửa đơn hàng.
3. **Ticket Management:** Tạo, lọc, tìm kiếm, phân công, cập nhật trạng thái (`OPEN`, `IN_PROGRESS`, `PENDING`, `RESOLVED`, `CLOSED`) và độ ưu tiên (`LOW`, `MEDIUM`, `HIGH`, `URGENT`), ghi nhận `ticket_events` bất biến.
4. **AI Classification, Sentiment & Priority:**
   - Phân loại ticket vào 9 nhóm (`ORDER_STATUS`, `PRODUCT_INQUIRY`, `PAYMENT`, `CANCELLATION`, `RETURN_REFUND`, `SHIPPING`, `PRODUCT_DEFECT`, `COMPLAINT`, `OTHER`) bằng TF-IDF + Scikit-learn. Đánh dấu `NEEDS_REVIEW` nếu độ tin cậy thấp.
   - Phân tích cảm xúc (`POSITIVE`, `NEUTRAL`, `NEGATIVE`).
   - Đề xuất mức độ ưu tiên kết hợp category, sentiment, trạng thái đơn hàng và SLA policy (không đồng nhất `NEGATIVE` = `URGENT`).
5. **Knowledge Base & RAG Assistant:** Upload tài liệu (MD, TXT, PDF, DOCX), xử lý nền qua FastAPI `BackgroundTasks`, chunking, embedding bằng `gemini-embedding-001`, lưu trên Cloud PostgreSQL + `pgvector`, truy xuất theo `organization_id` và sinh gợi ý trả lời có dẫn nguồn bằng Gemini API.
6. **Human-in-the-loop & Feedback:** Nhân viên kiểm tra, Accept / Edit / Reject / Regenerate gợi ý AI; không tự động gửi cho khách hàng khi chưa duyệt. Lưu feedback để đánh giá model.
7. **Operations Analytics:** Dashboard tính toán từ database: tổng ticket, trạng thái, thời gian phản hồi/xử lý trung bình, tỷ lệ vi phạm SLA, phân bố category/sentiment, hiệu suất nhân viên và tỷ lệ chấp nhận gợi ý AI.

## 4. Non-Functional Requirements
- **Security:** Hash mật khẩu (bcrypt), JWT, tenant isolation ở tầng API và DB, kiểm tra file upload, chống prompt injection (tài liệu upload không phải system prompt).
- **Low-RAM & No Docker:** Chạy trực tiếp trên Windows/native cloud, không Docker, không Redis/Celery, không PyTorch/Sentence Transformers local.
- **Reliability:** Theo dõi trạng thái `background_jobs` trong PostgreSQL (`PENDING`, `RUNNING`, `COMPLETED`, `FAILED`) và cho phép retry có kiểm soát.
