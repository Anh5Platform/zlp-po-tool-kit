# Portable release for Library Owner

Tài liệu này dành cho maintainer tạo một ZIP nội bộ “attach once”. PO nhận ZIP
không cần làm các bước release dưới đây.

## Kiểm tra canonical source

1. Mở
   [Design Systems ZaloPay 2.0](https://www.figma.com/design/1GnppnFn5oz8OMn7N5SSTP/Design-Systems-Zalopay-2.0)
   trên Figma Web.
2. Xác nhận PO có thể chọn **Duplicate to Drafts**.
3. Chạy Bridge **Hoàn tất cài đặt** trên một bản duplicate thử nghiệm.
4. Xác nhận scan, Starter audit và Aha demo.

## Build một ZIP

```bash
python3 scripts/build_portable_bundle.py \
  --output "<zlp-uiux-workflow-portable-version.zip>" \
  --release "<version>"
```

Builder đóng gói:

- workflow skill và onboarding contract;
- idempotent bootstrap;
- Local Bridge;
- Fast Mode relay và optional Local Intake MCP;
- canonical Design System URL;
- onboarding wizard một CTA mỗi lượt; Bridge được copy ra
  `~/Desktop/ZaloPay UIUX Bridge Plugin`, ưu tiên auto-import bằng computer-use
  sau approval và chỉ fallback sang một thao tác chọn manifest trong Figma.

Font binary không được đóng gói. Installer audit SF Pro Display trên máy PO và
chỉ điều hướng tới Apple Fonts chính thức khi thiếu.

## Git và phân phối

Không commit portable ZIP vào Git history. Git lưu source, tests và builder.
Phát ZIP qua kênh nội bộ được phê duyệt hoặc GitHub Release asset nếu repository
policy cho phép; ghi SHA-256 từ output của builder.

## Release gate

Trước khi phát:

1. `python3 scripts/test_portable_setup.py`
2. `python3 scripts/test_local_wireframe_intake.py`
3. validator của `contribute-po-toolkit-skill`
4. giải nén ZIP trên một tài khoản PO thử nghiệm;
5. attach ZIP vào Codex/Claude Code có filesystem + shell;
6. xác nhận agent chưa hỏi project trước installation status `READY`;
7. attach một Stitch ZIP thử nghiệm, xác nhận agent queue spec và PO chỉ cần
   **Tạo design options** → chọn một option/screen → **Duyệt lựa chọn & tạo
   prototype**.
