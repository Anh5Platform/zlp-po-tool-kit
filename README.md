# ZLP PO Tool Kit

An open-source collection of practical AI skills for Product Owners and Product Managers. It supports discovery and delivery work while deliberately improving judgement—not just producing artefacts faster.

Skills follow the open [Agent Skills standard](https://agentskills.io/specification): each skill has one portable `SKILL.md` workflow that can be shared across compatible AI agents. Optional folders contain resources or platform-specific UI metadata; they never replace or fork the core workflow. See the [portable skill standard](docs/PORTABLE-SKILL-STANDARD.md).

## Get started

You do not need to understand the toolkit, files, or integrations before you begin. Copy this prompt into an AI assistant that has this toolkit available:

> Use $onboard-personal-memory to help me set up an ongoing AI assistant for my Product Owner or Product Manager work. I am a [your role] working on [your product area]. I want continuing help with [my recurring responsibilities and outcomes]. Communicate in [your preferred language and style], challenge my assumptions, and clearly state uncertainty. Ask me only the most useful questions first.

Then:

1. Answer the assistant's short questions about your role, goal, and working style.
2. Review the short profile it creates and correct anything that is wrong.
3. Bring it a real piece of work. For example: “Help me prepare this proposal for the leadership meeting.”

For a repository-wide local Jira and Confluence configuration, follow [SETUP.md](SETUP.md). Keep `.env` local and never paste its contents into an AI chat.

If you later want help with Jira or Confluence, use this prompt. Do not paste passwords, API keys, or private links into chat:

> I want help using Jira or Confluence for [the task I want to do]. Please create a safe setup plan. Do not ask me to share any password, API key, token, private link, or customer information in this chat. Ask before changing anything or connecting to an external service.

Connecting an external service is optional. You can use every core skill without it.

### ZaloPay Data Analytics plugin

The installable plugin is under
[`plugins/zalopay-data-analytics`](plugins/zalopay-data-analytics). Its public
skill chain is:

`zalopay-data-analytics → data-processing-helper + datahub-explorer → build-datahub-catalog`

The plugin bundles Jupyter MCP and an internal PME secret bridge. During plugin
setup, configure only `JUPYTERHUB_TOKEN` and `PME_TOKEN` in the protected
environment used by Codex; never paste either value into chat. The JupyterHub
host is fixed to `http://10.60.37.95:8000`, and the launcher resolves the user
identity and starts the user's server automatically.

If the host is unreachable, request access using the
[ZaloPay Jupyter access guide](https://confluence.zalopay.vn/pages/viewpage.action?spaceKey=DataServices&title=User+access+Jupyter).

To install from this repository:

```bash
codex plugin marketplace add anhnguyen765/zlp-po-tool-kit \
  --ref contribute/analyze-product-data
codex plugin add zalopay-data-analytics@zlp-po-tool-kit
```

Start a new Codex session after installation so the four bundled skills and
two MCP servers are loaded. After this branch is merged, omit `--ref` to use
the repository's default branch.

The repo marketplace is a team distribution catalog, not a submission to the
public OpenAI Plugins Directory.

#### Data analytics skill ownership

| Skill or capability | Release role | Relationship to the plugin |
| --- | --- | --- |
| `zalopay-data-analytics` | Current orchestrator | Bundled; owns approval, authorisation, Jupyter MCP execution, validation, and delivery |
| `data-processing-helper` | Domain-neutral reasoning component | Bundled; owns metric contracts, MECE decomposition, formulas, validation plans, and interpretation |
| `datahub-explorer` | Governed query planner | Bundled; owns source selection, exact preview, canonical hash, and approval handoff |
| `build-datahub-catalog` | Governed metadata foundation | Bundled; owns dataset identity, schema, paths, partitions, semantics, classifications, joins, freshness, and domain packs |
| `jupyter-skill` | Standalone portable compatibility workflow | Not bundled; retains a stricter non-PII, aggregate-only workflow for explicit independent use |
| `jupyterhub-hdfs-pme` | Deprecated version-2 compatibility adapter | Not bundled; retained only for preserved legacy handoffs and must not receive new plugin work |
| Jupyter and PME MCP servers | Private execution capability | Bundled as MCP configuration and scripts; they are not public skills |

The previous `analyze-product-data` skill is superseded by the
`zalopay-data-analytics` orchestrator. New integrations must target the plugin
chain above rather than either standalone Jupyter compatibility skill.

## The problem

PO/PM work contains repeated, high-effort tasks: framing ambiguous problems, planning discovery, turning evidence into decisions, writing requirements, and preparing delivery. Generic AI can accelerate drafts, but it often makes weak assumptions invisible and produces polished output without sufficient evidence.

This toolkit standardises reusable workflows that:

- reduce manual preparation and rework;
- expose assumptions, gaps, trade-offs, and risks;
- keep the human accountable for product decisions; and
- produce artefacts that teams can use immediately.

Read the [project charter](docs/PROJECT-CHARTER.md) for the intended outcome, principles, MVP, and measures of success.

All changes use the [repository governance standard](docs/REPOSITORY-GOVERNANCE.md): branch, pull request, review, and required validation before merge.

## Scope

| Area | Intended jobs |
| --- | --- |
| Discovery | Frame problems, design research, synthesise evidence, test assumptions, and choose opportunities. |
| Delivery | Challenge requirements, structure backlog items, define acceptance criteria, prioritise, and assess release readiness. |
| Product judgement | Apply evidence and decision checks across both areas. This is a cross-cutting capability, not a separate phase. |

The toolkit favours a small validated catalogue over a broad catalogue of untested prompts.

## Skills

### Available

#### zalopay-data-analytics

Provides one governed entry point from a PO or PM question to a
decision-ready analysis. It selects among metric diagnosis, measurement
design, and leadership readout; clarifies business definitions; decomposes
the problem; and orchestrates the toolkit's catalogue, DataHub, Jupyter,
validation, and reasoning skills. It owns Jupyter MCP execution.

Data-backed work is bound to an exact human-approved query hash from source
selection through execution and delivery. It allows bounded row samples and
authorised PII processing, with a query-bound runner authorisation receipt
for restricted fields, sampling, or local materialisation. Aggregate chat is
the default; CSV and HTML require an explicit request.

Example:

> Use $zalopay-data-analytics to diagnose why weekly completion changed.
> Confirm the metric and grain, find governed sources, show me the exact
> aggregate query before execution, and return only validated drivers,
> caveats, and recommended next actions.

#### jupyter-skill

Turns a product data question into a bounded, read-only Jupyter analysis with
an explicit query plan, deterministic validation, small validated aggregate
chat results, and a provenance manifest for file delivery.
It supports local Python, remote Jupyter, and distributed-data execution
profiles without embedding private infrastructure or credentials.

The skill treats every unclassified field as PII, blocks individual-scoped
analysis, and does not allow PII in selection, filters, joins, grouping,
sampling, logs, or output. It creates a CSV only when the complete result is
within the approved row and byte limits; otherwise it explains why a file
cannot be created and asks for a narrower query plan.

This remains an explicit, independent aggregate-only compatibility skill. It
is not bundled by the `zalopay-data-analytics` plugin, is not called by
`data-processing-helper`, and must not be inserted into the plugin execution
chain.

Example:

> Use $jupyter-skill to prepare a read-only weekly product-events analysis.
> Validate every field as non-PII, show me the query plan before execution, and
> create a CSV only if the complete validated result is within the approved
> export limits.

#### contribute-po-toolkit-skill

Validates and prepares a local Agent Skill for safe contribution to this repository. It checks the current catalogue for overlap, assesses product value and critical-thinking quality, screens for confidential material, normalises the skill into the repository structure, and prepares a focused branch push.

#### enforce-repository-governance

Audits and standardises protected-branch contribution controls. It distinguishes repository guidance from GitHub-enforced rules and provides a baseline ruleset for pull-request-only changes.

#### fetch-atlassian-data

Retrieves scoped, read-only Jira and Confluence evidence through a portable Python CLI or an approved connector. It provides stable JSON for cross-agent workflows, a human-readable Markdown option, explicit pagination and provenance, and safe local credential handling across Windows, macOS, and Linux.

#### connect-tableau-data

Sets up a loopback-only Tableau MCP connection and guides evidence-based, read-only analysis of permitted workbooks, dashboards, views, and data sources. It keeps PAT credentials outside Git, enforces deployment-specific image compatibility, and preserves filters, freshness, and provenance in findings.

After cloning, ask the AI client to follow [Tableau MCP portable setup](TABLEAU_MCP_SETUP.md), or install it globally for Codex with `python3 skills/connect-tableau-data/scripts/install_skill.py`. On each person's own device, named local profiles keep PAT, container, port, and MCP client entries separate; PAT mode is not a shared-device security boundary. The bundled MCP supports exact view filters and bounded XLSX crosstab export for published worksheet views; Tableau's official REST API cannot select a hidden worksheet embedded in a dashboard. The helper can also save a permitted view CSV outside Git with a hard byte limit; datasource-level rows still require explicit fields, filters, grain, and Tableau API access. The private repository includes the approved Atlas-compatible ARM64 image archive and checksum. Docker, approved network access, and a personal Tableau PAT remain per-user prerequisites; non-ARM64 devices need a matching approved image.

#### data-processing-helper

Produces a domain-neutral metric contract, MECE tree, formulas, validation
plan, and post-query interpretation. It does not select datasets, embed
domain mappings, call MCP/Jupyter, or choose CSV/HTML delivery.

#### datahub-explorer

Uses `build-datahub-catalog` to select governed sources and pinned schemas,
then creates an exact bounded aggregate, validation, or sample preview. It
binds human confirmation to the preview hash and hands the approved plan to
`zalopay-data-analytics`; it never executes Jupyter or interprets results.

#### jupyterhub-hdfs-pme

Deprecated compatibility adapter for preserved version-2 aggregate-only
handoffs. It is not bundled by the `zalopay-data-analytics` plugin and must
not be selected for new analysis requests; the plugin orchestrator owns
Jupyter execution, authorised PII handling, sampling, validation, and
delivery.

#### build-datahub-catalog

Builds a domain-neutral governed DataHub knowledge base and returns
evidence-backed source candidates. It separates stable dataset identity from
versioned paths and schemas, carries event semantics, joins,
classifications, freshness, and optional domain packs, and never queries row
data or creates executable previews.

Before using it, prepare the product decision, metric or event definition,
grain, time range and timezone, known data sources, and privacy constraints.
An approved catalog root or standards profile is required only when
persisting reusable organisational truth; read-only DataHub discovery may
proceed through an approved authenticated surface.
Never paste credentials, cookies, tokens, or private catalog content into a
public chat or repository. See the
[complete workflow and boundaries](skills/build-datahub-catalog/SKILL.md).

<details>
<summary>Example prompts</summary>

> Use $build-datahub-catalog to find the governed sources for [product
> question] supporting [decision]. The metric or event is [definition], the
> grain is [grain], the period is [start] to [end] in [timezone], and the
> output must be [privacy constraint]. Search [approved catalog root] using
> [approved standards profile]. Rank candidates, disclose ties and rejected
> sources, pin the relevant snapshots and evidence, and return `READY`,
> `READY_WITH_GAPS`, or `NOT_READY`. Do not run a row-data query.

> Use $build-datahub-catalog to prepare a discovery plan for [product
> question]. I do not yet have an approved catalog root or standards profile.
> Do not guess dataset names, paths, fields, authority, or query limits. State
> the missing decisions and evidence, propose the minimum safe next steps, and
> return a non-executable `NOT_READY` draft.

> Use $build-datahub-catalog to assess the proposed join between [source A]
> and [source B] on [join keys] for [time range and timezone]. Check schema
> snapshot coverage, casts, cardinality, null and duplicate risks, authority,
> and privacy controls using [approved catalog root] and [approved standards
> profile]. Return the pinned relationship evidence and unresolved gaps to
> `datahub-explorer`; do not execute or sample row data in the catalog skill.

</details>

#### memo

Prepares initiatives and proposals for leadership discussion as an evidence-based alternative to slides. It pressure-tests assumptions, compares credible alternatives, and recommends whether to proceed, run validation, or defer.

#### feature-evaluation

Reviews a proposed product feature in any domain before prioritisation or a scope and timeline commitment. It assesses viability separately from customer, technology, data, operations, stakeholder, security, compliance, and domain-specific risks; blocks unsupported verdicts and P1 findings; and supports Quick review, one-question-at-a-time Stress test, document export, and Confluence publication.

#### onboard-personal-memory

Start here if you are new to the toolkit. It introduces safe AI-assisted product work, captures only durable collaboration preferences, creates portable context for any compatible AI agent, and can prepare an opt-in local setup plan for approved Jira or Confluence tooling without storing credentials.

#### po-prototype-pipeline

Turns a feature idea into a designer-ready interactive prototype through a
7-phase, gated pipeline: feature prompt, module/user-story breakdown,
structured PRD, HTML click-through skeleton, feedback rounds, UX copy review,
and a 4-part handoff package (prototype, PRD, change log, interaction notes).
It needs no Figma file or design-system library — only a markdown- and
HTML-capable agent — so it front-loads flow and logic decisions cheaply,
before any governed Figma work starts. See "Relationship to
zlp-uiux-workflow" in its `SKILL.md` for how the two skills sequence
together instead of overlapping.

#### zlp-uiux-workflow

Guides a ZaloPay PO/PM from an idea or frozen wireframe through Design System
mapping, multiple reviewable UI options, canonical Figma screens, prototype
wiring, QA, and dev handoff. Its experimental free-account path includes an
offline local Figma Bridge that resolves an approved Prototype Kit, creates
option boards without detaching instances, and keeps component gaps and
approval decisions explicit.

#### ops-doc-builder

Turns a Confluence PRD into operator-ready operational documentation (an SOP/runbook) and
a launch-announcement email draft, cross-checking business rules against an engineering
wiki and capturing annotated UAT/sandbox screenshots through the agent's browser
automation. Three modes — `create`, `update`, `verify` — let a later PRD change or release
regenerate only the affected sections instead of the whole document, tracked through a
manifest attached to the published page. A companion scan script flags stale review dates,
PRD version drift, resolved bug tickets still listed as known issues, and unanswered
operator comments, without editing anything itself. Enforces a strict plain-language style
gate (no emoji, no untranslated jargon) checked by an automated text validator before
publication.

## Repository structure

```text
skills/<skill-name>/
  SKILL.md                 # Portable workflow instructions and quality gates
  scripts/                 # Optional, self-contained deterministic automation
  references/              # Optional checklists, templates, examples
  assets/                  # Optional static resources
  agents/openai.yaml       # Optional Codex UI metadata, not core instructions
docs/                      # Project charter and contribution guidance
```

## Contributing

Before proposing a skill, read [CONTRIBUTING.md](CONTRIBUTING.md). A skill must solve a specific PO/PM job, make its required inputs and limits explicit, and include a quality bar—not merely wrap a generic prompt.

## Licence

This project is licensed under the terms in [LICENSE](LICENSE).
