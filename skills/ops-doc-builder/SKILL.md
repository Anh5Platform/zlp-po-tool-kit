---
name: ops-doc-builder
description: >-
  Sinh, cập nhật và kiểm tra tài liệu vận hành (SOP/runbook) cùng thư thông báo cho
  operation team, lấy nguồn từ PRD trên Confluence, đối chiếu với wiki kỹ thuật của
  dev, và chụp màn hình có chú thích từ môi trường UAT/sandbox bằng khả năng điều
  khiển trình duyệt/máy tính của agent. Xuất bản thành cây trang trên Confluence kèm
  manifest để cập nhật từng phần về sau. Dùng skill này khi user nói: "viết tài liệu
  vận hành", "ops doc", "SOP cho team vận hành", "hướng dẫn vận hành feature X", "viết
  email thông báo cho ops team", "cập nhật tài liệu vận hành", "kiểm tra tài liệu vận
  hành còn đúng không", "doc vận hành lạc hậu chưa", "chụp màn hình UAT làm hướng dẫn",
  "runbook", "sổ tay vận hành". Ba chế độ: create, update, verify.
license: MIT
---

# Ops Doc Builder

Biến một PRD trên Confluence thành bộ tài liệu vận hành mà nhân viên vận hành đọc hiểu
và làm được ngay, kèm thư thông báo, và giữ tài liệu đó không lạc hậu theo thời gian.

## Yêu cầu môi trường

- Python 3.9 trở lên cho các script trong `scripts/`. Chạy các lệnh `python3 scripts/...`
  bên dưới từ thư mục skill này, hoặc thay bằng đường dẫn tuyệt đối tới file script.
- Đọc/ghi Confluence: dùng skill `fetch-atlassian-data` có sẵn trong bộ này để **đọc**
  (PRD, version, tìm trang), hoặc một Confluence connector tương đương. Việc **ghi**
  (tạo trang, đính kèm file) do agent tự thực hiện qua REST API hoặc connector có quyền ghi
  — nạp `CONFLUENCE_BASE_URL` và thông tin xác thực từ biến môi trường hoặc một tệp `.env`
  local nằm ngoài thư mục skill, không hardcode trong nội dung sinh ra.
- Khả năng điều khiển trình duyệt/máy tính (browser automation hoặc computer-use) để chụp
  màn hình UAT ở Phase 3 — tên tool cụ thể tuỳ agent, xem gợi ý cho Claude Code ở
  `agents/claude-code.md`.
- Quét định kỳ (`scripts/scan_handbook.py`) cần thêm `JIRA_BASE_URL` và `JIRA_API_TOKEN`
  nếu muốn tra trạng thái phiếu lỗi.

## Ba chế độ

| Chế độ | Khi nào dùng | Việc chính |
|---|---|---|
| `create` | Feature mới, chưa có tài liệu | Chạy đủ 5 phase, lưu manifest |
| `update` | PRD đổi, hoặc có release đụng feature | Diff PRD với manifest, chỉ sinh lại phần bị ảnh hưởng |
| `verify` | Sau release, hoặc khi quét định kỳ báo cần xem lại | Chạy lại walkthrough trên UAT, phát hiện drift, cập nhật "Lần cuối chạy thử" |

Nếu user không nói rõ chế độ: có link PRD và chưa có tài liệu thì `create`; đã có tài liệu
thì hỏi user muốn `update` hay `verify`.

---

## LUẬT CỨNG — đọc trước khi viết bất kỳ chữ nào

Bốn quy tắc dưới đây là feedback trực tiếp từ PO sau khi review bản đầu. Vi phạm là phải
làm lại, không thương lượng. Chi tiết và ví dụ trong `references/style-guide.md` — **đọc tệp
đó trước khi soạn nội dung ở Phase 4**.

1. **Không emoji, không icon ký tự.** Confluence nội bộ không publish được trang có emoji.
   Áp dụng cả trong ảnh (không vẽ ký tự emoji vào screenshot — font hệ thống không có
   glyph, sẽ ra ô vuông rỗng).
2. **Tiếng Việt thông thường, không technical.** Người đọc không phải dân kỹ thuật. Không
   trần mã hệ thống (`PENDING_APPROVAL`, tên config) — dùng đúng chữ hiển thị trên màn hình.
3. **Hạn chế tối đa tiếng Anh.** Chỉ giữ khi là chữ trên UI hoặc mã cần đối chiếu
   (tên quyền để xin ITHELP). Tiêu đề mục phải là tiếng Việt.
4. **Viết đầy đủ thành câu, không viết tắt kiểu telegraphic.** Mỗi bước phải trả lời được:
   đang ở đâu, làm gì, sau đó xảy ra gì, vì sao phải làm, sai thì xem mục nào.

**Bài kiểm tra bắt buộc trước khi giao:** đọc lại toàn bộ với câu hỏi *"một bạn operator mới
vào team một tuần, không biết code, đọc câu này có phải đi hỏi ai không?"* — câu nào phải hỏi
thì viết lại.

Chạy kiểm tra tự động trước khi publish:
```bash
python3 scripts/check_text.py <file nội dung>
```
Script báo emoji còn sót và các từ tiếng Anh cần xem lại. Emoji phải về 0.

---

## Chế độ CREATE — 5 phase, có checkpoint

Mỗi phase kết thúc bằng checkpoint: trình bày kết quả, đợi user xác nhận rồi mới đi tiếp.
Lưu trạng thái ra `<scratchpad>/ops-doc-<feature>/` sau mỗi phase để chạy dở còn tiếp được
(Phase 3 phụ thuộc user login UAT nên rất dễ bị ngắt).

### Phase 1 — INGEST: đọc PRD và bổ sung metadata

Đọc trang PRD bằng skill `fetch-atlassian-data` (`confluence fetch <pageId>`) hoặc
connector Confluence tương đương, lấy cả nội dung và số version (**cần số version cho
manifest**).

Trích ra: mục đích feature, luồng nghiệp vụ, business rules (hạn mức, thời hạn, ngưỡng),
edge cases, các màn hình liên quan.

Phỏng vấn user những gì PRD không có (hỏi gọn, tối đa 5 câu; dùng cơ chế hỏi trắc nghiệm
của agent nếu có, không thì hỏi tự do):
- Bốn vai trò: PO, dev phụ trách, đại diện nghiệp vụ, người thực hiện chính (nhóm nào, ca nào).
- **Trigger**: operator gặp tình huống gì thì mở tài liệu này? (Đây là mục hay thiếu nhất
  và là lý do số một khiến SOP bị bỏ xó.)
- Thao tác nào cần hai người duyệt, ngưỡng tiền bao nhiêu.
- Feature có liên quan giao dịch/tiền không → quyết định có cần mục hạn mức, trạng thái
  giao dịch, đối soát hay không.
- Link wiki kỹ thuật của dev (Gitlab wiki hoặc nơi khác).

**Checkpoint:** tóm tắt scope + 4 vai trò + trigger, hỏi user xác nhận.

### Phase 2 — VALIDATE: đối chiếu PRD với wiki kỹ thuật (bỏ qua được)

Nguồn là Gitlab wiki của dev, không nằm trong Confluence. Hai cách lấy:
- User đưa URL → mở bằng khả năng duyệt web của agent. Nếu Gitlab cần login thì **user
  login trước**, ta tiếp quản (xem luật ở Phase 3).
- User paste/export nội dung vào chat.

Đối chiếu **từng business rule** trong PRD với mô tả trong wiki. Phân loại:
- Khớp nhau
- **Hai bên khác nhau** → dừng lại, trình bày cho user, **để user quyết chọn bên nào**.
  Không tự chọn, không tự sửa PRD.
- Wiki không đề cập → xác nhận với user, thường thành một câu trong phần câu hỏi thường gặp.

Kết quả thành trang con "Kết quả đối chiếu tài liệu yêu cầu với mô tả kỹ thuật". Mismatch
chưa resolve phải ghi rõ trong đó, và tài liệu chính viết theo phương án user đã chốt.

### Phase 3 — CAPTURE: chụp màn hình UAT có chú thích

**LUẬT AN TOÀN — không được vi phạm:**
- **Không bao giờ tự nhập password, OTP, hay bất kỳ credential nào.** Dừng lại và nói:
  *"Anh/chị login vào UAT giúp tôi, xong nhắn 'ok' để tôi tiếp tục."* Rồi tiếp quản session.
- Chỉ chụp trên **UAT/sandbox**, không chụp production. Xác nhận đúng môi trường trước khi
  chụp (thường có nhãn UAT trên thanh trên cùng).
- Không thao tác gây hậu quả thật (duyệt tiền, gửi thông báo) trên môi trường thật.

Quy trình mỗi bước:
1. Điều hướng tới màn hình của bước đó.
2. Lấy toạ độ pixel của element cần đánh dấu bằng khả năng chạy JavaScript trong trình
   duyệt của agent (ví dụ qua DevTools console hoặc tool tương đương — xem tên tool cụ
   thể cho Claude Code ở `agents/claude-code.md`):
   ```javascript
   [...document.querySelectorAll('SELECTOR')].map(e => {
     const r = e.getBoundingClientRect();
     return {x1: Math.round(r.left), y1: Math.round(r.top),
             x2: Math.round(r.right), y2: Math.round(r.bottom)};
   })
   ```
3. Chụp screenshot.
4. **Che dữ liệu cá nhân trước khi annotate** — số điện thoại, tên khách, số dư, số tài
   khoản, email. Lấy toạ độ như trên rồi truyền vào `--redact`.
5. Annotate bằng script (chạy từ thư mục skill, hoặc dùng đường dẫn tuyệt đối):
   ```bash
   python3 scripts/annotate.py \
     --in raw.png --out step1.png \
     --redact '[{"x1":470,"y1":300,"x2":560,"y2":330}]' \
     --mark '[{"x1":250,"y1":156,"x2":620,"y2":196,"n":1},
              {"x1":1046,"y1":287,"x2":1166,"y2":317,"n":2}]'
   ```

**Quy tắc annotation (đã học từ lỗi thực tế):**
- **Trên ảnh CHỈ đánh số**, phần giải thích từng số viết trong lời văn ngay dưới ảnh. Nhãn
  chữ dài trên ảnh rất dễ đè lên element khác và làm rối màn hình.
- Nếu bắt buộc phải có nhãn chữ, dùng `--label`. Với ảnh chụp thật ta không có DOM nên script
  **đọc chính pixel** để biết vùng nào là nền trống (đo độ lệch chuẩn màu). Không tìm được nền
  trống thì script **bỏ nhãn và báo lại**, không bao giờ vẽ đè.
- Số thứ tự theo đúng thứ tự người dùng thao tác.
- Nếu script cảnh báo "số N phải đặt lên vùng có nội dung" thì mở ảnh kiểm xem badge có che
  mất chữ quan trọng không; nếu có, chọn element khác hoặc chụp lại ở kích thước cửa sổ rộng hơn.

**Vòng tự duyệt ảnh — BẮT BUỘC, không được bỏ:**
Sau khi sinh mỗi ảnh, **dùng tool Read để tự mở ảnh lên xem lại**, kiểm 4 điều:
1. Không có ô vuông rỗng do thiếu glyph font.
2. Số thứ tự và nhãn không đè lên element hay lên nhau.
3. Không có gì tràn ra ngoài mép ảnh.
4. Dữ liệu cá nhân đã che hết.

Ảnh nào không đạt thì sửa toạ độ hoặc bỏ nhãn, sinh lại, xem lại. Chỉ ảnh đạt cả 4 mới
được ghép vào tài liệu. Lỗi ở bản đầu tiên chính là do bỏ bước này.

Nếu UI thực tế khác PRD → dừng, báo user, thêm vào Kết quả đối chiếu.

### Phase 4 — COMPOSE: soạn tài liệu

Đọc `references/doc-template.md` để lấy cấu trúc 12 mục và khung 5 phần cho mỗi bước.
Đọc `references/style-guide.md` để lấy quy tắc văn phong và bảng từ ngữ thay thế.

Các mục có điều kiện (chỉ đưa vào khi thực sự áp dụng): hạn mức/phí theo cấp KYC, trạng
thái giao dịch, đối soát, quy định hai người duyệt.

Phần câu hỏi thường gặp: sinh nháp từ edge cases trong PRD + mismatch ở Phase 2, viết
**bằng giọng operator hỏi thật** chứ không phải ngôn ngữ PRD. Sau đó phỏng vấn user 3-5 câu
để bổ sung tình huống thực tế.

Chạy `check_text.py`. Sửa hết cảnh báo.

**Checkpoint:** giao bản nháp cho user duyệt toàn bộ trước khi publish.

### Phase 5 — PUBLISH: lên Confluence + manifest + thư thông báo

Cây trang:
```
Sổ tay vận hành  (parent, tạo một lần)
└── <Tên feature> — Hướng dẫn vận hành
    ├── Các lỗi đã biết và cách xử lý tạm thời
    └── Kết quả đối chiếu tài liệu yêu cầu với mô tả kỹ thuật
```

Ba thứ **bắt buộc** phải làm để quét định kỳ hoạt động được (script chỉ đọc dữ liệu có cấu
trúc, không đọc chữ trong bảng):

1. **Nhãn trang**: gắn `so-tay-van-hanh` cho mọi trang, và `review-YYYY-MM-DD` cho ngày cần
   xem lại. Mặc định ngày xem lại là **+3 tháng** (tài liệu phụ thuộc UI), riêng lần đầu
   publish đặt **+30 ngày** để bắt những gì bản nháp bỏ sót.
2. **Manifest**: đính kèm tệp `manifest.json` vào trang chính. Xem cấu trúc trong
   `references/manifest-schema.md`.
3. **Khối thông tin tài liệu** ở đầu trang: phiên bản, người phụ trách nội dung, người phê
   duyệt, ngày áp dụng, **Lần cuối chạy thử thực tế**, ngày cần xem lại.

Ảnh upload thành attachment của trang chính (dùng `$CONFLUENCE_PAT` cho endpoint download).

**Thư thông báo**: soạn theo `references/email-template.md`, **chỉ xuất bản nháp cho user tự
gửi**, không tự gửi. Nhắc user nên gửi **trước ngày áp dụng từ 5 đến 10 ngày** — nhóm vận
hành không bao giờ được biết cùng lúc với khách hàng.

Kết thúc: đề nghị user nhờ **một operator chưa từng làm feature này** chạy thử theo tài liệu
trước khi công bố rộng. Đây là bước mọi tài liệu hướng dẫn tốt đều có, và là cách duy nhất
phát hiện chỗ mình tưởng rõ mà người khác không hiểu.

---

## Chế độ UPDATE

1. Đọc `manifest.json` từ attachment của trang.
2. Lấy version hiện tại của PRD nguồn: `GET /rest/api/content/{id}?expand=version`.
3. Nếu version tăng: lấy nội dung hai phiên bản, diff, xác định **section nào của PRD đã đổi**.
4. Tra bản đồ trong manifest để biết **mục nào của tài liệu sinh ra từ section đó**.
5. Trình bày cho user: mục nào cần sinh lại, ảnh nào cần chụp lại. Đợi xác nhận.
6. Chỉ sinh lại đúng những phần đó. Giữ nguyên phần còn lại.
7. Tăng version tài liệu, ghi thêm dòng vào phần lịch sử thay đổi, cập nhật manifest.

Version PRD tăng không có nghĩa là phải sửa — có thể chỉ là sửa lỗi chính tả. Luôn xem diff
trước khi kết luận.

## Chế độ VERIFY

1. Đọc manifest để biết danh sách bước và selector/toạ độ đã dùng.
2. Yêu cầu user login UAT, tiếp quản session.
3. Đi lại đúng từng bước: element còn tồn tại không, tên nút còn đúng không, thứ tự màn
   hình còn khớp không.
4. Chụp lại và so với ảnh cũ.
5. Kết quả:
   - Khớp hết → cập nhật "Lần cuối chạy thử thực tế" thành hôm nay, gắn lại nhãn
     `review-` mới, báo user ngắn gọn.
   - Có lệch → báo rõ lệch ở bước nào, đề xuất ảnh và câu chữ mới, đợi user xác nhận rồi sửa.

"Lần cuối chạy thử" khác "lần cuối sửa" — chỉ cập nhật khi thực sự chạy lại và đạt.

---

## Quét định kỳ hằng tháng

Script `scripts/scan_handbook.py` làm 4 việc: trang quá ngày xem lại, PRD nguồn đã lên
version mới, phiếu lỗi đã sửa xong cần xoá khỏi trang lỗi đã biết, bình luận chưa ai trả lời.

Chạy tay:
```bash
python3 scripts/scan_handbook.py
```

Cài chạy tự động: xem `references/scan-setup.md`. Nếu Confluence/Jira của công ty bạn chỉ
vào được qua mạng nội bộ hoặc VPN, quét **phải chạy trên máy đã có quyền truy cập đó** —
cloud agent thường không vào được, và token xác thực cũng nên nằm ở tệp local, không phải
trên cloud.

Script **chỉ báo, không tự sửa**. Mỗi việc kèm câu lệnh cần chạy.

---

## Những gì máy không phát hiện được — nói thẳng với user khi họ hỏi

1. PRD cũng lạc hậu so với thực tế → chỉ operator dùng hằng ngày mới thấy. Đây là lý do
   mọi trang phải có dòng cuối mời operator bình luận khi thấy khác thực tế.
2. Người phụ trách chuyển việc → không có tín hiệu tự động, phải nhờ ngày xem lại định kỳ.
3. UI y nguyên nhưng cách làm đúng đã đổi → `verify` sẽ báo "đạt" trong khi tài liệu đã
   thiếu một bước.

Với ba trường hợp này, thứ hiệu quả nhất là quy định của PO: phiếu công việc thay đổi
feature chưa được đóng nếu tài liệu vận hành chưa cập nhật.
