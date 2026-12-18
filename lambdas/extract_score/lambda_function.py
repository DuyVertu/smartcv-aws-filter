import json
import os
import re
import time
from datetime import datetime, timezone
from decimal import Decimal
import boto3

textract = boto3.client("textract")
dynamodb = boto3.resource("dynamodb")

JOBS_TABLE = os.environ.get("JOBS_TABLE", "SmartCV-Jobs")
RANKINGS_TABLE = os.environ.get("RANKINGS_TABLE", "SmartCV-Rankings")
RETENTION_DAYS = int(os.environ.get("RETENTION_DAYS", "30"))

SKILL_ALIASES = {
    "node.js": ["node.js", "nodejs", "node js"],
    "express": ["express", "express.js", "expressjs"],
    "postgresql": ["postgresql", "postgres", "psql"],
    "rest api": ["rest api", "restful api", "restful apis", "rest apis"],
    "aws": ["aws", "amazon web services"],
    "docker": ["docker", "dockerfile"],
    "redis": ["redis"],
    "graphql": ["graphql"],
    "ci/cd": ["ci/cd", "cicd", "github actions", "gitlab ci"],
    "microservices": ["microservices", "microservice"],
    "typescript": ["typescript", "ts"],
    "react": ["react", "reactjs", "react.js"],
    "javascript": ["javascript", "js", "es6", "es6+"],
    "html": ["html", "html5"],
    "css": ["css", "css3"],
    "tailwind": ["tailwind", "tailwindcss", "tailwind css"],
    "next.js": ["next.js", "nextjs"],
    "redux": ["redux"],
    "jest": ["jest"],
    "figma": ["figma"],
    "python": ["python", "python 3", "python3"],
    "sql": ["sql", "mysql", "postgresql", "t-sql"],
    "power bi": ["power bi", "powerbi"],
    "excel": ["excel", "ms excel"],
    "pandas": ["pandas"],
    "data visualization": ["data visualization", "data viz"],
    "tableau": ["tableau"],
    "etl": ["etl"],
    "statistics": ["statistics", "statistical"],
    "kubernetes": ["kubernetes", "k8s"],
    "terraform": ["terraform"],
    "linux": ["linux", "ubuntu", "centos"],
    "prometheus": ["prometheus"],
    "grafana": ["grafana"],
    "ansible": ["ansible"],
    "jenkins": ["jenkins"],
}


def fetch_full_text(job_id: str) -> str:
    lines = []
    next_token = None
    while True:
        params = {"JobId": job_id}
        if next_token:
            params["NextToken"] = next_token
        resp = textract.get_document_text_detection(**params)
        for block in resp.get("Blocks", []):
            if block.get("BlockType") == "LINE" and block.get("Text"):
                lines.append(block["Text"])
        next_token = resp.get("NextToken")
        if not next_token:
            break
    return "\n".join(lines)


def has_skill(text_lower: str, skill: str) -> bool:
    variants = SKILL_ALIASES.get(skill.lower(), [skill.lower()])
    for variant in variants:
        pattern = r"(?<![a-z0-9])" + re.escape(variant) + r"(?![a-z0-9])"
        if re.search(pattern, text_lower):
            return True
    return False


def extract_years_experience(text_lower: str) -> int:
    matches = re.findall(r"(\d+)\+?\s*(?:years?|yrs?)\b", text_lower)
    valid = [int(m) for m in matches if 0 <= int(m) <= 30]
    if valid:
        return max(valid)

    current_year = datetime.now(timezone.utc).year
    ranges = re.findall(r"(20[0-2]\d)\s*[-?]\s*(20[0-2]\d|present|now)", text_lower)
    if ranges:
        start_str, end_str = ranges[0]
        start_y = int(start_str)
        end_y = current_year if end_str in ("present", "now") else int(end_str)
        return max(0, min(end_y - start_y, 30))
    return 0


def score_against_jd(text_lower: str, years_exp: int, jd: dict) -> dict:
    must_skills = [s.lower() for s in jd.get("must_have_skills", [])]
    nice_skills = [s.lower() for s in jd.get("nice_to_have_skills", [])]
    min_exp = float(jd.get("min_years_exp", 0))

    matched_must = [s for s in must_skills if has_skill(text_lower, s)]
    missing_must = [s for s in must_skills if s not in matched_must]
    matched_nice = [s for s in nice_skills if has_skill(text_lower, s)]

    must_ratio = len(matched_must) / len(must_skills) if must_skills else 1.0
    nice_ratio = len(matched_nice) / len(nice_skills) if nice_skills else 1.0
    exp_ratio = min(years_exp / min_exp, 1.0) if min_exp > 0 else 1.0

    score = round((0.60 * must_ratio + 0.25 * nice_ratio + 0.15 * exp_ratio) * 100, 2)
    return {
        "score": score,
        "matched_must": matched_must,
        "missing_must": missing_must,
        "matched_nice": matched_nice,
    }


def lambda_handler(event, context):
    cv_id = event["cv_id"]
    bucket = event["bucket"]
    s3_key = event["s3_key"]
    job_id = event["job_id"]
    upload_time = event.get("upload_time")

    raw_text = fetch_full_text(job_id)
    text_lower = raw_text.lower()
    years_exp = extract_years_experience(text_lower)

    jobs_table = dynamodb.Table(JOBS_TABLE)
    rankings_table = dynamodb.Table(RANKINGS_TABLE)
    jds = jobs_table.scan().get("Items", [])

    now_epoch = int(time.time())
    ttl_expire_at = now_epoch + RETENTION_DAYS * 86400
    scored_at = datetime.now(timezone.utc).isoformat()

    latency_ms = 0
    if upload_time:
        try:
            start_dt = datetime.fromisoformat(upload_time.replace("Z", "+00:00"))
            latency_ms = int((datetime.now(timezone.utc) - start_dt).total_seconds() * 1000)
        except Exception:
            latency_ms = 0

    results = []
    for jd in jds:
        jd_id = jd["jd_id"]
        res = score_against_jd(text_lower, years_exp, jd)
        rank_key = f"{res['score']:06.2f}#{cv_id}"

        rankings_table.put_item(
            Item={
                "jd_id": jd_id,
                "rank_key": rank_key,
                "cv_id": cv_id,
                "s3_bucket": bucket,
                "s3_key": s3_key,
                "score": Decimal(str(res["score"])),
                "years_exp": years_exp,
                "matched_must": res["matched_must"],
                "missing_must": res["missing_must"],
                "matched_nice": res["matched_nice"],
                "scored_at": scored_at,
                "latency_ms": latency_ms,
                "ttl_expire_at": ttl_expire_at,
            }
        )
        results.append({"jd_id": jd_id, "score": res["score"]})

    print(json.dumps({
        "event": "CV_SCORED",
        "cv_id": cv_id,
        "years_exp": years_exp,
        "PipelineLatencyMs": latency_ms,
        "jds_scored": len(results),
    }))

    return {
        "status": "SUCCEEDED",
        "cv_id": cv_id,
        "years_exp": years_exp,
        "latency_ms": latency_ms,
        "scores": results,
    }
