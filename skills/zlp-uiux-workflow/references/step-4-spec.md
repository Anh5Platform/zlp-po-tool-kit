# Step 4 production specification

## Mục lục

1. Inputs
2. Discovery
3. Build
4. Prototype
5. Promotion

## 1. Inputs

- Target PO Prototype Kit file và tên project Section.
- Approved option decision rows.
- Component recipe and interaction graph.
- Library allowlist.
- Warning log.
- Figma mode và kit/library version.

## 2. Discovery

### free-local-kit

1. Confirm approved option frame was created by Local Bridge.
2. Confirm frame kit version/spec provenance and no hidden warning.
3. Xác nhận option nằm trong project Section trên `01 — OPTIONS`, rồi chọn đúng
   một option cho mỗi screen.
4. Verify promoted clone still contains local instances and has no detach.
5. Bấm **Duyệt lựa chọn & tạo prototype**; Bridge promote đủ screens rồi mới
   wire từ approved spec.
6. Đặt selected entry frame làm flow starting point trong Prototype panel.
7. Do not expect live library updates or published component keys.

### workspace-library

Theo official `figma-generate-design`:

1. Check Code Connect nếu có.
2. Inspect approved/existing screens dùng cùng library.
3. List libraries added/available.
4. Search unresolved components trong allowlist.
5. Resolve component properties, variables và styles.

Không mutate trước khi component recipe resolve đủ hoặc warning được ghi.

## 3. Build

- Dùng promoted frame trong project Section trên
  `02 — CANONICAL & PROTOTYPE`; không rebuild option đã chọn.
- Assemble bằng imported instances.
- Dùng Auto Layout cho quan hệ nội dung.
- Dùng exposed text/boolean/variant properties.
- Không detach instance để sửa text hoặc nested content.
- Không hardcode token có thể resolve.
- Preserve canonical content và journey progress.
- Build state family cùng batch.

Nếu `NOT FOUND`:

1. Không tạo substitute ẩn.
2. Đặt warning frame ngoài production screen.
3. Ghi required owner/decision.
4. Tiếp tục phần độc lập nếu layout không phụ thuộc.

## 4. Prototype

- Set correct flow starting point.
- Wire all approved transitions.
- Overlay dùng đúng open/close behavior.
- Preserve scroll position/data khi specification yêu cầu.
- External link phải được verified/approved.
- Kiểm tra reachability từ entry point.
- Không dùng variable conditions/expressions trong `free-local-kit`.

## 5. Promotion

Option chỉ trở thành canonical khi:

- Visual QA pass.
- Compliance counts pass.
- Prototype QA pass.
- PO/UXD review screenshot hoặc live Figma.

Giữ option frames làm evidence hoặc archive theo project policy; không sửa đè
baseline trước approval.

Với tài khoản Starter, xuất thêm `09-handoff.md` vì không có Dev Mode.
