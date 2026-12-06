# PA-001 - Source Materials

## Datasets

| Dataset | Grain | Primary key | Records |
|---|---|---|---:|
| policies.csv | One policy | policy_id | 8 |
| endorsement-requests.csv | One endorsement request | request_id | 10 |
| existing-transactions.csv | One existing transaction | transaction_id | 2 |

## Relationships

- Endorsement requests reference policies through policy_id.
- Existing transactions reference policies through policy_id.
- Change types correspond to field names in the policy master.
- Potential duplicates are identified using the matching
  criteria defined in company endorsement procedures.

## Interpretation

- Fixed review date: 2026-12-06.
- All monetary amounts are in CAD.
- Policy effective dates are inclusive.
- Policy expiry dates are exclusive.
- Annual premium adjustments are supplied inputs, not
  independently calculated underwriting rates.
- Positive adjustments indicate additional premium.
- Negative adjustments indicate return premium.
- Zero indicates a confirmed premium-neutral change.
- Blank adjustment amounts indicate unavailable inputs.
- Incomplete supporting information requires clarification.
- Policy records represent the current policy master snapshot.
- Approved future-dated transactions have not yet been
  reflected in the current policy master.
- Proposed amendments must not overwrite the policy master.

## Calculation Controls

Suppress indicative premium calculations where:

- The policy cannot be located.
- The requesting broker does not match.
- The requested effective date is outside the policy period.
- The existing value does not reconcile with the policy master.
- The annual premium adjustment is unavailable.
- Relevant supporting information is incomplete.

Potential duplicates may have indicative calculations
displayed for reconciliation purposes, but must not
be included in proposed processing totals.

Backdated requests may have indicative adjustments calculated
when the necessary inputs reconcile, subject to approval.

Taxes, fees, commissions, minimum premiums and short-rate
calculations are excluded.

All records are synthetic. Contact addresses use the reserved
.invalid domain and must not be used for actual correspondence.
