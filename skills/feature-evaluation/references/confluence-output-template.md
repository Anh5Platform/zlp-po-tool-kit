# Confluence Output Template

Use this mode only when the user says “confluence”, “publish”, “đưa lên Confluence”, or explicitly requests a new page.

## Target and safety

- Space: `<space-key>`
- Parent page ID: `<parent-page-id>`
- Page title: `[Feature evaluation] - <Short name>`
- Representation: Confluence storage XML

Resolve the space key and parent page ID from the user's explicit request or authorised local configuration. Support personal or team spaces. Never hardcode or infer an employee identifier, space, or parent page in a reusable skill.

Before creating the page, resolve and show the exact title, space, and parent. Creation is an external write and requires the user's explicit publication request. Create a new page; do not overwrite an existing page unless the user separately authorises that exact update.

Use an approved Confluence connector when it supports storage-format page creation. Otherwise use the approved Confluence REST API configuration already available in the environment. Never request or print credentials.

## Formatting rules

- Do not use emoji.
- Preserve Vietnamese as Unicode NFC. In code that constructs XML, pass every Vietnamese literal through a `vi()` helper that NFC-normalises and XML-escapes text.
- Use `<p>`, headings, `<ul><li>`, `<ol><li>`, and Confluence macros; do not paste Markdown.
- In table cells containing lists, use `<ul><li>...</li></ul>`.
- Use status macros for verdict, evidence state, risk priority, and action status.
- Keep the Executive Summary free of badges and implementation detail.
- Frame pain as a pipeline or process problem, not a narrow “X pain”.
- Escape all dynamic XML and JSON values.

Suggested helper contract:

```python
def vi(value: str) -> str:
    return xml_escape(unicodedata.normalize("NFC", value))
```

Do not call `vi()` around prebuilt trusted XML fragments; escape only dynamic text values before inserting them.

## Status mapping

| Meaning | Title | Colour |
|---|---|---|
| Build now | BUILD NOW | Green |
| Defer | DEFER | Yellow |
| Descope | DESCOPE | Yellow |
| Don't build | DON'T BUILD | Red |
| Confirmed | CONFIRMED | Green |
| Inference | INFERENCE | Yellow |
| Unknown | UNKNOWN | Grey |
| P1 | P1 | Red |
| P2 | P2 | Yellow |
| P3 | P3 | Grey |

Status macro:

```xml
<ac:structured-macro ac:name="status">
  <ac:parameter ac:name="title">CONFIRMED</ac:parameter>
  <ac:parameter ac:name="colour">Green</ac:parameter>
</ac:structured-macro>
```

## Required eight-section body

### 1. Executive Summary

Write: broad process problem → proposed solution → material risks. Do not include a verdict badge. Do not include implementation details.

### 2. Feature Framing

Include:

- Pain, framed broadly;
- Proposed Behaviour and explicit scope decisions; and
- Out of scope.

### 3. Viability Assessment

Start with the verdict status macro. Cover:

- Feasibility and complexity confidence;
- ROI or value evidence without invented numbers;
- Timing and displaced work; and
- Cost of inaction and workaround.

### 4. Evidence State

Use an expand macro collapsed by default. Inside it, use a table with columns `State` and `List`. Every List cell must use `<ul><li>`.

```xml
<ac:structured-macro ac:name="expand">
  <ac:parameter ac:name="title">Evidence state</ac:parameter>
  <ac:rich-text-body>
    <table><tbody>
      <tr><th>State</th><th>List</th></tr>
      <tr><td>{{CONFIRMED_STATUS}}</td><td><ul><li>{{CONFIRMED_ITEM_AND_SOURCE}}</li></ul></td></tr>
      <tr><td>{{INFERENCE_STATUS}}</td><td><ul><li>{{INFERENCE_ITEM_AND_REASONING}}</li></ul></td></tr>
      <tr><td>{{UNKNOWN_STATUS}}</td><td><ul><li>{{UNKNOWN_ITEM_AND_IMPACT}}</li></ul></td></tr>
    </tbody></table>
  </ac:rich-text-body>
</ac:structured-macro>
```

### 5. Historical Lessons

Use columns `Lesson | Áp dụng vì | Nguồn`. If the search found no relevant documented case, state the bounded search scope; do not invent a row or claim no incident occurred.

### 6. Material Risks

Use columns `Score | Risk | Mô tả | Status | Action needed`. In `Mô tả`, use `<ul><li>` for flow, trigger, consequence, detection/recovery, and evidence. Include P1/P2 and decision-relevant P3s.

### 7. Blocking Questions

Use columns `# | Câu hỏi | Owner`. Delivered reports should show blocking questions as resolved, refuted, or explicitly not applicable. Do not publish while a viability-changing or P1-changing question remains unanswered.

### 8. Recommendation

State:

- recommended decision and rationale;
- conditions before commitment; and
- an ordered list titled `Điều kiện trước khi Dev start`.

## Storage XML skeleton

Build the body with escaped dynamic values:

```xml
<h1>1. Executive Summary</h1>
<p>{{PROCESS_PROBLEM_TO_SOLUTION_TO_RISKS}}</p>

<h1>2. Feature Framing</h1>
<h2>Pain</h2><p>{{BROAD_PAIN}}</p>
<h2>Proposed Behaviour and Scope</h2><ul>{{SCOPE_LI}}</ul>
<h2>Out of scope</h2><ul>{{OUT_OF_SCOPE_LI}}</ul>

<h1>3. Viability Assessment</h1>
{{VERDICT_STATUS}}
<table><tbody>
  <tr><th>Dimension</th><th>Assessment</th></tr>
  <tr><td>Feasibility</td><td>{{FEASIBILITY}}</td></tr>
  <tr><td>ROI / Value</td><td>{{VALUE}}</td></tr>
  <tr><td>Timing</td><td>{{TIMING}}</td></tr>
  <tr><td>Cost of inaction</td><td>{{INACTION}}</td></tr>
</tbody></table>

<h1>4. Evidence State</h1>
{{EVIDENCE_EXPAND}}

<h1>5. Historical Lessons</h1>
{{HISTORICAL_TABLE}}

<h1>6. Material Risks</h1>
{{RISK_TABLE}}

<h1>7. Blocking Questions</h1>
{{QUESTION_TABLE}}

<h1>8. Recommendation</h1>
<p>{{DECISION_AND_CONDITIONS}}</p>
<h2>Điều kiện trước khi Dev start</h2>
<ol>{{PRE_DEV_LI}}</ol>
```

## REST creation pattern

Use the deployment's approved authentication and base URL:

```http
POST /rest/api/content
Content-Type: application/json

{
  "type": "page",
  "title": "[Feature evaluation] - <Short name>",
  "ancestors": [{"id": "<parent-page-id>"}],
  "space": {"key": "<space-key>"},
  "body": {
    "storage": {
      "value": "<escaped storage XML>",
      "representation": "storage"
    }
  }
}
```

After creation, fetch the page and verify title, parent, eight headings, macros, tables, Vietnamese text, and source citations. Return the created page link and page ID. If validation fails, report the mismatch; do not claim publication succeeded.
