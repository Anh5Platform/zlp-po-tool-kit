# ZaloPay PO Toolkit

Practical AI skills for ZaloPay Product Owners and product teams. The toolkit helps turn ambiguous work into evidence-backed product decisions, clear delivery artefacts, and safer operational hand-offs—while keeping accountable decisions with people.

It is built for recurring PO work: discovery, prioritisation, requirements, analytics, stakeholder alignment, design hand-off, and operational readiness.

## Start here

### How to set up your Local AI agent

> Clone [github.com/anhnguyen765/zlp-po-tool-kit](https://github.com/anhnguyen765/zlp-po-tool-kit) and set working directory of this project and its future chat into ~/[new folder name] and install the included skills after cloning the repo done.

### Onboarding

Use onboarding to create a safe, portable working context for your AI assistant:

> Use `$onboard-personal-memory` to help me set up ongoing AI support for my Product Owner work. I work on [product area] and need help with [recurring responsibilities]. Communicate in [preferred language and style], challenge assumptions, and state uncertainty clearly.

Bring a real decision or task next. The skills are designed to surface evidence gaps, trade-offs, risks, and practical next actions—not merely generate polished drafts.

## Skills

| Skill | Purpose |
|---|---|
| [`onboard-personal-memory`](skills/onboard-personal-memory/SKILL.md) | Set up safe, portable AI working context and optional local integration readiness. |
| [`feature-evaluation`](skills/feature-evaluation/SKILL.md) | Assess a feature’s viability, risks, bugs, and batch priority signals before commitment. |
| [`memo`](skills/memo/SKILL.md) | Prepare evidence-based proposals and decision memos for leadership. |
| [`po-prototype-pipeline`](skills/po-prototype-pipeline/SKILL.md) | Turn a feature idea into a designer-ready interactive prototype package. |
| [`zlp-uiux-workflow`](skills/zlp-uiux-workflow/SKILL.md) | Turn an idea or Stitch ZIP into Design System options and an approved Figma prototype through a local Fast Mode bridge. |
| [`ops-doc-builder`](skills/ops-doc-builder/SKILL.md) | Create, update, or verify operator-ready SOPs, runbooks, and launch communications. |
| [`fetch-atlassian-data`](skills/fetch-atlassian-data/SKILL.md) | Analyse Jira velocity and tickets, then synthesise Confluence technical documentation using bundled Go tooling. |
| [`connect-tableau-data`](skills/connect-tableau-data/SKILL.md) | Set up and use a local, read-only Tableau MCP connection. |
| [`zalopay-data-analytics`](skills/zalopay-data-analytics/SKILL.md) | Orchestrate governed product-data analysis from question to validated decision support. |
| [`data-processing-helper`](skills/data-processing-helper/SKILL.md) | Define metrics, reasoning, formulas, and validation plans for analysis. |
| [`datahub-explorer`](skills/datahub-explorer/SKILL.md) | Find governed sources and prepare approval-bound query previews. |
| [`build-datahub-catalog`](skills/build-datahub-catalog/SKILL.md) | Build and maintain governed DataHub metadata for reliable source discovery. |
| [`contribute-po-toolkit-skill`](skills/contribute-po-toolkit-skill/SKILL.md) | Validate, normalise, and safely contribute a skill to this repository. |
| [`enforce-repository-governance`](skills/enforce-repository-governance/SKILL.md) | Audit or establish protected-branch and pull-request contribution controls. |

## Setup and integrations

Tell your AI Agent to run the credential setup to access Jira, Confluence, or other toolings.

> Set up my credentials for Jira and Confluence

- For local Jira and Confluence read access, follow [SETUP.md](SETUP.md).
- For Tableau MCP, follow [TABLEAU_MCP_SETUP.md](TABLEAU_MCP_SETUP.md).
- For optional Jira, Confluence, Tableau, Jupyter, or PME readiness, start with the [onboarding integration guide](skills/onboard-personal-memory/references/integration-setup.md).
- To maintain reusable personal context without mixing it with task details, use the [context and memory guide](docs/USER-CONTEXT-AND-MEMORY.md).

Keep credentials in approved local secret storage or Git-ignored configuration. Never paste keys, tokens, customer data, or private links into AI chat or Git.

## How the toolkit works

Each skill follows the portable [Agent Skills standard](https://agentskills.io/specification): its core workflow lives in `SKILL.md`, with optional references, scripts, assets, and agent-specific adapters. Read the [portable skill standard](docs/PORTABLE-SKILL-STANDARD.md) for the repository convention.

The toolkit favours a small, validated catalogue over generic prompts. Read the [project charter](docs/PROJECT-CHARTER.md) for principles and intended outcomes, and [CONTRIBUTING.md](CONTRIBUTING.md) before proposing a change.

## Acknowledgements

Thank you to **nguyentt7, anhdq5, anhnhm3, tintk**, and the wider ZaloPay PO Toolkit contributor community for the effort, feedback, and stewardship that make this project useful for ZaloPay POs.

## Licence

This project is licensed under the terms in [LICENSE](LICENSE).
