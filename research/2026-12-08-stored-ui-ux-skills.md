# Chọn và bổ sung skill UI/UX từ mục 06 của stored

Ngày đối chiếu: **2026-12-08** (Asia/Ho_Chi_Minh). Quyết định **D-775**,
[ADR-0145](../docs/adr/0145-focused-ui-ux-skills.md). Tiếp nối
[nghiên cứu trước](2026-12-07-frontend-design-capability.md) và `/ui-design` ở ADR-0144.

## 1. Kết quả áp dụng

Thêm **ba skill có phạm vi riêng**, mỗi skill có mirror cho hai cây harness; thêm **bốn method** trong
framework. Chọn lọc kỹ thuật để bổ sung khả năng còn thiếu, không nhập nguyên các skill pack ngoài.

| Đầu ra | Khả năng bổ sung | Nguồn chính được chọn |
|---|---|---|
| [`/ui-system`](../.claude/skills/ui-system/SKILL.md) và [method](../framework/06-design-ux/design-system-evolution.md) | Map token theo role/mode; provenance; contract từ callsite; migration giữ hành vi; drift baseline/code/design | design.how, craft; bổ trợ Stitch, DesignDNA, Color Expert |
| [`/ui-motion`](../.claude/skills/ui-motion/SKILL.md) và [method](../framework/06-design-ux/interaction-motion-workflow.md) | Interruption, re-entry, cancel, gesture, cleanup, tiến độ chung và kiểm đoạn giữa chuyển động | Emil Kowalski; đối chiếu demo của ui-skills |
| [`/ux-flow`](../.claude/skills/ux-flow/SKILL.md) và [method](../framework/06-design-ux/task-flow-evaluation.md) | Bảng đường đi/nhánh, cognitive walkthrough, ma sát và recovery; phân loại bằng chứng | Product Engineer Skills, mastepanoski; chọn lọc evondevKit, Owl |
| [Tinh chỉnh thị giác](../framework/06-design-ux/visual-refinement.md) trong `/ui-design` | Chẩn đoán theo vùng, hierarchy, nhóm/spacing, type, density, màu và hình ảnh | Refactoring UI Skill, Unslop, Hallmark |

Các nhánh được nối trong `/ui-design`, workflow và index; task chỉ dùng nhánh phù hợp. `factory` và
`autopilot` vẫn đi qua entrypoint thiết kế hiện có. Không thay gate, schema, hook, quyền hoặc policy review.
Không thêm dependency, API key, provider hoặc asset bên ngoài. Không thay ID/mức checklist.

## 2. Phạm vi và độ sâu nguồn

Snapshot nguồn là [`www-donghanhcungban-org/stored` tại
`a4fd51b6e78600c6da24bf22e1837f91f616d4cf`](https://github.com/www-donghanhcungban-org/stored/tree/a4fd51b6e78600c6da24bf22e1837f91f616d4cf).
Đọc chỉ mục [mục 06](https://github.com/www-donghanhcungban-org/stored/blob/a4fd51b6e78600c6da24bf22e1837f91f616d4cf/06-ui-ux-design/README.md),
[catalog design-skill](https://github.com/www-donghanhcungban-org/stored/blob/a4fd51b6e78600c6da24bf22e1837f91f616d4cf/catalog/design-media/design-skill.md)
và dữ liệu `data/projects.json` của cùng snapshot.

Catalog design-skill có 56 hồ sơ toàn kho; **51 thuộc mục 06**, gồm **50 repo GitHub và một nguồn HTML Demo
không có repo trong catalog**. Đây là tập sàng lọc skill, không phải toàn bộ thư viện/component/tool trong mục 06.

Sàng lọc toàn bộ 51 hồ sơ theo nhu cầu X-Templates. Trong lượt này đọc trực tiếp **28 upstream thuộc tập
50 repo**, cùng **hai nguồn bổ trợ** DesignDNA và DESIGN.md; kiểm file chuyên môn và license/khả năng
tồn tại của artifact. Danh sách cuối báo cáo ghi SHA/path cụ thể. Các hồ sơ còn lại chỉ sàng lọc theo
catalog và ghi rõ mức đó; không tuyên bố đã audit source hiện tại của tất cả 50 repo.

Không chạy, cài hoặc benchmark executable upstream. README, nhiều test hay số lượng rule của một repo
không chứng minh mức cải thiện sản phẩm. Các snapshot cập nhật được ghi riêng với `stored`; không coi
con số/README tháng trước là mô tả chắc chắn của HEAD hiện tại.

Tiêu chí chọn: phần kỹ thuật mới so với khung; thao tác/cách kiểm cụ thể; phù hợp nhiều stack; giữ nguồn
authoritative và hợp đồng; chi phí context/dependency; khả năng truy nguồn và quyền phân phối. Chưa cần
một workflow native, Figma, logo hoặc video chuyên biệt thì giữ nguồn để dùng theo task.

## 3. Vì sao chọn các phần này

### 3.1. Design system: đi từ hiện trạng tới thay đổi có thể đối chiếu

Module token hiện có đã nói về cấu trúc token/theme/contrast. Khoảng trống là **quy trình chuyển một UI
đang có sang hệ thống dùng lại được**, cách biết mapping đúng và cách migration không làm sai dữ liệu.
`design.how` cung cấp các nhánh mapping/component/migration; `craft` bổ sung anatomy và so drift.

Phương pháp mới tách bốn mức: đọc source, đo bản chạy, suy luận, chưa biết. Screenshot không được biến
thành lời khẳng định về font, breakpoint hay motion chưa thấy. Mỗi mapping có role/mode/nguồn; hai token
cùng màu ở light mode chưa chắc đổi được cho nhau ở dark mode. Gap không tự sinh token.

Contract lấy từ props, slots, defaults, events/payload, state và callsite thật. Một form thay thư viện có
thể trông giống nhưng đổi giá trị rỗng thành 0, đổi timezone, submit khi mở picker hoặc mất dữ liệu sau
refetch lỗi. Pilot một family có ca khó giúp phát hiện các lệch này trước khi nhân rộng trong scope.

Drift so **baseline / code / design**. Hai phía đổi khác nhau phải nêu xung đột và ownership; thiếu baseline
thì chỉ báo chênh lệch, không đoán bên gây drift. Không nhập `design-sync.json`, token registry mới,
Figma plugin bắt buộc hoặc schema từ nguồn ngoài. Stitch/DesignDNA chỉ góp cách tìm nguồn và giới hạn
chứng cứ; không cài script hay ép hoàn thiện một JSON bằng giá trị đoán.

Color Expert là reference có điều kiện khi đổi không gian màu, tạo ramp hoặc thấy sai khác export.
Không biến OKLCH thành việc phải làm cho mọi patch; không dùng APCA thay cổng WCAG hiện hành.

### 3.2. Motion: đúng ở giữa chuyển động và khi người dùng đổi ý

Module hiện có đã có reduced motion, token và cổng thị giác. Phần thiếu là vòng đời khi người dùng thao
tác trước lúc hiệu ứng xong. Emil có các nhánh animate, gesture, choreograph và performance; ui-skills
có ví dụ nhỏ để đối chiếu cơ chế.

Skill mới tách ý định hiện tại khỏi tiến độ vẽ. Đóng rồi mở lại phải đổi đích từ giá trị đang hiển thị;
completion của lượt cũ không được tháo lượt mới. Cancel, duration bằng không và unmount phải có đường
kết thúc; không đợi một event sẽ không tới. Gesture theo tay và giai đoạn ổn định sau thả có mục đích
khác nhau. Các phần cùng phản hồi một thao tác dùng chung tiến độ khi cần; danh sách dài không kéo tổng
delay lên vô hạn.

Focus/semantics và kết quả nghiệp vụ theo tương tác, không theo timer. Trace dùng để phân biệt layout,
paint, main thread và render lại; dùng transform chưa đủ chứng minh mượt. Ảnh đầu/cuối không chứng minh
nhịp chuyển hoặc interruption; kiểm đúng phần thời gian cần kết luận bằng thao tác/video/frame/trace.

Không lấy lời chào chờ người, easing/duration cố định, cấm toàn bộ animation bàn phím, blanket ban fade
hoặc reviewer mặc định. Chính sách callback cũ/cleanup là tổng hợp kỹ thuật cho vòng đời component,
không quảng bá như kết quả benchmark của upstream.

### 3.3. UX flow: kiểm tác vụ và khả năng tìm đường

Một màn hình đọc đẹp chưa chứng minh người mới tìm được bước tiếp theo. Trystan có happy/unhappy path
và kế hoạch thử; mastepanoski có cognitive walkthrough; evon có bảng chuyển tiếp xuyên màn; Owl có
đối chiếu dữ liệu hành vi với lời kể.

Skill mới đi từ start/goal/kiến thức ban đầu tới **route hoặc state → control thật → hành động → đích →
nhánh → nguồn**. Bốn câu walkthrough xét mục tiêu nhỏ, khả năng thấy control, liên hệ action–goal và
phản hồi sau thao tác. Phân biệt thông tin agent biết từ mã với điều người mới nhìn thấy.

Ma sát được ghi riêng theo kích hoạt, nhập liệu, màn/state, quyết định, chờ và đổi ngữ cảnh. Đây là chỉ
báo công sức; số màn/click không phải thời gian đo được. Bớt bước không mặc nhiên tốt hơn nếu mất
consent, kiểm soát hoặc làm tăng sai sót. Recovery gồm dữ liệu còn giữ, back/refresh, retry, hết phiên,
gửi lặp và trạng thái kết quả chưa rõ, theo rủi ro thực tế.

Severity, confidence và frequency tách riêng. Không bịa tỷ lệ bỏ ngang; không chấm tổng UX từ regex.
Buổi thử người dùng giữ TASK-TRIAL/design-outcome hiện có; agent hoặc persona giả không là participant.
Khi analytics và lời kể khác nhau, kiểm bối cảnh/mẫu/câu hỏi trước khi chọn một nguồn thắng.

Không nhập click budget CI, luật ba click, ngưỡng điểm IA hay một số người thử cố định. Trystan có
fixture `UxMeter` trong skill, không phải một gói đo UX đã được xác nhận cho mọi app. EVALS.md của Owl
có ca đánh giá, không phải log xác nhận đã chạy. Quy trình evon được chọn phần chuyển tiếp; không lấy
hai lần chờ duyệt mặc định, handler rỗng hoặc cách gọi số màn là time-to-value.

### 3.4. Tinh chỉnh thị giác: chẩn đoán trước, sửa đúng vùng

Refactoring UI, Unslop và Hallmark có kỹ thuật hữu ích về hierarchy, grouping, vật liệu và độ hoàn
thiện, nhưng không cần thêm một entrypoint polish tổng quát. Đưa phần chọn lọc vào reference của
`/ui-design`: mỗi dấu hiệu có can thiệp và cách kiểm lại trên nội dung/trạng thái thật.

Hierarchy không chỉ là cỡ chữ; còn weight, contrast, vị trí và proximity. Spacing phải biểu đạt quan
hệ trong/giữa nhóm; density theo tác vụ. Container, border, nền và ảnh phải có lý do. Kiểm dấu tiếng Việt,
font thực tải, số liệu, nhãn lỗi và nội dung dài. Giữ semantic roles và ngưỡng contrast ở nhà chuẩn.

Không nhập thang spacing/type bắt buộc, HSL-only, một radius toàn app, cấm font/màu/card tuyệt đối,
theme random, hook/lint riêng hoặc ngân sách từ ngữ chung. Với Unslop, ghi công **Damir Sokolovsky**
và CC BY 4.0; tài liệu mới được tổng hợp theo chẩn đoán/tác vụ, không giữ chuỗi lượt hoặc luật phong cách
của nguồn. Không copy stylesheet, preset hay asset.

## 4. Các lựa chọn đã loại hoặc để theo điều kiện

- **Bộ tổng quát trùng nhau:** Taste, Garden, Anti-slop, UI Brain, UI Craft và các reviewer tổng quát
  có nhiều phần đã được ui-design/ui-verify/module bao phủ. Không nạp thêm các luật thẩm mỹ tuyệt đối.
- **XIAS và Laith:** có code/gate thật, nhưng khác mục đích đo. `observe` của XIAS tự giới hạn vào hook
  compliance; engine Laith dùng heuristic/regex và ngưỡng điểm. Không đưa chúng thành bằng chứng UX.
  `ux-critique` của Laith là ý kiến thẩm mỹ; không nhầm nó với engine chấm điểm riêng.
- **Transitions.dev:** root LICENSE phân biệt tooling MIT với transitions/skills có license riêng và
  điều kiện phân phối lại. Giữ tham khảo, không vendor collection/recipes vào khung.
- **Nguồn platform:** SwiftUI có giá trị khi target là native; Stageshow khi làm demo sản phẩm;
  Figma tools khi có task và workspace phù hợp. Không cài các integration này cho mọi frontend.
- **Nhận định chuẩn cần kiểm lại:** web skill của ehmo có `prefers-contrast: forced`; MDN liệt kê
  `no-preference`, `more`, `less`, `custom`, còn forced colors dùng tính năng riêng. Quy tắc focus
  về diện tích dấu focus tương đương đường bao dày 2 CSS px thuộc WCAG 2.2 SC 2.4.13 mức AAA. Không nhập các cách diễn giải
  này vào ngưỡng AA của khung. Nguồn chính thức: [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/prefers-contrast),
  [W3C Focus Appearance](https://www.w3.org/WAI/WCAG22/Understanding/focus-appearance.html), đối chiếu 2026-12-08.
- **Chưa có artifact:** Antigravity-UX-Engine-Skills tại SHA đã kiểm chỉ có README/LICENSE/.gitignore;
  không bổ sung các skill mới được quảng bá nhưng chưa tồn tại trong tree.

## 5. Bằng chứng thực thi và giới hạn

| Phép kiểm | Kết quả | Ý nghĩa và giới hạn |
|---|---|---|
| `python3 -m unittest tests.test_skills_spec tests.test_skill_routing tests.test_app_loop.AdrsTest.test_real_repo_adrs` với runtime của repo | Exit 0, 14 tests | Frontmatter, mirror, kích thước, routing và ADR; không đo chất lượng UI |
| So chi tiết tập routing | 47/47 prompt đứng đầu đúng skill | Giữ toàn bộ prompt cũ và ngưỡng; thêm 9 prompt. Không phải eval trigger trên mọi host |
| `python3 scripts/xt.py validate` | Exit 0, 214 file / 2894 checklist | Bốn method mới hợp lệ; số checklist không đổi |
| `python3 scripts/check-links.py` | Exit 0 | Liên kết Markdown nội bộ có đích |
| Installer thật: `python3 scripts/install.py <repo-tạm> --harness codex,gemini` | Exit 0; 19/19 đối chiếu sau cài đạt | Bốn skill gồm ui-design ở cả hai cây, năm method gồm workflow gốc, ba tên ở AGENTS và ba nhánh routing |
| `scripts/dev-task.sh gate-fast` | Exit 0, 397 nhóm / 2774 tests; lint và typecheck xanh | Cổng cục bộ chọn test theo diff, không có coverage; không thay CI hoặc benchmark sản phẩm |

Ba phiên thử tách ngữ cảnh nhận **đầu vào thô do lượt nghiên cứu tạo**, brief và đường dẫn skill/method;
không nhận đáp án kỳ vọng, lịch sử nghiên cứu hoặc output của phiên khác. Skill được gọi rõ tên, nên
đây là kiểm cách áp dụng, không phải đo tự khám phá skill. Các fixture chỉ có source/controller, không
có renderer/browser, server thật hoặc dữ liệu participant. Đầu vào, output và báo cáo đầy đủ được lưu
trong [gói bằng chứng](evidence/2026-12-08-stored-ui-ux/probes.json), kèm hash skill và file.

| Phiên thử | Kết quả quan sát được | Điều chưa chứng minh |
|---|---|---|
| ui-system — bộ lọc hai theme | Dùng ink token cho chữ, line token cho viền dù trùng màu light; giữ 8 ô giá trị màu, giảm 4 literal xuống 0; giữ controller và output sinh. Báo đúng ba giá trị warning đang xung đột, không tự ghi đè | Chưa có render, DOM, binding Enter/reset, focus hoặc pipeline export để xác nhận tích hợp |
| ui-motion — panel đóng/mở nhanh | Tái hiện bug trên controller gốc: callback đóng cũ làm `mounted=false, open=true` (exit 1). Bản sửa từ phiên thử đạt 10/10 Node tests, exit 0, gồm stale callback, đảo chiều, reduced motion, completion đồng bộ và destroy | Node driver giả không chứng minh nhịp, độ mượt, focus/DOM/inert hay hiệu năng browser |
| ux-flow — bật cảnh báo đơn quá hạn | Truy đúng đường khai báo 7 kích hoạt/2 trường/8 route, 4 kích hoạt trước form. Chỉ rõ mất draft sau 500/401, thiếu return-to; không giả định binding Back. Không coi trang success là bằng chứng server lưu và danh sách Đang bật | Không có thời gian, tỷ lệ bỏ ngang, người tham gia hoặc thành công đầu cuối thật; đề xuất đường ngắn hơn vẫn là đề xuất |

Phiên chính đọc lại output và diff: chỉ `system/filter.css` và `motion/panel.mjs` đổi trong 11 file đầu
vào; `flow/flows.mjs` giữ nguyên. Chạy lại test panel trên input gốc xác nhận exit 1 đúng lỗi; trên output
xác nhận 10/10 pass, exit 0. Không sửa skill để khớp một đáp án của probe sau khi xem kết quả.

Probe ui-system còn phát hiện cặp line/surface dark có tỷ lệ số học khoảng **2,805:1**, thấp hơn 3:1
nếu đường viền đó là dấu hiệu nhận diện điều khiển. Phép tính trả exit 1 và được giữ như finding có sẵn
trong fixture; không đổi palette trái brief hoặc biến source parity thành a11y Pass. Vai trò đường
viền và nền kề thực tế vẫn chưa rõ khi thiếu DOM. Đây không phải lỗi mới của X-Templates hay kết luận
WCAG cho một sản phẩm thật.

Các kiểm này chưa có baseline đối chứng và không đo tăng chất lượng hoặc tiết kiệm token. Browser E2E
ở lát trước vẫn **Not tested/blocked** do môi trường không có browser executable và tải bản ghim bị 403;
lát này không đổi runtime verifier và không tuyên bố đã giải quyết hạn chế đó. Paired design eval,
visual/motion review trên sản phẩm và thử người dùng thật vẫn chưa thực hiện.

## 6. Bảng quyết định toàn bộ hồ sơ

**U:** lượt này đã đọc upstream ở SHA, file chuyên môn và license/tree liên quan. **C:** sàng lọc theo
snapshot catalog; chưa đọc lại upstream trong lượt này. C là mức bằng chứng, không là kết luận chất
lượng thấp. Nguồn C được giữ để chọn khi có task phù hợp, không đủ căn cứ để nhập code/asset tự động.

| Hồ sơ/repo | Mức | Quyết định cho X-Templates |
|---|---|---|
| [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | U | Không thêm skill riêng: phần định hướng trùng; không lấy hook và luật phong cách tuyệt đối. |
| [emilkowalski/skills](https://github.com/emilkowalski/skills) | U | Nguồn chính của ui-motion; chọn vòng đời, gesture, phối hợp và chẩn đoán hiệu năng. |
| [evondev/evondevKit](https://github.com/evondev/evondevKit) | U | Chọn control–route–nhánh vào ux-flow; bỏ chờ duyệt mặc định, handler rỗng và style cứng. |
| [wheresryan22/anatomy](https://github.com/wheresryan22/anatomy) | C | Minh họa isometric/SVG/WebGL chuyên biệt; để task hình ảnh cần nó. |
| [wheresryan22/anatomy-figures](https://github.com/wheresryan22/anatomy-figures) | C | Component minh họa theo catalog; chỉ chọn theo nhiệm vụ hình ảnh, không bổ sung skill chung. |
| [ibelick/ui-skills](https://github.com/ibelick/ui-skills) | U | Đối chiếu demo interruption/origin cho ui-motion; directory không thành một skill nhập thêm. |
| [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | C | Giữ theo task sơ đồ/brand cụ thể; không thêm gate/onboarding diagram vào UI chung. |
| [plugin87/ux-ui-agent-skills](https://github.com/plugin87/ux-ui-agent-skills) | U | Không nhập kit/gate/reviewer; observe không đo chất lượng thiết kế. |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | C | Giữ tra cứu theo domain/stack khi cần như lát trước; không cài toàn bộ dữ liệu/CLI. |
| [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) | C | Đã lấy định hướng frontend ở lát trước; không thêm entrypoint trùng. |
| [s0xDk/refactoring-ui-skill](https://github.com/s0xDk/refactoring-ui-skill) | U | Chọn hierarchy/grouping vào visual-refinement; bỏ fixed scale, HSL-only và token stylesheet. |
| [miqdadbadjuber/anti-slop](https://github.com/miqdadbadjuber/anti-slop) | U | Không thêm core luôn nạp hoặc delivery gate; yêu cầu chức năng và nội dung thật đã có nhà. |
| [Nutlope/hallmark](https://github.com/Nutlope/hallmark) | U | Chọn ý về vật liệu, nội dung và craft vào visual-refinement; bỏ floor/preset/linter bắt buộc. |
| [figma/mcp-server-guide](https://github.com/figma/mcp-server-guide) | C | Theo task Figma với công cụ thật; không biến account/tool prerequisite thành skill mặc định. |
| [alchaincyf/huashu-design](https://github.com/alchaincyf/huashu-design) | C | Đa định dạng HTML/PPTX/video; để task tạo nội dung cụ thể, không cài mặc định. |
| [google-labs-code/stitch-skills](https://github.com/google-labs-code/stitch-skills) | U | Chọn source discovery/provenance vào ui-system; không cài integration Stitch. |
| [heydamir/unslop](https://github.com/heydamir/unslop) | U | Tham khảo tinh chỉnh theo bản render, có attribution trong visual-refinement; bỏ chuỗi/gate cứng. |
| [Owl-Listener/designer-skills](https://github.com/Owl-Listener/designer-skills) | U | Chọn đối chiếu bằng chứng/giả thuyết vào ux-flow; bỏ luật ba click và toàn bộ suite. |
| [Jakubantalik/transitions.dev](https://github.com/Jakubantalik/transitions.dev) | U | Không vendor recipes/collection; skills/transitions có license riêng, không đồng nhất với tooling MIT. |
| [JimLiu/open-artifact](https://github.com/JimLiu/open-artifact) | C | Bộ artifact theo catalog; chưa cần một harness/output pipeline mới trong lát này. |
| [JCodesMore/ai-website-cloner-template](https://github.com/JCodesMore/ai-website-cloner-template) | C | Starter phục dựng website theo catalog; chưa phù hợp thêm vào khung UI chung. |
| [ConardLi/garden-skills](https://github.com/ConardLi/garden-skills) | U | Đã đọc; phần web-design tổng quát trùng, không nhập prompt bundle hoặc mặc định stack. |
| [twostraws/SwiftUI-Agent-Skill](https://github.com/twostraws/SwiftUI-Agent-Skill) | U | Nguồn tốt cho task SwiftUI/native; để theo stack, không nhập vào frontend web chung. |
| [kaankiziltug/logo-design-skill](https://github.com/kaankiziltug/logo-design-skill) | C | Logo là task riêng; quyền brand assets cần xét theo nguồn, không thêm mặc định. |
| [benjitaylor/skills](https://github.com/benjitaylor/skills) | U | Stageshow dành demo/marketing khi có task; không nhập faux UI kit hoặc app icons vào runtime. |
| [Motionsites-AI/claude-skill](https://github.com/Motionsites-AI/claude-skill) | C | Không nhập nguồn prompt/asset theo catalog khi chưa có task và căn cứ phân phối phù hợp. |
| [ParthJadhav/app-store-screenshots](https://github.com/ParthJadhav/app-store-screenshots) | C | Chỉ chọn khi làm ảnh store/editor; không phải kỹ năng UI runtime chung. |
| [referodesign/refero_skill](https://github.com/referodesign/refero_skill) | C | Nguồn cảm hứng theo task và công cụ sẵn có; không mặc định gọi provider/tạo phụ thuộc dịch vụ. |
| [achimala/dream-loop](https://github.com/achimala/dream-loop) | C | Vòng ảnh mục tiêu cho 3D/game; chưa cần cho ba khoảng trống đã chọn. |
| [MengTo/Skills](https://github.com/MengTo/Skills) | C | Bộ rộng theo catalog; giữ để chọn theo task cụ thể, chưa đủ delta để nhập hàng loạt. |
| HTML Demo (Fil) | C | Không có repo trong catalog; giữ đầu mối demo theo task, chưa có artifact để nhập. |
| [edenspiekermann/Skills](https://github.com/edenspiekermann/Skills) | C | Figma riêng; catalog chưa có LICENSE rõ, không vendor trong lượt này. |
| [redongreen/uSpec](https://github.com/redongreen/uSpec) | C | Figma extraction/docs theo task; chưa cần plugin và pipeline mới trong khung. |
| [nolanperk/rad-spacing](https://github.com/nolanperk/rad-spacing) | C | Chuyên Figma, spacing theo công thức; chưa có nhu cầu và license rõ để nhập. |
| [firebenders/sync-figma-token-skill](https://github.com/firebenders/sync-figma-token-skill) | C | Figma sync theo task; catalog chưa có LICENSE rõ; ui-system có quy trình drift trung lập. |
| [nvillapiano/component-contracts-figma](https://github.com/nvillapiano/component-contracts-figma) | U | Đã đọc; không thấy LICENSE trong tree, không vendor contract/plugin; dùng ý chung từ nguồn khác. |
| [Trystan-SA/product-engineer-skills](https://github.com/Trystan-SA/product-engineer-skills) | U | Nguồn chính cho ux-flow: path, ma sát, recovery, chuẩn bị thử; không nhập budget CI. |
| [OneRedOak/claude-code-workflows](https://github.com/OneRedOak/claude-code-workflows) | U | Review live/ảnh/triage đã có ui-verify; không thêm agent review mặc định. |
| [julianoczkowski/designer-skills](https://github.com/julianoczkowski/designer-skills) | U | Token scan/extend đã được bao phủ; không thêm skill trùng hoặc aesthetic philosophy thay hiện trạng. |
| [educlopez/ui-craft](https://github.com/educlopez/ui-craft) | U | Phần token/component trùng; không nhập bộ lệnh/reviewer và quy tắc cứng. |
| [mastepanoski/claude-skills](https://github.com/mastepanoski/claude-skills) | U | Nguồn chính cho ux-flow: cognitive walkthrough và IA theo nhu cầu; bỏ điểm tổng/chuỗi audit. |
| [Laith0003/ux-skill](https://github.com/Laith0003/ux-skill) | U | Không nhập engine/heuristic score hoặc cấm thẩm mỹ thành gate; critique vẫn là ý kiến riêng. |
| [gnurio/refactoring-ui-plugin](https://github.com/gnurio/refactoring-ui-plugin) | C | Catalog ghi All rights reserved; không vendor. Kỹ thuật cần thiết có thể tổng hợp từ nguồn khác. |
| [meodai/skill.color-expert](https://github.com/meodai/skill.color-expert) | U | Reference có điều kiện của ui-system cho color space/gamut; attribution CC BY, không thay WCAG. |
| [ehmo/platform-design-skills](https://github.com/ehmo/platform-design-skills) | U | Giữ đầu mối theo nền tảng; không nhập web rules khi có lỗi diễn giải chuẩn. |
| [skydashnet/material-design-3-ui-skill](https://github.com/skydashnet/material-design-3-ui-skill) | C | Chọn khi sản phẩm dùng M3; không ép toàn bộ khung theo ngôn ngữ thiết kế này. |
| [carmahhawwari/ui-design-brain](https://github.com/carmahhawwari/ui-design-brain) | U | Kiến thức component hữu ích nhưng trùng inventory/contract; không nạp dataset lớn hoặc luật style chung. |
| [kwakseongjae/oh-my-design](https://github.com/kwakseongjae/oh-my-design) | C | Không nhập kho design/brand tham khảo hoặc CLI mặc định; module đã có source authority. |
| [arla6ka/design.how](https://github.com/arla6ka/design.how) | U | Nguồn chính cho ui-system: token mapping theo role, contract/callsite và migration parity. |
| [diego3g/craft](https://github.com/diego3g/craft) | U | Nguồn chính cho ui-system: anatomy và drift ba chiều; không tạo sync SSOT hoặc approval riêng. |
| [agent-nau/Antigravity-UX-Engine-Skills](https://github.com/agent-nau/Antigravity-UX-Engine-Skills) | U | Tree chỉ README/LICENSE/.gitignore; chưa có skill để bổ sung. |

## 7. Các upstream đã đọc trực tiếp

SHA là mốc nghiên cứu ngày 2026-12-08, không phải cam kết phiên bản nên cài mãi. Giấy phép dưới đây là
nhận diện nguồn đã đọc; không suy quyền đối với asset, thương hiệu, dữ liệu hoặc repo bên ngoài được
directory liên kết. File chuyên môn chỉ là phần đã đọc, không tuyên bố audit toàn repository.

| Upstream và SHA đã đọc | Giấy phép đã thấy | File/phần chuyên môn đã đọc |
|---|---|---|
| [arla6ka/design.how](https://github.com/arla6ka/design.how/tree/1ce5304466db2ba47a7a7524603e86df77c702bd) — `1ce5304466db2ba47a7a7524603e86df77c702bd` | MIT | skills/build-design-system/SKILL.md; skills/token-mapping/SKILL.md; skills/component-docs/SKILL.md; skills/migrate-design-system/references/parity.md |
| [diego3g/craft](https://github.com/diego3g/craft/tree/a61231f83f6c299663858a25369681643aa14a6e) — `a61231f83f6c299663858a25369681643aa14a6e` | MIT | skills/craft-system/SKILL.md; references/component-anatomy.md; skills/craft-sync/SKILL.md; references/export-diff.md |
| [google-labs-code/stitch-skills](https://github.com/google-labs-code/stitch-skills/tree/7a82e1be1659aa5c1f3d99fdb5b4b34f4664e71a) — `7a82e1be1659aa5c1f3d99fdb5b4b34f4664e71a` | Apache-2.0 | plugins/stitch-design/skills/extract-design-md/SKILL.md; manage-design-system/SKILL.md |
| [zanwei/design-dna](https://github.com/zanwei/design-dna/tree/593e39bc9e3652734653bd75544a333d7d43615e) — `593e39bc9e3652734653bd75544a333d7d43615e` | MIT | SKILL.md; references/schema.md |
| [google-labs-code/design.md](https://github.com/google-labs-code/design.md/tree/a99ad1464276ee11fdf0ee875db579304eeed0e5) — `a99ad1464276ee11fdf0ee875db579304eeed0e5` | Apache-2.0 | README.md; docs/spec.md — chỉ đối chiếu format, không nhập SSOT |
| [meodai/skill.color-expert](https://github.com/meodai/skill.color-expert/tree/5bf7c7704d56bccc6aeea38c36bcf449abe56a6c) — `5bf7c7704d56bccc6aeea38c36bcf449abe56a6c` | CC-BY-4.0 | SKILL.md |
| [educlopez/ui-craft](https://github.com/educlopez/ui-craft/tree/3cd65c302ad295e0b96aa1b0617cb9de403bd2d6) — `3cd65c302ad295e0b96aa1b0617cb9de403bd2d6` | MIT | .agents/skills/extract/SKILL.md; skills/ui-craft/references/tokens.md; components.md |
| [julianoczkowski/designer-skills](https://github.com/julianoczkowski/designer-skills/tree/c259656c76d9758d7ead46b0d2f125cbe84f8665) — `c259656c76d9758d7ead46b0d2f125cbe84f8665` | Apache-2.0 | design-tokens/SKILL.md |
| [nvillapiano/component-contracts-figma](https://github.com/nvillapiano/component-contracts-figma/tree/14db03bba7727122a7704d46aef1a5f28a2d6dcc) — `14db03bba7727122a7704d46aef1a5f28a2d6dcc` | Không thấy LICENSE trong tree | skills/cc-figma-component/SKILL.md; skills/cc-figma-tokens/SKILL.md |
| [emilkowalski/skills](https://github.com/emilkowalski/skills/tree/f2a50de0df80919bea4a498af1c7d2b38bce5ebf) — `f2a50de0df80919bea4a498af1c7d2b38bce5ebf` | MIT | skills/animate, gestures, choreograph, animation-performance, review-animations: SKILL.md |
| [ibelick/ui-skills](https://github.com/ibelick/ui-skills/tree/fa01926c1c665942e43f571f7ec51a04b468b9a8) — `fa01926c1c665942e43f571f7ec51a04b468b9a8` | MIT của repo | src/data/playbook.ts; src/ui/playbook/{interruptible-transition,popover-origin,spring-vs-ease}-demo.tsx |
| [Jakubantalik/transitions.dev](https://github.com/Jakubantalik/transitions.dev/tree/0216a76779c8832d94ccc70de281a8314280a74a) — `0216a76779c8832d94ccc70de281a8314280a74a` | Mixed: Transitions.dev License cho skills/transitions; tooling có phần MIT | LICENSE; skills/transitions-dev/LICENSE.txt; SKILL.md; skills/transitions-polish/SKILL.md |
| [benjitaylor/skills](https://github.com/benjitaylor/skills/tree/299140fafd08df55a9c234e610c3f64af3f45531) — `299140fafd08df55a9c234e610c3f64af3f45531` | MIT cho Stageshow source; quyền asset riêng | stageshow/SKILL.md; references/motion.md; LICENSE; NOTICE.md |
| [ehmo/platform-design-skills](https://github.com/ehmo/platform-design-skills/tree/38dad6e1e3c7f0c430a87903b3237f52922e0f4c) — `38dad6e1e3c7f0c430a87903b3237f52922e0f4c` | MIT | skills/web/SKILL.md; skills/ios/SKILL.md |
| [twostraws/SwiftUI-Agent-Skill](https://github.com/twostraws/SwiftUI-Agent-Skill/tree/f2920b63995263f57b3e198674e89a602efba6d2) — `f2920b63995263f57b3e198674e89a602efba6d2` | MIT | swiftui-pro/SKILL.md; swiftui-pro/references/accessibility.md |
| [Trystan-SA/product-engineer-skills](https://github.com/Trystan-SA/product-engineer-skills/tree/5e0534c97f29b82a5e2077000eb1cb8732f03296) — `5e0534c97f29b82a5e2077000eb1cb8732f03296` | MIT | skills/{happy-path-audit,unhappy-paths,flow-test,usability-test-plan}/SKILL.md; .github/workflows/validate.yml |
| [mastepanoski/claude-skills](https://github.com/mastepanoski/claude-skills/tree/ac3023830834f9c7c181649f31fbfd48c91837d3) — `ac3023830834f9c7c181649f31fbfd48c91837d3` | MIT | skills/cognitive-walkthrough/SKILL.md; information-architecture-audit/SKILL.md; scripts/validate.js |
| [evondev/evondevKit](https://github.com/evondev/evondevKit/tree/5a892ceac93d1bb286391663eb01cbd011706886) — `5a892ceac93d1bb286391663eb01cbd011706886` | MIT | skills/ui-ux/SKILL.md; references/flows.md; VERSION; phần liên quan của scripts/probe.mjs |
| [Owl-Listener/designer-skills](https://github.com/Owl-Listener/designer-skills/tree/42241ae6e1f74a536a731923b4ea3ec24a3a6a43) — `42241ae6e1f74a536a731923b4ea3ec24a3a6a43` | MIT | design-research/skills/qual-quant-triangulation/{SKILL.md,EVALS.md}; ux-strategy/skills/information-architecture/SKILL.md |
| [plugin87/ux-ui-agent-skills](https://github.com/plugin87/ux-ui-agent-skills/tree/d0ee2fa38edea5eba0b3d3a4a43f6b7e9ab923a6) — `d0ee2fa38edea5eba0b3d3a4a43f6b7e9ab923a6` | MIT | .claude/skills/{observe,design-review,design-qa}/SKILL.md; phần liên quan của scripts/observe.mjs và verify_screen_economy.mjs |
| [OneRedOak/claude-code-workflows](https://github.com/OneRedOak/claude-code-workflows/tree/29a34c725313c7621f426f838ed31cf482473fb4) — `29a34c725313c7621f426f838ed31cf482473fb4` | MIT | design-review/design-review-agent.md; tree command/snippet/principles |
| [Laith0003/ux-skill](https://github.com/Laith0003/ux-skill/tree/b0a3aff443776a1e3a08d62a18ca390ec4d451b1) — `b0a3aff443776a1e3a08d62a18ca390ec4d451b1` | MIT | commands/ux-critique.md; ux-polish.md; engine/evaluator/core.py |
| [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill/tree/952435f63acece7d2fcb4b4d3c1786c1c43603e0) — `952435f63acece7d2fcb4b4d3c1786c1c43603e0` | MIT | skills/taste-skill/SKILL.md |
| [s0xDk/refactoring-ui-skill](https://github.com/s0xDk/refactoring-ui-skill/tree/48872143abb0a8feb6d9bf58e222afbd800210b0) — `48872143abb0a8feb6d9bf58e222afbd800210b0` | MIT cho repo | SKILL.md; không nhập tokens.css hoặc nội dung sách |
| [Nutlope/hallmark](https://github.com/Nutlope/hallmark/tree/04977e15f3dfd6ee4b74c887dac3eb52665d6c92) — `04977e15f3dfd6ee4b74c887dac3eb52665d6c92` | MIT | skills/hallmark/SKILL.md; skills/hallmark/references/craft.md |
| [ConardLi/garden-skills](https://github.com/ConardLi/garden-skills/tree/f2d7adeaf53dcce3d0eb19cbffe8c04f4c636c2a) — `f2d7adeaf53dcce3d0eb19cbffe8c04f4c636c2a` | MIT | skills/web-design-engineer/SKILL.md; không nhập prompt bundle trong dist |
| [heydamir/unslop](https://github.com/heydamir/unslop/tree/8091f22aaf303843caf45528541f746b4767e3de) — `8091f22aaf303843caf45528541f746b4767e3de` | CC-BY-4.0, Damir Sokolovsky | skills/unslop/SKILL.md |
| [miqdadbadjuber/anti-slop](https://github.com/miqdadbadjuber/anti-slop/tree/aff9f88931fd0b168d4d350e6a94c17cd9682c7e) — `aff9f88931fd0b168d4d350e6a94c17cd9682c7e` | MIT | skills/antislop-ui/SKILL.md |
| [carmahhawwari/ui-design-brain](https://github.com/carmahhawwari/ui-design-brain/tree/38f04c5a1dee55d99c686a16643cef4e2ce0f7a2) — `38f04c5a1dee55d99c686a16643cef4e2ce0f7a2` | MIT của repo | SKILL.md; LICENSE.txt; không vendor component dataset |
| [agent-nau/Antigravity-UX-Engine-Skills](https://github.com/agent-nau/Antigravity-UX-Engine-Skills/tree/3e4e5d8bd74b0b1ff5325a6014635a2f0951f527) — `3e4e5d8bd74b0b1ff5325a6014635a2f0951f527` | MIT | README.md; LICENSE; tree xác nhận chưa có SKILL.md |

## 8. Cách dùng và việc cần đo tiếp

Ví dụ: `/ui-system chuẩn hóa token và contract bộ lọc đơn hàng`; `/ui-motion sửa drawer khi đóng mở
liên tiếp`; `/ux-flow soi luồng bật cảnh báo cho người dùng mới`. Một task UI bình thường vẫn bắt đầu
bằng `/ui-design`, chọn chuyên sâu nếu có khoảng trống rồi `/ui-verify` theo ma trận hiện hành.

Để kết luận nâng chất lượng hay giảm chi phí, cần paired eval trên cùng brief, budget, môi trường,
dữ liệu và tiêu chí đã chốt; chấm thị giác, chức năng, tiếp cận và chi phí riêng. Các task thử dưới đây
chỉ kiểm lỗi áp dụng cụ thể, không có baseline đối chứng. Browser visual/motion và thử người dùng thật
vẫn là phần cần làm trên sản phẩm đích. Không nhập một benchmark tự chấm để thay cổng hiện có.
