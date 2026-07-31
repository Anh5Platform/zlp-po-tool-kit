# Portable AI Context Template

Use this template when drafting portable AI memory. Omit empty sections and keep the final version concise.

## Portable Markdown

```markdown
# Portable AI Working Context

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
- Could this fit into a smaller memory field if needed?
