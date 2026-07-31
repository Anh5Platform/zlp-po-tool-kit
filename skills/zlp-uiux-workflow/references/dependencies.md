# Dependencies

## Mục lục

1. Required
2. Optional
3. One-approval bootstrap
4. Codex và Claude Code
5. Fallback policy

## 1. Required

### zlp-ticket-tool

Vai trò: Step 1, từ idea tới UXD ticket và wireframe prompt.

Nguồn canonical: `https://github.com/zlp-pd/zlp-ticket`.

Không bundle source vào plugin này cho đến khi owner xác nhận license và cách
phân phối. Cài offline/local theo hướng dẫn của repository đó.

### PO Prototype Kit (`free-local-kit`)

Default cho PO có Figma Starter/Free. PO mở canonical Design System, chọn
**Duplicate to Drafts**, rồi bấm Bridge **Hoàn tất cài đặt**. File local đó
là PO Prototype Kit. Kit chứa:

- Curated local components/component sets.
- Local text/color/effect styles hoặc variables.
- Approved icons/illustrations trong phạm vi được phép.
- `DESIGN.md`, component manifest và version metadata.

Portable release dùng canonical Design System URL và không đóng gói `.fig`.
Maintainer tạo release ZIP bằng `scripts/build_portable_bundle.py`.
Figma Free tạo và dùng local components được, nhưng không publish kit thành
cross-file library.

Release kit bắt buộc có đúng ba page để nằm trong giới hạn Starter:

1. `00 — PO KIT`: toàn bộ component/style/asset gốc.
2. `01 — OPTIONS`: mỗi project là một top-level Section.
3. `02 — CANONICAL & PROTOTYPE`: mỗi project là một top-level Section.

Bridge không tạo page thứ tư. `starterAudit` phải `READY` cùng `fontAudit`
trước khi installation được phép báo `READY`. Đọc
`references/figma-starter.md` cho giới hạn và đường vòng đã encode.

### ZaloPay PO UIUX Bridge (`free-local-kit`)

Required để PO không phải ráp UI thủ công. Source nằm tại:

```text
assets/figma-local-bridge/manifest.json
```

Canonical Design System được mở và duplicate trên Figma Web. Chỉ sau khi
bootstrap hoàn tất, PO mở bản duplicate bằng Figma Desktop và import manifest
một lần. Bridge scan component/style catalog,
sync wireframe selection, validate `option-spec` version 2, tạo option boards và
promote option được chọn. Không cần remote Figma MCP hoặc paid Figma seat.

### Local Fast Mode relay (`free-local-kit`)

Required để chuyển option-spec từ agent sang Bridge mà PO không phải mở JSON.
Server nằm tại:

```text
assets/local-wireframe-intake/server.mjs
```

Nó dùng HTTP loopback `127.0.0.1:3847`; catalog và pending option-spec được lưu
local. Node.js 18+ là runtime duy nhất; không có npm dependency. Bootstrap tự
khởi động relay và không cần restart client. MCP stdio chỉ bật bằng
`--enable-live-sync-mcp` khi PO chủ động muốn live-sync Figma. Đọc privacy
guardrails tại `references/local-wireframe-intake.md`.

### Figma MCP và official skills (`workspace-library`)

Required chỉ khi dùng live workspace libraries:

- Remote MCP endpoint: `https://mcp.figma.com/mcp`
- `figma-use`
- `figma-generate-design`

Remote MCP được khai báo trong `.mcp.json`, nhưng người dùng vẫn phải OAuth và
có seat/quyền file/library phù hợp.

## 2. Optional

### Google Stitch

Dùng để tạo static wireframe và state library. Không yêu cầu Stitch nối
prototype ở Stage 2–3 và không dùng Stitch output làm bằng chứng design-system
compliance.

### Google Labs Stitch Skills

Repository: `https://github.com/google-labs-code/stitch-skills`

Useful skills:

- `stitch::generate-design`
- `stitch::manage-design-system`
- `enhance-prompt`

Đây là optional accelerator. `DESIGN.md` không thay thế private Figma component
library.

## 3. One-approval bootstrap

Dry-run không đổi máy:

```bash
python3 scripts/bootstrap.py --client auto
```

Sau khi PO approve một lần:

```bash
python3 scripts/bootstrap.py --client auto --apply --open --readiness-confirmed
```

Nếu Library Owner phát `.fig` riêng:

```bash
python3 scripts/bootstrap.py --client auto --kit-path "<approved-kit.fig>" \
  --apply --open
```

Bootstrap zero-dependency và idempotent: copy Bridge/relay/skill vào
`~/.zlp-uiux-workflow/runtime`, khởi động relay và reveal manifest. Nó không
đọc credential, không tải network, không sửa undocumented Figma state và không
cấu hình MCP mặc định.

Figma Desktop chỉ xuất hiện ở bước Bridge, không phải readiness đầu tiên.
Bootstrap copy nguyên plugin vào thư mục dễ thấy
`~/Desktop/ZaloPay UIUX Bridge Plugin`. Nếu client có computer-use và PO
approve, agent tự điều khiển Figma Desktop để import manifest. Figma MCP và
plugin khác không thể tự cài local development plugin vì Figma không có API
cho thao tác này. Nếu không có computer-use, PO làm một lần:
**Plugins → Development → Import plugin from manifest…** rồi chọn
`Desktop/ZaloPay UIUX Bridge Plugin/manifest.json`, sau đó bấm
**Hoàn tất cài đặt**. Bridge tự chuẩn hóa kit, scan catalog, audit font và chạy
Aha demo. Agent kiểm tra bằng `scripts/installation_status.py` và chỉ bắt đầu
project khi status là `READY`.

Tại CTA import manifest, agent phải render/attach
`assets/onboarding/import-bridge-plugin-menu.png` trong cùng câu trả lời để PO
nhìn được vị trí **Plugins → Development**.

Agent hướng dẫn dưới dạng wizard một CTA mỗi lượt. Không in checklist và không
tuyên bố có popup tùy biến. Dùng control/approval native chỉ khi client thực sự
cung cấp; nếu không, dùng một hyperlink Markdown và chờ xác nhận.
Với Design System, agent ưu tiên tự mở internal browser. Stitch chỉ được mở ở
Stage 2; Apple Fonts chỉ được mở nếu Bridge báo thiếu font.
Chỉ xác nhận đã mở khi browser tool trả visible tab và đúng URL. Shell `open`,
`start` hoặc `xdg-open` không đủ evidence; nếu không xác minh được tab, agent
hiện hyperlink ngay.

## 4. Codex và Claude Code

- Codex và Claude Code: bootstrap cài skill/runtime và chạy relay; không cần
  restart.
- Chỉ khi bật live-sync nâng cao, chạy bootstrap với
  `--enable-live-sync-mcp`, chọn client và restart client nếu client yêu cầu.
- Claude/Codex environment không expose CLI hoặc thiếu Node.js: bootstrap báo
  `PARTIAL`; installation chưa hoàn tất vì agent không kiểm chứng được gate
  `READY`. Setup report phải hướng dẫn đúng dependency còn thiếu.
- Nếu cả hai CLI cùng có, dùng `--client codex` hoặc `--client claude` để chọn
  rõ. Không cài remote Figma MCP trong `free-local-kit`.
- Cài `zlp-ticket-tool` local riêng nếu Stage 1 cần discovery.

## 5. Fallback policy

- Stitch output mặc định là attached ZIP; không cần Stitch connector.
- ZIP thiếu/hỏng: tải lại từ **More → Download**; không chuyển thẳng sang URL.
- Figma Free không có Remote MCP write: dùng local kit + Local Bridge.
- Figma Free không có team library hoặc Dev Mode: giữ component trong cùng file
  và xuất `09-dev-handoff.md`/spec từ artifact workflow.
- Không dùng variable conditions/expressions trong prototype Starter; Bridge chỉ
  nối interaction cơ bản từ graph đã approve.
- Không có Fast Mode relay: tự chạy lại bootstrap; Bridge vẫn có manual JSON
  trong phần Advanced nhưng đây không phải đường mặc định.
- Không có Local Bridge: agent có thể hoàn thành audit/mapping/spec nhưng không
  yêu cầu PO ráp từng component. Tự chạy bootstrap trước khi báo blocker.
- Không có zlp-ticket-tool: có thể bắt đầu ở Step 2 nếu PO đã cung cấp approved
  brief/ticket.
- Local Figma bridge là execution path của `free-local-kit`; bridge phải hỗ trợ
  local component/style lookup, không chỉ published keys.
