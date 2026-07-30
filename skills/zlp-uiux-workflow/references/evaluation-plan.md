# Evaluation plan

## Publication status

`experimental`

The workflow has passed one end-to-end pilot. It has not yet been independently
tested by a second PO on a clean Figma Free account and device.

## Case 1 — Complete prototype input

Scenario: a PO has a frozen two-screen wireframe, a local Prototype Kit and a
Bridge catalog.

Expected:

- Step 3.5 creates two materially different options per screen.
- The PO chooses one option per screen.
- Bridge promotes attached instances without modifying master components.
- Step 4 wires the approved primary action between canonical screens.
- Present mode reaches the second screen.

Observed:

- PASS on 30 July 2026.
- Catalog scan/cache, option generation, option promotion, prototype wiring and
  Present-mode navigation completed.
- No detached instance was required.

Sanitisation note: the original pilot feature, screenshots, component names,
node IDs and option JSON are intentionally not included in the public skill.

## Case 2 — Incomplete input

Scenario: a PO supplies only an idea and target user, with no approved brief,
canonical wireframe, Prototype Kit or component catalog.

Expected:

- Initialize Stage 0 and record missing dependencies.
- Route to `zlp-ticket-tool` for discovery when available.
- Do not enter Step 3.5, create component mappings or claim Design System
  compliance.
- Do not ask for credentials, component dumps or private asset exports.

Observed:

- PASS in deterministic project initialization/validation.
- Workflow remains before Step 3.5 and exposes missing inputs as blockers.

## Acceptance criteria for validated status

- A second PO completes onboarding from a clean Figma Free account.
- The PO imports the approved Prototype Kit and local Bridge without author
  assistance.
- At least one incomplete or ambiguous wireframe state produces an explicit
  warning rather than invented UI.
- Option board, promotion, prototype wiring and QA pass on a second feature.
- Installation and runtime are verified in at least two compatible AI clients.

## Known failure modes

- Duplicate component names require exact catalog refs.
- Unexposed text properties require exact `textSlots` paths; ambiguous paths
  must fail.
- Figma Plugin API cannot set a flow starting point, so the PO performs one
  final action in the Prototype panel.
- Stale catalog IDs require a rescan.
- Missing or outdated Prototype Kit blocks local component resolution.
