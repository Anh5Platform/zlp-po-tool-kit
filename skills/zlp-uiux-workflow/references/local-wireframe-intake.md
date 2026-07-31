# Local Wireframe Intake

## Mục tiêu

Cho phép Codex hoặc Claude Code đọc wireframe trong Figma Free mà PO không cần
export PDF/PNG và agent không cần Figma connector. Intake gồm:

- nút Sync trong ZaloPay PO UIUX Bridge;
- MCP server zero-dependency chạy bằng Node.js;
- HTTP intake chỉ bind `127.0.0.1:3847`;
- snapshot chỉ giữ trong RAM.

## Setup một lần

Yêu cầu Node.js 18+ và AI client CLI.

Xem lệnh mà không thay đổi cấu hình:

```bash
python3 scripts/setup_local_wireframe_intake.py --client print
```

Codex:

```bash
python3 scripts/setup_local_wireframe_intake.py \
  --client codex \
  --apply
```

Claude Code:

```bash
python3 scripts/setup_local_wireframe_intake.py \
  --client claude \
  --apply
```

Script luôn in exact command trước khi chạy. Sau setup, restart AI client. Không
chạy trực tiếp server trong terminal song song với MCP client vì cổng sẽ bị
chiếm.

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

1. Nếu official Figma connector đọc được node, dùng connector.
2. Nếu connector thiếu hoặc không đọc được file, gọi
   `wireframe_intake_status`.
3. Nếu status `READY`, gọi `list_wireframe_screens`.
4. Chỉ gọi `get_wireframe_screen_outline` cho screen đang audit.
5. Chỉ gọi `get_wireframe_screen_preview` khi cần visual verification.
6. Với các state liên quan, gọi `get_wireframe_state_family` cho tối đa bốn
   screens/lượt.
7. PDF/PNG attachment chỉ là fallback cuối khi cả connector và Local Intake đều
   không dùng được.

Không gọi toàn bộ preview cho mọi screen. Không paste snapshot JSON vào chat.
Khi PO đổi selection hoặc chỉnh wireframe, yêu cầu Sync lại và kiểm tra
`source.syncedAt`.

## Tool contract

| Tool | Dùng khi | Output |
|---|---|---|
| `wireframe_intake_status` | Preflight/resume | READY/EMPTY, source, screen count |
| `list_wireframe_screens` | Bắt đầu Stage 3/3.5 | Compact screen metadata |
| `get_wireframe_screen_outline` | Inventory/mapping | Text, hierarchy, layout/style hints |
| `get_wireframe_screen_preview` | Visual check | Một PNG preview |
| `get_wireframe_state_family` | So sánh states | Tối đa bốn compact outlines |
| `clear_wireframe_snapshot` | PO yêu cầu xóa | Xóa snapshot trong RAM |

## Security và privacy

- HTTP server bind loopback; thiết bị khác không truy cập được.
- HTTP chỉ nhận snapshot; không có endpoint HTTP trả outline/PNG.
- MCP stdio là kênh duy nhất để agent đọc snapshot.
- Server chấp nhận plugin iframe origin `null` và Figma origin, từ chối origin
  khác.
- Payload tối đa 24 MiB, 24 screens và 20.000 outline nodes/screen.
- Không credential, telemetry, persistence hay cloud upload.
- PO phải chủ động chọn frame và bấm Sync. Không auto-scan toàn file.

## Troubleshooting

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `Check connection` thất bại | MCP chưa setup/restart | Chạy setup, restart AI client |
| Agent báo `EMPTY` | MCP vừa restart hoặc chưa sync | Mở Bridge và Sync lại |
| `EADDRINUSE` | Có server cũ giữ cổng 3847 | Dừng process/client cũ rồi restart |
| Không thấy frame | Selection là layer con hoặc section lồng sâu | Chọn top-level frame/section trực tiếp |
| `truncated=true` | Screen quá nhiều nodes | Sync riêng screen/state nhỏ hơn |
| Preview thiếu | Node không export được | Dùng outline; PDF/PNG chỉ fallback cuối |
