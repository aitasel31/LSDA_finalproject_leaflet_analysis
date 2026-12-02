import os
import re
from urllib.parse import urljoin, urlparse
from urllib.request import urlopen
import json
from datetime import datetime, timezone

import boto3

s3 = boto3.client("s3")
glue = boto3.client("glue")

BASE_URL = "https://akciokozpont.hu/"
PREFIX = "raw/leaflets/"
GLUE_JOB_NAME = "clean-weekly-leaflets"

RETAILERS = {
    "lidl",
    "aldi",
    "penny",
    "spar",
    "interspar",
    "tesco-hipermarket",
    "tesco-szupermarket",
}

LEAFLET_PATTERN = r"/([\w-]+)-akcios-ujsag-(\d{4})-(\d{1,2})-het"


def lambda_handler(event, context):
    bucket = os.environ["BUCKET_NAME"]
    print(f"Lambda started. Using bucket: {bucket}")

    # Find unique weekly leaflet links on the homepage.
    with urlopen(BASE_URL, timeout=15) as response:
        homepage = response.read().decode("utf-8")

    links = re.findall(
        r"""<a\b[^>]*\shref\s*=\s*["']([^"']+)["']""",
        homepage,
        flags=re.IGNORECASE,
    )

    leaflet_paths = set()

    for link in links:
        address = urlparse(urljoin(BASE_URL, link))
        path = address.path.rstrip("/")
        match = re.fullmatch(LEAFLET_PATTERN, path)

        if address.hostname == "akciokozpont.hu" and match:
            retailer = match.group(1)
            if retailer in RETAILERS:
                leaflet_paths.add(path)

    print(f"Found {len(leaflet_paths)} leaflet pages")

    # Check which leaflet files are already in S3.
    existing_files = set()
    paginator = s3.get_paginator("list_objects_v2")

    for page in paginator.paginate(Bucket=bucket, Prefix=PREFIX):
        for obj in page.get("Contents", []):
            existing_files.add(obj["Key"])

    print(f"Found {len(existing_files)} existing files in S3")

    # Download and save only new leaflets.
    saved = 0

    for path in sorted(leaflet_paths):
        key = PREFIX + path.lstrip("/") + ".html"

        if key in existing_files:
            continue

        print(f"Uploading new leaflet: {key}")

        with urlopen(urljoin(BASE_URL, path + "/"), timeout=15) as response:
            html = response.read()

        s3.put_object(
            Bucket=bucket,
            Key=key,
            Body=html,
            ContentType="text/html",
        )
        saved += 1

    print(f"New leaflets saved: {saved}")

    schedule_arn = event.get("schedule_arn", "")
    scheduled_time = event.get("scheduled_time")

    if schedule_arn.endswith("/default/weekly-leaflet-check") and scheduled_time:
        status_key = f"monitoring/leaflets/{scheduled_time}.json"
        status = {
            "scheduled_time": scheduled_time,
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "leaflets_found": len(leaflet_paths),
            "new_leaflets_saved": saved,
        }

        s3.put_object(
            Bucket=bucket,
            Key=status_key,
            Body=json.dumps(status).encode("utf-8"),
            ContentType="application/json",
        )
        print(f"Wrote ingestion status to {status_key}")

    # Start Glue once, after all new leaflet files are uploaded.
    if saved > 0:
        run = glue.start_job_run(JobName=GLUE_JOB_NAME)
        print(f"Started Glue run: {run['JobRunId']}")

    return {
        "leaflets_found": len(leaflet_paths),
        "new_leaflets_saved": saved,
    }
