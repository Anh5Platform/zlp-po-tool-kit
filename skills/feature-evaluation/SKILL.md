---
name: feature-evaluation
description: Review a proposed product feature in any domain before prioritisation or any scope, timeline, or delivery commitment. Use to assess independently whether a feature is worth building now and whether its downstream customer, technology, data, operations, stakeholder, security, compliance, and domain-specific risks are understood. Supports a concise chat review, stress-test hand-off, MD/PDF/DOCX export, and Confluence publication.
license: MIT
---

# Evaluate a Product Feature

Help the Product Owner answer two independent questions:

1. Is the feature worth building, and is now the right time?
2. Have the material downstream impacts been considered before commitment?

Do not collapse these questions into one score. A low-risk feature may still be the wrong investment; a valuable feature may require high-risk controls. Recommend conditions and next actions, but leave prioritisation, go/no-go, technical design, formal approval, and production changes with the accountable humans.

## Required references

Always read [evaluation-framework.md](references/evaluation-framework.md).

Read [source-and-connectors.md](references/source-and-connectors.md) when the input contains a link, document, screenshot, attachment, feature name without a ticket, or multiple sources.

Read [export-output.md](references/export-output.md) only for MD, PDF, or DOCX export.

Read [confluence-output-template.md](references/confluence-output-template.md) only for Confluence creation or publication.

Read [stress-test.md](references/stress-test.md) when the user asks to grill, challenge, pressure-test, or stress-test a feature or a completed verdict.

## Workflow

### 1. Understand the feature

If the input is a Jira URL, Confluence URL, or feature name without a ticket, search Jira and Confluence before asking for context. Ask only when the search yields no relevant result or access fails.

Extract:

- pain and desired outcome;
- users and affected journey;
- proposed behaviour;
- scope and non-scope;
- decision the PO must make; and
- deadline or commitment under consideration.

Separate retrieved facts, user statements, assumptions, hypotheses, and unknowns. Do not infer inaccessible content.

### 2. Classify and map impact

Use the domain table in the evaluation framework. Map:

- user, business, and operational flows;
- products, services, APIs, events, state transitions, business rules, models, and data contracts potentially affected; and
- stakeholders and teams that may need to decide, approve, build, operate, support, measure, govern, or reconcile outcomes.

Select questions from the mapped domains. Never output the complete framework as a generic checklist.

### 3. Gather evidence and historical lessons

Follow the source rules. When Jira or Confluence is available, search for relevant similar features, incidents, and post-mortems using:

- feature type;
- affected flow or service; and
- material risk keywords.

Use only cases with a clear causal or control-boundary similarity and a traceable source. Explain the lesson and why it transfers. Always check the Domain-Specific Control Hypotheses and Integration Contracts sections of the framework.

State one of these precisely:

- relevant case found;
- search completed and no relevant documented case found;
- search incomplete or unavailable.

Never turn “not found” into “never happened”.

### 4. Resolve material gaps

A blocking question is one whose answer could:

- create, remove, or materially change a P1 finding; or
- confirm or refute the viability verdict.

Treat an unanswered feasibility or delivery-capacity question as blocking when a dated window is part of a `Build now` rationale. Treat an unanswered scope, value, timing, or cost-of-inaction question as blocking whenever either answer could switch the verdict among `Build now`, `Defer`, `Descope`, or `Don't build`.

Apply this stopping rule:

- **1–3 blocking questions:** ask them and pause.
- **More than 3 blocking questions:** do not produce a report. Output exactly:

```text
Not assessable — [unconfirmed P1s or viability assumptions]. Chạy /grill [feature] để làm rõ từng quyết định, sau đó chạy lại $feature-evaluation.
```

- **No blocking questions:** continue.

Treat each user answer or correction as a new source `[Sx]`. Acknowledge what changed and revise only affected findings.

Do not deliver a report with any P1 finding or viability verdict labelled **Inference** or **Unknown**. Lower-severity unknowns may remain only when they are explicit and do not invalidate the recommendation.

### 5. Assess viability

Assess independently:

- **Feasibility:** hard blockers, system readiness, delivery complexity (`XS / S / M / L / XL`) and confidence.
- **Scope:** proportionality to the problem, smallest useful version, and scope-creep risk.
- **Timing:** dependencies, competing workstreams, opportunity window, and displaced work.
- **Cost of inaction:** trajectory, customer or operational harm, workaround, and reversibility of delay.

Choose one verdict:

- `Build now` — clear value, feasible, and timely.
- `Defer` — potentially valuable, but state the evidence, dependency, or date that triggers review.
- `Descope` — build a smaller version and name what to cut.
- `Don't build` — cost outweighs benefit or a better alternative exists.

Do not fabricate ROI. If value or timing cannot be confirmed, stop under Step 4 rather than force a verdict.

### 6. Assess downstream risk

Review only relevant items across:

- Product & Customer;
- Technology & Data;
- Operations & Stakeholders;
- Risk, Security & Compliance; and
- any applicable domain module in the framework.

Tailor each risk to a concrete flow, boundary, or failure mode. Score it using the framework. Keep internal P3 findings for completeness but include only P1 and P2 in Quick mode.

### 7. Produce the requested output

Default to Quick mode in Vietnamese unless the user writes in Australian English or asks for English.

```markdown
## [Feature Name]
**Viability:** [verdict] — [one-sentence rationale]
**Risk:** [level] | P1: N | P2: N

### Hiểu feature
- [Confirmed / Inference / Unknown] ...

### Đánh giá tính khả thi
[Verdict, then Feasibility / Scope / Timing / Cost of inaction]

### Rủi ro chính
[Group by affected flow. Include P1 and P2 only. For each: evidence state + flow context → risk.]

### Câu hỏi trước khi commit
| # | Câu hỏi | Owner | Urgency |
|---|---|---|---|
[Maximum five non-blocking questions; blocking questions must already be resolved.]

### Recommendation
[Condition to proceed + parallel actions + fallback.]
```

Assign `[S1]`, `[S2]`, and so on to every retrieved or user-provided source. Label every material finding `Confirmed`, `Inference`, or `Unknown`, and cite its source IDs. Include a compact source list.

Before delivery, scan every item under “Câu hỏi trước khi commit”. If either possible answer could change the verdict or a P1, move that item to Step 4, ask it, and pause. Do not hide a blocking question inside a conditional recommendation.

For file export, follow `export-output.md`. For Confluence, follow `confluence-output-template.md`. Do not save or publish unless the user explicitly requests that mode.

### 8. Offer the next action

After Quick mode, always end with:

```text
Bạn muốn làm gì tiếp?

- Stress test — kiểm tra sâu verdict và assumptions (`/grill [feature]`)
- MD + PDF + DOCX — lưu vào ~/Documents/report/
- Confluence — tạo page mới trong target space
- Không cần — kết thúc
```

Wait for the response.

If the user chooses **Stress test** or starts a prompt with `/grill`, follow `stress-test.md` using the feature framing, verdict, evidence states, unresolved assumptions, risk map, and source references. Treat `/grill` as a mode alias inside this skill, not as a separate skill dependency.

Do not run evaluation and stress testing as if they were the same assessment.

## Evidence and safety boundaries

- Never cite a source that was not retrieved or supplied.
- Never invent incidents, system behaviour, metrics, policies, approvals, or stakeholder agreement.
- Keep customer, product, roadmap, employee, partner, and operational data contextual to the task.
- Do not request or expose credentials, tokens, customer data, or confidential documents.
- Use read-only retrieval during evaluation. Publication is a separate explicit user action.
