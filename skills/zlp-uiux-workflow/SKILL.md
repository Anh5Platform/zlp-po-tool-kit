---
name: zlp-uiux-workflow
description: >-
  Điều phối và onboarding workflow UIUX cho PO/PM ZaloPay từ idea, UX ticket và
  wireframe tới design-system mapping, nhiều design options, Figma prototype và
  dev-ready handoff. Dùng khi người dùng muốn bắt đầu, tiếp tục, kiểm tra trạng
  thái hoặc được hướng dẫn từng bước cho một project prototype; khi họ nói
  “start UIUX project”, “onboard workflow”, “từ idea tới prototype”, “resume
  project”, “wireframe sang Figma”, hoặc chưa biết bước tiếp theo cần làm gì.
license: MIT
---

# ZaloPay UIUX Workflow

Điều phối stage, artifact và approval gate. Không nhảy từ exploration sang
production.

## Bắt đầu

1. Đọc `references/workflow.md`; với project mới đọc thêm
   `references/onboarding.md`, `references/dependencies.md` và
   `references/local-wireframe-intake.md`. Trước khi tạo wireframe prompt, đọc
   `references/product-design-principles.md`.
2. Nếu resume, đọc `project.json`, chạy `scripts/validate_project.py`, sau đó chỉ
   tiếp tục stage chưa hoàn thành. Không đọc toàn bộ thư mục project.
3. Hỏi tối đa ba câu ngắn trong một lượt. Không hỏi lại thông tin đã có.
4. Khi đủ project name và domain, chạy `scripts/init_project.py`.
5. Mặc định `free-local-kit`; chỉ dùng `workspace-library` khi PO có quyền live
   library.
6. Không hỏi Design System URL hoặc UXD-link metadata. URL canonical đã có sẵn;
   PO chỉ cung cấp `uxdReferenceUrls[]` và wireframe source.

## Required inputs và outputs

Required inputs theo stage:

- Project name, product domain và điểm bắt đầu: idea hoặc wireframe.
- Canonical wireframe/state set trước Step 3.5.
- Với `free-local-kit`: PO Prototype Kit trong file Figma, catalog JSON và
  canonical wireframe snapshot do Bridge sync tới Local Intake.
- Với `workspace-library`: quyền đọc/ghi file và live library tương ứng.
- UXD reference URLs nếu PO có design đã bàn giao trước đây.

Outputs gồm project workspace có versioned stage artifacts, option decision
log, component mapping/warnings, canonical Figma screens, prototype graph, QA
evidence và dev handoff.

## Stage router

| Stage | Việc cần làm | Skill/dependency |
|---|---|---|
| 0 | Preflight, chọn Figma mode, project config, kit/library allowlist | Skill này |
| 1 | Debate idea, UX ticket, principle-aware wireframe prompt | `zlp-ticket-tool` |
| 2 | Generate static wireframe và state library | Stitch/tool do PO chọn |
| 3 | PO chỉnh copy, layout, flow; freeze static canonical set | Skill này |
| 3.5 | Audit, component mapping, options, approval | `references/design-optioning.md` |
| 4 | Native Figma build, prototype và QA | `references/figma-production.md` |
| 5 | Handoff package và pilot retrospective | Skill này |

Dependency thiếu: báo rõ, hướng dẫn cài và chỉ tiếp tục phần độc lập.

## Context budget

Chỉ nạp artifact của stage hiện tại:

| Stage | Artifact được đọc mặc định |
|---|---|
| 0 | `project.json`, `00-preflight.md` |
| 1 | `project.json`, `01-product-brief.md`, `02-wireframe-prompt.md` |
| 2–3 | `project.json`, `02-wireframe-prompt.md`, `03-canonical-screen-set.md` |
| 3.5 | `project.json`, `03`–`07` |
| 4 | `project.json`, `04`–`08` |
| 5 | `project.json`, `08`–`10` |

- Không đọc lại artifact đã approve nếu stage hiện tại không phụ thuộc nó.
- Distill UXD references một lần vào `03-canonical-screen-set.md`. Chỉ mở lại
  link khi danh sách URL thay đổi hoặc PO yêu cầu re-audit.
- Với component catalog, không paste/nạp toàn bộ JSON vào model context. Query
  lát nhỏ bằng `scripts/query_component_catalog.py`, theo region/UI noun, tối
  đa 30 kết quả mỗi lượt.
- Mỗi spec chỉ chứa một state family hoặc tối đa 4 screens. Reuse approved
  recipe; không lặp lại mô tả dài trong prompt.
- Với wireframe snapshot, gọi `list_wireframe_screens` một lần; sau đó chỉ đọc
  outline/preview của state family đang xử lý. Không nạp toàn bộ preview.

## Quy tắc điều phối

- Lưu output vào file stage tương ứng.
- Mỗi câu trả lời kết thúc bằng `Current stage`, `Completed`, `Next action` và
  `Blockers` nếu có.
- Không coi wireframe AI hoặc `DESIGN.md` là design-system compliant.
- Không bắt đầu Step 4 khi `04-option-decision-log.md` chưa khóa option cho các
  screen trong batch.
- Stage 1–3.5 chỉ mô tả interaction intent bằng state family, annotation,
  user-flow arrow hoặc `07-interaction-graph.md`. Không tạo prototype link,
  flow starting point, overlay wiring hoặc interaction trong Figma/Stitch.
- Chỉ Stage 4 được nối và kiểm thử interactive prototype sau khi option đã
  `APPROVED`.
- Không cho phép một cảnh báo biến mất giữa các stage; chuyển nó vào
  `06-warning-log.md` cho tới khi có owner và decision.
- Không upload library dump, internal asset hoặc credential.
- Khi tool có thể mutate Figma, nêu batch sẽ thay đổi gì trước khi chạy và kiểm
  tra lại ngay sau mỗi batch.

## Stage-specific rules

- Stage 1: gọi `zlp-ticket-tool`; áp dụng universal principles liên quan vào
  prompt rồi lưu `01-product-brief.md` và `02-wireframe-prompt.md`.
- Stage 2–3: dùng ID `S01`..., tạo static frames, đặt state family cạnh nhau;
  chỉ freeze sau khi PO duyệt copy, hierarchy, order, interaction intent và
  state coverage. Không nối prototype.
- Nếu không có Figma connector, dùng Local Wireframe Intake. Không dừng ở
  Figma URL và không yêu cầu export PDF/PNG khi Intake đang `READY`.
- UXD references: distill composition, hierarchy, interaction và content
  treatment để PO duyệt. Link không đọc được thì dùng page
  `00 — UXD REFERENCES — READ ONLY`.
- Từ wireframe prompt tới Step 3.5, dùng principle ID làm universal baseline;
  không nạp lại các source Figma đã dùng để distill.
- UXD reference riêng của PO dùng để diễn giải baseline trong product context,
  không tạo thêm hệ principle song song.

## Figma mode

- `free-local-kit`: PO Duplicate canonical DS to Drafts; Bridge scan một lần,
  sync selection qua loopback Local Intake, cache catalog, resolve-on-demand và
  dựng option-spec v2 bằng local instances. Không cần Figma Workspace/MCP;
  Local Intake MCP được bundle trong package. Không suy geometry từ
  `DESIGN.md`. PO chỉ review, kéo cả frame hoặc Promote.
- `workspace-library`: kiểm tra file/library/MCP write rồi dùng official Figma
  skills với published instances.

## Stage 3.5 và 4

Step 3.5 đọc và thực hiện `references/design-optioning.md`, gồm render option
boards. Sau approval mới đọc `references/figma-production.md` để promote,
prototype và QA. Step 3.5 không nối prototype; không gộp hai pass.

## Stage 5

Lưu URLs, state matrix, mapping/warnings, copy/rules/interactions,
analytics/API/dependencies/out-of-scope vào `09-handoff.md`; ghi
`10-retrospective.md`. Chỉ `dev-ready` khi warning quan trọng đã có
owner/decision.

## Limitations và failure policy

- Skill không cấp quyền Design System, Figma seat hoặc quyền truy cập UXD
  reference.
- Package không chứa `.fig`, component dump, published key hoặc brand asset.
  PO phải lấy Prototype Kit từ nguồn được Library Owner phê duyệt.
- Bridge là Figma Development Plugin local; PO phải import manifest bằng Figma
  Desktop. Skill không tự cài plugin vào Figma.
- Local Intake setup tự khai báo MCP bằng CLI nhưng cần PO chạy lệnh với
  `--apply` và restart client; skill không âm thầm sửa cấu hình.
- Nếu catalog, canonical wireframe, component evidence hoặc approval còn thiếu,
  dừng đúng gate và ghi blocker; không suy đoán component hoặc tự chế UI.
- Step 1 phụ thuộc `zlp-ticket-tool`. Nếu thiếu nhưng brief đã được duyệt, có
  thể bắt đầu ở Step 2; nếu chưa có brief thì không giả lập discovery.
- Trạng thái publication hiện là **experimental**. Xem
  `references/evaluation-plan.md` để biết evidence và test còn thiếu.
