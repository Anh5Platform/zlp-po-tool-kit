# ZaloPay Design Optioning

Step 3.5 là một **design decision gate**, không chỉ là component audit. Chưa
được dựng polished final screens hoặc nối prototype ở stage này. Interaction
graph chỉ là specification đầu vào cho Step 4.

## Chuẩn bị

1. Đọc `step-3-5-spec.md`.
2. Đọc `product-design-principles.md`; chọn principle liên quan theo state
   family, không áp toàn bộ checklist lên mọi screen.
3. Xác nhận canonical screen set đã ingest từ Stitch ZIP, file Figma riêng và
   Figma mode. Chỉ dùng connector/Local Intake nếu PO chủ động chọn live-sync.
4. Với `free-local-kit`, kiểm tra local kit version/components. Với
   `workspace-library`, kiểm tra live library. Không suy luận từ tên hoặc
   screenshot.
5. Review theo state family, không review từng frame cô lập.
6. Với `free-local-kit`, Bridge đã lưu catalog trong installation gate. Query
   lát nhỏ từ catalog cache theo từng region/UI noun. Catalog là evidence bắt
   buộc để sinh option-spec; không yêu cầu PO download hoặc attach JSON.
7. Đọc mọi URL trong `sources.uxdReferenceUrls` như design UXD đã chốt để
   release. Tóm tắt precedent riêng của project và cho PO confirm; không yêu
   cầu metadata cho từng link. Dùng reference để diễn giải universal principle
   trong product context, không tạo hệ principle khác.

Không đưa toàn bộ catalog vào prompt. Mặc định query lát nhỏ từ cache. Script:

```bash
python3 <skill-dir>/scripts/query_component_catalog.py <catalog.json> \
  --search navigation --search progress --search button --limit 30
```

Chỉ đọc slice trả về. Query bổ sung khi element chưa có candidate; không tăng
`--limit` để thay cho query đúng từ khóa.

## Pass A — Inventory

Với từng screen/state:

- Ghi mục tiêu, entry/exit, primary/secondary action.
- Inventory 100% visible elements theo region.
- Ghi content bắt buộc giữ và khác biệt có chủ đích so với wireframe.
- Xác định progress model, navigation anchor, footer anchor và safe area.

## Pass B — Mapping

Map mỗi element thành:

- `EXACT`: đúng component và variant.
- `PROBABLE`: có candidate nhưng cần usage/property confirmation.
- `NOT FOUND`: không có component phù hợp; không tự chế.
- `INVALID USAGE`: có component nhưng sai semantic guideline.
- `CONTENT ONLY`: chỉ đổi property/text của một instance hợp lệ.

Ghi kit/library, component name và local node reference hoặc published key nếu
tool trả về, variant/properties, confidence và evidence. Không ước lượng token
không đọc được.

## Pass C — Optioning

Tạo 2–3 option cho **mỗi screen/state**, ngay trong Step 3.5:

- A — sát wireframe nhất.
- B — tối ưu clarity/guidance.
- C — optional, dùng khi có direction hợp lệ thứ ba.

Giữ nguyên business rule, copy đã khóa, interaction intent và approved component
families. Chỉ thay đổi composition, density, hierarchy, surface treatment,
illustration treatment hoặc CTA hierarchy trong giới hạn Design System.

Áp dụng tối đa 3 principle ID từ `product-design-principles.md` và UXD reference
như precedent cho composition/interaction, không dùng chúng làm component
source. Khi reference cũ xung đột Design System hiện hành, Design System thắng
và ghi warning.

Mỗi option phải có:

- Component recipe cụ thể.
- Wireframe/thumbnail composition đủ để PO digest.
- Điểm khác baseline.
- Principle ID đã áp dụng.
- Trade-off và recommendation.
- `NOT FOUND`/custom illustration label nếu có.

Không tạo option bằng cách duplicate rồi chỉ đổi tên hoặc đổi màu.

### Render option trong `free-local-kit`

1. Sinh một `option-spec` version 2 theo
   `../assets/figma-local-bridge/spec.schema.json`.
2. Tham chiếu exact name khi duy nhất; nếu catalog đánh dấu `ambiguous`, dùng
   `ref` chính xác theo path. Không chọn đại một asset trùng tên.
3. Ưu tiên exposed TEXT property. Nếu component không expose, chỉ dùng
   `textOverrides` với exact `textSlots` path từ catalog; không detach hoặc sửa
   master component.
4. Mỗi screen group có 2–3 option; option A sát wireframe, B/C khác biệt có chủ
   đích.
5. Agent chạy `scripts/queue_option_spec.py <option-spec.json>`.
6. Hướng dẫn PO bấm **Tạo design options** trong Bridge; Bridge tự fetch,
   validate và tạo board. PO không mở JSON và không bấm Validate.
7. Đọc/review output board trước approval.

Mỗi spec chỉ chứa một state family hoặc tối đa 4 screens. Dùng cùng component
recipe cho element lặp lại; không gửi lại catalog hoặc rationale của batch đã
approve.

Không yêu cầu PO drag từng local instance. PO chọn đúng một top-level option
frame cho mỗi screen rồi bấm **Duyệt lựa chọn & tạo prototype**.

## Pass D — State-family review

Đặt các state cạnh nhau:

```text
Default → Loading → Success
        ↘ Error → Retry
```

Kiểm tra progress, app bar, CTA placement, illustration family, content
preservation và đường quay lại.

## Pass E — Approval

Ghi lựa chọn vào `04-option-decision-log.md`. Một screen chỉ được `APPROVED` khi:

- Inventory hoàn tất.
- Mapping/warnings có owner.
- PO chọn option.
- UXD acknowledge `PROBABLE`, `NOT FOUND`, `INVALID USAGE` hoặc custom
  illustration.
- Interaction intent được khóa.

Chỉ bàn giao approved recipe sang Step 4. Không để Step 4 tự chọn direction.
