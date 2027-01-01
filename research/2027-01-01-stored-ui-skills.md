# Có cần thêm skill chống giao diện rập khuôn?

**D-1053 · 01/01/2027.** Thử bổ sung cách chọn và phản biện vào `ui-design`. Giữ
[phiếu đánh giá](../framework/templates/DESIGN-QUALITY-REVIEW.md) làm nơi ghi kết quả.
Chỉ tách skill nếu tìm thấy một tác vụ lặp lại có đầu vào và đầu ra khác hẳn, và thử mù cho thấy
cách tách giúp phát hiện thêm lỗi mà vẫn giữ đúng tác vụ và ngân sách. Chưa có số đo đó.

## Phạm vi và cách đọc

Đọc [mục 06](https://github.com/www-donghanhcungban-org/stored/blob/c2506f7fafae253029abe661b6ed90d59b71dfd4/06-ui-ux-design/README.md)
và lọc [catalog](https://github.com/www-donghanhcungban-org/stored/blob/c2506f7fafae253029abe661b6ed90d59b71dfd4/data/projects.json)
theo `profile_path` bắt đầu bằng `06-`. Có 341 hồ sơ, 307 giá trị repo khác nhau sau khi bỏ trống,
56 hồ sơ `design-skill`. Mức 291 đọc tài liệu và 50 đọc mã là nhãn của kho. Ngày tổng hợp trên
catalog là 18/12/2026, trong khi ba hồ sơ cuối về slop có ngày đọc 24/12.

Chọn bảy kho chuyên phát hiện mẫu lặp, sửa hoặc đo bản dựng, thêm ba kho ở §4 về định hướng,
phân cấp và tra cứu. Đọc tệp gốc tại các commit dưới đây. Bản đọc lại của taste-skill, anti-slop
và unslop khác `verified_ref` trong catalog. Không cài gói, chạy script bên ngoài hay nhập mã và tài sản.
Các ví dụ áp dụng là giả thuyết của khung. Chưa kiểm toàn bộ 307 repo, giấy phép phụ thuộc, chi phí
dịch vụ hoặc kết quả trên thiết bị thật. Mỗi liên kết ghim đúng tệp dùng để rút ra nhận xét.

## Điều đáng thử và giới hạn

| Nguồn gốc | Quan sát khi đọc | Cách áp dụng và đối chứng |
|---|---|---|
| [no-slop-ui](https://github.com/LeoStehlik/no-slop-ui/blob/50a6a729f009597b3d1b992af475c455bec777ba/SKILL.md#L26-L44) | So từ cùng bộ lọc, thứ tự, vị trí cuộn và lựa chọn. [Validator](https://github.com/LeoStehlik/no-slop-ui/blob/50a6a729f009597b3d1b992af475c455bec777ba/scripts/validate_skill_repo.py) kiểm tệp, liên kết và metadata. | Thử tìm người cần mời mà chưa mở sẵn hàng đích. Không lấy kết quả kiểm cấu trúc kho làm bằng chứng thao tác. |
| [no-slop-design](https://github.com/agshinrajabov/no-slop-design/blob/ae2ecc20970ff982a7f2cc7b145d859e1df9ef21/scripts/slop_lint.py#L710-L754) | [Sáu kịch bản](https://github.com/agshinrajabov/no-slop-design/tree/ae2ecc20970ff982a7f2cc7b145d859e1df9ef21/evals) có nhiều tiêu chí riêng. Điểm phụ thuộc mật độ phát hiện. Chế độ strict còn xét mức HIGH riêng. | Giữ ca lỗi cụ thể. Không dùng hạng chữ để cho phép merge. |
| [design-anti-slop](https://github.com/prathameshagrawal/design-anti-slop/blob/5937afd3cd2fd271d0655bf166c1e115dc817f4c/skills/design-anti-slop/SKILL.md#L39-L59) | Phân tách nội dung, cấu trúc và bề mặt. Cây tại SHA này thiếu LICENSE. | Kiểm lời hứa bằng thao tác thật trước khi sửa màu. Không đưa bộ quy tắc bên ngoài vào gói. |
| [taste-skill](https://github.com/Leonxlnx/taste-skill/blob/033b4aa63209158a6a8dd90c8a20bc2e782efbca/skills/taste-skill/scripts/inspect.mjs) | Chụp theo vùng và chuỗi khung hình. Ảnh tĩnh có bước tắt cuộn mượt và snap. | Lưu cấu hình khi chụp. Thử cuộn nguyên trạng để bắt lỗi ghim hoặc mất focus. |
| [anti-slop](https://github.com/miqdadbadjuber/anti-slop/blob/91d822d241f0d55f146e0c739164d0cc6e60767d/skills/antislop-pixel/scripts/gate.py#L117-L185) | [Test](https://github.com/miqdadbadjuber/anti-slop/blob/91d822d241f0d55f146e0c739164d0cc6e60767d/scripts/test-pixel-gate.py) giả lập trình dựng hỏng, tệp rỗng và tên trùng. | Cố tình để ảnh cũ rồi làm lỗi lần chụp mới. Bản lỗi không được nhận bằng chứng của lượt trước. |
| [unslop](https://github.com/heydamir/unslop/blob/86c7e48a902b3ebab404a79489efdf16ae068773/skills/unslop/SKILL.md#L33-L46) | Phân biệt chỉnh nhẹ và đổi hướng. [Test snapshot](https://github.com/heydamir/unslop/blob/86c7e48a902b3ebab404a79489efdf16ae068773/test/snapshot.test.mjs) kiểm đường dẫn, kích thước và CSS. | Dùng màn có sẵn đã tốt làm đối chứng. Bản HTML tĩnh không chứng minh hành vi bản gốc. |
| [Hallmark](https://github.com/Nutlope/hallmark/blob/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/eval/score.mjs) | Phân biệt bộ kiểm không khả dụng với kết quả điểm. [Bộ lọc tệp](https://github.com/Nutlope/hallmark/blob/04977e15f3dfd6ee4b74c887dac3eb52665d6c92/skills/hallmark/scripts/sloplint.mjs#L55-L64) chọn CSS và danh sách đuôi tài liệu. | Ghi số tệp thực đọc. Đối chiếu cùng kiểu viết trong CSS và SCSS sau biên dịch, xem [#162](https://github.com/Nutlope/hallmark/issues/162). |
| [Refactoring UI](https://github.com/s0xDk/refactoring-ui-skill/blob/48872143abb0a8feb6d9bf58e222afbd800210b0/assets/tokens.css#L112-L122) | Bảng màu có chỉ dẫn mức 4,5 cho chữ. | Thử phân cấp bằng cỡ, vị trí và khoảng cách khi bỏ màu. Đo lại theo [chính sách của khung](../framework/06-design-ux/accessibility.md). |
| [Frontend Design](https://github.com/anthropics/claude-plugins-official/blob/c9308d8f85c0dd11919e9c9620743e5246980241/plugins/frontend-design/skills/frontend-design/SKILL.md) | Gắn lựa chọn với chất liệu và từ vựng ngành, giữ tên hành động xuyên luồng. | Đối chiếu nhãn trên nút, xác nhận và kết quả. Thử tên tiếng Việt dài và thông báo lỗi. |
| [UI UX Pro Max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill/blob/c5bf3c9af7498dd38ffc0cf74b3c244208d42ea6/src/ui-ux-pro-max/scripts/design_system.py#L650-L676) | Nhánh không khớp danh mục trả cấu trúc trang giới thiệu và đánh dấu mặc định. | Thử brief tiếng Việt cho màn vận hành chưa có trong bảng ngành. Quay về nhiệm vụ và dữ liệu khi thiếu kết quả tra cứu. |

## Hai kiểm tra chéo

1. Tính tay theo hàm `slop_score` ở trên. Giữ đúng một phát hiện HIGH trong một tệp. Với
   250, 1.000 và 4.000 dòng đầu vào, mật độ lần lượt là 12, 3 và 0,75, tương ứng D, B và A.
   Đây là kiểm công thức, chưa chạy CLI. Cả ba vẫn có HIGH. Tách điểm khỏi việc sửa lỗi.
2. [Báo cáo #351](https://github.com/Leonxlnx/taste-skill/issues/351) nêu vấn đề vai trò tab.
   [Mẫu](https://github.com/Leonxlnx/taste-skill/blob/033b4aa63209158a6a8dd90c8a20bc2e782efbca/skills/taste-skill/assets/motion/parts/feature-tabs/demo.html#L25-L41)
   dùng figure và [JS](https://github.com/Leonxlnx/taste-skill/blob/033b4aa63209158a6a8dd90c8a20bc2e782efbca/skills/taste-skill/assets/motion/parts/feature-tabs/part.js#L35)
   đặt vai trò lúc chạy. Cần kiểm cây tiếp cận sau khi khởi tạo và khi đổi tab. Chưa tái hiện bằng axe.

## Phép thử để quyết định có nhân rộng

Thử đổi mô tả gọi skill ngày 01/01. `tests.test_skill_routing` báo 19/24 thay vì 18/24,
khác một câu về khoảng cách và cỡ chữ. Bộ này đã biết đáp án (AUD-TEST-172). Giữ mô tả gốc
và chỉ cập nhật thân skill. Chờ mẫu mới theo T-5877 trước khi kết luận về định tuyến.
Trình kiểm skill dùng chung bác khóa `argument-hint` có sẵn. Khung cho phép khóa này ở
[`test_skills_spec.py`](../tests/test_skills_spec.py). Giữ hai bản cùng định dạng của repo.

Theo [PLAN UI](../docs/autopilot/PLAN-harden-ui-quality.md), so phiên bản trước thay đổi với
phiên bản có hướng dẫn. Cùng brief, nội dung, dữ liệu, thiết bị, thời gian và điểm xuất phát.
Đảo thứ tự, giấu nguồn, lưu lần đầu. Người xem chỉ ra việc chính, quyết định nào đặc thù và điều gì
vẫn đúng ở trạng thái kế. Tách riêng hoàn tất tác vụ, thao tác sai, nhận diện, thời gian và chi phí.

| Tình huống | Lỗi cài vào | Đối chứng cần giữ |
|---|---|---|
| Mời vào tổ chức | Lời xác nhận mất tên tổ chức hoặc vai trò | Hàng lặp để so quyền, giữ thứ tự sau lọc |
| Đổi biến thể hàng | Ảnh cũ về muộn, lời báo thành công gắn nhầm biến thể | Lưới ảnh lặp để so cùng loại hàng, giữ cỡ đã chọn |
| Trang giới thiệu | Đổi tên và ngành mà mọi dẫn chứng vẫn dùng nguyên được | Một màu chuyển sắc trích từ nhận diện có nguồn, chữ vẫn đọc rõ |
| Màn đã ổn định | Chỉ yêu cầu sửa lỗi nhãn dài | Không đổi hệ chữ, điều hướng hay hiệu ứng ngoài phạm vi |

Ghi riêng số lỗi cài bị bỏ lọt và số đối chứng bị buộc sửa oan. Dừng khi sai đối tượng, mất dữ liệu
hoặc hỏng tác vụ. Chưa đủ mẫu thì giữ thử nghiệm, không suy hiệu quả từ điểm tự chấm.
