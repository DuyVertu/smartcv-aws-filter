# Worklog - SmartCV Filter (AWS Serverless)
- Sinh viên thực hiện: Nguyễn Khánh Duy - 22110119
- Region: us-east-1 | Role: LabRole

| Tuần | Ngày | Phiên | Công việc đã thực hiện | Số giờ | Minh chứng |
|---|---|---|---|---:|---|
| Tuần 1 | 2026-12-11 | Phiên 1 | Tạo repo Git, vẽ kiến trúc v1, tạo jds.json | 2.5 | `docs/architecture/` |
| Tuần 1 | 2026-12-11 | Phiên 2 | Sinh 105 CV PDF mẫu + 30 cặp ground_truth.csv | 3.0 | `benchmark/` |
| Tuần 1 | 2026-12-11 | Phiên 3 | Dựng S3 (KMS/Policy/Lifecycle), SQS+DLQ, DynamoDB | 3.0 | `evidence/week1/` |
| Tuần 2 | 2026-12-18 | Phiên 1 | Thiết kế và triển khai AWS Step Functions `SmartCV-Pipeline` (Standard, polling Textract bất đồng bộ, Retry/Catch chuyển lỗi về `smartcv-dlq`) | 1.5 | `infra/step-functions-asl.json`, `evidence/week-2/01-step-functions-graph.png` |
| Tuần 2 | 2026-12-18 | Phiên 2 | Viết và triển khai 3 hàm Lambda Python 3.12 (`smartcv-sqs-trigger`, `smartcv-extract-score`, `smartcv-recruiter-api`), gắn trigger SQS và kiểm thử 2 CV mẫu | 2.0 | `lambdas/`, 8 bản ghi kiểm thử vào `SmartCV-Rankings` |
| Tuần 2 | 2026-12-18 | Phiên 3 | Dựng REST API Gateway `SmartCV-Recruiter-API` (stage `prod`, 5 endpoints, Lambda Proxy, API Key, Usage Plan, CORS) và kiểm thử 403/200 + Presigned URL | 1.5 | `evidence/week-2/04-api-gateway-apikey-cors.png` |
| Tuần 2 | 2026-12-18 | Phiên 4 | Tải lô 105 CV lên S3 `raw-cvs/` theo 3 đợt, đối chiếu 100 CV hợp lệ (400 bản ghi DynamoDB, độ trễ TB 6.771 ms) và 5 CV lỗi vào `smartcv-dlq`; viết script xuất kết quả tự động | 1.5 | `benchmark/export_week2_results.py`, `evidence/week-2/` (`02`, `03`, `05`, `week2-ranking-summary.md`, `week2-ranking-results.json`) |

- **Tổng thời lượng:** Tuần 1: 8.5 giờ | Tuần 2: 6.5 giờ (Tổng cộng: 15.0 giờ)
- **Ghi chú Tuần 2:** Hoàn tất toàn bộ mục tiêu Giai đoạn 1 & Giai đoạn 2; đã rà soát loại bỏ API Key thật trước khi commit.
