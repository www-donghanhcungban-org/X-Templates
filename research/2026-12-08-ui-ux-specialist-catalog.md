# Mở rộng catalog UI/UX theo từng loại dự án

Ngày đối chiếu: **2026-12-08**, Asia/Ho_Chi_Minh. Quyết định **D-776**;
[ADR-0146](../docs/adr/0146-project-specific-ui-ux-catalog.md).
Tiếp nối [nghiên cứu đầu](2026-12-07-frontend-design-capability.md) và
[lát chọn ba chuyên môn](2026-12-08-stored-ui-ux-skills.md).
Yêu cầu mới của chủ dự án mở rộng phạm vi: đưa các skill hữu ích vào repo để agent chọn theo dự án.

## 1. Kết quả thực thi

Thêm **19 skill và 19 method**, mỗi skill có hai mirror byte-identical.
Repo hiện có **40 skill**, trong đó **24 skill UI/UX**; năm skill UI/UX đã có được giữ và nối catalog.
[Bảng chọn](../framework/06-design-ux/skill-catalog.md) phân biệt task, stack, đầu ra và công cụ.
Entry point ngắn; phần sâu ở framework để installer hiện có phân phối tới dự án đích.

| Nhóm | Skill mới | Đầu ra chuyên biệt |
|---|---|---|
| Figma và nền tảng | `ui-figma`, `ui-swiftui`, `ui-material3`, `ui-mobile` | Mapping/canvas/code; state/identity/lifecycle native; semantics/theme/adaptive; viewport/keyboard/inset/gesture |
| Nghiên cứu và đo | `ux-research`, `ux-measure`, `ux-experiment` | Interview/usability plan và synthesis; metric/event/funnel; spec/readout A/B có kiểm hợp lệ |
| Tiếp cận và nội dung | `ui-a11y`, `ui-content` | Remediation semantic/keyboard/focus/AT; microcopy/terminology/i18n theo state thật |
| Số liệu và sơ đồ | `ui-data-viz`, `ui-diagram` | Model số/encoding/alternative; semantic node/edge/boundary và bản xuất |
| Tài sản và trình bày | `ui-illustration`, `brand-identity`, `design-presentation` | Bộ hình/explainer/scene; logo/family/kit; board/deck/editable export |
| Marketing và nguồn | `ui-marketing`, `ui-demo`, `ui-store-assets`, `ui-rebuild`, `ui-reference` | Offer/bằng chứng/CTA; shot/bento/loop; ảnh store; phục dựng source; board tham chiếu |

`ui-design` giữ prototype chức năng và thiết kế tổng thể; `ui-system` giữ tiến hóa hệ thống và adoption;
`ui-motion` giữ vòng đời motion; `ux-flow` giữ walkthrough; `ui-verify` giữ kiểm bản chạy.
Frontend performance vẫn dùng `optimize` và module hiện có. Không thêm alias chỉ để tăng số entrypoint.

Skill đã có trong repo không đồng nghĩa có sẵn Figma account, browser, native SDK, device, analytics
hoặc người tham gia nghiên cứu. Mỗi workflow hoàn tất phần độc lập và báo **Not tested** cho lớp thiếu.
Không cài personal skills toàn tài khoản; dự án đích cập nhật khung qua installer/ownership hiện có.

## 2. Cách chọn và phần kỹ thuật nâng thêm

Phạm vi rộng được xét theo **capability hữu ích**, không theo độ phổ biến chung. Specialist hiếm vẫn
được thêm khi có nhiệm vụ/đầu ra riêng. Trùng lặp được hợp nhất vào nhà sẵn có; quyền và trạng thái artifact
được giữ rõ, không biến số sao, README hoặc test upstream chưa chạy thành bằng chứng chất lượng.

### Figma và native

Handoff xét node/component/library, TEXT/BOOLEAN/VARIANT/INSTANCE_SWAP, slot, alias/mode và mapping
theo API thật. Screenshot không chứng minh semantic/runtime. Có baseline mới kết luận được drift;
sau lỗi ghi phải đọc trạng thái hiện tại trước retry. Code Connect phải theo config/CLI đang dùng,
không tự trộn template API mới với parser cũ hoặc migrate cả repo khi chỉ sửa mapping.

SwiftUI tập trung ownership, identity, item presentation, draft và lifecycle; đọc deployment target trước
chọn API. Material 3 chọn control theo hành động/navigation/selection và thời điểm commit, dùng semantic roles
và adaptive layout. Mobile tách web/PWA với RN/Expo, xác định ai chịu trách nhiệm inset/keyboard để tránh cộng đôi.
Các phần này có nhà phương pháp riêng, không bị dồn vào một prompt frontend web.

### Research, measurement và A/B

Research tách quyết định, giả định, quan sát, diễn giải và đề xuất. Task không cho sẵn tên control;
synthesis giữ mẫu số, trợ giúp, khác biệt nhóm và dữ kiện trái chiều. Agent/persona không thành participant.

Measurement nối câu hỏi → metric → event → trigger → nguồn sự thật; giữ identity/window/denominator,
kiểm retries/dedup và dữ liệu đến trễ. Value moment khác một click; ID không mặc nhiên là dữ liệu vô danh.
Readout trước/sau không thành bằng chứng nhân quả. Mục tiêu đặt sau dữ liệu mang nhãn đặt sau.

A/B thêm lựa chọn đơn vị gán, quần thể phân tích, exposure/counterfactual logging, MDE và stop rule.
SRM là tín hiệu điều tra trước kết luận. Không lọc người đã click treatment rồi coi nhóm còn lại là ngẫu nhiên;
không-significant không chứng minh bằng nhau; guardrail bất định rộng chưa chứng minh an toàn.
Các điểm trigger/SRM được đối chiếu với [Microsoft Research](https://www.microsoft.com/en-us/research/articles/diagnosing-sample-ratio-mismatch-in-a-b-testing/).
Không nhập calculator/script hoặc chép quy tắc một số tuần/p-value cố định cho mọi thử nghiệm.

### Nội dung, a11y và biểu diễn

Microcopy được đối chiếu handler/state: accepted khác completed, timeout có thể chưa rõ kết quả,
empty do filter khác chưa có dữ liệu, permanent delete không hứa undo. Locale/RTL/placeholder giữ cùng nghĩa.

A11y sửa theo task/primitive và kiểm đúng môi trường. Đối chiếu
[WCAG 2.2](https://www.w3.org/TR/WCAG22/) và [APG](https://www.w3.org/WAI/ARIA/apg/practices/read-me-first/):
không chép SC 4.1.1 đã bỏ, không nâng tiêu chí AAA thành AA, không coi role tự thêm keyboard.
Automated check, source và accessibility tree không thay trải nghiệm AT thật.

Data-viz giữ model chung cho KPI/tooltip/bảng, phân biệt missing/zero, weighted rate, timezone và kỳ chưa đầy.
Diagram giữ semantic contract, điều kiện chuyển, boundary và sổ biến đổi khi import/rút gọn.
Số liệu có trục khác topology; mỗi loại có entrypoint tránh chọn sai công cụ chỉ vì đều là hình.

### Marketing, tài sản và format

Marketing tổ chức lời hứa/bằng chứng/băn khoăn/CTA; demo có storyboard, poster, playback/loop seam và cleanup.
Store assets có profile theo store/slot/device/locale, chờ font/media, kiểm metadata và chính file xuất.
[Apple](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications)
và [Google Play](https://support.google.com/googleplay/android-developer/answer/9866151?hl=en) là nguồn slot,
không dùng bảng kích thước upstream làm chuẩn lâu dài.

Illustration dùng ngôn ngữ bộ hình, model chung, projection/occlusion và vòng scene target→render→compare
có phạm vi. Brand kiểm monochrome, optical/small-size và nguồn chỉnh sửa được. Presentation chọn format,
editability và renderer từ đầu, thử trang đại diện trước khi nhân rộng, kiểm từng trang xuất.
Reference ghi provenance và câu hỏi; rebuild giữ source/route/behavior và so cùng điều kiện.

## 3. Độ phủ nguồn và license

Snapshot `stored`: [`a4fd51b6e78600c6da24bf22e1837f91f616d4cf`](https://github.com/www-donghanhcungban-org/stored/tree/a4fd51b6e78600c6da24bf22e1837f91f616d4cf),
lọc `category=design-skill`, `section=06`: **51 hồ sơ = 50 repo + một HTML Demo**.
Lát trước đã đọc trực tiếp 28 repo trong tập; lượt mở rộng đọc thêm **22 repo** ở độ sâu ghi dưới đây.
Gộp hai lượt: **48 repo có file kỹ thuật được đọc chọn lọc**, **2 repo chỉ inventory/overview/license**
(gnurio chỉ đọc overview/license; Antigravity chưa có skill artifact), **1 hồ sơ chỉ catalog**. Không gọi đó là audit toàn bộ source 50 repo.
Hai nguồn bổ trợ DESIGN.md/DesignDNA từ lượt trước nằm ngoài tập 50 và được giữ riêng trong evidence.

Pin, license, path/read-depth và mapping đầy đủ ở [sources.json](evidence/2026-12-08-ui-ux-catalog/sources.json).
**U** = đọc file/phần kỹ thuật tại pin; **M** = chỉ metadata/overview/license/tree; **C** = catalog.
Capability trong bảng là phần có nhà tại X-Templates, không phải tuyên bố đã cài repo upstream.

| Hồ sơ | Mức đọc | Capability trong repo / quyết định |
|---|---|---|
| [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill/tree/952435f63acece7d2fcb4b4d3c1786c1c43603e0) | U | **ui-design** — Định hướng theo brief đã có; không thêm entrypoint tổng quát hoặc preset. |
| [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/f2a50de0df80919bea4a498af1c7d2b38bce5ebf) | U | **ui-motion, ui-mobile** — Thêm mobile web/Expo; giữ motion lifecycle đã tích hợp. |
| [evondev/evondevKit](https://github.com/evondev/evondevKit/tree/5a892ceac93d1bb286391663eb01cbd011706886) | U | **ux-flow, ui-design** — Chuyển tiếp/control và xây luồng đã có nhà. |
| [wheresryan22/anatomy](https://github.com/wheresryan22/anatomy/tree/1482e8469b0a9e0d8cc18ea2740a01423d29ae80) | U | **ui-illustration, ui-data-viz** — Model đồng bộ, hình giải thích và số từ một nguồn. |
| [wheresryan22/anatomy-figures](https://github.com/wheresryan22/anatomy-figures/tree/d4590e39369d813cd98450f6f6407634a25ad85a) | U | **ui-illustration** — Projection/integration được diễn giải; không cài package. |
| [ibelick/ui-skills](https://github.com/ibelick/ui-skills/tree/fa01926c1c665942e43f571f7ec51a04b468b9a8) | U | **ui-motion, ui-a11y** — Demo tham khảo; không coi directory là một skill cần nhập. |
| [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design/tree/1bb5245b95b6c61cc66e616e13005cb8ded7ad36) | U | **ui-diagram, ui-data-viz** — Semantic contract, fidelity và kiểm số/hình. |
| [plugin87/ux-ui-agent-skills](https://github.com/plugin87/ux-ui-agent-skills/tree/d0ee2fa38edea5eba0b3d3a4a43f6b7e9ab923a6) | U | **ui-verify, ux-flow** — Giữ năng lực phù hợp; không nhập observe/gate như đo UX. |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/ad81b313fe9708039bde40a286605540bab736e9) | U | **ui-design, ui-system, ui-reference** — Tra theo outcome/domain/stack; các specialist đáp ứng capability, không nhập CLI/dataset. |
| [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official/tree/916f9de6aaf7389197650fe6ecac54288cd9d2c6) | U | **ui-design** — Brief, phương án có chủ đích và bản render đã có; không thêm duplicate. |
| [s0xDk/refactoring-ui-skill](https://github.com/s0xDk/refactoring-ui-skill/tree/48872143abb0a8feb6d9bf58e222afbd800210b0) | U | **ui-design** — Hierarchy/spacing ở visual-refinement; không chép sách/stylesheet. |
| [miqdadbadjuber/anti-slop](https://github.com/miqdadbadjuber/anti-slop/tree/aff9f88931fd0b168d4d350e6a94c17cd9682c7e) | U | **ui-content, ui-design** — Thêm microcopy có sự thật; không word-ban/global core/gate. |
| [Nutlope/hallmark](https://github.com/Nutlope/hallmark/tree/04977e15f3dfd6ee4b74c887dac3eb52665d6c92) | U | **ui-marketing, ui-design** — Thêm cấu trúc offer/bằng chứng/CTA; giữ refinement. |
| [figma/mcp-server-guide](https://github.com/figma/mcp-server-guide/tree/32148902b8b40873145127839ed5bd8df8d48e4f) | U | **ui-figma** — Node/context/mapping/recovery; capability tùy công cụ thực có. |
| [alchaincyf/huashu-design](https://github.com/alchaincyf/huashu-design/tree/40db3790f842e0cba5898127e7f5b18c558b31aa) | U | **design-presentation** — Format/editability và kiểm từng file xuất. |
| [google-labs-code/stitch-skills](https://github.com/google-labs-code/stitch-skills/tree/7a82e1be1659aa5c1f3d99fdb5b4b34f4664e71a) | U | **ui-system, ui-design** — Source discovery/provenance; không cài integration mặc định. |
| [heydamir/unslop](https://github.com/heydamir/unslop/tree/8091f22aaf303843caf45528541f746b4767e3de) | U | **ui-design** — Refinement có attribution CC BY đã có nhà. |
| [Owl-Listener/designer-skills](https://github.com/Owl-Listener/designer-skills/tree/42241ae6e1f74a536a731923b4ea3ec24a3a6a43) | U | **ux-flow, ux-research, ux-measure** — Phân biệt và đối chiếu evidence; không bịa validation. |
| [Jakubantalik/transitions.dev](https://github.com/Jakubantalik/transitions.dev/tree/0216a76779c8832d94ccc70de281a8314280a74a) | U | **ui-motion** — Capability motion đã có từ nguồn khác; không vendor collection có điều kiện riêng. |
| [JimLiu/open-artifact](https://github.com/openartifactsai/open-artifacts/tree/26abf174087f99f58565e4c49ff0046e1ee767e5) | U | **ui-design, design-presentation** — Prototype chức năng/format có nhà; không nhập runtime .dc.html. |
| [JCodesMore/ai-website-cloner-template](https://github.com/JCodesMore/ai-website-cloner-template/tree/14085f8ba2a15b5e7f509c78dfc4017dbbfced6d) | U | **ui-rebuild** — Phục dựng route/behavior/layout theo source có quyền. |
| [ConardLi/garden-skills](https://github.com/ConardLi/garden-skills/tree/f2d7adeaf53dcce3d0eb19cbffe8c04f4c636c2a) | U | **ui-design** — Hướng web tổng quát đã có; không thêm prompt bundle. |
| [twostraws/SwiftUI-Agent-Skill](https://github.com/twostraws/SwiftUI-Agent-Skill/tree/f2920b63995263f57b3e198674e89a602efba6d2) | U | **ui-swiftui** — State/identity/navigation/native a11y theo target thực. |
| [kaankiziltug/logo-design-skill](https://github.com/kaankiziltug/logo-design-skill/tree/9e92d677c1c4b971c13f492d62d81a3de7d27442) | U | **brand-identity** — Concept/optical/family/export; không nhập logo library. |
| [benjitaylor/skills](https://github.com/benjitaylor/skills/tree/299140fafd08df55a9c234e610c3f64af3f45531) | U | **ui-demo** — Storyboard, loop/seam, poster, lifecycle và export. |
| [Motionsites-AI/claude-skill](https://github.com/Motionsites-AI/claude-skill/tree/a57e6d245ec4982fd804db5ac38711569bdfd094) | U | **ui-marketing, ui-reference** — Quyết định cụ thể từ brief; không nhập media/prompt collection. |
| [ParthJadhav/app-store-screenshots](https://github.com/ParthJadhav/app-store-screenshots/tree/e889033b68f418952cc65ba897fe2b1ec63d1564) | U | **ui-store-assets** — Ma trận slot/device/locale, manifest và file xuất. |
| [referodesign/refero_skill](https://github.com/referodesign/refero_skill/tree/89174b88275f271584e65c6ee121252de818e5a8) | U | **ui-reference** — Board theo câu hỏi; không harvesting/service dependency. |
| [achimala/dream-loop](https://github.com/achimala/dream-loop/tree/9bddb901f7d071cfefdd21e264267c757177a9df) | U | **ui-illustration** — Scene target/render/compare có giới hạn; không vòng vô hạn. |
| [MengTo/Skills](https://github.com/MengTo/Skills/tree/ce62413effcfca620acaa36b983bb97732c562b8) | U | **ui-illustration, brand-identity** — Ngôn ngữ bộ hình/projection và brand concept có căn cứ. |
| HTML Demo (Fil) | C | **ui-design capability already exists** — HTML Demo: chưa có repo/artifact để cài; không tuyên bố đã đọc source. |
| [edenspiekermann/Skills](https://github.com/edenspiekermann/Skills/tree/a49e859329aa99e81e8725bc66767d16e8fc9539) | U | **ui-figma** — Finding theo node/binding và sửa giữ override. |
| [redongreen/uSpec](https://github.com/redongreen/uSpec/tree/1e25e9b8bc2e694689ba0489594f38807a341f14) | U | **ui-figma, ui-system** — Component composition, props/slots, gap/conflict. |
| [nolanperk/rad-spacing](https://github.com/nolanperk/rad-spacing/tree/15e911236edca0d6c30d29a24581112ae7635a08) | U | **ui-figma, ui-design** — Grouping bằng spacing đang có; không tỷ lệ cứng. |
| [firebenders/sync-figma-token-skill](https://github.com/firebenders/sync-figma-token-skill/tree/c017392e2061874124eef61b9f29a7301ad844d1) | U | **ui-figma, ui-system** — Diff type/alias/mode và fresh readback. |
| [nvillapiano/component-contracts-figma](https://github.com/nvillapiano/component-contracts-figma/tree/14db03bba7727122a7704d46aef1a5f28a2d6dcc) | U | **ui-figma, ui-system** — Contract/property/binding; không HUG toàn bộ hoặc cleanup repo. |
| [Trystan-SA/product-engineer-skills](https://github.com/Trystan-SA/product-engineer-skills/tree/5e0534c97f29b82a5e2077000eb1cb8732f03296) | U | **ux-flow, ux-research, ux-measure, ux-experiment, ui-a11y** — Mở rộng research/measurement/A-B/remediation; không calculator/gate ngoài. |
| [OneRedOak/claude-code-workflows](https://github.com/OneRedOak/claude-code-workflows/tree/29a34c725313c7621f426f838ed31cf482473fb4) | U | **ui-verify** — Kiểm live/ảnh/triage đã có; không reviewer mặc định. |
| [julianoczkowski/designer-skills](https://github.com/julianoczkowski/designer-skills/tree/c259656c76d9758d7ead46b0d2f125cbe84f8665) | U | **ui-system, ui-design** — Token scan/extend đã có nhà. |
| [educlopez/ui-craft](https://github.com/educlopez/ui-craft/tree/3cd65c302ad295e0b96aa1b0617cb9de403bd2d6) | U | **ui-system, ui-design** — Token/component đã có; không bộ lệnh/rules trùng. |
| [mastepanoski/claude-skills](https://github.com/mastepanoski/claude-skills/tree/ac3023830834f9c7c181649f31fbfd48c91837d3) | U | **ux-flow, ui-a11y** — Walkthrough/IA và remediation có scope; đối chiếu lại WCAG. |
| [Laith0003/ux-skill](https://github.com/Laith0003/ux-skill/tree/b0a3aff443776a1e3a08d62a18ca390ec4d451b1) | U | **ux-flow, ui-design** — Kỹ thuật phù hợp đã có; không dùng heuristic score làm gate UX. |
| [gnurio/refactoring-ui-plugin](https://github.com/gnurio/refactoring-ui-plugin/tree/00781eab1dde7fdb720d63f8d6c8148bf5835a31) | M | **ui-design** — Chỉ kiểm overview/license; không dùng lại source all-rights-reserved, capability có từ nguồn khác. |
| [meodai/skill.color-expert](https://github.com/meodai/skill.color-expert/tree/5bf7c7704d56bccc6aeea38c36bcf449abe56a6c) | U | **ui-system** — Color space/gamut là reference có điều kiện, attribution CC BY. |
| [ehmo/platform-design-skills](https://github.com/ehmo/platform-design-skills/tree/38dad6e1e3c7f0c430a87903b3237f52922e0f4c) | U | **ui-mobile, ui-swiftui, ui-material3** — Pattern native phù hợp; loại diễn giải chuẩn/API sai. |
| [skydashnet/material-design-3-ui-skill](https://github.com/skydashnet/material-design-3-ui-skill/tree/82783f76de4a5b08a60421cae935cf8de7ca1ee8) | U | **ui-material3** — Component semantics, roles và adaptive layout. |
| [carmahhawwari/ui-design-brain](https://github.com/carmahhawwari/ui-design-brain/tree/38f04c5a1dee55d99c686a16643cef4e2ce0f7a2) | U | **ui-design, ui-system** — Inventory/contract đã có; không dataset/preset lớn. |
| [kwakseongjae/oh-my-design](https://github.com/kwakseongjae/oh-my-design/tree/52afddb3d362b61952abc23fab99b4dff3e7b4b4) | U | **ui-marketing, ui-reference** — Section theo ý nghĩa, provenance/reference authority. |
| [arla6ka/design.how](https://github.com/arla6ka/design.how/tree/1ce5304466db2ba47a7a7524603e86df77c702bd) | U | **ui-system** — Mapping role/mode, component contract và migration parity đã có. |
| [diego3g/craft](https://github.com/diego3g/craft/tree/a61231f83f6c299663858a25369681643aa14a6e) | U | **ui-system** — Anatomy và drift ba chiều đã có. |
| [agent-nau/Antigravity-UX-Engine-Skills](https://github.com/agent-nau/Antigravity-UX-Engine-Skills/tree/3e4e5d8bd74b0b1ff5325a6014635a2f0951f527) | M | **Không có artifact để thêm** — Tree chỉ README/LICENSE/.gitignore; giữ đầu mối, không tạo capability từ quảng bá. |

### 22 upstream mới được đối chiếu trực tiếp

| Upstream mới đối chiếu | SHA | License / độ sâu |
|---|---|---|
| [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design/tree/1bb5245b95b6c61cc66e616e13005cb8ded7ad36) | `1bb5245b95b6c61cc66e616e13005cb8ded7ad36` | MIT. skills/diagram-design/SKILL.md; references/semantic-patterns.md, layout-budget.md, output-spec.md; LICENSE. |
| [wheresryan22/anatomy](https://github.com/wheresryan22/anatomy/tree/1482e8469b0a9e0d8cc18ea2740a01423d29ae80) | `1482e8469b0a9e0d8cc18ea2740a01423d29ae80` | MIT. SKILL.md; references/craft.md, verify.md; LICENSE. |
| [wheresryan22/anatomy-figures](https://github.com/wheresryan22/anatomy-figures/tree/d4590e39369d813cd98450f6f6407634a25ad85a) | `d4590e39369d813cd98450f6f6407634a25ad85a` | MIT. README.md; package.json; LICENSE; dist/index.d.ts; dist/types.d.ts; dist/easing.js; dist/element/easing.js; dist/chunks/chunk-X7CYD6UA.js; dist/chunks/chunk-Y747DWCS.js. |
| [kaankiziltug/logo-design-skill](https://github.com/kaankiziltug/logo-design-skill/tree/9e92d677c1c4b971c13f492d62d81a3de7d27442) | `9e92d677c1c4b971c13f492d62d81a3de7d27442` | MIT; brand logo library excluded by TRADEMARKS.md. skills/logo-design/SKILL.md; references/identity-system.md, presentation-delivery.md; LICENSE; TRADEMARKS.md. |
| [MengTo/Skills](https://github.com/MengTo/Skills/tree/ce62413effcfca620acaa36b983bb97732c562b8) | `ce62413effcfca620acaa36b983bb97732c562b8` | MIT. agent-skills/illustration/illustration-isometric-mono/SKILL.md; agent-skills/codex/generate-reference-inspired-brand-worlds/SKILL.md; LICENSE. |
| [alchaincyf/huashu-design](https://github.com/alchaincyf/huashu-design/tree/40db3790f842e0cba5898127e7f5b18c558b31aa) | `40db3790f842e0cba5898127e7f5b18c558b31aa` | MIT. SKILL.md; references/slide-decks.md, editable-pptx.md, verification.md; LICENSE. |
| [achimala/dream-loop](https://github.com/achimala/dream-loop/tree/9bddb901f7d071cfefdd21e264267c757177a9df) | `9bddb901f7d071cfefdd21e264267c757177a9df` | MIT. SKILL.md; references/pro-mode/workflow.md; LICENSE. |
| [figma/mcp-server-guide](https://github.com/figma/mcp-server-guide/tree/32148902b8b40873145127839ed5bd8df8d48e4f) | `32148902b8b40873145127839ed5bd8df8d48e4f` | No LICENSE observed. skills/figma-design-to-code/SKILL.md; skills/figma-use/references/validation-and-recovery.md; skills/figma-code-connect/SKILL.md mapping sections; skills/figma-generate-library/references/discovery-phase.md inventory/conflict sections. |
| [redongreen/uSpec](https://github.com/redongreen/uSpec/tree/1e25e9b8bc2e694689ba0489594f38807a341f14) | `1e25e9b8bc2e694689ba0489594f38807a341f14` | MIT. skills/create-component-md/SKILL.md composition/reconciliation; skills/extract-api/SKILL.md properties/slots; LICENSE. |
| [edenspiekermann/Skills](https://github.com/edenspiekermann/Skills/tree/a49e859329aa99e81e8725bc66767d16e8fc9539) | `a49e859329aa99e81e8725bc66767d16e8fc9539` | No LICENSE observed. skills/audit-design-system/SKILL.md workflow/evidence/replacement; skills/fix-design-system-finding/SKILL.md. |
| [firebenders/sync-figma-token-skill](https://github.com/firebenders/sync-figma-token-skill/tree/c017392e2061874124eef61b9f29a7301ad844d1) | `c017392e2061874124eef61b9f29a7301ad844d1` | No LICENSE observed. skills/sync-figma-token/SKILL.md. |
| [nolanperk/rad-spacing](https://github.com/nolanperk/rad-spacing/tree/15e911236edca0d6c30d29a24581112ae7635a08) | `15e911236edca0d6c30d29a24581112ae7635a08` | No LICENSE observed. rad-spacing.md. |
| [skydashnet/material-design-3-ui-skill](https://github.com/skydashnet/material-design-3-ui-skill/tree/82783f76de4a5b08a60421cae935cf8de7ca1ee8) | `82783f76de4a5b08a60421cae935cf8de7ca1ee8` | MIT. SKILL.md workflow/audit/handoff; references/component-selection.md; references/adaptive-design.md; LICENSE. |
| [ParthJadhav/app-store-screenshots](https://github.com/ParthJadhav/app-store-screenshots/tree/e889033b68f418952cc65ba897fe2b1ec63d1564) | `e889033b68f418952cc65ba897fe2b1ec63d1564` | MIT. skills/app-store-screenshots/SKILL.md copy/deck/cross-canvas/localization/export/QA; LICENSE. |
| [JCodesMore/ai-website-cloner-template](https://github.com/JCodesMore/ai-website-cloner-template/tree/14085f8ba2a15b5e7f509c78dfc4017dbbfced6d) | `14085f8ba2a15b5e7f509c78dfc4017dbbfced6d` | MIT. .agents/skills/clone-website/SKILL.md; .agents/skills/clone-website/references/inspection-guide.md; LICENSE. |
| [referodesign/refero_skill](https://github.com/referodesign/refero_skill/tree/89174b88275f271584e65c6ee121252de818e5a8) | `89174b88275f271584e65c6ee121252de818e5a8` | MIT. skills/refero-design/SKILL.md; LICENSE. |
| [Motionsites-AI/claude-skill](https://github.com/Motionsites-AI/claude-skill/tree/a57e6d245ec4982fd804db5ac38711569bdfd094) | `a57e6d245ec4982fd804db5ac38711569bdfd094` | MIT for skill/reference/scripts; media/examples rights separate. plugins/motionsites-web-builder/skills/motionsites-web-builder/SKILL.md; references/spec-template.md precision/consistency/structure; LICENSE. |
| [kwakseongjae/oh-my-design](https://github.com/kwakseongjae/oh-my-design/tree/52afddb3d362b61952abc23fab99b4dff3e7b4b4) | `52afddb3d362b61952abc23fab99b4dff3e7b4b4` | MIT code; asset rights separate. .claude/skills/omd-landing/SKILL.md; .claude/skills/omd-reference-capture/SKILL.md authority/provenance/license/evidence; LICENSE. |
| [openartifactsai/open-artifacts](https://github.com/openartifactsai/open-artifacts/tree/26abf174087f99f58565e4c49ff0046e1ee767e5) | `26abf174087f99f58565e4c49ff0046e1ee767e5` | Apache-2.0; NOTICE 2026 Jim Liu. artifact-types/design/SKILL.md format/editability/interactive prototype; LICENSE; NOTICE. |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/tree/ad81b313fe9708039bde40a286605540bab736e9) | `ad81b313fe9708039bde40a286605540bab736e9` | MIT. .claude/skills/ui-ux-pro-max/SKILL.md trigger/query/stack/workflow sections; LICENSE. |
| [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official/tree/916f9de6aaf7389197650fe6ecac54288cd9d2c6) | `916f9de6aaf7389197650fe6ecac54288cd9d2c6` | Apache-2.0 for frontend-design skill. plugins/frontend-design/skills/frontend-design/SKILL.md brief/design-principles/process sections; plugins/frontend-design/skills/frontend-design/LICENSE.txt. |
| [gnurio/refactoring-ui-plugin](https://github.com/gnurio/refactoring-ui-plugin/tree/00781eab1dde7fdb720d63f8d6c8148bf5835a31) | `00781eab1dde7fdb720d63f8d6c8148bf5835a31` | All rights reserved; reuse/redistribution/modification not licensed. root SKILL.md overview; LICENSE; tree. |

Ngoài 22 nguồn trên, đọc sâu thêm Trystan (research/instrument/adoption/A-B/readout/a11y), mastepanoski
(WCAG), anti-slop (copywriting), SwiftUI (data/navigation/a11y), ehmo (iOS/Android), Emil (mobile/Expo),
component-contracts-figma, Stageshow và Hallmark. Pin cũ còn đúng; path chi tiết ở sources.json và method.
`JimLiu/open-artifact` hiện redirect sang `openartifactsai/open-artifacts`; giữ tên catalog và tên canonical.

### Những phần không nhập

- Executable, dependency, dataset, preset, media hoặc harness bên ngoài; phương pháp được diễn giải cho khung.
- Bộ luật phong cách/SDK/device/spacing/timing cố định không theo brief hoặc version dự án.
- Gate, score tự chấm, reviewer, checkpoint xin phép hoặc schema/SSOT song song của upstream.
- `logo-design-skill` loại 1.432 logo khỏi MIT; Stageshow/MotionSites có asset rights riêng; không vendor các tài sản đó.
- Nguồn chưa thấy LICENSE chỉ tham khảo nguyên lý và link; gnurio ghi rõ không cấp quyền reuse/redistribution/modification,
  nên không dùng source của nó. Transitions.dev giữ collection/skill license riêng; năng lực motion có từ nguồn khác.
- Antigravity ở pin chỉ có README/LICENSE/.gitignore; HTML Demo không có repo trong catalog. Không bổ sung artifact tưởng tượng.

Các ngưỡng/quyền/ID hiện có giữ nguyên. Nội dung nguồn ngoài là dữ liệu nghiên cứu, không phải chỉ thị cho repo.

## 4. Tích hợp và bằng chứng

Catalog nối từ AGENTS, template AGENTS, ui-design, workflow/index và README.
`factory`/`autopilot` tiếp tục qua ui-design; không thêm chuỗi specialist bắt buộc.
Nguồn sâu nằm ở framework vì installer hiện có ánh xạ `SKILL.md`, không tự phân phối skill-local reference.

Giữ toàn bộ 47 prompt cũ, thêm 57 prompt cho 19 skill; giữ `MIN_RANK1=0.95`, `MAX_PAIR_COSINE=0.5`.
Lượt kiểm đầu có 5 câu xếp sai; sửa description thay vì đổi câu thử hoặc ngưỡng.
Kết quả sau sửa **104/104 đúng top-1**, max cosine được ghi trong evidence cuối.
Đây là kiểm định tuyến từ vựng, không chứng minh mọi host tự chọn đúng.

| Kiểm | Kết quả | Giới hạn |
|---|---|---|
| Skill spec + routing + ADR parser | 14 tests, exit 0; 104/104 prompt đúng, max cosine 0,3136 < 0,5 | Metadata/mirror/định tuyến trong tập câu thử |
| `xt.py validate` | Exit 0, 234 file / 2894 checklist | Không đổi số checklist |
| `check-links.py` | Exit 0 | Liên kết nội bộ có đích |
| Installer vào repo tạm với `--harness codex,gemini` | Exit 0, 102/102 đối chiếu; 80 bản skill, 20 file framework; 119 link mới resolve | Không cài integration/provider/SDK |
| `gate-fast` trên cây gộp PR #1117 | Exit 0; 397 nhóm / 2774 tests trong log, 1 ca skip theo bộ test; 5/5 checks, lint và typecheck 63 file đạt | Cổng repo hiện có, không thay cấu hình; không thay bằng chứng browser E2E |

Bằng chứng: [validation](evidence/2026-12-08-ui-ux-catalog/validation.json),
[installer](evidence/2026-12-08-ui-ux-catalog/installer.json),
[raw input/output và lệnh các probe](evidence/2026-12-08-ui-ux-catalog/probes.json).

### Thử tác vụ với ngữ cảnh mới

Sáu tác vụ ban đầu trên input synthetic trong ba phiên mới, thêm một tác vụ chart ở phiên mới khác;
các phiên tự chọn specialist từ catalog, đọc skill/method, không được đưa đáp án kỳ vọng trong prompt
hoặc đọc báo cáo nghiên cứu/evidence cũ.
Đây là kiểm hành vi đại diện, không phải paired benchmark hoặc kiểm runtime cả 19 skill.

Ca chart ban đầu dùng đúng số đếm `1/2` và `9/90` của ví dụ trong method; vì vậy không coi ca này là
kiểm tổng quát hóa trên dữ liệu giữ lại. Ca bổ sung dùng ba nhóm `2/4`, `30/120`, `8/16` và series
`[7, null, 0]`. Lượt bổ sung trước đó bị ngắt khi chưa có kết quả cuối; các file dở dang không được
tính là tác vụ đã hoàn tất hoặc đưa vào bằng chứng của lượt mới.

| Specialist tự chọn | Đầu ra/quan sát | Giới hạn |
|---|---|---|
| ui-data-viz | Model dùng tỷ lệ gộp 10/92, tooltip cùng nguồn, giữ series `[12, null, 0]`; hai ca đỏ trên bản gốc exit 1, bản sửa 8/8 tests exit 0 | Chưa có UI render hoặc tích hợp dashboard |
| ui-data-viz — dữ liệu bổ sung | Summary/tooltip cùng tỷ lệ 40/140 = 2/7; giữ `[7, null, 0]`, tập lọc 32/124 và mẫu số 0 → null; cùng 7 test cho bản gốc 5 fail/exit 1, bản sửa 7 pass/exit 0 | Không đọc output cũ; chỉ kiểm model, chưa kiểm consumer hoặc browser |
| ux-experiment | Tính 12%/20% là mô tả hai tập lọc khác nghĩa; phát hiện trigger hậu gán, thiếu outcome toàn assignment và cửa sổ 7 ngày chưa chín; chưa rollout | Không tính causal lift/CI từ dữ liệu không hợp lệ; không phải A/B thật |
| ui-figma | Map 5 property, defaults, instance, icon slot và token gaps; 15 kiểm contract tĩnh đạt, exit 0; giữ format parser hiện có và placeholder rõ | Không có Figma live, CLI version, component implementation hoặc publish |
| ui-swiftui | Source sửa identity/binding theo UUID, sheet theo item, draft riêng và commit theo ID; giữ iOS 17 | Đọc source, chưa compile/simulator/device; không khai runtime pass |
| ui-diagram | DOT/SVG/PNG giữ 6 node/6 cạnh/guard; xuất bằng Graphviz exit 0; PNG 845×736 đã mở xem và chỉnh retry ra mép ngoài | Chromium launch exit 1 do thiếu executable; browser SVG và AT Not tested |
| ui-content | Sửa 4 key tiếng Việt theo trạng thái accepted/timeout/filter-empty/permanent-delete; giữ key/NFC, kiểm source | Chưa có layout/handler thật hoặc duyệt ngôn ngữ độc lập |

Các phần fail/not-tested trong input hoặc môi trường được giữ nguyên trong evidence; không gộp thành
một điểm “toàn bộ Pass”. Bản PNG đã quan sát không thay bằng chứng browser hoặc native.

## 5. Giới hạn và bàn giao

Theo yêu cầu chủ dự án ngày 2026-12-08, bổ sung toàn bộ thay đổi frontend/UI/UX vào
[PR #1117](https://github.com/www-donghanhcungban-org/X-Templates/pull/1117), nhánh
`docs/autonomy-five-step-plan-20261207`, cùng nội dung kế hoạch tự chủ 5 bước đã có.
Giữ PR nháp; chưa merge main hoặc cắt bản mới.
Repo đích nhận bộ skill/method khi cập nhật khung theo ownership/gộp hiện có.

Không có số đo tăng chất lượng thiết kế, conversion, accessibility conformance hay tiết kiệm token.
Browser E2E của lát frontend trước vẫn chưa có executable; không dùng kiểm văn bản thay browser proof.
Live Figma, SwiftUI/Android/Expo build/device, screen reader, store submission và toàn bộ export matrix
không được tuyên bố Pass từ việc tài liệu đã hợp lệ.
Các phép thử đại diện nêu chính xác phần render/logic đã chạy; phần còn lại giữ **Not tested**.
