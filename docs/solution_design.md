# Solution Design Document

## 1. Objective

Build a data engineering pipeline that combines Calendly invitee webhook data with paid marketing spend data to produce business insights for campaign performance, cost efficiency, calendar optimization, and employee meeting load.

## 2. Requirement Review

### Business Questions

The project must answer:

- How many calls are booked each day by source?
- What is the cost per booking by channel?
- Are bookings increasing, decreasing, or showing seasonal/campaign patterns?
- Which channels and campaigns produce the most bookings at the lowest cost?
- Which hours and weekdays receive the highest booking volume?
- How many meetings does each employee attend weekly?

### Data Requirements

Calendly webhook events:

- Source: Calendly webhook event `invitee.created`
- Format: JSON
- Important fields:
  - `payload.uri`
  - `payload.created_at`
  - `payload.status`
  - `payload.tracking.utm_source`
  - `payload.tracking.utm_campaign`
  - `payload.scheduled_event.uri`
  - `payload.scheduled_event.event_type`
  - `payload.scheduled_event.start_time`
  - `payload.scheduled_event.event_memberships`

Marketing spend:

- Source: public S3 JSON files
- File pattern: `spend_data_YYYY-MM-DD.json`
- Index: `file_index.json`
- Important fields:
  - `date`
  - `channel`
  - `spend`

Campaign event type mapping:

| Channel | Calendly event type URI |
| --- | --- |
| facebook_paid_ads | `https://api.calendly.com/event_types/d639ecd3-8718-4068-955a-436b10d72c78` |
| youtube_paid_ads | `https://api.calendly.com/event_types/dbb4ec50-38cd-4bcd-bbff-efb7b5a6f098` |
| tiktok_paid_ads | `https://api.calendly.com/event_types/bb339e98-7a67-4af2-b584-8dbf95564312` |

## 3. Architecture

The production architecture uses AWS services and Delta Lake on S3.

| Layer | AWS Service | Purpose |
| --- | --- | --- |
| Ingestion | API Gateway, Lambda | Receive and validate Calendly webhooks |
| Raw Storage | S3 Bronze Delta/raw JSON | Preserve immutable incoming events |
| Scheduling | EventBridge | Trigger daily spend ingestion and transformation jobs |
| Processing | AWS Glue Spark | Flatten JSON, normalize spend, calculate metrics |
| Curated Storage | S3 Silver/Gold Delta Lake | Store analytics-ready tables with ACID semantics |
| Catalog | AWS Glue Data Catalog | Register tables for discovery and querying |
| Query | Athena or Streamlit direct read | Support dashboard and ad hoc analysis |
| Visualization | Streamlit | Present business metrics |
| Security | IAM, KMS, Secrets Manager | Least privilege, encryption, secret storage |
| CI/CD | GitHub Actions | Test and validate code before deployment |

## 4. Why This Tech Stack

- AWS S3 provides durable, low-cost storage and is required by the project.
- Delta Lake on S3 provides ACID writes, schema evolution, time travel, and reload safety for Bronze, Silver, and Gold layers.
- API Gateway plus Lambda is suitable for low-latency webhook ingestion and scales with Calendly event volume.
- EventBridge provides managed scheduling for daily spend ingestion after the 06:00 AM EST file arrival.
- AWS Glue scheduled triggers run the Silver/Gold transform after spend ingestion.
- AWS Glue Spark handles JSON flattening and metric transformations without managing servers.
- KMS encryption and IAM policies satisfy production security expectations.
- Streamlit is fast for building interactive dashboards and is explicitly requested by the project.
- GitHub Actions provides automated testing, linting, and deployment gates.

## 5. Data Layers

### Bronze

Bronze stores immutable source-aligned data.

- `bronze/calendly_webhook_events`: raw webhook JSON partitioned by ingest date.
- `bronze/marketing_spend`: raw daily spend JSON partitioned by spend date.

### Silver

Silver stores cleaned, typed, deduplicated entities.

- `silver/calendly_invitees`
  - One row per invitee/employee membership.
  - Flattens nested `scheduled_event`, `tracking`, and employee membership fields.
  - Hashes invitee email for privacy.
- `silver/marketing_spend`
  - One row per date and channel.
  - Enforces numeric spend and date types.

### Gold

Gold stores dashboard-ready metric tables.

- `gold/daily_bookings_by_source`
- `gold/cost_per_booking`
- `gold/booking_trends`
- `gold/channel_attribution`
- `gold/time_slot_volume`
- `gold/employee_meeting_load`

The deployed transform job is `calendly-mi-dev-transform`. It writes Delta Lake tables directly to S3 under `silver/` and `gold/`.

## 6. Metric Definitions

| Metric | Formula / Logic | Grain |
| --- | --- | --- |
| Daily calls booked by source | Distinct `booking_id` grouped by `booking_date`, `source` | date, source |
| CPB by channel | `spend / distinct bookings` | date, channel |
| Booking trend | Daily or weekly booking count by source | date/week, source |
| Channel attribution | bookings, spend, CPB grouped by source/campaign/channel | source, campaign, channel |
| Time slot volume | bookings grouped by meeting hour and day of week | day, hour, channel |
| Employee meeting load | weekly meetings per employee, averaged across weeks | employee |

## 7. Scheduling and Reload Strategy

- Calendly webhooks arrive continuously through API Gateway and Lambda.
- Spend ingestion runs daily after 06:00 AM EST using EventBridge.
- Transform jobs run after ingestion and write to Delta tables using overwrite or merge semantics.
- Failure reload uses the file index plus partition overwrite:
  - Reprocess a specific spend date by overwriting that date partition.
  - Reprocess webhook data by ingest date or event date.
  - Delta Lake history allows rollback if a bad transformation is published.

## 8. Security

- S3 buckets use server-side encryption with AWS KMS.
- Lambda and Glue roles use least-privilege IAM permissions.
- Webhook secrets are stored in Secrets Manager or encrypted environment variables.
- Invitee email is hashed in the Silver layer.
- Raw data access is restricted to engineering roles; dashboard users read only Gold tables.

## 9. Evaluation and Success Criteria

The submission is successful when:

- All required metrics are implemented in Gold-layer outputs.
- The dashboard displays each required visualization or an equivalent business-readable view.
- The pipeline can ingest webhook JSON and marketing spend JSON.
- The design uses AWS services and Delta Lake on S3.
- The documentation explains architecture, data model, scheduling, encryption, reload, and technology choices.
- CI runs linting and tests through GitHub Actions.
- Setup files allow another reviewer to run the project locally or configure it for AWS.

## 10. Operational Checks

- Validate webhook payload schema before Bronze write.
- Track row counts between Bronze, Silver, and Gold.
- Alert on missing spend files after the expected delivery time.
- Alert on CPB spikes, zero bookings with nonzero spend, and schema changes.
- Publish dashboard refresh status and latest data date.
