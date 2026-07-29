---
name: contribute-po-toolkit-skill
description: Validate, normalise, and contribute a local Agent Skill to the ZLP PO Tool Kit GitHub repository. Use when a contributor wants to publish a new or updated PO/PM skill and needs duplicate checks, value assessment, confidentiality screening, Agent Skills-compatible formatting, and a safe branch push.
license: MIT
---

# Contribute a ZLP PO Tool Kit Skill

Prepare one local Agent Skill for contribution. Run the validation gate before changing the repository. Do not publish when a blocking issue remains.

This workflow requires a filesystem-capable agent with Python 3 and Git. Network access is required only to compare or push to GitHub.

## Required inputs

Obtain the absolute path to the local skill directory, the local clone of `zlp-po-tool-kit`, and whether this is a new skill or an update to a named existing skill.

If the contributor has not explicitly authorised an external push in the current request, prepare the branch and show the exact push command instead. Never force-push, commit or push directly to the default branch, merge a pull request, or include unrelated repository changes.

## Phase 1 — Validate

### Inspect the candidate

Run `scripts/validate_candidate.py <candidate-path>`. Treat structural failures, prohibited files, suspected secrets, and unreadable non-text files as blockers until resolved or explicitly reviewed.

For an approved binary that must be distributed with a skill, manually inspect
its provenance, metadata, contents, architecture, licence, and confidentiality.
Record its exact skill-relative path and SHA-256 digest in
`REVIEWED_BINARY_SHA256` inside `scripts/validate_candidate.py`. Never approve a
file by extension or directory alone. A changed digest must block publication
until the replacement is reviewed explicitly.

Read [validation rubric](references/validation-rubric.md). Assess the candidate against its stated user, PO/PM job, decision, inputs, outputs, limitations, and critical-thinking checks. Draft the skill README summary from this assessment; do not claim value that the skill cannot demonstrate.

### Check the current remote catalogue

From the toolkit clone, fetch the remote without changing worktree files, resolve the remote default branch, and list its `skills/` directory. Compare the candidate name, purpose, inputs, outputs, and workflow with current remote skills and the README catalogue.

- **Exact name collision:** block a new contribution. Reclassify it as an update only if the contributor confirms that intent.
- **Material overlap:** explain the overlap and require a distinct job, a merge, or an update to the existing skill.
- **No useful differentiation:** block publication. A different prompt wording is not a new skill.

### Review publication safety

Review every report from `validate_candidate.py` and manually inspect all user-provided text, references, and examples. Treat these as confidential unless clearly authorised for public release: customer data, internal product plans, employee data, credentials, private URLs, non-public metrics, source code copied from private systems, and contractual material.

Replace sensitive content with a generic or sanitised example. Do not merely redact one visible token if the surrounding context remains identifying. If authorship, licence, or permission is uncertain, stop and ask the contributor.

### Produce a validation decision

Report this before proceeding:

```markdown
## Contribution validation — <skill-name>

**Decision:** pass / revise / block
**Catalogue check:** no conflict / update required / overlap to resolve
**User and job:**
**Value proposition:**
**What makes it distinct:**
**Confidentiality review:** clear / issues fixed / blocked
**Structural review:** pass / issues
**README summary:**
**Known limitations:**
**Required changes before publishing:**
```

Only `pass` permits Phase 2.

## Phase 2 — Normalise and contribute

### Stage the canonical form

Use `scripts/normalise_candidate.py <candidate-path> --output <staging-path>`. It creates a non-destructive, publication-ready copy compatible with the [Agent Skills standard](https://agentskills.io/specification):

```text
skills/<skill-name>/
  SKILL.md
  agents/openai.yaml        # optional Codex UI adapter; never the workflow source
  scripts/                  # optional
  references/               # optional
  assets/                   # optional
```

The normaliser refuses unknown top-level files. Resolve those files rather than silently deleting them. Do not overwrite the contributor's original directory. Keep all core instructions in `SKILL.md`; agent-specific discovery or UI metadata belongs in an optional adapter and must not change the workflow.

### Make the repository change

Confirm the toolkit worktree is clean except for intentionally included files. Create a descriptive branch from the fetched default branch, for example `contribute/<skill-name>`. Copy the staged skill to `skills/<skill-name>/`.

Update `README.md` with the validated user job and value proposition. Keep it factual and concise.

Run the candidate validator again against the copied skill, then run `git diff --check` and inspect `git status --short`. Review the diff for unrelated files, sensitive content, and documentation accuracy. Stage only intentional files and create one focused commit.

### Push safely

When authorised, push the new branch with `git push -u origin contribute/<skill-name>`. Create or provide a pull request for an authorised maintainer to review. Report the branch, commit, changed files, validation result, and remaining limitations. Do not merge or publish a release unless explicitly asked and the repository rules permit it.
