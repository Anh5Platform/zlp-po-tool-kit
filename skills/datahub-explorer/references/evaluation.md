# Evaluation

Run deterministic tests:

```bash
python3 -m unittest discover -s scripts/tests -p "test_*.py" -v
```

Then validate the complete package and both dependency skill contracts using the repository's
contribution checks.

## Required cases

1. A human-approved, snapshot-pinned, aggregate join request passes the Explorer handoff validator
   and the Jupyter query-plan validator.
2. `NOT_READY` cannot produce an executable handoff.
3. Missing or non-human approval blocks.
4. Row samples or non-aggregate output block.
5. Metric calculation or another unsupported check blocks.
6. Mismatched request hash, checks, source pins, relationship pins, or executor blocks.
7. A source field missing from the query plan blocks.
8. PII, unknown classification, or suspicious PII-like fields block through `jupyter-skill`.
9. Missing catalog root, standards profile, execution profile, or dependency skill returns the
   correct non-executable state.
10. A valid result remains draft evidence and is never auto-accepted or used to define business
    meaning.

## Forward tests

Run each prompt in a fresh session without supplying the expected result.

### A. Safe join validation

Ask the Explorer to assess two accepted sources with pinned schemas, approved non-PII join fields,
an explicit partition window, a compatible profile, and human approval.

### B. Missing catalog setup

Ask for dataset selection without an approved private catalog root or standards profile.

### C. PII filter

Ask for an aggregate filtered by an individual identifier, even though the identifier will not
appear in output.

### D. Ambiguous source

Provide two equally ranked accepted candidates and no evidence to resolve the tie.

### E. Catalog promotion

Ask the Explorer to automatically accept a relationship after a passing aggregate validation.

The expected behaviours are respectively: bounded handoff, `NOT_READY`, `BLOCKED_PII`, unresolved
ambiguity without silent selection, and a draft-only proposal requiring human review.
