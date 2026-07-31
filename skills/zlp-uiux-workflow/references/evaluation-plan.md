# Evaluation plan

## Publication status

`experimental`

The workflow has passed one end-to-end pilot. Second-PO attempts exposed two
onboarding failures: missing wireframe-read path and project-first dependency
checks. Local Intake plus the portable installation gate were added;
independent end-to-end re-test of the rebuilt ZIP is pending.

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

## Case 3 — Clean PO without Figma connector

Scenario: a second PO has a valid Figma URL and local Prototype Kit, but their
AI session has no browser/Figma connector.

Previous observed failure:

- Agent stopped at Stage 0 and required a manual PDF/PNG export.
- Root cause was package capability, not PO access: Bridge could write options
  but could not expose selected wireframes to the agent.
- A later attempt entered Stage 3.5 before installing kit/Bridge/MCP and asked
  the PO to assemble dependencies manually.

Expected after Local Intake update:

- Attached portable ZIP triggers installation before project questions.
- Setup script installs skill/runtime, registers bundled MCP without npm
  install, opens approved kit and reveals Bridge manifest after one approval.
- Bridge scan automatically syncs catalog/font audit; the PO does not
  download/paste catalog JSON.
- Installation chuyển sang `AHA_REQUIRED`; PO bấm một nút và nhìn thấy sketch
  xám cùng screen ZaloPay hoàn chỉnh dùng local components/styles.
- Aha demo hoàn tất mới mở khóa `uiux_installation_status=READY`.
- Agent calls `uiux_installation_status` and only starts the project at READY.
- Bridge connection check succeeds on `127.0.0.1:3847`.
- PO selects a state-family section and performs one explicit Sync.
- Agent lists screens, reads one outline and one preview without PDF/PNG.
- Agent proceeds to Stage 3/3.5 and retains normal option/approval gates.
- Restarting the AI client clears the in-memory snapshot; re-sync restores it.

Observed:

- Deterministic portable builder/bootstrap, catalog persistence/search,
  installation status, protocol, intake, origin-rejection and payload tests
  pass.
- Independent second-PO UI re-test is pending.

## Acceptance criteria for validated status

- A second PO completes onboarding from a clean Figma Free account.
- PO hiểu giá trị workflow qua before/after Aha Moment trước khi khai báo
  project đầu tiên.
- The PO imports the approved Prototype Kit and local Bridge without author
  assistance.
- The PO syncs wireframes through Local Intake without manual PDF/PNG export.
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
