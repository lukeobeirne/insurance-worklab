# Policy Endorsement Processing Procedures

## 1. Purpose

Establish a consistent process for reviewing, calculating,
documenting and escalating mid-term policy changes.

These are fictional internal operating procedures for
WorkLab Insurance.

## 2. Endorsement Request Requirements

Each request should contain:

- Unique request identifier.
- Policy identifier.
- Request date.
- Requested effective date.
- Requesting broker.
- Requested change type.
- Existing and proposed policy information, where applicable.
- Supporting information relevant to the change.

Missing information must be documented and clarified.

## 3. Policy Verification

Confirm that:

- The policy exists.
- The requesting broker matches the recorded broker.
- The policy is in force on the requested effective date.
- Existing values reconcile with the policy record.
- The requested change has not already been processed.

An unmatched policy or broker discrepancy requires referral
for investigation before processing.

## 4. Effective Date Verification

For this simulation, a requested effective date is within
the policy period when:

    policy_effective_date <= endorsement_effective_date < policy_expiry_date

Requests outside the policy period require referral.

A request is considered backdated when:

    endorsement_effective_date < request_date

All backdated requests require underwriting approval.

Future-dated requests within the policy period may be
prepared for authorised processing.

Do not substitute the request date for the requested
effective date without authorisation.

## 5. Administrative Changes

Examples include:

- Mailing address changes.
- Contact information changes.
- Correction of clerical errors.

Administrative changes may be prepared for routine
processing when verified and complete.

A mailing address change must not be confused with a
change to the insured property location.

A change to the insured legal entity is not automatically
a routine administrative correction.

## 6. Risk-Related Changes

Examples include:

- Changes to insured property values.
- Changes to insured property location.
- Changes in occupancy or business activities.
- Changes to deductibles.
- Changes to fire protection.
- Addition or removal of coverage.

Risk-related changes require underwriting approval.

Apply relevant commercial property underwriting guidelines
and document any additional referral triggers.

## 7. Indicative Premium Adjustments

For eligible monetary changes, use the supplied annual
premium adjustment amount.

The annual adjustment must be supplied by underwriting
or the simulated rating system.

Do not independently determine insurance rates.

For this simulation:

    policy_term_days = expiry_date - effective_date

    remaining_days = expiry_date - endorsement_effective_date

    prorated_adjustment =
        annual_premium_adjustment
        * remaining_days
        / policy_term_days

Round the final adjustment to two decimal places using
half-up monetary rounding.

Interpretation:

- Positive adjustment: indicative additional premium.
- Negative adjustment: indicative return premium.
- Zero adjustment: confirmed premium-neutral transaction.
- Missing adjustment: calculation unavailable.

Administrative changes designated premium-neutral have
a confirmed annual adjustment of zero.

Do not calculate adjustments where the policy cannot be
verified, the effective date is outside the policy period,
or required premium inputs are unavailable.

Backdated requests may have indicative calculations prepared
when all inputs are valid, but must not be processed without
authorisation.

Taxes, fees, commissions, minimum premiums and short-rate
calculations are excluded from this simulation.

## 8. Duplicate Transaction Detection

Compare incoming requests against the existing endorsement
transaction register.

Flag potential duplicates where either:

- The request identifier matches an existing transaction; or
- Policy identifier, change type, requested effective date
  and proposed value all match an existing transaction.

Record the matching transaction identifier.

Do not process a potential duplicate until investigated.

## 9. Processing Outcomes

Apply the following primary outcome precedence:

1. Potential Duplicate
2. Referral Required
3. Information Required
4. Ready for Authorised Processing

Referral Required includes:

- Unmatched policies.
- Broker discrepancies.
- Effective dates outside the policy period.
- Backdated requests.
- Risk-related changes.

Information Required includes unresolved mandatory fields,
inconsistent existing values and missing premium inputs.

Record all identified issues, even when a higher-precedence
outcome applies.

Ready for Authorised Processing does not mean that an
endorsement has been issued or coverage amended.

## 10. Proposed Policy Amendments

Record:

- Request identifier.
- Policy identifier.
- Field to be amended.
- Existing value.
- Proposed value.
- Requested effective date.
- Indicative premium adjustment.
- Processing outcome.
- Required approval or next action.

The existing policy master must remain unchanged.

Proposed amendments are not posted policy transactions.

## 11. Data Quality and Transaction Controls

Check for:

- Missing or duplicate identifiers.
- Invalid dates.
- Inconsistent existing policy values.
- Invalid or negative insured values.
- Missing premium inputs.
- Duplicate transactions.
- Incorrect premium adjustment signs.
- Incorrect rounding.
- Unauthorised processing.

Retain original source records and document all exceptions.

## 12. Delegated Authority

Policy administration assistants may review requests,
reconcile records, prepare indicative calculations,
document proposed amendments and request information.

Final approval, premium authorisation, binding and issuance
remain with authorised personnel.
