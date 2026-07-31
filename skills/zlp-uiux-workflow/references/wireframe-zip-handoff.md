# Stitch ZIP handoff

## Mục tiêu

Đưa toàn bộ static wireframe và state library từ Stitch về Claude/Codex bằng
một file local, tránh URL scan, browser login, quyền project và token dùng để
đọc lại cùng một nội dung.

## Sau khi prompt sẵn sàng

Agent luôn kết thúc bằng:

1. Link bấm được: [Mở Google Stitch](https://stitch.withgoogle.com/).
2. Yêu cầu PO paste prompt và chỉnh static wireframes.
3. Nhắc rõ Stage 2–3 không nối prototype.
4. Hướng dẫn trả kết quả bằng ZIP, không phải URL.

## PO export

1. Trong project Stitch, chọn **More** trên toolbar.
2. Chọn **Download** hoặc dùng `Shift + D`.
3. Chờ download hoàn tất.
4. Giữ nguyên file ZIP và attach vào Claude/Codex.

Không yêu cầu PO zoom từng màn hình, export PNG riêng, share project hoặc cấp
quyền tài khoản Stitch.

## Agent ingest

Khi thấy ZIP attachment, tự xác định local path rồi chạy:

```bash
python3 scripts/ingest_wireframe_zip.py "<attached.zip>" \
  --project-dir "<project-dir>"
```

Script kiểm tra path traversal, symlink, nested archive, executable và giới hạn
giải nén; sau đó giữ một local `source.zip`, tạo `wireframe-index.json` và tự
ghi hai path vào:

- `sources.wireframeArchive`
- `sources.wireframeIndex`

Đọc index một lần. Ưu tiên `design.md` nếu có, nhóm ảnh theo filename/folder và
chỉ mở ảnh full-resolution của state family đang xử lý. Không nạp toàn bộ ảnh
vào context.

Sau khi audit/freeze và tạo `option-spec` v2, agent tự queue batch:

```bash
python3 scripts/queue_option_spec.py "<option-spec.json>"
```

Sau đó chỉ hướng dẫn PO mở Bridge và bấm **Tạo design options**. Không yêu cầu
PO tải catalog, mở JSON, validate JSON hoặc nhập lại file.

Nếu ZIP không có image, yêu cầu PO chạy lại **More → Download** cho toàn bộ
project. Không tự chuyển sang URL scan.

## Khi nào dùng URL

Chỉ dùng Stitch/Figma URL khi PO chủ động muốn live collaboration và môi trường
đã có connector/browser session phù hợp. URL không phải required input của
Stage 2–3.
