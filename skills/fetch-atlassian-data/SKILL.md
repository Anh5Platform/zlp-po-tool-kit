---
name: fetch-atlassian-data
description: Unified Jira and Confluence skill for velocity analysis, technical ticket writing, and synthesising Confluence technical documentation into guidance, architectural patterns, and system overviews.
---

# Jira Master

This unified skill combines advanced velocity analysis with technical ticket writing expertise for Payment Core.

## Core Capabilities

### 1. Weekly Activity Report
Generate an automated summary of all your Jira activities from the past week—tickets created, modified, or assigned to you.
- **Output**: Markdown table with ticket links, status, priority, domain, and descriptions.
- **Includes**: Summary statistics (count by status/priority) and automated key themes analysis.
- **Perfect for**: Weekly team syncs every Monday or asynchronous team updates.
- **Command**: `go run scripts/tooling/jira/jira.go search "assignee = currentUser() AND updated >= -7d ORDER BY updated DESC" --limit 100`
- **Output Location**: Direct to stdout—copy/paste into your weekly report doc or Confluence.

### 2. Velocity Management & Analysis
Maintain team momentum by identifying bottlenecks and providing actionable feedback.
- **Cross-Reference Jira**: Fetches real-time status and assignees for "Stuck" tasks.
- **Generate Commentary**: Provides suggested Jira comments to unblock progress.
- **Sprint Analysis**: When performing any "sprint analysis" or querying a sprint, always use the prefix **"PCDPC"** (e.g., "PCDPC - Sprint 26.06.A"). Automatically prepend this prefix if it is missing from the user's request.
- **Command**: `go run scripts/tooling/jira/jira.go search "sprint = 'PCDPC - Sprint 26.06.A'" --limit 20`

### 3. Technical Ticket Writing (Payment Core)
Draft grooming-ready Jira tickets that bridge product vision and technical complexity.
- **Domain Focus**: Fund Movement Core (Order creation, acquiring domain) and Payment Engine (orchestration, transitions, ledger, Zalopay Accounting System).
- **Standards**: Australian English (summarise, prioritise).
- **Template-Driven**: Follows a strict structure for Context, Requirements, and Acceptance Criteria.

---

## Workflow: Writing Jira Tickets

### 1) Context Gathering
Identify business objectives, user pain points, and affected flows (Pay, Refund, Settle, etc.).

### 2) Technical Integration
Incorporate technical constraints (AEv2, ZAS, idempotency) and Confluence-based requirements (Flow IDs, Accounting Codes).

### 3) Structured Output
Use Jira wiki style (`h2.`, `h3.`) with the following mandatory sections:
- **Context**: The "Why".
- **Requirements**: Product overview, impacted services, key logic changes, technical constraints, and data/config needs.
- **Acceptance Criteria**: Functional, Technical (observability/integrity), Deployment (rollout strategy), and Documentation.

---

## Best Practices for Velocity
- **Highlight Blockers**: Probe technical blockers for "In Dev" tasks stuck for > 3 days.
- **Clarify Priorities**: Validate the necessity of "New" tasks already in the sprint.
- **Celebrate Progress**: Acknowledge when stuck tasks move to "Resolved" or "Done".

---

# Confluence

This skill acts as a Technical Advisor by synthesising architectural and technical information from Confluence to provide guidance, best practices, and system overviews.

## Workflow

1. **Identify Domain**: Determine the technical area the user is inquiring about (e.g., Payment Core, AEv2, AML policies).
2. **Search Confluence**: Use the Confluence tooling to find relevant technical documentation.
   - `go run scripts/tooling/confluence/confluence.go search "topic name"`
   - **Priority Spaces**: "Zalopay Technology Management", "Payment Engine".
   - **High-Signal Keywords**: `FMC/PE`, `Enterprise Architecture`, `Idempotency`, `AEv2`.
3. **Fetch Details**: Retrieve the full content of the most relevant pages.
   - `go run scripts/tooling/confluence/confluence.go fetch <page_id>`
4. **Advise**: Synthesise the information to provide a clear technical recommendation or overview.
   - Highlight architectural patterns found in the docs.
   - Point out dependencies or risks.
   - Align advice with existing Zalopay engineering standards.

## Rules of Engagement

- **Technical Precision**: Always use the specific terminology found in the documents (e.g., "UPM", "MPM", "AEv2").
- **Contextual Awareness**: Consider how new proposals fit into the existing architecture described in Confluence.
- **Citation**: Always mention the title of the Confluence page used as a reference.

## Tooling

Run all commands from this skill directory. The Go source loads the nearest `.env` and performs only Jira/Confluence GET requests. See [SETUP.md](../../SETUP.md) for Go installation and the required local variables.

```bash
go run scripts/tooling/jira/jira.go get PCDPC-1234
go run scripts/tooling/jira/jira.go search "project = PCDPC AND status != Done" --limit 20
go run scripts/tooling/confluence/confluence.go search "Payment Engine" --limit 10
go run scripts/tooling/confluence/confluence.go fetch 12345678
```
