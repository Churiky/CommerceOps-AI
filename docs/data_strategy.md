# Data Strategy — CommerceOps AI

## 1. Nguyên tắc dữ liệu
- `data/raw/` là nguồn gốc bất biến, không chỉnh sửa trực tiếp.
- Mọi dữ liệu chuyển đổi/synthetic xuất ra `data/interim/` và `data/processed/`, lưu kèm thông tin truy xuất nguồn gốc (data lineage: nguồn gốc, record ID gốc, script/version, workspace gán, trường synthetic).
- Xử lý tiết kiệm RAM bằng Pandas/PyArrow, đọc CSV theo chunk, chỉ chọn cột cần thiết.

## 2. Kết quả kiểm tra dữ liệu thực tế (Audit 2026-12-12)

1. **`hf_support_qa` (`ura-hcmut/Vietnamese-Customer-Support-QA`):**
   - 8,349 dòng train / 1,500 dòng test (`question`, `answer`, `type`), 0 nulls.
   - *Hạn chế:* Phần lớn nội dung hỏi đáp về phần mềm SaaS (DooPage, Pancake); có 139 câu hỏi trùng giữa train và test; cột `type` có sai lệch hoa/thường.
   - *Sử dụng:* Khai thác văn phong CSKH tiếng Việt, lọc bỏ trùng lặp giữa train và test trước khi huấn luyện/đánh giá.

2. **`hf_ecommerce_chat` (`5CD-AI/Vietnamese-Ecommerce-Multi-turn-Chat`):**
   - 12,697 hội thoại JSON (2–12 lượt, trung bình 8.55 lượt), 0 duplicate toàn văn bản.
   - *Hạn chế:* Phần lớn là hội thoại ChatAlpaca tổng quát; chỉ **2.7% (345/12,697)** khớp bộ từ khóa CSKH thương mại điện tử chặt.
   - *Sử dụng:* Lọc hội thoại đúng ngữ cảnh e-commerce; luôn split theo `id` hội thoại (`GroupShuffleSplit`) để tránh leakage.

3. **`hf_sentiment` (`minhtoan/vietnamese-comment-sentiment`):**
   - 13,132 dòng bình luận mạng xã hội/tin tức.
   - *Hạn chế:* Nhãn pha trộn Việt/Anh (`Trung lập`/`neutral`: 9,495; `Tích cực`/`positive`: 3,413; `Tiêu cực`/`negative`: 224); **5,990 bản ghi trùng sau chuẩn hóa văn bản (~45.6%)**; 84 ID trùng; chứa PII (`Author`, `URL` Facebook). Sau deduplicate còn **7,141** mẫu (`NEUTRAL`: 4,832, `POSITIVE`: 2,166, `NEGATIVE`: 143 — **2.0%**).
   - *Sử dụng:* Loại PII, deduplicate trước khi split, chuẩn hóa về `POSITIVE`/`NEUTRAL`/`NEGATIVE`, dùng `StratifiedShuffleSplit` + `class_weight="balanced"` + `Macro-F1`. Xem chi tiết tại `docs/ml_readiness_report.md`.

4. **`kaggle_olist` (`olistbr/brazilian-ecommerce`):**
   - 99,441 khách hàng, 99,441 đơn hàng, 112,650 order items, 32,951 sản phẩm, 3,095 sellers. Toàn vẹn khóa ngoại 100% (0 orphan records).
   - *Hạn chế:* Dữ liệu gốc Brazil (2016–2018, tiền tệ BRL); 610 sản phẩm thiếu category; 2 category chưa có bản dịch tiếng Anh (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`).

## 3. Ánh xạ 3 Workspace Demo (Olist Transformation)

| Workspace | Business Domain | Nhóm danh mục Olist tiêu biểu |
|---|---|---|
| **TechGear VN** | Electronics & Technology | `informatica_acessorios`, `telefonia`, `eletronicos`, `consoles_games`, `pc_gamer`, `audio`, `tablets_impressao_imagem` |
| **Aura Fashion** | Fashion & Apparel | `fashion_bolsas_e_acessorios`, `relogios_presentes`, `malas_acessorios`, `fashion_calcados`, `fashion_roupa_masculina`, `fashion_roupa_feminina`, `fashion_underwear_e_moda_praia` |
| **GlowSkin Cosmetics** | Beauty & Cosmetics | `beleza_saude`, `perfumaria` |

- Khách hàng được Việt hóa bằng `Faker("vi_VN")` và đánh dấu rõ là **transformed/synthetic records**, không trình bày như khách hàng thật.
- Tài liệu Knowledge Base cho 3 workspace được biên soạn dưới dạng **demo policy data** có chú thích rõ ràng.

## 4. Pipeline chuyển đổi Olist Demo (Week 3)
- Script `data/scripts/prepare_olist_demo.py` đọc trực tiếp từ `data/raw/kaggle_olist/` (không sửa raw), chỉ giữ các đơn hàng có toàn bộ `order_items` thuộc cùng 1 workspace để bảo toàn quan hệ đơn hàng.
- Dữ liệu đầu ra giới hạn (tối đa 30 orders/workspace) lưu tại `data/samples/{techgear-vn,aura-fashion,glowskin-cosmetics}/{customers,products,orders,order_items}.csv` cùng `data/samples/lineage_manifest.json`.
- Import qua API (`POST /imports/csv`) dùng Python stdlib `csv` (giới hạn 2 MB / 5.000 dòng), hỗ trợ `dry_run=true` (preview + báo lỗi từng dòng) và `dry_run=false`.
