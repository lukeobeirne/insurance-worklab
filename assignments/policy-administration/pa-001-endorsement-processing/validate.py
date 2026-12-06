"""Validate PA-001 endorsement processing against source records."""

import argparse
import csv
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent
MATERIALS = ROOT / "materials"
REVIEW_DATE = date(2026, 12, 6)

DATE_FIELDS = {
    "effective_date",
    "expiry_date",
    "request_date",
    "requested_effective_date",
}

NUMERIC_FIELDS = {
    "tiv",
    "deductible",
    "annual_premium",
    "annual_premium_adjustment",
}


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


def source_value(field, value, record):
    if value == "":
        return None

    if field in DATE_FIELDS:
        return date.fromisoformat(value)

    if field in NUMERIC_FIELDS:
        return Decimal(value)

    if (
        field in {"existing_value", "proposed_value"}
        and record.get("change_type") in {"tiv", "deductible"}
    ):
        return Decimal(value)

    return value


def matches(actual, expected):
    if expected is None:
        return actual in (None, "")

    if isinstance(actual, datetime):
        actual = actual.date()

    if isinstance(expected, Decimal):
        return (
            isinstance(actual, (int, float))
            and not isinstance(actual, bool)
            and Decimal(str(actual)) == expected
        )

    return actual == expected


def validate_source_sheet(ws, records):
    headers = list(records[0])

    require(
        ws.max_column == len(headers),
        f"{ws.title}: column count mismatch"
    )

    require(
        ws.max_row == len(records) + 1,
        f"{ws.title}: row count mismatch"
    )

    require(
        [cell.value for cell in ws[1]] == headers,
        f"{ws.title}: header mismatch"
    )

    checks = 0

    for row, record in enumerate(records, 2):
        for col, field in enumerate(headers, 1):
            expected = source_value(
                field, record[field], record
            )

            cell = ws.cell(row, col)

            require(
                matches(cell.value, expected),
                f"{ws.title}!{cell.coordinate}: source mismatch"
            )

            checks += 1

    print(f"PASS: {ws.title} - {checks} source fields")

    return checks


def expected_values(request, policy_index, transactions):
    r = request

    request_date = date.fromisoformat(r["request_date"])

    requested_date = date.fromisoformat(
        r["requested_effective_date"]
    )

    require(
        request_date <= REVIEW_DATE,
        "Request date exceeds review date"
    )

    change_type = r["change_type"]

    existing = source_value(
        "existing_value", r["existing_value"], r
    )

    proposed = source_value(
        "proposed_value", r["proposed_value"], r
    )

    annual_adjustment = source_value(
        "annual_premium_adjustment",
        r["annual_premium_adjustment"],
        r,
    )

    policy = policy_index.get(r["policy_id"])

    if policy:
        policy_match = "Matched"
        named_insured = policy["named_insured"]

        master_value = source_value(
            change_type,
            policy[change_type],
            policy,
        )

        broker_match = (
            "Yes"
            if r["requesting_broker"] == policy["broker"]
            else "No"
        )

        effective = date.fromisoformat(
            policy["effective_date"]
        )

        expiry = date.fromisoformat(
            policy["expiry_date"]
        )

        within_period = (
            "Yes"
            if effective <= requested_date < expiry
            else "No"
        )

        existing_match = (
            "Yes" if existing == master_value else "No"
        )

        term_days = (expiry - effective).days

        require(term_days > 0, "Invalid policy term")

        remaining_days = (
            (expiry - requested_date).days
            if within_period == "Yes" else None
        )

    else:
        policy_match = "Not found"
        named_insured = None
        master_value = None
        broker_match = "Not verifiable"
        effective = None
        expiry = None
        within_period = "Not verifiable"
        existing_match = "Not verifiable"
        term_days = None
        remaining_days = None

    backdated = (
        "Yes" if requested_date < request_date else "No"
    )

    matching_transactions = []

    for t in transactions:
        request_match = (
            r["request_id"] == t["original_request_id"]
        )

        transaction_value = source_value(
            "proposed_value", t["proposed_value"], t
        )

        composite_match = all([
            r["policy_id"] == t["policy_id"],
            change_type == t["change_type"],
            requested_date == date.fromisoformat(
                t["effective_date"]
            ),
            proposed == transaction_value,
        ])

        if request_match or composite_match:
            matching_transactions.append(
                t["transaction_id"]
            )

    duplicate = (
        "Yes" if matching_transactions else "No"
    )

    matching_ids = (
        ", ".join(matching_transactions)
        if matching_transactions else None
    )

    calculation_allowed = all([
        policy_match == "Matched",
        broker_match == "Yes",
        within_period == "Yes",
        existing_match == "Yes",
        annual_adjustment is not None,
        term_days is not None and term_days > 0,
        r["supporting_information_status"] == "Complete",
    ])

    indicative_adjustment = None

    if calculation_allowed:
        indicative_adjustment = (
            annual_adjustment
            * Decimal(remaining_days)
            / Decimal(term_days)
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

    return [
        r["policy_id"],
        named_insured,
        request_date,
        requested_date,
        r["requesting_broker"],
        change_type,
        existing,
        master_value,
        proposed,
        policy_match,
        broker_match,
        effective,
        expiry,
        within_period,
        backdated,
        existing_match,
        term_days,
        remaining_days,
        annual_adjustment,
        r["premium_adjustment_source"],
        r["supporting_information_status"],
        duplicate,
        matching_ids,
        indicative_adjustment,
    ]


def validate_formula_fields(ws, formulas, row, expected):
    for col, value in enumerate(expected, 2):
        cell = ws.cell(row, col)

        require(
            formulas.cell(row, col).data_type == "f",
            f"{ws.title}!{cell.coordinate}: missing formula"
        )

        require(
            matches(cell.value, value),
            f"{ws.title}!{cell.coordinate} | "
            f"Expected: {value!r} | Actual: {cell.value!r}"
        )

    return len(expected)


def validate_assessment(ws, row, request, expected):
    request_id = request["request_id"]

    administrative_fields = {
        "mailing_address",
        "contact_email",
    }

    classification = (
        "Administrative"
        if request["change_type"] in administrative_fields
        else "Risk-related"
    )

    referral_required = any([
        expected[9] != "Matched",
        expected[10] != "Yes",
        expected[13] != "Yes",
        expected[14] == "Yes",
        classification == "Risk-related",
    ])

    information_required = any([
        expected[15] != "Yes",
        expected[18] is None,
        expected[20] != "Complete",
        not request["existing_value"],
        not request["proposed_value"],
    ])

    if expected[21] == "Yes":
        outcome = "Potential Duplicate"
    elif referral_required:
        outcome = "Referral Required"
    elif information_required:
        outcome = "Information Required"
    else:
        outcome = "Ready for Authorised Processing"

    require(
        ws.cell(row, 26).value == classification,
        f"{request_id}: Expected classification {classification!r}"
    )

    require(
        ws.cell(row, 29).value == outcome,
        f"{request_id}: Expected outcome {outcome!r}"
    )

    # Validate narrative completeness
    for col in (27, 28, 30, 31):
        cell = ws.cell(row, col)

        require(
            isinstance(cell.value, str)
            and bool(cell.value.strip()),
            f"{request_id}: Incomplete assessment at {cell.coordinate}"
        )

    print(
        f"PASS: {request_id} - "
        f"{classification} | {outcome}"
    )

    return outcome, ws.cell(row, 30).value


def validate_reporting(review, workbook_path, request_index, policy_index):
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
            r"\|[ \t]*(-?\d+(?:\.\d+)?)[ \t]*\|[ \t]*$",
            section,
        )

        result = {
            label.strip(): Decimal(value)
            for label, value in entries
        }

        require(
            len(entries) == len(result),
            f"Duplicate table entries: {heading}"
        )

        return result

    rows = range(4, 14)

    classifications = dict(Counter(
        review.cell(row, 26).value for row in rows
    ))

    outcomes = dict(Counter(
        review.cell(row, 29).value for row in rows
    ))

    for outcome in [
        "Ready for Authorised Processing",
        "Referral Required",
        "Information Required",
        "Potential Duplicate",
    ]:
        outcomes.setdefault(outcome, 0)

    classifications["Total"] = len(request_index)
    outcomes["Total"] = len(request_index)

    require(
        read_table("Change Classifications") == classifications,
        "Classification summary mismatch"
    )

    require(
        read_table("Processing Outcomes") == outcomes,
        "Processing outcome summary mismatch"
    )

    additional = Decimal("0.00")
    returns = Decimal("0.00")
    excluded = Decimal("0.00")

    calculated = 0
    unavailable = 0
    neutral = 0
    duplicates = 0

    for row in rows:
        value = review.cell(row, 25).value
        duplicate = review.cell(row, 23).value == "Yes"

        if duplicate:
            duplicates += 1

        if value in (None, ""):
            unavailable += 1
            continue

        calculated += 1
        amount = Decimal(str(value))

        if duplicate:
            excluded += amount
        elif amount > 0:
            additional += amount
        elif amount < 0:
            returns += amount
        else:
            neutral += 1

    expected_premiums = {
        "Additional premium": additional,
        "Return premium (signed)": returns,
        "Net indicative adjustment": additional + returns,
        "Excluded potential duplicate adjustment": excluded,
    }

    require(
        read_table("Indicative Premium Adjustments")
        == expected_premiums,
        "Indicative premium summary mismatch"
    )

    require(calculated == 5, "Calculated adjustment count mismatch")
    require(unavailable == 5, "Unavailable adjustment count mismatch")
    require(neutral == 2, "Premium-neutral count mismatch")
    require(duplicates == 1, "Duplicate count mismatch")

    normalized = normalize(summary)

    require(
        "Potential duplicate adjustments are excluded"
        in normalized,
        "Missing duplicate exclusion qualification"
    )

    require(
        "The net indicative adjustment is not authorised premium"
        in normalized,
        "Missing financial interpretation limitation"
    )

    for request_id in request_index:
        require(
            request_id in summary,
            f"Missing summary reference: {request_id}"
        )

    emails = re.split(
        r"(?m)^## Email \d+ - .+$",
        correspondence
    )[1:]

    require(len(emails) == 2, "Expected two broker emails")

    for email, request_id in zip(
        emails, ["END-008", "END-010"]
    ):
        request = request_index[request_id]
        policy = policy_index[request["policy_id"]]

        effective = date.fromisoformat(
            request["requested_effective_date"]
        )

        date_text = f"{effective.day} {effective:%B %Y}"
        email = normalize(email)

        expected_details = [
            request_id,
            request["policy_id"],
            policy["named_insured"],
            policy["broker"],
            date_text,
        ]

        if request["change_type"] == "tiv":
            for value in [
                request["existing_value"],
                policy["tiv"],
                request["proposed_value"],
            ]:
                expected_details.append(
                    f"CAD {Decimal(value):,.0f}"
                )

        elif request["change_type"] == "property_address":
            expected_details.append(request["proposed_value"])
            expected_details.append("END-007")

        for value in expected_details:
            require(
                value in email,
                f"Correspondence mismatch: {request_id}: {value}"
            )

    print("\nPASS: Classification summary reconciliation.")
    print("PASS: Processing outcome reconciliation.")
    print("PASS: Additional and return premium reconciliation.")
    print("PASS: Net indicative premium reconciliation.")
    print("PASS: Duplicate adjustment exclusion.")
    print("PASS: Missing and zero adjustment distinction.")
    print("PASS: Request references.")
    print("PASS: Correspondence identities, dates and values.")


def validate(workbook_path):
    policies = read_csv("policies.csv", "policy_id", 8)

    requests = read_csv(
        "endorsement-requests.csv", "request_id", 10
    )

    transactions = read_csv(
        "existing-transactions.csv", "transaction_id", 2
    )

    policy_index = {p["policy_id"]: p for p in policies}

    request_index = {
        r["request_id"]: r for r in requests
    }

    require(
        all(r["policy_id"] in policy_index for r in requests),
        "Unmatched request policy"
    )

    require(
        all(t["policy_id"] in policy_index for t in transactions),
        "Unmatched transaction policy"
    )

    wb = load_workbook(workbook_path, data_only=True)
    formulas = load_workbook(workbook_path, data_only=False)

    try:
        source_checks = 0

        for sheet, records in [
            ("Policies", policies),
            ("Requests", requests),
            ("Existing Transactions", transactions),
        ]:
            source_checks += validate_source_sheet(
                wb[sheet], records
            )

        review = wb["Endorsement Review"]
        amendments = wb["Proposed Amendments"]

        for ws, columns in [
            (review, 31),
            (amendments, 10),
        ]:
            require(
                matches(ws["B1"].value, REVIEW_DATE),
                f"{ws.title}: incorrect review date"
            )

            require(ws.max_row == 13, "Incorrect row count")
            require(ws.max_column == columns, "Incorrect column count")

            require(
                ws["A3"].value == "Request ID",
                "Incorrect register layout"
            )

        expected_index = {}
        assessment_index = {}
        assessment_checks = 0
        amendment_assessment_checks = 0

        review_checks = 0
        amendment_checks = 0
        posting_checks = 0

        for row in range(4, 14):
            request_id = review.cell(row, 1).value

            require(
                request_id in request_index,
                f"Unexpected request: {request_id}"
            )

            require(
                request_id not in expected_index,
                f"Duplicate review: {request_id}"
            )

            expected = expected_values(
                request_index[request_id],
                policy_index,
                transactions,
            )

            expected_index[request_id] = expected

            assessment_index[request_id] = validate_assessment(
                review,
                row,
                request_index[request_id],
                expected,
            )

            assessment_checks += 6

            review_checks += validate_formula_fields(
                review,
                formulas["Endorsement Review"],
                row,
                expected,
            )

            print(f"PASS: {request_id} - 24 review fields")

        require(
            set(expected_index) == set(request_index),
            "Missing endorsement reviews"
        )

        seen_amendments = set()

        for row in range(4, 14):
            request_id = amendments.cell(row, 1).value

            require(
                request_id in expected_index,
                f"Unexpected amendment: {request_id}"
            )

            require(
                request_id not in seen_amendments,
                f"Duplicate amendment: {request_id}"
            )

            expected = expected_index[request_id]

            amendment_values = [
                expected[0],
                expected[5],
                expected[7],
                expected[8],
                expected[3],
                expected[23],
            ]

            amendment_checks += validate_formula_fields(
                amendments,
                formulas["Proposed Amendments"],
                row,
                amendment_values,
            )

            require(
                amendments.cell(row, 10).value == "Not posted",
                f"{request_id}: unauthorised transaction status"
            )

            outcome, action = assessment_index[request_id]

            for col, value in [(8, outcome), (9, action)]:
                cell = amendments.cell(row, col)

                require(
                    formulas["Proposed Amendments"]
                    .cell(row, col).data_type == "f",
                    f"{request_id}: Missing amendment formula"
                )

                require(
                    matches(cell.value, value),
                    f"{request_id}: Amendment assessment mismatch "
                    f"at {cell.coordinate}"
                )

                amendment_assessment_checks += 1

            posting_checks += 1

            seen_amendments.add(request_id)

            print(f"PASS: {request_id} - 6 amendment fields")

        require(
            seen_amendments == set(request_index),
            "Missing proposed amendments"
        )

        require(source_checks == 224, "Incorrect source check count")
        require(review_checks == 240, "Incorrect review check count")
        require(amendment_checks == 60, "Incorrect amendment check count")
        require(posting_checks == 10, "Incorrect posting check count")

        print("\nPASS: Source data reconciliation.")
        print("PASS: Policy and broker verification.")
        print("PASS: Effective date and backdating checks.")
        print("PASS: Existing value reconciliation.")
        print("PASS: Duplicate transaction detection.")
        print("PASS: Premium calculation suppression.")
        print("PASS: Signed premium adjustments.")
        print("PASS: Half-up monetary rounding.")
        print("PASS: Proposed amendment reconciliation.")
        print("PASS: Policy master remains unchanged.")
        print("PASS: All transactions remain unposted.")
        print("PASS: Formula presence.")

        print(f"\nSource fields validated: {source_checks}")
        print(f"Review fields validated: {review_checks}")
        print(f"Amendment fields validated: {amendment_checks}")
        print(f"Posting status checks: {posting_checks}")

        total = (
            source_checks
            + review_checks
            + amendment_checks
            + posting_checks
        )

        require(
            assessment_checks == 60,
            "Incorrect assessment check count"
        )

        require(
            amendment_assessment_checks == 20,
            "Incorrect amendment assessment check count"
        )

        total += assessment_checks + amendment_assessment_checks

        print("\nPASS: Change classifications.")
        print("PASS: Processing outcome precedence.")
        print("PASS: Narrative assessment completeness.")
        print("PASS: Amendment outcome and action reconciliation.")

        print(f"Assessment fields validated: {assessment_checks}")
        print(f"Amendment assessment fields validated: {amendment_assessment_checks}")
        validate_reporting(
            review,
            workbook_path,
            request_index,
            policy_index,
        )

        print(f"\nTotal field-level checks: {total}")

    finally:
        wb.close()
        formulas.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)

    parser.add_argument(
        "--workbook",
        type=Path,
        default=ROOT / "deliverables/endorsement-processing.xlsx",
    )

    args = parser.parse_args()
    validate(args.workbook)
