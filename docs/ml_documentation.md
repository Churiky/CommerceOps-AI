# ML Documentation — CommerceOps AI (Week 4)

## 1. Kiến trúc AI/ML (CPU-only, Low-RAM)
- **Không** dùng PyTorch, TensorFlow, Sentence Transformers, hay Transformer local.
- **Stack:** `scikit-learn==1.10.0`, `joblib==1.6.0`, `scipy==1.18.1`, `pandas==3.1.2`, `numpy==2.5.5`.
- **Cấu trúc module:**
  - `ai/classification/`: `text_utils.py` (NFC normalization, PII masking, `normalize_for_dedup`, TF-IDF NearestNeighbors near-duplicate analysis), `labeling.py` (weak rules v1.0), `preprocessing.py`, `train.py`, `predict.py`.
  - `ai/sentiment/`: `preprocessing.py`, `train.py`, `predict.py`.
  - `ai/evaluation/`: `metrics.py` (`Macro-F1`, `Weighted-F1`, `Accuracy`, Per-class Precision/Recall/F1/Support, Confusion Matrix).
  - `ai/artifacts/`: Lưu `model.joblib` (Scikit-learn `Pipeline`) + `metadata.json` cho từng mô hình.

## 2. Reproducibility & CLI Commands
- Seed cố định: `RANDOM_STATE = 42`.
- Chạy lại pipeline từ đầu:
```powershell
python -m ai.sentiment.preprocessing
python -m ai.classification.preprocessing
python -m ai.sentiment.train --dataset data/processed/sentiment --artifact-dir ai/artifacts/sentiment
python -m ai.classification.train --dataset data/processed/classification --artifact-dir ai/artifacts/classification
```

## 3. Tích hợp Backend & Frontend
- Backend load Joblib artifact 1 lần qua `@lru_cache` trong `backend/app/services/ai_inference_service.py`.
- Lưu lịch sử dự đoán vào bảng `ai_predictions` (Alembic migration `0003_ai_predictions`).
- Nếu nhân viên đã sửa nhãn (`manual_reviewed=True` qua `PATCH /ai-review`), các lần chạy AI sau vẫn lưu lịch sử `ai_predictions` nhưng **không ghi đè** `ticket.category` / `ticket.sentiment`.
- Nếu thiếu model artifact, API trả `503 Service Unavailable` (không sinh kết quả giả).

## 4. Quản lý & Phân phối Model Artifacts (Production Strategy)
- **Kích thước thực tế:** `sentiment/model.joblib` (`1,911,117 bytes` ~1.82 MB), `classification/model.joblib` (`45,605 bytes` ~44.5 KB).
- **Trạng thái `.gitignore`:** Hiện đang loại trừ `*.joblib` để tránh đẩy file nhị phân lên Git khi thử nghiệm.
- **Lựa chọn cho Production (Native Cloud — Render/Railway):**
  1. *Theo dõi trên Git (Git LFS hoặc ngoại lệ `!ai/artifacts/**/model.joblib`)*: Đơn giản cho MVP vì tổng dung lượng < 2 MB, triển khai trực tiếp cùng code mà không cần tải khi startup; nhược điểm là tăng lịch sử Git nếu retrain thường xuyên.
  2. *Cloud Object Storage (Supabase Storage)*: Phù hợp khi số lượng phiên bản tăng hoặc model lớn hơn; backend tải artifact vào cache cục bộ khi startup và kiểm tra checksum/version; nhược điểm là cần cấu hình credentials và xử lý fallback khi mạng chậm.
  - **Khuyến nghị MVP:** Dùng Cloud Storage (Supabase Storage) cho các phiên bản retrain về sau, hoặc ngoại lệ có kiểm soát cho bản baseline `< 2 MB` nếu muốn deploy nhanh không phụ thuộc Storage ở giai đoạn demo.
