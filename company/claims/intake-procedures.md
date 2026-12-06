# Claims Intake Procedures

## 1. Purpose

Establish a consistent process for receiving, reviewing,
documenting and escalating commercial property loss notifications.

These procedures are fictional internal operating rules for
WorkLab Insurance.

## 2. First Notice of Loss (FNOL)

Required intake information:

- Policy identifier.
- Insured name.
- Loss location.
- Date of loss.
- Date reported.
- Loss type and incident description.
- Reporter contact information.
- Current safety and ongoing damage status.
- Business interruption status.
- Estimated loss amount, if available.

Unknown information must not be interpreted as zero,
none or not applicable.

## 3. Preliminary Policy Verification

Compare the notification against the policy record:

- Policy identifier.
- Named insured.
- Insured property location.
- Policy effective and expiry dates.

For this simulation, a loss falls within the policy period when:

    effective_date <= loss_date < expiry_date

Records use calendar dates without time-of-day information.

A loss outside the recorded policy period, unmatched policy,
or inconsistent insured or property information requires
adjuster referral.

A matching policy record does not establish coverage.
Actual coverage depends on applicable policy terms, conditions,
endorsements, exclusions and the circumstances of the loss.

## 4. Duplicate Claim Detection

Compare incoming notifications against the existing claims register.

Flag a potential duplicate where either:

- The incident reference matches an existing claim; or
- Policy identifier, loss date, loss location and loss type
  all match an existing claim.

Record the matching claim identifier.

Do not create another claim record until the potential
duplicate has been investigated.

A matching record is not conclusive evidence of duplication.

## 5. Documentation Review

Identify whether relevant supporting documents have been received:

- Photographs or other evidence of damage.
- Incident report.
- Repair estimates.
- Emergency mitigation invoices.
- Fire or police reports, where applicable.

Documentation requirements depend on the circumstances
of the loss.

Missing supporting documents must not prevent urgent
escalation or necessary claims handling.

Distinguish:

- Received.
- Outstanding.
- Not applicable.

## 6. Operational Priority

### Urgent

Assign urgent priority where any of the following applies:

- Immediate safety concerns.
- Ongoing property damage.
- Premises rendered unusable.
- Significant ongoing business interruption.

Escalate immediately, regardless of documentation completeness
or potential coverage issues.

### High

Where urgent criteria are not met, assign high priority for:

- Estimated loss of CAD 50,000 or more.
- Unknown safety or ongoing damage status.
- Potential policy inconsistencies requiring adjuster review.

Unknown safety or ongoing damage status requires prompt
clarification.

### Routine

Assign routine priority where no urgent or high-priority
criteria have been identified.

An unknown loss estimate must not be treated as zero.

## 7. Intake Outcomes

Apply the following primary outcome precedence:

1. Potential Duplicate
2. Adjuster Referral Required
3. Information Required
4. Ready for Adjuster Assignment

Record all identified issues, even when a higher-precedence
outcome applies.

Operational priority remains independent of the primary outcome.

Urgent escalation must not be delayed by duplicate checks,
missing information or policy verification.

## 8. Information Requests

Requests should:

- Identify the relevant policy and incident.
- Explain outstanding information clearly.
- Request only relevant documentation.
- Reflect operational urgency.
- Avoid promises regarding coverage or settlement.

## 9. Data Quality Controls

Check for:

- Missing required fields.
- Duplicate identifiers.
- Invalid dates.
- Negative loss estimates.
- Reporting dates preceding loss dates.
- Inconsistent policy and insured information.
- Invalid documentation statuses.

Do not silently correct source records.
Document discrepancies and request clarification.

## 10. Delegated Authority

Claims assistants may collect information, reconcile records,
document exceptions, prioritise notifications and recommend
next actions.

Coverage decisions, reserve decisions, payment authorisation
and settlement decisions remain with authorised claims personnel.
