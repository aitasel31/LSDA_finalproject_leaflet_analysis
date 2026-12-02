import os
from urllib.request import urlopen

import boto3

s3 = boto3.client("s3")

KSH_URL = "https://www.ksh.hu/stadat_files/ara/en/ara0073.html"
S3_KEY = "raw/ksh_category/monthly_category_cpi.html"


def lambda_handler(event, context):
    bucket = os.environ["BUCKET_NAME"]

    with urlopen(KSH_URL, timeout=20) as response:
        if response.headers.get_content_type() != "text/html":
            raise ValueError("KSH returned an unexpected content type.")

        html = response.read()

    if not html.strip():
        raise ValueError("KSH returned an empty page.")

    s3.put_object(
        Bucket=bucket,
        Key=S3_KEY,
        Body=html,
        ContentType="text/html",
    )

    return {
        "source_url": KSH_URL,
        "saved_to": f"s3://{bucket}/{S3_KEY}",
        "bytes_saved": len(html),
    }
