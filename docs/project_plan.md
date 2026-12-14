# CommerceOps AI – Project Plan

> **AI-Powered Customer Support & Commerce Operations Platform**
> Nền tảng SaaS hỗ trợ chăm sóc khách hàng và tối ưu vận hành cho cửa hàng/doanh nghiệp kinh doanh online.

- **Project type:** Full Stack + AI/ML + Data + SaaS
- **Target users:** Cửa hàng online và doanh nghiệp nhỏ có đội ngũ chăm sóc khách hàng từ 1–20 người
- **Target delivery:** MVP trong 8 tuần, với giả định dành khoảng 20–30 giờ/tuần
- **Primary language:** Python cho backend/AI; TypeScript cho frontend
- **Initial deployment model:** Web application, hỗ trợ nhập CSV và webhook trước khi phát triển tích hợp nền tảng bên ngoài

---

## 1. Executive Summary

CommerceOps AI là một nền tảng giúp doanh nghiệp quản lý yêu cầu hỗ trợ khách hàng, tra cứu thông tin đơn hàng, tìm kiếm chính sách nội bộ và phân tích hoạt động chăm sóc khách hàng trên cùng một hệ thống.

Sản phẩm không chỉ là chatbot. Hệ thống kết hợp quy trình quản lý ticket với các mô-đun AI/ML để:

1. Tiếp nhận và quản lý yêu cầu hỗ trợ.
2. Tự động phân loại nội dung ticket.
3. Phân tích cảm xúc và đề xuất mức độ ưu tiên.
4. Tra cứu dữ liệu đơn hàng liên quan.
5. Tìm kiếm thông tin trong tài liệu doanh nghiệp bằng Retrieval-Augmented Generation (RAG).
6. Đề xuất câu trả lời có dẫn nguồn để nhân viên kiểm tra, chỉnh sửa và xác nhận.
7. Tổng hợp dữ liệu vận hành thành dashboard và báo cáo.

### Giá trị cốt lõi

- Giảm thao tác thủ công khi phân loại và xử lý ticket.
- Giúp nhân viên tìm kiếm chính sách, FAQ và thông tin đơn hàng nhanh hơn.
- Tạo quy trình phản hồi nhất quán, có thể kiểm tra nguồn thông tin.
- Giúp quản lý theo dõi khối lượng ticket, thời gian xử lý và nhóm vấn đề phổ biến.

### Định vị sản phẩm

**CommerceOps AI là công cụ hỗ trợ vận hành CSKH có AI, không phải hệ thống tự động gửi mọi câu trả lời mà không cần con người kiểm soát.** Trong MVP, AI đưa ra gợi ý; nhân viên là người quyết định phản hồi cuối cùng.

---

## 2. Problem Statement & Market Validation

### 2.1. Bài toán

Các cửa hàng kinh doanh online có thể nhận nhiều yêu cầu từ khách hàng:

- Hỏi thông tin sản phẩm, giá cả và tình trạng hàng.
- Hỏi tình trạng đơn hàng hoặc giao hàng.
- Yêu cầu hủy đơn, đổi hàng hoặc hoàn tiền.
- Phàn nàn về chất lượng sản phẩm hoặc dịch vụ.
- Yêu cầu bảo hành hoặc hỗ trợ sau mua hàng.

Thông tin xử lý thường nằm rải rác trong hội thoại, file chính sách, bảng tính và hệ thống đơn hàng. Nhân viên phải tìm kiếm thủ công, trong khi quản lý khó theo dõi xu hướng và hiệu suất xử lý.

### 2.2. Nhóm người dùng mục tiêu

| Persona | Nhu cầu | Giá trị CommerceOps AI |
|---|---|---|
| Chủ cửa hàng | Theo dõi hoạt động CSKH | Dashboard, báo cáo, xu hướng vấn đề |
| Quản lý CSKH | Phân công và giám sát ticket | Ticket workflow, SLA, team analytics |
| Nhân viên CSKH | Xử lý yêu cầu nhanh, nhất quán | AI classification, order context, RAG reply suggestions |
| Workspace Admin | Quản lý người dùng và dữ liệu | Membership, role-based access, knowledge base |

### 2.3. Kế hoạch kiểm chứng trước khi phát triển

Trước khi triển khai sâu, thực hiện phỏng vấn tối thiểu 3–5 chủ cửa hàng hoặc nhân viên CSKH.

Cần tìm hiểu:

- Họ đang tiếp nhận yêu cầu qua kênh nào?
- Họ quản lý yêu cầu bằng công cụ gì?
- Những loại yêu cầu nào chiếm nhiều thời gian nhất?
- Họ tra cứu chính sách và đơn hàng bằng cách nào?
- Những lỗi hoặc điểm nghẽn nào thường xuyên xuất hiện?
- Họ có sẵn sàng thử một công cụ quản lý ticket có AI hỗ trợ không?
- Dữ liệu nào có thể được chia sẻ để thử nghiệm sau khi ẩn danh?

**Output:** Tài liệu Problem Validation ghi lại persona, pain points, workflow hiện tại, mức độ ưu tiên và các giả định cần kiểm chứng.

> Không khẳng định sản phẩm đã có nhu cầu thị trường hoặc có khách hàng trả phí trước khi thực hiện phỏng vấn/thử nghiệm thực tế.

---

## 3. Product Scope

### 3.1. MVP – Phạm vi bắt buộc

| Module | Chức năng chính | Ưu tiên |
|---|---|---|
| Authentication & Workspace | Đăng nhập, workspace, thành viên, phân quyền | P0 |
| Ticket Management | Tạo, xem, cập nhật, phân công, đóng ticket | P0 |
| Customer Management | Hồ sơ khách hàng và lịch sử yêu cầu | P0 |
| Order Context | Nhập CSV, tra cứu đơn hàng liên quan | P0 |
| AI Classification | Phân loại ticket | P0 |
| Sentiment & Priority | Phân tích cảm xúc và đề xuất ưu tiên | P0 |
| Knowledge Base | Upload và quản lý tài liệu | P0 |
| RAG Assistant | Truy xuất tài liệu, tạo câu trả lời có dẫn nguồn | P0 |
| Human Review | Accept, edit hoặc reject gợi ý AI | P0 |
| Basic Analytics | Ticket volume, status, category, response/resolution time | P0 |
| Audit & Ticket Events | Lưu lịch sử thay đổi quan trọng | P0 |

### 3.2. Advanced Features – Sau MVP

| Feature | Mô tả | Công nghệ/Approach |
|---|---|---|
| Smart Routing | Đề xuất nhóm hoặc nhân viên xử lý | Classification + business rules |
| SLA Monitoring | Cảnh báo ticket gần/quá hạn | Rule engine + background jobs |
| Customer Insights | Phân nhóm khách hàng theo dữ liệu hỗ trợ | Clustering, descriptive analytics |
| Issue Detection | Phát hiện nhóm phàn nàn tăng bất thường | Topic clustering + anomaly detection |
| AI Feedback Loop | Thu thập đánh giá để đo chất lượng gợi ý | Feedback storage + evaluation pipeline |
| Advanced Analytics | Phân tích theo sản phẩm, nhóm vấn đề, nhân viên | SQL + data aggregation |

### 3.3. Future Features – Chưa nằm trong MVP

- Tích hợp API chính thức với các nền tảng thương mại điện tử và nhắn tin.
- Đồng bộ đơn hàng tự động.
- Dự báo khối lượng ticket.
- Dự báo nguy cơ khách hàng không hài lòng.
- AI Agent thực hiện một số thao tác nghiệp vụ có kiểm soát.
- Billing, subscription và usage-based pricing nếu phát triển thành SaaS thương mại.

**Nguyên tắc:** Hoàn thành workflow MVP trước. Không mở rộng sang nhiều tích hợp hoặc agent tự hành khi các chức năng lõi chưa ổn định.

---

## 4. Core User Workflows

### 4.1. Ticket Support Workflow

1. Nhân viên tạo ticket hoặc import ticket từ CSV.
2. Backend xác thực dữ liệu và lưu ticket.
3. Hệ thống chạy classification, sentiment và priority prediction.
4. Ticket được hiển thị trong Inbox với nhãn và mức độ ưu tiên đề xuất.
5. Nhân viên mở ticket và xem nội dung, lịch sử, customer context và order context.
6. Nhân viên yêu cầu AI tạo câu trả lời đề xuất.
7. RAG truy xuất tài liệu liên quan; LLM tạo câu trả lời dựa trên context.
8. Nhân viên kiểm tra nguồn, chỉnh sửa, accept hoặc reject.
9. Hệ thống lưu phản hồi, hành động và lịch sử xử lý.
10. Dashboard cập nhật từ dữ liệu đã lưu.

### 4.2. Knowledge Base Ingestion Workflow

1. Workspace admin upload tài liệu.
2. Backend kiểm tra định dạng, kích thước và quyền truy cập.
3. API tạo bản ghi ingestion job trong PostgreSQL và đăng ký hàm xử lý bằng FastAPI `BackgroundTasks`.
4. Tác vụ nền trích xuất text, làm sạch và chia chunk.
5. Gửi chunk theo batch giới hạn tới Gemini Embedding API (`gemini-embedding-001` theo cấu hình mục tiêu).
6. Chunk, vector và metadata được lưu vào PostgreSQL/pgvector.
7. Job/document được cập nhật trạng thái `completed` hoặc `failed`; lỗi được ghi log để nhân viên có thể thử lại có kiểm soát.
8. Tài liệu chuyển sang trạng thái sẵn sàng truy xuất.
9. Khi có ticket, hệ thống tìm các chunk liên quan trong phạm vi workspace.

### 4.3. Example Ticket

**Customer message:**

> Tôi đã đặt hàng 3 ngày nhưng vẫn chưa nhận được. Tôi muốn biết đơn hàng đang ở đâu.

**Expected processing:**

- Category: `SHIPPING` hoặc `ORDER_STATUS`
- Sentiment: `NEGATIVE` hoặc `NEUTRAL`, tùy nội dung và model
- Priority: do rule/model đề xuất dựa trên dữ liệu, không suy ra chỉ từ một nhãn cảm xúc
- Order context: tìm đơn hàng nếu có mã đơn hoặc thông tin đối chiếu phù hợp
- RAG: truy xuất chính sách giao hàng liên quan
- AI output: đề xuất câu trả lời và hiển thị tài liệu nguồn
- Human review: nhân viên kiểm tra và quyết định phản hồi

---

## 5. Technology Stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | Next.js + TypeScript | Web application |
| UI | Tailwind CSS + shadcn/ui | UI components and styling |
| Client Data | TanStack Query | API state, caching, mutations |
| Backend | Python + FastAPI | REST API and business logic |
| ORM | SQLAlchemy | Database access |
| Migrations | Alembic | Database schema migrations |
| Main Database | PostgreSQL on Supabase or Neon | Cloud transactional/business data; pgvector enabled |
| Vector Search | pgvector | Embedding storage and similarity search |
| Background Jobs | FastAPI `BackgroundTasks` | Xử lý tác vụ nhẹ sau khi trả response; trạng thái job được lưu trong PostgreSQL |
| ML | Scikit-learn | TF-IDF + LogisticRegression/LinearSVC cho ticket classification; không cần deep-learning framework |
| Model Persistence | Joblib | Lưu cả vectorizer và classifier trong pipeline `.joblib` gọn nhẹ |
| Embeddings | Gemini Embedding 1 (`gemini-embedding-001`) | Tạo vector qua Gemini API, không chạy embedding model local |
| LLM | Gemini API or another replaceable provider | Response generation |
| Data Processing & Fixtures | Pandas, Faker (`vi_VN`) | Data cleaning, ETL, và sinh customer/address fixtures tiếng Việt cho 3 workspace demo |
| Testing | Pytest, HTTPX, Vitest, Playwright | Unit, integration and E2E tests |
| Deployment | Vercel, Render/Railway, Supabase/Neon | Native cloud deployment, không sử dụng Docker |
| Reverse Proxy | Managed Cloud HTTPS/Routing | Tích hợp sẵn trên Vercel & Render/Railway |
| CI/CD | GitHub Actions | Automated checks and deployment |

### 5.1. Stack Decisions

- FastAPI phù hợp với backend Python và tích hợp mô hình AI/ML.
- PostgreSQL quản lý dữ liệu nghiệp vụ; pgvector bổ sung vector search trong cùng hệ quản trị.
- FastAPI `BackgroundTasks` xử lý các tác vụ nền nhẹ trong MVP ngay trong process backend.
- Next.js/TypeScript thể hiện năng lực frontend và full-stack.
- Gemini được dùng cho LLM và embedding qua API; tách provider/configuration khỏi business logic để có thể thay đổi model hoặc nhà cung cấp sau này.

### 5.2. Local Development & RAM Optimization

Mục tiêu là phát triển trực tiếp trên Windows, giữ mức tiêu thụ RAM thấp và không phải chạy nhiều service nền.

- **Không cài PyTorch hoặc Sentence Transformers để tạo embedding local.** Dùng Gemini Embedding 1 qua Gemini API với model ID `gemini-embedding-001`; không tải embedding model về máy. Trước khi tích hợp, kiểm tra cấu hình endpoint, dimension và giới hạn quota đang áp dụng cho API key/project.
- Gọi Gemini Embedding 1 (`gemini-embedding-001`) theo batch có giới hạn, không gửi toàn bộ tài liệu lớn trong một request.
- **Classification chỉ dùng TF-IDF + Scikit-learn**, thử nghiệm `LogisticRegression` và `LinearSVC`; lưu pipeline đã train bằng `.joblib` (kích thước thực tế phụ thuộc vocabulary/dataset, thường nhỏ hơn nhiều so với Transformer).
- Không fine-tune hoặc load Transformer model local trong MVP.
- Trong lúc code, chạy Backend bằng `uvicorn` và Frontend bằng `npm run dev` trực tiếp trên Windows.
- Dùng PostgreSQL + pgvector trên cloud (Supabase hoặc Neon) cho môi trường development; trước khi chọn cần kiểm tra trang pricing/limits hiện hành, khả năng bật pgvector, connection pooling, quota lưu trữ và chính sách pause/sleep của free tier.
- **Không sử dụng Docker ở bất kỳ giai đoạn nào** (dev, test, staging, production). Phát triển trực tiếp trên Windows và deploy native lên cloud.
- Với RAM 16GB, ưu tiên dataset nhỏ, xử lý tài liệu tuần tự/theo batch và tránh giữ đồng thời nhiều bản sao file hoặc embedding trong memory.

---

## 5.3. Lightweight Infrastructure Plan (Bắt buộc)

### Development environment

| Component | Cách chạy trong tuần 1–7 | Lý do |
|---|---|---|
| Frontend | Windows local: `npm run dev` | Không cần container khi phát triển UI |
| Backend | Windows local: `uvicorn app.main:app --reload` | Không cần container khi phát triển API |
| PostgreSQL + pgvector | Cloud PostgreSQL trên Supabase hoặc Neon | Tránh chạy database local và tiết kiệm RAM |
| Embedding | Gemini Embedding API | Không tải model embedding về máy |
| Classification | Scikit-learn + TF-IDF local | Model nhỏ, inference nhanh, lưu bằng joblib |
| Background tasks | FastAPI `BackgroundTasks` | Dùng tác vụ nền in-process cho phạm vi MVP |
| Deployment | Native cloud hosting (Vercel, Render/Railway, Supabase/Neon) | Không dùng Docker/container |

### Classification model artifact

- Dùng `TfidfVectorizer` kết hợp `LogisticRegression` hoặc `LinearSVC`.
- Lưu cả vectorizer và classifier trong một sklearn `Pipeline`, sau đó serialize bằng `joblib`.
- Khi FastAPI khởi động, load artifact một lần và tái sử dụng cho các request inference.
- Không cài framework deep-learning hoặc tải Transformer checkpoint cho MVP.
- Đưa model artifact vào `.gitignore` nếu file lớn hoặc có ràng buộc dữ liệu; nếu artifact nhỏ và được phép phân phối, có thể commit để demo tái lập.

### Gemini Embedding 1 configuration

- Model sử dụng: **Gemini Embedding 1**, API model ID `gemini-embedding-001`.
- Cấu hình model qua biến môi trường: `GEMINI_EMBEDDING_MODEL=gemini-embedding-001`.
- Lưu `embedding_model`, `embedding_dimension` và `embedding_version` cùng metadata ingestion để tránh trộn vector từ các model/dimension không tương thích.
- Kích thước cột vector trong pgvector phải khớp chính xác với dimension API trả về. Xác nhận dimension thực tế bằng một request thử nghiệm trước khi chốt migration/schema.
- Không ghi API key vào source code hoặc log. Dùng biến môi trường như `GEMINI_API_KEY`, `GEMINI_EMBEDDING_MODEL` và `DATABASE_URL`.
- Theo dõi quota, rate limit và chi phí; cache kết quả embedding theo hash nội dung + model version khi phù hợp.

### FastAPI BackgroundTasks – giới hạn và cách dùng

- Tạo bảng `background_jobs` để lưu `id`, `organization_id`, `job_type`, `status`, `created_at`, `started_at`, `finished_at` và `error_message` đã làm sạch.
- API upload trả về `202 Accepted` cùng `job_id`; hàm background cập nhật trạng thái khi bắt đầu/kết thúc. Frontend poll endpoint trạng thái job có giới hạn hoặc refresh thủ công để biết khi tài liệu đã sẵn sàng.
- Giới hạn file size, số trang, số chunk mỗi batch và số request embedding đồng thời.
- Đảm bảo tác vụ có thể chạy lại an toàn (idempotent), tránh chèn chunk trùng khi retry.
- Lưu ý: `BackgroundTasks` chạy trong cùng process FastAPI, không phải durable queue. Nếu process dừng hoặc deploy/restart giữa chừng, job đang chạy có thể bị mất trạng thái thực thi. MVP chấp nhận giới hạn này; cần nút retry/reprocess dựa trên dữ liệu đã lưu. Không dùng cho workload nặng hoặc yêu cầu SLA xử lý nền cao.

---

## 6. System Architecture

```text
                         CLIENT
                            |
                 Next.js + TypeScript
                            |
                       REST API
                            |
                      FastAPI Backend
                            |
        +-------------------+--------------------+
        |                   |                    |
     Auth/RBAC          Ticket API          Analytics API
        |                   |                    |
        +-------------------+--------------------+
                            |
                  Cloud PostgreSQL
                       + pgvector
                            ^
                            |
             +--------------+----------------+
             |                               |
      Knowledge Ingestion                RAG Query
      FastAPI BackgroundTasks                |
             |                        Gemini Embedding API
      Text Extraction / Chunking              |
             |                        Similarity Search
      Gemini Embedding API                     |
             |                               |
      Store vectors + job status --------------+
                                             |
                                     Retrieved Chunks
                                             |
                                        Gemini LLM
                                             |
                                      AI Suggestions
                                             |
                                        Human Review
                                             |
                                        Ticket Update

   Ticket Classification: Scikit-learn TF-IDF Pipeline (.joblib)
   Loaded once in FastAPI; no local embedding/Transformer model.
```



### 6.1. Architectural Principles

- Tách API layer, service layer và repository/data-access layer.
- Không chạy xử lý tài liệu trong request đồng bộ; dùng FastAPI `BackgroundTasks` cho ingestion và embedding theo batch nhỏ.
- Theo dõi job trong PostgreSQL, ghi log và hỗ trợ retry/reprocess có kiểm soát.
- `BackgroundTasks` dùng chung process FastAPI, không phải durable queue. Job đang chạy có thể bị gián đoạn khi process restart; giới hạn file/chunk/concurrency và chỉ dùng cho tải MVP/demo.
- Lưu model version, prompt version và embedding model/version cùng kết quả AI để hỗ trợ truy vết.
- Tách Gemini LLM/Embedding API khỏi business logic thông qua service/provider layer.
- Classification chạy bằng Scikit-learn pipeline đã lưu `.joblib`, nạp một lần khi backend khởi động.
- Mọi truy vấn dữ liệu nghiệp vụ phải được kiểm tra quyền và phạm vi organization.
- RAG phải filter theo workspace/organization trước khi trả context cho LLM.

---

## 7. AI/ML Modules

### 7.1. Ticket Classification

**Goal:** Phân loại nội dung ticket vào nhóm nghiệp vụ.

Các category dự kiến:

```python
CATEGORIES = [
    "ORDER_STATUS",
    "PRODUCT_INQUIRY",
    "PAYMENT",
    "CANCELLATION",
    "RETURN_REFUND",
    "SHIPPING",
    "PRODUCT_DEFECT",
    "COMPLAINT",
    "OTHER",
]
```

**Implementation plan:**

1. Xây dựng taxonomy và annotation guidelines.
2. Chuẩn bị dữ liệu tiếng Việt có nhãn.
3. Chia train/validation/test có kiểm soát leakage.
4. Xây dựng baseline bằng `TfidfVectorizer` với word n-grams và/hoặc character n-grams.
5. So sánh `LogisticRegression` và `LinearSVC`; thử `class_weight='balanced'` khi nhãn mất cân bằng.
6. Đánh giá bằng Accuracy, Precision, Recall, Macro-F1 và Confusion Matrix.
7. Lưu cả preprocessing, vectorizer và classifier trong một sklearn `Pipeline`, serialize bằng `.joblib` cùng model version và evaluation report.
8. Đưa inference vào FastAPI service và load artifact một lần khi app khởi động.

**Important:** Dùng Macro-F1 và per-class metrics để phát hiện trường hợp model bỏ sót các lớp ít dữ liệu.

### 7.2. Sentiment Analysis & Priority Detection

Cần tách riêng:

- **Sentiment:** cảm xúc thể hiện trong nội dung khách hàng.
- **Priority:** mức độ cần ưu tiên xử lý theo tác động và quy tắc nghiệp vụ.

Ví dụ output:

```json
{
  "sentiment": "negative",
  "priority": "high",
  "reasons": [
    "Customer expressed dissatisfaction",
    "Order delay mentioned"
  ],
  "model_version": "priority-v1"
}
```

Approach ban đầu:

- Sentiment: bắt đầu bằng rule-based baseline; khi có dữ liệu gán nhãn đủ tốt, thử TF-IDF + `LogisticRegression` trong Scikit-learn. Không cần Transformer model.
- Priority: ưu tiên business rules dựa trên thời gian chờ, loại vấn đề, trạng thái đơn và mức độ ảnh hưởng; chỉ bổ sung ML khi có dữ liệu phù hợp.
- Lưu lý do/feature góp phần vào quyết định để nhân viên hiểu đề xuất.
- Không sử dụng sentiment làm đại diện duy nhất cho priority.

### 7.3. Retrieval-Augmented Generation (RAG)

**Goal:** Tạo câu trả lời đề xuất dựa trên tài liệu của đúng workspace.

**Pipeline:**

```text
Upload Document
      |
File Validation + Create Job
      |
Return 202 + job_id
      |
FastAPI BackgroundTasks
      |
Text Extraction
      |
Text Cleaning
      |
Chunking + Metadata
      |
Gemini Embedding API (`gemini-embedding-001`)
      |
PostgreSQL + pgvector
      |
Ticket Query
      |
Workspace-filtered Retrieval
      |
Relevant Context
      |
LLM Response Generation
      |
Source Citations + Validation
      |
Human Review
```

**MVP requirements:**

- Hỗ trợ một số định dạng tài liệu phổ biến, giới hạn loại file rõ ràng.
- Lưu metadata: document ID, organization ID, trang/section nếu có, chunk index và version.
- Filter theo organization trước khi cung cấp context cho LLM.
- Trả về nguồn tài liệu và đoạn trích liên quan.
- Nếu không có context đủ tốt, hệ thống phải từ chối suy đoán và yêu cầu nhân viên kiểm tra.
- Tạo vector cho tài liệu và query bằng Gemini Embedding API (`gemini-embedding-001` theo cấu hình mục tiêu), không tải embedding model về máy. Xác nhận model ID/endpoint và kích thước vector thực tế trước khi tạo schema pgvector.
- Với query, gọi embedding API cho câu hỏi ngắn trong request; với ingestion, gọi API theo batch nhỏ từ `BackgroundTasks`.
- Có thể bắt đầu bằng vector search; sau đó thử nghiệm hybrid search khi đã có test set.
- Có test cho prompt injection trong tài liệu và nội dung ticket.

Ví dụ response structure:

```json
{
  "suggested_reply": "Thông tin phản hồi được đề xuất...",
  "sources": [
    {
      "document_id": "doc_123",
      "title": "Shipping Policy",
      "chunk_id": "chunk_08"
    }
  ],
  "grounding_status": "supported",
  "requires_human_review": true
}
```

### 7.4. Customer Issue Analytics

Đây là module sau MVP hoặc chỉ triển khai khi dữ liệu đủ chất lượng.

Use cases:

- Phát hiện số ticket về giao hàng tăng theo tuần.
- Nhận diện nhóm khiếu nại tương tự.
- Tìm sản phẩm có nhiều phản hồi tiêu cực.
- Theo dõi xu hướng thời gian xử lý.

Có thể thử nghiệm:

- Embeddings từ Gemini Embedding API (chỉ khi cần clustering và đã có dữ liệu đủ chất lượng).
- K-Means hoặc HDBSCAN.
- Topic modeling.
- Isolation Forest cho bài toán anomaly detection phù hợp.

Không nên đưa clustering/anomaly detection vào sản phẩm chỉ để tăng số lượng thuật toán. Mỗi model cần có câu hỏi nghiệp vụ, dữ liệu đầu vào và phương pháp đánh giá rõ ràng.

---

## 8. Data Collection & Sourcing Strategy

Dự án không tạo dữ liệu hoàn toàn thủ công. Chiến lược dữ liệu kết hợp **public datasets đã được kiểm tra quyền sử dụng**, chuẩn hóa thành ngữ cảnh thương mại điện tử Việt Nam và dữ liệu phát sinh từ chính quá trình chạy thử nghiệm hệ thống. Bộ dữ liệu demo được tổ chức thành **3 workspaces mẫu** để kiểm thử nghiệp vụ và khả năng cô lập dữ liệu multi-tenant.

> **Nguyên tắc minh bạch:** Các workspace `TechGear VN`, `Aura Fashion` và `GlowSkin Cosmetics` là cửa hàng giả lập phục vụ demo, không đại diện cho doanh nghiệp có thật. Dữ liệu công khai sau khi xử lý vẫn phải được ghi rõ nguồn; dữ liệu do Faker tạo ra là dữ liệu tổng hợp, không phải dữ liệu khách hàng Việt Nam có thật.

### 8.1. Vietnamese Ticket & Customer Support Conversation Data (Hugging Face)

Sử dụng các bộ dữ liệu sau làm nguồn khởi tạo cho ticket và hội thoại CSKH tiếng Việt:

| Dataset | Nội dung dự kiến khai thác | Cách sử dụng |
|---|---|---|
| `ura-hcmut/Vietnamese-Customer-Support-QA` | Cặp câu hỏi – câu trả lời hỗ trợ khách hàng | Chuyển các tình huống phù hợp thành ticket hoặc knowledge/Q&A examples; rà soát và gán nhãn intent |
| `5CD-AI/Vietnamese-Ecommerce-Multi-turn-Chat` | Hội thoại thương mại điện tử nhiều lượt | Chuyển thành ticket và chuỗi `messages`, giữ đúng thứ tự lượt nói và vai trò người tham gia |
| `minhtoan/vietnamese-comment-sentiment` | Bình luận tiếng Việt có nhãn cảm xúc | Bổ sung dữ liệu cho baseline sentiment; không mặc định xem bình luận mạng xã hội là ticket CSKH |

**Quy trình xử lý:**

1. Ghi nhận dataset ID, revision/commit hoặc phiên bản, split gốc, schema và license hiển thị trên dataset card.
2. Tải và lưu bản gốc trong vùng `raw/` ở local (không commit dữ liệu thô nếu license, dung lượng hoặc điều khoản không cho phép).
3. Chuẩn hóa về schema nội bộ: `source_id`, `conversation_id`, `message_id`, `role`, `text`, `intent_label`, `sentiment_label`, `language`, `workspace_id` và metadata cần thiết.
4. Với multi-turn conversation, giữ nguyên thứ tự hội thoại; không tách một lượt trả lời khỏi context nếu điều đó làm thay đổi ý nghĩa.
5. Nhãn intent dùng taxonomy của CommerceOps AI. Chỉ map tự động khi nhãn nguồn tương đương rõ ràng; các trường hợp còn lại phải được gán nhãn hoặc review thủ công.
6. Lọc duplicate, nội dung rác, dữ liệu ngoài phạm vi và thông tin nhận dạng cá nhân nếu có.

**Lưu ý về domain mismatch:** `vietnamese-comment-sentiment` được dùng làm nguồn bổ sung cho sentiment, không trộn vô điều kiện với ticket CSKH. Cần đánh giá riêng trên một tập ticket tiếng Việt được review thủ công để đo khả năng tổng quát hóa sang ngữ cảnh chăm sóc khách hàng.

### 8.2. Customer & Relational Order Data (Kaggle – Olist)

Sử dụng **`Brazilian E-Commerce Public Dataset by Olist`** trên Kaggle làm nguồn tham khảo cấu trúc dữ liệu thương mại điện tử và quan hệ giữa các thực thể.

Các bảng/thuộc tính phù hợp để khảo sát và trích xuất (tùy schema thực tế của phiên bản dataset):

- Orders: trạng thái đơn hàng và các mốc thời gian đặt hàng, xác nhận, giao cho đơn vị vận chuyển, giao thành công hoặc ước tính giao hàng.
- Order items: sản phẩm, số lượng, giá trị và seller liên quan.
- Customers: quan hệ khách hàng – đơn hàng; không giữ định danh cá nhân nguồn trong dữ liệu demo.
- Payments: phương thức và thông tin thanh toán cần thiết cho use case.
- Reviews: điểm đánh giá và nội dung nhận xét nếu phù hợp với quyền sử dụng.

**Chuẩn hóa thành 3 workspaces mẫu:**

| Workspace demo | Ngành hàng giả lập | Quy tắc mapping dữ liệu |
|---|---|---|
| `TechGear VN` | Thiết bị điện tử, phụ kiện công nghệ | Gom các nhóm sản phẩm phù hợp thành catalog điện tử giả lập |
| `Aura Fashion` | Thời trang, phụ kiện | Gom các nhóm sản phẩm phù hợp thành catalog thời trang giả lập |
| `GlowSkin Cosmetics` | Mỹ phẩm, chăm sóc da | Gom các nhóm sản phẩm phù hợp thành catalog làm đẹp giả lập |

Quy tắc transform:

1. Dùng dữ liệu Olist để tham khảo cấu trúc quan hệ, trạng thái và lifecycle của đơn hàng; không mô tả dữ liệu Brazil gốc như dữ liệu giao dịch tại Việt Nam.
2. Tạo `organization_id`/`workspace_id` riêng cho từng cửa hàng mẫu. Phân phối sản phẩm và đơn hàng theo mapping category được ghi rõ trong script/config.
3. Thay customer name, email, phone và địa chỉ hiển thị bằng dữ liệu tổng hợp do `Faker` với locale `vi_VN` tạo ra. Không giữ lại dữ liệu nhận dạng của nguồn trong bản demo đã Việt hóa.
4. Nếu Olist không có đủ category phù hợp cho một workspace, tạo catalog/product fixture tổng hợp riêng cho workspace đó; đánh dấu rõ record nào được transform từ Olist và record nào do Faker/script tạo mới. Không ép một sản phẩm không phù hợp vào ngành hàng chỉ để lấp dữ liệu.
5. Tạo ID nội bộ mới cho customer, order, product và các thực thể liên quan; duy trì foreign-key relationship và tính nhất quán giữa các bảng sau transform.
6. Chuẩn hóa currency, trạng thái và tên trường về schema của ứng dụng. Không tự quy đổi hoặc suy diễn giá trị tiền tệ nếu không có quy tắc được ghi lại.
7. Dùng seed cố định cho các bước sinh dữ liệu để có thể tái tạo dataset demo trong các lần chạy sau.
8. Gắn metadata nguồn (`source_dataset`, `source_record_id` dạng nội bộ/đã kiểm soát, `transformation_version`) để truy vết mà không làm lộ định danh nguồn không cần thiết.

Dữ liệu sau mapping là **dữ liệu demo đã biến đổi/tổng hợp**, không phải dữ liệu kinh doanh thực tế của ba cửa hàng. Nếu dùng dữ liệu Olist để xây dựng demo, cần tuân thủ license và điều khoản của Kaggle/dataset tại thời điểm tải.

### 8.3. Knowledge Base & Workspace-specific Documents

Xây dựng ba bộ tài liệu `.md` riêng, mỗi bộ mô phỏng chính sách của một cửa hàng:

```text
data/knowledge_base/
├── techgear-vn/
│   ├── shipping-policy.md
│   ├── return-warranty-policy.md
│   ├── payment-faq.md
│   └── product-faq.md
├── aura-fashion/
│   ├── shipping-policy.md
│   ├── return-exchange-policy.md
│   ├── payment-faq.md
│   └── product-faq.md
└── glowskin-cosmetics/
    ├── shipping-policy.md
    ├── return-refund-policy.md
    ├── product-usage-faq.md
    └── product-faq.md
```

- Đây là chính sách giả lập được viết cho mục đích kiểm thử, phải ghi rõ `Demo policy – not an actual merchant policy` trong metadata hoặc nội dung tài liệu.
- Mỗi document phải được gắn đúng `workspace_id` khi ingestion.
- Mọi truy vấn retrieval phải filter theo workspace trước khi context được đưa vào LLM.
- Tạo test xác nhận tài liệu thuộc `TechGear VN` không thể xuất hiện trong kết quả retrieval của `Aura Fashion` hoặc `GlowSkin Cosmetics`, và ngược lại.
- Có thể tạo một số câu hỏi kiểm thử có nội dung gần giống nhau giữa các workspace để phát hiện lỗi rò rỉ dữ liệu tenant.

### 8.4. System-generated Operational Data

Trong quá trình chạy thử nghiệm, hệ thống tự ghi nhận dữ liệu vận hành phát sinh:

- `ticket_events`: trạng thái, phân công, thời điểm thay đổi và actor.
- `feedback`: accept/edit/reject đối với gợi ý AI và nhận xét của nhân viên.
- `ai_predictions`/`ai_suggestions`: model/prompt version, kết quả dự đoán, trạng thái review và thời điểm xử lý.
- First response time, resolution time và SLA status được tính từ event timestamp theo định nghĩa thống nhất.

Các số liệu này chỉ được gọi là **dữ liệu thử nghiệm phát sinh từ ứng dụng**. Không trình bày chúng như số liệu vận hành của doanh nghiệp thật hoặc bằng chứng cải thiện hiệu suất kinh doanh nếu chưa có pilot thực tế và phương pháp đo phù hợp.

### 8.5. Data Pipeline & Dataset Organization

```text
Public Sources
  ├── Hugging Face: Vietnamese support / e-commerce conversations
  ├── Hugging Face: Vietnamese comment sentiment
  └── Kaggle: Olist e-commerce relational dataset
             |
             v
       Raw / Source Snapshot
             |
             v
   Validation, Cleaning & PII Review
             |
             v
      Schema Normalization
             |
       +-----+-------------------+
       |                         |
       v                         v
 Ticket / Message Data    Olist-derived Demo Data
       |                         |
       +------------+------------+
                    |
                    v
       Workspace Assignment / Mapping
          |          |          |
          v          v          v
      TechGear    Aura       GlowSkin
          |          |          |
          +----------+----------+
                    |
                    v
        PostgreSQL Application Database
                    |
          +---------+----------+
          |                    |
          v                    v
     ML Training          RAG Knowledge Base
          |                    |
          v                    v
       Evaluation        Gemini Embedding API
```

Cấu trúc thư mục dữ liệu đề xuất:

```text
data/
├── README.md                  # Nguồn, license, attribution, cách tái tạo
├── manifests/                 # Dataset IDs, revisions, schema và transform version
├── raw/                       # Snapshot gốc; mặc định không commit lên Git
├── interim/                   # Dữ liệu sau cleaning/normalization trung gian
├── processed/                 # Dataset đã chuẩn hóa dùng cho ứng dụng/ML
├── samples/                   # Mẫu nhỏ được phép commit để chạy demo/tests
├── knowledge_base/
│   ├── techgear-vn/
│   ├── aura-fashion/
│   └── glowskin-cosmetics/
└── scripts/
    ├── inspect_sources.py
    ├── normalize_hf_datasets.py
    ├── transform_olist.py
    ├── generate_vietnamese_fixtures.py
    └── validate_dataset.py
```

### 8.6. `data/README.md` – Dataset Documentation & License Tracking

Bắt buộc tạo `data/README.md` và ghi cho **từng dataset**:

- Tên và URL/ID chính xác của nguồn.
- Publisher/author và ngày truy cập/tải.
- Dataset revision, commit hoặc phiên bản đã sử dụng.
- License/terms hiển thị tại thời điểm tải và link tới điều khoản.
- Hạn chế sử dụng (commercial use, redistribution, attribution hoặc điều kiện khác nếu có).
- Các file/columns được sử dụng và mục đích sử dụng.
- Các bước cleaning, filtering, sampling, mapping và anonymization/transform.
- Tỷ lệ hoặc số lượng bản ghi được giữ lại, loại bỏ và lý do.
- Attribution/citation cần thiết.
- Cách chạy script để tái tạo dữ liệu đã xử lý.

**Không mặc định rằng dataset trên nền tảng công khai đồng nghĩa với dữ liệu được cấp phép tự do cho mọi mục đích.** Trước khi tải và đưa vào repository/demo, phải kiểm tra dataset card, license và điều khoản đi kèm. Nếu license không rõ ràng hoặc không cho phép mục đích dự kiến, không phân phối lại bản dữ liệu đó; chỉ ghi nhận nguồn và thay bằng dữ liệu khác có quyền sử dụng phù hợp.

### 8.7. Initial Dataset Target & Quality Controls

Mục tiêu ban đầu là tạo một bộ curated dataset gồm khoảng **500–1.000 ticket/conversation examples đã được review** để xây dựng baseline và đánh giá ban đầu. Đây là mục tiêu của portfolio, không phải quy mô đủ để bảo đảm chất lượng production. Có thể lấy mẫu từ public datasets và bổ sung nhãn thủ công; không cần tự viết toàn bộ dữ liệu từ đầu.

Các kiểm soát chất lượng bắt buộc:

- Duy trì data dictionary và annotation guideline cho intent/sentiment/priority.
- Phân tách train/validation/test theo conversation hoặc customer/thread phù hợp, tránh các lượt của cùng một hội thoại lọt vào nhiều split.
- Deduplicate exact và near-duplicate trước khi chia tập.
- Kiểm tra class imbalance và báo cáo metrics theo từng lớp.
- Kiểm tra ngẫu nhiên các mẫu sau mapping/translation/normalization.
- Không dùng Faker để tạo dữ liệu rồi gắn nhãn là dữ liệu khách hàng thật.
- Ẩn danh hoặc loại bỏ PII; kiểm tra lại sau transform.
- Kiểm tra referential integrity của customer/order/items sau khi chuyển đổi Olist.
- Kiểm tra mỗi record nghiệp vụ có workspace hợp lệ và mọi query có tenant filter.
- Lưu script, seed và version để có thể tái tạo dataset.

---

## 9. Database Design

### 9.1. Core Tables

| Table | Responsibility |
|---|---|
| `organizations` | Workspace/cửa hàng |
| `users` | Tài khoản người dùng |
| `memberships` | Quan hệ user–organization và role |
| `customers` | Hồ sơ khách hàng |
| `orders` | Dữ liệu đơn hàng |
| `tickets` | Ticket hỗ trợ |
| `messages` | Nội dung hội thoại |
| `ticket_events` | Lịch sử thay đổi ticket |
| `knowledge_documents` | Metadata tài liệu |
| `knowledge_chunks` | Nội dung chunk, embedding vector từ Gemini API và metadata |
| `ai_predictions` | Kết quả dự đoán AI/ML |
| `ai_suggestions` | Câu trả lời AI đề xuất |
| `feedback` | Đánh giá của nhân viên |
| `audit_logs` | Nhật ký hoạt động quan trọng |
| `background_jobs` | Trạng thái ingestion/embedding jobs chạy bằng BackgroundTasks |

### 9.2. Relationship Overview

```text
Organization
    |
    +---- Users / Memberships
    |
    +---- Customers
    |        |
    |        +---- Orders
    |        |
    |        +---- Tickets
    |                  |
    |                  +---- Messages
    |                  +---- Ticket Events
    |                  +---- AI Predictions
    |                  +---- AI Suggestions
    |
    +---- Knowledge Documents
    |        |
    |        +---- Knowledge Chunks
    |
    +---- Feedback / Audit Logs
```

### 9.3. Multi-Tenancy Requirements

- Dữ liệu nghiệp vụ phải gắn với `organization_id`.
- Kiểm tra membership và role tại backend cho từng request.
- Không tin `organization_id` do client tự gửi nếu chưa xác minh quyền.
- Với pgvector/RAG, filter theo organization trước khi context được sử dụng.
- Cân nhắc PostgreSQL Row-Level Security khi kiến trúc và khả năng vận hành đã sẵn sàng.
- Viết integration tests xác nhận user của organization A không thể truy cập dữ liệu organization B.

---

## 10. Backend API Design

Base path: `/api/v1`

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/register` | Đăng ký |
| POST | `/auth/login` | Đăng nhập |
| POST | `/auth/refresh` | Làm mới token/session nếu triển khai |
| GET | `/tickets` | Danh sách ticket |
| POST | `/tickets` | Tạo ticket |
| GET | `/tickets/{id}` | Chi tiết ticket |
| PATCH | `/tickets/{id}` | Cập nhật ticket |
| POST | `/tickets/{id}/messages` | Thêm message |
| POST | `/tickets/{id}/classify` | Chạy classification |
| POST | `/tickets/{id}/suggest-reply` | Tạo câu trả lời đề xuất |
| POST | `/tickets/{id}/assign` | Phân công ticket |
| POST | `/knowledge/upload` | Upload tài liệu, trả `202 Accepted` và `job_id` |
| GET | `/jobs/{id}` | Theo dõi trạng thái ingestion/background job |
| GET | `/knowledge` | Danh sách tài liệu |
| GET | `/knowledge/{id}` | Chi tiết tài liệu |
| DELETE | `/knowledge/{id}` | Xóa tài liệu và dữ liệu liên quan theo chính sách |
| POST | `/imports/customers` | Import customer CSV |
| POST | `/imports/orders` | Import order CSV |
| POST | `/imports/tickets` | Import ticket CSV |
| GET | `/analytics/overview` | Dashboard tổng quan |
| GET | `/analytics/issues` | Nhóm vấn đề |
| POST | `/feedback` | Gửi feedback cho AI suggestion |

### API Engineering Requirements

- Pydantic request/response validation.
- Authentication và authorization.
- Pagination, filtering và sorting.
- Consistent error response format.
- API versioning.
- Rate limiting cho endpoint tốn chi phí hoặc dễ bị lạm dụng.
- Idempotency cho một số thao tác import/webhook nếu cần.
- Structured logging và request correlation ID.
- OpenAPI/Swagger documentation.

---

## 11. Frontend Pages & UX

### 11.1. Main Pages

| Page | Main contents |
|---|---|
| Login/Register | Authentication |
| Dashboard | KPI, ticket trends, issue categories |
| Ticket Inbox | Danh sách, filter, search, status, priority |
| Ticket Detail | Conversation, order context, AI insights, suggested reply |
| Customer Detail | Customer profile, order/ticket history |
| Orders | Order list and search |
| Knowledge Base | Upload, list, search and manage documents |
| Analytics | Trends, category distribution, SLA and team metrics |
| AI Evaluation | Model/prompt version and evaluation summary |
| Workspace Settings | Members, roles and workspace settings |

### 11.2. Ticket Detail – Primary Screen

Đây là màn hình thể hiện rõ nhất giá trị sản phẩm.

Cần có:

- Nội dung ticket và hội thoại.
- Customer profile.
- Order context khi có dữ liệu khớp.
- Category prediction.
- Sentiment và priority suggestion.
- Lý do dự đoán.
- Related knowledge sources.
- AI-generated suggested reply.
- Accept / Edit / Reject actions.
- Feedback input.
- Ticket event timeline.

### 11.3. UI Direction

Phong cách tham khảo: Linear, Stripe và Intercom.

Ưu tiên:

- Giao diện SaaS gọn, rõ hierarchy.
- Navigation nhất quán.
- Bảng dữ liệu dễ lọc và tìm kiếm.
- Trạng thái ticket dễ nhận diện.
- Loading, empty, error và success states đầy đủ.
- Responsive ở mức phù hợp với ứng dụng quản trị.
- Accessibility cơ bản cho form và thao tác chính.

---

## 12. Evaluation Strategy

### 12.1. ML Metrics

| Module | Metrics |
|---|---|
| Ticket Classification | Accuracy, Precision, Recall, Macro-F1, Confusion Matrix |
| Sentiment | Macro-F1, per-class Precision/Recall |
| Priority | Recall của lớp high-priority, Precision, false-negative review |
| Retrieval | Recall@K, MRR, relevant-context rate |
| RAG | Citation coverage, groundedness, answer relevance, unsupported-answer rate |

### 12.2. Product/Business Metrics

| Metric | Definition |
|---|---|
| Average First Response Time | Thời gian trung bình từ lúc tạo ticket đến phản hồi đầu tiên |
| Average Resolution Time | Thời gian trung bình để giải quyết ticket |
| SLA Breach Rate | Tỷ lệ ticket vượt SLA |
| AI Suggestion Acceptance Rate | Tỷ lệ suggestion được nhân viên chấp nhận, có thể tính riêng accept nguyên bản và accept sau chỉnh sửa |
| Ticket Classification Coverage | Tỷ lệ ticket có kết quả phân loại hợp lệ |
| Top Issue Categories | Nhóm vấn đề phổ biến theo khoảng thời gian |

### 12.3. Evaluation Rules

- Giữ một test set cố định để so sánh các phiên bản.
- Không điều chỉnh prompt trên test set rồi công bố kết quả trên chính test set đó.
- Ghi lại model version, prompt version và embedding version.
- Đánh giá theo từng category, không chỉ đưa một điểm tổng.
- RAG cần đánh giá riêng retrieval và generation.
- AI acceptance rate không tự động chứng minh chất lượng; cần kết hợp human review và chất lượng kết quả.
- Không tạo số liệu kết quả giả để đưa vào README hoặc CV.

---

## 13. Security, Privacy & Reliability

### 13.1. Security Checklist

- [ ] Password hashing bằng thuật toán phù hợp.
- [ ] Authentication và role-based authorization.
- [ ] Workspace-level data isolation.
- [ ] Kiểm tra quyền sở hữu tài nguyên ở backend.
- [ ] Validate file type, extension, MIME type và file size.
- [ ] Không ghi API keys/secrets vào repository.
- [ ] Dùng `.env` và cung cấp `.env.example` không chứa secret.
- [ ] Ẩn danh PII trong log và dữ liệu demo.
- [ ] Rate limiting cho endpoint nhạy cảm.
- [ ] Kiểm soát prompt injection và dữ liệu không đáng tin cậy trong RAG.
- [ ] Audit các hành động quan trọng.
- [ ] Có backup/restore plan cho database demo/production.

### 13.2. Testing Plan

| Test Type | Tool | Target |
|---|---|---|
| Backend Unit Test | Pytest | Service, validation, business rules |
| API Integration Test | Pytest + HTTPX | API, database, authorization |
| Frontend Unit Test | Vitest | Components and utilities |
| E2E Test | Playwright | Main user workflows |
| ML Evaluation | Scikit-learn/custom scripts | Model quality |
| RAG Evaluation | Custom evaluation set | Retrieval and answer quality |

### 13.3. Production Readiness

- Docker Compose chỉ dùng để đóng gói và kiểm thử demo ở tuần 8; local development chạy trực tiếp trên Windows.
- Nginx reverse proxy.
- HTTPS trên môi trường public.
- GitHub Actions chạy lint, tests và build.
- Structured logging.
- Health checks.
- Background job status, error logging và retry/reprocess có kiểm soát cho tác vụ MVP.
- Database migration và backup.
- Error monitoring.
- Giới hạn chi phí và tần suất gọi LLM.

---

## 14. Eight-Week Roadmap

Giả định: một người thực hiện, khoảng 20–30 giờ/tuần. Nếu thời gian thực tế ít hơn, ưu tiên MVP và giảm scope advanced.

### Week 1 – Product Discovery & System Design

**Tasks:**
- [ ] Xác định persona và use cases.
- [ ] Phỏng vấn 3–5 người thuộc nhóm khách hàng mục tiêu.
- [ ] Viết PRD và xác định MVP scope.
- [ ] Vẽ user flow.
- [ ] Phác thảo UI/UX.
- [ ] Thiết kế ERD.
- [ ] Thiết kế system architecture.
- [ ] Xác định data schema và CSV format.
- [ ] Kiểm tra dataset cards, schema, revisions và license/terms của các nguồn Hugging Face và Kaggle dự kiến dùng.
- [ ] Chốt mapping data model cho 3 workspace mẫu: TechGear VN, Aura Fashion và GlowSkin Cosmetics.

**Deliverables:**
- PRD.
- Problem Validation Notes.
- ERD.
- Architecture Diagram.
- Initial UI wireframes.
- Data source/license inventory và workspace data-mapping specification.

### Week 2 – Backend Foundation & Authentication

**Tasks:**
- [ ] Khởi tạo FastAPI project.
- [ ] Tạo cloud PostgreSQL database (Supabase hoặc Neon) và bật pgvector.
- [ ] Thiết lập SQLAlchemy và Alembic.
- [ ] Tạo organization, user và membership models.
- [ ] Implement authentication.
- [ ] Implement RBAC.
- [ ] Thiết lập response/error conventions.
- [ ] Kiểm tra kết nối cloud PostgreSQL/pgvector từ backend local.
- [ ] Viết unit/integration tests cho auth và access control.

**Deliverables:**
- Backend foundation.
- Database migrations.
- Authentication/RBAC APIs.
- Local development trên Windows và cloud PostgreSQL/pgvector.

### Week 3 – Full Stack Core Features

**Tasks:**
- [ ] Khởi tạo Next.js + TypeScript.
- [ ] Thiết lập UI component system.
- [ ] Xây dựng dashboard layout và navigation.
- [ ] Implement ticket CRUD.
- [ ] Implement customer management.
- [ ] Implement order management.
- [ ] Implement CSV import cơ bản.
- [ ] Seed 3 workspace demo cùng customer/order/ticket/policy data đã chuẩn hóa.
- [ ] Kết nối frontend với backend.
- [ ] Thêm pagination, search và filters.

**Deliverables:**
- Functional web application.
- Ticket/customer/order workflows.
- CSV import flow.

### Week 4 – Machine Learning Integration

**Tasks:**
- [ ] Xây dựng ticket taxonomy.
- [ ] Viết annotation guidelines.
- [ ] Tải/chọn mẫu từ các nguồn Hugging Face đã được kiểm tra license và revision.
- [ ] Chuẩn hóa ticket/Q&A và multi-turn dialogue thành schema nội bộ.
- [ ] Tách riêng sentiment source và kiểm tra domain mismatch.
- [ ] Xây dựng script transform Olist thành dữ liệu demo cho 3 workspace bằng Faker `vi_VN`.
- [ ] Kiểm tra duplicate, PII, class balance và referential integrity.
- [ ] Train TF-IDF + Logistic Regression/LinearSVC baseline.
- [ ] Serialize toàn bộ sklearn Pipeline thành file `.joblib` và kiểm tra load/inference trong FastAPI.
- [ ] Đánh giá classification.
- [ ] Xây dựng sentiment/priority baseline.
- [ ] Lưu model version và metrics.
- [ ] Tích hợp prediction service vào FastAPI.
- [ ] Hiển thị prediction trong Ticket Detail.

**Deliverables:**
- ML training/evaluation scripts.
- Reproducible data preparation scripts và dataset manifest.
- Baseline model.
- Inference API.
- Evaluation report đầu tiên.

### Week 5 – RAG & AI Assistant

**Tasks:**
- [ ] Implement document upload.
- [ ] API upload trả `202 Accepted` và `job_id`; xử lý trích xuất/embedding bằng `BackgroundTasks`.
- [ ] File validation và giới hạn kích thước.
- [ ] Text extraction và cleaning.
- [ ] Chunking và metadata.
- [ ] Gọi Gemini Embedding API (`gemini-embedding-001`, sau khi xác nhận model ID/endpoint hiện hành).
- [ ] Batch embedding với kích thước giới hạn và xử lý rate limit/retry.
- [ ] Lưu vectors bằng pgvector.
- [ ] Implement workspace-filtered retrieval.
- [ ] Tích hợp LLM response generation.
- [ ] Trả nguồn tài liệu và citation metadata.
- [ ] Xử lý trường hợp không đủ context.

**Deliverables:**
- Knowledge Base.
- RAG pipeline.
- AI suggested reply có nguồn tham chiếu.

### Week 6 – Workflow, Feedback & Analytics

**Tasks:**
- [ ] Implement Accept/Edit/Reject AI suggestion.
- [ ] Lưu feedback và suggestion version.
- [ ] Lưu ticket events.
- [ ] Thu thập feedback và operational timestamps phát sinh trong quá trình test.
- [ ] Hoàn thiện document ingestion bằng FastAPI `BackgroundTasks`.
- [ ] Tạo bảng theo dõi background job trong PostgreSQL và endpoint xem trạng thái job.
- [ ] Bổ sung batch limit, error handling và thao tác retry/reprocess có kiểm soát.
- [ ] Implement SLA rules cơ bản.
- [ ] Xây dựng dashboard analytics.
- [ ] Tạo báo cáo category và response/resolution time.

**Deliverables:**
- End-to-end support workflow.
- Feedback collection.
- Background processing bằng FastAPI `BackgroundTasks` với job status lưu trong PostgreSQL.
- Operations dashboard.

### Week 7 – Testing, Security & Optimization

**Tasks:**
- [ ] Viết backend unit/integration tests.
- [ ] Viết frontend tests cho luồng chính.
- [ ] Viết Playwright E2E tests.
- [ ] Test workspace isolation trên customer/order/ticket và RAG documents.
- [ ] Test data preparation: duplicate, PII review, schema validation và train/test leakage.
- [ ] Test file upload validation.
- [ ] Test RAG retrieval và citation.
- [ ] Chạy ML evaluation trên test set cố định.
- [ ] Kiểm tra prompt injection cơ bản.
- [ ] Tối ưu query và xử lý lỗi.
- [ ] Thêm structured logging và health checks.

**Deliverables:**
- Test suite.
- Security checklist/report.
- ML/RAG evaluation report.
- Stabilized MVP.

### Week 8 – Deployment & Portfolio Packaging

**Tasks:**
- [ ] Tạo Dockerfile và Docker Compose để đóng gói demo ở tuần cuối.
- [ ] Kiểm thử containerized build; không đổi quy trình code local hằng ngày sang Docker.
- [ ] Thiết lập CI/CD với GitHub Actions.
- [ ] Deploy frontend và backend.
- [ ] Cấu hình database và secrets an toàn.
- [ ] Thêm demo data đã kiểm soát.
- [ ] Hoàn thiện README.
- [ ] Hoàn thiện architecture/ERD diagrams.
- [ ] Chụp screenshots.
- [ ] Quay demo video.
- [ ] Viết project case study.
- [ ] Chuẩn bị nội dung CV dựa trên kết quả thật.

**Deliverables:**
- Public demo deployment.
- GitHub repository hoàn chỉnh.
- README và documentation.
- Demo video.
- Portfolio case study.

---

## 15. GitHub Repository Structure

```text
commerceops-ai/
│
├── frontend/
│   ├── app/
│   ├── components/
│   ├── features/
│   ├── hooks/
│   ├── services/
│   └── types/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── repositories/
│   │   └── tasks/          # FastAPI BackgroundTasks handlers
│   ├── migrations/
│   └── tests/
│
├── ai/
│   ├── classification/
│   │   ├── train.py
│   │   ├── inference.py
│   │   └── artifacts/   # .joblib model files; add to Git LFS or exclude if too large
│   ├── sentiment/
│   ├── rag/
│   ├── embeddings/
│   ├── analytics/
│   └── evaluation/
│
├── data/
│   ├── README.md              # Dataset sources, licenses, attribution, transforms
│   ├── manifests/             # Dataset revisions and transform versions
│   ├── raw/                   # Local-only source snapshots; normally gitignored
│   ├── interim/
│   ├── processed/
│   ├── samples/               # Small, redistributable demo/test fixtures
│   ├── knowledge_base/
│   │   ├── techgear-vn/
│   │   ├── aura-fashion/
│   │   └── glowskin-cosmetics/
│   └── scripts/               # Inspect, normalize, transform and validate data
│
├── infrastructure/
│   ├── README.md
│   └── scripts/
│
├── docs/
│   ├── architecture.md
│   ├── database.md
│   ├── api.md
│   ├── ml-evaluation.md
│   └── deployment.md
│
├── .github/
│   └── workflows/
│
├── .env.example
├── README.md
└── LICENSE
```

---

## 16. Definition of Done

MVP chỉ được xem là hoàn thành khi các tiêu chí sau được đáp ứng:

### Product & Full Stack

- [ ] Người dùng đăng ký/đăng nhập được.
- [ ] Người dùng tạo và tham gia workspace theo quyền được cấp.
- [ ] Có role-based access control.
- [ ] Import được ticket, customer và order từ CSV theo format đã định nghĩa.
- [ ] Tạo, xem, cập nhật, phân công và đóng ticket được.
- [ ] Có lịch sử hoạt động của ticket.
- [ ] Dashboard sử dụng dữ liệu phát sinh từ database của ứng dụng.
- [ ] Có 3 workspace demo được seed bằng dữ liệu đã chuẩn hóa và chính sách Knowledge Base riêng.
- [ ] Có `data/README.md` ghi nguồn, revision, license/terms, attribution và các bước biến đổi của từng public dataset.
- [ ] Dữ liệu public đã biến đổi và dữ liệu Faker được nhận diện rõ là demo/synthetic, không gắn nhãn dữ liệu nội bộ của doanh nghiệp thật.
- [ ] Có script tái tạo dữ liệu demo và kiểm tra referential integrity sau transform Olist.

### AI/ML

- [ ] Ticket classification chạy qua backend API.
- [ ] Có baseline và evaluation report.
- [ ] Classification pipeline được lưu/nạp bằng `.joblib` và inference không cần tải model Transformer local.
- [ ] Sentiment/priority có kết quả và lý do đề xuất.
- [ ] Upload và ingest được tài liệu.
- [ ] RAG truy xuất được tài liệu liên quan trong đúng workspace.
- [ ] AI suggestion có nguồn tham chiếu.
- [ ] Nhân viên có thể accept, edit hoặc reject.
- [ ] Lưu model/prompt version và feedback.

### Engineering & Deployment

- [ ] Backend có unit/integration tests.
- [ ] Frontend có tests cho thành phần/luồng trọng yếu.
- [ ] Có ít nhất một E2E test cho workflow chính.
- [ ] Có test xác nhận dữ liệu giữa các workspace không bị truy cập chéo.
- [ ] Toàn bộ hệ thống có Dockerfile/Docker Compose để đóng gói và chạy demo ở giai đoạn cuối.
- [ ] Có CI pipeline.
- [ ] Có bản demo được deploy công khai hoặc hướng dẫn chạy local rõ ràng.
- [ ] README, API docs và architecture docs đầy đủ.

---

## 17. Portfolio & CV Strategy

### 17.1. What This Project Demonstrates

| Target Role | Evidence |
|---|---|
| Backend Developer | FastAPI, PostgreSQL/pgvector, REST API, RBAC, BackgroundTasks, testing |
| Full Stack Developer | Next.js, TypeScript, FastAPI, backend integration and end-to-end workflow |
| AI Engineer | Gemini API integration, RAG, embedding retrieval, citations and evaluation |
| ML Engineer | TF-IDF, Scikit-learn, training, inference, `.joblib` model artifacts, metrics and model versioning |
| Data Engineer | Data ingestion, ETL, data modeling, asynchronous pipelines |
| Data/Business Analyst | Operational KPIs, analytics, issue trends and business workflow |

### 17.2. Suggested CV Description

Chỉ sử dụng mô tả dưới đây sau khi các tính năng tương ứng đã được triển khai và kiểm thử. Bổ sung số liệu khi có kết quả đo thực tế.

**CommerceOps AI – AI-Powered Customer Support & Operations Platform**
*Tech Stack: Python, FastAPI, Next.js, TypeScript, PostgreSQL, pgvector, Gemini Embedding API, Scikit-learn, TF-IDF, FastAPI BackgroundTasks, Docker.*

- Developed a full-stack SaaS platform for customer support management, ticket tracking, order context, and operational analytics.
- Implemented ML-based ticket classification, sentiment analysis, and priority detection to support automated ticket triage.
- Built a RAG pipeline using document ingestion, embeddings, vector search, and LLMs to generate context-grounded response suggestions with source citations.
- Designed REST APIs, multi-tenant data architecture, role-based access control, and asynchronous background processing.
- Implemented model evaluation, API testing, CI/CD, and containerized deployment.

### 17.3. Evidence to Include in Portfolio

- Live demo URL.
- GitHub repository.
- Architecture diagram.
- Database ERD.
- Screenshots of main workflows.
- Short demo video.
- API documentation.
- ML evaluation report.
- RAG evaluation report.
- Test coverage/results where meaningful.
- Limitations and future improvements.

### 17.4. Metrics to Report Only After Measurement

- Number of test tickets and label distribution.
- Classification Macro-F1 and per-class Recall.
- Retrieval Recall@K / MRR.
- Citation coverage and unsupported-answer rate.
- First response and resolution time on the test workflow.
- AI suggestion acceptance rate from actual reviewer decisions.
- API latency and background task processing time.

Không tự đặt số liệu như phần trăm tiết kiệm thời gian, accuracy hoặc số lượng người dùng khi chưa có thử nghiệm chứng minh.

---

## 18. Risks, Limitations & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Không có dữ liệu thực | ML metrics thiếu tính đại diện | Bắt đầu với synthetic data có ghi nhãn rõ; tìm đối tác thử nghiệm và ẩn danh dữ liệu |
| Dữ liệu mất cân bằng | Model bỏ sót category ít gặp | Macro-F1, per-class metrics, class weighting và bổ sung dữ liệu |
| Hallucination từ LLM | Câu trả lời sai chính sách | RAG grounding, citations, fallback và human review |
| Cross-tenant data leakage | Rủi ro bảo mật nghiêm trọng | Organization filtering, authorization tests và audit |
| Chi phí LLM | Tăng chi phí vận hành | Rate limiting, caching phù hợp, token budgets và provider abstraction |
| Tích hợp API bên ngoài | Phụ thuộc quyền truy cập/chính sách API | MVP dùng CSV/webhook; chỉ tích hợp khi xác minh API chính thức |
| Scope quá lớn | Không hoàn thành MVP | Ưu tiên P0, hoãn integrations/agents/advanced ML |
| Background job interruption | Ingestion có thể dừng khi backend restart | Lưu job status, giới hạn batch, idempotent processing và hỗ trợ retry/reprocess; chỉ dùng cho workload MVP |

---

## 19. Immediate Next Steps

Trước khi code, hoàn thành các đầu việc sau theo thứ tự:

1. Phỏng vấn 3–5 người dùng mục tiêu và ghi nhận workflow CSKH hiện tại.
2. Viết PRD phiên bản 1 với phạm vi P0/P1 rõ ràng.
3. Chốt ticket categories và annotation guidelines.
4. Thiết kế ERD và quy tắc multi-tenancy.
5. Xác định CSV schema cho customers, orders và tickets.
6. Tạo GitHub repository và project board.
7. Khởi tạo backend/frontend skeleton, chạy trực tiếp trên Windows và kết nối cloud PostgreSQL/pgvector.
8. Triển khai một workflow vertical slice trước: tạo ticket → hiển thị trong inbox → mở ticket detail → cập nhật trạng thái.

**Recommended first milestone:** Hoàn thành một workflow ticket end-to-end chưa có AI. Khi phần nghiệp vụ ổn định, bổ sung classification, RAG và analytics theo từng module.

---

## 20. Project Success Criteria

Dự án được xem là thành công ở cấp độ portfolio khi:

1. Có một sản phẩm web hoạt động end-to-end, không chỉ là mockup hoặc chatbot độc lập.
2. Có workflow nghiệp vụ cụ thể và có thể demo.
3. Có backend API, database design, authentication và multi-tenant authorization.
4. Có ít nhất một mô hình ML được huấn luyện/đánh giá và tích hợp vào sản phẩm.
5. Có RAG pipeline với retrieval, citations và human review.
6. Có test suite và tài liệu đánh giá chất lượng.
7. Có bản deploy demo hoặc cách chạy local đáng tin cậy.
8. Có tài liệu mô tả rõ dữ liệu synthetic/real, giả định, giới hạn và những gì chưa triển khai.

> **Final principle:** Xây dựng một sản phẩm nhỏ nhưng hoàn chỉnh, có dữ liệu và kết quả đánh giá minh bạch sẽ có giá trị hơn một hệ thống lớn với nhiều tính năng chỉ dừng ở mức demo.
