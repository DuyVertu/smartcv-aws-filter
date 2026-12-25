# Chính sách lưu trữ/xóa dữ liệu & Phân tích chi phí mỗi CV (SmartCV-Filter)

## 1. Chính sách lưu trữ, bảo mật & tự động xóa dữ liệu (Data Retention Policy)

CV ứng viên chứa dữ liệu cá nhân nhạy cảm (PII: họ tên, email, số điện thoại, lịch sử làm việc), vì vậy hệ thống áp dụng nguyên tắc **giới hạn thời gian lưu giữ tối đa 30 ngày** trên toàn bộ tầng lưu trữ:

| Tầng dịch vụ | Tài nguyên | Biện pháp bảo mật | Chính sách lưu trữ & tự động xóa |
|---|---|---|---|
| **Amazon S3** | `smartcv-raw-905418039580` (`raw-cvs/`) | Block Public Access (100%), mã hóa SSE-KMS, Bucket Policy từ chối mọi yêu cầu không dùng HTTPS (`aws:SecureTransport = false`), truy cập xem file chỉ qua Presigned URL `SigV4` hết hạn sau **300 giây** | **S3 Lifecycle Rule:** Tự động hết hạn và xóa vĩnh viễn toàn bộ file PDF sau **30 ngày** |
| **Amazon DynamoDB** | `SmartCV-Rankings` | Mã hóa at-rest mặc định, chỉ truy cập qua IAM `LabRole` | **DynamoDB TTL:** Bật TTL trên thuộc tính `ttl_expire_at` (epoch hiện tại + `30 * 86400` giây do `smartcv-extract-score` ghi sẵn) để tự động dọn bản ghi xếp hạng sau **30 ngày** |
| **Amazon SQS** | `smartcv-ingest-queue` & `smartcv-dlq` | Giới hạn truy cập nội bộ AWS | Retention mặc định (4 ngày cho hàng đợi chính, tối đa 14 ngày cho `smartcv-dlq` để đội vận hành điều tra file lỗi) |
| **Amazon CloudWatch Logs** | 3 Log Groups của Lambda | Chỉ ghi metadata (`cv_id`, `years_exp`, `PipelineLatencyMs`), **không** ghi toàn văn nội dung CV hay PII vào log | **Log Retention:** Đặt thời hạn **30 ngày** (thay vì `Never expire`) để kiểm soát chi phí và vòng đời nhật ký |
| **Amazon API Gateway** | `SmartCV-Recruiter-API` (`prod`) | Bắt buộc `x-api-key` trên toàn bộ endpoint nghiệp vụ; Usage Plan giới hạn `10 req/s`, `Burst 20`, `5.000 req/ngày`; CORS kiểm soát header; không lưu API Key thật trong Git | Không lưu trữ trạng thái dữ liệu ứng viên |

---

## 2. Phân tích chi phí ước tính trên mỗi CV (`us-east-1`, On-Demand)

Giả định chuẩn đo thực tế trên hệ thống: mỗi CV có độ dài **1 trang** (và so sánh thêm kịch bản **2 trang**), được chấm đồng thời trên **4 JD** (4 lượt ghi DynamoDB), thực thi **~7 chuyển trạng thái** trên Step Functions Standard, Lambda chạy ~250 ms ở mức 256 MB.

| Dịch vụ AWS | Đơn giá tham chiếu (`us-east-1`) | Lượng tiêu thụ / 1 CV (1 trang) | Chi phí / 1 CV (USD) | Tỷ trọng |
|---|---|---|---:|---:|
| **Amazon Textract** (`StartDocumentTextDetection`) | $1.50 / 1.000 trang | 1 trang PDF | $0.001500 | ~88.5% |
| **AWS Step Functions** (Standard) | $0.025 / 1.000 state transitions | ~7 chuyển trạng thái | $0.000175 | ~10.3% |
| **AWS Lambda** (3 hàm, 256 MB) | $0.20 / 1M requests + $0.00001667 / GB-s | 2 lượt gọi pipeline (~0.3s) | $0.000002 | ~0.1% |
| **Amazon DynamoDB** (On-Demand) | $1.25 / 1M WCU (hoặc tương đương) | 4 lượt `PutItem` + 1 lượt `Scan` 4 JD | $0.000006 | ~0.4% |
| **Amazon S3 + KMS + SQS + Logs** | S3 Put/Storage + KMS API + SQS | 1 Put, 1 Get, 2 SQS msg, ~2 KB log | $0.000012 | ~0.7% |
| **Tổng cộng (CV 1 trang)** | | | **~$0.001695 / CV** | **100%** |
| **Tổng cộng (CV 2 trang)** | Textract tăng gấp đôi ($0.003000) | 2 trang PDF | **~$0.003195 / CV** | — |

### 2.1. Dự phóng chi phí theo quy mô (tỷ giá tham khảo 25.000 VNĐ/USD)

| Quy mô xử lý | Chi phí kịch bản CV 1 trang | Chi phí kịch bản CV 2 trang |
|---|---:|---:|
| **100 CV** *(lô thử nghiệm Tuần 2)* | ~$0.17 (~4.250 VNĐ) | ~$0.32 (~8.000 VNĐ) |
| **1.000 CV / tháng** | ~$1.70 (~42.500 VNĐ) | ~$3.20 (~80.000 VNĐ) |
| **10.000 CV / tháng** | ~$16.95 (~423.750 VNĐ) | ~$31.95 (~798.750 VNĐ) |

### 2.2. Nhận xét và hướng tối ưu chi phí
1. **Điểm nghẽn chi phí nằm ở Amazon Textract (~88–94%):** Toàn bộ hạ tầng Serverless còn lại (Step Functions, Lambda, SQS, DynamoDB, S3) chỉ tốn chưa tới 12% tổng hóa đơn.
2. **Đề xuất tối ưu (Hybrid Extraction):** Bổ sung bước kiểm tra nhanh bằng thư viện đọc text thuần (như `pypdf` / `pdfplumber`) ngay trong Lambda. Nếu PDF có sẵn lớp văn bản rõ ràng (digital PDF) thì trích xuất trực tiếp với chi phí gần như $0; chỉ định tuyến sang Amazon Textract cho các file PDF dạng ảnh chụp/scan — giúp cắt giảm **70–85% chi phí** khi vận hành thực tế.
3. **Tối ưu Step Functions:** Có thể cân nhắc dùng **Express Workflows** nếu quy trình xử lý đồng bộ rút xuống dưới 5 phút, hoặc giữ Standard Workflows để bảo toàn lịch sử kiểm toán và cơ chế đảm bảo chạy đúng một lần (exactly-once).
