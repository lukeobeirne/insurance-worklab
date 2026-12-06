# OP-001 - Assessment and Validation

## Validation Results

| Validation Layer | Result |
|---|---|
| Source data reconciliation | 648/648 passed |
| Operational calculations | 1260/1260 passed |
| Turnaround calculation helpers | 810/810 passed |
| Dashboard KPIs | 140/140 passed |
| Outstanding queue ranks | 29/29 passed |
| Outstanding queue calculations | 348/348 passed |
| Open work breakdowns | 80/80 passed |
| Reporting metadata | 55/55 passed |
| Total field-level checks | 3370/3370 passed |
| Excel formula results | 2638/2638 passed |
| Quantitative management report tables | 8/8 passed |
| Backlog reconciliation | Passed |
| Reporting dates and selected limitations | Passed |

## Key Findings

- Backlog increased from 15 to 29 work items.
- Incoming volume was 75 against throughput of 61.
- Completed SLA compliance was 68.85%.
- Eighteen of 29 outstanding items were overdue.
- Documentation and risk-related endorsement reviews
  had the lowest completed SLA compliance at 37.50%.
- Seventeen overdue items were awaiting information
  or internal approval.

## Analytical Competencies

- Operational KPI calculation and interpretation.
- Backlog and workflow reconciliation.
- Service-level performance measurement.
- Descriptive statistics and percentile calculation.
- Departmental and work-type segmentation.
- Exception prioritisation and escalation.
- Dependency and bottleneck investigation.
- Evidence-based management recommendations.

## Validation Methodology

Workbook source records are reconciled against the
original CSV datasets.

Operational calculations and KPI results are separately
derived using Python.

All 2638 saved Excel formula results are checked against
the independently calculated expectations.

Outstanding queue rankings are validated using assigned
priority, SLA due date, receipt date and work item ID.

The eight quantitative management report tables are
reconciled against the validated workbook.

The formula checks are included in the 3370 field-level
checks and are not additional to that total.

## Limitations

- Validation reads saved Excel calculation results.
- Chart presence is checked, not visual rendering.
- Report reconciliation does not independently validate
  qualitative reasoning or recommendations.
- All operational data and SLA targets are fictional.
- The analysis covers a single reporting month.
- Staffing, task complexity and status-transition data
  are unavailable.
- Associations do not establish underlying causes.
- The workbook is a fixed-period analytical deliverable.

## AI Assistance

AI assisted with scenario development, synthetic datasets,
workbook generation, Excel formulas, Python validation,
analytical interpretation and management reporting.

The deliverables are AI-assisted worked examples.
No independently assessed professional competency score
is claimed.

## Reproducibility

Install the dependency:

    python -m pip install openpyxl==3.1.5

Validate the published workbook and report:

    python assignments/operations/op-001-service-performance/validate.py

To regenerate the workbook:

    python assignments/operations/op-001-service-performance/build_workbook.py

The generated workbook is saved under private/op-001.

Open the generated workbook in Excel, force recalculation,
save and close it before validation. Copy the performance
report into the same private directory if necessary.

Run:

    python assignments/operations/op-001-service-performance/validate.py --workbook private/op-001/operations-performance.xlsx

## Conclusion

The completed worked example passed the implemented
operational, statistical, reconciliation and reporting
checks, subject to the documented limitations.
