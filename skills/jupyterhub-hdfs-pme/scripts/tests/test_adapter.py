"""Offline tests for the governed HDFS/PME execution adapter."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import build_result_summary  # noqa: E402
import check_readiness  # noqa: E402
import render_pyspark  # noqa: E402
import validate_execution_spec  # noqa: E402


def canonical_hash(value: dict) -> str:
    rendered = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(rendered.encode("utf-8")).hexdigest()


def safe_handoff() -> dict:
    dataset_id = "urn:li:dataset:(urn:li:dataPlatform:hdfs,example.events,PROD)"
    schema_id = "example.events@schema:v1"
    source = {
        "dataset_id": dataset_id,
        "technical_snapshot_id": "example.events@technical:v1",
        "schema_snapshot_id": schema_id,
        "alias": "events",
        "path": "hdfs://logical-cluster/example/events",
        "partition_style": "ym_ymd",
        "encryption": "pme",
        "fields": ["event_date", "event_type"],
    }
    spec = {
        "request_type": "bounded_analysis",
        "business_question": "How many approved events occurred per day?",
        "decision_supported": "Decide whether event volume warrants investigation.",
        "grain": "day",
        "timezone": "UTC",
        "profile_name": "approved-remote-spark",
        "delivery_mode": "chat",
        "chat_row_limit": 20,
        "aggregate_only": True,
        "row_samples": False,
        "operations": ["count", "grouped_aggregate"],
        "partition_scope": [{"date": "2026-01-01"}, {"date": "2026-01-02"}],
        "sources": [source],
        "relationship_ids": [],
        "filters": [{"column": "event_type", "operator": "eq", "value": "approved"}],
        "joins": [],
        "group_by": ["event_date"],
        "aggregations": [{"function": "count", "column": "*", "alias": "event_count"}],
        "output_fields": ["event_date", "event_count"],
        "privacy_controls": ["Population aggregate only."],
    }
    query_hash = canonical_hash(spec)
    execution_request = copy.deepcopy(spec)
    execution_request.update(
        {
            "query_spec_hash": query_hash,
            "authorised_executor": "approved-remote-spark",
        }
    )
    return {
        "handoff_version": 2,
        "source_skill": "build-datahub-catalog",
        "executor_skill": "jupyter-skill",
        "catalog_plan": {
            "decision": "READY",
            "business_question": spec["business_question"],
            "grain": "day",
            "time_range": {
                "start": "2026-01-01",
                "end": "2026-01-02",
                "timezone": "UTC",
            },
        },
        "query_preview": {
            "preview_version": 1,
            "query_spec_hash": query_hash,
            "summary": {},
            "spec": spec,
        },
        "approval": {
            "approved": True,
            "approved_by": "human-reviewer",
            "approved_at": "2026-01-03T10:00:00Z",
            "approved_query_spec_hash": query_hash,
        },
        "execution_request": execution_request,
        "query_plan": {
            "business_question": spec["business_question"],
            "decision_supported": spec["decision_supported"],
            "source": "approved source",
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
                    "uses": ["select", "group_by"],
                },
                {
                    "name": "event_type",
                    "classification": "non_pii",
                    "classification_source": "accepted catalog evidence",
                    "uses": ["filter"],
                },
                {
                    "name": "event_count",
                    "classification": "non_pii",
                    "classification_source": "derived aggregate",
                    "uses": ["select", "output", "calculate"],
                },
            ],
            "filters": [
                {
                    "column": "event_type",
                    "value": "approved",
                    "value_classification": "non_pii",
                    "classification_source": "accepted value-domain evidence",
                }
            ],
            "joins": [],
            "expected_output_rows": 2,
            "max_export_rows": 100,
            "max_export_bytes": 10000,
            "output_format": "csv",
            "catalog_handoff": {
                "query_spec_hash": query_hash,
                "operations": spec["operations"],
                "delivery_mode": "chat",
                "dataset_ids": [dataset_id],
                "technical_snapshot_ids": [source["technical_snapshot_id"]],
                "schema_snapshot_ids": [schema_id],
                "relationship_ids": [],
                "source_field_bindings": [
                    {
                        "dataset_id": dataset_id,
                        "schema_snapshot_id": schema_id,
                        "field": "event_date",
                        "query_column": "event_date",
                    },
                    {
                        "dataset_id": dataset_id,
                        "schema_snapshot_id": schema_id,
                        "field": "event_type",
                        "query_column": "event_type",
                    },
                ],
            },
        },
    }


def pass_reports() -> tuple[dict, dict]:
    return (
        {"status": "PASS", "handoff_allowed": True, "findings": []},
        {"status": "PASS", "query_allowed": True, "findings": []},
    )


def load_module(name: str, path: Path):
    specification = importlib.util.spec_from_file_location(name, path)
    if specification is None or specification.loader is None:
        raise RuntimeError(f"cannot load module from {path}")
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def safe_profile() -> dict:
    return {
        "profile_name": "approved-remote-spark",
        "kernel_kind": "remote_spark",
        "source_kind": "hdfs",
        "read_only_proof": "The approved runtime identity has read-only source access.",
        "classification_source": "Approved private catalog",
        "max_query_seconds": 300,
        "max_export_rows": 100,
        "max_export_bytes": 10000,
        "cleanup_policy": "retain_shared",
        "artifact_delivery": "Approved private output directory",
    }


def safe_config() -> dict:
    return {
        "jupyterhub_base_url": "https://example.invalid",
        "jupyter_token_help_url": "https://example.invalid/jupyter-help",
        "pme_token_help_url": "https://example.invalid/pme-help",
        "spark_home": "/opt/example/spark",
        "hadoop_conf_dir": "/opt/example/hadoop",
        "logical_hdfs_cluster": "logical-cluster",
        "kms_instance_url": "https://example.invalid/kms",
        "proxy_host": "proxy.example.invalid",
        "proxy_port": 1234,
        "masking_jars": ["hdfs://logical-cluster/example/masking.jar"],
        "yarn_queue": "approved_queue",
        "s3a_region": "example-region",
        "pme_secret_mode": "connector_env",
        "remote_pme_secret_file": "",
    }


class ReadinessTests(unittest.TestCase):
    def test_connector_env_ready_without_revealing_values(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "cluster.json"
            secrets = root / "jupyterhub.env"
            config.write_text(json.dumps(safe_config()), encoding="utf-8")
            secrets.write_text(
                "JUPYTERHUB_TOKEN=example-jupyter-value\n"
                "PME_TOKEN=example-pme-value\n",
                encoding="utf-8",
            )
            os.chmod(secrets, 0o600)
            report = check_readiness.readiness(config, secrets)
            rendered = json.dumps(report)
            self.assertEqual(report["status"], "READY")
            self.assertNotIn("example-jupyter-value", rendered)
            self.assertNotIn("example-pme-value", rendered)

    def test_unsafe_secret_permissions_block(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "cluster.json"
            secrets = root / "jupyterhub.env"
            config.write_text(json.dumps(safe_config()), encoding="utf-8")
            secrets.write_text("JUPYTERHUB_TOKEN=value\n", encoding="utf-8")
            os.chmod(secrets, 0o644)
            report = check_readiness.readiness(config, secrets)
            self.assertEqual(report["status"], "BLOCKED_PERMISSIONS")

    def test_missing_jupyter_token_guides_user(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            config = root / "cluster.json"
            secrets = root / "jupyterhub.env"
            config.write_text(json.dumps(safe_config()), encoding="utf-8")
            secrets.write_text("", encoding="utf-8")
            os.chmod(secrets, stat.S_IRUSR | stat.S_IWUSR)
            report = check_readiness.readiness(config, secrets)
            self.assertEqual(report["status"], "NEED_JUPYTER_TOKEN")


class ExecutionTests(unittest.TestCase):
    def test_complete_explorer_jupyter_adapter_gate_chain(self) -> None:
        skills = SCRIPTS.parents[1]
        explorer = load_module(
            "explorer_handoff_validator",
            skills / "datahub-explorer" / "scripts" / "validate_handoff.py",
        )
        jupyter = load_module(
            "jupyter_query_validator",
            skills / "jupyter-skill" / "scripts" / "validate_query_plan.py",
        )
        handoff = safe_handoff()
        handoff_report = explorer.validate_handoff(handoff)
        query_report = jupyter.validate_plan(handoff["query_plan"], safe_profile())
        self.assertEqual(handoff_report["status"], "PASS", handoff_report)
        self.assertEqual(query_report["status"], "PASS", query_report)
        execution_report = validate_execution_spec.validate_execution(
            handoff, handoff_report, query_report
        )
        self.assertEqual(execution_report["status"], "PASS", execution_report)
        program = render_pyspark.render_program(handoff)
        compile(program, "approved-query.py", "exec")
        self.assertIn(handoff["execution_request"]["query_spec_hash"], program)

    def test_approved_aggregate_renders_exact_fields_and_partitions(self) -> None:
        handoff = safe_handoff()
        handoff_report, query_report = pass_reports()
        report = validate_execution_spec.validate_execution(
            handoff, handoff_report, query_report
        )
        self.assertEqual(report["status"], "PASS", report)
        program = render_pyspark.render_program(handoff)
        compile(program, "approved-query.py", "exec")
        self.assertIn("ym=202601/ymd=20260101", program)
        self.assertIn("ym=202601/ymd=20260102", program)
        self.assertIn("'event_date'", program)
        self.assertIn("'event_type'", program)
        self.assertIn("groupBy", program)
        self.assertIn("CHAT_RESULT=", program)
        self.assertLess(program.index("MAX_EXPORT_BYTES"), program.index(".collect()"))
        self.assertIn("estimated_csv_bytes > MAX_EXPORT_BYTES", program)
        self.assertNotIn("unapproved_field", program)
        self.assertNotIn("example-jupyter-value", program)

    def test_failed_upstream_gate_blocks_execution(self) -> None:
        handoff = safe_handoff()
        handoff_report, query_report = pass_reports()
        query_report["status"] = "BLOCKED"
        query_report["query_allowed"] = False
        report = validate_execution_spec.validate_execution(
            handoff, handoff_report, query_report
        )
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("QUERY_PLAN_NOT_APPROVED", {item["code"] for item in report["findings"]})

    def test_unbound_filter_field_blocks(self) -> None:
        handoff = safe_handoff()
        handoff["execution_request"]["filters"][0]["column"] = "unapproved_field"
        handoff_report, query_report = pass_reports()
        report = validate_execution_spec.validate_execution(
            handoff, handoff_report, query_report
        )
        self.assertIn("FILTER_FIELD_UNAPPROVED", {item["code"] for item in report["findings"]})

    def test_result_summary_contains_no_row_values(self) -> None:
        metadata = {
            "query_spec_hash": "sha256:" + ("a" * 64),
            "source_match_count": 10,
            "row_count": 2,
            "estimated_csv_bytes": 200,
            "columns": [
                {
                    "name": "event_count",
                    "classification": "non_pii",
                    "classification_source": "derived aggregate",
                }
            ],
            "null_counts": {"event_count": 0},
            "duplicate_key_count": 0,
            "domain_violation_counts": {},
            "reconciliation": {"status": "pass"},
            "freshness": {"status": "pass"},
            "is_truncated": False,
            "chat_rows": [{"event_count": 10}],
        }
        summary = build_result_summary.build_summary(metadata)
        self.assertNotIn("chat_rows", summary)
        self.assertEqual(summary["row_count"], 2)


if __name__ == "__main__":
    unittest.main()
