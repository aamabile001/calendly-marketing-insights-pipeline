# Submission Checklist

| Requirement | Status | Artifact |
| --- | --- | --- |
| Review objectives, data requirements, evaluation, and success criteria | Complete | `docs/solution_design.md` |
| Pipeline documentation | Complete | `docs/solution_design.md`, `docs/pipeline_runbook.md`, `docs/aws_deployment_status.md` |
| Architecture diagram | Complete | `docs/architecture.mmd` |
| Data model | Complete | `docs/data_model.md` |
| ETL scripts | Complete | `src/calendly_pipeline`, `scripts/glue_transform.py` |
| Setup configuration | Complete | `.env.example`, `config/pipeline_config.yml`, `pyproject.toml`, `infra/cloudformation.yml` |
| AWS resources | Complete | `infra/cloudformation.yml`, `scripts/deploy_aws.ps1` |
| Delta Lake on S3 | Complete | AWS Glue writes Silver and Gold Delta tables to S3 |
| Scheduling | Complete | EventBridge spend schedule and Glue daily transform trigger |
| Encryption | Complete | S3 data lake uses AWS KMS customer-managed key |
| Failure reload mechanism | Complete | `docs/pipeline_runbook.md` |
| Daily calls booked by source | Complete | `gold/daily_bookings_by_source`, dashboard tab |
| Cost per booking by channel | Complete | `gold/cost_per_booking`, dashboard tab |
| Bookings trend over time | Complete | `gold/booking_trends`, dashboard tab |
| Channel attribution | Complete | `gold/channel_attribution`, dashboard tab |
| Booking volume by time slot / day of week | Complete | `gold/time_slot_volume`, dashboard tab |
| Meeting load per employee | Complete | `gold/employee_meeting_load`, dashboard tab |
| Final dashboard | Complete | `dashboard/app.py`, `dashboard/data_loader.py`, `docs/dashboard_runbook.md` |
| GitHub CI pipeline | Complete | `.github/workflows/ci.yml` |
| GitHub CD pipeline | Complete | `.github/workflows/deploy.yml` |
| Presentation or video support | Complete | `docs/presentation_outline.md` |
| SME approval artifact | Prepared | `docs/sme_approval_template.md` |

## Notes

- The deployed dashboard currently shows one booking because only one sample Calendly webhook has been posted to the live endpoint. Real counts will increase after the Calendly organization webhook is configured to send `invitee.created` events.
- GitHub deployment workflow expects `AWS_ROLE_TO_ASSUME` to be configured as a GitHub repository secret.

