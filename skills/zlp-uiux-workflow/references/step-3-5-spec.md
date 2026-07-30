# Step 3.5 specification

## Mục lục

1. Required inputs
2. Screen inventory
3. Component mapping
4. Options
5. State-family review
6. Interaction graph
7. Approval

## 1. Required inputs

- Canonical screen/state list.
- Source wireframe read through official Figma connector or Local Intake.
  Structured PDF/PNG export is fallback only when both paths are unavailable.
- Target Figma file.
- Component, icon và illustration library allowlist.
- Locked copy/business rules.
- UXD reference URL list nếu PO có; URL thuần, không metadata.

Agent tự tổng hợp precedent riêng của project từ các link UXD đã bàn giao. PO
chỉ confirm/correct bản tổng hợp. Design System hiện hành vẫn quyết định
component/style; UXD references chỉ là composition/interaction precedent.
Universal principles đã được distill trong `product-design-principles.md`;
không mở lại các source nền ở mỗi project.

## 2. Screen inventory

Với mỗi screen:

| Field | Nội dung |
|---|---|
| Screen ID/name | Stable canonical name |
| Goal | Một mục tiêu chính |
| Entry/exit | From/to |
| State family | Default/loading/success/error/... |
| Progress | Journey step, không phải frame index |
| Regions | App bar/body/footer/overlay |
| Locked content | Copy/data không được đổi |
| Visible elements | 100% inventory |

## 3. Component mapping

| Element | Status | Library | Component/variant | Properties | Confidence | Evidence | Decision |
|---|---|---|---|---|---|---|---|

Status:

- `EXACT`
- `PROBABLE`
- `NOT FOUND`
- `INVALID USAGE`
- `CONTENT ONLY`

Đánh giá semantic trước visual. Không map neutral guidance sang warning/Inform
chỉ vì component có sẵn.

Kiểm tra riêng:

- Typography/style.
- Color/spacing/radius/effect variables.
- Icon family, size, stroke/fill.
- Logo/brand asset.
- Illustration source.
- Safe area và target frame.

## 4. Options

Mỗi option có:

| Field | Yêu cầu |
|---|---|
| Name | `Sxx[A/B/C] — Direction — Treatment` |
| Intent | Direction giải quyết gì |
| Component recipe | Exact instances/variants |
| Composition | Layout đủ rõ để review |
| Differences | Khác wireframe/canonical ở đâu |
| Applied principles | Tối đa 3 principle ID và cách thể hiện |
| Trade-off | Clarity, density, effort, risk |
| Warnings | NOT FOUND/custom illustration |
| Recommendation | Chọn/không chọn và lý do |

Minimum:

- Option A giữ sát wireframe.
- Option B tạo khác biệt có chủ đích.
- Option C chỉ khi có direction hợp lệ khác.

### Free/local execution

- Input machine-readable: catalog JSON do Local Bridge scan.
- Output machine-readable: `option-spec` version 2.
- Bridge validate exact local component/style dependencies trước khi apply.
- Bridge tạo 2–3 complete option frames trực tiếp trên Figma.
- PO review/drag nguyên frame; không ráp component.
- Apply lỗi hoặc dependency `NOT FOUND` thì sửa mapping/spec, không tự tạo
  substitute.

## 5. State-family review

Kiểm tra cả family trên một hàng:

- App bar và footer anchor.
- Progress amount/treatment.
- Content preservation.
- CTA hierarchy.
- Illustration language.
- Retry/back/close behavior.

## 6. Interaction graph

| From | Trigger | Condition | To/result | Data behavior |
|---|---|---|---|---|

Bao phủ happy path, validation, loading, error, retry, permission, confirmation,
resume và external handoff.

## 7. Approval

Decision log:

| Screen/state | Option | Mapping | Warnings | PO | UXD | Status |
|---|---|---|---|---|---|---|

Allowed statuses:

- `DRAFT`
- `REVIEW`
- `APPROVED`
- `BLOCKED`
- `REJECTED`

Step 4 chỉ nhận rows `APPROVED`.
