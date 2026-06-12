from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from typing import Any

import pandas as pd


def _value(payload: dict[str, Any], *keys: str) -> Any:
    current: Any = payload
    for key in keys:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def _stable_id(*values: object) -> str:
    joined = "|".join("" if value is None else str(value) for value in values)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()


def flatten_invitee_events(
    events: list[dict[str, Any]], event_type_to_channel: dict[str, str]
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []

    for event in events:
        payload = event.get("payload", {})
        scheduled_event = payload.get("scheduled_event", {})
        tracking = payload.get("tracking", {}) or {}
        memberships = scheduled_event.get("event_memberships", []) or []
        event_type_uri = scheduled_event.get("event_type")
        channel = event_type_to_channel.get(event_type_uri) or tracking.get("utm_source") or "unknown"
        booking_ts = pd.to_datetime(payload.get("created_at"), utc=True, errors="coerce")
        meeting_start = pd.to_datetime(scheduled_event.get("start_time"), utc=True, errors="coerce")

        for membership in memberships or [{}]:
            employee_uri = membership.get("user")
            employee_id = employee_uri.rsplit("/", 1)[-1] if employee_uri else None
            booking_id = _stable_id(payload.get("uri"), scheduled_event.get("uri"), employee_id)
            rows.append(
                {
                    "booking_id": booking_id,
                    "invitee_uri": payload.get("uri"),
                    "meeting_id": scheduled_event.get("uri"),
                    "event_name": scheduled_event.get("name"),
                    "event_type_uri": event_type_uri,
                    "source": tracking.get("utm_source") or channel,
                    "campaign": tracking.get("utm_campaign") or channel,
                    "channel": channel,
                    "utm_medium": tracking.get("utm_medium"),
                    "utm_content": tracking.get("utm_content"),
                    "utm_term": tracking.get("utm_term"),
                    "invitee_email_hash": _stable_id(payload.get("email")),
                    "invitee_name": payload.get("name"),
                    "booking_timestamp": booking_ts,
                    "booking_date": booking_ts.date() if not pd.isna(booking_ts) else None,
                    "meeting_start_timestamp": meeting_start,
                    "meeting_date": meeting_start.date() if not pd.isna(meeting_start) else None,
                    "meeting_hour": int(meeting_start.hour) if not pd.isna(meeting_start) else None,
                    "day_of_week": meeting_start.day_name() if not pd.isna(meeting_start) else None,
                    "employee_id": employee_id,
                    "employee_email": membership.get("user_email"),
                    "employee_name": membership.get("user_name"),
                    "status": payload.get("status"),
                    "rescheduled": payload.get("rescheduled"),
                    "timezone": payload.get("timezone"),
                    "ingested_at": datetime.now(timezone.utc),
                }
            )

    return pd.DataFrame(rows)


def normalize_spend(rows: list[dict[str, Any]]) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    if frame.empty:
        return pd.DataFrame(columns=["date", "channel", "spend", "ingested_at"])
    frame["date"] = pd.to_datetime(frame["date"]).dt.date
    frame["channel"] = frame["channel"].astype(str)
    frame["spend"] = pd.to_numeric(frame["spend"], errors="coerce").fillna(0.0)
    frame["ingested_at"] = datetime.now(timezone.utc)
    return frame[["date", "channel", "spend", "ingested_at"]]

