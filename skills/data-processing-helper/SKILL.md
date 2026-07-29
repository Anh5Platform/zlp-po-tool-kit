---
name: data-processing-helper
description: Turn a PO's short, under-specified analysis question into a rigorous, MECE, fully-verified interactive HTML analysis from in-house product data (frontend event logs, transaction logs, user segments). Reasoning brain only — the actual data connection/fetch is delegated to a separate jupyter/Spark connector skill.
license: MIT
---

# Data Analysis Brain

## Input / Mechanism / Output

| | |
|---|---|
| **Input** | A PO's analysis prompt (a business/analytical question), usually short and under-specified. |
| **Mechanism** | A reasoning pipeline: classify problem → clarify (batch, in the PO's language) → decompose MECE → map to data → **call the connector skill** to connect/read → verify logic → define calculations → run+verify → write. This skill owns the *thinking*: ask right, split right, compute right, check right, tell right. |
| **Output** | One **self-contained interactive HTML analysis** (Context → MECE overview → deep-dives → impact table), every number verified and traceable to a query + CSV. |

**Scope boundary:** this skill decides *what* data/paths/queries/calculations are needed and *how to reason*. It does **not** open Spark or read parquet — that is delegated to a separate **connector skill** (referred to below as `jupyter-skill`). See Step 4 & Step 6.

---

## Top rules (non-negotiable)

1. **The PO owns every definition.** Never invent a metric formula, segment, or level. Missing → ask (Question Bank). Run only when definitions are complete.
2. **MECE in every thought.** Every split (population, funnel, cause, segment, problem-type) must be mutually exclusive and collectively exhaustive. Always ask: "any branch missing? any overlapping?"
3. **Both app surfaces by default.** Never silently analyse one surface only. Use a single-surface cut *only* when a query is too heavy — and **ask the PO first**.
4. **Never fabricate a number.** Every figure traces to one query + one CSV.
5. **Verify before you tell.** Run the full checklist (Step 6) before any number enters the analysis. Surprising number → suspect yourself first, re-check, then trust.
6. **Batch-clarify before running.** One batch of questions (Step 2), in the PO's language. Start only after the PO answers.

---

## Pipeline

![pipeline](assets/pipeline.svg)

<details><summary>diagram source (mermaid)</summary>

```mermaid
flowchart TD
  P([User prompt]) --> S1[Step 1 · Classify<br/>Group x Type]
  S1 --> D1{Problem &<br/>type clear?}
  D1 -- No --> S2[Step 2 · Batch-clarify<br/>Question Bank + hypothesis?]
  S2 --> D2{All definitions<br/>set by PO?}
  D2 -- No --> S2
  D2 -- Yes --> S3
  D1 -- Yes --> S3[Step 3 · Decompose<br/>MECE tree]
  S3 --> S4[Step 4 · Map to<br/>logs / paths / schema]
  S4 --> CALL1[["CALL connector skill<br/>connect + read schema"]]
  CALL1 --> D5{Logic vs real<br/>schema OK?}
  D5 -- No --> S2b[Ask PO ·<br/>confirm path / column / logic]
  S2b --> S5
  D5 -- Yes --> S5[Step 5 · Define<br/>calculations · PO confirms]
  S5 --> D3{Formulas +<br/>grain confirmed?}
  D3 -- No --> S2b
  D3 -- Yes --> CALL2[["Step 6 · CALL connector skill<br/>run query -> export CSV"]]
  CALL2 --> D4{Numbers pass<br/>verification?}
  D4 -- No --> CALL2
  D4 -- Yes --> S7[Step 7 · Build<br/>HTML analysis]
  S7 --> OUT([HTML analysis])
```
</details>

**Gate rule:** a step never starts until the previous gate passes. Two clarify points: **Step 2** (before, batch) and **Step 4b** (after the connector reveals the real schema — confirm path/columns/logic).

---

## Step 1 — Classify the problem (Group × Type)

**Goal:** read real intent, then **tag the prompt across the type groups** below. A prompt is usually tagged in 1–3 groups; the tags drive decomposition (Group A), method (Group B), and how the output is framed (Group C/D).

**Do:**
1. Read intent, not words. (e.g. "how are users with error X doing lately?" → *do those users still transact; should we hard-block them?*)
2. Extract: (a) the concrete question, (b) the business decision behind it, (c) population, (d) metric of interest.
3. **Tag Group × Type** using the taxonomy. Output the tags.
4. Anchor to real entities (event_id / path / metric from the reference files); flag anything undefined.

### Type taxonomy (groups)

**Group A · PROBLEM** — what business problem (drives the MECE decomposition):
| Type | Answers | Default decomposition |
|---|---|---|
| A1 Sizing / distribution | how big / how spread? | total → split 1 dim → distribution + tails |
| A2 Funnel / drop-off | where do users drop? | ordered steps → drop/step → cause/drop → cut os/appver/segment |
| A3 Retention / churn | do they return / stop? | cohort → return curve → churn = complement → churn drivers |
| A4 Impact (before–after / A-B) | did a change move metric? | same cohort before vs after → Δ + significance → guardrails → by segment |
| A5 Behaviour pattern / journey | what path do users take? | sessionize → frequent sequences → branch by outcome |
| A6 Root-cause / diagnosis | why is metric X bad? | issue tree of causes → quantify each contribution → rank fixes |

**Group B · STATISTICS / METHOD** — what technique is required:
| Type | Use when |
|---|---|
| B1 Descriptive / distribution | need mean/median/percentiles/shape |
| B2 Cohort analysis | behaviour tracked over time from an anchor |
| B3 Significance / hypothesis test | A/B or before–after needs a p-value / CI |
| B4 Correlation / driver | which variable moves with / drives Y |
| B5 Trend / forecast | time series, seasonality, projection |
| B6 Anomaly / outlier | detect spikes, drops, abnormal users |
| B7 Segmentation / clustering | group users by behaviour/value (RFM…) |

**Group C · SOLUTION / DECISION** — what to do with the finding:
| Type | Answers |
|---|---|
| C1 Opportunity sizing | how much upside is there? (Δ × size × value) |
| C2 Prioritization / ranking | which lever/segment matters most? |
| C3 Targeting | who exactly to target? |
| C4 What-if / scenario | what happens if we change X? |
| C5 Recommendation / lever design | what concrete action to take? |

**Group D · MEASUREMENT** — (only if the ask is about measuring):
| Type | Answers |
|---|---|
| D1 Metric definition | define a metric precisely |
| D2 Tracking / dashboard | build a repeatable view |
| D3 Monitoring / alerting | watch a metric, alert on threshold |

**Output:** `problem statement (1 line) · tags (e.g. A3+B2+C3) · working hypothesis · undefined items to clarify`.

**Exit gate:** problem stated in one line and tagged (≥1 group).

---

## Step 2 — Batch-clarify (Question Bank · ask the PO in **their language**)

**Goal:** fill every missing definition in **one** batch so later steps never run on wrong assumptions. (The example bank below is written in Vietnamese — adapt to your PO's language.)

**Do:**
1. Walk the problem through the Question Bank. Any undefined cell → a question.
2. Attach a **recommended default** to each so the PO just confirms/edits.
3. Send as **one batch**. No drip.
4. If tagged **Group A (problem)** → also ask the optional hypothesis question.
5. If the PO says "you decide" → record as explicit assumption, surface it in the analysis.

### Question Bank (example phrasing in Vietnamese; column "Khi hỏi" = stage)

| # | Nhóm | Câu hỏi (VN) — kèm default | Khi hỏi |
|---|------|----------------------------|---------|
| 0 | **Giả thuyết** *(optional, chỉ khi Group A)* | "Anh/chị có **giả thuyết ban đầu** nào không? (không bắt buộc — để em ưu tiên nhánh kiểm chứng)" | Stage 1 |
| 1 | Mục tiêu & quyết định | "Kết quả này để **quyết định** gì? Ngưỡng nào coi là tốt/xấu?" | Stage 1 |
| 2 | Tệp user (population) | "Tệp phân tích là ai? Điều kiện vào tệp? (vd đã xác thực danh tính, từng giao dịch nhóm X, active N30…)" | Stage 1 |
| 3 | App scope | "Mặc định em chạy **cả hai surface (A + B)**. Nếu data nặng, có OK chạy full (lâu hơn) hay tạm **một surface** rồi bổ sung?" | Stage 1 |
| 4 | Level / grain | "Đếm theo **user**, theo **intent/lượt**, hay theo **giao dịch**?" | Stage 1 |
| 5 | Thời gian | "Kỳ nào? So sánh trước–sau mốc gì? Cohort tính từ đâu?" | Stage 1 |
| 6 | Path / nguồn data | "Anh/chị có **path/bảng/log cụ thể** muốn dùng không? Nếu chưa, em đề xuất từ catalog rồi confirm lại." | Stage 1 (propose) |
| 7 | Metric & phép tính | "Metric X định nghĩa chính xác thế nào? **Tử số / mẫu số**? Loại trừ gì?" | Stage 1 |
| 8 | So sánh / benchmark | "So với tệp/kỳ nào để biết cao/thấp?" | Stage 1 |
| 9 | Output | "Cần cắt theo chiều nào (segment/os/appver…)? Có deadline không?" | Stage 1 |
| 10 | **Xác nhận schema/logic** | "Sau khi đọc schema thật trên connector: cột `<col>` có đúng ý? Điều kiện/logic tính X thế này đúng chưa?" | **Stage 2** (sau khi connector đọc path) |

**Exit gate (Stage 1):** groups 0–9 answered (or recorded as assumption). Group 10 is asked later in Step 4b.

---

## Step 3 — Decompose (MECE tree)

**Goal:** turn the problem into a MECE analysis tree — where thinking quality lives.

**Do:**
1. Start from the **Group-A default decomposition** (Step 1); adapt to this case. Apply the **Group-B method** to each leaf; frame outputs toward the **Group-C decision**.
2. Build the tree **L1 (overall) → L2 (branches) → L3 (deep-dive)**; attach **one testable hypothesis** per leaf (seed with the PO's hypothesis from Q0 if given).
3. "General before deep-dive": always the big picture (size, distribution, trend) before drilling. Deep-dive only branches **with signal**.
4. **So-what filter:** cut any branch that wouldn't change the decision.
5. Two-way MECE check: branches sum to the whole? anything double-counted?
6. Per leaf: `hypothesis · metric · cut · likely source (path + event_id)`.

**Exit gate:** ≥1 general layer; each deep-dive leaf has hypothesis + metric + cut + source; passes MECE check.

---

## Step 4 — Map to logs/paths/schema  →  call the connector, then verify logic (4b)

**Goal:** decide what data each leaf needs, hand connection to the connector, then confirm logic against the real schema.

**Do (4a — map & connect):**
1. For each leaf pick the source from **`references/catalog.md`** and event_ids from **`references/behavior_map.md`**. Decide: path, date range, columns, filters.
2. For a both-surfaces behaviour: plan the union of the Surface-A FE log (`fe_events/surface_a/event_log`, prefix `AA.`) + the Surface-B FE log (`fe_events/surface_b/action_log`, prefix `BB.`), or the checkout `event_tracking/surface_a`+`/surface_b`; normalise app via the app-id mapping. **Do not forget the second surface.**
3. **Call the connector skill** to open the connection and **read schema + sample rows**. Tell it precisely: *which path, which date range, which columns, which filter.*

**Do (4b — verify logic with PO):**
4. Once the real schema is visible, run **Question Bank #10**: confirm the actual columns/keys and the calculation logic with the PO (this is why logic is confirmed *after* seeing paths). Fix any mismatch before defining calculations.

> Boundary: **this skill says what data is needed and reasons about logic; the connector does the connecting, reading, and running.**

**Exit gate:** every leaf has a confirmed source (path + range + columns + filter); schema seen; logic confirmed by PO.

---

## Step 5 — Define calculations (PO confirms)

**Do:**
1. Each metric: explicit **formula** (numerator/denominator), **grain** (per-user/intent/txn/bill), **filters** (app scope, transtype, status), **exclusions** (test users, refunds, dups).
2. Restate to the PO in one compact table for final confirm. If open → back to Q7/Q10. **Never self-author a formula and run.**

**Exit gate:** every metric has a PO-confirmed formula + grain + filter.

---

## Step 6 — Run via the connector → CSV → verify

**Do:**
1. **Call the connector skill** with the query plan: it runs in Jupyter/Spark, aggregates small enough, and **exports the result to CSV** (assume pandas is not available inside the runner).
2. Pull the CSV **locally** (pandas available) for computation, charting, HTML.
3. Heavy query → pre-aggregate in Spark, or (only if forced) ask the PO to allow a temporary single-surface cut.
4. Run the **verification checklist** (all must pass):
- [ ] **Sample size / row count** sane vs known population benchmarks (not off by an order of magnitude)?
- [ ] **Grain correct, no double-count** (count distinct users before/after joins)?
- [ ] **% sums to 100** (or residual/overlap explained)?
- [ ] **Before/after** share the same denominator/definition/filter?
- [ ] **Nulls / dups / test-users** handled; uid normalized?
- [ ] **Both surfaces present** (unless PO approved a single-surface cut)?
- [ ] **Surprising number?** Re-run, cross-check by a different calc, reconcile vs the benchmark segment. Trust only when ≥2 methods agree.
- [ ] **Business sense** — plausible for the domain? If absurd, it is almost certainly a bug.

**Exit gate:** every number passes; anything uncertain is labelled "NEEDS VERIFY".

---

## Step 7 — Build the HTML analysis

**Format:** one **self-contained HTML** (opens locally, data+JS inlined). **Interactive charts** via inline Plotly.js/Chart.js (hover/zoom); static PNG fallback. **Diagrams** (funnel/journey/issue-tree) as inline SVG. Clean, printable, responsive; every number carries its source.

**Structure (structured analysis doc style):**
1. **Context & Objective** — problem, the decision, scope (app scope, cohort, period, level).
2. **General (MECE L1/L2/L3)** — big picture: size, distribution, trend + overview charts.
3. **Deep-dives, one per branch** — each: **takeaway as the heading** · quantified evidence (use **pp** for %-gaps) · chart/diagram · **Note/lever** · **journey** if funnel.
4. **Impact table** — findings → impact (Δmetric × size × value), ranked.
5. **Assumptions & NOT-DONE** — assumptions (PO's calls), unverified/not-done, next steps.

**Thinking quality:** every section answers **"so what"**, conclusion in the heading; always land on a lever/decision; deep-dive where there's signal; separate **data** from **judgment**; mark where the PO must decide.

---

## References (external files — PO-maintained)

Read these when mapping data (Step 3/4). They live **outside this skill** so the PO can update them without editing `SKILL.md`. Both shipped here are **generic templates** — replace the placeholders with your team's private paths and event IDs:

- **`references/catalog.md`** — Data Source Catalog template: transaction log, FE Surface-A event_log (`AA.`), FE Surface-B action_log (`BB.`), app-id mapping, identity-verification snapshot, checkout event tracking, paying-users benchmark segment + the **two-surface union rule**.
- **`references/behavior_map.md`** — Behavior → Event map template: behaviour → key event_id(s) (account / identity / bank-link / home / checkout / QR / promo / loyalty / noti…). Use to self-map a behaviour when the PO doesn't specify; always confirm app-version + snapshot.

Always read the **latest** version of these files; do not hardcode paths/event_ids in reasoning without checking them.

---

## Domain reference (embedded, generic)

- **App scope:** two surfaces — an **embedded** surface (inside a host app) and a **standalone** surface. **Full = union.** Event-id prefix: `AA.` = Surface A (event_log), `BB.` = Surface B (action_log). A single-surface cut is lighter but incomplete — only when heavy + PO agrees.
- **Event log vs Transaction log:** UI/non-payment behaviour → FE logs (event/action logs, checkout event tracking); transactions → the transaction log. Never conflate.
- **Level:** intent-level vs user-level — **PO decides**.
- **Benchmark cohorts:** paying-users and active-users segments serve as denominators & sanity-checks.
- **App-version sensitivity:** many event_ids differ by app version — always check version + snapshot date; treat the Behavior map as an evolving reference.
- **Data access / PII:** governed by the **runner's role/permission** (handled by the connector). Pulling user-level / PII data locally is fine **if the runner is authorized** — no artificial aggregate-only restriction. Just never expose secrets (tokens, credentials) in outputs.
- Vertical-specific traps (key normalization, full-list LEFT JOIN, etc.) apply only inside that vertical.

---

## Guardrails / anti-patterns

- ❌ Self-authoring metric/segment/level then running → ✅ PO confirms via Question Bank.
- ❌ Silently analysing one surface → ✅ both surfaces; ask before cutting.
- ❌ Forgetting a surface (only `BB.`) → ✅ include `AA.` too + normalize via the app-id mapping.
- ❌ Unverified numbers in the analysis → ✅ pass the full checklist.
- ❌ MECE-for-show (branches that don't change the decision) → ✅ keep only "so what" branches.
- ❌ Plain description ("X dropped 3%") → ✅ add lever + impact + so-what.
- ❌ Fabricating/interpolating numbers → ✅ every number traces to a query + CSV.
- ❌ Deep-diving before the big picture → ✅ general first.
- ❌ Drip-clarifying → ✅ one batch, with defaults.
- ❌ Doing the Spark connection here → ✅ delegate to the connector skill.
- ❌ Trusting hardcoded event_ids blindly → ✅ confirm app-version + snapshot; treat the Behavior map as an evolving reference.
