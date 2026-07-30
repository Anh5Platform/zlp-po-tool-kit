# Onboarding flow

## Mục lục

1. Nguyên tắc
2. Conversation flow
3. Preflight
4. Project initialization
5. Resume

## 1. Nguyên tắc

- Hướng dẫn PO theo từng hành động, không đổ toàn bộ setup một lần.
- Hỏi tối đa ba câu mỗi lượt.
- Tự kiểm tra read-only trước khi yêu cầu PO thao tác.
- Phân biệt `required now`, `required later` và `optional`.
- Không tuyên bố tool/library connected nếu chưa kiểm chứng.

## 2. Conversation flow

### Lượt 1 — Mục tiêu

Hỏi khi chưa có:

1. Tên project và product domain.
2. Project mới từ idea hay đã có wireframe.
3. Tool muốn dùng cho wireframe.

Sau đó tóm tắt stage bắt đầu.

### Lượt 2 — Design sources

Hỏi khi cần:

1. Các UXD reference URLs đã từng bàn giao cho PO; chỉ nhận danh sách URL.
2. Wireframe URL.
3. File Figma riêng của project nếu đã có.

Không hỏi Design System URL. Package đã cấu hình canonical URL:

`https://www.figma.com/design/1GnppnFn5oz8OMn7N5SSTP/Design-Systems-Zalopay-2.0`

Với `free-local-kit`, hướng dẫn PO mở link và **Duplicate to Drafts**.

Sau đó tự xác định Figma Free/local kit hay Workspace/live library từ access
preflight. Chỉ hỏi lại khi không thể suy ra.

### Lượt 3 — Access preflight

Agent kiểm tra trước:

- `zlp-ticket-tool` discoverable.
- Với `free-local-kit`: kit imported, local components/styles available và local
  Bridge installed.
- Nếu Figma connector không đọc được wireframe: Local Wireframe Intake MCP
  available và status `READY` sau khi PO sync selection.
- Với `workspace-library`: Figma MCP tools available, URL editable và libraries
  published/available.
- Stitch MCP hoặc browser access nếu PO chọn Stitch.

Chỉ yêu cầu PO bật/cài phần thực sự thiếu.

## 3. Preflight status

Ghi từng dependency:

| Dependency | Status | Evidence | Action |
|---|---|---|---|
| zlp-ticket-tool | CONNECTED/MISSING | skill path/version | Install/update |
| Figma mode | FREE_LOCAL_KIT/WORKSPACE_LIBRARY | account/access | Select mode |
| Project file | READY/MISSING/BLOCKED | file URL | Create/duplicate |
| Design System | READY/BLOCKED | Canonical package URL | Duplicate to Drafts |
| UXD references | READY/EMPTY/BLOCKED | URL count/access | Add links or copy frames |
| PO kit | IMPORTED/OUTDATED/MISSING | version/checksum | Import/update |
| Local Intake | READY/EMPTY/MISSING | MCP status/syncedAt | Setup/restart/sync |
| Figma MCP | CONNECTED/OPTIONAL/BLOCKED | tool call | Authenticate if workspace mode |
| Live DS library | ADDED/OPTIONAL/MISSING | library list | Add only in workspace mode |
| Stitch | CONNECTED/OPTIONAL/BLOCKED | project read | Configure MCP/browser |

### Access decision

Agent phải thử theo thứ tự:

1. Official Figma connector nếu session có sẵn và đọc được node.
2. Local Wireframe Intake theo
   `references/local-wireframe-intake.md`.
3. Chỉ khi cả hai đều unavailable mới yêu cầu PDF/PNG.

Một Figma URL hợp lệ nhưng connector unavailable không phải blocker nếu Local
Intake `READY`. Nếu Intake `EMPTY`, yêu cầu đúng một hành động: chọn
frame/section và bấm **Sync selected wireframes to agent**.

## 4. Project initialization

Khi có name và domain:

```bash
python3 scripts/init_project.py \
  --name "<name>" \
  --domain "<domain>" \
  --output "<workspace-parent>"
```

`project.json` tự nhận canonical `designSystemUrl`. Agent chỉ cập nhật
`uxdReferenceUrls`, wireframe URL, library allowlist và current stage.

## 5. Resume

1. Chạy validator.
2. Đọc `project.workflow.currentStage`.
3. Kiểm tra artifact của stage trước.
4. Nếu artifact và status mâu thuẫn, báo mismatch; không tự promote.
5. Tiếp tục đúng next gate.
