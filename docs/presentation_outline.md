# Presentation Outline

## 1. Business Goal

The project combines Calendly bookings with marketing spend data so the business can measure campaign performance, cost per booking, booking trends, preferred booking times, and employee meeting load.

## 2. Data Sources

- Calendly `invitee.created` webhooks provide booking, invitee, event type, UTM, and employee membership details.
- Public S3 spend JSON files provide daily paid-channel spend for Facebook, YouTube, and TikTok campaigns.

## 3. Architecture

- API Gateway receives Calendly webhook events.
- Lambda writes raw webhook JSON to the Bronze zone in S3.
- A scheduled Lambda ingests daily spend JSON into Bronze.
- AWS Glue Spark transforms Bronze data into Silver and Gold Delta Lake tables on S3.
- Streamlit reads Gold tables from S3 and displays the required metrics.
- GitHub Actions runs CI checks and includes a manual deployment workflow for the AWS stack.

## 4. Data Model

- Bronze preserves raw source data.
- Silver flattens and cleans Calendly invitees and marketing spend.
- Gold stores dashboard-ready metric tables:
  - daily bookings by source
  - cost per booking
  - booking trends
  - channel attribution
  - time slot volume
  - employee meeting load

## 5. Dashboard Walkthrough

- KPI tiles summarize total bookings, total spend, and average CPB.
- Daily bookings and booking trends show campaign performance over time.
- CPB and attribution views identify efficient and inefficient channels.
- Time slot charts show booking patterns by hour and day of week.
- Employee load view highlights weekly meeting workload.

## 6. Technology Choices

- AWS S3 and Delta Lake provide durable, ACID-compliant lake storage.
- Lambda and API Gateway are lightweight and scalable for webhook ingestion.
- EventBridge and Glue triggers provide managed scheduling.
- AWS Glue Spark handles nested JSON transformations and metric aggregation.
- Streamlit provides a fast interactive dashboard.
- GitHub Actions provides repeatable CI/CD.

## 7. Validation

- Webhook POST was tested successfully.
- Spend ingestion Lambda was tested successfully.
- Glue transform job completed successfully.
- Gold Delta outputs exist in S3 and are readable by the dashboard.

