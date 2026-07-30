# DataHub-to-Jupyter handoff contract

Use this envelope to preserve the approved catalog request and the Jupyter query plan in one
reviewable artifact. Store it only in an approved private workspace because source pins may be
organisational metadata.

## Contract

```json
{
  "handoff_version": 1,
  "source_skill": "build-datahub-catalog",
  "executor_skill": "jupyter-skill",
  "catalog_plan": {
    "decision": "READY_WITH_GAPS",
    "execution_mode": "validation_only",
    "business_question": "Does the proposed join have sufficient aggregate coverage?",
    "grain": "one aggregate row per partition",
    "time_range": {
      "start": "2026-01-01",
      "end": "2026-01-02",
      "timezone": "UTC"
    },
    "blocked_claims": [
      "Business meaning remains subject to documentation review."
    ]
  },
  "approval": {
    "approved": true,
    "approved_by": "human-reviewer",
    "approved_at": "2026-01-03T10:00:00Z"
  },
  "validation_request": {
    "request_type": "bounded_query",
    "checks": ["join_coverage", "join_cardinality"],
    "partition_scope": [
      {"date": "2026-01-01"},
      {"date": "2026-01-02"}
    ],
    "sources": [
      {
        "dataset_id": "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.left,PROD)",
        "technical_snapshot_id": "example.left@technical:v1",
        "schema_snapshot_id": "example.left@schema:v1",
        "fields": ["join_key"]
      },
      {
        "dataset_id": "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.right,PROD)",
        "technical_snapshot_id": "example.right@technical:v1",
        "schema_snapshot_id": "example.right@schema:v1",
        "fields": ["join_key"]
      }
    ],
    "relationship_ids": ["relationship:example-left-right:v1"],
    "aggregate_only": true,
    "row_samples": false,
    "query_spec_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "privacy_controls": ["Return aggregate counts and rates only."],
    "authorised_executor": "approved-remote-python"
  },
  "query_plan": {
    "business_question": "Does the proposed join have sufficient aggregate coverage?",
    "decision_supported": "Decide whether the relationship can proceed to human review.",
    "source": "approved pinned sources in catalog_handoff",
    "time_range": {"from": "2026-01-01", "to": "2026-01-02"},
    "grain": "one aggregate row per partition",
    "timezone": "UTC",
    "profile_name": "approved-remote-python",
    "analysis_scope": "population",
    "pii_policy": "deny",
    "columns": [
      {
        "name": "left_join_key",
        "classification": "non_pii",
        "classification_source": "accepted catalog evidence",
        "uses": ["join"]
      },
      {
        "name": "right_join_key",
        "classification": "non_pii",
        "classification_source": "accepted catalog evidence",
        "uses": ["join"]
      },
      {
        "name": "matched_count",
        "classification": "non_pii",
        "classification_source": "derived aggregate",
        "uses": ["select", "output"]
      }
    ],
    "filters": [],
    "joins": [
      {"left_column": "left_join_key", "right_column": "right_join_key"}
    ],
    "expected_output_rows": 2,
    "max_export_rows": 100,
    "max_export_bytes": 10000,
    "output_format": "csv",
    "catalog_handoff": {
      "query_spec_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "checks": ["join_coverage", "join_cardinality"],
      "dataset_ids": [
        "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.left,PROD)",
        "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.right,PROD)"
      ],
      "technical_snapshot_ids": [
        "example.left@technical:v1",
        "example.right@technical:v1"
      ],
      "schema_snapshot_ids": [
        "example.left@schema:v1",
        "example.right@schema:v1"
      ],
      "relationship_ids": ["relationship:example-left-right:v1"],
      "source_field_bindings": [
        {
          "dataset_id": "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.left,PROD)",
          "schema_snapshot_id": "example.left@schema:v1",
          "field": "join_key",
          "query_column": "left_join_key"
        },
        {
          "dataset_id": "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.right,PROD)",
          "schema_snapshot_id": "example.right@schema:v1",
          "field": "join_key",
          "query_column": "right_join_key"
        }
      ]
    }
  }
}
```

## Invariants

- `catalog_plan.decision` is `READY` or `READY_WITH_GAPS`, never `NOT_READY`.
- `READY_WITH_GAPS` uses `execution_mode: validation_only`.
- Approval is explicit, human-attributed, and timestamped.
- Checks are limited to `value_domain`, `join_coverage`, `join_cardinality`, `null_behavior`,
  and `duplicate_behavior`.
- The request is aggregate-only, forbids row samples, has explicit partitions, and pins every
  source to technical and schema snapshots.
- `query_spec_hash`, checks, dataset IDs, technical and schema snapshot IDs, and relationship IDs
  match between the catalog request and `query_plan.catalog_handoff`.
- `source_field_bindings` maps every approved `(dataset, schema snapshot, field)` tuple to one
  distinct query-plan column, so same-named fields from two sources cannot be conflated.
- `validation_request.authorised_executor` equals `query_plan.profile_name`.
- Every source field appears in the query plan and has approved `non_pii` evidence.
- Derived output columns identify their classification source as a derived aggregate.
- `jupyter-skill` still validates the execution profile and complete query plan. Passing this
  handoff validator alone never authorises execution.

## Result reconciliation

Keep the Jupyter validation report, optional delivery manifest, query fingerprint, handoff hash,
and execution timestamp together. Do not store raw row values in the Explorer receipt.

A result can support only the checks named in the approved request. Convert it into a catalog
proposal only through `build-datahub-catalog`, and keep that proposal in `draft` until human review.
