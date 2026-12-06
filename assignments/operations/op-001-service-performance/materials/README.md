# OP-001 - Source Materials

## Datasets

| Dataset | Grain | Primary key | Records |
|---|---|---|---:|
| work-items.csv | One operational work item | work_item_id | 90 |
| sla-targets.csv | One department and work type combination | department + work_type | 6 |

## Work Item Fields

| Field | Definition |
|---|---|
| work_item_id | Unique operational task identifier |
| department | Department responsible for the task |
| work_type | Operational activity being performed |
| received_date | Date the task entered the work queue |
| completion_date | Task completion date; blank for open work |
| status | Operational status at the reporting snapshot |
| priority | Assigned operational priority |

## Service-Level Target Fields

| Field | Definition |
|---|---|
| department | Responsible department |
| work_type | Operational activity |
| sla_days | Permitted elapsed calendar days |

## Relationships

Join work items to SLA targets using both department
and work_type.

The relationship is many-to-one.

## Reporting Scope

- Reporting period: 2026-11-01 to 2026-11-30.
- Operational snapshot: 2026-11-30.
- Reporting date: 2026-12-06.
- Opening backlog: 15.
- Incoming work: 75.
- Completed work: 61.
- Closing backlog: 29.

The extract includes all opening backlog and work received
during the reporting period. Tasks completed before the
reporting period are excluded.

## Interpretation

- Blank completion dates represent outstanding work.
- All statuses reflect the end-of-period snapshot.
- Assigned priority is distinct from SLA status.
- SLA targets use elapsed calendar days.
- Waiting time does not pause the SLA clock.
- Completed work represents operational tasks, not
  necessarily completed insurance transactions.

## Limitations

All records and service targets are synthetic.

Performance differences are deliberately constructed for
educational analysis and do not represent actual insurer
performance or industry benchmarks.

Staffing levels, task complexity, working hours and status
transition histories are unavailable.
