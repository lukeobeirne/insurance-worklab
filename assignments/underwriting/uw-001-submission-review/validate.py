"""Validate the UW-001 commercial property submission review."""

import argparse
import csv
from pathlib import Path
from collections import Counter

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent

EXPECTED_OUTCOMES = {
    "SUB-001": "Ready for Underwriter Review",
    "SUB-002": "Information Required",
    "SUB-003": "Referral Required",
    "SUB-004": "Referral Required",
    "SUB-005": "Information Required",
    "SUB-006": "Outside Standard Appetite",
    "SUB-007": "Referral Required",
    "SUB-008": "Ready for Underwriter Review",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(workbook_path):
    with (ROOT / "materials/submissions.csv").open(
        encoding="utf-8-sig", newline=""
    ) as file:
        records = list(csv.DictReader(file))

    source = {
        record["submission_id"]: record
        for record in records
    }

    require(
        len(records) == len(source) == 8,
        "Invalid source record count or duplicate identifiers."
    )

    require(
        set(source) == set(EXPECTED_OUTCOMES),
        "Unexpected source identifiers."
    )

    wb = load_workbook(workbook_path, data_only=True)

    try:
        ws = wb["Submission Review"]
        seen = set()
        outcomes = Counter()

        for row in ws.iter_rows(values_only=True):
            submission_id = row[0]

            if submission_id not in source:
                continue

            require(
                submission_id not in seen,
                f"Duplicate submission: {submission_id}"
            )

            record = source[submission_id]

            components = [
                record["building_value"],
                record["contents_equipment_value"],
                record["stock_value"],
            ]

            calculated_tiv = sum(
                int(value) for value in components
                if value != "N/A"
            )

            require(
                row[1] == record["applicant"],
                f"Applicant mismatch: {submission_id}"
            )

            require(
                row[2] == calculated_tiv,
                f"Incorrect TIV: {submission_id}"
            )

            require(
                row[5] == EXPECTED_OUTCOMES[submission_id],
                f"Incorrect outcome: {submission_id}"
            )

            require(
                all(
                    value is not None and str(value).strip()
                    for value in row[3:8]
                ),
                f"Incomplete review: {submission_id}"
            )

            seen.add(submission_id)
            outcomes[row[5]] += 1

            print(f"PASS: {submission_id}")

        require(
            seen == set(source),
            "Missing submission reviews."
        )

        require(
            outcomes == Counter(EXPECTED_OUTCOMES.values()),
            "Outcome reconciliation failed."
        )

        print("\nPASS: Source record integrity.")
        print("PASS: Applicant reconciliation.")
        print("PASS: TIV calculations.")
        print("PASS: Individual review outcomes.")
        print("PASS: Review field completeness.")
        print("PASS: Aggregate outcome reconciliation.")
        print("\nAll automated validation checks passed.")

    finally:
        wb.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--workbook",
        type=Path,
        default=ROOT / "deliverables/submission-review.xlsx",
    )

    args = parser.parse_args()
    validate(args.workbook)
