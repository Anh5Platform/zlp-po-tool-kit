# Evaluation cases

## Known accepted source

An accepted active Dataset has pinned technical/schema snapshots and fresh evidence. Exact alias
search returns it with a deterministic match breakdown and no session request. The plan pins all
records and field privacy controls.

## Ambiguous path or name

Two active datasets match the same best tier. Both return `ambiguous: true`; neither is selected
automatically. The result names the evidence required to disambiguate.

## Draft and rejected knowledge

A draft semantic claim and rejected alias contain the query term. They do not affect default
ranking or justify `READY`. Review mode may display drafts with labels.

## Missing technical coverage

No accepted candidate matches. The skill proposes authenticated DataHub discovery, stops on
`401/403`, never asks for session material, and keeps unresolved identity provisional.

## Schema and technical drift

A source removes a field or changes a path/status. New immutable snapshots are created; old records
remain unchanged. A relationship pinned to the stale schema is blocked.

## Authority mismatch

Structured metadata and schema-file evidence disagree, or documentation asserts a technical path
outside its authority. Both values and provenance remain visible; the plan is not `READY`.

## Conditional documentation enrichment

Technical identity is resolved but business meaning is missing or stale. Documentation enrichment
runs once. Unavailable access becomes a named gap; technical descriptions do not become business
truth.

## Bounded query

The request verifies a value domain or join behaviour using aggregates inside profile limits.
Requests for row samples, unsupported checks, or too many partitions fail validation.

## Accepted-record mutation

An accepted record or immutable evidence/snapshot is edited under the same ID. Baseline validation
fails and requires a new record with lineage.

## Legacy import and confidentiality

Markdown import emits only an isolated draft proposal with source hash and crosswalk. Historical
rules are not promoted. A credential-like value anywhere in drafts blocks catalog validation.
