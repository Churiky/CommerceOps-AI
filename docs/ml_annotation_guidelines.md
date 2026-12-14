# ML Annotation Guidelines — CommerceOps AI

## 1. Ticket Classification (9 Categories)

| Category | Định nghĩa | Ví dụ tích cực | Ví dụ loại trừ |
|---|---|---|---|
| `ORDER_STATUS` | Hỏi trạng thái xử lý, xác nhận đơn, mã vận đơn | "Kiểm tra giúp mình đơn ORD-123 đang ở trạng thái nào?" | "Phí ship về Hà Nội bao nhiêu?" (`SHIPPING`) |
| `SHIPPING` | Thời gian giao, phí ship, shipper, chậm giao | "Đặt 5 ngày rồi shipper chưa giao tới" | "Hàng mở ra bị vỡ màn hình" (`PRODUCT_DEFECT`) |
| `PRODUCT_INQUIRY` | Hỏi thông số, size, màu sắc, thành phần, còn hàng | "Áo này còn size M màu đen không?" | "Sản phẩm giao nhầm size" (`PRODUCT_DEFECT` / `RETURN_REFUND`) |
| `PAYMENT` | Thanh toán, chuyển khoản, COD, hóa đơn, trừ tiền | "Mình đã chuyển khoản nhưng đơn vẫn báo chưa thanh toán" | "Bao giờ shop hoàn tiền vào thẻ?" (`RETURN_REFUND`) |
| `CANCELLATION` | Yêu cầu hủy đơn trước khi giao hoàn tất | "Cho mình hủy đơn vừa đặt nhầm địa chỉ" | "Đã nhận hàng nhưng không ưng muốn trả" (`RETURN_REFUND`) |
| `RETURN_REFUND` | Đổi trả hàng, hoàn tiền, bảo hành | "Shop hỗ trợ đổi size hoặc hoàn tiền giúp mình" | "Hủy đơn chưa giao" (`CANCELLATION`) |
| `PRODUCT_DEFECT` | Hàng lỗi, hỏng, vỡ, thiếu phụ kiện, giao sai mẫu | "Tai nghe nhận về một bên không nghe được" | "Nhân viên tư vấn trả lời cộc lốc" (`COMPLAINT`) |
| `COMPLAINT` | Phàn nàn thái độ, chất lượng dịch vụ tổng thể | "Dịch vụ quá tệ, nhắn tin 2 ngày không ai trả lời" | "Hỏi giá sản phẩm" (`PRODUCT_INQUIRY`) |
| `OTHER` | Lời cảm ơn, tin nhắn ngoài phạm vi 8 nhóm trên | "Cảm ơn shop đã hỗ trợ nhanh nhé" | Mọi yêu cầu nghiệp vụ rõ ràng ở trên |

## 2. Sentiment Analysis (3 Labels)
- `POSITIVE`: Hài lòng, khen ngợi sản phẩm/dịch vụ, cảm ơn tích cực.
- `NEUTRAL`: Hỏi thông tin khách quan, trao đổi trung tính, chưa thể hiện cảm xúc rõ.
- `NEGATIVE`: Bực bội, thất vọng, phàn nàn, yêu cầu gấp do sự cố.
*(Lưu ý: Không gán nhãn tự động bằng heuristic làm gold truth; mọi mẫu trong `pilot_annotation.csv` và `domain_pilot_annotation.csv` giữ `PENDING_ANNOTATION` cho đến khi người thật xác nhận.)*
