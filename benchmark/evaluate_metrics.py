import csv
import json
from collections import defaultdict
from pathlib import Path

GT_PATH = Path("benchmark/ground_truth.csv")
RANK_PATH = Path("evidence/week-2/week2-ranking-results.json")
OUT_MD = Path("evidence/week-3/week3-benchmark-metrics.md")

THRESHOLDS = [40, 45, 50, 55, 60, 65, 70, 75, 80]


def parse_label(val) -> int:
    s = str(val).strip().lower().replace("-", "_").replace(" ", "_")
    positives = {
        "1", "true", "yes", "y", "match", "strong_match", "good_match",
        "pass", "relevant", "qualified", "shortlist", "shortlisted",
        "high", "fit", "accept", "accepted", "dat",
    }
    negatives = {
        "0", "false", "no", "n", "nomatch", "no_match", "not_match",
        "mismatch", "weak_match", "fail", "failed", "irrelevant",
        "rejected", "reject", "low", "unfit", "loai",
    }
    if s in positives:
        return 1
    if s in negatives:
        return 0
    try:
        return 1 if float(s) >= 0.5 else 0
    except ValueError:
        raise ValueError(f"Gia tri expected_label chua duoc khai bao: {val!r}")


def load_scores(rank_path: Path) -> dict:
    data = json.loads(rank_path.read_text(encoding="utf-8"))
    lookup = {}
    for job in data.get("jobs", []):
        jd_id = job["jd_id"].strip()
        for item in job.get("rankings", []):
            cv_id = item["cv_id"].strip()
            lookup[(jd_id, cv_id)] = item
            if cv_id.lower().endswith(".pdf"):
                lookup[(jd_id, cv_id[:-4])] = item
    return lookup


def eval_at_threshold(pairs, thr):
    tp = fp = fn = tn = 0
    errors = []
    for p in pairs:
        pred = 1 if p["score"] >= thr else 0
        true = p["label"]
        if pred == 1 and true == 1:
            tp += 1
        elif pred == 1 and true == 0:
            fp += 1
            errors.append(("FP", p))
        elif pred == 0 and true == 1:
            fn += 1
            errors.append(("FN", p))
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    acc = (tp + tn) / len(pairs) if pairs else 0.0
    return {
        "threshold": thr, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": precision, "recall": recall, "f1": f1, "accuracy": acc,
        "errors": errors,
    }


def main():
    lookup = load_scores(RANK_PATH)
    pairs = []
    missing_pairs = []
    raw_labels = set()

    with GT_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cv_id = row["cv_id"].strip()
            jd_id = row["jd_id"].strip()
            raw_lbl = row["expected_label"].strip()
            raw_labels.add(raw_lbl)
            label = parse_label(raw_lbl)
            rec = lookup.get((jd_id, cv_id)) or lookup.get((jd_id, f"{cv_id}.pdf"))
            if not rec:
                missing_pairs.append((jd_id, cv_id))
                continue
            pairs.append({
                "jd_id": jd_id,
                "cv_id": rec["cv_id"],
                "label": label,
                "raw_label": raw_lbl,
                "layout": row.get("layout", "").strip() or "-",
                "reason": row.get("reason", "").strip() or "-",
                "score": float(rec.get("score", 0)),
                "years_exp": rec.get("years_exp", 0),
                "matched_must": rec.get("matched_must", []),
                "missing_must": rec.get("missing_must", []),
                "matched_nice": rec.get("matched_nice", []),
            })

    print(f"Loaded {len(pairs)} pairs | Unique expected_label values: {sorted(raw_labels)}")
    if missing_pairs:
        print(f"CANH BAO: Co {len(missing_pairs)} cap khong tim thay trong JSON: {missing_pairs[:5]}")

    results = [eval_at_threshold(pairs, t) for t in THRESHOLDS]
    best = max(results, key=lambda r: (r["f1"], r["precision"], -r["threshold"]))

    by_layout = defaultdict(list)
    for p in pairs:
        by_layout[p["layout"]].append(p)

    md = [
        "# Đánh giá Benchmark thuật toán chấm điểm trên 30 cặp Ground Truth (Tuần 3)",
        "",
        f"- **Nguồn dữ liệu nhãn chuẩn:** `benchmark/ground_truth.csv` ({len(pairs)} cặp hợp lệ)",
        f"- **Nguồn điểm hệ thống:** `evidence/week-2/week2-ranking-results.json`",
        f"- **Ngưỡng lọc tối ưu theo F1-Score:** `score >= {best['threshold']}`",
        "",
        "## 1. Khảo sát chỉ số theo ngưỡng điểm (Threshold Sweep)",
        "",
        "| Ngưỡng (`min_score`) | TP | FP | FN | TN | Precision | Recall | F1-Score | Accuracy |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        mark = " **★**" if r["threshold"] == best["threshold"] else ""
        md.append(
            f"| {r['threshold']}{mark} | {r['tp']} | {r['fp']} | {r['fn']} | {r['tn']} | "
            f"{r['precision']:.4f} | {r['recall']:.4f} | **{r['f1']:.4f}** | {r['accuracy']:.4f} |"
        )

    md += [
        "",
        f"## 2. Ma trận nhầm lẫn tại ngưỡng tối ưu (`score >= {best['threshold']}`)",
        "",
        "| Thực tế \\ Dự đoán | Dự đoán Đạt (`>= ngưỡng`) | Dự đoán Loại (`< ngưỡng`) |",
        "|---|---:|---:|",
        f"| **Thực tế Đạt (Label = 1)** | TP = **{best['tp']}** | FN = **{best['fn']}** |",
        f"| **Thực tế Loại (Label = 0)** | FP = **{best['fp']}** | TN = **{best['tn']}** |",
        "",
        f"- **Precision:** `{best['precision']*100:.2f}%`",
        f"- **Recall:** `{best['recall']*100:.2f}%`",
        f"- **F1-Score:** `{best['f1']*100:.2f}%`",
        f"- **Accuracy:** `{best['accuracy']*100:.2f}%`",
        "",
        f"## 3. Phân tích theo bố cục CV (`layout`) tại ngưỡng `score >= {best['threshold']}`",
        "",
        "| Layout | Số cặp | TP | FP | FN | TN | Precision | Recall | F1-Score |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for lay, sub_pairs in sorted(by_layout.items()):
        sr = eval_at_threshold(sub_pairs, best["threshold"])
        md.append(
            f"| `{lay}` | {len(sub_pairs)} | {sr['tp']} | {sr['fp']} | {sr['fn']} | {sr['tn']} | "
            f"{sr['precision']:.4f} | {sr['recall']:.4f} | **{sr['f1']:.4f}** |"
        )

    md += [
        "",
        "## 4. Phân tích các ca dự đoán lệch (Failure Modes)",
        "",
    ]

    if not best["errors"]:
        md.append("Không có ca dự đoán sai (FP = 0, FN = 0) tại ngưỡng tối ưu.")
    else:
        md.append("| Loại lỗi | JD ID | CV ID | Layout | Nhãn gốc | Điểm | KN | Kỹ năng khớp | Kỹ năng thiếu | Ghi chú Ground Truth (`reason`) |")
        md.append("|---|---|---|---|---|---:|---:|---|---|---|")
        for err_type, p in best["errors"]:
            md.append(
                f"| **{err_type}** | `{p['jd_id']}` | `{p['cv_id']}` | `{p['layout']}` | `{p['raw_label']}` | "
                f"{p['score']:.2f} | {p['years_exp']} | "
                f"{', '.join(p['matched_must']) or '-'} | {', '.join(p['missing_must']) or 'Không'} | {p['reason']} |"
            )

    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nOK -> Da xuat: {OUT_MD}")
    print(f"Best threshold = {best['threshold']} | P={best['precision']:.4f} | R={best['recall']:.4f} | F1={best['f1']:.4f} | TP={best['tp']} FP={best['fp']} FN={best['fn']} TN={best['tn']}")


if __name__ == "__main__":
    main()
