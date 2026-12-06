# CL-001 - Source Materials

## Datasets

| Dataset | Grain | Primary key | Records |
|---|---|---|---:|
| policies.csv | One policy | policy_id | 7 |
| notifications.csv | One loss notification | notification_id | 9 |
| existing-claims.csv | One existing claim | claim_id | 2 |
| documentation.csv | One documentation record per notification | notification_id | 9 |

## Relationships

- Notifications reference policies through policy_id.
- Existing claims reference policies through policy_id.
- Documentation records reference notifications through notification_id.
- Potential duplicates are identified using incident references or the composite incident matching criteria defined in company procedures.

## Interpretation

- Fixed review date: 2026-12-06.
- All monetary amounts are in CAD.
- Policy expiry dates are exclusive for this simulation.
- Blank estimated loss amounts represent unavailable estimates, not zero.
- Unknown status represents unresolved information.
- Documentation applicability has been supplied for each notification.
- Outstanding documents represent information still to be obtained.
- Estimated loss amounts are preliminary reported amounts, not approved reserves or payments.
- Deductibles are supplied for policy context only.
- Existing claims are provided solely for duplicate screening.
- Unmatched policy references and inconsistent notification details may represent intentional review exceptions.

All records are synthetic. Contact addresses use the reserved
.invalid domain and must not be used for actual correspondence.
