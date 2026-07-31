# Authority and conditional enrichment

## External standards profile

Authority is fact-specific and loaded from an approved external profile. The public skill ships
only a sanitised example. A private profile declares:

- ordered authoritative source kinds for every supported fact;
- conditional documentation-enrichment triggers;
- allowed bounded-query checks and hard partition limits; and
- mandatory field-level privacy metadata.

Absence of an authority rule is an unknown, not permission to infer.

## Conflict rules

- A source may assert only facts inside its configured authority scope.
- A lower-priority source cannot silently override a higher-priority source.
- Two active authoritative values for the same fact are a conflict.
- Stale evidence remains visible but cannot justify `READY`.
- Technical descriptions do not become business truth merely because documentation is missing.
- Query output validates observed values or join behaviour; it cannot define identity, schema,
  lifecycle, business meaning, or metric logic.

## Conditional documentation enrichment

Use an approved Confluence or documentation connector only after a technical candidate is resolved
and one trigger is present:

- missing business meaning or use case;
- stale business evidence;
- ambiguous owner or documentation;
- explicit user request.

Capture a safe page identity, page revision, updated time, content hash, extracted claim lineage,
observation scope, and limitations. Never store authentication material or copy private page
content into public fixtures.

On `401`/`403`, stop and ask for local re-authentication. On unavailable or ambiguous documentation,
keep the technical candidate but mark business claims blocked.

## Bounded validation handoff

A validation request is not an analysis query. It must include:

- `checks`: only `value_domain` or `join_validation`;
- explicit partition objects within profile limits; ranges and globs are forbidden;
- a `sources` list pinning every Dataset, technical snapshot, schema snapshot, and field;
- Relationship IDs that are already present in the plan joins, plus the approved executor;
- `aggregate_only: true` and `row_samples: false`;
- query-spec SHA-256 hash;
- privacy controls and authorised executor; and
- limitations on what the result can prove.

Persist only aggregate result hashes and validation evidence. Do not retain row samples.

The request hash is recomputed from every governed input and control. Field classification must
match the pinned schema's privacy class and a profile rule for the declared purpose, handling,
export, and minimisation choices.
