# Project Charter — ZLP PO Tool Kit

## Decision summary

Build an internal-first, open-source toolkit of AI skills that helps Product Owners and Product Managers make better product decisions with less manual effort. Start with four high-frequency workflows across discovery and delivery, test them with real work, and publish only workflows that reliably improve both speed and decision quality.

## Problem

POs and PMs repeatedly create problem statements, research plans, requirements, backlog items, and delivery artefacts. The work is often inconsistent and time-consuming. Existing AI assistance optimises for producing text; it can conceal uncertainty, accept solution-led framing, and weaken critical thinking.

The underlying need is not a library of templates. It is a repeatable way to move from request to evidence-backed decision and delivery-ready work while revealing what still needs human judgement.

## Target users

Primary users are practising POs and PMs working with cross-functional product teams. The first adopters should be the sponsoring PO team, because they can test skills against live work and provide high-quality feedback.

Secondary users may include product analysts, delivery leads, and emerging PMs. They are not the design target for the MVP.

## Product principles

1. **Decision before document.** Every skill starts from a decision, question, or job to be done—not an artefact format.
2. **Challenge by default.** Each skill must surface assumptions, alternatives, evidence gaps, risks, and invalid conclusions.
3. **Human owns the judgement.** A skill advises and structures; it never presents an unverified claim as fact or makes irreversible product decisions.
4. **Evidence is traceable.** Outputs distinguish facts, assumptions, hypotheses, and recommendations.
5. **Useful in real team flow.** Outputs should fit the tools and language used in product delivery, without requiring a new platform.
6. **Small and composable.** Prefer a focused workflow that users can combine over an all-in-one product copilot.
7. **Open-source quality.** Document inputs, outputs, constraints, examples, and evaluation criteria so contributors can improve skills safely.

## MVP outcome

Within the first validation cycle, pilot four skills on real PO/PM work and demonstrate that they:

- reduce preparation or rework time for the selected workflow;
- expose material gaps that would otherwise be missed; and
- produce an output that a practitioner would reuse with only light editing.

The MVP is not successful because four skills exist in GitHub. It is successful if a small group of users voluntarily reuses them and can point to better decisions or less rework.

## In scope for MVP

- A consistent skill format and contribution standard.
- Four workflows: problem framing, discovery planning, requirement challenge, and delivery slicing.
- A small pilot with the PO team, using real but safe-to-share examples.
- Lightweight evaluation: before/after time, quality review, reuse intent, and observed gaps found.

## Out of scope for MVP

- A web application, marketplace, or proprietary orchestration platform.
- Full product lifecycle coverage.
- Automated integration with Jira, Confluence, Slack, or customer-data systems.
- Claims that the toolkit replaces product discovery, stakeholder alignment, or product accountability.

## Success measures

| Dimension | MVP signal | Suggested target |
| --- | --- | --- |
| Adoption | Pilot users run a skill again on another real task. | At least 60% of pilot users reuse one skill. |
| Efficiency | Comparable task time, excluding review time. | At least 25% less preparation time. |
| Quality | Reviewer finds material assumptions, gaps, or risks surfaced by the skill. | At least one material finding in 70% of pilot runs. |
| Usability | Output is usable with light editing. | Median user rating of 4/5 or better. |
| Trust | Users can identify why each recommendation was made. | No unresolved traceability issues in pilot review. |

Targets are starting hypotheses. Baseline the first two pilot runs before treating them as commitments.

## Key risks and controls

| Risk | Why it matters | Control |
| --- | --- | --- |
| Catalogue-first development | Many weak skills create maintenance cost without value. | Validate one workflow at a time; require pilot evidence before expansion. |
| Generic output | Users receive plausible but shallow documents. | Require challenge questions, evidence labels, and failure states in every skill. |
| Sensitive product information | Real examples may contain confidential data. | Use sanitised examples; state data-handling limits in each skill. |
| Inconsistent contributor quality | Open contributions can dilute usefulness. | Review against the contribution checklist and a standard evaluation case. |
| Tool-specific lock-in | Skills become unusable outside one assistant. | Write portable Markdown first; add platform metadata only where helpful. |

## Decisions needed from the project sponsor

1. Confirm the initial pilot group and the amount of real work they can contribute.
2. Choose whether the public repository launches after the internal pilot or in parallel under an experimental label.
3. Set the first validation cycle length. Four weeks is the recommended default.
4. Nominate one reviewer each from product and engineering/design for delivery-oriented skills.

## PIC operating cadence

- Weekly: review pilot usage, issues, evidence, and next skill decision.
- Per skill: define the job, draft workflow, test on two cases, revise, and decide to publish, iterate, or stop.
- Fortnightly: share a short decision log with sponsors—what was learned, what changed, and what is blocked.

