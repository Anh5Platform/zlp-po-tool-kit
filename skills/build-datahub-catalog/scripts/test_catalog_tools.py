#!/usr/bin/env python3
"""Unit tests for catalog v2 tooling using sanitised fixtures."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from catalog_io import (
    canonical_hash,
    dump_generated_yaml,
    expected_evidence_id,
    transition_allowed,
)
from authority_policy import (
    documentation_access_result,
    resolve_fact,
    should_enrich_documentation,
)
from diff_schema import classify
from generate_index import build_index
from import_legacy_markdown import build_proposal
from search_catalog import search
from validate_catalog import validate
from validate_plan import validate_plan
from validate_profile import validate_profile

URN = "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.transactions,PROD)"
SCHEMA_ID = URN + "@schema:v1"
TECH_ID = URN + "@technical:v1"


def review(status: str = "accepted"):
    return {
        "status": status,
        "reviewed_by": None if status == "draft" else "reviewer@example",
        "reviewed_at": None if status == "draft" else "2026-01-16T10:00:00Z",
    }


def write(path: Path, value: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dump_generated_yaml(value), encoding="utf-8")


def evidence_record(
    source: str,
    revision: str,
    scopes: list[str],
    kind: str,
    status: str = "accepted",
) -> dict:
    value = {
        "catalog_version": 2,
        "kind": "Evidence",
        "evidence_kind": kind,
        "source_identity": source,
        "source_revision": revision,
        "observed_at": "2026-01-15T10:00:00Z",
        "locator": source,
        "content_hash": canonical_hash({"source": source, "revision": revision}),
        "authority_scope": scopes,
        "derived_from": [],
        "supersedes": [],
        "captured_by": {"tool": "sanitised-fixture", "version": "2"},
        "observation_scope": {
            "metadata_only": True,
            "row_data_collected": False,
            "fact_fingerprints": {
                scope: canonical_hash(
                    {"source": source, "revision": revision, "fact": scope}
                )
                for scope in scopes
            },
        },
        "limitations": "Sanitised metadata fixture only.",
        "fresh_until": "2026-12-31T00:00:00Z",
        "review": review(status),
    }
    value["evidence_id"] = expected_evidence_id(value)
    return value


def profile() -> dict:
    return {
        "profile_version": 1,
        "authority_by_fact": {
            "canonical_identity": ["datahub_metadata"],
            "path": ["datahub_metadata"],
            "schema": ["avsc_schema", "datahub_metadata"],
            "lifecycle_status": ["datahub_metadata"],
            "business_meaning": ["confluence_page", "steward_review"],
            "use_case": ["confluence_page", "steward_review"],
            "owner": ["confluence_page", "datahub_metadata"],
            "documentation": ["confluence_page"],
            "value_domain": ["bounded_query"],
            "join_validation": ["bounded_query"],
        },
        "confluence_enrichment": {
            "mode": "conditional",
            "triggers": ["missing_business_meaning"],
        },
        "bounded_query": {
            "allowed_checks": ["value_domain", "join_validation"],
            "aggregate_only": True,
            "row_samples_allowed": False,
            "max_partitions": 2,
        },
        "privacy": {
            "classifications": ["none", "internal_identifier"],
            "rules": [
                {
                    "classification": "none",
                    "purposes": ["aggregation"],
                    "allowed_handling": ["aggregate_in_approved_environment"],
                    "export_policy": ["aggregate_only"],
                    "minimization": ["drop_after_aggregate"],
                },
                {
                    "classification": "internal_identifier",
                    "purposes": ["deduplication"],
                    "allowed_handling": ["aggregate_in_approved_environment"],
                    "export_policy": ["prohibited"],
                    "minimization": ["drop_after_aggregate"],
                },
            ],
        },
    }


def create_catalog(root: Path, claim_status: str = "accepted") -> dict[str, str]:
    schema_evidence = evidence_record(
        "sanitised:schema/example-transactions",
        "schema-v1",
        ["schema"],
        "avsc_schema",
    )
    tech_evidence = evidence_record(
        "sanitised:dataset/example-transactions",
        "metadata-v1",
        ["canonical_identity", "path", "lifecycle_status"],
        "datahub_metadata",
    )
    business_evidence = evidence_record(
        "sanitised:docs/example-transactions",
        "page-v1",
        ["business_meaning", "use_case", "owner", "documentation"],
        "confluence_page",
        claim_status,
    )
    join_evidence = evidence_record(
        "sanitised:validation/example-self-join",
        "query-v1",
        ["join_validation"],
        "bounded_query",
    )
    dataset = {
        "catalog_version": 2,
        "kind": "Dataset",
        "dataset_id": URN,
        "platform": "hdfs",
        "environment": "PROD",
        "qualified_name": "example.transactions",
        "provisional": False,
        "evidence_ids": [tech_evidence["evidence_id"]],
        "review": review(),
    }
    fields = [
        {
            "name": "transaction_id",
            "native_type": "string",
            "nullable": False,
            "definition": "Fictional identifier.",
            "default": None,
            "example": None,
            "pii": "none",
        },
        {
            "name": "account_id",
            "native_type": "string",
            "nullable": True,
            "definition": "Fictional account identifier.",
            "default": None,
            "example": None,
            "pii": "internal_identifier",
        },
    ]
    snapshot = {
        "catalog_version": 2,
        "kind": "SchemaSnapshot",
        "snapshot_id": SCHEMA_ID,
        "dataset_id": URN,
        "source_version": "1",
        "fingerprint": canonical_hash(fields),
        "observed_at": "2026-01-15T10:00:00Z",
        "evidence_ids": [schema_evidence["evidence_id"]],
        "fields": fields,
        "review": review(),
    }
    locations = [
        {
            "uri": "hdfs://example-cluster/example/transactions",
            "format": "avro",
            "partition_spec": ["date={YYYY-MM-DD}"],
            "access_profile": "approved-reader",
        }
    ]
    technical = {
        "catalog_version": 2,
        "kind": "TechnicalMetadataSnapshot",
        "technical_snapshot_id": TECH_ID,
        "dataset_id": URN,
        "source_revision": "metadata-v1",
        "observed_at": "2026-01-15T10:00:00Z",
        "lifecycle_status": "Active",
        "schema_snapshot_id": SCHEMA_ID,
        "locations": locations,
        "properties": {},
        "evidence_ids": [tech_evidence["evidence_id"]],
        "fingerprint": canonical_hash(
            {
                "lifecycle_status": "Active",
                "locations": locations,
                "properties": {},
            }
        ),
        "valid_from": "2026-01-15T10:00:00Z",
        "valid_to": None,
        "supersedes": [],
        "review": review(),
    }
    claim = {
        "catalog_version": 2,
        "kind": "SemanticClaim",
        "claim_id": "claim:transaction-grain",
        "subject_id": URN,
        "predicate": "has_grain",
        "authority_fact": "business_meaning",
        "value": "one row per fictional transaction",
        "evidence_ids": [business_evidence["evidence_id"]],
        "valid_from": None,
        "valid_to": None,
        "conflicts_with": [],
        "review": review(claim_status),
    }
    relationship = {
        "catalog_version": 2,
        "kind": "Relationship",
        "relationship_id": "relationship:self-account-v1",
        "left_snapshot_id": SCHEMA_ID,
        "left_field": URN + "#account_id",
        "right_snapshot_id": SCHEMA_ID,
        "right_field": URN + "#account_id",
        "cardinality": "unknown",
        "casts": [],
        "valid_from": "2026-01-01",
        "valid_to": None,
        "validation_scope": {"partitions": ["date=2026-01-01"], "checks": ["join_validation"]},
        "evidence_ids": [join_evidence["evidence_id"]],
        "review": review(),
    }
    tech_evidence["observation_scope"]["fact_fingerprints"].update(
        {
            "canonical_identity": canonical_hash(URN),
            "path": canonical_hash(
                {"dataset_id": URN, "locations": locations}
            ),
            "lifecycle_status": canonical_hash(
                {"dataset_id": URN, "lifecycle_status": "Active"}
            ),
        }
    )
    schema_evidence["observation_scope"]["fact_fingerprints"]["schema"] = canonical_hash(
        {
            "dataset_id": URN,
            "schema_fingerprint": snapshot["fingerprint"],
        }
    )
    business_evidence["observation_scope"]["fact_fingerprints"][
        "business_meaning"
    ] = canonical_hash(
        {
            "subject_id": claim["subject_id"],
            "authority_fact": claim["authority_fact"],
            "predicate": claim["predicate"],
            "value": claim["value"],
            "valid_from": claim["valid_from"],
            "valid_to": claim["valid_to"],
        }
    )
    join_evidence["observation_scope"]["fact_fingerprints"][
        "join_validation"
    ] = canonical_hash(
        {
            "left_snapshot_id": relationship["left_snapshot_id"],
            "left_field": relationship["left_field"],
            "right_snapshot_id": relationship["right_snapshot_id"],
            "right_field": relationship["right_field"],
            "cardinality": relationship["cardinality"],
            "casts": relationship["casts"],
            "valid_from": relationship["valid_from"],
            "valid_to": relationship["valid_to"],
            "validation_scope": relationship["validation_scope"],
        }
    )
    domain = {
        "catalog_version": 2,
        "kind": "DomainPack",
        "domain_id": "payments",
        "display_name": "Payments",
        "dataset_refs": [
            {
                "dataset_id": URN,
                "aliases": ["transaction-log"],
                "claim_ids": ["claim:transaction-grain"],
            }
        ],
        "review": review(),
    }
    records = [
        ("evidence/schema-v1.yaml", schema_evidence),
        ("evidence/technical-v1.yaml", tech_evidence),
        ("evidence/business-v1.yaml", business_evidence),
        ("evidence/join-v1.yaml", join_evidence),
        ("datasets/transactions.yaml", dataset),
        ("schemas/transactions-v1.yaml", snapshot),
        ("technical-metadata/transactions-v1.yaml", technical),
        ("claims/transaction-grain.yaml", claim),
        ("relationships/self-account.yaml", relationship),
        ("domains/payments.yaml", domain),
    ]
    for relative, value in records:
        write(root / relative, value)
    write(root / "catalog-index.yaml", build_index(root))
    return {
        "schema_evidence_id": schema_evidence["evidence_id"],
        "tech_evidence_id": tech_evidence["evidence_id"],
        "business_evidence_id": business_evidence["evidence_id"],
        "join_evidence_id": join_evidence["evidence_id"],
    }


def ready_plan(schema_evidence_id: str) -> dict:
    return {
        "plan_version": 2,
        "decision": "READY",
        "business_question": "Fictional question",
        "grain": "one row per transaction",
        "time_range": {
            "start": "2026-01-01",
            "end": "2026-01-31",
            "timezone": "UTC",
        },
        "selected_sources": [
            {
                "dataset_id": URN,
                "technical_snapshot_id": TECH_ID,
                "schema_snapshot_id": SCHEMA_ID,
                "partition_range": ["date=2026-01"],
                "fields": [
                    {
                        "name": "transaction_id",
                        "classification": "none",
                        "purpose": "aggregation",
                        "allowed_handling": "aggregate_in_approved_environment",
                        "export_policy": "aggregate_only",
                        "minimization": "drop_after_aggregate",
                        "authority_evidence_ids": [schema_evidence_id],
                    }
                ],
                "access_profile": "approved-reader",
                "evidence_limitations": "Metadata only.",
            }
        ],
        "joins": [],
        "privacy_controls": ["No identifying rows."],
        "validations": ["Confirm partitions."],
        "validation_requests": [],
        "authority_conflicts": [],
        "allowed_validation_checks": [],
        "blocked_claims": [],
        "rejected_candidates": [],
        "unresolved_blockers": [],
        "executor_handoff": {
            "executable": True,
            "authorised_environment": "approved-reader",
            "expected_output_grain": "one row per transaction",
        },
    }


def validation_request(partitions: list[dict[str, str]]) -> dict:
    value = {
        "request_type": "bounded_query",
        "checks": ["value_domain"],
        "partition_scope": partitions,
        "sources": [
            {
                "dataset_id": URN,
                "technical_snapshot_id": TECH_ID,
                "schema_snapshot_id": SCHEMA_ID,
                "fields": ["transaction_id"],
            }
        ],
        "relationship_ids": [],
        "aggregate_only": True,
        "row_samples": False,
        "privacy_controls": ["Counts only"],
        "authorised_executor": "approved-reader",
    }
    value["query_spec_hash"] = canonical_hash(value)
    return value


class CatalogToolsTest(unittest.TestCase):
    def test_valid_catalog_and_deterministic_index(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            self.assertEqual([], validate(root, None))
            self.assertEqual(
                dump_generated_yaml(build_index(root)),
                dump_generated_yaml(build_index(root)),
            )

    def test_search_uses_explainable_tier(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            results = search(root, "payments transaction log")
            self.assertEqual(URN, results[0]["dataset_id"])
            self.assertEqual(3, results[0]["rank_tier"])
            self.assertEqual(
                "exact_qualified_name_or_scoped_alias",
                results[0]["match_breakdown"][0]["match"],
            )

    def test_draft_claim_does_not_affect_default_ranking(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root, claim_status="draft")
            self.assertEqual([], search(root, "fictional"))
            self.assertEqual(5, search(root, "fictional", include_drafts=True)[0]["rank_tier"])

    def test_stale_semantic_evidence_does_not_affect_ranking(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            path = root / "evidence/business-v1.yaml"
            value = json.loads(path.read_text())
            value["fresh_until"] = "2026-02-01T00:00:00Z"
            write(path, value)
            as_of = datetime(2026, 3, 1, tzinfo=timezone.utc)
            self.assertEqual([], search(root, "fictional", as_of=as_of))

    def test_stale_technical_evidence_blocks_search_and_ready(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ids = create_catalog(root)
            path = root / "evidence/technical-v1.yaml"
            value = json.loads(path.read_text())
            value["fresh_until"] = "2026-02-01T00:00:00Z"
            write(path, value)
            as_of = datetime(2026, 3, 1, tzinfo=timezone.utc)
            self.assertEqual([], search(root, URN, as_of=as_of))
            errors = validate_plan(
                ready_plan(ids["schema_evidence_id"]),
                root,
                as_of,
                profile(),
            )
            self.assertTrue(any("is stale" in item for item in errors))

    def test_future_evidence_is_rejected_as_of(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            path = root / "evidence/technical-v1.yaml"
            value = json.loads(path.read_text())
            value["observed_at"] = "2026-03-01T00:00:00Z"
            write(path, value)
            as_of = datetime(2026, 2, 1, tzinfo=timezone.utc)
            self.assertEqual([], search(root, URN, as_of=as_of, profile=profile()))
            self.assertTrue(
                any(
                    "observed after as_of" in item
                    for item in validate(root, None, as_of, profile())
                )
            )

    def test_same_name_best_tier_is_reported_ambiguous(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            second_urn = (
                "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.transactions_copy,PROD)"
            )
            second_schema_id = second_urn + "@schema:v1"
            schema_evidence = evidence_record(
                "sanitised:schema/example-transactions-copy",
                "schema-v1",
                ["schema"],
                "avsc_schema",
            )
            tech_evidence = evidence_record(
                "sanitised:dataset/example-transactions-copy",
                "metadata-v1",
                ["canonical_identity", "path", "lifecycle_status"],
                "datahub_metadata",
            )
            write(root / "evidence/schema-copy.yaml", schema_evidence)
            write(root / "evidence/technical-copy.yaml", tech_evidence)
            original_dataset = json.loads(
                (root / "datasets/transactions.yaml").read_text()
            )
            original_dataset["dataset_id"] = second_urn
            original_dataset["evidence_ids"] = [tech_evidence["evidence_id"]]
            write(root / "datasets/transactions-copy.yaml", original_dataset)
            original_schema = json.loads(
                (root / "schemas/transactions-v1.yaml").read_text()
            )
            original_schema["dataset_id"] = second_urn
            original_schema["snapshot_id"] = second_schema_id
            original_schema["evidence_ids"] = [schema_evidence["evidence_id"]]
            write(root / "schemas/transactions-copy-v1.yaml", original_schema)
            locations = [
                {
                    "uri": "hdfs://example-cluster/example/transactions-copy",
                    "format": "avro",
                    "partition_spec": ["date={YYYY-MM-DD}"],
                    "access_profile": "approved-reader",
                }
            ]
            technical = {
                "catalog_version": 2,
                "kind": "TechnicalMetadataSnapshot",
                "technical_snapshot_id": second_urn + "@technical:v1",
                "dataset_id": second_urn,
                "source_revision": "metadata-v1",
                "observed_at": "2026-01-15T10:00:00Z",
                "lifecycle_status": "Active",
                "schema_snapshot_id": second_schema_id,
                "locations": locations,
                "properties": {},
                "evidence_ids": [tech_evidence["evidence_id"]],
                "fingerprint": canonical_hash(
                    {
                        "lifecycle_status": "Active",
                        "locations": locations,
                        "properties": {},
                    }
                ),
                "review": review(),
            }
            write(root / "technical-metadata/transactions-copy-v1.yaml", technical)
            schema_evidence["observation_scope"]["fact_fingerprints"][
                "schema"
            ] = canonical_hash(
                {
                    "dataset_id": second_urn,
                    "schema_fingerprint": original_schema["fingerprint"],
                }
            )
            tech_evidence["observation_scope"]["fact_fingerprints"].update(
                {
                    "canonical_identity": canonical_hash(second_urn),
                    "path": canonical_hash(
                        {"dataset_id": second_urn, "locations": locations}
                    ),
                    "lifecycle_status": canonical_hash(
                        {
                            "dataset_id": second_urn,
                            "lifecycle_status": "Active",
                        }
                    ),
                }
            )
            write(root / "evidence/schema-copy.yaml", schema_evidence)
            write(root / "evidence/technical-copy.yaml", tech_evidence)
            results = search(root, "example transactions")
            self.assertEqual(2, len(results))
            self.assertTrue(all(item["ambiguous"] for item in results))

    def test_deprecated_technical_source_is_not_selected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            path = root / "technical-metadata/transactions-v1.yaml"
            value = json.loads(path.read_text())
            value["lifecycle_status"] = "Deprecated"
            value["fingerprint"] = canonical_hash(
                {
                    "lifecycle_status": "Deprecated",
                    "locations": value["locations"],
                    "properties": {},
                }
            )
            write(path, value)
            self.assertEqual([], search(root, URN))

    def test_bad_schema_and_technical_fingerprints_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            for relative in (
                "schemas/transactions-v1.yaml",
                "technical-metadata/transactions-v1.yaml",
            ):
                path = root / relative
                value = json.loads(path.read_text())
                value["fingerprint"] = "sha256:" + "0" * 64
                write(path, value)
            errors = validate(root, None)
            self.assertTrue(any("schema fingerprint" in item for item in errors))
            self.assertTrue(any("technical fingerprint" in item for item in errors))

    def test_relationship_field_must_exist_on_pinned_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            path = root / "relationships/self-account.yaml"
            value = json.loads(path.read_text())
            value["left_field"] = URN + "#removed_field"
            write(path, value)
            self.assertTrue(
                any("absent from pinned snapshot" in item for item in validate(root, None))
            )

    def test_idempotent_evidence_id_is_required(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            path = root / "evidence/schema-v1.yaml"
            value = json.loads(path.read_text())
            value["evidence_id"] = "evidence:made-up"
            write(path, value)
            self.assertTrue(
                any("evidence_id is not idempotent" in item for item in validate(root, None))
            )

    def test_evidence_fingerprint_must_bind_to_record_value(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            path = root / "evidence/schema-v1.yaml"
            value = json.loads(path.read_text())
            value["observation_scope"]["fact_fingerprints"]["schema"] = (
                "sha256:" + "0" * 64
            )
            write(path, value)
            self.assertTrue(
                any(
                    "does not match the governed record value" in item
                    for item in validate(root, None, None, profile())
                )
            )

    def test_claim_subject_and_relationship_scope_are_fingerprint_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            claim_path = root / "claims/transaction-grain.yaml"
            claim = json.loads(claim_path.read_text())
            claim["authority_fact"] = "use_case"
            write(claim_path, claim)
            relation_path = root / "relationships/self-account.yaml"
            relation = json.loads(relation_path.read_text())
            relation["validation_scope"] = {
                "partitions": ["date=2099-01-01"],
                "checks": ["join_validation"],
            }
            write(relation_path, relation)
            errors = validate(root, None, None, profile())
            self.assertGreaterEqual(
                sum("does not match the governed record value" in item for item in errors),
                2,
            )

    def test_accepted_and_snapshot_content_are_immutable(self):
        with tempfile.TemporaryDirectory() as before, tempfile.TemporaryDirectory() as after:
            baseline, current = Path(before), Path(after)
            create_catalog(baseline)
            create_catalog(current)
            dataset_path = current / "datasets/transactions.yaml"
            dataset = json.loads(dataset_path.read_text())
            dataset["qualified_name"] = "example.changed"
            write(dataset_path, dataset)
            snapshot_path = current / "schemas/transactions-v1.yaml"
            snapshot = json.loads(snapshot_path.read_text())
            snapshot["source_version"] = "changed"
            write(snapshot_path, snapshot)
            errors = validate(current, baseline)
            self.assertGreaterEqual(
                sum("immutable record content" in item for item in errors), 2
            )

    def test_proposal_secret_is_scanned(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            proposal = root / "drafts/proposal-1/note.md"
            proposal.parent.mkdir(parents=True)
            proposal.write_text("token=" + "x" * 24, encoding="utf-8")
            self.assertTrue(any("draft contains" in item for item in validate(root, None)))

    def test_evidence_lineage_cycle_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            path = root / "evidence/schema-v1.yaml"
            value = json.loads(path.read_text())
            value["derived_from"] = [value["evidence_id"]]
            write(path, value)
            self.assertTrue(
                any("lineage contains a cycle" in item for item in validate(root, None))
            )

    def test_profile_blocks_query_authority_for_schema(self):
        candidate = profile()
        candidate["authority_by_fact"]["schema"] = ["bounded_query"]
        errors = validate_profile(candidate)
        self.assertTrue(any("cannot authoritatively define" in item for item in errors))

    def test_catalog_enforces_fact_specific_profile_authority(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            schema_path = root / "evidence/schema-v1.yaml"
            schema_evidence = json.loads(schema_path.read_text())
            schema_evidence["evidence_kind"] = "confluence_page"
            write(schema_path, schema_evidence)
            errors = validate(root, None, None, profile())
            self.assertTrue(
                any("not authoritative for 'schema'" in item for item in errors)
            )

    def test_relationship_requires_join_validation_authority(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            relation_path = root / "relationships/self-account.yaml"
            relation = json.loads(relation_path.read_text())
            business = json.loads((root / "evidence/business-v1.yaml").read_text())
            relation["evidence_ids"] = [business["evidence_id"]]
            write(relation_path, relation)
            self.assertTrue(
                any("join_validation" in item for item in validate(root, None, None, profile()))
            )

    def test_profile_requires_query_and_privacy_limits(self):
        candidate = profile()
        candidate["bounded_query"]["max_partitions"] = 0
        candidate["privacy"]["rules"][0]["purposes"] = []
        errors = validate_profile(candidate)
        self.assertTrue(any("max_partitions" in item for item in errors))
        self.assertTrue(any("privacy" in item for item in errors))

    def test_authority_mismatch_is_a_conflict(self):
        assertions = [
            {
                "source_kind": "avsc_schema",
                "evidence_id": "evidence:avsc",
                "value_fingerprint": "sha256:" + "a" * 64,
            },
            {
                "source_kind": "datahub_metadata",
                "evidence_id": "evidence:datahub",
                "value_fingerprint": "sha256:" + "b" * 64,
            },
            {
                "source_kind": "confluence_page",
                "evidence_id": "evidence:docs",
                "value_fingerprint": "sha256:" + "c" * 64,
            },
        ]
        result = resolve_fact(profile(), "schema", assertions)
        self.assertEqual("CONFLICT", result["status"])
        self.assertEqual("avsc_schema", result["selected"]["source_kind"])
        self.assertEqual(1, len(result["ignored_out_of_scope"]))

    def test_documentation_enrichment_is_conditional(self):
        self.assertFalse(should_enrich_documentation(profile()))
        self.assertTrue(
            should_enrich_documentation(
                profile(), missing_business_meaning=True
            )
        )
        candidate = profile()
        candidate["confluence_enrichment"]["triggers"] = ["user_requested"]
        self.assertFalse(
            should_enrich_documentation(
                candidate, missing_business_meaning=True
            )
        )
        self.assertTrue(
            should_enrich_documentation(candidate, user_requested=True)
        )
        self.assertEqual(
            "BLOCKED_REAUTH", documentation_access_result(403)["status"]
        )
        self.assertFalse(
            documentation_access_result("unavailable")["business_truth_fallback"]
        )

    def test_ready_plan_is_cross_checked_with_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ids = create_catalog(root)
            plan = ready_plan(ids["schema_evidence_id"])
            self.assertEqual(
                [],
                validate_plan(
                    plan,
                    root,
                    datetime(2026, 2, 1, tzinfo=timezone.utc),
                    profile(),
                ),
            )

    def test_field_authority_and_privacy_are_profile_enforced(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ids = create_catalog(root)
            plan = ready_plan(ids["schema_evidence_id"])
            plan["selected_sources"][0]["fields"][0][
                "authority_evidence_ids"
            ] = [ids["business_evidence_id"]]
            plan["selected_sources"][0]["fields"][0][
                "classification"
            ] = "internal_identifier"
            errors = validate_plan(
                plan,
                root,
                datetime(2026, 2, 1, tzinfo=timezone.utc),
                profile(),
            )
            self.assertTrue(any("schema" in item and "authority" in item for item in errors))
            self.assertTrue(any("classification does not match" in item for item in errors))

    def test_plan_rejects_unknown_field_and_reversed_time(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ids = create_catalog(root)
            plan = ready_plan(ids["schema_evidence_id"])
            plan["selected_sources"][0]["fields"][0]["name"] = "missing"
            plan["time_range"]["start"] = "2026-02-01"
            plan["time_range"]["end"] = "2026-01-01"
            errors = validate_plan(plan, root, None, profile())
            self.assertTrue(any("absent from snapshot" in item for item in errors))
            self.assertTrue(any("start must be before" in item for item in errors))

    def test_ready_with_gaps_requires_explicit_safe_subset(self):
        plan = ready_plan("evidence:any")
        plan["decision"] = "READY_WITH_GAPS"
        plan["executor_handoff"]["executable"] = False
        plan["unresolved_blockers"] = ["Unknown business meaning"]
        errors = validate_plan(plan)
        self.assertTrue(any("blocked_claims" in item for item in errors))
        self.assertTrue(any("allowed_validation_checks" in item for item in errors))

    def test_executable_ready_with_gaps_requires_validation_only_request(self):
        plan = ready_plan("evidence:any")
        plan["decision"] = "READY_WITH_GAPS"
        plan["unresolved_blockers"] = ["Unknown business meaning"]
        plan["blocked_claims"] = ["claim:meaning"]
        plan["allowed_validation_checks"] = ["value_domain"]
        errors = validate_plan(plan, profile=profile())
        self.assertTrue(
            any("requires validation_requests" in item for item in errors)
        )
        self.assertTrue(
            any("execution_mode=validation_only" in item for item in errors)
        )

    def test_ready_rejects_unknown_join_cardinality(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ids = create_catalog(root)
            plan = ready_plan(ids["schema_evidence_id"])
            plan["selected_sources"][0]["fields"].append(
                {
                    "name": "account_id",
                    "classification": "internal_identifier",
                    "purpose": "deduplication",
                    "allowed_handling": "aggregate_in_approved_environment",
                    "export_policy": "prohibited",
                    "minimization": "drop_after_aggregate",
                    "authority_evidence_ids": [ids["schema_evidence_id"]],
                }
            )
            plan["joins"] = [
                {
                    "relationship_id": "relationship:self-account-v1",
                    "evidence_ids": [ids["join_evidence_id"]],
                }
            ]
            errors = validate_plan(
                plan,
                root,
                datetime(2026, 2, 1, tzinfo=timezone.utc),
                profile(),
            )
            self.assertTrue(
                any("cardinality cannot be unknown" in item for item in errors)
            )

    def test_ready_join_must_cover_analysis_time_range(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ids = create_catalog(root)
            relation_path = root / "relationships/self-account.yaml"
            relation = json.loads(relation_path.read_text())
            relation["cardinality"] = "many_to_one"
            write(relation_path, relation)
            join_path = root / "evidence/join-v1.yaml"
            join_evidence = json.loads(join_path.read_text())
            join_evidence["observation_scope"]["fact_fingerprints"][
                "join_validation"
            ] = canonical_hash(
                {
                    "left_snapshot_id": relation["left_snapshot_id"],
                    "left_field": relation["left_field"],
                    "right_snapshot_id": relation["right_snapshot_id"],
                    "right_field": relation["right_field"],
                    "cardinality": relation["cardinality"],
                    "casts": relation["casts"],
                    "valid_from": relation["valid_from"],
                    "valid_to": relation["valid_to"],
                    "validation_scope": relation["validation_scope"],
                }
            )
            write(join_path, join_evidence)
            plan = ready_plan(ids["schema_evidence_id"])
            plan["time_range"] = {
                "start": "2025-01-01",
                "end": "2025-01-31",
                "timezone": "UTC",
            }
            plan["selected_sources"][0]["fields"].append(
                {
                    "name": "account_id",
                    "classification": "internal_identifier",
                    "purpose": "deduplication",
                    "allowed_handling": "aggregate_in_approved_environment",
                    "export_policy": "prohibited",
                    "minimization": "drop_after_aggregate",
                    "authority_evidence_ids": [ids["schema_evidence_id"]],
                }
            )
            plan["joins"] = [
                {
                    "relationship_id": "relationship:self-account-v1",
                    "evidence_ids": [ids["join_evidence_id"]],
                }
            ]
            errors = validate_plan(
                plan,
                root,
                datetime(2026, 2, 1, tzinfo=timezone.utc),
                profile(),
            )
            self.assertTrue(
                any("does not cover analysis start" in item for item in errors)
            )

    def test_ready_rejects_authority_conflict(self):
        plan = ready_plan("evidence:any")
        plan["authority_conflicts"] = [
            {
                "fact": "schema",
                "evidence_ids": ["evidence:avsc", "evidence:datahub"],
            }
        ]
        self.assertTrue(
            any("authority conflicts" in item for item in validate_plan(plan))
        )

    def test_bounded_query_enforces_profile_limits(self):
        plan = ready_plan("evidence:any")
        plan["allowed_validation_checks"] = ["value_domain"]
        plan["validation_requests"] = [
            validation_request([{"date": "1"}, {"date": "2"}, {"date": "3"}])
        ]
        self.assertTrue(
            any("exceeds standards profile" in item for item in validate_plan(plan, profile=profile()))
        )
        plan["validation_requests"][0] = validation_request(
            [{"date": "2020-01-01..2030-12-31"}]
        )
        self.assertTrue(
            any("exact partition objects" in item for item in validate_plan(plan, profile=profile()))
        )
        plan["validation_requests"][0] = validation_request([{"date": "1"}])
        plan["validation_requests"][0]["row_samples"] = True
        self.assertTrue(
            any("row_samples" in item for item in validate_plan(plan, profile=profile()))
        )
        join_request = validation_request([{"date": "1"}])
        join_request["checks"] = ["join_validation"]
        join_request["query_spec_hash"] = canonical_hash(
            {
                key: join_request.get(key)
                for key in (
                    "request_type",
                    "checks",
                    "partition_scope",
                    "sources",
                    "relationship_ids",
                    "aggregate_only",
                    "row_samples",
                    "privacy_controls",
                    "authorised_executor",
                )
            }
        )
        plan["allowed_validation_checks"] = ["join_validation"]
        plan["validation_requests"] = [join_request]
        self.assertTrue(
            any(
                "required for join_validation" in item
                for item in validate_plan(plan, profile=profile())
            )
        )

    def test_bounded_query_hash_and_governed_inputs_are_enforced(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ids = create_catalog(root)
            plan = ready_plan(ids["schema_evidence_id"])
            plan["allowed_validation_checks"] = ["value_domain"]
            plan["validation_requests"] = [validation_request([{"date": "2026-01-01"}])]
            as_of = datetime(2026, 2, 1, tzinfo=timezone.utc)
            self.assertEqual([], validate_plan(plan, root, as_of, profile()))
            plan["validation_requests"][0]["sources"][0]["fields"] = ["unselected"]
            errors = validate_plan(plan, root, as_of, profile())
            self.assertTrue(any("hash does not match" in item for item in errors))
            self.assertTrue(any("exceed selected governed fields" in item for item in errors))

    def test_join_validation_request_must_pin_plan_join_graph(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            ids = create_catalog(root)
            plan = ready_plan(ids["schema_evidence_id"])
            account_contract = {
                "name": "account_id",
                "classification": "internal_identifier",
                "purpose": "deduplication",
                "allowed_handling": "aggregate_in_approved_environment",
                "export_policy": "prohibited",
                "minimization": "drop_after_aggregate",
                "authority_evidence_ids": [ids["schema_evidence_id"]],
            }
            plan["selected_sources"][0]["fields"].append(account_contract)
            request = validation_request([{"date": "2026-01-01"}])
            request["checks"] = ["join_validation"]
            endpoint = {
                "dataset_id": URN,
                "technical_snapshot_id": TECH_ID,
                "schema_snapshot_id": SCHEMA_ID,
                "fields": ["account_id"],
            }
            request["sources"] = [copy.deepcopy(endpoint), copy.deepcopy(endpoint)]
            request["relationship_ids"] = ["relationship:self-account-v1"]
            request["query_spec_hash"] = canonical_hash(
                {
                    key: request.get(key)
                    for key in (
                        "request_type",
                        "checks",
                        "partition_scope",
                        "sources",
                        "relationship_ids",
                        "aggregate_only",
                        "row_samples",
                        "privacy_controls",
                        "authorised_executor",
                    )
                }
            )
            plan["allowed_validation_checks"] = ["join_validation"]
            plan["validation_requests"] = [request]
            errors = validate_plan(
                plan,
                root,
                datetime(2026, 2, 1, tzinfo=timezone.utc),
                profile(),
            )
            self.assertTrue(
                any("subset of plan joins" in item for item in errors)
            )

    def test_legacy_import_is_draft_only_and_preserves_crosswalk(self):
        proposal = build_proposal(
            "# Transaction source\n`hdfs://example-cluster/example/path`\n",
            "legacy-example",
            "2026-01-15T10:00:00Z",
        )
        self.assertFalse(proposal["auto_promote"])
        self.assertEqual(
            ["hdfs://example-cluster/example/path"],
            proposal["crosswalk"]["candidate_locations"],
        )
        self.assertEqual("draft", proposal["evidence"]["review"]["status"])

    def test_python39_cli_write_paths(self):
        scripts = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "catalog"
            root.mkdir()
            create_catalog(root)
            profile_path = Path(directory) / "profile.json"
            write(profile_path, profile())
            fail_open_attempt = subprocess.run(
                [
                    sys.executable,
                    str(scripts / "validate_catalog.py"),
                    str(root),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(2, fail_open_attempt.returncode)
            catalog_validation = subprocess.run(
                [
                    sys.executable,
                    str(scripts / "validate_catalog.py"),
                    str(root),
                    "--standards-profile",
                    str(profile_path),
                    "--as-of",
                    "2026-02-01T00:00:00Z",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(
                0, catalog_validation.returncode, catalog_validation.stdout
            )
            searched = subprocess.run(
                [
                    sys.executable,
                    str(scripts / "search_catalog.py"),
                    str(root),
                    "payments transaction log",
                    "--standards-profile",
                    str(profile_path),
                    "--as-of",
                    "2026-02-01T00:00:00Z",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(0, searched.returncode, searched.stderr)
            self.assertIn(URN, searched.stdout)
            (root / "catalog-index.yaml").unlink()
            generated = subprocess.run(
                [sys.executable, str(scripts / "generate_index.py"), str(root)],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(0, generated.returncode, generated.stderr)
            checked = subprocess.run(
                [
                    sys.executable,
                    str(scripts / "generate_index.py"),
                    str(root),
                    "--check",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(0, checked.returncode, checked.stderr)
            legacy = Path(directory) / "legacy.md"
            legacy.write_text("# Example\nhdfs://example-cluster/path\n", encoding="utf-8")
            output = Path(directory) / "draft"
            imported = subprocess.run(
                [
                    sys.executable,
                    str(scripts / "import_legacy_markdown.py"),
                    str(legacy),
                    "--source-id",
                    "legacy-example",
                    "--observed-at",
                    "2026-01-15T10:00:00Z",
                    "--output",
                    str(output),
                    "--write",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(0, imported.returncode, imported.stderr)
            self.assertTrue((output / "proposal.json").exists())

    def test_legacy_write_blocks_credential_like_source(self):
        scripts = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as directory:
            legacy = Path(directory) / "legacy.md"
            legacy.write_text("token=" + "x" * 24, encoding="utf-8")
            imported = subprocess.run(
                [
                    sys.executable,
                    str(scripts / "import_legacy_markdown.py"),
                    str(legacy),
                    "--source-id",
                    "legacy-sensitive",
                    "--output",
                    str(Path(directory) / "draft"),
                    "--write",
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(1, imported.returncode)
            self.assertIn("credential-like", imported.stderr)

    def test_competing_claims_require_explicit_conflicts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            create_catalog(root)
            original = json.loads(
                (root / "claims/transaction-grain.yaml").read_text()
            )
            competing = copy.deepcopy(original)
            competing["claim_id"] = "claim:competing"
            competing["value"] = "one row per fictional event"
            write(root / "claims/competing.yaml", competing)
            self.assertTrue(any("competing claims" in item for item in validate(root, None)))

    def test_schema_change_classification(self):
        old = {"fields": [{"name": "old", "native_type": "string", "nullable": True}]}
        renamed = {"fields": [{"name": "new", "native_type": "string", "nullable": True}]}
        additive = copy.deepcopy(old)
        additive["fields"].append(
            {"name": "extra", "native_type": "long", "nullable": True}
        )
        self.assertEqual("unknown", classify(old, renamed)["classification"])
        self.assertEqual("additive", classify(old, additive)["classification"])

    def test_review_transition_rules(self):
        self.assertTrue(transition_allowed("draft", "reviewed"))
        self.assertTrue(transition_allowed("accepted", "deprecated"))
        self.assertFalse(transition_allowed("draft", "accepted"))
        self.assertFalse(transition_allowed("accepted", "draft"))


if __name__ == "__main__":
    unittest.main()
