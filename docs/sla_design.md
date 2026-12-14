# SLA Design — CommerceOps AI (Week 6 Phase 2)

## 1. Mô hình SLA v1
- **Chế độ thời gian:** 24/7 elapsed time (UTC). Chưa triển khai business hours / holiday calendar.
- **Hai mục tiêu độc lập:**
  1. **First Response SLA:** Từ `ticket.created_at` đến public reply đầu tiên của `AGENT` (`sender_type == 'AGENT'` và `is_internal == False`). Bỏ qua internal notes, customer messages, system messages. `first_response_at` chỉ ghi đúng 1 lần.
  2. **Resolution SLA:** Từ `ticket.created_at` đến `ticket.resolved_at` (lần giải quyết đầu tiên; khi ticket reopen rồi resolve lại, `resolved_at` ban đầu được giữ nguyên).

## 2. Trạng thái SLA
- `NOT_APPLICABLE`: Ticket chưa có SLA snapshot (SLA tắt khi tạo hoặc ticket lịch sử chưa khởi tạo).
- `ON_TRACK`: Chưa hoàn thành, còn hạn và thời gian còn lại > 20% target.
- `AT_RISK`: Chưa hoàn thành, còn hạn và thời gian còn lại <= 20% target (`0.2 * target_minutes * 60` giây).
- `BREACHED`: Quá hạn (`now > due_at` khi chưa hoàn thành, hoặc `actual_at > due_at` sau khi hoàn thành — giữ nguyên trạng thái `BREACHED`).
- `COMPLETED`: Đã hoàn thành đúng hạn (`actual_at <= due_at`).
- `overall_status`: `BREACHED` > `AT_RISK` > `ON_TRACK` > `COMPLETED` > `NOT_APPLICABLE`.

## 3. Database & Snapshot
- Migration: `0005_sla_monitoring` (tạo `sla_configs`, thêm 5 cột SLA và 3 indexes vào `tickets`).
- Mỗi ticket snapshot `first_response_target_minutes`, `resolution_target_minutes`, `first_response_due_at`, `resolution_due_at` để thay đổi cấu hình sau này không làm biến đổi deadline ticket cũ.
- Khi đổi `priority` trên ticket có SLA, deadline được tính lại từ `ticket.created_at` theo target mới và ghi `TicketEvent(event_type="SLA_UPDATED")`.

## 4. RBAC & Giới hạn
- `OWNER`, `ADMIN`: Xem và chỉnh sửa `PUT /api/v1/workspaces/{workspace_id}/sla/config`.
- `MANAGER`: Xem config, overview, và toàn bộ ticket SLA trong workspace.
- `AGENT`: Chỉ xem SLA của ticket được gán cho mình (`/sla/tickets`, `/sla/tickets/{ticket_id}`).
- **Limitation:** SLA status được tính động khi truy vấn (không dùng Redis/Celery scheduler chạy nền liên tục); SLA v1 tính 24/7 và chưa tách chu kỳ SLA riêng cho ticket reopened.
