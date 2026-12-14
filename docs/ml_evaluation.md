# ML Evaluation Report — CommerceOps AI (Week 4)

> **Lưu ý quan trọng:** Mọi số liệu dưới đây đo từ dữ liệu thực tế sau khi khử trùng lặp (`RANDOM_STATE=42`). Không có số liệu benchmark giả.

## 1. Vietnamese Sentiment Analysis (`minhtoan/vietnamese-comment-sentiment`)
- **Dữ liệu:** 13,132 dòng gốc → loại 1 dòng rỗng & 238 dòng mâu thuẫn nhãn → dedup còn **7,036** dòng (`train`: 4,925; `val`: 1,055; `test`: 1,056) bằng `StratifiedShuffleSplit`. Đã loại bỏ cột PII (`Author`, `URL`, `Source`, `Channel`).
- **Near-duplicate (kiểm tra 4,000 mẫu, threshold 0.88):** Phát hiện 1,674 cặp gần giống (chủ yếu bài share/tuyển dụng/công thức lặp lại).

### So sánh trên tập Validation (1,055 mẫu)
| Model (`class_weight="balanced"`) | Accuracy | Macro-F1 | Weighted-F1 | `NEGATIVE` Recall (support=21) | `NEGATIVE` F1 |
|---|---:|---:|---:|---:|---:|
| `TF-IDF + LogisticRegression` | 0.8692 | **0.7461** | 0.8729 | **0.5238** | **0.5116** |
| `TF-IDF + LinearSVC` | 0.8825 | 0.7389 | 0.8823 | 0.3810 | 0.4706 |

### Kết quả trên tập Test (`TF-IDF + LogisticRegression`, 1,056 mẫu)
- **Accuracy:** `0.9015` | **Macro-F1:** `0.7968` | **Weighted-F1:** `0.9040`
- **Per-class:** `POSITIVE` (P=0.8021, R=0.9346, F1=0.8633, support=321); `NEUTRAL` (P=0.9726, R=0.8936, F1=0.9314, support=714); `NEGATIVE` (P=0.5385, R=0.6667, F1=0.5957, support=21).
- **Hạn chế:** Đây là **kết quả baseline trên public sentiment dataset** (mạng xã hội/tin tức, nhiều nội dung sữa/chứng khoán) và lớp `NEGATIVE` rất ít (99 mẫu train). Chưa có bằng chứng tổng quát hóa sang hội thoại CSKH thương mại điện tử. Đã xuất 150 mẫu CSKH tại `data/processed/sentiment/domain_pilot_annotation.csv` (`PENDING_ANNOTATION`) để thực hiện **Customer Support Sentiment Evaluation** sau khi người dùng gán nhãn.

## 2. Ticket Classification (EXPERIMENTAL — WEAK-LABEL BASELINE)
> **Cảnh báo:** Tập này dùng **weak labels** (`is_weak_label=True`), **chưa có gold test do con người xác minh**. Kết quả chỉ dùng kiểm chứng pipeline, **không** đại diện hiệu năng production.

- **Dữ liệu & Đối soát số lượng (986 mẫu sau dedup):** Lọc 1,012 ứng viên CSKH thương mại điện tử → dedup còn **986** mẫu (13 cặp near-duplicate >= 0.88). Trong đó:
  - `NEEDS_REVIEW`: **883** mẫu (thiếu ngữ cảnh hoặc xung đột nhiều từ khóa).
  - Single-label thuộc lớp có `>= 5` mẫu (đưa vào split): **96** mẫu (`SHIPPING`: 42, `COMPLAINT`: 15, `PAYMENT`: 14, `ORDER_STATUS`: 12, `RETURN_REFUND`: 7, `PRODUCT_INQUIRY`: 6). Split `GroupShuffleSplit(conversation_id)`: `train=67`, `val=14`, `test=15`.
  - Single-label thuộc lớp hiếm `< 5` mẫu (loại khỏi split vì không đủ chia Train/Val/Test): **7** mẫu (`PRODUCT_DEFECT`: 4, `CANCELLATION`: 3).
  - Tổng đối soát: `883 + 96 + 7 = 986` (khớp 100%).
- **Validation comparison:** `LogisticRegression` (Macro-F1: `0.5323`, Acc: `0.7143`) > `LinearSVC` (Macro-F1: `0.4889`, Acc: `0.6429`).
- **Weak Test (`LogisticRegression`, 15 mẫu):** Macro-F1 = `0.6000`.
- **Hành động tiếp theo:** Cần người gán nhãn xác nhận 153 mẫu ứng viên trong `data/processed/classification/pilot_annotation.csv` theo [ml_annotation_guidelines.md](file:///d:/CV_Project/docs/ml_annotation_guidelines.md) trước khi nâng cấp model.
