# Database Design & ERD — CommerceOps AI

## 1. Tổng quan
Sử dụng Cloud PostgreSQL với extension `pgvector`. Mọi bảng nghiệp vụ đều gắn `organization_id` để đảm bảo cô lập dữ liệu đa tenant (multi-tenant isolation). Schema được quản lý qua Alembic migrations.

## 2. Sơ đồ quan hệ (ERD)

```text
organizations ──< memberships >── users
      │
      ├──< customers ──< orders ──< order_items
      │                    │
      ├──< tickets ────────┘
      │      ├──< messages
      │      ├──< ticket_events
      │      ├──< ai_predictions
      │      ├──< ai_suggestions ──< feedback
      │
      ├──< knowledge_documents ──< knowledge_chunks (pgvector)
      ├──< background_jobs
      └──< audit_logs
```

## 3. Danh sách bảng cốt lõi

| Table | Key Columns | Purpose |
|---|---|---|
| `organizations` | `id`, `name`, `slug`, `business_type`, `created_at` | Lưu thông tin workspace (TechGear VN, Aura Fashion, GlowSkin Cosmetics) |
| `users` | `id`, `email` (unique), `password_hash`, `full_name` | Tài khoản người dùng |
| `memberships` | `id`, `organization_id`, `user_id`, `role` | Phân quyền `OWNER`, `ADMIN`, `MANAGER`, `AGENT` (unique `org_id + user_id`) |
| `customers` | `id`, `organization_id`, `customer_code`, `name`, `email`, `phone` | Hồ sơ khách hàng theo workspace |
| `orders` | `id`, `organization_id`, `customer_id`, `order_code`, `status`, `total_amount`, `currency`, `order_date`, `delivery_status` | Đơn hàng gắn với khách hàng và workspace |
| `order_items` | `id`, `order_id`, `product_id`, `product_name`, `quantity`, `unit_price` | Chi tiết sản phẩm trong đơn |
| `tickets` | `id`, `organization_id`, `customer_id`, `order_id`, `assigned_user_id`, `subject`, `description`, `category`, `priority`, `sentiment`, `status`, `resolved_at` | Yêu cầu hỗ trợ khách hàng |
| `messages` | `id`, `ticket_id`, `sender_type`, `sender_id`, `content`, `is_internal` | Tin nhắn khách hàng, nhân viên và ghi chú nội bộ |
| `ticket_events` | `id`, `ticket_id`, `actor_id`, `event_type`, `metadata` (JSONB) | Lịch sử bất biến mọi thay đổi trên ticket |
| `knowledge_documents` | `id`, `organization_id`, `file_name`, `storage_path`, `status`, `checksum`, `version` | Tài liệu chính sách/FAQ của workspace |
| `knowledge_chunks` | `id`, `organization_id`, `document_id`, `chunk_index`, `content`, `embedding` (`vector(N)`), `metadata` (JSONB) | Chunk văn bản và vector `gemini-embedding-001` (dimension `N` xác nhận từ API) |
| `ai_predictions` | `id`, `organization_id`, `ticket_id`, `model_name`, `model_version`, `prediction_type`, `predicted_label`, `confidence`, `metadata` | Lưu kết quả classification/sentiment/priority |
| `ai_suggestions` | `id`, `organization_id`, `ticket_id`, `suggestion_content`, `source_references` (JSONB), `status`, `approved_by` | Gợi ý trả lời từ RAG và trạng thái duyệt |
| `feedback` | `id`, `organization_id`, `ticket_id`, `suggestion_id`, `feedback_type`, `feedback_content` | Đánh giá của nhân viên về gợi ý AI |
| `background_jobs` | `id`, `organization_id`, `job_type`, `status`, `retry_count`, `error_message`, `started_at`, `completed_at` | Theo dõi tác vụ nền FastAPI `BackgroundTasks` |
| `audit_logs` | `id`, `organization_id`, `actor_id`, `action`, `resource_type`, `resource_id`, `details` | Nhật ký bảo mật và thao tác hệ thống |

## 4. Quy tắc Index & Toàn vẹn
- Index bắt buộc trên `organization_id` ở mọi bảng tenant-scoped.
- Composite index `(organization_id, status, created_at)` cho `tickets` và `(organization_id, order_code)` cho `orders`.
- Vector index (`HNSW` hoặc `IVFFlat`) trên `knowledge_chunks.embedding` sau khi xác nhận dimension của `gemini-embedding-001`.

## 5. Triển khai thực tế (Week 2 — Alembic Migration `0001_initial_auth_workspaces`)
Đã cài đặt 3 entity nền tảng bằng SQLAlchemy 2.0 (`backend/app/models/`) và migration `backend/migrations/versions/0001_initial_auth_workspaces.py`:
- **`users`**: `id` (`UUID`, PK), `email` (`VARCHAR(255)`, unique + index), `password_hash` (`VARCHAR(255)`, Argon2), `full_name` (`VARCHAR(255)`), `is_active` (`BOOLEAN`, default `true`), `created_at`, `updated_at`.
- **`organizations`**: `id` (`UUID`, PK), `name` (`VARCHAR(255)`), `slug` (`VARCHAR(100)`, unique + index), `business_type` (`VARCHAR(100)`), `created_at`, `updated_at`.
- **`memberships`**: `id` (`UUID`, PK), `organization_id` (FK -> `organizations.id` `ON DELETE CASCADE`, indexed), `user_id` (FK -> `users.id` `ON DELETE CASCADE`, indexed), `role` (`VARCHAR(20)`, `CHECK (role IN ('OWNER', 'ADMIN', 'MANAGER', 'AGENT'))`), `UNIQUE (organization_id, user_id)`, `created_at`, `updated_at`.

## 6. Triển khai thực tế (Week 3 — Alembic Migration `0002_core_commerce_ticketing`)
Phụ thuộc `0001_initial_auth_workspaces`, bổ sung 7 bảng nghiệp vụ gắn `organization_id` (`ON DELETE RESTRICT` để bảo vệ lịch sử):
- **`customers`**: `id`, `organization_id`, `customer_code`, `full_name`, `email`, `phone`, `address`, `city`, `country`, `external_id`, `source`, `UNIQUE (organization_id, external_id)`.
- **`products`**: `id`, `organization_id`, `sku`, `name`, `description`, `category`, `price` (`NUMERIC(12,2) >= 0`), `currency`, `is_active`, `UNIQUE (organization_id, sku)`.
- **`orders`**: `id`, `organization_id`, `customer_id` (FK), `order_number`, `status` (`CHECK IN 7 statuses`), `total_amount` (`NUMERIC(14,2) >= 0`), `currency`, `order_date`, `shipped_at`, `delivered_at`, `UNIQUE (organization_id, order_number)`.
- **`order_items`**: `id`, `organization_id`, `order_id` (FK `CASCADE`), `product_id` (FK `RESTRICT`), `quantity` (`> 0`), `unit_price`, `subtotal`.
- **`tickets`**: `id`, `organization_id`, `customer_id`, `order_id` (`SET NULL`), `assigned_user_id` (`SET NULL`), `subject`, `description`, `category` (nullable, Week 4), `priority`, `sentiment` (nullable, Week 4), `status`, `created_by_user_id`, `resolved_at`.
- **`ticket_messages`**: `id`, `organization_id`, `ticket_id` (FK `CASCADE`), `sender_type` (`CUSTOMER|AGENT|SYSTEM`), `sender_user_id`, `content`, `is_internal`.
- **`ticket_events`**: `id`, `organization_id`, `ticket_id` (FK `CASCADE`), `actor_user_id`, `event_type`, `previous_value`, `new_value`, `metadata` (`JSON`).
