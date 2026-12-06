"""Validate OP-001 source data, operational metrics and queue ranking."""

import argparse
import csv
import math
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import mean, median

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
START = date(2026, 11, 1)
END = date(2026, 11, 30)

PRIORITIES = {
    "Urgent": 1,
    "High": 2,
    "Routine": 3,
}

STATUSES = {
    "Completed",
    "New",
    "In Progress",
    "Awaiting Information",
    "Awaiting Internal Approval",
}

checks = Counter()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(filename):
    with (ROOT / "materials" / filename).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))


def compare(ws, row, col, expected, layer, formula_ws=None):
    cell = ws.cell(row, col)
    actual = cell.value

    if isinstance(actual, datetime):
        actual = actual.date()

    if expected is None:
        valid = actual in (None, "")
    elif isinstance(expected, (int, float)):
        valid = (
            isinstance(actual, (int, float))
            and not isinstance(actual, bool)
            and math.isclose(
                actual, expected,
                rel_tol=1e-9, abs_tol=1e-9,
            )
        )
    else:
        valid = actual == expected

    require(
        valid,
        f"{ws.title}!{cell.coordinate}: "
        f"expected {expected!r}, actual {actual!r}"
    )

    if formula_ws is not None:
        require(
            formula_ws.cell(row, col).data_type == "f",
            f"{ws.title}!{cell.coordinate}: missing formula"
        )

    checks[layer] += 1


def percentile_inc(values, proportion):
    values = sorted(values)

    if not values:
        return None

    position = (len(values) - 1) * proportion
    lower = math.floor(position)
    upper = math.ceil(position)

    return (
        values[lower]
        + (values[upper] - values[lower])
        * (position - lower)
    )


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def ageing_band(age):
    if age <= 2:
        return "0-2 days"
    if age <= 5:
        return "3-5 days"
    if age <= 10:
        return "6-10 days"
    if age <= 20:
        return "11-20 days"

    return "21+ days"


def derive(record, targets):
    item = dict(record)

    received = date.fromisoformat(record["received_date"])

    completed = (
        date.fromisoformat(record["completion_date"])
        if record["completion_date"] else None
    )

    require(received <= END, "Receipt exceeds snapshot")

    require(
        record["status"] in STATUSES,
        "Unrecognised status"
    )

    require(
        record["priority"] in PRIORITIES,
        "Unrecognised priority"
    )

    require(
        (record["status"] == "Completed")
        == (completed is not None),
        "Status and completion date mismatch"
    )

    if completed is not None:
        require(
            received <= completed <= END,
            "Invalid completion date"
        )

    key = (record["department"], record["work_type"])

    require(key in targets, f"Missing SLA target: {key}")

    sla = targets[key]
    due = received + timedelta(days=sla)

    opening = int(
        received < START
        and (completed is None or completed >= START)
    )

    incoming = int(START <= received <= END)

    throughput = int(
        completed is not None
        and START <= completed <= END
    )

    closing = int(
        received <= END
        and (completed is None or completed > END)
    )

    turnaround = (
        (completed - received).days if throughput else None
    )

    completed_sla = (
        ("Met" if completed <= due else "Missed")
        if throughput else None
    )

    age = (END - received).days if closing else None
    band = ageing_band(age) if closing else None

    open_sla = None
    overdue_days = None
    priority_rank = None

    if closing:
        difference = (due - END).days

        if difference < 0:
            open_sla = "Overdue"
        elif difference == 0:
            open_sla = "Due Today"
        elif difference == 1:
            open_sla = "Due Tomorrow"
        else:
            open_sla = "Within SLA"

        overdue_days = max(0, -difference)
        priority_rank = PRIORITIES[record["priority"]]

    item.update(
        received=received,
        completed=completed,
        sla=sla,
        due=due,
        opening=opening,
        incoming=incoming,
        throughput=throughput,
        closing=closing,
        turnaround=turnaround,
        completed_sla=completed_sla,
        age=age,
        band=band,
        open_sla=open_sla,
        overdue_days=overdue_days,
        priority_rank=priority_rank,
        queue_rank=None,
    )

    return item


def aggregate(items):
    opening = sum(r["opening"] for r in items)
    incoming = sum(r["incoming"] for r in items)
    throughput = sum(r["throughput"] for r in items)
    closing = sum(r["closing"] for r in items)

    durations = [
        r["turnaround"] for r in items
        if r["turnaround"] is not None
    ]

    met = sum(r["completed_sla"] == "Met" for r in items)
    overdue = sum(r["open_sla"] == "Overdue" for r in items)

    difference = opening + incoming - throughput - closing

    require(difference == 0, "Backlog does not reconcile")
    require(len(durations) == throughput, "TAT denominator mismatch")

    return [
        opening,
        incoming,
        throughput,
        closing,
        closing - opening,
        ratio(throughput, incoming),
        mean(durations) if durations else None,
        median(durations) if durations else None,
        percentile_inc(durations, 0.9),
        met,
        ratio(met, throughput),
        overdue,
        ratio(overdue, closing),
        difference,
    ]


def recommended_action(item):
    if item["priority"] == "Urgent":
        return "Escalate immediately"

    if item["open_sla"] == "Overdue":
        return "Review overdue item"

    if item["open_sla"] in {"Due Today", "Due Tomorrow"}:
        return "Prioritise approaching deadline"

    return "Monitor and progress"


def validate_report(path, dashboard, breakdown, queue):
    report = (path.parent / "performance-report.md").read_text(
        encoding="utf-8-sig"
    )

    def integer(value):
        return f"{value:.0f}"

    def decimal(value):
        return f"{value:.2f}"

    def percentage(value):
        return f"{value * 100:.2f}"

    def read_table(heading):
        lines = report.splitlines()

        require(
            heading in lines,
            f"Missing report section: {heading}"
        )

        start = lines.index(heading) + 1
        rows = []

        for line in lines[start:]:
            if line.startswith("#"):
                break

            if line.startswith("|"):
                rows.append([
                    value.strip()
                    for value in line.strip("|").split("|")
                ])

        require(len(rows) >= 2, f"Missing table: {heading}")

        return rows[2:]

    def check_table(heading, expected):
        require(
            read_table(heading) == expected,
            f"Report reconciliation failed: {heading}"
        )

        print(f"PASS: {heading.lstrip('# ')}")

    def metrics(row):
        return [
            dashboard.cell(row, col).value
            for col in range(3, 17)
        ]

    (
        opening, incoming, completed, closing,
        movement, clearance, mean_tat, median_tat,
        p90, met, compliance, overdue,
        overdue_rate, difference,
    ) = metrics(5)

    overall = [
        ["Opening backlog", integer(opening)],
        ["Incoming work", integer(incoming)],
        ["Throughput", integer(completed)],
        ["Closing backlog", integer(closing)],
        ["Net backlog movement", integer(movement)],
        ["Backlog growth (%)", percentage(movement / opening)],
        ["Clearance ratio (%)", percentage(clearance)],
        ["Mean turnaround (days)", decimal(mean_tat)],
        ["Median turnaround (days)", decimal(median_tat)],
        ["P90 turnaround (days)", decimal(p90)],
        ["Completed within SLA", integer(met)],
        ["Completed outside SLA", integer(completed - met)],
        ["SLA compliance (%)", percentage(compliance)],
        ["Overdue outstanding work", integer(overdue)],
        ["Overdue rate (%)", percentage(overdue_rate)],
    ]

    check_table("## 2. Overall Operational Performance", overall)

    departments = []

    for row in range(6, 9):
        m = metrics(row)

        departments.append([
            dashboard.cell(row, 1).value,
            *[integer(v) for v in m[:5]],
            percentage(m[5]),
            percentage(m[10]),
            integer(m[11]),
            percentage(m[12]),
        ])

    check_table("## 3. Departmental Performance", departments)

    work_types = []

    for row in range(9, 15):
        m = metrics(row)

        work_types.append([
            dashboard.cell(row, 2).value,
            integer(m[1]),
            integer(m[2]),
            integer(m[3]),
            percentage(m[10]),
            decimal(m[6]),
            decimal(m[8]),
            integer(m[11]),
        ])

    check_table("## 4. Work-Type Performance", work_types)

    def breakdown_rows(start, end, include_overdue=True):
        result = []

        for row in range(start, end + 1):
            values = [
                breakdown.cell(row, 2).value,
                integer(breakdown.cell(row, 3).value),
            ]

            if include_overdue:
                values.append(
                    integer(breakdown.cell(row, 7).value)
                )

            result.append(values)

        total = ["Total", integer(closing)]

        if include_overdue:
            total.append(integer(overdue))

        result.append(total)

        return result

    check_table(
        "### Backlog Ageing",
        breakdown_rows(4, 8),
    )

    check_table(
        "### Outstanding SLA Status",
        breakdown_rows(9, 12, False),
    )

    check_table(
        "### Outstanding Dependencies",
        breakdown_rows(13, 16),
    )

    check_table(
        "### Assigned Priorities",
        breakdown_rows(17, 19),
    )

    escalation = []

    for row in range(4, 9):
        escalation.append([
            integer(queue.cell(row, 1).value),
            queue.cell(row, 2).value,
            queue.cell(row, 7).value,
            queue.cell(row, 11).value,
            integer(queue.cell(row, 12).value),
        ])

    check_table("## 6. Operational Escalation", escalation)

    require(
        "2026-11-30" in report and "2026-12-06" in report,
        "Reporting dates missing"
    )

    require(
        "Observed associations do not establish causation."
        in report,
        "Missing causation limitation"
    )

    print("PASS: Reporting dates and interpretation limitations.")
    print("PASS: All eight quantitative report tables reconcile.")


def validate(path):
    checks.clear()

    records = read_csv("work-items.csv")
    target_records = read_csv("sla-targets.csv")

    require(len(records) == 90, "Incorrect source record count")

    require(
        all(r["work_item_id"] for r in records),
        "Missing work item ID"
    )

    require(
        len({r["work_item_id"] for r in records}) == 90,
        "Duplicate work item ID"
    )

    targets = {
        (r["department"], r["work_type"]): int(r["sla_days"])
        for r in target_records
    }

    require(
        len(target_records) == len(targets) == 6,
        "Invalid SLA reference records"
    )

    require(
        all(days > 0 for days in targets.values()),
        "Invalid SLA target"
    )

    items = [derive(r, targets) for r in records]

    departments = list(dict.fromkeys(
        r["department"] for r in target_records
    ))

    outstanding = sorted(
        (r for r in items if r["closing"]),
        key=lambda r: (
            r["priority_rank"],
            r["due"],
            r["received"],
            r["work_item_id"],
        ),
    )

    require(len(outstanding) == 29, "Incorrect open queue size")

    for rank, item in enumerate(outstanding, 1):
        item["queue_rank"] = rank

    groups = [
        ("Overall", "All work types"),
        *[(d, "All work types") for d in departments],
        *list(targets),
    ]

    wb = load_workbook(path, data_only=True)
    formulas = load_workbook(path, data_only=False)

    try:
        require(
            wb.sheetnames == [
                "Dashboard",
                "Outstanding Queue",
                "Open Breakdown",
                "Work Items",
                "SLA Targets",
            ],
            "Incorrect workbook structure"
        )

        work = wb["Work Items"]
        dashboard = wb["Dashboard"]
        queue = wb["Outstanding Queue"]
        breakdown = wb["Open Breakdown"]
        sla = wb["SLA Targets"]

        require(
            work.max_row == 93 and work.max_column == 30,
            "Incorrect work item layout"
        )

        require(queue.max_row == 32, "Incorrect queue layout")
        require(breakdown.max_row == 19, "Incorrect breakdown layout")
        require(sla.max_row == 9, "Incorrect target layout")

        compare(dashboard, 2, 2, START, "Metadata")
        compare(dashboard, 2, 4, END, "Metadata")
        compare(
            dashboard, 2, 6,
            date(2026, 12, 6), "Metadata"
        )

        # SLA reference reconciliation

        for row, record in enumerate(target_records, 4):
            values = [
                record["department"],
                record["work_type"],
                int(record["sla_days"]),
            ]

            for col, value in enumerate(values, 1):
                compare(sla, row, col, value, "Source")

        # Source and calculated work item fields

        for row, item in enumerate(items, 4):
            source = [
                item["work_item_id"],
                item["department"],
                item["work_type"],
                item["received"],
                item["completed"],
                item["status"],
                item["priority"],
            ]

            calculated = [
                item["sla"],
                item["due"],
                item["opening"],
                item["incoming"],
                item["throughput"],
                item["closing"],
                item["turnaround"],
                item["completed_sla"],
                item["age"],
                item["band"],
                item["open_sla"],
                item["overdue_days"],
                item["priority_rank"],
                item["queue_rank"],
            ]

            for col, value in enumerate(source, 1):
                compare(work, row, col, value, "Source")

            for col, value in enumerate(calculated, 8):
                compare(
                    work, row, col, value,
                    "Work calculations",
                    formulas["Work Items"],
                )

            # Validate group-specific turnaround helpers

            for col, (department, work_type) in enumerate(
                groups[1:], 22
            ):
                belongs = (
                    item["department"] == department
                    and (
                        work_type == "All work types"
                        or item["work_type"] == work_type
                    )
                )

                expected = (
                    item["turnaround"] if belongs else None
                )

                compare(
                    work, row, col, expected,
                    "Turnaround helpers",
                    formulas["Work Items"],
                )

        print("PASS: Source records and operational calculations.")

        # Dashboard reconciliation

        print("\nVERIFIED KPI RESULTS")

        for row, (department, work_type) in enumerate(groups, 5):
            subset = [
                item for item in items
                if (
                    department == "Overall"
                    or item["department"] == department
                )
                and (
                    work_type == "All work types"
                    or item["work_type"] == work_type
                )
            ]

            metrics = aggregate(subset)

            compare(dashboard, row, 1, department, "Metadata")
            compare(dashboard, row, 2, work_type, "Metadata")

            for col, value in enumerate(metrics, 3):
                compare(
                    dashboard, row, col, value,
                    "Dashboard",
                    formulas["Dashboard"],
                )

            print(f"\n{department} | {work_type}")

            print(
                f"Opening={metrics[0]} | "
                f"Incoming={metrics[1]} | "
                f"Completed={metrics[2]} | "
                f"Closing={metrics[3]}"
            )

            print(
                f"Movement={metrics[4]:+d} | "
                f"Clearance={metrics[5]:.2%}"
            )

            print(
                f"Mean TAT={metrics[6]:.2f} | "
                f"Median={metrics[7]:.2f} | "
                f"P90={metrics[8]:.2f}"
            )

            print(
                f"SLA met={metrics[9]} | "
                f"Compliance={metrics[10]:.2%} | "
                f"Overdue={metrics[11]} | "
                f"Overdue rate={metrics[12]:.2%}"
            )

        # Outstanding work queue reconciliation

        for row, item in enumerate(outstanding, 4):
            compare(
                queue, row, 1,
                item["queue_rank"], "Queue rank"
            )

            values = [
                item["work_item_id"],
                item["department"],
                item["work_type"],
                item["received"],
                item["due"],
                item["priority"],
                item["status"],
                item["age"],
                item["band"],
                item["open_sla"],
                item["overdue_days"],
                recommended_action(item),
            ]

            for col, value in enumerate(values, 2):
                compare(
                    queue, row, col, value,
                    "Queue calculations",
                    formulas["Outstanding Queue"],
                )

        print("\nPASS: Outstanding queue ranking and actions.")

        print("\nTOP FIVE OUTSTANDING ITEMS")

        for item in outstanding[:5]:
            print(
                item["work_item_id"],
                item["department"],
                item["work_type"],
                item["priority"],
                item["open_sla"],
                f"Overdue days={item['overdue_days']}",
            )

        # Open work breakdown reconciliation

        dimensions = [
            (
                "Ageing", "band",
                ["0-2 days", "3-5 days", "6-10 days",
                 "11-20 days", "21+ days"],
            ),
            (
                "SLA Status", "open_sla",
                ["Overdue", "Due Today",
                 "Due Tomorrow", "Within SLA"],
            ),
            (
                "Status", "status",
                ["New", "In Progress", "Awaiting Information",
                 "Awaiting Internal Approval"],
            ),
            (
                "Priority", "priority",
                ["Urgent", "High", "Routine"],
            ),
        ]

        row = 4

        print("\nVERIFIED OPEN WORK BREAKDOWNS")

        for dimension, field, categories in dimensions:
            dimension_total = 0

            print(f"\n{dimension}")

            for category in categories:
                subset = [
                    item for item in outstanding
                    if item[field] == category
                ]

                total = len(subset)
                dimension_total += total

                values = [
                    total,
                    *[
                        sum(
                            item["department"] == d
                            for item in subset
                        )
                        for d in departments
                    ],
                    sum(
                        item["open_sla"] == "Overdue"
                        for item in subset
                    ),
                ]

                compare(
                    breakdown, row, 1,
                    dimension, "Metadata"
                )

                compare(
                    breakdown, row, 2,
                    category, "Metadata"
                )

                for col, value in enumerate(values, 3):
                    compare(
                        breakdown, row, col, value,
                        "Breakdowns",
                        formulas["Open Breakdown"],
                    )

                print(
                    f"{category}: {total} open, "
                    f"{values[-1]} overdue"
                )

                row += 1

            require(
                dimension_total == len(outstanding),
                f"{dimension}: unreconciled breakdown"
            )

        expected_checks = {
            "Source": 648,
            "Work calculations": 1260,
            "Turnaround helpers": 810,
            "Dashboard": 140,
            "Queue rank": 29,
            "Queue calculations": 348,
            "Breakdowns": 80,
            "Metadata": 55,
        }

        require(
            dict(checks) == expected_checks,
            f"Incorrect validation coverage: {dict(checks)}"
        )

        formula_count = sum(
            cell.data_type == "f"
            for ws in formulas.worksheets
            for row in ws.iter_rows()
            for cell in row
        )

        require(formula_count == 2638, "Incorrect formula count")

        require(
            len(formulas["Dashboard"]._charts) == 2,
            "Incorrect chart count"
        )

        validate_report(path, dashboard, breakdown, queue)

        print("\nVALIDATION SUMMARY")

        for layer, count in expected_checks.items():
            print(f"PASS: {layer}: {count}")

        print("PASS: All 2,638 formula results.")
        print("PASS: Backlog reconciliation across all groups.")
        print("PASS: All breakdown totals reconcile.")
        print(f"Total field-level checks: {sum(checks.values())}")

        print("\nAll operational performance checks passed.")

    finally:
        wb.close()
        formulas.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--workbook",
        type=Path,
        default=ROOT / "deliverables/operations-performance.xlsx",
    )

    args = parser.parse_args()
    validate(args.workbook)
