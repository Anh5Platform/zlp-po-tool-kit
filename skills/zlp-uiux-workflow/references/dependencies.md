# Dependencies

## Mục lục

1. Required
2. Optional
3. Codex setup
4. Claude Code setup
5. Fallback policy

## 1. Required

### zlp-ticket-tool

Vai trò: Step 1, từ idea tới UXD ticket và wireframe prompt.

Nguồn canonical: `https://github.com/zlp-pd/zlp-ticket`.

Không bundle source vào plugin này cho đến khi owner xác nhận license và cách
phân phối. Cài offline/local theo hướng dẫn của repository đó.

### PO Prototype Kit (`free-local-kit`)

Default cho PO có Figma Free. Kit phải do Library Owner phát hành và chứa:

- Curated local components/component sets.
- Local text/color/effect styles hoặc variables.
- Approved icons/illustrations trong phạm vi được phép.
- `DESIGN.md`, component manifest và version metadata.

PO duplicate/import kit vào Drafts và làm project trong một page của cùng file.
Figma Free tạo và dùng local components được, nhưng không publish kit thành
cross-file library.

### ZaloPay PO UIUX Bridge (`free-local-kit`)

Required để PO không phải ráp UI thủ công. Source nằm tại:

```text
assets/figma-local-bridge/manifest.json
```

PO import manifest trong Figma Desktop. Bridge scan component/style catalog,
sync wireframe selection, validate `option-spec` version 2, tạo option boards và
promote option được chọn. Không cần remote Figma MCP hoặc paid Figma seat.

### Local Wireframe Intake (`free-local-kit`)

Required khi AI client không có official Figma connector đọc file. Server nằm
tại:

```text
assets/local-wireframe-intake/server.mjs
```

Nó dùng MCP stdio cho agent và HTTP loopback `127.0.0.1:3847` để nhận selection
từ Bridge. Node.js 18+ là runtime duy nhất; không có npm dependency. Setup:

```bash
python3 scripts/setup_local_wireframe_intake.py --client codex --apply
```

hoặc:

```bash
python3 scripts/setup_local_wireframe_intake.py --client claude --apply
```

Restart client sau setup. Đọc contract và privacy guardrails tại
`references/local-wireframe-intake.md`.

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

## 3. Codex setup

1. Cài plugin workflow này và `zlp-ticket-tool` local.
2. Với Figma Free, chạy setup Local Intake, restart Codex và import Local Bridge
   manifest; không cần authenticate Figma MCP.
3. Với Workspace mode, cài/enable official Figma plugin và authenticate MCP.
4. Restart task và invoke `$zlp-uiux-workflow`.

## 4. Claude Code setup

1. Cài plugin này từ marketplace.
2. Cài Local Intake bằng setup script và restart Claude Code.
3. Import Local Bridge manifest trong Figma Desktop.
4. Chỉ với Workspace mode, cài Figma plugin chính thức:

   ```bash
   claude plugin install figma@claude-plugins-official
   ```

5. Authenticate Figma MCP nếu dùng Workspace mode.
6. Cài `zlp-ticket-tool` như một skill local/project skill.
7. Chạy `/zalopay-uiux-workflow:onboard`.

## 5. Fallback policy

- Không có Stitch: nhận Figma frames qua connector hoặc Local Intake.
- Figma Free không có Remote MCP write: dùng local kit + Local Bridge.
- Không có Local Intake: thử official Figma connector; PDF/PNG chỉ là fallback
  cuối sau khi cả hai đường đọc đều unavailable.
- Không có Local Bridge: agent có thể hoàn thành audit/mapping/spec nhưng không
  yêu cầu PO ráp từng component và không báo option board/automation complete.
- Không có zlp-ticket-tool: có thể bắt đầu ở Step 2 nếu PO đã cung cấp approved
  brief/ticket.
- Local Figma bridge là execution path của `free-local-kit`; bridge phải hỗ trợ
  local component/style lookup, không chỉ published keys.
