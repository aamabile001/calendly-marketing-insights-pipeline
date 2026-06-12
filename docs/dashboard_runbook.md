# Dashboard Runbook

## AWS-Connected Dashboard

The Streamlit dashboard reads the deployed Gold Delta tables from S3.

```powershell
copy .env.example .env
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install -e ".[dashboard]"
streamlit run dashboard/app.py
```

On Windows, if the project is inside a deeply nested folder and Streamlit installation hits a long-path error, create the virtual environment in a shorter path:

```powershell
python -m venv C:\short_venvs\calendly_dashboard_venv
C:\short_venvs\calendly_dashboard_venv\Scripts\python.exe -m pip install -e ".[dashboard]"
C:\short_venvs\calendly_dashboard_venv\Scripts\streamlit.exe run dashboard/app.py
```

Required environment values:

```text
AWS_PROFILE=calendly
AWS_REGION=us-east-1
DASHBOARD_GOLD_URI=s3://calendly-mi-768205044248-us-east-1-dev-data/gold
```

If AWS credentials or S3 access are unavailable, the app falls back to local sample Gold tables under `data/delta/gold`.

Validated local URL:

```text
http://localhost:8501
```

## Dashboard Data Sources

| Dashboard dataset | S3 Delta path |
| --- | --- |
| Daily bookings | `s3://calendly-mi-768205044248-us-east-1-dev-data/gold/daily_bookings_by_source` |
| Cost per booking | `s3://calendly-mi-768205044248-us-east-1-dev-data/gold/cost_per_booking` |
| Booking trends | `s3://calendly-mi-768205044248-us-east-1-dev-data/gold/booking_trends` |
| Channel attribution | `s3://calendly-mi-768205044248-us-east-1-dev-data/gold/channel_attribution` |
| Time slot volume | `s3://calendly-mi-768205044248-us-east-1-dev-data/gold/time_slot_volume` |
| Employee load | `s3://calendly-mi-768205044248-us-east-1-dev-data/gold/employee_meeting_load` |
