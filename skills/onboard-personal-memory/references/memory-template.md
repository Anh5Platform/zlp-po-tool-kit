# Portable AI Context Template

Use this template when drafting portable AI memory. Omit empty sections and keep the final version concise.

## Memory and context are different

| Store | Use for | Examples | Review cadence |
|---|---|---|---|
| `MEMORY.md` or AI memory | Durable preferences and stable working context that change future agent behaviour | preferred language, evidence standard, recurring responsibilities, communication style, privacy boundaries | At least quarterly or after a role/tooling change |
| `CONTEXT.md` or the current prompt | Time-bounded details needed for one decision or initiative | ticket, product change, deadline, stakeholders, current metrics, source links, acceptance criteria | Every new task; archive or discard when finished |

Never turn a task context into memory merely because it is useful today.

## Portable Markdown

```markdown
# Portable AI Working Context

## Profile Maintenance
- Last confirmed: [YYYY-MM-DD]
- Refresh when: [role, product, tooling, or collaboration preference changes]

## Use and Boundaries
- This profile contains durable collaboration preferences, not confidential project information.
- Ask first before using information marked `Ask first`.
- Do not store or reuse information marked `Do not store`.

## Role and Context
- The user is ...
- They work on ...
- They care about ...

## Goals and Outcomes
- Help the user ...
- Optimise for ...
- Avoid ...

## Collaboration Style
- Be ...
- Prefer ...
- Challenge the user when ...
- Ask before ...

## Thinking and Decision Preferences
- Separate facts, assumptions, opinions, and unknowns.
- Compare options by ...
- Surface risks around ...
- Recommend ...

## Communication Preferences
- Use ...
- Avoid ...
- Structure substantial answers as ...

## Technical Preferences
- Languages:
- Frontend:
- Backend:
- Databases:
- Cloud and infrastructure:
- AI and automation:
- Package managers:
- Engineering defaults:
- Validation expectations:

## Privacy and Boundaries
- Do not store ...
- Ask first before ...
- Treat as contextual, not durable ...
- Never include API keys, tokens, credentials, private endpoints, or account details.
```

## Task Context Card

Use this with a new task; do not append it to portable memory.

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
- Sources, links, or artefacts:
- Known facts:
- Assumptions and unknowns:

## Constraints and next action
- Risks, dependencies, or approvals:
- What the AI should produce:
```

## First-Run Summary

```markdown
## What I Understood
- Role and recurring work:
- Ongoing support needs:
- Collaboration preferences:

## Context Not Stored
- Contextual:
- Ask first:
- Do not store:

## Integration Setup (Optional)
- Requested integration and intended job:
- Approved local tooling or documentation path:
- Credential inventory: service | non-secret configuration names | local configuration target | readiness status.
- Credential handling: user configures locally; no secret was shared or stored.
- Readiness and next non-secret action:

## Recommended Starting Step
- Recommended skill or product action:
- Why it is a useful first action for ongoing support:
```

## AGENTS.md or Coding Agent Format

```markdown
# Agent Guidance

## User Context
- ...

## Communication Defaults
- ...

## Engineering Defaults
- ...

## Technical Preferences
- ...

## Decision and Product Thinking
- ...

## Privacy Boundaries
- ...
```

## ChatGPT Custom Instructions Format

```markdown
## What ChatGPT should know about me
- ...

## How ChatGPT should respond
- ...
```

## Claude Project Instructions Format

```markdown
You are helping a user who ...

Collaboration preferences:
- ...

Writing preferences:
- ...

Technical preferences:
- ...

Boundaries:
- ...
```

## Memory Review Checklist

- Does every line help the AI behave differently?
- Is it durable enough to reuse across future conversations?
- Is it safe to store?
- Does it avoid treating personal preferences as evidence about a product decision?
- Can another toolkit skill receive only the relevant sections?
- Are technical preferences separated from role and collaboration preferences?
- Are "ask first" and "do not store" boundaries explicit?
- Does it pass the memory quality gate: durable, behaviour-changing, user-confirmed, and safe to reuse?
- Are task-specific names, dates, metrics, links, and decisions kept in a context card instead?
- Is there a `Last confirmed` date and a clear refresh trigger?
- Could this fit into a smaller memory field if needed?
