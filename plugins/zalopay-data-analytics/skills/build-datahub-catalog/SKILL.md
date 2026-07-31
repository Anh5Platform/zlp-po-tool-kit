---
name: build-datahub-catalog
description: Build and maintain a domain-neutral governed DataHub metadata catalog and produce evidence-backed source candidates for datahub-explorer. Use when a PO, PM, or analyst needs dataset identity, paths, schemas, partitions, encryption, event semantics, field classifications, joins, freshness, authority, or an optional domain pack. This skill never queries row data or creates an executable query preview.
license: MIT
---

# Build a Governed DataHub Catalog and Sourcing Plan

Turn a product question into a reviewable data-sourcing plan. Search approved knowledge first,
discover metadata only when needed, and keep technical facts, business claims, evidence, and
governance state separate.

This skill does not calculate business metrics, query row data, create samples, call Jupyter, or
produce an executable query preview. `datahub-explorer` owns query previews and sampling policy;
`zalopay-data-analytics` owns execution.

## Requirements and boundaries

Obtain:

- the product question, decision, audience, metric or event, grain, time range, and timezone;
- the business domain and known dataset names, paths, fields, or owners;
- PII constraints and intended processing purpose;
- an approved catalog root only when knowledge should be persisted; and
- an optional standards profile or domain pack when organisational policy or semantics require it.

Treat catalog roots, standards profiles, and domain packs as data outside the domain-neutral core.
Do not require them for a read-only live DataHub lookup when an approved authenticated discovery
surface already supplies the required metadata. Require them before persisting or accepting
reusable organisational truth. Never invent authority, business meaning, or query limits.

Never request a password, cookie, session value, API key, or token in chat. Never inspect browser
cookies or persist authentication material. Never publish private paths, schemas, source locators,
business semantics, or internal URLs in this toolkit.

Read [catalog model](references/catalog-model.md) and
[authority and enrichment](references/authority-and-enrichment.md) before creating records or a
handoff. Validate an external profile when one is supplied:

```bash
python3 scripts/validate_profile.py <standards-profile>
```

## Workflow

### 1. Frame the sourcing decision

Restate the product question and decision. Separate facts, assumptions, hypotheses, and unknowns.
Do not search broadly until grain, time range, timezone, and business meaning can distinguish
plausible sources. Ask only decision-changing or safety questions.

### 2. Search the approved catalog

Run:

```bash
python3 scripts/search_catalog.py <catalog-root> "<query>" \
  --standards-profile <standards-profile> \
  --as-of <RFC3339>
```

Default search uses accepted records only. `--include-drafts` is review mode: unaccepted records
remain visibly labelled and cannot justify `READY`.

Ranking is deterministic and explainable:

1. exact canonical URN or path;
2. authoritative active technical location;
3. exact domain-scoped alias or qualified name;
4. a field on the pinned schema;
5. accepted semantic evidence;
6. partial technical metadata.

Do not silently choose a tied result. Return the tied candidates, `ambiguous: true`, rejected
candidates, and the evidence needed to resolve them. Deprecated sources are excluded unless the
question explicitly requires historical lineage.

### 3. Discover missing metadata safely

When no candidate is adequate:

1. Prefer an already authenticated, user-approved DataHub browser session.
2. Ask the user to sign in through that browser if required; never extract session material.
3. Search exact URN/path/name first, then scoped aliases, fields, owner/domain, and business terms.
4. Narrow broad results by platform, environment, owner, lifecycle, and domain.
5. Resolve canonical URN before creating a non-provisional Dataset.
6. Use GraphQL only through an approved connector or local secret mechanism.
7. Stop on `401` or `403` and request local re-authentication.

Capture only metadata required for the decision. Use [DataHub discovery](references/datahub-discovery.md).

### 4. Apply fact-specific authority

Load authority rules from the approved external profile; never hardcode an organisation's mapping
into this public skill. A typical profile separates:

- structured metadata or schema files for identity, locations, schema, and lifecycle;
- approved documentation for business meaning, use case, owner, and documentation; and
- bounded aggregate queries for value-domain and join-behaviour validation only.

One source cannot override facts outside its configured authority scope. An authority mismatch is
a conflict, not a reason to pick the most convenient value.

Enrich from Confluence or another documentation system only when a technical candidate is resolved
but business meaning, use case, owner, or documentation is missing, stale, ambiguous, or explicitly
requested. Capture page identity, revision, update time, content hash, extracted-claim lineage, and
limitations. On unavailable access, record a gap; do not treat a technical description as business
truth.

### 5. Create immutable records

Use separate `Dataset`, `TechnicalMetadataSnapshot`, `SchemaSnapshot`, `SemanticClaim`,
`Relationship`, `Evidence`, and `DomainPack` records.

- Dataset contains stable identity; technical path/status changes create a new technical snapshot.
- Schema and technical snapshots pin source revision, evidence, observation time, and fingerprint.
- Relationships pin both schema snapshot IDs, fields, casts, validity, and validation scope.
- Evidence IDs are idempotent from source identity, revision, and content hash.
- Accepted content is immutable. Create a new record with lineage rather than editing history.
- Dataset lifecycle and governance review state are different fields.

AI creates only `draft`. Human identity and timestamp are required for reviewed or accepted truth.

### 6. Validate catalog and plan

Run:

```bash
python3 scripts/validate_catalog.py <catalog-root> \
  --standards-profile <standards-profile>
python3 scripts/generate_index.py <catalog-root> --check
```

For a proposed update:

```bash
python3 scripts/validate_catalog.py <candidate-root> \
  --baseline <approved-root> \
  --standards-profile <standards-profile> \
  --as-of <RFC3339>
```

The validator checks identity, references, immutable content, authority evidence, snapshot-pinned
joins, review/lifecycle separation, evidence lineage, secret patterns, proposal safety, aliases,
freshness, and deterministic index content.

Produce the plan from [analysis-plan template](references/analysis-plan-template.md), then run:

```bash
python3 scripts/validate_plan.py <plan.yaml> \
  --catalog-root <catalog-root> \
  --standards-profile <standards-profile> \
  --as-of <RFC3339>
```

`READY` requires accepted, fresh, Active records. `READY_WITH_GAPS` must name both allowed
validation checks and blocked claims. `NOT_READY` is not executable.

### 7. Hand source candidates to DataHub Explorer

Return only catalog facts and evidence needed to construct a preview:

- Dataset, technical snapshot, and schema snapshot IDs;
- path, partition style, encryption, freshness, and lifecycle;
- selected fields with classification evidence;
- event semantics and time semantics;
- relationship IDs, join keys, casts, and cardinality evidence;
- unresolved conflicts and gaps; and
- processing-policy metadata such as whether sampling or local materialisation requires additional
  authorisation.

Do not choose query operations, row limits, delivery mode, or sampling rows. `datahub-explorer`
binds those choices into the exact preview.

### 8. Capture reusable learning without self-modifying

With permission, save reusable analysis as an isolated proposal under
`<catalog-root>/drafts/<proposal-id>/`. Scan drafts for secrets and privacy issues immediately.
Apply a proposal only on a candidate private-catalog branch, validate against an unchanged
baseline, and require human review.

For a legacy Markdown catalog, run the importer in dry-run mode first:

```bash
python3 scripts/import_legacy_markdown.py <legacy.md> --source-id <safe-id>
```

Use `--output <draft-folder> --write` only for an approved private catalog. The importer never
auto-promotes historical paths, rules, or numbers.

Promote through separate lanes:

- workflow, validator, or template improvements may be proposed to this public toolkit; and
- organisational dataset knowledge may be proposed only to an approved private catalog.

Never auto-push, auto-merge, auto-accept, or modify this skill from a prior analysis.

## Output modes

- **Catalog lookup:** ranked candidates, breakdown, ambiguity, evidence gaps, rejected candidates.
- **Discovery plan:** exact metadata searches and authenticated surface required.
- **Analysis sourcing plan:** pinned sources, fields, joins, classifications, processing-policy
  metadata, evidence gaps, and readiness for `datahub-explorer`.
- **Catalog proposal/review:** draft records, conflicts, drift, lineage, and reviewer actions.

## Final checks

- No row data, credentials, samples, or internal publication were collected by this skill.
- Technical facts and business claims follow the profile's fact-specific authority.
- Every source pins Dataset, technical snapshot, schema snapshot, fields, and evidence.
- Every join pins the schemas on both sides.
- Stale evidence, conflicts, tied candidates, and rejected candidates are disclosed.
- Field-level classification, purpose, handling, export, minimisation, and evidence are explicit.
- Query preview and sampling remain owned by `datahub-explorer`; execution remains owned by
  `zalopay-data-analytics`.

Run the sanitised [evaluation cases](references/evaluation.md) before treating a revision as
validated.
