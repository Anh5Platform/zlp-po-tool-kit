# Roadmap

## Recommended approach

Run a four-week internal validation cycle before committing to a public launch. This trades a small delay for evidence that the toolkit solves real jobs rather than collecting attractive prompts. Publish the repository structure and charter early if desired, but label unvalidated skills as experimental.

## Four-week plan

| Week | Outcome | PIC responsibilities | Exit criteria |
| --- | --- | --- | --- |
| 1 — Define | One priority workflow and baseline are agreed. | Recruit 4–6 pilot users, collect 2–3 representative cases, define a baseline and evaluation rubric. | Pilot brief and first skill specification approved. |
| 2 — Build | First two skills are testable. | Draft workflows, add examples and guardrails, facilitate usability tests, log failures. | Each skill tested on at least two cases. |
| 3 — Validate | Evidence determines what to keep or change. | Compare time and quality with baseline, interview pilot users, revise or stop weak skills. | Decision recorded for each of the first two skills. |
| 4 — Package | MVP is ready for internal reuse and an open-source decision. | Complete the second pair, write contribution guidance, publish changelog and evaluation summaries. | Four skills have a documented status and release decision. |

## Skill backlog

| Priority | Skill | User decision/job | Why now | Definition of done |
| --- | --- | --- | --- | --- |
| P0 | `frame-product-problem` | Decide whether a request is a problem worth investigating. | Prevents solution-first work at the earliest point. | Produces problem, user, outcome, evidence, assumptions, alternatives, risks, and next validation step. |
| P0 | `challenge-product-requirement` | Decide whether a requirement is ready to enter delivery. | Directly reduces ambiguity and rework with engineers/designers. | Identifies ambiguity, missing evidence, non-functional needs, edge cases, dependencies, and measurable outcome. |
| P1 | `plan-product-discovery` | Decide how to reduce the highest-risk assumption. | Connects discovery activity to a decision rather than research theatre. | Includes decision, hypotheses, method, sample, script, analysis plan, bias risks, and stop criteria. |
| P1 | `define-delivery-slice` | Decide the smallest testable and valuable increment. | Turns validated intent into practical delivery scope. | Includes user value, scope boundaries, acceptance criteria, negative paths, dependencies, telemetry, and rollout questions. |
| P2 | `synthesise-product-evidence` | Decide what the available research supports. | Valuable, but dependent on good source inputs and evaluation. | Separates evidence from interpretation and proposes confidence-weighted conclusions. |
| P2 | `prioritise-product-options` | Decide what to do next across competing options. | Needs agreed strategic context, so defer until pilots establish input quality. | Makes criteria, scoring limits, sensitivity analysis, and recommendation explicit. |

## Standard skill contract

Each new skill must contain:

1. A precise user job and decision it supports.
2. Required inputs and what to do when they are missing.
3. A step-by-step workflow with explicit reasoning checkpoints.
4. An output structure that labels facts, assumptions, hypotheses, and recommendations.
5. Critical-thinking checks: alternatives, disconfirming evidence, risks, edge cases, and unanswered questions.
6. A safe-use and confidentiality note where applicable.
7. At least two realistic examples or evaluation cases before graduation from experimental status.

## Evaluation rubric

Score each pilot run from 1 (weak) to 5 (strong):

- Decision clarity: is the decision explicit and appropriately scoped?
- Evidence discipline: are facts and assumptions correctly separated?
- Challenge quality: does the output reveal important gaps or alternatives?
- Practical usability: can a team use it with light editing?
- Efficiency: does it reduce meaningful preparation or rework time?

Do not promote a skill that scores below 3 on evidence discipline or challenge quality, even if users consider it fast.

## Decision log template

Use this record for each weekly review:

```markdown
## [Date] — [Decision]

**Context:**
**Evidence reviewed:**
**Decision:**
**Why:**
**Risks / assumptions:**
**Owner and next action:**
**Review date:**
```

