# Figma Starter compatibility

Package dùng Figma Starter như baseline, không yêu cầu paid seat.

## Contract bắt buộc

- Mở canonical Design System và chọn **Duplicate to Drafts**.
- Chạy Bridge **Hoàn tất cài đặt**.
- File có đúng ba page:
  `00 — PO KIT`, `01 — OPTIONS`, `02 — CANONICAL & PROTOTYPE`.
- Component, style, icon và asset đều local trong cùng file.
- Mỗi project là một top-level Section; không tạo page riêng.
- `fontAudit=READY` và `starterAudit=READY` trước khi bắt đầu project.
- Bridge chỉ nối prototype cơ bản, không dùng variable conditions/expressions.
- Handoff dev bằng canonical screens + `09-handoff.md`, không phụ thuộc
  Dev Mode.

## Điều package tự xử lý

- Bootstrap cài Bridge và Fast Mode relay.
- Bridge scan catalog local, audit font/page và chặn apply nếu kit sai cấu trúc.
- Bridge tự route option/canonical sang đúng page và project Section.
- Bridge có một nút **Hoàn tất cài đặt** để chuẩn hóa bản duplicate, scan,
  audit font và chạy Aha demo.

## Giới hạn còn lại

- Không publish team library/cross-file library.
- Không Dev Mode.
- Draft collaborator trên Starter là view-only; mỗi PO nên làm trên Draft cá
  nhân hoặc chia sẻ link view.
- Version history ngắn hơn paid plan; final gate phải export `.fig` backup.

Nguồn Figma:

- [Starter plan overview](https://help.figma.com/hc/en-us/articles/13838684089751-Starter-plan-overview)
- [Create and manage pages](https://help.figma.com/hc/en-us/articles/360038511293-Create-and-manage-pages)
- [Import files into Figma](https://help.figma.com/hc/en-us/articles/360041003114-Import-files-into-Figma)
- [Publish a library](https://help.figma.com/hc/en-us/articles/360025508373-Publish-a-library)
- [Create a plugin for development](https://help.figma.com/hc/en-us/articles/360042786733-Create-a-plugin-for-development)
