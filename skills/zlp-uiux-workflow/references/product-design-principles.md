# ZaloPay product design principles

Đây là bộ universal principles về **composition, interaction, content hierarchy
và state coverage**, được distill từ các flow UXD đã chốt bàn giao. Áp dụng mặc
định cho mọi product domain. File này không thay thế Design System và không
phải component catalog.

Không đưa source URL, screenshot, tên người hoặc comment nội bộ vào artifact
public. Chỉ lưu principle ID đã áp dụng và decision của project.

## Mục lục

1. Thứ tự ưu tiên
2. Universal principles
3. Cách áp dụng khi tạo wireframe
4. Cách áp dụng ở Step 3.5

## Thứ tự ưu tiên

Khi có xung đột, áp dụng theo thứ tự:

1. Business, legal, risk và product rule đã được duyệt.
2. Design System/Prototype Kit hiện hành cho component, token, icon và asset.
3. Canonical wireframe đã freeze cho scope, copy và interaction intent.
4. Các principle trong tài liệu này cho composition và behavior.
5. UXD reference riêng của PO cho precedent theo domain.

Không dùng precedent để hợp thức hóa component tự chế, token hardcode hoặc asset
không có trong allowlist. Ghi `NOT FOUND`/warning nếu không thể hiện thực hợp lệ.

## Universal principles

### ZLP-P01 — Một màn hình, một quyết định chính

- Làm rõ goal và primary action của screen/state.
- Giữ một CTA nổi trội; secondary action phải có hierarchy thấp hơn.
- Với flow tuyến tính trên mobile, giữ CTA ở anchor ổn định và tôn trọng safe
  area.
- Không biến mọi block thành card, highlight hoặc CTA ngang cấp.

### ZLP-P02 — Chia nhỏ tải nhận thức, không chia nhỏ tùy tiện

- Dùng step/progress khi hành trình có nhiều nhóm thông tin hoặc nhiều lần xác
  minh.
- Progress phản ánh journey step, không phản ánh số frame Figma.
- Chỉ hỏi dữ liệu cần cho bước hiện tại; đưa giải thích ngay trước quyết định
  khó.
- Giữ progress model, app bar và footer nhất quán trong cùng state family.

### ZLP-P03 — Thiết kế theo state family, không theo happy-path frame

- Tối thiểu xét `default`, `loading`, `success`, `empty`, `error` và `retry`;
  thêm `pending`, `permission`, `timeout`, `partial` khi domain cần.
- Đặt các state cạnh nhau để review content preservation, navigation và CTA.
- Loading/skeleton phải giữ geometry đủ gần content thật để tránh layout jump.
- Không dùng một generic error cho các lỗi có recovery khác nhau.

### ZLP-P04 — Giữ ổn định các anchor của hành trình

- App bar, progress, content edge, footer và safe area phải ổn định giữa các
  screen liên tiếp.
- Back, close và home mang semantic khác nhau; khai báo đích đến cụ thể.
- Một component lặp lại phải dùng cùng recipe/variant trừ khi có business reason
  được ghi nhận.

### ZLP-P05 — Hiển thị đúng thông tin ở đúng tầng

- Đặt dữ liệu cần để ra quyết định trên main surface.
- Đưa chi tiết bổ sung, lựa chọn phụ hoặc disclosure vào tray/bottom sheet/vùng
  mở rộng khi Design System có pattern phù hợp.
- Không giấu phí, tổng tiền, đối tượng nhận, consent hoặc điều kiện quan trọng
  sau interaction phụ.
- Sau khi đóng overlay, người dùng phải quay về đúng context trước đó.

### ZLP-P06 — Tận dụng dữ liệu đã biết, nhưng luôn cho kiểm tra

- Prefill dữ liệu đáng tin cậy từ context, scan hoặc lựa chọn trước.
- Phân biệt rõ dữ liệu hệ thống nhận diện, dữ liệu gợi ý và dữ liệu user xác
  nhận.
- Giữ dữ liệu đã nhập qua validation/error/retry; không bắt nhập lại nếu không
  có lý do bảo mật.
- Với hành động quan trọng, cho user review và sửa trước khi xác nhận.

### ZLP-P07 — Recovery phải nằm gần lỗi và giữ được tiến độ

- Validation xuất hiện tại field/action gây lỗi và chỉ rõ cách sửa.
- Error state phải có đường `retry`, `edit`, `choose another method` hoặc exit
  hợp lý.
- Không xóa dữ liệu hợp lệ khi một phần của flow thất bại.
- Nếu hệ thống chưa có kết quả cuối, dùng `pending` và giải thích điều gì xảy ra
  tiếp theo thay vì báo thất bại.

### ZLP-P08 — Trạng thái và visual phải cùng semantic

- Dùng illustration cho education, empty và outcome có trọng lượng cảm xúc.
- Dùng icon cho control hoặc semantic compact; không thay illustration bằng
  icon nhạt chỉ để lấp chỗ trống.
- Success, pending, warning và fail phải khác nhau bằng hierarchy, copy và asset
  hợp lệ—not chỉ bằng màu.
- Không chế icon/illustration theo “style gần giống”. Nếu library không có,
  đánh dấu `NOT FOUND` hoặc `CUSTOM ILLUSTRATION — UXD REQUIRED`.

### ZLP-P09 — Xác nhận trước hành động khó đảo ngược

Khi hành động có hậu quả tài chính, pháp lý, định danh hoặc khó hoàn tác, hiển
thị đối tượng, dữ liệu chính, nguồn thực hiện, phí/điều kiện và primary
confirmation. Result page phải cho biết outcome, chi tiết tham chiếu và next
action phù hợp; không suy outcome từ màu hoặc animation.

### ZLP-P10 — List/search ưu tiên khả năng quét và recovery

Nhóm item theo logic người dùng hiểu, dùng spacing/divider có chủ đích, giữ
filter/search state khi quay lại, và thiết kế riêng `no recent data`, `no
result`, `short query`, `loading` và `load more/expand`.

### ZLP-P11 — Guidance xuất hiện tại điểm cần quyết định

Đặt explanation trước field/choice khó, dùng neutral information treatment cho
guidance trung tính, và chỉ dùng warning khi có rủi ro hoặc hành động cần sửa.
Không biến body copy thành tooltip/callout chỉ để tăng độ nổi.

### ZLP-P12 — Motion phải mô tả được để build

Chỉ dùng motion khi nó giải thích continuity, progress hoặc outcome. Handoff
phải ghi trigger, start/end state, duration, easing và reduced-motion/fallback;
thiếu spec thì coi là warning, không để dev tự đoán.

## Cách áp dụng khi tạo wireframe

1. Từ product brief, chọn principle ID liên quan đến goal, journey và state
   family.
2. Ghi các principle ID vào wireframe prompt và mô tả chúng thành yêu cầu quan
   sát được: hierarchy, information order, CTA, guidance, state coverage và
   recovery.
3. Tạo static screens/state library; biểu diễn interaction intent bằng
   annotation hoặc user-flow arrow.
4. Không yêu cầu tool tạo interactive prototype, animation wiring hoặc flow
   starting point ở Stage 2–3.
5. Review canonical wireframe theo universal principles trước khi freeze. Ghi
   deviation có chủ đích và lý do; không dùng principle để giả lập Design
   System compliance.

## Cách áp dụng ở Step 3.5

1. Chọn tối đa 3 principle ID liên quan nhất cho mỗi state family.
2. Giữ Option A sát canonical wireframe.
3. Dùng Option B/C để thử composition khác dựa trên principle, không đổi
   business rule hoặc component allowlist.
4. Ghi `Applied principles`, khác biệt, trade-off và warning vào decision log.
5. Nếu principle không phù hợp context, ghi `NOT APPLICABLE`; không ép dùng.
6. UXD reference riêng của PO chỉ giúp diễn giải principle trong product
   context và tạo option phù hợp; không tạo thêm một hệ principle song song.
