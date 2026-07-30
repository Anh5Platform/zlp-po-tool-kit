---
name: datahub-explorer
description: Orchestrate governed DataHub source discovery and approval-gated, aggregate-only validation by combining build-datahub-catalog with jupyter-skill. Use when a PO, PM, or data analyst needs to explore candidate datasets, resolve schema or join uncertainty, validate a bounded non-PII question, and return an evidence-backed readiness decision without exposing row data or bypassing catalog governance.
license: MIT
---

# DataHub Explorer

Turn a product data question into a governed source decision and, only when necessary and approved,
a bounded validation result. Use `build-datahub-catalog` for metadata, authority, evidence, and
readiness. Use `jupyter-skill` only as the read-only executor for an approved handoff.

This orchestration skill contains no organisational catalog, private path, execution profile, or
credential. Do not substitute a bundled or historical catalog for the approved private catalog
root.

## Required skills and inputs

Require:

- `build-datahub-catalog`;
- `jupyter-skill`;
- an approved private catalog root and standards profile;
- a compatible, approved Jupyter execution profile when validation may run; and
- the product decision, business question, metric or event meaning, grain, time range, timezone,
  known sources, and privacy constraints.

If a required skill is unavailable, return `BLOCKED_CAPABILITY`. If the private catalog root or
standards profile is missing, produce only a draft discovery plan and return `NOT_READY`.

Never request credentials, cookies, tokens, private URLs, or catalog content in public chat. Let
the user authenticate through an approved local or connected surface.

Read [handoff contract](references/handoff-contract.md) before creating an executor handoff. Run
the [evaluation cases](references/evaluation.md) before treating a revision as validated.

## Ownership boundaries

| Component | Owns | Must not do |
| --- | --- | --- |
| `datahub-explorer` | Conversation state, gates, handoff integrity, final readiness | Define business truth, query directly, or accept catalog records |
| `build-datahub-catalog` | Dataset identity, snapshots, authority, evidence, joins, sourcing plan | Calculate metrics or return row data |
| `jupyter-skill` | Query-plan validation, bounded read-only execution, result validation, delivery decision | Infer classification, weaken profile limits, or update the catalog |
| User or reviewer | Business definitions, approvals, conflict resolution, catalog acceptance | Share secrets in chat |

When policies differ, apply the stricter policy. In particular, a catalog field allowed for
internal handling is still blocked from Jupyter unless it has approved `non_pii` evidence and does
not match a suspicious PII-like field pattern.

## Workflow

### 1. Frame the decision once

Capture the decision, business question, audience, metric or event meaning, grain, time range,
timezone, known sources, expected output, and privacy constraints. Separate facts, assumptions,
hypotheses, and unknowns.

Ask only questions that can change source selection, safety, or execution. Do not ask the same
question again when handing off between skills.

### 2. Invoke governed catalog discovery

Use `build-datahub-catalog` to:

1. validate the standards profile;
2. search accepted catalog records first;
3. rank candidates and disclose ties or rejected candidates;
4. discover missing metadata only through an approved authenticated surface;
5. pin Dataset, technical snapshot, schema snapshot, fields, relationships, and evidence; and
6. validate the sourcing plan.

Stop when the plan is `NOT_READY`. Do not use Jupyter to compensate for unresolved identity,
business meaning, schema authority, or metric definition.

### 3. Resolve ambiguity with the user

Present tied candidates, authority conflicts, stale evidence, missing classifications, and the
evidence needed to resolve each issue. The user or an authorised reviewer must resolve
decision-changing ambiguity.

Do not silently pick a source. Query output cannot establish canonical identity, schema, business
meaning, or metric logic.

### 4. Decide whether validation is necessary

Skip Jupyter when accepted, fresh evidence already answers the sourcing question.

Use Jupyter only for checks allowed by the catalog plan and standards profile:

- value domain;
- join coverage;
- join cardinality;
- null behaviour; and
- duplicate behaviour.

Reject metric calculation, row sampling, individual-scoped investigation, schema discovery by row
inspection, and unrestricted exploratory querying from this workflow.

### 5. Obtain execution approval

Before creating an executable handoff, show:

- the exact checks;
- pinned sources, schema snapshots, fields, and relationships;
- partitions or time window;
- expected aggregate grain;
- privacy controls;
- execution profile and hard limits; and
- blocked claims that the validation cannot resolve.

Require explicit human approval with approver identity and timestamp. Approval cannot override a
PII block, unsupported check, stale or missing pin, profile limit, or `NOT_READY` plan.

### 6. Build and validate the handoff

Create the JSON envelope defined in [handoff contract](references/handoff-contract.md), then run:

```bash
python3 scripts/validate_handoff.py handoff.json
python3 ../jupyter-skill/scripts/validate_execution_profile.py execution-profile.json
python3 ../jupyter-skill/scripts/validate_query_plan.py query-plan.json \
  --profile execution-profile.json
```

The handoff validator checks approval, readiness, allowed checks, aggregate-only mode, source and
schema pins, request hash, executor identity, field mapping, and the stricter Jupyter privacy
contract. All three validators must pass before executable code is generated.

If the skills are installed in different locations, resolve each skill directory through the
agent's skill registry and run the same scripts there. Do not assume the repository-relative path
exists.

### 7. Invoke Jupyter as the executor

Pass only the validated query plan and execution profile to `jupyter-skill`. It must:

1. preflight the read-only environment;
2. inspect partitions and schema without showing row values;
3. keep filtering, joins, and aggregation on the remote engine;
4. execute only the approved checks;
5. validate the result summary; and
6. apply its CSV limits without splitting, sampling, truncating, or changing format.

The primary Explorer output is the validation report and provenance. An aggregate CSV may be
delivered only when `jupyter-skill` independently allows it; it is not required for catalog
promotion.

### 8. Reconcile the result without auto-promoting

Match the returned query fingerprint and handoff hash to the approved request. Record:

- execution and validation status;
- source, partitions, grain, and timezone;
- aggregate findings and limitations;
- unresolved conflicts and blocked claims; and
- whether the result supports a new draft evidence proposal.

Validation output may support value-domain or join-behaviour evidence only. It cannot define a
schema, metric, owner, business meaning, or canonical source.

With permission, ask `build-datahub-catalog` to create an isolated draft proposal. Require catalog
validation and human review. Never auto-accept, auto-push, or edit accepted records.

### 9. Return the final state

Return one state:

- `READY`: governed sources are accepted, fresh, active, and no required validation remains.
- `READY_WITH_GAPS`: a safe validation subset ran or may run, while named claims remain blocked.
- `NOT_READY`: catalog, authority, approval, or evidence is insufficient.
- `BLOCKED_PII`: any requested Jupyter field, filter, join, grouping, or scope violates the
  approved non-PII contract.
- `BLOCKED_CAPABILITY`: a required skill, profile, authenticated surface, or safe executor is
  unavailable.

Include the next human decision. Never report a number unless the authorised query completed and
its result validation passed.

## Final checks

- The approved private catalog, not a bundled historical catalog, supplied source authority.
- The same business definition, grain, time range, and timezone persisted across both skills.
- Every query field and filter value has approved `non_pii` evidence.
- The handoff pins source and schema snapshots and matches the approved query-spec hash.
- Jupyter executed only aggregate, profile-bounded checks.
- No row data, credential, private connector configuration, or PII entered the response.
- Validation did not silently become business truth or an accepted catalog record.
