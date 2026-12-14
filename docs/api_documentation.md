# API Documentation — CommerceOps AI (`/api/v1`)

## 1. System / Health
- **`GET /api/v1/health`** (Liveness)
  - `200 OK`: `{"status": "ok"}`
- **`GET /api/v1/health/ready`** (Readiness)
  - `200 OK`: `{"status": "ready", "database": "connected"}`
  - `503 Service Unavailable`: `{"status": "not_ready", "database": "not_configured" | "unreachable"}`

## 2. Authentication
- **`POST /api/v1/auth/register`**
  - Request: `{"email": "owner@techgear.vn", "password": "Password123", "full_name": "Nguyen Van A"}`
  - `201 Created`: `{"id": "<uuid>", "email": "owner@techgear.vn", "full_name": "Nguyen Van A", "is_active": true, "created_at": "..."}`
  - Errors: `409 Conflict` (email đã tồn tại), `422 Unprocessable Entity` (email/password không hợp lệ).
- **`POST /api/v1/auth/login`**
  - Request: `{"email": "owner@techgear.vn", "password": "Password123"}`
  - `200 OK`: `{"access_token": "<jwt>", "token_type": "bearer", "user": {...}}`
  - Errors: `401 Unauthorized` (sai thông tin), `403 Forbidden` (tài khoản bị khóa).
- **`GET /api/v1/auth/me`** (Bearer JWT required)
  - `200 OK`: `UserResponse` | `401 Unauthorized` (token thiếu, sai hoặc hết hạn).

## 3. Workspaces & RBAC (Bearer JWT required)
Mọi endpoint workspace kiểm tra `Membership` của `current_user` trong DB, không tin tưởng `organization_id` từ client nếu chưa xác minh quyền.

- **`POST /api/v1/workspaces`**
  - Request: `{"name": "TechGear VN", "slug": "techgear-vn", "business_type": "Electronics"}`
  - `201 Created`: Tạo `Organization` và `Membership` với role `OWNER` trong cùng transaction.
  - Errors: `409 Conflict` (slug đã tồn tại).
- **`GET /api/v1/workspaces`**
  - `200 OK`: Danh sách workspace mà `current_user` là thành viên.
- **`GET /api/v1/workspaces/{workspace_id}`** (Member any role)
  - `200 OK`: Chi tiết workspace | `403 Forbidden` (không phải thành viên).
- **`PATCH /api/v1/workspaces/{workspace_id}`** (`OWNER` hoặc `ADMIN`)
  - Request: `{"name": "...", "business_type": "..."}`
  - `200 OK`: Workspace đã cập nhật | `403 Forbidden` (`MANAGER`/`AGENT` hoặc không phải thành viên).
- **`GET /api/v1/workspaces/{workspace_id}/members`** (Member any role)
  - `200 OK`: Danh sách `WorkspaceMemberResponse` | `403 Forbidden` (không phải thành viên).

## 4. Dashboard & Core Operations (`/api/v1/workspaces/{workspace_id}/...`)
Tất cả endpoint dưới đây yêu cầu Bearer JWT + Membership hợp lệ trong `workspace_id`:

- **Dashboard:** `GET /dashboard/summary` (Any member) → trả `customers_count`, `products_count`, `orders_count`, `tickets_count`, `open_tickets_count`, `resolved_tickets_count`, `recent_tickets`.
- **Customers:**
  - `GET /customers` (Any member): hỗ trợ `search`, `source`, `sort_by`, `sort_dir`, `page`, `page_size`.
  - `POST /customers`, `PATCH /customers/{customer_id}` (`OWNER`, `ADMIN`, `MANAGER`; `AGENT` bị `403`). Trùng email/external_id → `409`.
  - `GET /customers/{customer_id}` (Any member) → `404` nếu không thuộc workspace.
- **Products:**
  - `GET /products` (Any member): hỗ trợ `search` (tên/SKU), `category`, `is_active`, `page`, `page_size`.
  - `POST /products`, `PATCH /products/{product_id}` (`OWNER`, `ADMIN`, `MANAGER`). Trùng SKU → `409`.
- **Orders:**
  - `GET /orders` (Any member): hỗ trợ `search`, `status`, `customer_id`, `date_from`, `date_to`, `sort_dir`, `page`, `page_size`.
  - `POST /orders`, `PATCH /orders/{order_id}` (`OWNER`, `ADMIN`, `MANAGER`). Kiểm tra `customer_id` và toàn bộ `product_id` thuộc cùng workspace trong 1 transaction.
  - `GET /orders/{order_id}` (Any member): trả kèm `customer` và `items`.
- **Tickets:**
  - `GET /tickets` (Any member): hỗ trợ `search`, `status`, `priority`, `assigned_user_id`, `customer_id`, `sort_by`, `sort_dir`, `page`, `page_size`.
  - `POST /tickets` (Any member): tạo ticket + `TICKET_CREATED` event.
  - `GET /tickets/{ticket_id}` (Any member): trả kèm `customer`, `order`, `messages`, `events`.
  - `PATCH /tickets/{ticket_id}` (`OWNER`, `ADMIN`, `MANAGER` sửa mọi ticket; `AGENT` chỉ sửa ticket được assign cho mình, else `403`).
  - `POST /tickets/{ticket_id}/assign` (`OWNER`, `ADMIN`, `MANAGER`): kiểm tra assignee thuộc workspace (`400` nếu ngoài workspace).
  - `GET/POST /tickets/{ticket_id}/messages` & `GET /tickets/{ticket_id}/events` (Any member): hỗ trợ `is_internal` note và ghi nhận `ticket_events`.
- **CSV Import:**
  - `POST /imports/csv?entity_type={customers|products|orders|order_items}&dry_run={true|false}` (`OWNER`, `ADMIN`, `MANAGER`): giới hạn 2 MB / 5.000 dòng, trả preview và lỗi từng dòng.

## 5. AI/ML Inference & Review (`/api/v1/workspaces/{workspace_id}/tickets/{ticket_id}/...`)
- `POST /classify` (Any member): Chạy TF-IDF Ticket Classification (Joblib), lưu vào `ai_predictions`; trả `503` nếu artifact chưa sẵn sàng.
- `POST /analyze-sentiment` (Any member): Chạy TF-IDF Sentiment Analysis (Joblib), lưu vào `ai_predictions`.
- `POST /analyze` (Any member): Chạy cả Classification và Sentiment.
- `PATCH /ai-review` (Any member; `AGENT` chỉ trên ticket được assign): Chỉnh sửa thủ công `category` / `sentiment`, ghi `manual_reviewed=True` và khóa không cho AI tự động ghi đè ở các lần chạy sau.
- `GET /predictions` (Any member): Lịch sử `ai_predictions` của ticket.
