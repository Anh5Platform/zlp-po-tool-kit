# Portable Skill Standard

## Decision

ZLP PO Tool Kit publishes skills in the open [Agent Skills standard](https://agentskills.io/specification). The portable unit is a folder named after the skill, containing a `SKILL.md` file with YAML frontmatter and Markdown instructions. This is the shared source of truth for every compatible AI agent.

This standard is supported across multiple AI products, including OpenAI skills, Claude Code, and GitHub Copilot. Each product may use a different installation location or offer optional UI metadata, but the skill workflow must remain identical.

## Canonical package

```text
skills/<skill-name>/
  SKILL.md                  # required: portable metadata and workflow
  scripts/                  # optional: self-contained automation
  references/               # optional: on-demand documentation
  assets/                   # optional: templates and static resources
  agents/openai.yaml        # optional: Codex display metadata only
```

`SKILL.md` must contain:

```yaml
---
name: skill-name
description: States what the skill does and when to use it.
license: MIT
---
```

The name must be 1–64 lowercase letters, digits, and single hyphens; it must exactly match the directory name. Keep the description below 1,024 characters and make it specific enough for an agent to discover the right skill.

## Portability rules

1. Write the core workflow in plain Markdown with relative file links.
2. Describe capabilities, required inputs, checks, and outputs—not the personality or private system prompt of one AI agent.
3. State tool, network, and filesystem requirements in the body. The wider specification supports an optional `compatibility` field, but omit it here until all supported agents accept it. Provide a safe manual fallback where possible.
4. Do not put platform-specific command syntax, model names, permission controls, or hidden assumptions in the core workflow.
5. Keep optional platform metadata in an adapter file. An adapter may improve discovery or presentation but cannot contain unique workflow logic.
6. Keep scripts self-contained, document their runtime requirements, and never assume access to local secrets or a signed-in session.
7. Test the core `SKILL.md` with at least two compatible agents before marking a skill validated. Record agent-specific installation notes outside the skill package if needed.

## Installation examples

Copy the same skill folder into the target product's recognised skills location. Common project locations include:

| Agent | Common project location |
| --- | --- |
| Codex | `~/.codex/skills/<skill-name>/` or a Codex plugin |
| Claude Code | `.claude/skills/<skill-name>/` |
| GitHub Copilot / VS Code | `.github/skills/<skill-name>/`, `.claude/skills/<skill-name>/`, or `.agents/skills/<skill-name>/` |

Use each product's current documentation for installation and permission configuration. The installation path changes how a product discovers a skill; it does not change the contents of the published skill.

## Release gate

Before publication, run the toolkit contribution validator and confirm:

- the Agent Skills structure and frontmatter are valid;
- no confidential information or credentials are included;
- the skill has a clear, non-duplicative PO/PM job; and
- the core workflow is still understandable without the optional adapter files.
