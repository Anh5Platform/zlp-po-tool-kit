# DataHub-to-Jupyter handoff contract

Use this version-2 envelope to bind an accepted sourcing plan, the exact user-visible query preview,
human confirmation, the Jupyter query plan, and adapter execution.

Store it only in an approved private workspace because paths and source pins may be organisational
metadata. Never place credential values or row samples in it.

## Lifecycle

1. Build a preview specification.
2. Run `build_query_preview.py`; it canonicalises the specification and emits
   `query_spec_hash`.
3. Show the complete preview and hash to the user.
4. Record the human approval against that exact hash.
5. Copy the preview specification into `execution_request`, adding the hash and authorised
   executor.
6. Map every source field into `query_plan.catalog_handoff`.
7. Validate the handoff, execution profile, and Jupyter query plan.
8. Give the validated artifacts to the execution adapter.

Changing any preview field changes the canonical hash and invalidates the prior approval.

## Example: bounded aggregate analysis

```json
{
  "handoff_version": 2,
  "source_skill": "build-datahub-catalog",
  "executor_skill": "jupyter-skill",
  "catalog_plan": {
    "decision": "READY",
    "business_question": "How many approved product events occurred per day?",
    "grain": "day",
    "time_range": {
      "start": "2026-01-01",
      "end": "2026-01-02",
      "timezone": "UTC"
    },
    "blocked_claims": []
  },
  "query_preview": {
    "preview_version": 1,
    "query_spec_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "summary": {
      "business_question": "How many approved product events occurred per day?",
      "request_type": "bounded_analysis",
      "sources": [],
      "partition_scope": [{"date": "2026-01-01"}, {"date": "2026-01-02"}],
      "operations": ["count", "grouped_aggregate"],
      "delivery_mode": "chat"
    },
    "spec": {
      "request_type": "bounded_analysis",
      "business_question": "How many approved product events occurred per day?",
      "decision_supported": "Decide whether event volume warrants investigation.",
      "grain": "day",
      "timezone": "UTC",
      "profile_name": "approved-remote-spark",
      "delivery_mode": "chat",
      "chat_row_limit": 20,
      "aggregate_only": true,
      "row_samples": false,
      "operations": ["count", "grouped_aggregate"],
      "partition_scope": [{"date": "2026-01-01"}, {"date": "2026-01-02"}],
      "sources": [
        {
          "dataset_id": "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.events,PROD)",
          "technical_snapshot_id": "example.events@technical:v1",
          "schema_snapshot_id": "example.events@schema:v1",
          "alias": "events",
          "path": "hdfs://logical-cluster/example/events",
          "partition_style": "ym_ymd",
          "encryption": "plain",
          "fields": ["event_date", "event_type"]
        }
      ],
      "relationship_ids": [],
      "filters": [
        {"column": "event_type", "operator": "eq", "value": "approved"}
      ],
      "joins": [],
      "group_by": ["event_date"],
      "aggregations": [
        {"function": "count", "column": "*", "alias": "event_count"}
      ],
      "output_fields": ["event_date", "event_count"],
      "privacy_controls": ["Population aggregate only; no row samples."]
    }
  },
  "approval": {
    "approved": true,
    "approved_by": "human-reviewer",
    "approved_at": "2026-01-03T10:00:00Z",
    "approved_query_spec_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
  },
  "execution_request": {
    "request_type": "bounded_analysis",
    "business_question": "How many approved product events occurred per day?",
    "decision_supported": "Decide whether event volume warrants investigation.",
    "grain": "day",
    "timezone": "UTC",
    "profile_name": "approved-remote-spark",
    "delivery_mode": "chat",
    "chat_row_limit": 20,
    "aggregate_only": true,
    "row_samples": false,
    "operations": ["count", "grouped_aggregate"],
    "partition_scope": [{"date": "2026-01-01"}, {"date": "2026-01-02"}],
    "sources": [
      {
        "dataset_id": "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.events,PROD)",
        "technical_snapshot_id": "example.events@technical:v1",
        "schema_snapshot_id": "example.events@schema:v1",
        "alias": "events",
        "path": "hdfs://logical-cluster/example/events",
        "partition_style": "ym_ymd",
        "encryption": "plain",
        "fields": ["event_date", "event_type"]
      }
    ],
    "relationship_ids": [],
    "filters": [
      {"column": "event_type", "operator": "eq", "value": "approved"}
    ],
    "joins": [],
    "group_by": ["event_date"],
    "aggregations": [
      {"function": "count", "column": "*", "alias": "event_count"}
    ],
    "output_fields": ["event_date", "event_count"],
    "privacy_controls": ["Population aggregate only; no row samples."],
    "query_spec_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    "authorised_executor": "approved-remote-spark"
  },
  "query_plan": {
    "business_question": "How many approved product events occurred per day?",
    "decision_supported": "Decide whether event volume warrants investigation.",
    "source": "approved pinned source in catalog_handoff",
    "time_range": {"from": "2026-01-01", "to": "2026-01-02"},
    "grain": "day",
    "timezone": "UTC",
    "profile_name": "approved-remote-spark",
    "analysis_scope": "population",
    "pii_policy": "deny",
    "columns": [
      {
        "name": "event_date",
        "classification": "non_pii",
        "classification_source": "accepted catalog evidence",
        "uses": ["select", "group_by", "partition"]
      },
      {
        "name": "event_type",
        "classification": "non_pii",
        "classification_source": "accepted catalog evidence",
        "uses": ["filter"]
      },
      {
        "name": "event_count",
        "classification": "non_pii",
        "classification_source": "derived aggregate",
        "uses": ["select", "output", "calculate"]
      }
    ],
    "filters": [
      {
        "column": "event_type",
        "value": "approved",
        "value_classification": "non_pii",
        "classification_source": "accepted value-domain evidence"
      }
    ],
    "joins": [],
    "expected_output_rows": 2,
    "max_export_rows": 100,
    "max_export_bytes": 10000,
    "output_format": "csv",
    "catalog_handoff": {
      "query_spec_hash": "sha256:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "operations": ["count", "grouped_aggregate"],
      "delivery_mode": "chat",
      "dataset_ids": [
        "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.events,PROD)"
      ],
      "technical_snapshot_ids": ["example.events@technical:v1"],
      "schema_snapshot_ids": ["example.events@schema:v1"],
      "relationship_ids": [],
      "source_field_bindings": [
        {
          "dataset_id": "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.events,PROD)",
          "schema_snapshot_id": "example.events@schema:v1",
          "field": "event_date",
          "query_column": "event_date"
        },
        {
          "dataset_id": "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.events,PROD)",
          "schema_snapshot_id": "example.events@schema:v1",
          "field": "event_type",
          "query_column": "event_type"
        }
      ]
    }
  }
}
```

The literal example hash is illustrative. Always generate the real hash with
`build_query_preview.py`; do not type or reuse one manually.

## Invariants

- `bounded_analysis` requires catalog decision `READY`.
- `READY_WITH_GAPS` permits `bounded_validation` only.
- Both request types are aggregate-only and forbid row samples.
- Approval is human-attributed, timestamped, and bound to the canonical preview hash.
- Sources pin Dataset, technical snapshot, schema snapshot, fields, path, partition style, and
  encryption.
- Query-plan bindings exactly cover approved source fields.
- Approval, preview, execution request, query plan, and adapter execution use the same hash.
- Every accessed source field and filter value has approved `non_pii` evidence.
- `jupyter-skill` independently validates the profile, query plan, result, and export decision.
- The adapter may only translate the approved request; it may not add exploration.

## Result reconciliation

Keep the handoff hash, generated-query fingerprint, execution timestamp, result summary, validation
report, and optional delivery manifest together. The result summary and manifest contain no row
values.

For chat delivery, return only a small validated aggregate result. For CSV delivery, require a
complete, non-truncated file within both profile limits.

Analysis results answer the approved product question but do not auto-promote catalog records.
Validation results may support a draft value-domain or join-behaviour proposal; human review is
still required.
