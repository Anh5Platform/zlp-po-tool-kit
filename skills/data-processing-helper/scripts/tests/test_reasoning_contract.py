"""Offline tests for the domain-neutral reasoning contract."""

from __future__ import annotations

import importlib.util
import sys
import unittest
from copy import deepcopy
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "validate_reasoning_contract.py"
SPEC = importlib.util.spec_from_file_location("reasoning_validator", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def valid_contract() -> dict:
    return {
        "contract_version": 1,
        "metric_contract": [
            {
                "id": "metric-1",
                "name": "conversion rate",
                "formula_id": "formula-1",
                "grain": "weekly cohort",
                "status": "CONFIRMED",
            }
        ],
        "mece_tree": {"branches": [{"id": "overall", "hypothesis": "The rate changed."}]},
        "formulas": [
            {
                "id": "formula-1",
                "metric_id": "metric-1",
                "expression": "successful / eligible",
                "input_grain": "attempt",
                "output_grain": "weekly cohort",
            }
        ],
        "validation_plan": [{"id": "grain", "check": "Verify uniqueness at input grain."}],
        "interpretation": None,
        "facts": [],
        "assumptions": [],
        "open_questions": [],
    }


class ReasoningContractTests(unittest.TestCase):
    def test_domain_neutral_contract_passes(self) -> None:
        self.assertEqual(MODULE.validate_contract(valid_contract())["status"], "PASS")

    def test_connector_content_blocks(self) -> None:
        contract = valid_contract()
        contract["mcp"] = "jupyter"
        self.assertEqual(MODULE.validate_contract(contract)["status"], "BLOCKED")

    def test_private_path_blocks(self) -> None:
        contract = valid_contract()
        contract["assumptions"] = ["Read hdfs://private/path"]
        self.assertEqual(MODULE.validate_contract(contract)["status"], "BLOCKED")

    def test_formula_must_bind_metric(self) -> None:
        contract = valid_contract()
        contract["formulas"][0]["metric_id"] = "missing"
        self.assertEqual(MODULE.validate_contract(contract)["status"], "BLOCKED")

    def test_interpretation_requires_validated_result(self) -> None:
        contract = valid_contract()
        contract["interpretation"] = {"validation_status": "FAILED"}
        self.assertEqual(MODULE.validate_contract(contract)["status"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
