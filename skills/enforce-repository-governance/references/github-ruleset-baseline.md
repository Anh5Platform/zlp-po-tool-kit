# GitHub Ruleset Baseline

Apply this baseline to the repository's default branch, normally `main`.

## Target

- Target: default branch only.
- Enforcement: active, not evaluate-only.
- Bypass: none by default. If a bypass is required, document the person, reason, and review date.

## Required protections

1. Require a pull request before merging; disallow direct pushes.
2. Require at least one approving review from a person other than the author.
3. Dismiss approvals when new commits are pushed.
4. Require all review conversations to be resolved.
5. Require the `Validate skills` check to pass.
6. Block force pushes and branch deletion.

## Optional protections

- Require code-owner approval after a `CODEOWNERS` file and ownership model exist.
- Require signed commits if the team already has signing support.
- Require a linear history if the repository prefers squash or rebase merges.

Repository owners and GitHub administrators can usually alter rulesets. Controls reduce unauthorised or accidental merges; they do not replace owner accountability.
