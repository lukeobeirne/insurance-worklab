# Operational Performance Standards

## 1. Reporting Scope

Operational performance is measured for three departments:

- Underwriting.
- Claims.
- Policy Administration.

Each work item represents one operational task.

Completing an operational task does not necessarily mean
that the underlying insurance policy or claim is closed.

## 2. Reporting Period

The reporting period is inclusive of its start and end dates.

The operational snapshot represents the end of the final
reporting day.

Work received before the reporting period must be retained
where relevant to opening backlog and period throughput.

## 3. Service-Level Targets

All targets are expressed in elapsed calendar days.

| Department | Work Type | SLA Days |
|---|---|---:|
| Underwriting | New business submission review | 5 |
| Underwriting | Renewal review | 5 |
| Claims | Claims intake | 1 |
| Claims | Documentation review | 3 |
| Policy Administration | Administrative endorsement | 3 |
| Policy Administration | Risk-related endorsement review | 5 |

The SLA relates to completion of the specified operational
task, not final underwriting approval, claim settlement
or policy issuance.

These targets are fictional internal operating standards,
not statutory or industry-wide requirements.

## 4. SLA Due Date

    sla_due_date = received_date + sla_days

A task completed on its due date meets its SLA.

For this simulation:

- Calendar days are used instead of business days.
- Same-day completion has a turnaround time of zero days.
- Waiting time does not pause the SLA clock.
- No retrospective SLA changes are permitted.

## 5. Operational Statuses

Permitted statuses:

- New
- In Progress
- Awaiting Information
- Awaiting Internal Approval
- Completed

Completed items must have a completion date.

Open items must not have a completion date in the snapshot.

## 6. Incoming Work Volume

Number of work items received during the reporting period.

## 7. Throughput

Number of work items completed during the reporting period,
regardless of when they were received.

Do not restrict throughput to items received during
the same reporting period.

## 8. Opening Backlog

Number of work items received before the reporting period
that were not completed before its start date.

## 9. Closing Backlog

Number of work items received by the reporting period end
that remain incomplete at that date.

## 10. Backlog Reconciliation

    closing_backlog =
        opening_backlog + incoming_volume - throughput

This simulation excludes cancellations, reopened tasks
and transfers between departments.

Reconcile backlog independently at both total and
department levels.

## 11. Net Backlog Movement

    net_backlog_movement =
        closing_backlog - opening_backlog

Positive movement indicates backlog growth.

Negative movement indicates backlog reduction.

## 12. Clearance Ratio

    clearance_ratio =
        throughput / incoming_volume

A ratio above 100% indicates that completed work exceeded
incoming work during the reporting period.

A ratio below 100% indicates that incoming work exceeded
completed work.

A zero incoming volume produces an undefined ratio,
not zero percent.

## 13. Turnaround Time

For completed items:

    turnaround_days = completion_date - received_date

Calculate:

- Mean turnaround time.
- Median turnaround time.
- 90th percentile turnaround time.

Use the Excel PERCENTILE.INC convention for percentiles.

Only items completed during the reporting period are
included in period turnaround metrics.

Do not combine open item age with completed turnaround time.

## 14. Completed SLA Compliance

A completed work item meets its SLA when:

    completion_date <= sla_due_date

    sla_compliance_rate =
        completed_items_within_sla / completed_items

The denominator includes only items completed during
the reporting period.

A zero denominator produces an undefined rate.

Open overdue items must not be included in this denominator.

## 15. Open Work Ageing

For outstanding work:

    age_days = snapshot_date - received_date

Ageing bands:

- 0-2 days
- 3-5 days
- 6-10 days
- 11-20 days
- 21+ days

Ageing is based on elapsed calendar days since receipt.

## 16. Open SLA Status

Classify each outstanding item as:

- Overdue: snapshot date is after the SLA due date.
- Due Today: snapshot date equals the SLA due date.
- Due Tomorrow: SLA due date is one day after the snapshot.
- Within SLA: SLA due date is more than one day away.

    overdue_days = MAX(0, snapshot_date - sla_due_date)

    overdue_rate = overdue_open_items / closing_backlog

A zero closing backlog produces an undefined overdue rate.

Overdue rate measures outstanding work and is distinct
from completed SLA compliance.

## 17. Operational Priorities

Source records contain an assigned operational priority:

- Urgent
- High
- Routine

Prioritise the outstanding work queue using:

1. Assigned priority: Urgent, High, Routine.
2. SLA due date: earliest first.
3. Received date: earliest first.
4. Work item identifier: ascending.

Urgent work requires immediate operational escalation
regardless of SLA status.

Flag overdue items independently of assigned priority.

## 18. Bottleneck Analysis

Compare operational performance by:

- Department.
- Work type.
- Outstanding work status.
- Assigned priority.

Identify concentrations of overdue work, long turnaround
times and unresolved dependencies.

Awaiting Information and Awaiting Internal Approval
represent current outstanding work dependencies.

A snapshot does not establish how long an item has spent
in a particular status.

Observed performance differences do not independently
establish their underlying causes.

## 19. Data Quality Controls

Check for:

- Missing or duplicate work item identifiers.
- Missing mandatory fields.
- Unrecognised departments or work types.
- Unrecognised operational statuses.
- Missing or invalid service targets.
- Completion dates preceding receipt dates.
- Dates beyond the operational snapshot.
- Status and completion date inconsistencies.
- Negative turnaround times or work ages.
- Incorrect SLA classifications.
- Unreconciled backlog movements.
- Incorrect metric denominators.
- Double-counted operational tasks.

## 20. Interpretation Limitations

Throughput measures completed work volume, not individual
employee productivity.

Differences in task complexity, staffing and available
working hours may affect departmental performance.

Recommendations must distinguish observed findings from
hypotheses requiring further investigation.
