from __future__ import annotations

import json
import os
from datetime import date, timedelta, timezone, datetime
from urllib.error import HTTPError
from urllib.request import urlopen

import boto3

s3 = boto3.client("s3")


def _load_json_url(url: str) -> object:
    with urlopen(url, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def _available_dates(index_url: str) -> list[str]:
    try:
        index = _load_json_url(index_url)
    except HTTPError:
        return []
    files = index.get("files", []) if isinstance(index, dict) else index
    dates: list[str] = []
    for file_name in files:
        if isinstance(file_name, str) and file_name.startswith("spend_data_"):
            dates.append(file_name.replace("spend_data_", "").replace(".json", ""))
    return sorted(dates)


def handler(event: dict, context: object) -> dict:
    bucket = os.environ["BRONZE_BUCKET"]
    prefix = os.environ.get("BRONZE_PREFIX", "bronze/marketing_spend")
    index_url = os.environ["SPEND_FILE_INDEX_URL"]
    template_url = os.environ["SPEND_FILE_TEMPLATE_URL"]
    requested_date = event.get("date")
    spend_date = requested_date or (date.today() - timedelta(days=1)).isoformat()

    available_dates = _available_dates(index_url)
    if available_dates and spend_date not in available_dates:
        spend_date = available_dates[-1]

    rows = _load_json_url(template_url.format(date=spend_date))
    now = datetime.now(timezone.utc)
    key = f"{prefix}/date={spend_date}/spend_data_{spend_date}_{now:%Y%m%dT%H%M%SZ}.json"
    put_args = {
        "Bucket": bucket,
        "Key": key,
        "Body": json.dumps(rows).encode("utf-8"),
        "ContentType": "application/json",
        "ServerSideEncryption": "aws:kms" if os.environ.get("KMS_KEY_ID") else "AES256",
    }
    if os.environ.get("KMS_KEY_ID"):
        put_args["SSEKMSKeyId"] = os.environ["KMS_KEY_ID"]
    s3.put_object(**put_args)
    return {"statusCode": 200, "body": json.dumps({"date": spend_date, "s3_key": key})}
