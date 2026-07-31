---
name: onboard-personal-memory
description: Onboard a new user to AI-assisted product work and create safe, portable collaboration context for any compatible AI agent. Use when a user is new to the toolkit, wants to set up or refresh AI preferences, or needs to adapt their working context across Codex, Claude, ChatGPT, Copilot, or another agent.
license: MIT
---

# Onboard a New User and Create Portable AI Context

Help a new user start product work with AI safely and effectively. Produce one portable working-context profile that every toolkit skill can use; optionally prepare a safe local-integration setup plan for approved tools such as Jira, Confluence, Tableau, or data-analysis tooling. Create an agent-specific adaptation only when the user asks for one.

## First-run experience

Start with a short orientation in plain language:

1. Explain that this toolkit helps POs and PMs make better discovery and delivery decisions, not merely produce documents faster.
2. Explain that the onboarding output records durable preferences and boundaries; it does not replace product or project context.
3. State that the user should not share secrets, API keys, tokens, customer data, credentials, or confidential material during onboarding. API-key setup happens locally and privately; never ask the user to paste a secret into the conversation.
4. Offer a choice of pace: **quick start** (five minutes), **full profile** (progressive interview), or **refresh** (review an existing profile). Default to quick start if the user is unsure.

After the chosen profile flow, offer optional **integration setup** only if the user wants to connect existing local tooling or an approved service.

Do not present a long questionnaire. Ask up to three focused questions at a time, summarise what was learned, and let the user correct it before continuing.

## Interview flow

### Quick start

Ask only:

1. What product role, domain, core responsibilities, and recurring work should AI understand?
2. What ongoing outcomes or product responsibilities should AI help with over time?
3. How should AI communicate, challenge assumptions, and handle uncertainty?

Draft a minimal portable profile. Then recommend one appropriate next toolkit skill or a concrete next product action. Mark uncollected areas as unknown; do not infer them.

### Full profile

Use these rounds. Skip a round when it does not materially improve future assistance.

1. **Role and context:** responsibilities, domains, products, audience, and recurring work.
2. **Goals and outcomes:** what to improve, avoid, or optimise for.
3. **Collaboration style:** autonomy, directness, explanation depth, status updates, and when to ask first.
4. **Decision quality:** evidence standards, trade-offs, risk posture, and blind spots to challenge.
5. **Communication:** language, tone, structure, and audiences.
6. **Technical context:** tools, stack, validation expectations, and operational constraints—only when relevant.
7. **Privacy and boundaries:** durable versus contextual information, exclusions, and consent for agent-specific copies.
8. **Integrations (optional):** desired service, intended read-only job, approved local tooling, and whether to prepare a local setup plan. Record only the service name and behavioural preference; never collect credentials, tokens, private URLs, or account details.

### Refresh

Review the supplied profile section by section. Ask what has changed, what is too sensitive, what has become stale, and what is missing. Preserve user-approved content; do not silently expand a profile from past conversations.

## Classify information before writing

Label information explicitly:

- **Durable:** likely to remain useful for months and safe to reuse.
- **Contextual:** useful only for a current product, team, project, or task; keep it out of portable memory unless the user explicitly requests it.
- **Ask first:** a situation-dependent preference or high-impact action.
- **Do not store:** sensitive, private, or explicitly excluded information.

Treat the following as `Do not store` unless the user clearly authorises otherwise: credentials, authentication tokens, customer or employee data, private documents, confidential roadmaps, non-public metrics, and personal information unrelated to better AI collaboration.

Treat integration endpoints, account emails, project keys, spaces, and search results as contextual unless the user explicitly approves their reuse. They are not portable memory.

## Memory quality gate

Keep a statement in portable memory only when all of these are true:

1. It will change how the agent helps the user across multiple future tasks.
2. It is likely to remain true for at least one quarter, or the user explicitly asks to retain it.
3. The user confirmed it or it is a direct, unambiguous preference.
4. It can be written without confidential project details, personal data, credentials, or private endpoints.

Otherwise, put it in the task context or classify it as `Ask first` or `Do not store`. Consolidate duplicates, preserve the user's exact preference when sources conflict, and add a `Last confirmed` date to every reusable profile. Recommend a refresh after a role, product, tooling, or collaboration-style change, or at least once per quarter.

## Optional integration setup

Read [the integration setup guide](references/integration-setup.md) only when the user asks to connect or configure a service.

Use this flow:

1. Confirm the integration, intended job, and whether read-only access is sufficient. Ask before installing software, cloning a repository, configuring a connector, or making a network request.
2. Build a credential inventory for the selected services: intended job, non-secret variable names, token-acquisition route, minimum scope, approved local configuration target, and smallest safe readiness check. For the supported ZaloPay services, use the integration setup guide rather than inventing a configuration contract.
3. Inspect user-approved local tooling or documentation before proposing commands. Do not copy precompiled binaries or vendor tool source into a skill without an explicit dependency and maintenance decision.
4. Tell the user to create or update credentials directly in the approved local secret store or Git-ignored environment file. Never request, display, log, commit, or retain a secret value. Do not assume that a global `.env` is loaded by every connector: use the configuration target required by that connector.
5. Configure the minimum required access scope. Prefer a read-only validation call that does not retrieve broad or sensitive content; redact identifiers from any shared output.
6. Record only the integration's readiness, approved tool path, and next non-secret action in the onboarding output. If setup cannot proceed safely, provide a plan and leave the profile usable without the integration.

## Create the outputs

Read [the memory template](references/memory-template.md). Return these sections in this order:

1. **What I understood:** a concise, user-verifiable summary.
2. **Portable AI context:** a Markdown profile containing only durable, safe information.
3. **Context not stored:** contextual, ask-first, and excluded information, with reasons.
4. **Integration setup (optional):** readiness, local tool path, and next non-secret action; do not include credentials or private endpoints.
5. **Recommended starting step:** one relevant toolkit skill or product-work action that begins the user's ongoing support workflow.
6. **Optional adaptations:** create an `AGENTS.md`, ChatGPT custom-instructions version, Claude project instructions, or another requested adaptation only after the portable version is approved.

Keep the portable profile concise and behavioural. Use directives that change how an agent works, such as “State assumptions and evidence gaps”, not biography or praise.

When a user wants to maintain reusable files outside an AI client, follow `docs/USER-CONTEXT-AND-MEMORY.md`. Keep the user's `MEMORY.md` and task-specific `CONTEXT.md` private; do not create or commit either file inside this repository.

## Handoff to other toolkit skills

When another skill needs context, provide only the relevant portable sections plus the task-specific brief. Do not paste the entire profile by default. The new task must still state its goal, users, constraints, evidence, and decision; personal preferences cannot substitute for product evidence.

## Final check

Before finalising, ask the user to verify:

- what is inaccurate or missing;
- what should be removed or kept contextual;
- whether the profile is safe to reuse across their selected AI agents; and
- whether the recommended next step is the most useful action now.
