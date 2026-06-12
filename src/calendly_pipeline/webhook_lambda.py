from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from datetime import datetime, timezone

import boto3

s3 = boto3.client("s3")


def _verify_signature(body: bytes, signature: str | None, secret: str | None) -> bool:
    if not secret:
        return True
    if not signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)


def handler(event: dict, context: object) -> dict:
    bucket = os.environ["BRONZE_BUCKET"]
    prefix = os.environ.get("BRONZE_PREFIX", "bronze/calendly_webhook_events")
    secret = os.environ.get("WEBHOOK_SECRET")
    signature = event.get("headers", {}).get("X-Calendly-Webhook-Signature")

    body = event.get("body") or "{}"
    body_bytes = base64.b64decode(body) if event.get("isBase64Encoded") else body.encode("utf-8")
    if not _verify_signature(body_bytes, signature, secret):
        return {"statusCode": 401, "body": json.dumps({"message": "invalid signature"})}

    payload = json.loads(body_bytes)
    now = datetime.now(timezone.utc)
    key = (
        f"{prefix}/year={now:%Y}/month={now:%m}/day={now:%d}/"
        f"{context.aws_request_id}.json"
    )
    put_args = {
        "Bucket": bucket,
        "Key": key,
        "Body": json.dumps(payload).encode("utf-8"),
        "ContentType": "application/json",
        "ServerSideEncryption": "aws:kms" if os.environ.get("KMS_KEY_ID") else "AES256",
    }
    if os.environ.get("KMS_KEY_ID"):
        put_args["SSEKMSKeyId"] = os.environ["KMS_KEY_ID"]
    s3.put_object(**put_args)
    return {"statusCode": 202, "body": json.dumps({"s3_key": key})}
