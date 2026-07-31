# ZaloPay PO UIUX Bridge

Local Figma Development Plugin dành cho workflow `free-local-kit`. Plugin chạy
trong file Figma của PO và có ba nhiệm vụ:

1. Sync đúng wireframe selection tới Local Wireframe Intake trên
   `127.0.0.1`; không upload cloud.
2. Scan local components/styles của PO Prototype Kit thành compact catalog JSON
   và cache local theo file.
3. Validate rồi dựng tự động 2–3 option UI hoàn chỉnh từ design-spec JSON.

PO không tự ráp component. PO chỉ review các option frame đã được tạo, kéo cả
frame mình chọn hoặc dùng **Promote selected** để đưa option vào khu vực
canonical.

## Cài đặt

1. Trên Figma Web, mở canonical Design System và chọn **Duplicate to Drafts**.
2. Agent chạy `scripts/bootstrap.py --client auto --apply --open`; source được
   copy vào thư mục local ổn định và manifest được reveal.
3. Trong bản duplicate, chọn **Open in desktop app**. Nếu không mở được, cài
   [Figma Desktop](https://www.figma.com/downloads/) rồi thử lại.
4. Chọn **Plugins → Development → Import plugin from manifest**.
5. Chọn file `manifest.json` vừa được reveal.
6. Chạy **ZaloPay PO UIUX Bridge**.
7. Bấm **Hoàn tất cài đặt**. Bridge tự Setup 3-page, scan catalog, audit font
   và chạy Aha demo.

Không build plugin và không copy code. Figma không có API duplicate file hoặc
cài Development Plugin, nên trên máy mới PO chỉ xác nhận Duplicate to Drafts,
mở bản duplicate bằng Desktop và chọn manifest một lần.

`kitVersion=UNSTAMPED` chỉ là warning provenance. Nếu Scan tạo catalog và các
component/style được resolve chính xác, Stage 3.5 được tiếp tục; không yêu cầu
một file Prototype Kit khác.

Plugin không đọc token và không gửi dữ liệu tới Internet. Network allowlist chỉ
có `http://127.0.0.1:3847`, là Local Intake chạy trên chính máy PO.

## Luồng sử dụng

1. Bootstrap cài Fast Mode relay; không cần restart AI client.
2. PO attach Stitch ZIP vào agent. Agent ingest và query catalog cache:

   ```bash
   python3 ../../scripts/query_component_catalog.py <catalog.json> \
     --search button --search progress --limit 30
   ```

3. Agent tạo `option-spec` v2 và chạy `queue_option_spec.py`.
4. PO bấm **Tạo design options**. Bridge tự fetch, validate và tạo board.
5. PO chọn đúng một top-level option frame cho mỗi screen.
6. PO bấm **Duyệt lựa chọn & tạo prototype**. Bridge promote toàn bộ lựa chọn,
   sau đó nối interaction. PO chỉ đặt selected entry frame làm flow starting
   point trong Prototype panel.

Live-sync Figma là Advanced: bật MCP, chọn frames và bấm Sync. Đây không phải
đường mặc định.

## Strict mode

- Chỉ resolve local component/component set và local styles theo tên chính xác.
- Không import library từ xa.
- Không detach instance.
- Nội dung trong instance chỉ thay qua exposed component properties; không sửa
  nested structure. Khi library chưa expose text property, `textOverrides`
  được phép đổi đúng TEXT layer theo exact catalog path; instance vẫn attached,
  master component không bị sửa và selector mơ hồ sẽ fail.
- Không tạo component, component set, style hoặc variable mới.
- Frame/layout do plugin tạo chỉ dùng để compose màn hình.
- Layout containers luôn transparent; card/surface phải là local component,
  không được dựng bằng raw fill/radius.
- Text bắt buộc dùng local text style; screen/text fill chỉ được tham chiếu local
  paint style.
- Tên bị trùng hoặc dependency bị thiếu làm toàn bộ spec fail trước khi apply.
- Catalog không fail toàn bộ khi kit có tên trùng. Asset trùng tên được đánh dấu
  `ambiguous` và có `ref` + `path`; spec phải dùng `ref` chính xác. Bridge không
  tự chọn một bản bất kỳ.
- Apply tạo một board mới; không sửa hoặc xóa screen cũ.
- Runtime chỉ chấp nhận đúng ba page
  `00 — PO KIT`, `01 — OPTIONS`, `02 — CANONICAL & PROTOTYPE`; không tạo page
  thứ tư.

## Giới hạn MVP

- Local Intake chỉ nhận dữ liệu khi PO bấm Sync; snapshot giữ trong RAM và bị
  thay thế ở lần sync tiếp theo.
- Mỗi lần sync tối đa 24 screen frames, 4.000 outline nodes/screen và preview
  rộng tối đa 780 px. Chọn một state family mỗi lượt để giảm token.
- Local Intake phải đang chạy trong Codex/Claude Code. Nếu agent restart và
  status `EMPTY`, PO bấm Sync lại; không cần export file.
- Tối đa 50 screen groups, 3 options/screen và 1.500 nodes/spec.
- Khuyến nghị runtime: một state family hoặc tối đa 4 screens/spec.
- Validate/apply chỉ load component/style được spec tham chiếu từ cache; không
  scan lại toàn file.
- Nếu component/style đổi ID hoặc tên, plugin fail rõ `cache stale`; rescan thay
  vì fallback hoặc tự chế.
- Hỗ trợ `ON_CLICK`/`AFTER_TIMEOUT` và
  `NAVIGATE`/`OVERLAY`/`BACK`/`CLOSE`/`URL`.
- Không hỗ trợ variable conditions/expressions; đây là chủ đích để prototype
  chạy trên Figma Starter.
- Figma Plugin API không expose setter cho flow starting point; Bridge select
  entry frame để PO đặt starting point bằng một thao tác trong Prototype panel.
- Kit version được đọc từ shared plugin data nếu Library Owner đã stamp; nếu
  chưa có, catalog trả `UNSTAMPED` và plugin cảnh báo.
