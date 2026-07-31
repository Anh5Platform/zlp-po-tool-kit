# ZaloPay Figma Production

Step 4 là production. Không exploration, không tự chọn option, không thay đổi
wireframe intent.

## Prerequisites

1. Đọc `step-4-spec.md` và `qa-checklist.md`.
2. Yêu cầu target Figma URL và approved option decision log.
3. Đọc `project.json` để chọn execution path:
   - `free-local-kit`: option boards đã được Local Bridge tạo; Promote selected.
   - `workspace-library`: official `figma-use` + `figma-generate-design`.
4. Xác nhận kit version hoặc published library trước khi build.
5. Không mutate nếu screen chưa `APPROVED`.
6. Với `free-local-kit`, xác nhận đúng ba page chuẩn và `starterAudit=READY`.

## Build theo batch

Xử lý một state family hoặc tối đa 3–4 screens mỗi batch:

1. Resolve approved option frame và verify kit/library provenance.
2. Với `free-local-kit`, Promote selected option; không dựng lại từ đầu.
3. Với `workspace-library`, assemble approved recipe bằng published instances.
4. Thay text qua exposed text properties khi có; không detach để sửa.
5. Dùng Illustration System asset đã approve.
6. Nếu asset/component không resolve được, đặt warning frame ngoài production
   screen và dừng phần phụ thuộc.
7. Chụp/đọc lại output và sửa lỗi của batch trước khi sang batch tiếp theo.

## Quy tắc cứng

- Detached local/published instances: `0`.
- Unapproved custom UI components: `0`.
- Không vẽ lại logo/icon/library asset.
- Không hardcode font, color, effect hoặc radius khi token/style tồn tại.
- Không dùng component chỉ vì visual gần giống nếu semantic usage sai.
- Không thêm fill, card, tooltip, Inform hoặc emphasis ngoài approved option.
- Custom illustration chỉ được dùng nếu decision log ghi rõ owner/approval; không
  giả mạo published asset.
- Một journey chỉ có một progress model.
- Mọi loading/error/success state giữ cùng journey progress với default state.

## Prototype

Đọc interaction graph đã approve và nối:

- Primary/secondary/back actions.
- Loading, success, error, retry, permission và confirmation states.
- Overlay close/dismiss.
- Resume và external handoff.

Không tạo dead end ngoài terminal state có chủ đích.

Với `free-local-kit`, encode graph trong `option-spec.prototype`. Sau khi PO
chọn đúng một option cho mỗi screen, nút **Duyệt lựa chọn & tạo prototype**
thực hiện tuần tự: validate selection → promote đủ canonical screens → wire
prototype. Bridge select entry frame; PO chỉ đặt flow starting point trong
Prototype panel vì Plugin API không có setter tương ứng.

Chỉ dùng interaction cơ bản mà Figma Starter chạy được:
`ON_CLICK`/`AFTER_TIMEOUT` và
`NAVIGATE`/`OVERLAY`/`BACK`/`CLOSE`/`URL`. Không dùng variables,
conditional actions hoặc expressions.

## QA và handoff

Chạy checklist sau từng batch và final pass. Ghi evidence vào
`08-production-qa.md`, gồm:

- Component source/variant/property.
- Detached/unmapped/hardcoded counts.
- Typography và icon/illustration source.
- Progress consistency.
- Overflow/layout issues.
- Prototype unreachable/dead-end states.
- Deviations và owner decision.

Chỉ promote option thành canonical screen sau khi batch QA pass.

Figma Starter không có Dev Mode. Final handoff bắt buộc kèm
`09-handoff.md`: screen/state map, component instance + property, text,
spacing/layout, token/style, interaction và warning. Dev có thể inspect file
bằng Design panel; tài liệu này là source bàn giao bổ sung, không chế lại token.
