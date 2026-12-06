"""Validate CL-001 claims intake calculations against source records."""

import argparse
import csv
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
MATERIALS = ROOT / "materials"
REVIEW_DATE = date(2026, 12, 6)

DATE_FIELDS = {
    "effective_date", "expiry_date",
    "loss_date", "reported_date"
}

NUMERIC_FIELDS = {"deductible", "estimated_loss"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(filename, key, count):
    with (MATERIALS / filename).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        records = list(csv.DictReader(f))

    require(len(records) == count, f"{filename}: record count")

    require(
        all(r[key] for r in records),
        f"{filename}: missing identifier"
    )

    require(
        len({r[key] for r in records}) == count,
        f"{filename}: duplicate identifiers"
    )

    return records


def matches(actual, expected):
    if expected is None:
        return actual in (None, "")

    if isinstance(actual, datetime):
        actual = actual.date()

    return actual == expected


def source_value(field, value):
    if value == "":
        return None

    if field in DATE_FIELDS:
        return date.fromisoformat(value)

    if field in NUMERIC_FIELDS:
        return int(value)

    return value


def validate_source_sheet(ws, records):
    headers = list(records[0])

    require(
        ws.max_column == len(headers),
        f"{ws.title}: unexpected column count"
    )

    require(
        ws.max_row == len(records) + 1,
        f"{ws.title}: unexpected row count"
    )

    require(
        [cell.value for cell in ws[1]] == headers,
        f"{ws.title}: header mismatch"
    )

    checks = 0

    for row, record in enumerate(records, 2):
        for col, field in enumerate(headers, 1):
            expected = source_value(field, record[field])
            cell = ws.cell(row, col)

            require(
                matches(cell.value, expected),
                f"{ws.title}!{cell.coordinate}: source mismatch"
            )

            checks += 1

    print(f"PASS: {ws.title} - {checks} source fields")
    return checks


def expected_values(notification, policy_index, claims, documents):
    n = notification

    loss_date = date.fromisoformat(n["loss_date"])
    reported_date = date.fromisoformat(n["reported_date"])

    delay = (reported_date - loss_date).days

    require(
        delay >= 0 and reported_date <= REVIEW_DATE,
        f'{n["notification_id"]}: invalid notification dates'
    )

    estimate = (
        int(n["estimated_loss"])
        if n["estimated_loss"] else None
    )

    require(
        estimate is None or estimate >= 0,
        "Negative loss estimate"
    )

    policy = policy_index.get(n["policy_id"])

    if policy:
        policy_match = "Matched"

        effective = date.fromisoformat(policy["effective_date"])
        expiry = date.fromisoformat(policy["expiry_date"])

        within_period = (
            "Yes" if effective <= loss_date < expiry else "No"
        )

        insured_match = (
            "Yes"
            if n["reported_insured"] == policy["named_insured"]
            else "No"
        )

        address_match = (
            "Yes"
            if n["loss_location"] == policy["property_address"]
            else "No"
        )

    else:
        policy_match = "Not found"
        effective = None
        expiry = None
        within_period = "Not verifiable"
        insured_match = "Not verifiable"
        address_match = "Not verifiable"

    matching_claims = []

    composite_fields = [
        "policy_id",
        "loss_date",
        "loss_location",
        "loss_type",
    ]

    for claim in claims:
        incident_match = (
            bool(n["incident_reference"])
            and n["incident_reference"] == claim["incident_reference"]
        )

        composite_match = all(
            n[field] == claim[field]
            for field in composite_fields
        )

        if incident_match or composite_match:
            matching_claims.append(claim["claim_id"])

    duplicate = "Yes" if matching_claims else "No"

    matching_ids = (
        ", ".join(matching_claims)
        if matching_claims else None
    )

    outstanding = sum(
        value == "Outstanding"
        for field, value in documents.items()
        if field != "notification_id"
    )

    return [
        n["policy_id"],
        n["reported_insured"],
        n["loss_type"],
        loss_date,
        reported_date,
        delay,
        estimate,
        policy_match,
        effective,
        expiry,
        within_period,
        insured_match,
        address_match,
        duplicate,
        matching_ids,
        outstanding,
    ]


def validate_assessment(ws, row, notification, expected):
    notification_id = notification["notification_id"]

    estimate = expected[6]
    policy_match = expected[7]
    within_period = expected[10]
    insured_match = expected[11]
    address_match = expected[12]
    duplicate = expected[13]
    outstanding_documents = expected[15]

    policy_issue = (
        policy_match != "Matched"
        or within_period != "Yes"
        or insured_match != "Yes"
        or address_match != "Yes"
    )

    urgent = any([
        notification["safety_concern"] == "Yes",
        notification["ongoing_damage"] == "Yes",
        notification["premises_unusable"] == "Yes",
        notification["business_interruption"] == "Significant",
    ])

    high = any([
        estimate is not None and estimate >= 50_000,
        notification["safety_concern"] == "Unknown",
        notification["ongoing_damage"] == "Unknown",
        policy_issue,
    ])

    if urgent:
        priority = "Urgent"
    elif high:
        priority = "High"
    else:
        priority = "Routine"

    required_fields = [
        "policy_id",
        "reported_insured",
        "loss_location",
        "loss_date",
        "reported_date",
        "loss_type",
        "incident_description",
        "reporter_contact",
        "safety_concern",
        "ongoing_damage",
        "premises_unusable",
        "business_interruption",
    ]

    information_gaps = [
        field for field in required_fields
        if notification[field].strip() in {"", "Unknown"}
    ]

    information_required = (
        bool(information_gaps)
        or outstanding_documents > 0
    )

    if duplicate == "Yes":
        outcome = "Potential Duplicate"
    elif policy_issue:
        outcome = "Adjuster Referral Required"
    elif information_required:
        outcome = "Information Required"
    else:
        outcome = "Ready for Adjuster Assignment"

    require(
        ws.cell(row, 19).value == priority,
        f"{notification_id}: Expected priority {priority!r}"
    )

    require(
        ws.cell(row, 21).value == outcome,
        f"{notification_id}: Expected outcome {outcome!r}"
    )

    # Check completeness of narrative assessment fields
    for col in (18, 20, 22, 23):
        cell = ws.cell(row, col)

        require(
            isinstance(cell.value, str)
            and bool(cell.value.strip()),
            f"{notification_id}: Incomplete assessment "
            f"at {cell.coordinate}"
        )

    print(
        f"PASS: {notification_id} - "
        f"{priority} | {outcome}"
    )


def validate_reporting(ws, workbook_path, notification_index, policy_index):
    import re
    from collections import Counter

    folder = workbook_path.parent

    summary = (folder / "review-summary.md").read_text(
        encoding="utf-8-sig"
    )

    correspondence = (
        folder / "broker-correspondence.md"
    ).read_text(encoding="utf-8-sig")

    def normalize(text):
        return " ".join(text.split())

    def read_table(heading):
        section = summary.split(
            f"## {heading}\n", 1
        )[1].split("\n## ", 1)[0]

        entries = re.findall(
            r"(?m)^\|[ \t]*([^|\n]+?)[ \t]*"
            r"\|[ \t]*(\d+)[ \t]*\|[ \t]*$",
            section,
        )

        result = {
            label.strip(): int(count)
            for label, count in entries
        }

        require(
            len(entries) == len(result),
            f"Duplicate table entries: {heading}"
        )

        return result

    rows = list(range(4, 13))

    priorities = dict(Counter(
        ws.cell(row, 19).value for row in rows
    ))

    outcomes = dict(Counter(
        ws.cell(row, 21).value for row in rows
    ))

    priorities["Total"] = len(rows)
    outcomes["Total"] = len(rows)

    require(
        read_table("Operational Priorities") == priorities,
        "Priority summary mismatch"
    )

    require(
        read_table("Intake Outcomes") == outcomes,
        "Outcome summary mismatch"
    )

    outstanding = sum(
        ws.cell(row, 17).value for row in rows
    )

    affected = sum(
        ws.cell(row, 17).value > 0 for row in rows
    )

    require(
        outstanding == 10 and affected == 4,
        "Outstanding documentation totals differ"
    )

    normalized = normalize(summary)

    require(
        "Ten supporting documents remain outstanding across four notifications."
        in normalized,
        "Documentation summary mismatch"
    )

    estimates = [
        ws.cell(row, 8).value
        for row in rows
        if ws.cell(row, 8).value not in (None, "")
    ]

    require(len(estimates) == 8, "Estimate count mismatch")

    total = sum(estimates)

    require(
        f"CAD {total:,.0f}" in normalized,
        "Reported loss estimate total mismatch"
    )

    require(
        "including notifications flagged as potential duplicates"
        in normalized,
        "Missing duplicate exposure qualification"
    )

    require(
        "not a measure of unique claim exposure" in normalized,
        "Missing financial interpretation limitation"
    )

    for notification_id in notification_index:
        require(
            notification_id in summary,
            f"Missing summary reference: {notification_id}"
        )

    emails = re.split(
        r"(?m)^## Email \d+ - .+$",
        correspondence
    )[1:]

    require(len(emails) == 2, "Expected two emails")

    for email, notification_id in zip(
        emails, ["FNOL-002", "FNOL-006"]
    ):
        n = notification_index[notification_id]
        p = policy_index[n["policy_id"]]

        loss_date = date.fromisoformat(n["loss_date"])
        date_text = f"{loss_date.day} {loss_date:%B %Y}"

        email = normalize(email)

        for value in [
            notification_id,
            n["policy_id"],
            n["reported_insured"],
            p["broker"],
            date_text,
        ]:
            require(
                value in email,
                f"Correspondence mismatch: {notification_id}: {value}"
            )

    print("PASS: Operational priority reconciliation.")
    print("PASS: Intake outcome reconciliation.")
    print("PASS: Outstanding documentation totals.")
    print("PASS: Reported loss estimate reconciliation.")
    print("PASS: Duplicate exposure qualification.")
    print("PASS: Notification references.")
    print("PASS: Correspondence identities and dates.")


def validate(workbook_path):
    policies = read_csv("policies.csv", "policy_id", 7)

    notifications = read_csv(
        "notifications.csv", "notification_id", 9
    )

    claims = read_csv(
        "existing-claims.csv", "claim_id", 2
    )

    documents = read_csv(
        "documentation.csv", "notification_id", 9
    )

    policy_index = {r["policy_id"]: r for r in policies}

    notification_index = {
        r["notification_id"]: r for r in notifications
    }

    document_index = {
        r["notification_id"]: r for r in documents
    }

    require(
        set(document_index) == set(notification_index),
        "Documentation relationship mismatch"
    )

    require(
        all(c["policy_id"] in policy_index for c in claims),
        "Invalid existing claim relationship"
    )

    unmatched = {
        n["notification_id"]
        for n in notifications
        if n["policy_id"] not in policy_index
    }

    require(
        unmatched == {"FNOL-005"},
        "Unexpected unmatched policy records"
    )

    wb = load_workbook(workbook_path, data_only=True)
    formulas = load_workbook(workbook_path, data_only=False)

    try:
        source_checks = 0

        for sheet, records in [
            ("Policies", policies),
            ("Notifications", notifications),
            ("Existing Claims", claims),
            ("Documentation", documents),
        ]:
            source_checks += validate_source_sheet(
                wb[sheet], records
            )

        ws = wb["Claims Intake"]
        fs = formulas["Claims Intake"]

        require(
            matches(ws["B1"].value, REVIEW_DATE),
            "Incorrect review date"
        )

        require(
            ws["A3"].value == "Notification ID",
            "Incorrect review layout"
        )

        require(ws.max_row == 12, "Unexpected row count")
        require(ws.max_column == 23, "Unexpected column count")

        seen = set()
        checks = 0

        for row in range(4, 13):
            notification_id = ws.cell(row, 1).value

            require(
                notification_id in notification_index,
                f"Unexpected notification: {notification_id}"
            )

            require(
                notification_id not in seen,
                f"Duplicate review: {notification_id}"
            )

            expected = expected_values(
                notification_index[notification_id],
                policy_index,
                claims,
                document_index[notification_id],
            )

            for col, value in enumerate(expected, 2):
                cell = ws.cell(row, col)

                require(
                    fs.cell(row, col).data_type == "f",
                    f"Missing formula: {cell.coordinate}"
                )

                require(
                    matches(cell.value, value),
                    f"{notification_id} | {cell.coordinate} | "
                    f"Expected: {value!r} | Actual: {cell.value!r}"
                )

                checks += 1

            validate_assessment(
                ws,
                row,
                notification_index[notification_id],
                expected,
            )

            seen.add(notification_id)

            print(f"PASS: {notification_id} - 16 fields")

        require(
            seen == set(notification_index),
            "Missing notification reviews"
        )

        require(checks == 144, "Unexpected calculation count")

        validate_reporting(
            ws, workbook_path, notification_index, policy_index
        )
        require(source_checks == 259, "Unexpected source field count")

        print("\nPASS: Source record reconciliation.")
        print("PASS: Dataset relationships.")
        print("PASS: Reporting delays.")
        print("PASS: Policy matching.")
        print("PASS: Policy period verification.")
        print("PASS: Insured and address verification.")
        print("PASS: Duplicate detection.")
        print("PASS: Documentation counts.")
        print("PASS: Missing loss estimate handling.")
        print("PASS: Formula presence.")

        print(f"\nSource fields validated: {source_checks}")
        print(f"Calculated fields validated: {checks}")
        assessment_checks = len(seen) * 6

        print(f"Assessment fields validated: {assessment_checks}")
        print(f"Total field-level checks: {source_checks + checks + assessment_checks}")

    finally:
        wb.close()
        formulas.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--workbook",
        type=Path,
        default=ROOT / "deliverables/claims-intake.xlsx",
    )

    args = parser.parse_args()
    validate(args.workbook)
