import json
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import boto3

s3 = boto3.client("s3")
sns = boto3.client("sns")
BUDAPEST = ZoneInfo("Europe/Budapest")


def lambda_handler(event, context):
    bucket = os.environ["BUCKET_NAME"]

    deadline = datetime.fromisoformat(
        event["scheduled_time"].replace("Z", "+00:00")
    ).astimezone(timezone.utc)

    ingestion_time = deadline - timedelta(minutes=15)
    ingestion_timestamp = ingestion_time.strftime("%Y-%m-%dT%H:%M:%SZ")
    key = f"monitoring/leaflets/{ingestion_timestamp}.json"
    deadline_local = deadline.astimezone(BUDAPEST).strftime("%Y-%m-%d %H:%M")
    objects = s3.list_objects_v2(Bucket=bucket, Prefix=key)
    marker_exists = any(obj["Key"] == key for obj in objects.get("Contents", []))

    if marker_exists:
        response = s3.get_object(Bucket=bucket, Key=key)
        status = json.loads(response["Body"].read())
        completed_at = datetime.fromisoformat(status["completed_at"])
        completed_local = completed_at.astimezone(BUDAPEST).strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        subject = (
            "Leaflet ingestion completed on time"
            if completed_at <= deadline
            else "Leaflet ingestion completed after the deadline"
        )
        message = (
            f"Completed at {completed_local} Budapest time.\n"
            f"Deadline: {deadline_local} Budapest time.\n"
            f"Leaflets found: {status['leaflets_found']}\n"
            f"New files saved: {status['new_leaflets_saved']}"
        )
    else:
        subject = "ERROR: No leaflet ingestion record by the deadline"
        message = (
            f"No completion record was found for the ingestion due by "
            f"{deadline_local} Budapest time.\n"
            f"Expected S3 file: {key}"
        )

    sns.publish(
        TopicArn=os.environ["SNS_TOPIC_ARN"],
        Subject=subject,
        Message=message,
    )
    print(f"{subject}. Checked {key}")
    return {"subject": subject, "status_key": key}
