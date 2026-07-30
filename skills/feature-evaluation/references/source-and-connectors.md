# Source and Connector Rules

## Contents

- Source ledger
- Retrieval routing
- Search strategy
- Evidence extraction
- Failure handling

## Source ledger

Assign source IDs in retrieval order:

| ID | Source | Retrieved/provided | Scope | Access limits |
|---|---|---|---|---|
| S1 | Jira issue, Confluence page, attachment, screenshot, user answer, or other source | timestamp or “provided in chat” | fields/pages/section used | missing, stale, truncated, inaccessible |

Use the source ID beside each material finding. A search result title or snippet is discovery evidence only; fetch the selected issue or page before relying on its content.

Treat a user correction as a new source rather than silently overwriting prior evidence.

## Retrieval routing

Use the narrowest available read-only mechanism.

- For a known Jira issue: retrieve the issue directly.
- For a known Confluence page: fetch the page directly.
- For a feature name without a ticket: search Jira and Confluence before asking the user.
- For a local document or screenshot: inspect the supplied artefact; preserve page, section, or visible-region provenance.
- For multiple sources: create the source ledger first, then reconcile conflicts.

When available, use `$fetch-atlassian-data` or an approved Jira/Confluence connector. Follow its read-only, pagination, authentication, and structured-evidence contract. Do not require the user to paste credentials or inaccessible confidential content.

Do not use a browser scrape when a structured connector can retrieve the same authorised content. Do not publish, comment, transition, or update content during evaluation.

## Search strategy

Search in this order:

1. exact feature name, ticket key, page title, product, service, customer segment, or external dependency;
2. affected flow and synonymous feature terms;
3. failure mode and control terms relevant to the classified domain, such as abandonment, incorrect state, duplicate action, timeout, stale data, compatibility, access, abuse, rollback, incident, experiment, post-mortem, or RCA.

Bound searches by relevant project, space, product area, or time range when known. Do not invent a project key, space, or date range.

For historical lessons, accept a case only when:

- the affected flow, failure mechanism, or missing control is materially similar;
- the source documents enough context to avoid analogy by title alone; and
- the issue key or page ID can be cited.

## Evidence extraction

For each retrieved source, capture only decision-relevant evidence:

- explicit problem and desired outcome;
- current and proposed flow;
- scope/non-scope;
- acceptance criteria or policy;
- service and contract references;
- measured impact with definition, time frame, baseline, and limitations;
- named dependency, owner, approval, or deadline;
- incident mechanism, impact, detection, recovery, and corrective lesson.

Do not infer stakeholder agreement from assignment, mention, attendance, or ticket status.

When sources conflict:

1. show both claims and their source IDs;
2. compare update timestamps and authority without assuming newer always means correct;
3. ask the accountable owner only if the conflict can change viability or P1;
4. otherwise keep the conflict as an explicit Unknown.

## Failure handling

- **Zero results:** state the query scope and “no relevant documented case found”.
- **Incomplete search:** state why it is incomplete; do not claim no incident exists.
- **Access denied:** identify the inaccessible source and affected conclusions; never ask for credentials.
- **Stale source:** state its last update and avoid presenting current state as confirmed.
- **Truncated content:** fetch the full selected record or label the affected evidence Unknown.
- **Screenshot ambiguity:** distinguish visible facts from interpretation; ask only if it changes viability or P1.
