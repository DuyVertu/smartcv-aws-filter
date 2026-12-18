import json
import os
import urllib.parse
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key
from botocore.config import Config

dynamodb = boto3.resource("dynamodb")
s3 = boto3.client("s3", config=Config(signature_version="s3v4"))

JOBS_TABLE = os.environ.get("JOBS_TABLE", "SmartCV-Jobs")
RANKINGS_TABLE = os.environ.get("RANKINGS_TABLE", "SmartCV-Rankings")
CV_BUCKET = os.environ.get("CV_BUCKET", "smartcv-raw-905418039580")

CORS_HEADERS = {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type,X-Amz-Date,Authorization,X-Api-Key,X-Amz-Security-Token",
    "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
}


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj) if obj % 1 != 0 else int(obj)
        return super().default(obj)


def build_response(status_code: int, body: dict):
    return {
        "statusCode": status_code,
        "headers": CORS_HEADERS,
        "body": json.dumps(body, cls=DecimalEncoder, ensure_ascii=False),
    }


def query_all_by_jd(table, jd_id: str):
    items = []
    kwargs = {
        "KeyConditionExpression": Key("jd_id").eq(jd_id),
        "ScanIndexForward": False,
    }
    while True:
        resp = table.query(**kwargs)
        items.extend(resp.get("Items", []))
        last_key = resp.get("LastEvaluatedKey")
        if not last_key:
            break
        kwargs["ExclusiveStartKey"] = last_key
    return items


def lambda_handler(event, context):
    method = event.get("httpMethod", "")
    resource = event.get("resource", "")
    path_params = event.get("pathParameters") or {}
    query_params = event.get("queryStringParameters") or {}

    if method == "OPTIONS":
        return build_response(200, {"message": "OK"})

    jobs_table = dynamodb.Table(JOBS_TABLE)
    rankings_table = dynamodb.Table(RANKINGS_TABLE)

    try:
        if method == "GET" and resource == "/jobs":
            items = jobs_table.scan().get("Items", [])
            items.sort(key=lambda x: x.get("jd_id", ""))
            return build_response(200, {"count": len(items), "jobs": items})

        if method == "POST" and resource == "/jobs":
            body = json.loads(event.get("body") or "{}")
            required = ["jd_id", "title", "must_have_skills"]
            missing = [f for f in required if not body.get(f)]
            if missing:
                return build_response(400, {"error": f"Missing required fields: {missing}"})

            item = {
                "jd_id": body["jd_id"],
                "title": body["title"],
                "must_have_skills": body["must_have_skills"],
                "nice_to_have_skills": body.get("nice_to_have_skills", []),
                "min_years_exp": int(body.get("min_years_exp", 0)),
            }
            jobs_table.put_item(Item=item)
            return build_response(201, {"message": "Created", "job": item})

        if method == "GET" and resource == "/jobs/{jd_id}/rankings":
            jd_id = urllib.parse.unquote(path_params["jd_id"])
            limit = min(int(query_params.get("limit", 20)), 200)
            min_score = float(query_params.get("min_score", 0))

            all_items = query_all_by_jd(rankings_table, jd_id)
            filtered = [x for x in all_items if float(x.get("score", 0)) >= min_score]

            scores = [float(x.get("score", 0)) for x in filtered]
            latencies = [int(x.get("latency_ms", 0)) for x in filtered if int(x.get("latency_ms", 0)) > 0]
            stats = {
                "total_ranked": len(all_items),
                "total_matched_filter": len(filtered),
                "avg_score": round(sum(scores) / len(scores), 2) if scores else 0,
                "max_score": max(scores) if scores else 0,
                "min_score": min(scores) if scores else 0,
                "avg_latency_ms": int(sum(latencies) / len(latencies)) if latencies else 0,
            }
            return build_response(200, {
                "jd_id": jd_id,
                "stats": stats,
                "rankings": filtered[:limit],
            })

        if method == "GET" and resource == "/cvs/{cv_id}":
            cv_id = urllib.parse.unquote(path_params["cv_id"])
            resp = rankings_table.query(
                IndexName="cv_id-index",
                KeyConditionExpression=Key("cv_id").eq(cv_id),
            )
            items = resp.get("Items", [])
            if not items:
                return build_response(404, {"error": f"CV not found: {cv_id}"})
            items.sort(key=lambda x: float(x.get("score", 0)), reverse=True)
            return build_response(200, {"cv_id": cv_id, "scores_by_jd": items})

        if method == "GET" and resource == "/cvs/{cv_id}/presigned-url":
            cv_id = urllib.parse.unquote(path_params["cv_id"])
            resp = rankings_table.query(
                IndexName="cv_id-index",
                KeyConditionExpression=Key("cv_id").eq(cv_id),
                Limit=1,
            )
            items = resp.get("Items", [])
            bucket = items[0].get("s3_bucket", CV_BUCKET) if items else CV_BUCKET
            s3_key = items[0].get("s3_key", f"raw-cvs/{cv_id}") if items else f"raw-cvs/{cv_id}"

            url = s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": bucket, "Key": s3_key},
                ExpiresIn=300,
            )
            return build_response(200, {
                "cv_id": cv_id,
                "expires_in_seconds": 300,
                "presigned_url": url,
            })

        return build_response(404, {"error": f"Invalid route: {method} {resource}"})

    except Exception as exc:
        print(json.dumps({"event": "API_ERROR", "error": str(exc)}))
        return build_response(500, {"error": "Internal server error", "detail": str(exc)})
