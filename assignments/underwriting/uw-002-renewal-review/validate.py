"""Validate UW-002 commercial property renewal calculations."""

import argparse
import csv
import math
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
MATERIALS = ROOT / "materials"

REVIEW_DATE = date(2026, 12, 6)
CLAIMS_START = date(2021, 12, 6)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(filename):
    with (MATERIALS / filename).open(
        encoding="utf-8-sig", newline=""
    ) as file:
        return list(csv.DictReader(file))


def calculate_tiv(record):
    fields = [
        "building_value",
        "contents_equipment_value",
        "stock_value",
    ]

    total = 0

    for field in fields:
        value = record[field]

        if value == "N/A":
            continue

        if not value or value == "Unknown":
            return None

        amount = int(value)

        require(amount >= 0, f"Negative value: {field}")

        total += amount

    return total


def expected_values(policy, renewal, claims):
    expiry = date.fromisoformat(policy["expiry_date"])
    days = (expiry - REVIEW_DATE).days

    if days <= 14:
        priority = "Urgent"
    elif days <= 30:
        priority = "High"
    else:
        priority = "Routine"

    existing = int(policy["existing_tiv"])
    reported = int(renewal["proposed_tiv"])
    calculated = calculate_tiv(renewal)

    require(
        calculate_tiv(policy) == existing,
        f'Existing TIV mismatch: {policy["policy_id"]}'
    )

    variance = (
        reported - calculated
        if calculated is not None else None
    )

    change = (
        calculated - existing
        if variance == 0 else None
    )

    percentage = (
        change / existing
        if change is not None and existing > 0
        else None
    )

    history = renewal["loss_history_status"]

    if history == "Confirmed":
        relevant_claims = [
            claim for claim in claims
            if claim["policy_id"] == policy["policy_id"]
            and CLAIMS_START
            <= date.fromisoformat(claim["loss_date"])
            <= REVIEW_DATE
        ]

        claim_count = len(relevant_claims)

        incurred = sum(
            int(claim["incurred_claim_cost"])
            for claim in relevant_claims
        )
    else:
        claim_count = None
        incurred = None

    return [
        policy["applicant"],
        expiry,
        days,
        priority,
        existing,
        reported,
        calculated,
        variance,
        change,
        percentage,
        history,
        claim_count,
        incurred,
    ]


def matches(actual, expected):
    if expected is None:
        return actual in (None, "")

    if isinstance(actual, datetime):
        actual = actual.date()

    if isinstance(expected, (int, float)):
        return (
            isinstance(actual, (int, float))
            and math.isclose(
                actual, expected,
                rel_tol=1e-9,
                abs_tol=1e-9,
            )
        )

    return actual == expected


def validate_assessment(ws, row, policy, renewal, expected):
    policy_id = policy["policy_id"]

    calculated = expected[6]
    variance = expected[7]
    change = expected[8]
    history = expected[10]
    claim_count = expected[11]
    incurred = expected[12]

    missing_values = {"", "Unknown", "Not provided"}

    information_required = (
        calculated is None
        or variance != 0
        or history != "Confirmed"
        or any(
            value in missing_values
            for value in renewal.values()
        )
    )

    change_fields = [
        "nature_of_business",
        "occupancy",
        "construction_type",
        "building_condition",
        "sprinklers",
        "fire_alarm",
        "vacancy_status",
        "neighbouring_hazards",
        "flood_exposure",
        "wildfire_exposure",
    ]

    material_risk_change = any(
        renewal[field] not in missing_values
        and policy[field] not in missing_values
        and renewal[field] != policy[field]
        for field in change_fields
    )

    existing = int(policy["existing_tiv"])

    material_tiv_change = (
        change is not None
        and existing > 0
        and abs(change) * 10 >= existing
    )

    reliable_tiv = (
        calculated if variance == 0 else None
    )

    standard_occupancies = {
        "Professional office",
        "General retail",
        "Low-hazard commercial services",
        "Low-hazard warehouse",
    }

    outside_appetite = (
        policy["province"] != "BC"
        or renewal["vacancy_status"] == "Vacant"
    )

    referral_required = any([
        material_risk_change,
        material_tiv_change,
        reliable_tiv is not None
        and reliable_tiv > 2_000_000,
        int(renewal["year_built"]) < 1970,
        claim_count is not None and claim_count >= 2,
        incurred is not None and incurred > 50_000,
        renewal["sprinklers"] == "No"
        and reliable_tiv is not None
        and reliable_tiv > 1_000_000,
        renewal["flood_exposure"] == "Significant",
        renewal["wildfire_exposure"] == "Significant",
        renewal["occupancy"] not in standard_occupancies,
        renewal["neighbouring_hazards"] == "Significant",
    ])

    if outside_appetite:
        outcome = "Outside Standard Appetite"
    elif referral_required:
        outcome = "Referral Required"
    elif information_required:
        outcome = "Information Required"
    else:
        outcome = "Ready for Underwriter Review"

    require(
        ws.cell(row, 18).value == outcome,
        f"{policy_id}: Incorrect underwriting outcome."
    )

    for column in range(15, 21):
        cell = ws.cell(row, column)

        require(
            isinstance(cell.value, str)
            and bool(cell.value.strip()),
            f"{policy_id}: Incomplete assessment "
            f"at {cell.coordinate}."
        )

    print(f"PASS: {policy_id} - underwriting assessment")

def validate_reporting(ws, workbook_path, policy_index):
    import re
    from collections import Counter

    folder = workbook_path.parent

    summary = (folder / "review-summary.md").read_text(
        encoding="utf-8-sig"
    )

    correspondence = (
        folder / "broker-correspondence.md"
    ).read_text(encoding="utf-8-sig")

    def read_summary_table(heading):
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
            f"Duplicate summary entries: {heading}"
        )

        return result

    priorities = dict(Counter(
        ws.cell(row, 5).value
        for row in range(4, 10)
    ))

    outcomes = dict(Counter(
        ws.cell(row, 18).value
        for row in range(4, 10)
    ))

    priorities["Total"] = len(policy_index)
    outcomes["Total"] = len(policy_index)

    require(
        read_summary_table("Renewal Priorities") == priorities,
        "Management summary priority counts differ."
    )

    require(
        read_summary_table("Review Outcomes") == outcomes,
        "Management summary outcome counts differ."
    )

    for policy_id in policy_index:
        require(
            policy_id in summary,
            f"Missing summary reference: {policy_id}"
        )

    emails = re.split(
        r"(?m)^## Email \d+ - .+$",
        correspondence
    )[1:]

    require(len(emails) == 2, "Expected two broker emails.")

    for email, policy_id in zip(
        emails, ["POL-002", "POL-005"]
    ):
        policy = policy_index[policy_id]
        expiry = date.fromisoformat(policy["expiry_date"])

        expiry_text = (
            f"{expiry.day} {expiry:%B %Y}"
        )

        for value in [
            policy_id,
            policy["applicant"],
            policy["broker"],
            expiry_text,
        ]:
            require(
                value in email,
                f"Correspondence mismatch: {policy_id}: {value}"
            )

    print("PASS: Management summary priority reconciliation.")
    print("PASS: Management summary outcome reconciliation.")
    print("PASS: Policy references.")
    print("PASS: Broker correspondence identities and dates.")

def validate(workbook_path):
    policies = read_csv("policies.csv")
    renewals = read_csv("renewals.csv")
    claims = read_csv("claims.csv")

    policy_index = {
        record["policy_id"]: record
        for record in policies
    }

    renewal_index = {
        record["policy_id"]: record
        for record in renewals
    }

    require(
        len(policies) == len(policy_index) == 6,
        "Invalid policy records."
    )

    require(
        len(renewals) == len(renewal_index) == 6,
        "Invalid renewal records."
    )

    require(
        set(policy_index) == set(renewal_index),
        "Policy-renewal relationship mismatch."
    )

    require(
        len(claims)
        == len({c["claim_id"] for c in claims}) == 4,
        "Invalid claims records."
    )

    require(
        all(c["policy_id"] in policy_index for c in claims),
        "Invalid claims relationship."
    )

    wb = load_workbook(workbook_path, data_only=True)
    formulas = load_workbook(workbook_path, data_only=False)

    try:
        ws = wb["Renewal Review"]
        formula_sheet = formulas["Renewal Review"]

        require(
            matches(ws["B1"].value, REVIEW_DATE),
            "Incorrect review date."
        )

        seen = set()
        checks = 0

        for row in range(4, ws.max_row + 1):
            policy_id = ws.cell(row, 1).value

            require(
                policy_id in policy_index,
                f"Unexpected policy: {policy_id}"
            )

            require(
                policy_id not in seen,
                f"Duplicate policy: {policy_id}"
            )

            expected = expected_values(
                policy_index[policy_id],
                renewal_index[policy_id],
                claims,
            )

            for column, value in enumerate(expected, 2):
                cell = ws.cell(row, column)
                formula_cell = formula_sheet.cell(row, column)

                require(
                    formula_cell.data_type == "f",
                    f"Missing formula: {cell.coordinate}"
                )

                require(
                    matches(cell.value, value),
                    f"{policy_id} | {cell.coordinate} | "
                    f"Expected: {value!r} | "
                    f"Actual: {cell.value!r}"
                )

                checks += 1

            validate_assessment(
                ws,
                row,
                policy_index[policy_id],
                renewal_index[policy_id],
                expected,
            )

            seen.add(policy_id)
            print(f"PASS: {policy_id} - 13 fields")

        require(
            seen == set(policy_index),
            "Missing policy reviews."
        )

        require(checks == 78, "Unexpected check count.")

        validate_reporting(ws, workbook_path, policy_index)

        print("\nPASS: Source relationships.")
        print("PASS: Fixed review date.")
        print("PASS: Renewal deadlines and priorities.")
        print("PASS: TIV reconciliation.")
        print("PASS: Absolute and percentage changes.")
        print("PASS: Claims aggregation.")
        print("PASS: Missing information handling.")
        print("PASS: Formula presence.")
        print(f"\nAll {checks} field-level checks passed.")

    finally:
        wb.close()
        formulas.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--workbook",
        type=Path,
        default=ROOT / "deliverables/renewal-review.xlsx",
    )

    args = parser.parse_args()
    validate(args.workbook)
