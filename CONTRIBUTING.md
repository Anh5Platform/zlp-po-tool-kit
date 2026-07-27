# Contributing

Thank you for improving the toolkit. Contributions should improve a real PO/PM decision or workflow, not simply add another prompt.

## Protected branch policy

Do not push or merge directly to `main`. Create a branch, submit a pull request, obtain review, and wait for required checks to pass. Only an authorised maintainer may merge an approved pull request. See [repository governance](docs/REPOSITORY-GOVERNANCE.md) for the standard and its enforcement limits.

## Before creating a skill

Write a short issue or proposal answering:

1. Which user role and job does this support?
2. What decision becomes easier, safer, or faster?
3. What inputs are required and what is commonly missing?
4. What harm can result from a weak or overconfident output?
5. How will we test that the skill is useful?

Check the existing skill catalogue and open contribution work first to avoid duplicates.

## Skill quality checklist

A proposed skill must:

- use a dedicated directory under `skills/<skill-name>/`;
- follow the [Agent Skills standard](docs/PORTABLE-SKILL-STANDARD.md), including a `SKILL.md` whose `name` matches the directory name;
- keep all shared workflow instructions in portable Markdown; do not make the core depend on one assistant's proprietary prompt syntax, tools, or metadata;
- state the job, inputs, output, limits, and workflow;
- distinguish facts, assumptions, hypotheses, and recommendations;
- include questions that challenge solution bias and missing evidence;
- handle missing inputs safely instead of inventing them;
- avoid requesting secrets or unnecessary personal/customer data; and
- include example cases or a documented evaluation plan.

Agent-specific UI metadata is optional. Keep it in a clearly named adapter file such as `agents/openai.yaml`; it may improve discovery in one product but must not change the shared workflow.

## Review standard

Reviewers assess contributions for usefulness, clarity, evidence discipline, critical-thinking quality, safety, portability, and maintainability. A contribution may be accepted as **experimental** before it has sufficient pilot evidence to be marked **validated**.

## Development workflow

1. Create or update one focused skill.
2. Test it against at least two realistic cases, including one incomplete or ambiguous input.
3. Record observed failure modes and changes made.
4. Update the README if the public catalogue changes.
5. Submit a pull request that explains the user job, evidence from testing, and known limitations. Do not merge it yourself unless you are the authorised maintainer and the repository rules permit it.

## Conduct

Be constructive and specific. Challenge the work, not the contributor. Never add confidential product, customer, employee, or access information to examples or tests.
