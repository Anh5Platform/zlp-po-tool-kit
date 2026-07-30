# Feature Evaluation Framework

## Contents

- Evidence model
- Domain classification
- Viability assessment
- Risk scoring
- Core risk prompts
- Domain-specific control hypotheses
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

Classify only relevant domains. Do not assume the feature belongs to payments, consumer UX, or any other domain from the organisation alone.

| Domain | Typical signals | Required impact map |
|---|---|---|
| Customer journey and experience | onboarding, discovery, search, navigation, form, notification, support, accessibility | user steps, cohorts, channels, fallback, trust and comprehension |
| Workflow and business rules | lifecycle, approval, eligibility, limit, scheduling, retry, case management | business object, state transitions, policy owner, exception and recovery |
| Platform and integration | API, SDK, webhook, event, partner, migration, shared service | contract owner, compatibility, ordering, dependency, rollout and rollback |
| Data, analytics and AI | tracking, reporting, recommendation, model, experiment, automation, decisioning | source, lineage, quality, bias, explainability, freshness, retention and human override |
| Growth, communication and monetisation | campaign, pricing, promotion, subscription, referral, ranking, messaging | target cohort, consent, incentive, attribution, guardrail and unintended behaviour |
| Marketplace, fulfilment and partner operations | inventory, matching, order, delivery, seller/provider tools, SLA | supply-demand flow, ownership transfer, exceptions, disputes and partner readiness |
| Internal tools and operations | admin, workflow automation, queue, bulk action, reporting, manual override | role, authority, audit trail, error recovery, staffing and process change |
| Identity, security and privacy | login, access, role, device, profile, personal data, permission | principal, authentication, authorisation, data exposure, revocation and audit |
| Regulated or financial flows | payment, wallet, lending, insurance, health, identity verification, regulated content | protected outcome, regulatory boundary, irreversible action, reconciliation and approval |

Map the feature at three levels:

1. **Experience:** actors, affected cohorts, entry/exit points, alternative path, and failure experience.
2. **System and data:** business objects, states, rules, services, interfaces, events, models, records, and dependencies.
3. **Organisation:** decision owner, delivery teams, operations, support, commercial, legal/risk, analytics, and external parties.

## Viability assessment

### Feasibility

Estimate `XS / S / M / L / XL` only as relative complexity, not a delivery promise. State:

- technical, operational, policy, legal, or capability blockers;
- new state, contract, data, model, tooling, migration, or process work;
- critical dependency and owner;
- estimate confidence and missing discovery.

### Scope

Test:

- Does the proposed behaviour address the framed problem?
- Is the broad pain being reduced, or only one visible symptom?
- What is the smallest version that proves value without weakening essential controls?
- Which cohort, channel, workflow, integration, or edge case can be deferred?
- What adjacent requirement could expand the feature after commitment?

### Timing

Test:

- Is there a dated regulatory, contractual, customer, operational, or market window?
- Which committed work or capacity would this displace?
- Are required platforms, data, contracts, teams, and operations ready?
- Would waiting reduce uncertainty or merely postpone harm?

### Cost of inaction

Test:

- Does the problem worsen, stay stable, or decay naturally?
- Who absorbs the cost: users, customers, partners, operations, commercial teams, risk, or engineering?
- Is a safe workaround available, and what is its recurring cost?
- Is delay reversible? Is the opportunity window reversible?

## Risk scoring

Score each concrete failure scenario by severity and control readiness.

| Priority | Definition | Examples |
|---|---|---|
| P1 | Could cause severe or irreversible customer harm, material legal/regulatory breach, broad security/privacy compromise, corrupt critical records or decisions, major financial loss, or launch-blocking operational incapacity | unauthorised access; unsafe automated decision; destructive bulk action without recovery; duplicate charge |
| P2 | Material customer, partner, commercial, data, or operational harm with bounded blast radius or viable recovery | broken journey for a cohort; stale decision data; support team lacks recovery tooling |
| P3 | Limited impact, detectable and recoverable through normal operations | minor copy inconsistency; non-critical analytics gap |

Overall risk:

- **Critical:** at least one unresolved P1.
- **High:** a controlled P1 remains dependent on pre-launch action, or connected P2s can compound.
- **Medium:** P2s have clear owners and viable controls.
- **Low:** no P1/P2, or only routine controls remain.

Do not lower severity because probability is assumed small. State likelihood separately only when evidence supports it.

For each P1/P2 record:

1. affected flow and trigger;
2. failure, misuse, or abuse scenario;
3. customer, business, data, legal, or operational consequence;
4. detection, containment, and recovery;
5. evidence state and sources;
6. owner and required action.

## Core risk prompts

Choose prompts only from affected domains.

### Product and customer

- Which user problem and measurable outcome does this behaviour address?
- Who is excluded, disadvantaged, confused, or exposed to a dead end?
- What happens on cancellation, interruption, repeated action, stale context, or partial completion?
- Does the fallback preserve user intent, consent, expectations, and prior work?
- Are accessibility, localisation, channel, device, and support needs material?
- What signal distinguishes adoption from genuine user or business value?

### Technology and data

- Which business object and state are authoritative before, during, and after the change?
- Can retries, concurrency, duplicate delivery, stale reads, or partial failure produce an invalid outcome?
- Which API, event, model, data contract, or legacy consumer can break?
- How are compatibility, migration, rollback, and in-flight work handled?
- Which data is collected, derived, shared, retained, or deleted, and how is quality verified?
- For automated or AI decisions, what are the error modes, evaluation set, guardrails, explainability, and human override?

### Operations and stakeholders

- Which signal detects failure before users or partners report it?
- Can the accountable team identify the case, understand state, and recover safely?
- Who owns alerts, rollback, manual correction, communication, and post-release measurement?
- Does rollback revert only code, or also configuration, data, workflow, content, and external behaviour?
- Which team must change a process, contract, report, staffing model, training, or support script?
- Which dependency has not committed scope, capacity, or timing?

### Risk, security and compliance

- What new misuse, abuse, manipulation, or unintended incentive becomes possible?
- Does the feature change authentication, authorisation, privileged access, or separation of duties?
- Does it trigger legal, regulatory, contractual, safety, accessibility, disclosure, consent, or retention review?
- What sensitive data or protected outcome is newly created, exposed, transferred, inferred, or logged?
- Can an investigator reconstruct who or what made the decision, when, and from which inputs?
- Which formal approval is required, by whom, and before which milestone?

## Domain-specific control hypotheses

Apply only relevant hypotheses. These are prompts to verify, not claims about undocumented incidents.

### Payments and financial services

- Preserve one canonical financial intent across retries, redirects, callbacks, and client interruptions.
- Treat timeout as an unknown outcome until authoritative status is obtained.
- Confirm idempotency, authentication, eligibility, amount/currency, fees, reversal/refund, settlement, reconciliation, and audit behaviour.
- Do not execute or repeat an irreversible financial action without the required integrity control.

### Marketplace and fulfilment

- Define when inventory, capacity, price, ownership, and responsibility become binding.
- Test cancellation, partial fulfilment, substitution, no-show, dispute, and partner-offline states.
- Prevent incentives or ranking changes from degrading supply quality or fairness.

### Data and AI

- Separate data availability from fitness for the decision.
- Define quality thresholds, evaluation cohorts, bias checks, drift signals, explainability, override, and rollback.
- Prevent generated or predicted outputs from becoming authoritative without an explicit control boundary.

### Growth, communication and monetisation

- Verify consent, frequency, targeting, attribution, pricing disclosure, incentive abuse, and unsubscribe or reversal paths.
- Measure durable value and guardrail harm, not only clicks, conversion, or short-term revenue.

### Internal tools and automation

- Apply least privilege, separation of duties, confirmation for destructive actions, audit history, preview, and recovery.
- Test bulk operations, stale queues, partial completion, duplicate execution, and hand-off between people and automation.

### Identity, security and privacy

- Define the principal, resource, permission, revocation path, session lifetime, and audit event.
- Test account recovery, device change, role change, impersonation, enumeration, and privilege escalation.

Search documented incidents, experiments, retrospectives, or post-mortems before presenting a hypothesis as a historical lesson.

## Integration contracts

For each affected API, event, callback, file, model, configuration, or manual interface, confirm:

| Contract concern | Questions |
|---|---|
| Identity | What identifies the user, intent, request, object, attempt, decision, and external party? |
| Semantics | Which field, state, rule, or output meaning changes? Who owns the canonical interpretation? |
| Compatibility | Is the change additive, versioned, optional, and safe for existing consumers? |
| Delivery | At-most-once, at-least-once, or effectively-once? What is the deduplication rule where required? |
| Ordering | Can inputs arrive late or out of order? How is causality determined? |
| Time | Timeout, expiry, freshness, clock, cut-off, scheduling, and replay window? |
| Data | Type, unit, precision, nullability, lineage, retention, deletion, and sensitive-data handling? |
| Errors | Retryable vs terminal errors, partial or unknown outcomes, and error ownership? |
| Security | Authentication, authorisation, signing, replay protection, secret rotation, and audit? |
| Operations | Observability, repair, backfill, replay, rollback, reconciliation where applicable, and owner? |

## Completion checks

Before reporting, verify:

- viability and downstream risk were assessed independently;
- classification reflects the actual feature rather than an assumed organisational domain;
- every P1 and the viability verdict are Confirmed or refuted;
- every question that could change feasibility, scope, timing, cost of inaction, the verdict, or a P1 was resolved before report generation;
- a dated `Build now` rationale has confirmed delivery capacity or explicitly does not depend on meeting that date;
- the risk list describes concrete flows, not categories;
- scope includes explicit non-scope or a stated evidence gap;
- historical claims have traceable sources;
- “no result” is not presented as proof of absence;
- owners and pre-commit conditions are explicit; and
- the recommendation includes a fallback or defer trigger.
