import json
import os
import re
import time
import urllib.parse
from datetime import datetime, timezone
import boto3

sfn = boto3.client("stepfunctions")
STATE_MACHINE_ARN = os.environ["STATE_MACHINE_ARN"]


def lambda_handler(event, context):
    started = []
    for sqs_record in event.get("Records", []):
        body = json.loads(sqs_record["body"])
        # Skip s3:TestEvent emitted when configuring bucket notification
        if "Records" not in body:
            continue

        for s3_record in body["Records"]:
            bucket = s3_record["s3"]["bucket"]["name"]
            s3_key = urllib.parse.unquote_plus(s3_record["s3"]["object"]["key"])
            cv_id = os.path.basename(s3_key)
            upload_time = s3_record.get("eventTime") or datetime.now(timezone.utc).isoformat()

            safe_name = re.sub(r"[^a-zA-Z0-9_-]", "_", cv_id)[:40]
            exec_name = f"{safe_name}_{int(time.time() * 1000)}"

            payload = {
                "cv_id": cv_id,
                "bucket": bucket,
                "s3_key": s3_key,
                "upload_time": upload_time,
            }

            resp = sfn.start_execution(
                stateMachineArn=STATE_MACHINE_ARN,
                name=exec_name,
                input=json.dumps(payload),
            )
            started.append(resp["executionArn"])

    print(json.dumps({"event": "SFN_STARTED", "count": len(started)}))
    return {"started_executions": started}
