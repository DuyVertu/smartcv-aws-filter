import json
import os
import sys
import urllib.request
from pathlib import Path

API_URL = os.environ.get("SMARTCV_API_URL") or (sys.argv[1] if len(sys.argv) > 1 else "")
API_KEY = os.environ.get("SMARTCV_API_KEY") or (sys.argv[2] if len(sys.argv) > 2 else "")

if not API_URL or not API_KEY:
    print("Usage: python benchmark/export_week2_results.py <API_URL> <API_KEY>")
    sys.exit(1)

API_URL = API_URL.rstrip("/")
OUT_DIR = Path("evidence/week-2")
OUT_DIR.mkdir(parents=True, exist_ok=True)


def api_get(path: str) -> dict:
    req = urllib.request.Request(
        f"{API_URL}{path}",
        headers={"x-api-key": API_KEY, "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    jobs = api_get("/jobs").get("jobs", [])
    full_dump = {"jobs": [], "summary": []}
    md_lines = [
        "# Kết quả chạy thử Pipeline trên tập 105 CV (Tuần 2)",
        "",
        "## 1. Thống kê tổng hợp theo từng JD",
        "",
        "| JD ID | Vị trí | Số CV được chấm | Điểm cao nhất | Điểm trung bình | Điểm thấp nhất | Độ trễ TB (ms) |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    detail_sections = ["", "## 2. Top 5 ứng viên xếp hạng cao nhất theo từng JD", ""]

    for job in jobs:
        jd_id = job["jd_id"]
        title = job.get("title", "")
        rank_resp = api_get(f"/jobs/{jd_id}/rankings?limit=200")
        stats = rank_resp.get("stats", {})
        rankings = rank_resp.get("rankings", [])

        full_dump["jobs"].append({"jd_id": jd_id, "title": title, "stats": stats, "rankings": rankings})
        full_dump["summary"].append({"jd_id": jd_id, "title": title, **stats})

        md_lines.append(
            f"| `{jd_id}` | {title} | {stats.get('total_ranked', 0)} | "
            f"{stats.get('max_score', 0):.2f} | {stats.get('avg_score', 0):.2f} | "
            f"{stats.get('min_score', 0):.2f} | {stats.get('avg_latency_ms', 0)} |"
        )

        detail_sections.append(f"### {jd_id} — {title}")
        detail_sections.append("")
        detail_sections.append("| Hạng | CV ID | Điểm | KN (năm) | Kỹ năng bắt buộc khớp | Kỹ năng bắt buộc thiếu |")
        detail_sections.append("|---:|---|---:|---:|---|---|")
        for idx, item in enumerate(rankings[:5], start=1):
            matched = ", ".join(item.get("matched_must", [])) or "-"
            missing = ", ".join(item.get("missing_must", [])) or "Không"
            detail_sections.append(
                f"| {idx} | `{item['cv_id']}` | **{float(item['score']):.2f}** | "
                f"{item.get('years_exp', 0)} | {matched} | {missing} |"
            )
        detail_sections.append("")

    json_path = OUT_DIR / "week2-ranking-results.json"
    md_path = OUT_DIR / "week2-ranking-summary.md"
    json_path.write_text(json.dumps(full_dump, indent=2, ensure_ascii=False), encoding="utf-8")
    md_path.write_text("\n".join(md_lines + detail_sections), encoding="utf-8")

    print(f"OK - JSON: {json_path}")
    print(f"OK - Markdown: {md_path}")


if __name__ == "__main__":
    main()
