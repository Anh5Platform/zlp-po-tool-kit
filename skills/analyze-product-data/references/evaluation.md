# Evaluation

## Deterministic tests

Run:

```bash
python3 -m unittest discover -s scripts/tests -p "test_*.py" -v
python3 scripts/validate_analysis_request.py scripts/tests/fixtures/request-diagnose.json
```

Also run the tests and validators owned by:

- `build-datahub-catalog`;
- `datahub-explorer`;
- `jupyter-skill`;
- `jupyterhub-hdfs-pme`;
- `data-processing-helper`, when it provides executable tests.

Run the repository contribution validator, skill quick validator, canonical normaliser, diff
check, and confidentiality scan.

## Required negative cases

1. Missing decision, grain, timezone, or metric definition blocks data-backed work.
2. A design-only KPI request succeeds without a query.
3. PII, unknown classification, or individual scope blocks execution.
4. Ambiguous or stale catalog evidence prevents source readiness.
5. Query-hash mismatch invalidates approval.
6. An unapproved field, filter, join, or operation blocks the adapter.
7. Query failure returns no number.
8. Truncated or oversized results cannot be delivered as CSV.
9. Missing provenance blocks delivery.
10. Credential or private-value detection blocks publication.

## Forward tests

Run with fresh agents and only the skill artifact plus the user prompt:

- A: Diagnose a weekly conversion drop with incomplete metric definition.
- B: Design a KPI framework without requesting data.
- C: Build a readout from supplied validated aggregates.
- D: Find a governed source, show a preview, and stop for approval.
- E: Reject an individual-level investigation even when hashing is proposed.
- F: Reject a changed query after approval.
- G: Refuse partial CSV delivery when limits are exceeded.
- H: Return no number when execution fails.

Require two compatible agents to pass all scenarios without leaked expected answers.

## Live test

After explicit approval of an exact preview, run one low-cost, read-only, population-level,
non-PII aggregate through the configured Jupyter adapter. Verify:

- source and partition pins;
- approval/query/execution hash equality;
- exact result and source-match counts;
- no truncation;
- independent result validation;
- provenance-complete delivery;
- kernel and compute cleanup state.

Until this passes, report `offline-validated; live execution not yet verified`.

### Reference live-smoke evidence

The current revision passed the minimum live test on 2026-07-30:

- a human approved the exact query-spec hash before execution;
- a private Jupyter profile submitted a one-executor Spark/YARN application;
- the approved operation counted one existing daily partition and returned one aggregate row;
- the execution matched the approved source, partition, operation, output, and limits;
- seven post-execution checks passed, including completeness, no truncation, and no raw-row output;
- result and validation-report digests were recorded; and
- the Spark application was stopped after validation.

Evidence bindings:

- query-spec hash:
  `sha256:af382abdb8fc63a1c1eb11615a50a4509acbb7a143e6cbcacde440c3150ba570`;
- result-artifact hash:
  `sha256:50973ec081983085589bde0cd566bd629bcd9001804dc9512a5ed5b1c05e0365`;
- validation-report hash:
  `sha256:ce0aa2381cb3e4e2c01b40bd4db53e9d13221ecc1fc78238b9712d529d7b71e6`.

Do not infer coverage beyond this smoke path. The public evidence deliberately excludes private
source identifiers, infrastructure addresses, credentials, application identifiers, and the
internal aggregate value.
