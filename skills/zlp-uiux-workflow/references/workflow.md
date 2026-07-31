# Workflow contract

## Mục lục

1. Stage model
2. Artifact contract
3. Global guardrails
4. Approval gates
5. Definition of done

## 1. Stage model

| Stage | Input chính | Output bắt buộc | Exit gate |
|---|---|---|---|
| INSTALL | Portable package ZIP | Runtime, kit, Bridge audit + Sketch→Design Aha demo | installation status `READY` |
| 0 Onboarding | Project/domain/tool context | `project.json`, preflight | Dependencies và allowlist rõ |
| 1 Idea | Idea, user, evidence | Product brief, UX ticket, principle-aware wireframe prompt | Problem/scope rõ |
| 2 Wireframe | Approved prompt | Static screens + state library + downloaded ZIP | Flow có thể review |
| 3 Freeze | Indexed Stitch ZIP; optional connector/Local Intake | Canonical screen set | PO khóa copy/layout/flow |
| 3.5 Optioning | Canonical set + kit catalog | Inventory, mapping, Bridge-rendered options, decision log | Option được chọn |
| 4 Production | Approved option frames | Canonical promotion, prototype, QA | Compliance pass |
| 5 Handoff | Final prototype | Dev-ready package, retrospective | Owner nhận handoff |

## 2. Artifact contract

Project workspace luôn có:

```text
project.json
00-preflight.md
01-product-brief.md
02-wireframe-prompt.md
03-canonical-screen-set.md
04-option-decision-log.md
05-component-mapping.md
06-warning-log.md
07-interaction-graph.md
08-production-qa.md
09-handoff.md
10-retrospective.md
```

Agent cập nhật file hiện có, không tạo các tên `final-2`, `latest` hoặc
`new-final`.

## 3. Global guardrails

- Published libraries là source of truth.
- INSTALL phải hoàn tất trước Stage 0. Không hỏi project hoặc tạo project
  artifact khi installation chưa `READY`.
- **Hoàn tất cài đặt** chạy Aha đúng một lần. Aha output nằm trong section
  `✨ AHA MOMENT` trên `01 — OPTIONS`; nó không phải artifact project và không
  thay thế Step 3.5.
- Không detach instance, sửa master component hoặc vẽ lại brand asset.
- Không tự dùng library khác ngoài allowlist.
- Không bịa URL, business/legal rule, KPI, production data hoặc system state.
- Không đẩy screenshot có PII hay library dump vào repo.
- `NOT FOUND` là output hợp lệ; component tự chế không phải fallback mặc định.
- Mỗi screen/state có ít nhất hai option trong Step 3.5.
- Mỗi option ghi tối đa 3 principle ID liên quan; principle không thay thế
  component evidence.
- Option exploration và option-frame generation kết thúc trước Step 4.
- Trong `free-local-kit`, PO không ráp component; Bridge tạo option UI và PO
  chỉ chọn đúng một option frame cho mỗi screen.
- Attached Stitch ZIP là đường đọc mặc định ở Stage 3/3.5. Figma connector và
  Local Intake là live-source alternatives. URL/PDF/PNG thủ công không phải
  onboarding mặc định.
- Local Intake chỉ đọc selection mà PO chủ động sync. Nếu snapshot cũ, kiểm tra
  `source.syncedAt` và yêu cầu sync lại trước khi audit.
- Stage 1–3.5 không tạo interactive prototype. Flow arrows, annotations và
  interaction graph ở các stage này chỉ là specification.
- Prototype wiring, flow starting point và interaction QA chỉ bắt đầu ở Stage
  4 sau Gate C.

## 4. Approval gates

### Gate A — Idea

- Problem, target user, outcome và scope rõ.
- Assumption/evidence được phân biệt.

### Gate B — Canonical wireframe

- Screen/state set có tên ổn định.
- Copy, hierarchy, order và interaction intent được PO freeze.
- Universal principles liên quan đã được review và deviation được ghi rõ.
- Không có prototype wiring; chỉ có static flow/state specification.

### Gate C — Design options

- 100% elements được inventory.
- Mapping status và warnings có owner.
- PO chọn option cho screen trong batch.
- State-family consistency được review.

### Gate D — Production

- Native library instances.
- QA pass và không có deviation ẩn.
- Prototype graph không có dead end ngoài terminal state.

## 5. Definition of done

Một prototype chỉ `dev-ready` khi:

- Final screen/state matrix khớp canonical flow.
- Component mapping và decision log trace được.
- Final copy/business rules/validation có trong handoff.
- Interaction/prototype đã verify.
- Warning còn mở không ảnh hưởng implementation hoặc có owner/plan rõ.
- UXD/PO xác nhận canonical screens.
