from __future__ import annotations

import pandas as pd


def daily_bookings_by_source(invitees: pd.DataFrame) -> pd.DataFrame:
    return (
        invitees.groupby(["booking_date", "source"], dropna=False)["booking_id"]
        .nunique()
        .reset_index(name="bookings")
        .sort_values(["booking_date", "source"])
    )


def cost_per_booking(invitees: pd.DataFrame, spend: pd.DataFrame) -> pd.DataFrame:
    bookings = (
        invitees.groupby(["booking_date", "channel"], dropna=False)["booking_id"]
        .nunique()
        .reset_index(name="bookings")
        .rename(columns={"booking_date": "date"})
    )
    merged = spend.merge(bookings, on=["date", "channel"], how="left")
    merged["bookings"] = merged["bookings"].fillna(0).astype(int)
    merged["cpb"] = merged.apply(
        lambda row: None if row["bookings"] == 0 else row["spend"] / row["bookings"], axis=1
    )
    return merged.sort_values(["date", "channel"])


def channel_attribution(invitees: pd.DataFrame, spend: pd.DataFrame) -> pd.DataFrame:
    booking_summary = (
        invitees.groupby(["source", "campaign", "channel"], dropna=False)["booking_id"]
        .nunique()
        .reset_index(name="total_bookings")
    )
    spend_summary = spend.groupby("channel", dropna=False)["spend"].sum().reset_index(name="total_spend")
    output = booking_summary.merge(spend_summary, on="channel", how="left")
    output["total_spend"] = output["total_spend"].fillna(0.0)
    output["cpb"] = output.apply(
        lambda row: None if row["total_bookings"] == 0 else row["total_spend"] / row["total_bookings"],
        axis=1,
    )
    return output.sort_values(["total_bookings", "cpb"], ascending=[False, True])


def time_slot_volume(invitees: pd.DataFrame) -> pd.DataFrame:
    return (
        invitees.groupby(["day_of_week", "meeting_hour", "channel"], dropna=False)["booking_id"]
        .nunique()
        .reset_index(name="bookings")
    )


def employee_meeting_load(invitees: pd.DataFrame) -> pd.DataFrame:
    frame = invitees.copy()
    frame["week_start"] = pd.to_datetime(frame["meeting_date"]).dt.to_period("W").dt.start_time.dt.date
    weekly = (
        frame.groupby(["employee_id", "employee_name", "week_start"], dropna=False)["meeting_id"]
        .nunique()
        .reset_index(name="weekly_meetings")
    )
    return (
        weekly.groupby(["employee_id", "employee_name"], dropna=False)["weekly_meetings"]
        .agg(total_meetings="sum", avg_meetings_per_week="mean", max_meetings="max", min_meetings="min")
        .reset_index()
        .sort_values("avg_meetings_per_week", ascending=False)
    )

