# CommerceOps AI — Data Directory

`data/raw/` là nguồn dữ liệu gốc **bất biến** (immutable). Mọi quá trình làm sạch, chuẩn hóa, ánh xạ workspace và sinh dữ liệu synthetic đều phải xuất ra `data/interim/`, `data/processed/`, hoặc `data/samples/`.

## 1. Nguồn dữ liệu hiện có

| ID | Dataset | Source | Identifier | License Status | Records |
|---|---|---|---|---|---|
| `hf_support_qa` | Vietnamese Customer Support QA | Hugging Face | `ura-hcmut/Vietnamese-Customer-Support-QA` | `LICENSE_REQUIRES_VERIFICATION` | 8,349 train / 1,500 test |
| `hf_ecommerce_chat` | Vietnamese Ecommerce Multi-turn Chat | Hugging Face | `5CD-AI/Vietnamese-Ecommerce-Multi-turn-Chat` | `LICENSE_REQUIRES_VERIFICATION` | 12,697 conversations |
| `hf_sentiment` | Vietnamese Comment Sentiment | Hugging Face | `minhtoan/vietnamese-comment-sentiment` | `LICENSE_REQUIRES_VERIFICATION` | 13,132 rows |
| `kaggle_olist` | Brazilian E-Commerce Public Dataset | Kaggle | `olistbr/brazilian-ecommerce` | `LICENSE_REQUIRES_VERIFICATION` | 99,441 orders / 112,650 items |

## 2. Lưu ý về chất lượng & Quyền riêng tư

- **Chưa xác minh license tự động:** Các file tải về không kèm file LICENSE cục bộ nên được gắn trạng thái `LICENSE_REQUIRES_VERIFICATION`. Cần kiểm tra trực tiếp trang nguồn trước khi phát hành thương mại.
- **PII:** `hf_sentiment` chứa `URL` Facebook và `Author` chưa ẩn danh — phải loại bỏ các cột này khi đưa vào `interim/` hoặc `processed/`.
- **Tính chân thực:** Dữ liệu Olist có nguồn gốc từ Brazil (2016–2018); khi chuyển đổi sang 3 workspace demo (`TechGear VN`, `Aura Fashion`, `GlowSkin Cosmetics`) với tên/SĐT từ `Faker("vi_VN")`, mọi bản ghi đều phải lưu metadata truy xuất nguồn gốc (lineage) và đánh dấu rõ là dữ liệu chuyển đổi/synthetic.

Chi tiết schema xem tại [data_dictionary.md](file:///d:/CV_Project/data/manifest/data_dictionary.md) và [datasets.json](file:///d:/CV_Project/data/manifest/datasets.json).
