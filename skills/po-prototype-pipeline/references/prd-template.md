# PRD Template

Use this structure when producing the Phase 3 PRD. Sections are ordered for readability by designers and developers. Adapt length to feature complexity — a 2-screen feature doesn't need a 10-page PRD.

---

## Document Header

```markdown
# [Feature Name] — PRD

| Field | Value |
|-------|-------|
| Owner | [PO name] |
| Version | v0.1 |
| Status | Draft / In Review / Approved |
| Release Target | [Month Year] |
| Stakeholders | PO: [name], Dev: [names], QA: [name], Design: [name] |
```

---

## 1. Summary

2-3 sentences: what this feature does, who it's for, why it matters now.

## 2. Background

### Context
What's happening in the business/market that makes this necessary?

### Why Now
What regulatory, competitive, or operational triggers drive the timeline?

### Success Metrics
How do we know this feature is working? 2-4 measurable KPIs.

## 3. Solution — User-Facing Flow

This is the core of the PRD. Each step gets its own subsection.

### Step 1: [Step Name]

**Description:** What happens in this step, in 2-3 sentences.

**UI Elements:**
| # | Element | Type | Behavior |
|---|---------|------|----------|
| 1 | [Element name] | Button / Input / Banner / etc. | What it does |

**States:**
- Default: [what user sees on first load]
- Loading: [what user sees during async operation]
- Success: [what happens on success]
- Error: [what happens on failure]

**Navigation:** Where does the user go next? What triggers navigation?

---

### Step 2: [Step Name]

*(repeat structure for each step)*

---

## 4. Field Specifications

Group fields by screen/section. This table is the definitive field reference.

### [Screen/Section Name]

| # | Field | Required | Type | Validation Rule | Error Message (Vietnamese) |
|---|-------|----------|------|-----------------|---------------------------|
| 1 | [Field name] | Yes/No | Text / Number / Date / Dropdown / etc. | [Rule description] | "[Vietnamese error text]" |

**Validation timing:** Specify when validation fires — on blur, on submit, on input (real-time).

---

## 5. Error Handling Matrix

Every error the system can produce, mapped to user experience.

| Error | Step | Trigger | System Behavior | User-Facing Message (Vietnamese) |
|-------|------|---------|-----------------|----------------------------------|
| [Error name] | Step N | [What causes it] | [Retry / Block / Fallback] | "[Vietnamese message]" |

**Retry policy:** Specify max retries, backoff strategy, and final fallback for each retryable error.

---

## 6. Validation & Business Rules

For complex validation logic that doesn't fit in the field table (matching algorithms, multi-field rules, external API validation).

### [Rule Name]
- **Input:** What data goes in
- **Process:** Step-by-step logic
- **Output:** Decision (PASS / REJECT / SOFT_PASS) with reason codes
- **Examples:** 2-3 concrete test cases showing input → output

---

## 7. Technical Notes (For Dev Reference)

Brief notes on integrations, APIs, data flow. Not a full tech spec — just enough for designers to understand constraints and for devs to know what to spec out.

- **API dependencies:** List external APIs the feature calls
- **Async operations:** Which operations are async and how long they typically take
- **Data flow:** What data moves between steps (what's persisted, what's in-memory)

---

## 8. Out of Scope

Repeat from breakdown, plus anything discovered during PRD writing.

---

## 9. Open Questions

Any unresolved decisions. Format:
- **Q:** [Question]  
- **Owner:** [Who needs to answer]
- **Impact:** [What's blocked until this is answered]
- **Default:** [What we'll do if no answer by X date]

---

## Tips for Writing a Good PRD

**Be specific about states.** Every screen has at least 4 states: default, loading, success, error. Many screens have more (empty, partial, disabled). If you don't spec them, the designer will guess — and guess wrong 50% of the time.

**Vietnamese error messages matter.** Write them in the PRD, not as an afterthought. Errors are the most emotionally charged moments in the UX. "Đã xảy ra lỗi" is useless. "Tên chủ tài khoản ngân hàng không khớp với thông tin Hộ Kinh Doanh" tells the user exactly what's wrong.

**Use examples for complex rules.** If a validation rule has edge cases (like Vietnamese name matching with diacritics), include 3-5 test case examples in the PRD. This is cheaper than explaining the rule in abstract terms and having the designer/dev misunderstand.

**Number everything.** Steps, fields, errors — all numbered. "Field #3 in Step 4 Section 2" is unambiguous. "The name field in the owner form" could refer to multiple things.
