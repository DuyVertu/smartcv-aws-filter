# Đánh giá Benchmark thuật toán chấm điểm trên 30 cặp Ground Truth (Tuần 3)

- **Nguồn dữ liệu nhãn chuẩn:** `benchmark/ground_truth.csv` (30 cặp hợp lệ)
- **Nguồn điểm hệ thống:** `evidence/week-2/week2-ranking-results.json`
- **Ngưỡng lọc tối ưu theo F1-Score:** `score >= 40`

## 1. Khảo sát chỉ số theo ngưỡng điểm (Threshold Sweep)

| Ngưỡng (`min_score`) | TP | FP | FN | TN | Precision | Recall | F1-Score | Accuracy |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 40 **★** | 15 | 0 | 0 | 15 | 1.0000 | 1.0000 | **1.0000** | 1.0000 |
| 45 | 15 | 0 | 0 | 15 | 1.0000 | 1.0000 | **1.0000** | 1.0000 |
| 50 | 15 | 0 | 0 | 15 | 1.0000 | 1.0000 | **1.0000** | 1.0000 |
| 55 | 15 | 0 | 0 | 15 | 1.0000 | 1.0000 | **1.0000** | 1.0000 |
| 60 | 15 | 0 | 0 | 15 | 1.0000 | 1.0000 | **1.0000** | 1.0000 |
| 65 | 15 | 0 | 0 | 15 | 1.0000 | 1.0000 | **1.0000** | 1.0000 |
| 70 | 15 | 0 | 0 | 15 | 1.0000 | 1.0000 | **1.0000** | 1.0000 |
| 75 | 15 | 0 | 0 | 15 | 1.0000 | 1.0000 | **1.0000** | 1.0000 |
| 80 | 14 | 0 | 1 | 15 | 1.0000 | 0.9333 | **0.9655** | 0.9667 |

## 2. Ma trận nhầm lẫn tại ngưỡng tối ưu (`score >= 40`)

| Thực tế \ Dự đoán | Dự đoán Đạt (`>= ngưỡng`) | Dự đoán Loại (`< ngưỡng`) |
|---|---:|---:|
| **Thực tế Đạt (Label = 1)** | TP = **15** | FN = **0** |
| **Thực tế Loại (Label = 0)** | FP = **0** | TN = **15** |

- **Precision:** `100.00%`
- **Recall:** `100.00%`
- **F1-Score:** `100.00%`
- **Accuracy:** `100.00%`

## 3. Phân tích theo bố cục CV (`layout`) tại ngưỡng `score >= 40`

| Layout | Số cặp | TP | FP | FN | TN | Precision | Recall | F1-Score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `1-col` | 20 | 10 | 0 | 0 | 10 | 1.0000 | 1.0000 | **1.0000** |
| `2-col` | 10 | 5 | 0 | 0 | 5 | 1.0000 | 1.0000 | **1.0000** |

## 4. Phân tích các ca dự đoán lệch (Failure Modes)

Không có ca dự đoán sai (FP = 0, FN = 0) tại ngưỡng tối ưu.
