import pandas as pd

from calendly_pipeline.calendly_transform import flatten_invitee_events, normalize_spend
from calendly_pipeline.metrics import cost_per_booking, daily_bookings_by_source


EVENT_TYPE = "https://api.calendly.com/event_types/d639ecd3-8718-4068-955a-436b10d72c78"


def test_flatten_and_daily_bookings():
    events = [
        {
            "payload": {
                "created_at": "2025-07-09T06:04:33Z",
                "email": "lead@example.com",
                "uri": "invitee-1",
                "tracking": {"utm_source": "facebook_paid_ads", "utm_campaign": "summer"},
                "scheduled_event": {
                    "uri": "meeting-1",
                    "event_type": EVENT_TYPE,
                    "start_time": "2025-07-09T17:45:00Z",
                    "event_memberships": [{"user": "users/u1", "user_name": "User One"}],
                },
            }
        }
    ]
    invitees = flatten_invitee_events(events, {EVENT_TYPE: "facebook_paid_ads"})
    metric = daily_bookings_by_source(invitees)
    assert metric.loc[0, "bookings"] == 1
    assert metric.loc[0, "source"] == "facebook_paid_ads"


def test_cost_per_booking():
    invitees = pd.DataFrame(
        {
            "booking_date": [pd.to_datetime("2025-07-09").date()],
            "channel": ["facebook_paid_ads"],
            "booking_id": ["b1"],
        }
    )
    spend = normalize_spend(
        [{"date": "2025-07-09", "channel": "facebook_paid_ads", "spend": 100.0}]
    )
    metric = cost_per_booking(invitees, spend)
    assert metric.loc[0, "cpb"] == 100.0

