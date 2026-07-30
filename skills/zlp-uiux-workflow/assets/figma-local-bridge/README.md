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

1. Dùng Figma Desktop, mở file project chứa PO Prototype Kit.
2. Chọn **Plugins → Development → Import plugin from manifest**.
3. Chọn file `manifest.json` trong thư mục này.
4. Chạy **ZaloPay PO UIUX Bridge**.

Plugin không đọc token và không gửi dữ liệu tới Internet. Network allowlist chỉ
có `http://127.0.0.1:3847`, là Local Intake chạy trên chính máy PO.

## Luồng sử dụng

1. Agent hướng dẫn cài Local Intake một lần bằng
   `scripts/setup_local_wireframe_intake.py`; restart AI client.
2. Trong Figma, chọn một hoặc nhiều screen frames, hoặc một section có screen
   frames trực tiếp bên trong.
3. Bấm **Sync selected wireframes to agent**. Agent gọi
   `list_wireframe_screens`, rồi chỉ đọc outline/preview của state family đang
   xử lý. Không export PDF/PNG thủ công.
4. Bấm **Scan / Refresh PO Kit** một lần. Chỉ scan lại khi kit thay đổi.
5. Bấm **Download catalog** và lưu file local. Không paste toàn bộ JSON vào chat.
6. Agent query lát nhỏ bằng:

   ```bash
   python3 ../../scripts/query_component_catalog.py <catalog.json> \
     --search button --search progress --limit 30
   ```

7. Agent trả về `option-spec.json` theo `spec.schema.json`.
8. Mở JSON trong plugin, bấm **Validate**.
9. Chỉ khi toàn bộ component/style resolve chính xác, bấm
   **Create option board**.
10. Review option A/B/C. Chọn đúng một top-level option frame và bấm
   **Promote selected**, hoặc kéo cả frame tới vùng canonical.
11. Sau khi promote đủ canonical screens, bấm **Wire prototype**. Bridge nối các
   reaction trong spec; PO chỉ cần đặt selected entry frame làm flow starting
   point trong Prototype panel.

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
- Figma Plugin API không expose setter cho flow starting point; Bridge select
  entry frame để PO đặt starting point bằng một thao tác trong Prototype panel.
- Kit version được đọc từ shared plugin data nếu Library Owner đã stamp; nếu
  chưa có, catalog trả `UNSTAMPED` và plugin cảnh báo.
