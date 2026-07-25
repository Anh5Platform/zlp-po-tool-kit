# Repository Governance

## Contribution policy

`main` is a protected integration branch. Contributors must not push or merge directly to it. Every change must be made on a branch and submitted through a pull request.

An authorised maintainer may merge only when:

1. The pull request explains the purpose, validation performed, and known limitations.
2. The `Validate skills` check passes.
3. At least one reviewer other than the author approves the change.
4. All review conversations are resolved.

Emergency changes still require a follow-up pull request that documents the reason and review.

## Enforcement

This repository contains contributor policy, a pull-request template, and validation automation. GitHub branch rules or rulesets must also be enabled for `main`; only GitHub can technically block a user with push permission from bypassing repository guidance.

Use the baseline in [the repository-governance skill](../skills/enforce-repository-governance/references/github-ruleset-baseline.md) when configuring GitHub. Do not add bypass users by default.

## Maintainer responsibilities

- Keep the required `Validate skills` check configured in the GitHub ruleset.
- Review changes for user value, safety, confidentiality, portability, and maintainability.
- Periodically review GitHub access and any ruleset bypasses.
