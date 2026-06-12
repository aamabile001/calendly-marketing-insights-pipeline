from __future__ import annotations

import json
import os
from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse

import boto3
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = ROOT / "data" / "delta"
DEFAULT_GOLD_URI = "s3://calendly-mi-768205044248-us-east-1-dev-data/gold"


def s3_client():
    profile = os.getenv("AWS_PROFILE")
    region = os.getenv("AWS_REGION", "us-east-1")
    session = boto3.Session(profile_name=profile, region_name=region) if profile else boto3.Session(region_name=region)
    return session.client("s3")


def parse_s3_uri(uri: str) -> tuple[str, str]:
    parsed = urlparse(uri)
    if parsed.scheme != "s3" or not parsed.netloc:
        raise ValueError(f"Expected an s3:// URI, got {uri}")
    return parsed.netloc, parsed.path.lstrip("/")


def list_s3_objects(client, bucket: str, prefix: str) -> list[str]:
    paginator = client.get_paginator("list_objects_v2")
    keys: list[str] = []
    for page in paginator.paginate(Bucket=bucket, Prefix=prefix):
        keys.extend(item["Key"] for item in page.get("Contents", []))
    return keys


def read_s3_text(client, bucket: str, key: str) -> str:
    body = client.get_object(Bucket=bucket, Key=key)["Body"]
    return body.read().decode("utf-8")


def active_delta_files(client, bucket: str, table_prefix: str) -> list[str]:
    log_prefix = f"{table_prefix.rstrip('/')}/_delta_log/"
    log_keys = sorted(
        key
        for key in list_s3_objects(client, bucket, log_prefix)
        if key.endswith(".json") and Path(key).name[:20].isdigit()
    )
    active: dict[str, str] = {}
    for log_key in log_keys:
        for line in read_s3_text(client, bucket, log_key).splitlines():
            action = json.loads(line)
            if "add" in action:
                relative_path = action["add"]["path"]
                active[relative_path] = f"{table_prefix.rstrip('/')}/{relative_path}"
            elif "remove" in action:
                active.pop(action["remove"]["path"], None)
    return list(active.values())


def read_s3_delta(uri: str) -> pd.DataFrame:
    try:
        from deltalake import DeltaTable

        return DeltaTable(uri).to_pandas()
    except Exception:
        pass

    client = s3_client()
    bucket, prefix = parse_s3_uri(uri)
    parquet_keys = active_delta_files(client, bucket, prefix)
    if not parquet_keys:
        return pd.DataFrame()
    frames = []
    for key in parquet_keys:
        body = client.get_object(Bucket=bucket, Key=key)["Body"].read()
        frames.append(pd.read_parquet(BytesIO(body)))
    return pd.concat(frames, ignore_index=True)


def read_local_table(path: Path) -> pd.DataFrame:
    try:
        from deltalake import DeltaTable

        return DeltaTable(str(path)).to_pandas()
    except Exception:
        parquet_files = list(path.glob("*.parquet"))
        if parquet_files:
            return pd.read_parquet(path)
        csv_files = list(path.glob("*.csv"))
        if csv_files:
            return pd.concat((pd.read_csv(file) for file in csv_files), ignore_index=True)
        raise


def resolve_gold_source() -> str:
    gold_source = os.getenv("DASHBOARD_GOLD_URI", DEFAULT_GOLD_URI)
    if not gold_source.startswith("s3://") and not Path(gold_source).is_absolute():
        gold_source = str((ROOT / gold_source).resolve())
    return gold_source


def load_data(gold_uri: str | None = None) -> dict[str, pd.DataFrame]:
    gold_uri = gold_uri or resolve_gold_source()
    if gold_uri.startswith("s3://"):
        return {
            "daily": read_s3_delta(f"{gold_uri}/daily_bookings_by_source"),
            "cpb": read_s3_delta(f"{gold_uri}/cost_per_booking"),
            "attribution": read_s3_delta(f"{gold_uri}/channel_attribution"),
            "time_slots": read_s3_delta(f"{gold_uri}/time_slot_volume"),
            "employee_load": read_s3_delta(f"{gold_uri}/employee_meeting_load"),
        }

    gold = Path(gold_uri)
    return {
        "daily": read_local_table(gold / "daily_bookings_by_source"),
        "cpb": read_local_table(gold / "cost_per_booking"),
        "attribution": read_local_table(gold / "channel_attribution"),
        "time_slots": read_local_table(gold / "time_slot_volume"),
        "employee_load": read_local_table(gold / "employee_meeting_load"),
    }

