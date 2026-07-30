# Quy tắc văn phong cho tài liệu vận hành

Nguồn: feedback trực tiếp của PO sau khi review bản đầu tiên (30/07/2026). Người đọc tài
liệu là nhân viên vận hành, **không phải dân kỹ thuật**.

## Quy tắc 1 — Không emoji, không icon ký tự

Confluence nội bộ không publish được trang có emoji. Ngoài ra font hệ thống không có glyph
cho emoji nên khi vẽ vào ảnh sẽ ra **ô vuông rỗng**.

Thay thế phân cấp thị giác bằng: chữ in đậm, bảng, khung màu (panel macro của Confluence),
tiêu đề mục.

| Đừng dùng | Dùng thay thế |
|---|---|
| Dấu tích, dấu chéo, cảnh báo dạng emoji | Chữ "Đạt" / "Không đạt" / in đậm "Lưu ý quan trọng:" |
| Mũi tên `→` giữa các bước | Danh sách có số thứ tự |
| Biểu tượng trong tiêu đề | Tiêu đề chữ thuần |
| Emoji trong ảnh | Vẽ bằng hình học: hình tròn + đường chéo cho kính lúp, hai đoạn thẳng cho dấu tích, ba điểm cho tam giác cảnh báo |

## Quy tắc 2 — Tiếng Việt thông thường, không technical

Không trần mã hệ thống ra cho operator. Dùng đúng chữ **hiển thị trên màn hình**.

| Đừng viết | Viết |
|---|---|
| trạng thái `PENDING_APPROVAL` | tình trạng "Chờ duyệt" (đúng chữ trên màn hình) |
| config `refund.max_age_days=30` | thời hạn ba mươi ngày, do hệ thống quy định, không sửa được |
| API trả về lỗi 500 | hệ thống báo lỗi, chưa xử lý được |
| record bị duplicate | có hai yêu cầu trùng nhau cho cùng một giao dịch |
| settle T+1 | tiền về ví đơn vị bán hàng sau một ngày làm việc |

## Quy tắc 3 — Hạn chế tối đa tiếng Anh

Chỉ giữ tiếng Anh trong đúng hai trường hợp:
- **Chữ hiển thị trên UI** mà operator phải bấm hoặc nhìn thấy. Ví dụ nút "Submit", nhãn
  "Merchant". Khi đó giữ nguyên và giải thích ở mục từ ngữ.
- **Mã cần đối chiếu**, ví dụ tên quyền `OPS_REFUND_MAKER` để xin qua ITHELP.

Tiêu đề mục **phải là tiếng Việt**:

| Tiếng Anh | Tiêu đề tiếng Việt |
|---|---|
| Prerequisites | Cần chuẩn bị gì trước khi bắt đầu |
| Scope / Out of scope | Tài liệu này áp dụng cho / không áp dụng cho |
| Trigger | Khi nào cần dùng tài liệu này |
| Roles & Responsibilities | Ai chịu trách nhiệm việc gì |
| Escalation | Khi nào báo lên cấp trên và báo cho ai |
| Maker / Checker | Người tạo yêu cầu / Người duyệt |
| Four-eyes principle | Quy định hai người cùng xử lý |
| Troubleshooting | Xử lý khi gặp lỗi |
| Known Issues & Workarounds | Các lỗi đã biết và cách xử lý tạm thời |
| FAQ | Câu hỏi thường gặp |
| Validation Report | Kết quả đối chiếu tài liệu yêu cầu với mô tả kỹ thuật |
| Audit trail | Những thông tin bắt buộc phải ghi lại |
| PII | Thông tin cá nhân của khách hàng |
| Dashboard | Trang theo dõi tình trạng hệ thống |
| Document control | Thông tin tài liệu |
| Last verified | Lần cuối chạy thử thực tế |
| Next review | Ngày cần xem lại |
| SLA | Thời gian phản hồi |
| Ticket | Phiếu hỗ trợ |
| UAT / sandbox | Môi trường thử nghiệm |

**Mục "Giải thích các từ ngữ" là bắt buộc**, đặt ở Mục 2 ngay sau phần mở đầu. Giải thích
mọi từ giữ nguyên tiếng Anh và mọi từ chuyên môn, kèm lý do tại sao giữ nguyên nếu có.

## Quy tắc 4 — Viết đầy đủ thành câu

Đừng viết kiểu ghi chú ngắn. Mỗi bước thao tác phải trả lời được năm câu hỏi:

1. **Bạn đang ở đâu** — màn hình nào, đến từ bước nào.
2. **Việc cần làm** — bấm gì, ở vị trí nào, nhập gì.
3. **Sau khi làm** — màn hình đổi thế nào, chờ bao lâu, dấu hiệu nào cho biết đã xong.
4. **Vì sao phải làm** — giải thích bằng **hệ quả thực tế**, không phải bằng quy định suông.
5. **Nếu không đúng** — trỏ tới mục xử lý lỗi cụ thể.

Ví dụ về phần "vì sao":

> Viết yếu: ghi số phiếu hỗ trợ vào ô ghi chú (bắt buộc).
>
> Viết đúng: bạn cần ghi lại số phiếu hỗ trợ vào ô ghi chú, vì khi có khiếu nại hoặc khi bộ
> phận kiểm toán soát lại, họ phải tra ra được vì sao khoản tiền này được hoàn và ai đề nghị.
> Nếu ô ghi chú để trống hoặc ghi chung chung như "hoàn theo yêu cầu", người soát sẽ không
> đối chiếu được và khoản đó bị ghi nhận là thiếu chứng từ.

Ngoài ra tài liệu phải có **một mục kể toàn bộ quy trình bằng lời văn** trước phần các bước,
để người đọc hiểu việc mình làm nằm ở đâu trong chuỗi và ai đứng trước, ai đứng sau mình.

Câu trả lời trong phần câu hỏi thường gặp cũng viết đầy đủ, có ví dụ, và nói rõ khi nào
**không cần** báo dev — nhiều operator báo dev cho những việc thực ra là quy định.

## Bài kiểm tra cuối trước khi giao

Đọc lại toàn bộ với câu hỏi: *"một bạn operator mới vào team một tuần, không biết code, đọc
câu này có phải đi hỏi ai không?"* Câu nào phải hỏi thì viết lại.

Sau đó chạy (từ thư mục skill, hoặc dùng đường dẫn tuyệt đối):
```bash
python3 scripts/check_text.py <file>
```
Emoji phải về 0. Mỗi từ tiếng Anh script cảnh báo phải giải trình được là thuộc một trong
hai trường hợp cho phép ở Quy tắc 3.
