# Onboarding flow

## Mục lục

1. Installation gate
2. Nguyên tắc
3. Conversation flow
4. Preflight
5. Project initialization
6. Resume

## 1. Readiness và installation gate

Khi PO attach portable ZIP, agent phải kiểm tra môi trường trước khi setup máy
và trước khi hỏi bất kỳ thông tin project nào:

1. Giải nén ZIP và đọc `START_HERE.md`, `INSTALL.json`,
   `zlp-uiux-workflow/SKILL.md`.
2. Chạy `bootstrap.py --client auto` để preview.
3. Trước mỗi bước web, thử mở URL theo thứ tự:
   internal browser có visible-tab evidence → browser hệ thống có visible-tab
   evidence → hyperlink Markdown. Không dùng exit code của shell `open`,
   `start` hoặc `xdg-open` làm evidence. Nếu không đọc lại được tab/URL, hiện
   hyperlink ngay và không nói “tab vừa mở”. Việc mở URL không thay cho xác
   nhận đăng nhập hoặc thao tác của PO.
4. Chạy wizard theo từng lượt; không liệt kê các bước còn lại:
   - CTA 1: mở
     [canonical Design System](https://www.figma.com/design/1GnppnFn5oz8OMn7N5SSTP/Design-Systems-Zalopay-2.0?m=auto)
     trên web và chọn **Duplicate to Drafts**. Chờ `Đã duplicate`.
5. Xin **một approval gộp** cho copy runtime/skill, chạy localhost Fast Mode
   relay và mở Figma resources. Không cấu hình MCP mặc định.
7. Chạy
   `bootstrap.py --client auto --apply --open --readiness-confirmed`.
7. Bootstrap tự cài skill cho Codex và Claude, khởi động relay, copy Bridge ra
   Desktop và reveal manifest. Không tự mở setup report dài.
8. Tiếp tục wizard, mỗi lượt đúng một CTA:
   - Trong bản duplicate trên Figma Web, chọn **Open in desktop app**. Nếu không
     mở được, mới đưa
     [CTA tải Figma Desktop](https://www.figma.com/downloads/).
   - Nếu client có computer-use và PO approve, tự điều khiển Figma Desktop để
     import Bridge. Không tuyên bố Figma MCP/plugin có thể tự cài plugin.
   - Nếu không có computer-use, trong Figma Desktop import development plugin
     từ `~/Desktop/ZaloPay UIUX Bridge Plugin/manifest.json`; không yêu cầu PO
     duyệt thư mục runtime. Trong chính lượt này, render/attach
     `assets/onboarding/import-bridge-plugin-menu.png` trước CTA; không tham
     chiếu tới ảnh nếu ảnh chưa hiển thị.
   - Chạy Bridge và bấm **Hoàn tất cài đặt**. Nút này tự chạy Setup 3-page,
     scan catalog, audit font và Aha demo.
9. Agent chạy `scripts/installation_status.py`. Nếu Bridge trả
   `FONT_ACTION_REQUIRED`, lúc đó mới nhận diện macOS/Windows và đưa đúng một
   CTA cài font; sau đó bấm lại **Hoàn tất cài đặt**.
10. Chỉ khi status là `READY` mới thông báo **“Cài đặt hoàn tất”** và sang
    conversation flow.

Không gọi `init_project.py`, không tạo artifact stage và không ghi blocker dự
án trong installation gate.

## 2. Nguyên tắc

- Hướng dẫn PO theo từng hành động, không đổ toàn bộ setup một lần.
- Mỗi lượt chỉ đưa một CTA tiếp theo.
- Không liệt kê checklist readiness hoặc toàn bộ onboarding trong một tin nhắn.
- Ưu tiên control/approval native khi client thực sự cung cấp; nếu không có,
  dùng đúng một hyperlink Markdown hoặc CTA văn bản. Không giả lập popup.
- Với URL web, tự mở internal browser trước; chỉ đưa link để PO tự bấm khi
  browser không trả được visible-tab evidence.
- Không viết “thẻ ở trên”, “ảnh hướng dẫn”, “file phía trên” hoặc tham chiếu
  tương tự. Dùng hyperlink đầy đủ hoặc đường dẫn local tuyệt đối trong code
  block.
- Không nói có ảnh/thẻ/attachment nếu chưa render hoặc attach trong chính câu
  trả lời.
- Hỏi tối đa ba câu mỗi lượt.
- Tự kiểm tra read-only trước khi yêu cầu PO thao tác.
- Phân biệt `required now`, `required later` và `optional`.
- Không tuyên bố tool/library connected nếu chưa kiểm chứng.
- Khi package vừa được attach/cài lần đầu, agent tự bootstrap; không chuyển
  trách nhiệm build/cài Bridge sang PO.

## 3. Conversation flow

Chỉ bắt đầu phần này sau installation `READY`.

### Lượt 1 — Mục tiêu

Hỏi khi chưa có:

1. Tên project và product domain.
2. Project mới từ idea hay đã có wireframe.
3. Tool muốn dùng cho wireframe.

Sau đó tóm tắt stage bắt đầu.

### Lượt 2 — Design sources

Hỏi khi cần:

1. Các UXD reference URLs đã từng bàn giao cho PO; chỉ nhận danh sách URL.
2. File Stitch ZIP attachment nếu wireframe đã có.
3. File Figma riêng của project nếu đã có.

Không hỏi Design System URL. Package đã cấu hình canonical URL:

`https://www.figma.com/design/1GnppnFn5oz8OMn7N5SSTP/Design-Systems-Zalopay-2.0`

PO mở canonical URL, chọn **Duplicate to Drafts**, rồi chạy Bridge
**Hoàn tất cài đặt**. Bản duplicate là PO Prototype Kit.

Sau đó tự xác định Figma Free/local kit hay Workspace/live library từ access
preflight. Chỉ hỏi lại khi không thể suy ra.

### Lượt 3 — Project access preflight

Installation không được lặp lại ở đây. Chỉ kiểm tra source và quyền thuộc
project.

Sau bootstrap, agent kiểm tra:

- `zlp-ticket-tool` discoverable.
- Với `free-local-kit`: canonical DS đã duplicate thành local PO Kit, local
  components/styles scan được, `starterAudit=READY`, `fontAudit=READY` và local
  Bridge installed. Không yêu cầu một kit khác chỉ vì
  `kitVersion=UNSTAMPED`.
- Stitch ZIP đã ingest và có `wireframe-index.json`; hoặc Local Wireframe
  Intake `READY` nếu PO chủ động chọn live-sync Figma.
- Với `workspace-library`: Figma MCP tools available, URL editable và libraries
  published/available.
- Link Stitch có thể mở; không cần Stitch MCP/browser để nhận output.

Chỉ yêu cầu PO bật/cài phần thực sự thiếu.

## 4. Preflight status

Ghi từng dependency:

| Dependency | Status | Evidence | Action |
|---|---|---|---|
| zlp-ticket-tool | CONNECTED/MISSING | skill path/version | Install/update |
| Figma mode | FREE_LOCAL_KIT/WORKSPACE_LIBRARY | account/access | Select mode |
| Project file | READY/MISSING/BLOCKED | file URL | Create/duplicate |
| Design System | READY/BLOCKED | canonical URL | Open and duplicate |
| UXD references | READY/EMPTY/BLOCKED | URL count/access | Add links or copy frames |
| PO kit | READY/OUTDATED/MISSING | catalog scan/version | Duplicate canonical DS |
| Starter audit | READY/MIGRATION_REQUIRED | đúng 3 page chuẩn | Hoàn tất cài đặt |
| Aha Moment | REQUIRED/COMPLETED | Bridge catalog status | Hoàn tất cài đặt |
| Bootstrap | READY/PARTIAL/MISSING | JSON output | Approve once/restart/import manifest |
| Wireframe ZIP | READY/EMPTY/MISSING | index path/hash | Download and attach ZIP |
| Fast Mode relay | READY/MISSING | localhost status | Bootstrap lại |
| Figma MCP | CONNECTED/OPTIONAL/BLOCKED | tool call | Authenticate if workspace mode |
| Live DS library | ADDED/OPTIONAL/MISSING | library list | Add only in workspace mode |
| Stitch | LINK_READY/OPTIONAL | canonical URL | Open, paste prompt, download ZIP |

### Access decision

Agent phải thử theo thứ tự:

1. Attached Stitch ZIP theo `references/wireframe-zip-handoff.md`.
2. Official Figma connector nếu PO đã đưa Figma URL và session đọc được node.
3. Local Wireframe Intake theo
   `references/local-wireframe-intake.md`.
4. Chỉ khi các đường trên đều unavailable mới yêu cầu PDF/PNG.

Một Figma URL hợp lệ nhưng connector unavailable không phải blocker nếu Local
Intake `READY`. Nếu Intake `EMPTY`, yêu cầu đúng một hành động: chọn
frame/section và bấm **Sync selected wireframes to agent**.

## 5. Project initialization

Khi có name và domain:

```bash
python3 scripts/init_project.py \
  --name "<name>" \
  --domain "<domain>" \
  --output "<workspace-parent>"
```

`project.json` tự nhận canonical `designSystemUrl`. Agent chỉ cập nhật
`uxdReferenceUrls`, wireframe archive/index, optional live URL, library
allowlist và current stage.

Mọi project dùng chung ba page của kit. Bridge tự tạo một top-level Section
theo tên project trên `01 — OPTIONS` và `02 — CANONICAL & PROTOTYPE`; không tạo
page riêng cho project.

## 6. Resume

1. Chạy validator.
2. Đọc `project.workflow.currentStage`.
3. Kiểm tra artifact của stage trước.
4. Nếu artifact và status mâu thuẫn, báo mismatch; không tự promote.
5. Tiếp tục đúng next gate.
