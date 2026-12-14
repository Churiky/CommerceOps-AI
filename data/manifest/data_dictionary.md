# Data Dictionary — CommerceOps AI

Tài liệu mô tả schema thực tế của các bộ dữ liệu gốc trong `data/raw/` sau quá trình kiểm tra (audit ngày 2026-12-12).

## 1. `hf_support_qa` (`train` & `test` Parquet)

| Column | Type | Nullable | Description |
|---|---|---|---|
| `question` | `string` | No (0 nulls) | Câu hỏi/tin nhắn của khách hàng bằng tiếng Việt |
| `answer` | `string` | No (0 nulls) | Câu trả lời từ nhân viên hỗ trợ |
| `type` | `string` | No (0 nulls) | Nhóm câu hỏi (`General`, `Domain - Specific Simple`, `Domain - Specific Complex`, có sai lệch hoa/thường ở tập train) |

## 2. `hf_ecommerce_chat` (`vi_chatalpaca_cleaned.json`)

| Field | Type | Description |
|---|---|---|
| `id` | `string` | Mã hội thoại duy nhất (12,697 hội thoại) |
| `conversations` | `list[object]` | Danh sách các lượt hội thoại (`from`: `human` \| `gpt`, `value`: `string`) |

## 3. `hf_sentiment` (`vietnamese-comment-sentiment.csv`)

| Column | Nulls | Description |
|---|---|---|
| `ID` | 0 | Mã dòng (có 84 ID trùng) |
| `Title`, `Content`, `BriefContent` | 2, 5, 10291 | Nội dung bài đăng/bình luận |
| `URL`, `Author`, `Source`, `Channel` | Author: 2637 | Nguồn mạng xã hội/tin tức (chứa PII cần loại bỏ) |
| `Published Date`, `Week` | Week: 3134 | Thời gian đăng |
| `Keyword`, `Group`, `Sub`, `Keyword 2`, `Ngành` | Ngành: 4595 | Phân nhóm từ khóa/ngành |
| `Sentiment` | 0 | Nhãn cảm xúc (`Trung lập`/`neutral`, `Tích cực`/`positive`, `Tiêu cực`/`negative`) |

## 4. `kaggle_olist` (9 CSV files)

- **`olist_customers_dataset.csv`** (99,441 rows, PK: `customer_id`): `customer_id`, `customer_unique_id`, `customer_zip_code_prefix`, `customer_city`, `customer_state`.
- **`olist_orders_dataset.csv`** (99,441 rows, PK: `order_id`, FK: `customer_id`): `order_id`, `customer_id`, `order_status` (8 trạng thái, chủ yếu `delivered`: 96,478), `order_purchase_timestamp`, `order_approved_at` (160 nulls), `order_delivered_carrier_date` (1,783 nulls), `order_delivered_customer_date` (2,965 nulls), `order_estimated_delivery_date`.
- **`olist_order_items_dataset.csv`** (112,650 rows, FK: `order_id`, `product_id`, `seller_id`): `order_id`, `order_item_id`, `product_id`, `seller_id`, `shipping_limit_date`, `price`, `freight_value`.
- **`olist_order_payments_dataset.csv`** (103,886 rows, FK: `order_id`): `order_id`, `payment_sequential`, `payment_type`, `payment_installments`, `payment_value`.
- **`olist_order_reviews_dataset.csv`** (99,224 rows, FK: `order_id`): `review_id` (814 duplicates), `order_id`, `review_score`, `review_comment_title` (87,658 nulls), `review_comment_message` (58,274 nulls), `review_creation_date`, `review_answer_timestamp`.
- **`olist_products_dataset.csv`** (32,951 rows, PK: `product_id`): `product_id`, `product_category_name` (610 nulls), các chỉ số độ dài tên/mô tả, ảnh, kích thước, khối lượng.
- **`olist_sellers_dataset.csv`** (3,095 rows, PK: `seller_id`): `seller_id`, `seller_zip_code_prefix`, `seller_city`, `seller_state`.
- **`olist_geolocation_dataset.csv`** (1,000,163 rows): `geolocation_zip_code_prefix`, `geolocation_lat`, `geolocation_lng`, `geolocation_city`, `geolocation_state`.
- **`product_category_name_translation.csv`** (71 rows, PK: `product_category_name`): ánh xạ tên danh mục tiếng Bồ Đào Nha sang tiếng Anh.
