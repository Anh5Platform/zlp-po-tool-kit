# Cài quét định kỳ hằng tháng

## Vì sao thường phải chạy trên máy có quyền truy cập, không chạy trên cloud

Hai lý do phổ biến, cả hai thường không lách được nếu Confluence/Jira của bạn nằm sau
tường lửa công ty:

1. Nếu Confluence/Jira của tổ chức bạn là instance **nội bộ** (chỉ vào được qua mạng công
   ty hoặc VPN), một agent chạy trên cloud sẽ không kết nối tới được.
2. Token xác thực nên nằm ở máy cục bộ (biến môi trường hoặc một tệp `.env` local), không
   nên đặt trên một dịch vụ cloud dùng chung.

Vì vậy các cơ chế hẹn giờ chạy trên cloud (scheduled agent/routine của một số sản phẩm AI,
hoặc cron job trong một phiên làm việc tạm thời) thường không phù hợp cho việc quét này.
Cách đúng là dùng cơ chế lập lịch **của hệ điều hành** trên máy có quyền truy cập:
**launchd** trên macOS, **cron** hoặc **systemd timer** trên Linux, **Task Scheduler** trên
Windows. Hướng dẫn dưới đây dùng launchd làm ví dụ; áp dụng tương tự cho cơ chế khác.

Nếu agent bạn dùng có tài liệu riêng về cách hẹn giờ (ví dụ Claude Code), xem thêm gợi ý ở
`agents/claude-code.md`.

## Cài đặt (ví dụ với launchd trên macOS)

Thay `<đường-dẫn-thư-mục-skill>` bằng nơi bạn đã cài skill này — vị trí này khác nhau tuỳ
agent (ví dụ `.claude/skills/ops-doc-builder/` cho Claude Code, `~/.codex/skills/ops-doc-builder/`
cho Codex). Xem tài liệu cài skill của agent bạn đang dùng, hoặc đặc tả chung tại
[agentskills.io](https://agentskills.io/specification).

Bước 1 — cấp quyền chạy cho tệp lệnh:

```bash
chmod +x <đường-dẫn-thư-mục-skill>/scripts/run_monthly_scan.sh
```

Bước 2 — tạo tệp cấu hình launchd, ví dụ tại
`~/Library/LaunchAgents/com.example.ops-doc-scan.plist` (đổi `com.example` thành reverse
domain của tổ chức bạn). Khuyến nghị đặt token xác thực trực tiếp trong
`EnvironmentVariables` của launchd thay vì một tệp `.env` để tránh phải quản lý thêm một
nơi lưu bí mật:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>com.example.ops-doc-scan</string>

  <key>ProgramArguments</key>
  <array>
    <string>/bin/zsh</string>
    <string>-c</string>
    <string>&lt;đường-dẫn-thư-mục-skill&gt;/scripts/run_monthly_scan.sh</string>
  </array>

  <key>EnvironmentVariables</key>
  <dict>
    <key>CONFLUENCE_BASE_URL</key><string>https://confluence.example.com</string>
    <key>CONFLUENCE_BASIC_AUTH</key><string>PASTE_BASIC_AUTH_TOKEN</string>
    <key>CONFLUENCE_PAT</key><string>PASTE_PAT_TOKEN</string>
    <key>JIRA_BASE_URL</key><string>https://jira.example.com</string>
    <key>JIRA_API_TOKEN</key><string>PASTE_JIRA_TOKEN</string>
  </dict>

  <!-- Ngay 2 moi thang, 8 gio 47.
       Tranh gio tron va tranh ngay 1 (dau thang thuong nhieu viec khac). -->
  <key>StartCalendarInterval</key>
  <dict>
    <key>Day</key><integer>2</integer>
    <key>Hour</key><integer>8</integer>
    <key>Minute</key><integer>47</integer>
  </dict>

  <!-- Neu may dang ngu vao dung gio do, launchd se chay ngay khi may thuc -->
  <key>RunAtLoad</key>
  <false/>

  <key>StandardErrorPath</key>
  <string>/tmp/ops-doc-scan.err</string>
</dict>
</plist>
```

Tệp `.plist` chứa token nên đặt quyền chỉ chủ sở hữu đọc được (`chmod 600`), vì đây là nơi
lưu bí mật cục bộ trên máy bạn — không commit tệp này vào bất kỳ kho mã nào.

Bước 3 — nạp vào launchd:

```bash
launchctl load ~/Library/LaunchAgents/com.example.ops-doc-scan.plist
```

Bước 4 — chạy thử ngay để chắc chắn hoạt động, không chờ tới ngày 2:

```bash
launchctl start com.example.ops-doc-scan
sleep 20
tail -30 "${OPS_DOC_LOG_DIR:-$HOME/.ops-doc-builder/logs}/scan.log"
```

## Kết quả đi đâu

Mặc định ghi vào `~/.ops-doc-builder/logs/` — đổi bằng biến môi trường `OPS_DOC_LOG_DIR`
nếu muốn nơi khác.

| Tệp | Nội dung |
|---|---|
| `scan.log` | Lịch sử tất cả lần quét, dạng văn bản đọc được |
| `scan-latest.json` | Kết quả lần quét gần nhất, dạng JSON để xử lý tiếp |
| Thông báo trên màn hình (macOS) | **Chỉ hiện khi có việc cần làm**, để không gây nhiễu |

Nguyên tắc: không có việc gì thì im lặng, chỉ ghi log để biết nó vẫn chạy. Thông báo đều
đặn kể cả khi không có gì sẽ khiến người dùng bỏ qua thông báo sau vài tháng.

## Chạy tay khi cần

```bash
python3 scripts/scan_handbook.py
```

Mã trả về: `0` không có việc gì, `2` có việc cần làm, khác `0` là lỗi (thường do chưa bật
mạng cần thiết hoặc token hết hạn).

## Ngoại lệ cần người chủ động, quét không thay được

Trang "Các lỗi đã biết" của tính năng **vừa mới ra mắt** cần xem hằng tuần trong tháng đầu,
vì giai đoạn đó lỗi phát sinh và được sửa rất nhanh. Nhịp một tháng chỉ phù hợp cho tài liệu
đã ổn định.

## Gỡ bỏ

```bash
launchctl unload ~/Library/LaunchAgents/com.example.ops-doc-scan.plist
rm ~/Library/LaunchAgents/com.example.ops-doc-scan.plist
```
