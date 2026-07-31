# Reusable User Context and Memory

Use two small private files to help an AI support ZaloPay PO work consistently without retaining stale project details.

| File | Purpose | Keep it |
|---|---|---|
| `MEMORY.md` | Stable preferences and recurring ways of working | Short, reviewed, and private |
| `CONTEXT.md` | Details for the current decision, initiative, or task | Fresh for each task; archive or discard afterwards |

Do not commit either personal file to this repository. Keep them in your approved private workspace or supported AI memory settings.

## 1. Create `MEMORY.md`

Copy this template and retain only information that will change how an AI helps you across many future tasks.

```markdown
# My AI Working Memory

## Profile maintenance
- Last confirmed: YYYY-MM-DD
- Refresh when: my role, product area, tools, or working style changes

## Role and recurring work
- Role and product area:
- Recurring responsibilities:
- Outcomes I optimise for:

## How to work with me
- Language and tone:
- Detail level and preferred format:
- When to challenge assumptions:
- When to ask before acting:

## Decision quality
- Evidence standard:
- Trade-offs or risks to surface:
- How to handle uncertainty:

## Boundaries
- Do not store or repeat:
- Ask first before:
```

Good memory is concise, behaviour-changing, and likely to remain valid for at least a quarter. Do not include tickets, roadmap details, metrics, customer data, credentials, private links, or stakeholder lists.

## 2. Create `CONTEXT.md` for each task

Give this card to the AI with the task. Replace it for the next decision rather than adding it to memory.

```markdown
# Current Task Context

## Decision and outcome
- Decision needed:
- Desired outcome:
- Deadline or decision window:

## Scope
- Users or teams affected:
- In scope:
- Out of scope:

## Evidence available
- Sources or artefacts:
- Known facts:
- Assumptions and unknowns:

## Constraints and request
- Risks, dependencies, or approvals:
- What I need from the AI:
```

## 3. Reuse safely

1. Run `$onboard-personal-memory` to create or refresh `MEMORY.md`.
2. Share only the relevant memory sections with a new task, followed by its `CONTEXT.md`.
3. Correct the AI when a preference changes; update the memory only after you confirm it.
4. Review memory at least quarterly and remove stale or overly specific items.

Never paste API keys, tokens, passwords, customer data, or confidential documents into either file or an AI chat. Keep credentials in approved local secret storage instead.
