# Feature Evaluation Framework

## Contents

- Evidence model
- Domain classification
- Viability assessment
- Risk scoring
- Tailored risk prompts
- Cashier-specific lessons
- Integration contracts
- Completion checks

## Evidence model

Use one evidence state for every material finding:

| State | Meaning | Allowed use |
|---|---|---|
| Confirmed | Directly supported by a retrieved source or explicit user answer | May support verdicts and P1 findings |
| Inference | Reasoned conclusion from confirmed facts, with the reasoning stated | May support P2/P3 findings; never leave a viability verdict or P1 as Inference |
| Unknown | Evidence is unavailable, inaccessible, conflicting, or not yet supplied | Keep explicit; treat as blocking when it can change viability or P1 |

Distinguish:

- **Fact:** what a source explicitly states.
- **Assumption:** accepted without sufficient verification.
- **Hypothesis:** an explanation or outcome to test.
- **Recommendation:** proposed action based on evidence and trade-offs.

## Domain classification

Classify only relevant domains; a feature may span several.

| Domain | Typical signals | Required impact map |
|---|---|---|
| Payment initiation and Cashier | checkout, method selection, deeplink, QR, authentication, redirect, callback | customer step, order/payment identifiers, timeout, duplicate action, return path |
| Transaction lifecycle | authorise, capture, cancel, refund, reversal, retry, partial or async status | state machine, legal transitions, terminal states, recovery |
| Source of funds and token | wallet, bank, card, token, binding, balance, limit | credential/token owner, expiry, eligibility, fallback |
| Routing and integration | PSP, bank, merchant, partner, webhook, API, event | contract owner, version, idempotency, ordering, compatibility |
| Money movement and accounting | ledger, fee, FX, settlement, reconciliation, promotion | amount/currency precision, posting, cut-off, mismatch handling |
| Operations | monitoring, manual action, incident, retry, rollback, runbook | signals, ownership, recovery authority, SLA |
| Customer and stakeholder | UI, CS, Finance, Ops, Analytics, merchant, partner | affected cohorts, communications, training, reporting, dependencies |
| Risk and compliance | fraud, abuse, KYC, AML, sanctions, access, privacy, audit | threat, control owner, approval, retained evidence |

## Viability assessment

### Feasibility

Estimate `XS / S / M / L / XL` only as relative complexity, not a delivery promise. State:

- system or policy hard blockers;
- new state, contract, ledger, tooling, or migration work;
- critical dependency and owner;
- estimate confidence and missing discovery.

### Scope

Test:

- Does the proposed behaviour address the framed problem?
- Is the broad pain being reduced, or only one visible symptom?
- What is the smallest version that proves value without weakening safety?
- Which cohort, payment method, partner, or edge case can be deferred?
- What adjacent requirement could expand the feature after commitment?

### Timing

Test:

- Is there a dated regulatory, partner, customer, or market window?
- Which committed work or capacity would this displace?
- Are required platforms, contracts, or operations ready?
- Would waiting reduce uncertainty or merely postpone harm?

### Cost of inaction

Test:

- Does the problem worsen, stay stable, or decay naturally?
- Who absorbs the cost: customer, merchant, Ops, Finance, Risk, or engineering?
- Is a safe workaround available, and what is its recurring cost?
- Is delay reversible? Is the opportunity window reversible?

## Risk scoring

Score each concrete failure scenario by severity and control readiness.

| Priority | Definition | Examples |
|---|---|---|
| P1 | Could cause incorrect or duplicate money movement, unrecoverable ledger/reconciliation inconsistency, material regulatory breach, broad account compromise, or launch-blocking operational incapacity | duplicate charge; wrong settlement currency; no safe recovery path |
| P2 | Material customer, partner, financial, or operational harm with bounded blast radius or viable recovery | stuck payment cohort; refund delay; missing CS tooling |
| P3 | Limited impact, detectable and recoverable through normal operations | copy mismatch; non-critical analytics gap |

Overall risk:

- **Critical:** at least one unresolved P1.
- **High:** controlled P1 remains dependent on pre-launch action, or multiple connected P2s can compound.
- **Medium:** P2s have clear owners and viable controls.
- **Low:** no P1/P2, or only routine controls remain.

Do not lower severity because probability is assumed small. State likelihood separately only when evidence supports it.

For each P1/P2 record:

1. affected flow and trigger;
2. failure or abuse scenario;
3. customer/money/operational consequence;
4. detection and recovery;
5. evidence state and sources;
6. owner and required action.

## Tailored risk prompts

Choose prompts only from affected domains.

### Payment Core

- Which transaction state exists before, during, and after the new behaviour?
- Can retries, double taps, callbacks, or redelivery execute the same financial intent twice?
- Which identifier is the idempotency boundary, and for how long is it stable?
- What happens when authentication succeeds but execution, callback, or client return fails?
- Can token/SOF eligibility change between display and execution?
- Are refund, reversal, settlement, reconciliation, fee, promotion, routing, and FX outcomes preserved?
- How are late, out-of-order, duplicated, or missing events handled?

### Operations

- Which signal detects failure before customers or partners report it?
- Can Ops identify the transaction, understand state, and recover safely?
- Who owns alerts, rollback, manual correction, and reconciliation breaks?
- Does rollback revert code only, or also data/state/partner behaviour?
- What is the safe degraded mode? When must execution stop?
- Are runbook, access, audit trail, and SLA ready before rollout?

### Stakeholders

- Which journey changes for customers, merchants, partners, CS, Finance, Ops, and Analytics?
- Which events and dimensions are needed to measure adoption, success, and harm?
- Does CS see enough state to explain and resolve the issue?
- Which team must change a contract, UI, report, process, staffing model, or training?
- Which dependency has not committed scope or timing?
- How are affected cohorts informed during rollout or rollback?

### Risk & Compliance

- What new abuse path, incentive, velocity, or limit bypass becomes possible?
- Does the feature change authentication strength, access scope, or trusted device assumptions?
- Does it trigger KYC/AML, sanctions, cross-border, scheme, licensing, disclosure, consent, or record-retention review?
- What personal or financial data is newly collected, exposed, transferred, retained, or logged?
- Can an investigator reconstruct who did what, when, and with which decision inputs?
- Which formal approval is required, by whom, and before which milestone?

## Cashier-specific lessons

Apply these as control hypotheses, not claims about an undocumented incident:

- Treat a displayed payment method as a time-bound offer, not proof of execution-time eligibility.
- Preserve one canonical payment intent across refresh, back navigation, app switch, redirect, QR rescan, and double tap.
- Define ownership of the customer-visible state when client, Cashier, Payment Core, and partner disagree.
- Model timeout as unknown outcome until authoritative status is obtained; do not equate timeout with failure.
- Verify deeplink/redirect return, backgrounding, and callback races on each supported platform.
- Keep fallback methods from silently changing amount, currency, fee, promotion, merchant, or customer consent.
- Make error messages consistent with recoverability: retry, choose another method, wait, or contact support.
- Instrument method impression, selection, initiation, authentication, execution, callback, terminal state, and abandonment with stable identifiers.

Search documented incidents or post-mortems before presenting any of these as historical lessons.

## Integration contracts

For each affected API, event, callback, file, or manual interface, confirm:

| Contract concern | Questions |
|---|---|
| Identity | What identifies intent, attempt, transaction, customer, merchant, and partner? |
| Semantics | Which field/state meaning changes? Who owns the canonical interpretation? |
| Compatibility | Is the change additive, versioned, optional, and safe for old consumers? |
| Delivery | At-most-once, at-least-once, or effectively-once? What is the deduplication rule? |
| Ordering | Can messages arrive late or out of order? How is causality determined? |
| Time | Timeout, expiry, clock, cut-off, and replay window? |
| Money | Currency, precision, rounding, fee, FX rate, and sign conventions? |
| Errors | Retryable vs terminal errors, unknown outcomes, and error-code ownership? |
| Security | Authentication, authorisation, signing, replay protection, secret rotation? |
| Operations | Observability, reconciliation, backfill, replay, rollback, and owner? |

## Completion checks

Before reporting, verify:

- viability and downstream risk were assessed independently;
- every P1 and the viability verdict are Confirmed or refuted;
- every question that could change feasibility, scope, timing, cost of inaction, the verdict, or a P1 was resolved before report generation;
- a dated `Build now` rationale has confirmed delivery capacity or explicitly does not depend on meeting that date;
- the risk list describes concrete flows, not categories;
- scope includes explicit non-scope or a stated evidence gap;
- historical claims have traceable sources;
- “no result” is not presented as proof of absence;
- owners and pre-commit conditions are explicit; and
- the recommendation includes a fallback or defer trigger.
