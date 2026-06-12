# Calendly Marketing Insights Data Engineering Project

This project implements a production-oriented data engineering pipeline for Calendly marketing analytics. It ingests Calendly webhook events and paid-channel spend JSON, stores raw and curated data in Delta Lake on AWS S3, calculates business metrics, and serves an interactive Streamlit dashboard.

## Business Objectives

- Measure daily Calendly bookings by marketing source.
- Calculate cost per booking by paid channel.
- Track booking trends over time.
- Attribute bookings to channels and campaigns with UTM parameters and Calendly event types.
- Understand booking demand by hour and day of week.
- Monitor meeting load per employee.

## Deliverables

- Pipeline documentation: `docs/solution_design.md`
- Architecture diagram: `docs/architecture.mmd`
- Data model: `docs/data_model.md`
- ETL code: `src/calendly_pipeline`
- Setup configuration: `.env.example`, `pyproject.toml`, `config/pipeline_config.yml`
- Dashboard: `dashboard/app.py`
- Presentation outline: `docs/presentation_outline.md`
- CI/CD pipeline: `.github/workflows/ci.yml`
- Manual deployment workflow: `.github/workflows/deploy.yml`
- Tests: `tests`

## Quick Start

```powershell
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install -e ".[dev,dashboard,delta]"
copy .env.example .env
python -m calendly_pipeline.cli run-local --config config/pipeline_config.yml
streamlit run dashboard/app.py
```

The default dashboard config reads AWS Gold Delta tables from `s3://calendly-mi-768205044248-us-east-1-dev-data/gold` using `AWS_PROFILE=calendly`. If AWS access is unavailable, the dashboard falls back to the local `data/delta/gold` sample outputs.

The local pipeline config writes to `data/delta` for local validation. For production, set `DATA_LAKE_BASE_URI` to an S3 URI such as `s3://your-bucket/calendly_marketing`.

## Production Flow

1. API Gateway receives Calendly `invitee.created` webhooks.
2. Lambda validates and writes raw webhook JSON to S3 Bronze.
3. A scheduled ingestion job loads daily spend files from the public S3 source.
4. AWS Glue Spark transforms Bronze to Silver Delta tables.
5. Gold Delta tables calculate dashboard-ready metrics.
6. Streamlit reads Gold tables and presents business insights.
7. GitHub Actions runs linting, tests, and build checks on every push or pull request.

## AWS Deployment Status

The AWS foundation and transform layer are deployed in `us-east-1` under stack `calendly-mi-dev`.

- Webhook endpoint: `https://008uh67ds5.execute-api.us-east-1.amazonaws.com/calendly/webhook`
- Data lake bucket: `calendly-mi-768205044248-us-east-1-dev-data`
- Glue transform job: `calendly-mi-dev-transform`
- Daily spend ingestion: `cron(15 11 * * ? *)`
- Daily transform trigger: `cron(45 11 * * ? *)`

See `docs/aws_deployment_status.md` for validation details.

## Notes

The sample requirements reference these Calendly event types as campaign identifiers:

- `facebook_paid_ads`: `https://api.calendly.com/event_types/d639ecd3-8718-4068-955a-436b10d72c78`
- `youtube_paid_ads`: `https://api.calendly.com/event_types/dbb4ec50-38cd-4bcd-bbff-efb7b5a6f098`
- `tiktok_paid_ads`: `https://api.calendly.com/event_types/bb339e98-7a67-4af2-b584-8dbf95564312`
