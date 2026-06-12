# AWS Deployment Status

Last validated: 2026-06-16

## Stack

- Stack name: `calendly-mi-dev`
- Region: `us-east-1`
- AWS account: `768205044248`

## Outputs

| Resource | Value |
| --- | --- |
| Webhook endpoint | `https://008uh67ds5.execute-api.us-east-1.amazonaws.com/calendly/webhook` |
| Data lake bucket | `calendly-mi-768205044248-us-east-1-dev-data` |
| KMS key | `arn:aws:kms:us-east-1:768205044248:key/a21566bb-543e-4755-8577-56193a459a2d` |
| Glue database | `calendly-mi_dev` |
| Spend ingestion Lambda | `calendly-mi-dev-spend-ingestion` |
| Webhook Lambda | `calendly-mi-dev-webhook` |
| Transform Glue job | `calendly-mi-dev-transform` |
| Transform Glue trigger | `calendly-mi-dev-daily-transform` |
| Dashboard Gold source | `s3://calendly-mi-768205044248-us-east-1-dev-data/gold` |

## Schedules

| Schedule | Cron | Purpose |
| --- | --- | --- |
| Spend ingestion | `cron(15 11 * * ? *)` | Ingest day-minus-one public spend JSON after 06:00 AM EST availability |
| Transform job | `cron(45 11 * * ? *)` | Build Silver and Gold Delta tables after spend ingestion |

## Validation Results

- API Gateway webhook POST succeeded and wrote a raw webhook event to Bronze.
- Spend ingestion Lambda succeeded and wrote public spend JSON to Bronze.
- Glue transform job succeeded.
- Silver Delta outputs exist:
  - `silver/calendly_invitees`
  - `silver/marketing_spend`
- Gold Delta outputs exist:
  - `gold/daily_bookings_by_source`
  - `gold/cost_per_booking`
  - `gold/booking_trends`
  - `gold/channel_attribution`
  - `gold/time_slot_volume`
  - `gold/employee_meeting_load`
- Streamlit dashboard is configured to read Gold Delta tables from S3 using `DASHBOARD_GOLD_URI`.
- Dashboard S3 loader validation succeeded with:
  - `daily`: 1 row
  - `cpb`: 99 rows
  - `attribution`: 1 row
  - `time_slots`: 1 row
  - `employee_load`: 1 row

## Latest Successful Glue Run

- Job run ID: `jr_431c9197caad423edfe958e2911c2462f6dad6db8d93ab8cce8c2893661ab31b`
- State: `SUCCEEDED`
- Execution time: 128 seconds
