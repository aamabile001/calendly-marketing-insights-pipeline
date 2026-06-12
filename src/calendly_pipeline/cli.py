from __future__ import annotations

import argparse
import json
from pathlib import Path

from calendly_pipeline.calendly_transform import flatten_invitee_events, normalize_spend
from calendly_pipeline.config import load_config
from calendly_pipeline.metrics import (
    channel_attribution,
    cost_per_booking,
    daily_bookings_by_source,
    employee_meeting_load,
    time_slot_volume,
)
from calendly_pipeline.storage import write_table


def _load_json_files(path: Path) -> list[dict]:
    rows: list[dict] = []
    for file_path in sorted(path.glob("*.json")):
        with file_path.open("r", encoding="utf-8") as file:
            value = json.load(file)
        if isinstance(value, list):
            rows.extend(value)
        else:
            rows.append(value)
    return rows


def run_local(config_path: str) -> None:
    config = load_config(config_path)
    sample_dir = Path("sample_data")
    webhook_events = _load_json_files(sample_dir / "webhooks")
    spend_rows = _load_json_files(sample_dir / "spend")

    invitees = flatten_invitee_events(
        webhook_events, config.raw["calendly"]["event_type_to_channel"]
    )
    spend = normalize_spend(spend_rows)

    write_table(invitees, config.table_uri("silver_invitees"))
    write_table(spend, config.table_uri("silver_spend"))
    write_table(daily_bookings_by_source(invitees), config.table_uri("gold_daily_bookings"))
    write_table(cost_per_booking(invitees, spend), config.table_uri("gold_cpb"))
    write_table(daily_bookings_by_source(invitees), config.table_uri("gold_booking_trends"))
    write_table(channel_attribution(invitees, spend), config.table_uri("gold_channel_attribution"))
    write_table(time_slot_volume(invitees), config.table_uri("gold_time_slot_volume"))
    write_table(employee_meeting_load(invitees), config.table_uri("gold_employee_load"))


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    local = subparsers.add_parser("run-local")
    local.add_argument("--config", default="config/pipeline_config.yml")
    args = parser.parse_args()

    if args.command == "run-local":
        run_local(args.config)


if __name__ == "__main__":
    main()

