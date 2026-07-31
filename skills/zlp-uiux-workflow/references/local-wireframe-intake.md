# Local Wireframe Intake

## Mục tiêu

Local control plane cho Fast Mode relay và đường live-sync **tùy chọn** để
Codex hoặc Claude Code đọc wireframe đã ở Figma Free. Handoff mặc định từ
Stitch vẫn là ZIP attachment. Intake gồm:

- nút Sync trong ZaloPay PO UIUX Bridge;
- HTTP relay zero-dependency chạy bằng Node.js;
- MCP stdio chỉ bật cho live-sync nâng cao;
- HTTP intake chỉ bind `127.0.0.1:3847`;
- catalog/font audit lưu local trong runtime; wireframe snapshot chỉ giữ RAM.

## Setup một lần

Yêu cầu Node.js 18+. Dùng bootstrap để cài Bridge/relay vào đường dẫn ổn định
và tự chạy relay:

```bash
python3 scripts/bootstrap.py --client auto --apply --open --readiness-confirmed
```

Không cần restart AI client. Chỉ khi PO muốn live-sync, chạy lại với
`--enable-live-sync-mcp` và làm theo yêu cầu restart của client nếu có.

## Sync từ Figma

1. Mở file project trong Figma Desktop và chạy ZaloPay PO UIUX Bridge.
2. Chọn:
   - một hay nhiều top-level screen frames; hoặc
   - một section có các screen frames trực tiếp bên trong.
3. Bấm **Check connection**. Kết quả phải là `Connected`.
4. Bấm **Sync selected wireframes to agent**.
5. Quay lại agent và yêu cầu tiếp tục.

Nếu selection có hơn 24 screens, chia theo state family. Nếu hierarchy vượt
4.000 nodes/screen, snapshot đặt `truncated=true`; agent phải yêu cầu PO tách
selection nhỏ hơn thay vì suy đoán.

## Agent read policy

Preflight theo thứ tự:

1. Nếu project có indexed Stitch ZIP, dùng ZIP trước.
2. Nếu official Figma connector đọc được node, dùng connector.
3. Nếu connector thiếu hoặc không đọc được file, gọi
   `wireframe_intake_status`.
4. Nếu status `READY`, gọi `list_wireframe_screens`.
5. Chỉ gọi `get_wireframe_screen_outline` cho screen đang audit.
6. Chỉ gọi `get_wireframe_screen_preview` khi cần visual verification.
7. Với các state liên quan, gọi `get_wireframe_state_family` cho tối đa bốn
   screens/lượt.
8. PDF/PNG attachment chỉ là fallback cuối khi ZIP, connector và Local Intake đều
   không dùng được.

Không gọi toàn bộ preview cho mọi screen. Không paste snapshot JSON vào chat.
Khi PO đổi selection hoặc chỉnh wireframe, yêu cầu Sync lại và kiểm tra
`source.syncedAt`.

## Tool contract

| Tool | Dùng khi | Output |
|---|---|---|
| `scripts/installation_status.py` | Trước mọi project | READY/SETUP_REQUIRED |
| `search_po_kit_catalog` | Stage 3.5 mapping | Tối đa 30 compact component/style records |
| `wireframe_intake_status` | Preflight/resume | READY/EMPTY, source, screen count |
| `list_wireframe_screens` | Bắt đầu Stage 3/3.5 | Compact screen metadata |
| `get_wireframe_screen_outline` | Inventory/mapping | Text, hierarchy, layout/style hints |
| `get_wireframe_screen_preview` | Visual check | Một PNG preview |
| `get_wireframe_state_family` | So sánh states | Tối đa bốn compact outlines |
| `clear_wireframe_snapshot` | PO yêu cầu xóa | Xóa snapshot trong RAM |

## Security và privacy

- HTTP server bind loopback; thiết bị khác không truy cập được.
- HTTP chỉ nhận catalog/snapshot và trả compact status; không có endpoint HTTP
  trả outline/PNG hay toàn bộ catalog.
- MCP stdio chỉ là kênh agent đọc snapshot khi live-sync được bật.
- Server chấp nhận plugin iframe origin `null` và Figma origin, từ chối origin
  khác.
- Payload tối đa 24 MiB, 24 screens và 20.000 outline nodes/screen.
- Không credential, telemetry hay cloud upload. Chỉ component catalog/font
  audit được persist local để không rescan sau restart; wireframe không persist.
- PO phải chủ động chọn frame và bấm Sync. Không auto-scan toàn file.

## Troubleshooting

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `Check connection` thất bại | Live-sync MCP chưa bật | Chạy bootstrap với `--enable-live-sync-mcp` |
| Agent báo `EMPTY` | MCP vừa restart hoặc chưa sync | Mở Bridge và Sync lại |
| `EADDRINUSE` | Có server cũ giữ cổng 3847 | Dừng process/client cũ rồi restart |
| Không thấy frame | Selection là layer con hoặc section lồng sâu | Chọn top-level frame/section trực tiếp |
| `truncated=true` | Screen quá nhiều nodes | Sync riêng screen/state nhỏ hơn |
| Preview thiếu | Node không export được | Dùng outline; PDF/PNG chỉ fallback cuối |
