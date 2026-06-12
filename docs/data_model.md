# Data Model

## Bronze Tables

### bronze.calendly_webhook_events

Raw JSON table or object prefix preserving the full webhook payload.

| Field | Type | Notes |
| --- | --- | --- |
| raw_payload | json | Full source event |
| ingest_timestamp | timestamp | Lambda write time |
| ingest_date | date | Partition |
| source_event | string | Example: `invitee.created` |

### bronze.marketing_spend

Raw JSON spend objects from the public S3 files.

| Field | Type | Notes |
| --- | --- | --- |
| date | date | Spend date |
| channel | string | Paid channel |
| spend | decimal | USD spend |
| source_file | string | File name |
| ingest_timestamp | timestamp | Load time |

## Silver Tables

### silver.calendly_invitees

| Field | Type | Notes |
| --- | --- | --- |
| booking_id | string | Stable hash key |
| invitee_uri | string | Calendly invitee URI |
| meeting_id | string | Calendly scheduled event URI |
| event_name | string | Calendly event name |
| event_type_uri | string | Used for campaign mapping |
| source | string | UTM source or mapped channel |
| campaign | string | UTM campaign or mapped channel |
| channel | string | Marketing channel |
| booking_timestamp | timestamp | Invitee creation timestamp |
| booking_date | date | Booking date |
| meeting_start_timestamp | timestamp | Scheduled meeting start |
| meeting_date | date | Meeting date |
| meeting_hour | integer | Meeting hour |
| day_of_week | string | Meeting weekday |
| employee_id | string | Calendly user id |
| employee_email | string | Employee email |
| employee_name | string | Employee display name |
| invitee_email_hash | string | Privacy-preserving hash |
| status | string | Invitee status |
| rescheduled | boolean | Reschedule flag |

### silver.marketing_spend

| Field | Type | Notes |
| --- | --- | --- |
| date | date | Spend date |
| channel | string | Paid channel |
| spend | decimal | USD spend |
| ingested_at | timestamp | Pipeline load time |

## Gold Tables

### gold.daily_bookings_by_source

| Field | Type |
| --- | --- |
| booking_date | date |
| source | string |
| bookings | integer |

### gold.cost_per_booking

| Field | Type |
| --- | --- |
| date | date |
| channel | string |
| spend | decimal |
| bookings | integer |
| cpb | decimal |

### gold.channel_attribution

| Field | Type |
| --- | --- |
| source | string |
| campaign | string |
| channel | string |
| total_bookings | integer |
| total_spend | decimal |
| cpb | decimal |

### gold.time_slot_volume

| Field | Type |
| --- | --- |
| day_of_week | string |
| meeting_hour | integer |
| channel | string |
| bookings | integer |

### gold.employee_meeting_load

| Field | Type |
| --- | --- |
| employee_id | string |
| employee_name | string |
| total_meetings | integer |
| avg_meetings_per_week | decimal |
| max_meetings | integer |
| min_meetings | integer |

