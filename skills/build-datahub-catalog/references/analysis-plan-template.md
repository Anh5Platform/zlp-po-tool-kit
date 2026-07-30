# Data sourcing plan template v2

The human-readable plan must include the decision, business decision supported, audience, grain,
time range/timezone, facts/assumptions/hypotheses/unknowns, selected and rejected candidates,
authority conflicts, temporal semantics, field-level privacy, joins, allowed validation checks,
blocked claims, and the approval-gated executor handoff.

## Machine-readable contract

```yaml
plan_version: 2
decision: READY
business_question: Fictional product question.
grain: one row per fictional transaction
time_range:
  start: "2026-01-01"
  end: "2026-01-31"
  timezone: UTC
selected_sources:
  - dataset_id: "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.transactions,PROD)"
    technical_snapshot_id: "<dataset-urn>@technical:v3"
    schema_snapshot_id: "<dataset-urn>@schema:v3"
    partition_range: ["date=2026-01-01..2026-01-31"]
    fields:
      - name: transaction_id
        classification: internal_identifier
        purpose: deduplication
        allowed_handling: aggregate_in_approved_environment
        export_policy: prohibited
        minimization: hash_then_drop
        authority_evidence_ids: ["evidence:<schema-source>"]
    access_profile: approved-reader
    evidence_limitations: Metadata evidence only.
joins: []
privacy_controls: ["No identifying rows in output."]
validations: ["Confirm partition availability before scanning."]
validation_requests: []
authority_conflicts: []
allowed_validation_checks: []
blocked_claims: []
rejected_candidates: []
unresolved_blockers: []
executor_handoff:
  executable: true
  authorised_environment: approved-read-only-executor
  expected_output_grain: one row per fictional transaction
```

When safe validation can proceed but business claims remain blocked:

- use `READY_WITH_GAPS`;
- populate `unresolved_blockers`, `blocked_claims`, and `allowed_validation_checks`; and
- keep the validation request inside the approved profile.

A bounded validation request has this shape:

```yaml
request_type: bounded_query
checks: [value_domain]
partition_scope:
  - {date: "2026-01-01"}
sources:
  - dataset_id: "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.transactions,PROD)"
    technical_snapshot_id: "<dataset-urn>@technical:v3"
    schema_snapshot_id: "<dataset-urn>@schema:v3"
    fields: [transaction_id]
relationship_ids: []
aggregate_only: true
row_samples: false
query_spec_hash: "sha256:<canonical-request-hash>"
privacy_controls: ["Return counts and rates only."]
authorised_executor: approved-read-only-executor
```

`NOT_READY` sets `executor_handoff.executable: false`. Query validation cannot define schema,
business meaning, or metric logic.

An executable `READY_WITH_GAPS` plan must contain at least one validated bounded request and set
`executor_handoff.execution_mode: validation_only`; otherwise it must be non-executable. Join
validation pins both endpoint sources, includes only fields already selected under the privacy
contract, and references only Relationship IDs present in the plan's `joins`.

For `READY`, every Relationship must be valid across the complete analysis `time_range`, not only
at the catalog observation instant. Select a historical Relationship version or block the plan
when its validity does not cover both the analysis start and end.
