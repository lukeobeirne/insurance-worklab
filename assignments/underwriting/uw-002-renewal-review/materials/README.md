# Renewal Review Source Materials

## Review Date

Use 2026-12-06 as the fixed review date.

All dates, calculations and renewal priorities must be evaluated relative to this date rather than the current system date.

## Datasets

### policies.csv

Existing commercial property policy records.

Each record represents one existing policy, identified by policy_id.

### renewals.csv

Updated information supplied for preliminary renewal review.

Each record represents one proposed renewal.

Applicant identity, broker and property location have been confirmed unchanged. The proposed renewal effective date is the existing policy expiry date.

All other supplied risk characteristics must be reviewed against existing policy information.

### claims.csv

Individual property claims reported within the five-year review period.

Each record represents one claim.

Multiple claims may relate to the same policy.

Aggregate claim counts and incurred costs by policy_id.

## Relationships

- policies to renewals: one-to-one.
- policies to claims: one-to-many.
- Common identifier: policy_id.
- Unique claim identifier: claim_id.

## Data Conventions

- Monetary values are expressed in CAD.
- Dates use YYYY-MM-DD format.
- Blank indicates missing information.
- Unknown indicates unconfirmed information.
- N/A indicates not applicable.
- Zero represents a confirmed numerical value.
- None identified indicates no reported exposure.
- Building condition is the reported general physical condition.
- Existing TIV is the currently recorded insured value.
- Proposed TIV is the total insured value reported for renewal.
- Exclude N/A components from TIV calculations.

## Claims History

The review period covers loss dates from 2021-12-06 through 2026-12-06, inclusive.

Where loss_history_status is Confirmed, the claims dataset represents the complete reported claims history for that period.

A confirmed history with no associated claim records represents zero reported claims.

Where loss_history_status is Not provided, absence of claim records must not be interpreted as zero claims.

## Data Quality

The datasets intentionally contain underwriting exceptions, material changes and information quality issues.

Preserve the original records.

Identify and document issues in the completed renewal review rather than modifying source data.

All records are synthetic.
