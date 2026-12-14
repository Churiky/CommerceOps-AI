# ML Readiness Report — CommerceOps AI (Pre-Week 4)

> **Ngày kiểm tra:** 2026-12-12 | **Trạng thái:** Audit hoàn tất, **chưa training model**.

---

## 1. Dataset Inventory (Raw Immutable)

| Dataset | Source | Records | Columns |
|---|---|---|---|
| `hf_support_qa` | `ura-hcmut/Vietnamese-Customer-Support-QA` | 8,349 train / 1,500 test | `question`, `answer`, `type` |
| `hf_ecommerce_chat` | `5CD-AI/Vietnamese-Ecommerce-Multi-turn-Chat` | 12,697 conversations | `id`, `conversations` (`human`/`gpt`) |
| `hf_sentiment` | `minhtoan/vietnamese-comment-sentiment` | 13,132 rows | 16 columns (dùng `Content`/`Title`, `Sentiment`) |

## 2. Data Quality & 3. Duplicate Analysis

1. **`hf_support_qa`:**
   - 0 nulls; cột `type` có sai lệch hoa/thường (`General` vs `general`, `Domain - Specific Simple `).
   - **Train:** 917 exact duplicate `question` (1,941 sau chuẩn hóa chữ thường/dấu câu), 3 exact duplicate `(question, answer)`.
   - **Test:** 10 exact duplicate `question` (13 sau chuẩn hóa).
2. **`hf_ecommerce_chat`:**
   - 12,697 hội thoại có `id` duy nhất; 2–12 lượt (TB 8.55 lượt); 0 duplicate toàn bộ nội dung `human`, 2 duplicate lượt mở đầu chuẩn hóa.
3. **`hf_sentiment`:**
   - 84 duplicate `ID`, 1 dòng rỗng hoàn toàn, nhãn pha trộn Việt/Anh (`Trung lập`/`neutral`, `Tích cực`/`positive`, `Tiêu cực`/`negative`).
   - **Phát hiện nghiêm trọng:** **5,743** exact duplicate `Content` và **5,990** duplicate sau chuẩn hóa văn bản (~45.6% tập dữ liệu, chủ yếu do tin tuyển dụng/repost lặp lại).
   - Sau khi deduplicate còn **7,141** mẫu: `NEUTRAL`: 4,832 (67.7%), `POSITIVE`: 2,166 (30.3%), `NEGATIVE`: 143 (2.0%).
   - Có PII (`Author`, `URL` Facebook) — **bắt buộc loại bỏ** trước khi xử lý.

## 4. Data Leakage Risks
- **Cross-split leakage (`hf_support_qa`):** 139 câu hỏi trùng chính xác và **438** câu hỏi trùng sau chuẩn hóa giữa `train` và `test`.
- **Duplicate leakage (`hf_sentiment`):** Chia train/test trước khi deduplicate sẽ khiến ~45% mẫu trùng lặp rò rỉ sang validation/test.
- **Conversation leakage (`hf_ecommerce_chat`):** Chia từng lượt `human` độc lập sẽ làm các lượt cùng hội thoại xuất hiện ở cả train và test.
- **Biện pháp:** Deduplicate theo `text_norm` trước khi split; split theo `GroupShuffleSplit` trên `conversation_id`; không dùng tập test để tune hyperparameter.

## 5. Domain Relevance
- **`hf_support_qa`:** 31.8% (2,653/8,349) là hội thoại hỗ trợ phần mềm SaaS (DooPage, Pancake, kích hoạt gói); chỉ **1.9% (160/8,349)** chứa từ khóa bán lẻ thương mại điện tử. Không dùng trực tiếp làm ground truth cho 9 ticket categories bán lẻ.
- **`hf_ecommerce_chat`:** Mặc dù tên là Ecommerce Chat, phần lớn là hội thoại trợ lý ChatAlpaca tổng quát; chỉ **2.7% (345/12,697)** khớp bộ từ khóa CSKH thương mại điện tử chặt.
- **`hf_sentiment`:** Bình luận mạng xã hội/tin tức (Facebook 8,589 dòng, ngành sữa Vinamilk, diễn đàn chứng khoán `f319.com`) — có độ lệch domain lớn so với tin nhắn ticket CSKH.

## 6. Classification Label Mapping (9 Ticket Categories)
Cột `type` trong `hf_support_qa` (`General`, `Domain - Specific Simple/Complex`) **không tương ứng** với 9 category nghiệp vụ.

| Category | Available Source | Label Availability | Proposed Method |
|---|---|---|---|
| `ORDER_STATUS` | `hf_ecommerce_chat` (30 hits), `hf_support_qa` (ít) | Không có sẵn nhãn | Weak labeling (rule/keyword) + Human annotation |
| `PRODUCT_INQUIRY` | `hf_ecommerce_chat` (791 hits), `hf_support_qa` | Không có sẵn nhãn | Weak labeling + Human annotation |
| `PAYMENT` | `hf_ecommerce_chat` (332 hits), `hf_support_qa` (`ck`, thanh toán) | Không có sẵn nhãn | Weak labeling + Human annotation |
| `CANCELLATION` | `hf_ecommerce_chat` (1 hit), Olist canceled context | Rất ít | Seed câu mẫu theo guideline + Human annotation |
| `RETURN_REFUND` | `hf_ecommerce_chat` (19 hits) | Rất ít | Seed câu mẫu theo guideline + Human annotation |
| `SHIPPING` | `hf_ecommerce_chat` (66 hits), `hf_support_qa` | Ít | Weak labeling + Human annotation |
| `PRODUCT_DEFECT` | `hf_ecommerce_chat` (248 hits) | Không có sẵn nhãn | Weak labeling + Human annotation |
| `COMPLAINT` | `hf_ecommerce_chat` (148 hits), `hf_sentiment` (`NEGATIVE`) | Gián tiếp | Weak labeling + Human annotation |
| `OTHER` | `hf_support_qa` (`General`), hội thoại ngoài domain | Không có sẵn nhãn | Lọc & gán nhãn thủ công |

*Quy tắc:* Mọi mẫu tạo từ keyword/heuristic phải gắn cờ `is_weak_label=True`, **không** coi là ground truth.

## 7. Sentiment Imbalance Strategy
- Trên tập `hf_sentiment` sau dedup (7,141 mẫu), lớp `NEGATIVE` chỉ chiếm **2.0% (143 mẫu)**.
- Sử dụng `StratifiedShuffleSplit` (70/15/15) trên dữ liệu đã dedup; dùng `class_weight="balanced"` cho `LogisticRegression` / `LinearSVC`.
- Không oversample toàn bộ dataset trước khi split; không báo cáo chỉ mỗi Accuracy.
- Bổ sung tập mẫu `NEGATIVE` thuộc domain CSKH thương mại điện tử được gán nhãn thủ công (từ `hf_ecommerce_chat` / `olist_order_reviews` hoặc pilot annotation) để kiểm thử thực tế domain.

## 8. Human Annotation Strategy (Pilot)
1. Soạn Annotation Guideline cho 9 ticket categories và 3 sentiment labels (kèm ví dụ biên giữa `COMPLAINT` vs `PRODUCT_DEFECT`, `ORDER_STATUS` vs `SHIPPING`).
2. Lấy mẫu pilot **300–500 câu** (lọc từ `hf_ecommerce_chat` + `hf_support_qa` phần bán lẻ + câu mẫu theo 3 workspace demo) để con người gán nhãn chuẩn (`ground_truth`).
3. Tách riêng tập `gold_test` (do con người xác minh 100%) khỏi tập `train` có weak labels.

## 9. Train / Validation / Test Strategy
- **Seed cố định:** `RANDOM_STATE = 42`.
- **Classification:** Deduplicate theo `text_norm` → `GroupShuffleSplit` theo `conversation_id` (70% Train / 15% Val / 15% Test), đảm bảo tập Test là nhãn đã được kiểm tra thủ công.
- **Sentiment:** Loại PII (`Author`, `URL`) → chuẩn hóa `POSITIVE`/`NEUTRAL`/`NEGATIVE` → deduplicate theo `text_norm` (còn 7,141 mẫu) → `StratifiedShuffleSplit` (70/15/15).
- Lưu lại số lượng bản ghi sau mỗi bước lọc vào manifest.

## 10. Evaluation Metrics
- **Bắt buộc:** `Macro-F1` (metric chính do mất cân bằng lớp), Per-class `Precision`, Per-class `Recall`, `Confusion Matrix`, và `Accuracy` (tham khảo).
- Theo dõi riêng Recall & Precision của lớp `NEGATIVE` (sentiment) và các lớp hiếm (`CANCELLATION`, `RETURN_REFUND`).

## 11. Dependency Compatibility (Python 3.15.2)
Đã kiểm tra bằng `pip install --dry-run scikit-learn joblib scipy` trên Python `3.15.2`:
- `scikit-learn==1.10.0` (`cp315-cp315-win_amd64` wheel) — Tương thích.
- `scipy==1.18.1` (`cp315-cp315-win_amd64` wheel) — Tương thích.
- `joblib==1.6.0` — Tương thích.
- Đã có sẵn: `numpy==2.5.5`, `pandas==3.1.2`, `pyarrow==26.0.1`.
- **Không** dùng PyTorch, Sentence Transformers, hay Transformer local.

## 12. Week 4 Implementation Plan
1. Cài `scikit-learn`, `joblib`, `scipy` (thêm vào `backend/requirements.txt`).
2. Xây dựng pipeline preprocessing + deduplication + split có `RANDOM_STATE=42` trong `data/scripts/`.
3. Tạo tập pilot labeled cho 9 ticket categories và bổ sung mẫu CSKH cho sentiment.
4. Huấn luyện baseline `TfidfVectorizer` + `LogisticRegression` và `LinearSVC` trong `ai/classification/` và `ai/sentiment/`.
5. Đánh giá trên tập Validation/Test (Macro-F1, Confusion Matrix), lưu artifact `.joblib` kèm version & metadata.
6. Tích hợp inference + ngưỡng `NEEDS_REVIEW` vào FastAPI backend.

## 13. Known Limitations
- Không có bộ dữ liệu gốc nào có sẵn ground-truth cho 9 ticket categories bán lẻ Việt Nam; cần bước gán nhãn pilot.
- `hf_sentiment` lệch domain (mạng xã hội/sữa/chứng khoán) và rất ít mẫu `NEGATIVE` (143 mẫu sau dedup).
- Độ phủ từ khóa cho `CANCELLATION` và `RETURN_REFUND` trong dữ liệu sẵn có rất thấp.
