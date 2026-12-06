# Submission Records

## Dataset

submissions.csv contains eight fictional commercial property insurance submissions received for preliminary underwriting review in December 2026.

All applicants, brokers, addresses and insurance records are synthetic.

## Data Definitions

- submission_id: Unique submission identifier.
- applicant: Applicant business name.
- broker: Submitting insurance brokerage.
- property_address: Fictional property location.
- province: Canadian province code.
- effective_date: Requested policy inception date.
- nature_of_business: Applicant's business activity.
- tenure: Ownership or tenancy status.
- construction_type: Primary building construction.
- year_built: Original construction year.
- major_upgrade_year: Year of major building system upgrades.
- occupancy: Activities conducted at the insured property.
- other_occupants: Other occupants at the property.
- vacancy_status: Current occupancy status.
- sprinklers: Automatic sprinkler availability.
- fire_alarm: Fire alarm availability.
- neighbouring_hazards: Known significant neighbouring hazards.
- flood_exposure: Reported flood exposure.
- wildfire_exposure: Reported wildfire exposure.
- building_value: Submitted building insured value.
- contents_equipment_value: Submitted contents and equipment insured value.
- stock_value: Submitted stock insured value.
- submitted_tiv: Total insured value reported by the broker.
- loss_history_status: Availability of five-year loss history.
- claim_count: Number of claims during the previous five years.
- incurred_claim_cost: Total incurred claim costs during that period.
- significant_losses: Description of significant historical losses.

## Data Conventions

- All monetary values are in Canadian dollars.
- Dates use YYYY-MM-DD format.
- Blank values indicate missing information.
- Unknown indicates information that has not been established.
- N/A indicates information that is not applicable.
- Zero represents a reported numerical value of zero.
- None identified indicates no reported exposure, not independently verified absence of risk.
- Property value components marked N/A are excluded from TIV calculations.

## Data Quality

The records intentionally contain potential omissions, inconsistencies and underwriting exceptions.

Do not assume that submitted information has been validated.

Preserve the original source records and document findings separately.

Apply the commercial property underwriting guidelines when reviewing submissions.
