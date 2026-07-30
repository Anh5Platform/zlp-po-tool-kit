# Cấu trúc tài liệu vận hành

Cấu trúc này tổng hợp từ chuẩn SOP (ISO 9001, Atlassian), chuẩn runbook (Google SRE, GitLab,
AWS Well-Architected), chuẩn KCS của ITIL, và đặc thù tài liệu vận hành fintech (quy định hai
người duyệt, dấu vết kiểm toán, bảo mật thông tin khách hàng).

**Nguyên tắc bố cục:** trang chính phải gọn để operator đọc được nhanh; phần tra cứu đẩy
xuống trang con. Tài liệu dài 30 trang là tài liệu không ai đọc.

---

## Trang chính — 12 mục

### Khối thông tin tài liệu (đặt ngay đầu trang, trước mục 1)

Bảng hai cột, không có tiêu đề mục riêng:

| Trường | Ghi chú |
|---|---|
| Phiên bản | Tăng khi có thay đổi nội dung |
| Người phụ trách nội dung | Thường là PO. Là người operator báo khi thấy tài liệu sai |
| Người phê duyệt | Trưởng phòng vận hành. Ghi rõ "chưa ký" nếu chưa có |
| Áp dụng từ ngày | |
| **Lần cuối chạy thử thực tế** | Ngày cuối có người (hoặc chế độ verify) chạy lại theo tài liệu và đạt. **Khác với ngày sửa cuối** |
| **Ngày cần xem lại** | Mặc định +3 tháng; lần publish đầu +30 ngày |
| Nguồn nội dung | PRD phiên bản mấy, wiki kỹ thuật nào, chạy thử ngày nào |

Kèm một khung ghi chú "Cách đọc tài liệu này": người mới đọc Mục 1 đến 4 trước rồi mới đến
Mục 9; người đã quen vào thẳng Mục 9 khi làm và Mục 11 khi gặp lỗi.

### Mục 1 — Tài liệu này dùng để làm gì

Feature làm gì, cho ai, thay đổi gì so với cách làm cũ (nêu cả cách làm cũ để operator hiểu
vì sao có thay đổi). Kèm link trang theo dõi tình trạng hệ thống và mô tả "bình thường trông
như thế nào" — để operator phân biệt được lỗi hệ thống với lỗi mình làm sai.

### Mục 2 — Giải thích các từ ngữ (BẮT BUỘC)

Bảng hai cột: từ ngữ, nghĩa trong tài liệu này. Giải thích mọi từ giữ nguyên tiếng Anh, mọi
từ chuyên môn nghiệp vụ, và các mã có dạng đặc biệt (mã yêu cầu, mã phiếu hỗ trợ).

### Mục 3 — Toàn bộ quy trình diễn ra như thế nào

Danh sách có số thứ tự, kể toàn bộ chuỗi từ đầu tới cuối, kể cả những chặng **không phải
việc của operator** (khách đề nghị, đơn vị bán hàng tạo yêu cầu, hệ thống tự kiểm tra). Đánh
dấu rõ chặng nào là việc của người đọc.

Mục này giải quyết nguyên nhân phổ biến nhất của việc hiểu sai: operator không biết ai đứng
trước mình nên xử lý sai tình huống "người kia chưa làm phần của họ".

### Mục 4 — Khi nào cần dùng tài liệu này

Mô tả các tình huống cụ thể bằng lời văn. Kèm bảng hai cột: áp dụng cho / không áp dụng cho
(mỗi dòng không áp dụng phải trỏ sang tài liệu khác hoặc nói rõ "hệ thống tự xử lý, không cần
làm gì").

### Mục 5 — Ai chịu trách nhiệm việc gì

Bảng bốn vai trò: PO, dev phụ trách, đại diện nghiệp vụ, người thực hiện chính. Mỗi vai trò
ghi: tên, kênh liên hệ, và **chịu trách nhiệm việc gì cụ thể** (không chỉ liệt kê tên).

### Mục 6 — Khi nào báo lên cấp trên và báo cho ai

Bảng ba cấp, mỗi cấp có: ai xử lý, điều kiện chuyển lên cấp này (viết thành câu, có mốc thời
gian cụ thể), thời gian phản hồi kỳ vọng.

Kèm khung cảnh báo về **mốc thời gian theo quy định** nếu feature liên quan khiếu nại khách
hàng (ví dụ phải phản hồi trong năm ngày làm việc) — và nói rõ trường hợp này báo lên ngay,
không chờ đủ điều kiện thông thường.

Ghi rõ một câu: báo lên không phải là làm sai, mà là để tiền của khách không bị treo lâu.

### Mục 7 — Cần chuẩn bị gì trước khi bắt đầu

Danh sách có số: quyền truy cập (tên quyền cụ thể, xin ở đâu, mất bao lâu), kết nối mạng,
thông tin cần có sẵn. Nói rõ hậu quả nếu thiếu: phải dừng giữa lúc làm, yêu cầu bị treo dở.

### Mục 8 — Quy định hai người cùng xử lý (chỉ khi áp dụng)

Giải thích **vì sao** trước, rồi mới đến bảng ngưỡng. Bảng gồm: mức tiền, người thẩm định,
người duyệt, ghi chú (ai duyệt thay khi vắng, thời gian duyệt của bộ phận thứ ba nếu có).

Ghi rõ hệ thống không cho một người vừa gửi vừa duyệt, kể cả khi có đủ quyền.

### Mục 9 — Các bước thực hiện

Mỗi bước là một khối riêng, gồm **năm phần** (xem `style-guide.md` quy tắc 4):
bạn đang ở đâu / việc cần làm / ảnh có đánh số + lời giải thích từng số / sau khi làm /
vì sao phải làm / nếu không đúng thì xem mục nào.

Bước do người khác làm (ví dụ trưởng nhóm duyệt) vẫn phải viết, đổi phần đầu thành "ai làm
bước này" và nói rõ người đọc chỉ cần biết để giải thích được cho khách.

Lời giải thích ảnh viết dạng: **Số 1** là ô nào, dùng làm gì. **Số 2** là nút nào, bấm để làm gì.

### Mục 10 — Ghi chép và bảo mật thông tin khách hàng

Hai phần nhỏ:
- **Những thông tin bắt buộc phải ghi lại**: phân biệt rõ cái hệ thống tự ghi (không cần làm
  gì) với cái operator phải tự ghi.
- **Quy định về thông tin cá nhân**: dữ liệu nào được xem, hệ thống đã che sẵn gì, khi nào
  được tra dữ liệu đầy đủ và cần ai chấp thuận, quy tắc chụp màn hình khi hỏi đồng nghiệp,
  kênh nào được trao đổi.

### Mục 11 — Xử lý khi gặp lỗi

Mỗi lỗi một khối riêng (không dùng bảng — bảng buộc phải viết ngắn, vi phạm quy tắc 4), gồm:

- **Dấu hiệu** — operator thấy gì trên màn hình
- **Kiểm tra trước** — cách xác nhận đúng là lỗi này, không phải lỗi khác
- **Cách xử lý** — các bước, viết đầy đủ
- **Biết là đã xong khi** — dấu hiệu xác nhận
- **Lưu ý** — thao tác nào không hoàn lại được, cái gì tuyệt đối không làm

Với thao tác không đảo ngược được, ghi rõ ai mới làm được việc đảo ngược (thường là dev ở
tầng hệ thống, operator không có thao tác nào).

### Mục 12 — Câu hỏi thường gặp

Câu hỏi viết **bằng giọng operator hỏi thật**, không phải ngôn ngữ PRD. So sánh:

> Ngôn ngữ PRD: "Điều kiện về thời hạn tạo yêu cầu hoàn tiền là gì?"
>
> Giọng operator: "Giao dịch đã quá ba mươi ngày mà đơn vị bán hàng vẫn muốn hoàn tiền cho
> khách thì làm thế nào?"

Câu trả lời đầy đủ, có ví dụ, và nói rõ khi nào **không cần** báo dev.

### Dòng cuối trang

Mời operator bình luận ngay tại bước bị sai và nhắc tên người phụ trách nội dung. Ghi rõ
tài liệu được tạo bằng công cụ tự động, dựa trên PRD phiên bản mấy và buổi chạy thử ngày nào.

---

## Trang con 1 — Các lỗi đã biết và cách xử lý tạm thời

Trang "sống", xem lại hằng tuần trong tháng đầu ra mắt, sau đó hằng tháng.

Bảng: số, dấu hiệu operator sẽ thấy (viết theo lời operator), cách làm tạm thời, mã phiếu
lỗi, dự kiến sửa xong, ngày xem lại cuối.

Mở đầu bằng một câu: đây là lỗi đã được ghi nhận, dev đã biết và đang sửa, **không cần báo
lại**. Đây là mục chặn được nhiều phiếu báo lỗi trùng nhất.

**Xoá dòng khi lỗi đã sửa xong.** Cách xử lý tạm thời đã hết hạn còn nguy hiểm hơn không có.

## Trang con 2 — Kết quả đối chiếu tài liệu yêu cầu với mô tả kỹ thuật

Dùng nội bộ, không gửi cho nhân viên mới.

Bảng: số, quy định nghiệp vụ, PRD ghi gì, wiki kỹ thuật ghi gì, kết luận. Kết luận phải nói
rõ ai đã quyết và tài liệu chính viết theo phương án nào.

## Trang con 3 (chỉ khi feature liên quan giao dịch) — Bảng tra cứu

Hạn mức và phí theo cấp xác thực, các trạng thái giao dịch và ý nghĩa từng trạng thái,
trạng thái nào operator được phép thao tác, mốc thời gian đối soát.
