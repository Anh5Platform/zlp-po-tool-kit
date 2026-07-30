# manifest.json — cấu trúc và cách dùng

Manifest là mảnh ghép làm cho chế độ `update`, `verify` và quét định kỳ hoạt động được.
**Phải sinh ngay từ lần `create` đầu tiên** — không thêm vào sau được, vì nó ghi lại phiên bản
nguồn tại thời điểm sinh tài liệu.

Lưu dưới dạng **attachment tên `manifest.json` của trang chính** trên Confluence, để nó đi
cùng tài liệu và mọi máy đọc được mà không cần tệp local.

## Cấu trúc

```json
{
  "schema_version": 1,
  "feature": "Hoàn tiền giao dịch QR merchant",
  "doc_page_id": "123456789",
  "doc_version": 1,
  "created_at": "2026-07-30",
  "last_verified": "2026-07-30",
  "next_review": "2026-08-29",

  "sources": {
    "prd": {
      "page_id": "987654321",
      "title": "PRD - Manual Refund QR Merchant",
      "version": 12,
      "url": "https://confluence.example.com/pages/viewpage.action?pageId=987654321"
    },
    "dev_wiki": {
      "type": "gitlab_wiki",
      "url": "https://gitlab.example.com/payment/refund-service/-/wikis/home",
      "revision": "a3f9c21",
      "read_at": "2026-07-30"
    }
  },

  "section_map": [
    {
      "doc_section": "Mục 4 — Khi nào cần dùng tài liệu này",
      "prd_section": "Scope & eligibility"
    },
    {
      "doc_section": "Mục 8 — Quy định hai người cùng xử lý",
      "prd_section": "Refund approval thresholds"
    },
    {
      "doc_section": "Mục 11 — Lỗi số 2",
      "prd_section": "Duplicate refund handling"
    },
    {
      "doc_section": "Mục 12 — Câu hỏi thứ hai",
      "prd_section": "Scope & eligibility"
    }
  ],

  "steps": [
    {
      "n": 1,
      "title": "Tìm và mở yêu cầu hoàn tiền cần xử lý",
      "url": "https://ops-uat.example.com/refund-requests",
      "image": "step1_list.png",
      "marks": [
        {"n": 1, "selector": "input[data-test=search-refund]", "what": "ô tìm kiếm"},
        {"n": 2, "selector": "table tbody tr:first-child button.detail", "what": "nút Xem chi tiết dòng đầu"}
      ],
      "redact": [
        {"selector": ".customer-phone", "what": "số điện thoại khách"}
      ]
    }
  ],

  "tracked_issues": ["PROJ-4471", "PROJ-4488"],

  "subpages": {
    "known_issues": "123456790",
    "validation_report": "123456791"
  }
}
```

## Từng trường dùng để làm gì

| Trường | Dùng ở đâu |
|---|---|
| `sources.prd.version` | Chế độ `update` và quét định kỳ: so với version hiện tại của trang PRD để biết PRD đã đổi chưa |
| `section_map` | Chế độ `update`: PRD đổi section nào thì tra ra mục nào của tài liệu cần sinh lại. **Đây là trường quyết định việc chỉ sửa từng phần thay vì làm lại toàn bộ** |
| `steps[].selector` | Chế độ `verify`: đi lại từng bước, kiểm element còn tồn tại và còn ở đúng chỗ không |
| `steps[].redact` | Chế độ `verify` và `update`: che lại đúng những vùng dữ liệu cá nhân như lần trước |
| `tracked_issues` | Quét định kỳ: tra trạng thái phiếu lỗi, phiếu nào đã xong thì đề nghị xoá dòng khỏi trang lỗi đã biết |
| `last_verified` | Hiển thị trong khối thông tin tài liệu. Chỉ cập nhật khi `verify` chạy và đạt |
| `next_review` | Quét định kỳ: so với hôm nay. Cũng gắn thành nhãn `review-YYYY-MM-DD` của trang |

## Lưu ý về selector

Ưu tiên `data-test` hoặc `id` ổn định. Nếu chỉ có class hay thứ tự dòng, ghi thêm mô tả
trong `what` để khi selector chết còn tìm lại được bằng mắt. Selector chết là tín hiệu hợp lệ
cho biết UI đã đổi — chế độ `verify` báo cáo, không tự đoán selector mới.

## Đọc và ghi manifest

Cần hai biến môi trường trước: `CONFLUENCE_BASE_URL` (ví dụ `https://confluence.example.com`)
và thông tin xác thực. Nạp chúng từ biến môi trường của tiến trình hoặc một tệp `.env` local
nằm ngoài thư mục skill — không hardcode host hay token vào script hay nội dung sinh ra
(xem mục Yêu cầu môi trường trong `SKILL.md`).

Đọc:
```bash
# tìm attachment
curl -s -H "Authorization: Basic $CONFLUENCE_BASIC_AUTH" \
  "$CONFLUENCE_BASE_URL/rest/api/content/{pageId}/child/attachment?filename=manifest.json" \
  | python3 -m json.tool
# tải nội dung (download endpoint dùng PAT)
curl -sL -H "Authorization: Bearer $CONFLUENCE_PAT" \
  "$CONFLUENCE_BASE_URL{download_link}" -o manifest.json
```

Ghi (tạo mới hoặc cập nhật attachment):
```bash
curl -s -H "Authorization: Basic $CONFLUENCE_BASIC_AUTH" \
  -H "X-Atlassian-Token: no-check" \
  -F "file=@manifest.json" -F "minorEdit=true" \
  "$CONFLUENCE_BASE_URL/rest/api/content/{pageId}/child/attachment"
```
