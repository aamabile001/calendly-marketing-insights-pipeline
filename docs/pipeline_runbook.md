# Pipeline Runbook

## Daily Schedule

1. Calendly webhooks are written to Bronze continuously.
2. EventBridge starts spend ingestion after 06:15 AM EST.
3. AWS Glue trigger starts the transform job after 06:45 AM EST.
4. Transformation job reads Bronze, writes Silver Delta, and publishes Gold metrics.
5. Dashboard refreshes from Gold tables.

## Reload Procedure

### Spend Reload

1. Identify affected spend date.
2. Fetch the source file from `spend_data_YYYY-MM-DD.json`.
3. Overwrite the Bronze and Silver partitions for that date.
4. Rebuild affected Gold tables.
5. Confirm CPB and attribution totals.

### Webhook Reload

1. Identify affected ingestion date or meeting date.
2. Reprocess raw webhook files from Bronze.
3. Deduplicate by invitee URI, meeting URI, and employee membership.
4. Rebuild Silver invitees and Gold tables.

## Failure Handling

- Missing spend file: alert after expected arrival window and retry with backoff.
- Malformed webhook: store rejected payload in a quarantine prefix.
- Schema drift: fail the transform job and open an engineering review.
- Bad Gold publish: use Delta Lake history to restore the previous version.

## Deployed Jobs

- Spend ingestion Lambda: `calendly-mi-dev-spend-ingestion`
- Transform Glue job: `calendly-mi-dev-transform`
- Transform trigger: `calendly-mi-dev-daily-transform`

## Data Quality Checks

- Webhook event must equal `invitee.created`.
- Scheduled event URI must be present.
- Event type URI should map to one of the three campaign channels or be labeled `unknown`.
- Spend must be nonnegative.
- Gold row counts should be nonzero for active campaign dates.
- CPB should be null only when bookings are zero.
