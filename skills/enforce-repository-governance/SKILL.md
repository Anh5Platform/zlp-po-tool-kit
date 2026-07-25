---
name: enforce-repository-governance
description: Set up or audit repository contribution controls that protect the default branch and require pull requests, review, and validation before merging. Use when a maintainer wants to prevent direct changes to a shared branch or standardise contribution governance.
license: MIT
---

# Enforce Repository Governance

Protect a shared repository's default branch. Treat policy files as guidance only; verify server-side GitHub rules before claiming direct merges are blocked.

## Required inputs

Obtain the repository, its default branch, the maintainer's review policy, and whether administrators may bypass protection. Do not change GitHub rules, permissions, or bypass lists without explicit maintainer authorisation.

## Audit first

1. Inspect the current default branch, contribution guide, pull-request workflow, and GitHub ruleset or branch protection settings.
2. Identify gaps: direct push allowed, pull request not required, no review requirement, checks not required, force pushes allowed, or bypass users not documented.
3. Report the actual enforcement status separately from repository policy. A `CONTRIBUTING.md` rule does not stop a user with push permission.

## Standardise the repository

Add or update:

- `CONTRIBUTING.md` with a pull-request-only policy;
- a pull-request template that captures validation and safety evidence; and
- a pull-request workflow that validates every published skill.

Require contributors to work on a branch, open a pull request, address review, and let an authorised maintainer merge only after all required checks pass. Never merge a pull request as part of this skill unless the maintainer explicitly asks.

## Configure GitHub enforcement

Apply the [GitHub ruleset baseline](references/github-ruleset-baseline.md) to the repository's default branch. Confirm the resulting ruleset appears as active in GitHub before reporting success.

If the current user cannot administer repository rules, stop after preparing policy and configuration instructions. Do not claim that direct merges are technically prevented.

## Report

State:

```markdown
## Repository governance status

**Default branch:**
**Direct push blocked:** yes / no / unknown
**Pull request required:** yes / no / unknown
**Required approvals:**
**Required checks:**
**Force push and deletion blocked:** yes / no / unknown
**Bypass actors:** none / documented list / unknown
**Policy files updated:**
**Remaining action and owner:**
```
