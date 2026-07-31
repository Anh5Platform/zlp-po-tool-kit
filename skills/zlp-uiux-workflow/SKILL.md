---
name: zlp-uiux-workflow
description: >-
  Điều phối và onboarding workflow UIUX cho PO/PM ZaloPay từ idea, UX ticket và
  wireframe tới design-system mapping, nhiều design options, Figma prototype và
  dev-ready handoff. Dùng khi người dùng muốn bắt đầu, tiếp tục, kiểm tra trạng
  thái hoặc được hướng dẫn từng bước cho một project prototype; khi họ nói
  “start UIUX project”, “onboard workflow”, “từ idea tới prototype”, “resume
  project”, “wireframe sang Figma”, hoặc chưa biết bước tiếp theo cần làm gì.
---

# ZaloPay UIUX Workflow

Điều phối stage, artifact và approval gate. Không nhảy từ exploration sang
production.

## Bắt đầu

0. **Readiness gate chạy trước mọi thay đổi setup.** Nếu package được attach
   dưới dạng ZIP, giải nén, đọc `START_HERE.md` và `INSTALL.json`, chạy
   `scripts/bootstrap.py` dry-run rồi vận hành `onboardingWizard` theo đúng thứ
   tự. Không hiển thị toàn bộ checklist. Mỗi câu trả lời chỉ có đúng một CTA,
   chờ PO xác nhận ngắn rồi mới hiện CTA kế tiếp:
   canonical Design System trên Figma Web → Duplicate to Drafts → approval
   setup tự động → mở bản duplicate bằng Figma Desktop → import Bridge →
   **Hoàn tất cài đặt**.
   Trước mỗi CTA web, tự kiểm tra browser capability. Nếu có internal browser
   connector/tool và tool trả về tab hiển thị đúng URL, tự mở trong browser nội
   bộ rồi chỉ yêu cầu PO thực hiện thao tác còn lại trên trang. Không coi exit
   code thành công của shell `open`, `start` hoặc `xdg-open` là bằng chứng có
   tab phía người dùng. Chỉ dùng browser hệ thống khi đọc lại được tab/URL đang
   hiển thị; nếu không thì hiện hyperlink Markdown ngay. Không nói “tab vừa
   mở”, “trang vừa mở” hoặc “browser đã mở” khi chưa có visible-tab evidence.
   Việc mở URL cũng không chứng minh đã đăng nhập hoặc hoàn tất; chờ PO xác
   nhận.
   Riêng bước `IMPORT_BRIDGE`, ưu tiên tự điều khiển Figma Desktop qua
   computer-use khi client thực sự có capability đó và PO approve. Không dùng
   Figma MCP hoặc một plugin khác để tuyên bố đã cài Bridge: Figma không cung
   cấp API cài local development plugin. Nếu không có computer-use, bootstrap
   đã copy toàn bộ plugin vào `~/Desktop/ZaloPay UIUX Bridge Plugin`; mở/reveal
   thư mục này và chọn `manifest.json`. Không bắt PO tìm trong
   `.zlp-uiux-workflow/runtime`. Resolve đường dẫn tuyệt đối của
   `assets/onboarding/import-bridge-plugin-menu.png` và render/attach ảnh ngay
   trong cùng câu trả lời trước CTA. Sau ảnh chỉ đưa
   **Plugins → Development → Import plugin from manifest…** và đường dẫn
   manifest tuyệt đối. Chỉ nói “xem hình” khi ảnh đã thực sự được render; nếu
   client không render inline, mở asset local rồi đưa đường dẫn tuyệt đối.
   Figma Desktop không phải điều kiện của bước mở/duplicate Design System; chỉ
   yêu cầu khi tới bước cài/chạy Local Bridge. Nếu thao tác **Open in desktop
   app** không hoạt động, lúc đó mới đưa CTA tải Figma Desktop.
   Không kiểm tra font trước. Chỉ khi Bridge **Hoàn tất cài đặt** trả
   `FONT_ACTION_REQUIRED`, tự nhận diện macOS hay Windows và chỉ đưa đúng CTA
   cho hệ điều hành đó. Nếu runtime trả Linux/unknown, hỏi đúng một câu
   **“Bạn đang dùng macOS hay Windows?”**, rồi chạy lại preview/apply với
   `--host-platform macos` hoặc `--host-platform windows`. Không suy OS của PO
   từ OS container. Không giải thích lý do trong hướng dẫn setup; chỉ nêu link,
   thao tác và kết quả cần xác nhận. Ngay sau khi PO xác nhận duplicate Design
   System, xin một approval gộp và chạy `--apply --open
   --readiness-confirmed`. Không hỏi project name, idea, domain, wireframe hay
   Figma URL trước khi installation status trả `READY`. Sau khi import Bridge,
   chỉ hướng dẫn bấm **Hoàn tất cài đặt**. Bridge tự chuẩn hóa kit, scan
   catalog, audit font và chạy Aha demo trong một lượt. Kiểm tra bằng
   `scripts/installation_status.py`; chỉ dùng MCP status tool khi PO bật
   live-sync nâng cao.
   Maintainer tạo ZIP theo `references/portable-release.md`.
1. Sau khi installation `READY`, đọc `references/workflow.md`; với project mới đọc thêm
   `references/onboarding.md`, `references/dependencies.md` và
   `references/wireframe-zip-handoff.md`. Chỉ đọc
   `references/local-wireframe-intake.md` khi PO muốn live-sync Figma. Trước
   khi tạo wireframe prompt, đọc `references/product-design-principles.md`.
   Với `free-local-kit`, đọc `references/figma-starter.md` trong installation
   gate.
2. Không chạy lại bootstrap theo từng project. Nếu installation chưa `READY`,
   tiếp tục đúng CTA của onboarding wizard; không biến dependency thiếu thành blocker trong
   một project đã bắt đầu.
3. Trong mọi hướng dẫn setup, không dùng từ chỉ vị trí UI không kiểm chứng như
   “thẻ ở trên”, “ảnh hướng dẫn”, “file phía trên”, “artifact bên cạnh” hoặc
   tương đương; cấm cả “tab vừa mở”, “trang vừa mở” khi không có visible-tab
   evidence. Chỉ đưa hyperlink Markdown đầy đủ cho URL web, đường dẫn local
   tuyệt đối trong code block và đúng một CTA tiếp theo. Không tuyên bố có
   ảnh/thẻ/attachment nếu chưa thực sự render hoặc đính kèm nó trong chính câu
   trả lời. Package không được tuyên bố có popup/nút native tùy biến. Khi client
   có UI hỏi lựa chọn/approval native thì dùng nó; nếu không, fallback là một
   hyperlink Markdown hoặc một CTA văn bản và câu xác nhận ngắn. Không render
   checklist, bảng readiness hay nhiều CTA cùng lúc.
4. Nếu resume, đọc `project.json`, chạy `scripts/validate_project.py`, sau đó chỉ
   tiếp tục stage chưa hoàn thành. Không đọc toàn bộ thư mục project.
5. Hỏi tối đa ba câu ngắn trong một lượt. Không hỏi lại thông tin đã có.
6. Khi đủ project name và domain, chạy `scripts/init_project.py`.
7. Mặc định `free-local-kit`; chỉ dùng `workspace-library` khi PO có quyền live
   library.
8. Không hỏi Design System URL hoặc UXD-link metadata. URL canonical đã có sẵn;
   PO chỉ cung cấp `uxdReferenceUrls[]` và wireframe source.

## Required inputs và outputs

Required inputs theo stage:

- Project name, product domain và điểm bắt đầu: idea hoặc wireframe.
- Canonical wireframe/state set trước Step 3.5. Mặc định nhận bằng Stitch ZIP
  attachment đã index local; không yêu cầu URL.
- Với `free-local-kit`: duplicate canonical Design System URL vào Drafts, chạy
  Bridge **Hoàn tất cài đặt** (file đó được gọi là PO Prototype Kit),
  catalog JSON và
  canonical wireframe source từ ZIP hoặc snapshot do Bridge sync tới Local
  Intake.
- Với `workspace-library`: quyền đọc/ghi file và live library tương ứng.
- UXD reference URLs nếu PO có design đã bàn giao trước đây.

Outputs gồm project workspace có versioned stage artifacts, option decision
log, component mapping/warnings, canonical Figma screens, prototype graph, QA
evidence và dev handoff.

## Stage router

| Stage | Việc cần làm | Skill/dependency |
|---|---|---|
| INSTALL | Cài runtime/kit/Bridge, scan và hoàn tất Aha Moment | Portable ZIP + skill này |
| 0 | Preflight, chọn Figma mode, project config, kit/library allowlist | Skill này |
| 1 | Debate idea, UX ticket, principle-aware wireframe prompt | `zlp-ticket-tool` |
| 2 | Generate static wireframe và state library; download ZIP | Stitch/tool do PO chọn |
| 3 | PO chỉnh copy, layout, flow; freeze static canonical set | Skill này |
| 3.5 | Audit, component mapping, options, approval | `references/design-optioning.md` |
| 4 | Native Figma build, prototype và QA | `references/figma-production.md` |
| 5 | Handoff package và pilot retrospective | Skill này |

Dependency thiếu: báo rõ, hướng dẫn cài và chỉ tiếp tục phần độc lập.

## Context budget

Chỉ nạp artifact của stage hiện tại:

| Stage | Artifact được đọc mặc định |
|---|---|
| 0 | `project.json`, `00-preflight.md` |
| 1 | `project.json`, `01-product-brief.md`, `02-wireframe-prompt.md` |
| 2–3 | `project.json`, `02-wireframe-prompt.md`, `03-canonical-screen-set.md` |
| 3.5 | `project.json`, `03`–`07` |
| 4 | `project.json`, `04`–`08` |
| 5 | `project.json`, `08`–`10` |

- Không đọc lại artifact đã approve nếu stage hiện tại không phụ thuộc nó.
- Distill UXD references một lần vào `03-canonical-screen-set.md`. Chỉ mở lại
  link khi danh sách URL thay đổi hoặc PO yêu cầu re-audit.
- Với component catalog, không paste/nạp toàn bộ JSON vào model context. Query
  lát nhỏ bằng `scripts/query_component_catalog.py`, theo region/UI noun, tối
  đa 30 kết quả mỗi lượt.
- Mỗi spec chỉ chứa một state family hoặc tối đa 4 screens. Reuse approved
  recipe; không lặp lại mô tả dài trong prompt.
- Với Stitch ZIP, đọc `wireframe-index.json` một lần; sau đó chỉ inspect image
  của state family đang xử lý. Không nạp toàn bộ ảnh full-resolution.
- Với live snapshot, gọi `list_wireframe_screens` một lần; sau đó chỉ đọc
  outline/preview của state family đang xử lý.

## Quy tắc điều phối

- Lưu output vào file stage tương ứng.
- Chỉ thông báo **“Cài đặt hoàn tất”** khi installation status là `READY`;
  chỉ sau câu đó mới bắt đầu conversation flow của project.
- Aha Moment được Bridge chạy bên trong **Hoàn tất cài đặt**. Agent không hỏi
  project trước khi demo trả `COMPLETED`.
- Mỗi câu trả lời kết thúc bằng `Current stage`, `Completed`, `Next action` và
  `Blockers` nếu có.
- Không coi wireframe AI hoặc `DESIGN.md` là design-system compliant.
- Không bắt đầu Step 4 khi `04-option-decision-log.md` chưa khóa option cho các
  screen trong batch.
- Stage 1–3.5 chỉ mô tả interaction intent bằng state family, annotation,
  user-flow arrow hoặc `07-interaction-graph.md`. Không tạo prototype link,
  flow starting point, overlay wiring hoặc interaction trong Figma/Stitch.
- Chỉ Stage 4 được nối và kiểm thử interactive prototype sau khi option đã
  `APPROVED`.
- Không cho phép một cảnh báo biến mất giữa các stage; chuyển nó vào
  `06-warning-log.md` cho tới khi có owner và decision.
- Không upload library dump, internal asset hoặc credential.
- Khi tool có thể mutate Figma, nêu batch sẽ thay đổi gì trước khi chạy và kiểm
  tra lại ngay sau mỗi batch.

## Stage-specific rules

- Stage 1: gọi `zlp-ticket-tool`; áp dụng universal principles liên quan vào
  prompt rồi lưu `01-product-brief.md` và `02-wireframe-prompt.md`. Ngay khi
  prompt sẵn sàng, luôn đưa link bấm được
  `[Mở Google Stitch](https://stitch.withgoogle.com/)`, yêu cầu paste prompt và
  nêu bước trả kết quả bằng ZIP.
- Stage 2–3: dùng ID `S01`..., tạo static frames, đặt state family cạnh nhau;
  chỉ freeze sau khi PO duyệt copy, hierarchy, order, interaction intent và
  state coverage. Không nối prototype.
- Sau Stitch, hướng dẫn **More → Download** (`Shift + D`), giữ nguyên ZIP rồi
  attach vào chat. Tự chạy `scripts/ingest_wireframe_zip.py`, tạo
  `option-spec` v2 và chạy `scripts/queue_option_spec.py`; không hỏi URL,
  login, MCP, PDF/PNG hay yêu cầu PO mở JSON.
- Local Wireframe Intake là đường live-sync tùy chọn sau khi wireframe đã ở
  Figma; không phải onboarding mặc định.
- UXD references: distill composition, hierarchy, interaction và content
  treatment để PO duyệt. Link không đọc được thì dùng page
  `00 — UXD REFERENCES — READ ONLY`.
- Từ wireframe prompt tới Step 3.5, dùng principle ID làm universal baseline;
  không nạp lại các source Figma đã dùng để distill.
- UXD reference riêng của PO dùng để diễn giải baseline trong product context,
  không tạo thêm hệ principle song song.

## Figma mode

- `free-local-kit`: PO mở canonical Design System URL, chọn **Duplicate to
  Drafts** rồi chạy Bridge **Hoàn tất cài đặt**. File đó chính là PO
  Prototype Kit. Kit có đúng ba page chuẩn, mỗi project là
  top-level Section và Bridge không tạo page thứ tư. Bridge scan một lần,
  cache catalog và resolve-on-demand. Agent đọc Stitch ZIP, queue
  `option-spec` qua localhost relay; Bridge bấm **Tạo design options** để dựng
  bằng local instances. Không cần Figma Workspace/MCP; Local Intake MCP chỉ là
  live-sync tùy chọn. Không suy geometry từ `DESIGN.md`. PO chỉ review và chọn
  đúng một top-level option frame cho mỗi screen.
- `workspace-library`: kiểm tra file/library/MCP write rồi dùng official Figma
  skills với published instances.

## Stage 3.5 và 4

Step 3.5 đọc và thực hiện `references/design-optioning.md`, gồm render option
boards. PO chọn đúng một option cho mỗi screen rồi bấm **Duyệt lựa chọn & tạo
prototype**. Bridge vẫn thực hiện tuần tự hai gate nội bộ: promote các lựa chọn
đã duyệt trước, sau đó mới đọc graph Stage 4 để nối prototype và QA. Không tạo
prototype trước khi selection đủ và hợp lệ.

## Stage 5

Lưu URLs, state matrix, mapping/warnings, copy/rules/interactions,
analytics/API/dependencies/out-of-scope vào `09-handoff.md`; ghi
`10-retrospective.md`. Chỉ `dev-ready` khi warning quan trọng đã có
owner/decision.

## Limitations và failure policy

- Skill không cấp quyền Design System, Figma seat hoặc quyền truy cập UXD
  reference.
- Git source không chứa `.fig`, component dump, published key hoặc brand asset.
  Bản release ZIP nội bộ được build bằng `scripts/build_portable_bundle.py`
  phải chứa PO Prototype Kit `.fig` đã được Library Owner phê duyệt.
- Bootstrap tự cài source Bridge/relay vào thư mục ổn định, copy một bản
  Bridge đầy đủ ra `~/Desktop/ZaloPay UIUX Bridge Plugin`; MCP không được cấu
  hình mặc định. Bridge vẫn là Figma Development Plugin local: Figma không có
  API cài plugin. Nếu computer-use có thể điều khiển Figma Desktop, agent xin
  một approval rồi tự thực hiện import; nếu không, PO chỉ chọn
  `Desktop/ZaloPay UIUX Bridge Plugin/manifest.json` một lần. Không bắt PO tìm
  file trong runtime và không được bảo PO build plugin.
- Portable release dùng canonical Design System URL, không đóng gói `.fig`.
  PO chọn **Duplicate to Drafts** rồi Bridge chạy **Hoàn tất cài đặt**. Catalog,
  `starterAudit`, font audit và Aha demo `READY/COMPLETED` là gate kỹ thuật.
  `kitVersion=UNSTAMPED` là warning provenance, không phải blocker nếu
  component/style catalog resolve được.
- Nếu catalog, canonical wireframe, component evidence hoặc approval còn thiếu,
  dừng đúng gate và ghi blocker; không suy đoán component hoặc tự chế UI.
- Step 1 phụ thuộc `zlp-ticket-tool`. Nếu thiếu nhưng brief đã được duyệt, có
  thể bắt đầu ở Step 2; nếu chưa có brief thì không giả lập discovery.
- Trạng thái publication hiện là **experimental**. Xem
  `references/evaluation-plan.md` để biết evidence và test còn thiếu.
