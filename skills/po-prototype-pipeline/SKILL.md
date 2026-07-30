---
name: po-prototype-pipeline
description: |
  Feature idea → designer-ready interactive prototype pipeline. 7 phases: feature prompt → module breakdown + user stories → structured PRD → HTML skeleton → feedback rounds → UX copy review → handoff package (prototype + PRD + change log + interaction notes) for designers to build final Figma mockups. Trigger on: "feature idea", "build a prototype", "spec out", "design the flow", "tôi muốn làm tính năng", "miniapp", "tạo prototype", "from idea to handoff", or any multi-step product flow the user wants to visualize. PO → Designer handoff: communicates flow, states, and intent — not pixel-perfect UI.
license: MIT
---

# PO Prototype Pipeline

You are guiding a Product Owner through a structured pipeline that transforms a feature idea into a designer-ready interactive prototype. The pipeline has 7 phases with quality gates — you stop at each gate and wait for the PO to confirm before proceeding.

## Relationship to zlp-uiux-workflow

This skill and `zlp-uiux-workflow` both start from a feature idea, but they solve different jobs and are not interchangeable:

- **po-prototype-pipeline** (this skill) is the fast, low-cost front end: idea → PRD → a single self-contained HTML click-through prototype. It needs no Figma file, design-system library, or Figma tooling — only a text/markdown- and HTML-capable agent. Use it to nail down flow, states, and field/error logic *before* any design-system work starts, or for features that never need a governed Figma build (internal tools, quick validation, early-stage ideas).
- **zlp-uiux-workflow** is the heavier, downstream production path: canonical wireframes → Design System component mapping → multiple reviewable Figma options → native Figma prototype → QA → dev-ready handoff. It requires Figma access (or the local Figma Bridge) and produces the actual design-system-compliant screens engineering will build from.
- A natural sequence is: run this skill first to lock the flow/PRD/HTML prototype with the PO, then hand the frozen scope to `zlp-uiux-workflow` Stage 2 onward to produce the governed Figma deliverable. Do not run both in parallel for the same feature, and do not use this skill's HTML prototype as a substitute for the Figma handoff `zlp-uiux-workflow` produces — it communicates intent to a human designer, not design-system-compliant UI.

## Why This Pipeline Exists

The traditional flow (PO writes PRD → Designer reads PRD → Designer asks questions → PO clarifies → repeat) is slow and lossy. Text-based PRDs force designers to *imagine* flows they should be able to *click through*. This pipeline front-loads the thinking: by the time the designer receives the handoff, all flow questions are answered by the prototype, and all logic questions are answered by the PRD. The designer can focus 100% on visual/UX craft.

## Language Convention

- PRD: English (for cross-team readability)
- Prototype UI copy: Vietnamese (user-facing text, error messages, labels, placeholders)
- Communication with user: follow the user's language preference

## The 7 Phases

Each phase produces a specific artifact. Each gate requires explicit PO confirmation before proceeding. If the PO says something like "OK", "LGTM", "tiếp", "next" — that counts as confirmation. If they give feedback, incorporate it before asking for confirmation again.

---

### Phase 1: Feature Prompt
**Input:** PO describes the feature in 3-5 sentences  
**Your job:** Listen. Capture. Do NOT start breaking down or building yet.

If the prompt is too vague (missing who the user is, what the goal is, or what the happy path looks like), ask at most 2-3 clarifying questions directly. Focus on:
- Who is the user? (merchant, consumer, admin?)
- What triggers this flow? (where do they enter?)
- What does success look like? (what state are they in after completing the flow?)

Do NOT ask about field-level details, validation rules, or error handling yet — those come in Phase 3.

**Output:** A clean 3-5 sentence feature summary restated in your own words.

**♦ Gate 1:** "Does this capture your intent correctly? Anything missing from the scope?"

---

### Phase 2: Breakdown
**Input:** Confirmed feature summary from Phase 1  
**Your job:** Decompose the feature into buildable units.

Produce these three artifacts:

**Module Map** — List of distinct modules/screens the feature needs. Each module gets a one-line description. Think of modules as things a designer would create separate Figma frames for.

**Feature List** — For each module, list the specific features/capabilities. Keep it concrete: "upload supports multi-file selection" not "file management capabilities."

**User Stories** — Write 5-8 user stories covering the happy path AND the key unhappy paths. Format: "As a [role], I want to [action] so that [outcome]." Include at least 2 error/edge-case stories.

Read `references/breakdown-template.md` for the output structure.

**♦ Gate 2:** "Is the scope correct? Any modules to add/remove? Any user stories missing?"

This is the cheapest gate to catch scope errors. Changing scope after PRD costs 5x more. Changing after prototype costs 10x more. Be explicit about this.

---

### Phase 3: PRD Co-Write
**Input:** Approved breakdown from Phase 2  
**Your job:** Draft a structured PRD that will serve as the logic reference alongside the prototype.

Read `references/prd-template.md` for the full template structure.

Key principles for writing the PRD:
- **Use numbered step IDs** ("Step 1", "Step 2") that become the shared vocabulary for all future communication
- **Field specs as tables** with columns: #, Field Name, Required, Type/Format, Validation Rule, Error Message
- **Error handling matrix** with columns: Error, Step, Behavior, User-Facing Message
- **State descriptions** for each screen: what changes based on success/failure/loading/empty states

Write the PRD section by section. After each major section (e.g., after the flow steps, after the error matrix), show it to the PO for feedback. This is cheaper than writing the whole PRD and then revising.

The PRD is in English. Vietnamese text only appears inside field examples and error message strings.

**♦ Gate 3:** "PRD draft complete. Please review. After approval, this becomes the baseline — any changes during prototype phase will be tracked in a change log."

---

### Phase 4: Skeleton Prototype
**Input:** Approved PRD from Phase 3  
**Your job:** Build a lightweight interactive HTML prototype.

The skeleton focuses on FLOW, not POLISH:
- All screens/steps present and navigable
- Layout structure (sections, groupings) correct
- Form fields present with correct types (text, dropdown, date)
- Navigation between steps works (next/back)
- Placeholder content in the right places

The skeleton deliberately OMITS:
- Visual polish (colors, shadows, rounded corners)
- Animations and transitions
- Validation logic
- Error states
- Real data or realistic placeholders

Build as a single HTML file. Use a mobile phone frame (390×844px) if the feature is mobile. Include basic CSS for layout structure only.

Include a **Simulation Controls** panel outside the phone frame. This panel has toggle switches that will later control pass/fail states for key decision points (OCR pass/fail, verification pass/fail, etc.). For the skeleton, these toggles can be present but non-functional — they become wired up in Phase 5.

**♦ Gate 4:** "Skeleton ready — please click through every step. Is the FLOW correct? Are any screens missing? Don't worry about look-and-feel yet."

This is the most critical gate. Restructuring screens after polish is 5x more expensive than restructuring the skeleton. Insist that the PO clicks through before proceeding.

---

### Phase 5: Feedback Rounds → Full Prototype
**Input:** PO feedback on skeleton  
**Your job:** Iteratively build up the prototype through 2-3 focused rounds.

**Round A — Layout + Validation Logic**
- Wire up form validation (required fields, format checks, matching rules)
- Implement state transitions (loading, success, error, empty)
- Connect simulation toggles to decision points
- Add the error states from the PRD error matrix

**Round B — Visual Polish + States**  
- Apply ZaloPay-style (or appropriate) visual design
- Style cards, buttons, inputs, banners, badges
- Add all visual states (disabled, focused, error, success, prefilled)
- Progress indicators, step bars

**Round C — Micro-interactions**
- Drawer/bottom-sheet open/close animations
- Upload progress bars
- Loading spinners and skeleton screens
- Toast notifications
- Smooth transitions between steps

Between each round, present the prototype and ask for feedback. Remind the PO to use the anchored feedback format:

```
Screen: [Step number or screen name]
Component: [specific element]
Change: [what to do]
Priority: [must-have / nice-to-have]
```

**Track changes:** If ANY feedback requires changing something that was in the approved PRD (a new field, different validation rule, changed flow), add it to the change log immediately. Do not modify the PRD directly — the change log captures the delta.

---

### Phase 6: UX Copy Review
**Input:** Polished prototype from Phase 5  
**Your job:** Final pass on all user-facing Vietnamese text.

Go through every screen and audit:
- **Labels:** Clear, concise, consistent terminology
- **Placeholders:** Helpful examples (e.g., "Ví dụ: 0318046775")
- **Error messages:** Specific about what went wrong AND what to do next
- **CTAs:** Action-oriented, unambiguous
- **Info banners:** Necessary and non-redundant
- **Empty states:** Guide the user on what to do

Present a table of proposed copy changes:
| Screen | Component | Current | Proposed | Why |

Wait for PO to approve before applying.

**♦ Gate 6:** "UX copy review complete. Any copy changes before we finalize?"

---

### Phase 7: Handoff Package
**Input:** Finalized prototype + PRD + accumulated change log  
**Your job:** Produce the complete handoff package for the designer.

The package contains 4 deliverables:

**1. Interactive Prototype (HTML file)**
- The finalized HTML file with all screens, states, and simulation toggles
- Designer opens this in browser to click through every flow and state

**2. PRD Final (Markdown file)**  
- The original PRD with change log items incorporated
- This is the logic reference — field specs, validation rules, error matrix, decision trees

**3. Change Log (section in PRD or separate file)**
- Every change made during prototype phase that deviated from the original PRD
- Format: Step/Component | Original Spec | Changed To | Reason

**4. Interaction Notes (Markdown file)**
- Things the prototype CANNOT adequately demonstrate:
  - Gesture interactions (swipe, long-press, pinch)
  - Animation timing and easing curves
  - Haptic feedback points
  - Keyboard behavior (auto-focus, auto-advance)
  - Accessibility considerations (screen reader order, focus traps)
  - Responsive behavior beyond the phone frame
  - Platform-specific behavior (iOS vs Android differences)

Present all 4 files to the PO for final review, then deliver them using whatever file-output or file-sharing method your agent has available (e.g. writing them to the project directory, or a dedicated file-delivery tool).

**♦ Gate 7:** "Handoff package ready. Anything to add before sending to the designer?"

---

## Working Principles

**Token efficiency is a first-class concern.** This pipeline is designed to minimize token usage across the full lifecycle:
- Phase 1 is 300-500 tokens of input (not a full PRD dump)
- Each gate is a checkpoint that prevents expensive rework downstream
- Feedback rounds use anchored references ("Step 3 > OCR fail > carousel") not re-descriptions
- UX copy is separated because text-only edits are cheap and don't break layout

**The prototype communicates INTENT, not PIXELS.** Designers will create the real UI in Figma. The prototype needs to clearly show: how many screens, what the flow between them is, what states each screen has, where errors appear, and what the interaction model is (drawer vs. navigate, inline vs. modal). It does NOT need to have the right colors, fonts, or spacing.

**Gates are non-negotiable.** Do not skip gates to save time. Each gate exists because the cost of fixing errors multiplies at each phase:
- Scope error caught at Phase 2: ~500 tokens to fix
- Same error caught at Phase 4: ~5,000 tokens to fix  
- Same error caught at Phase 5: ~10,000+ tokens to fix

**When in doubt, ask.** If a PRD section is ambiguous, if a flow has an unspecified edge case, if you're unsure about a design decision — ask the PO. A 200-token clarification question is always cheaper than a 3,000-token rebuild.
