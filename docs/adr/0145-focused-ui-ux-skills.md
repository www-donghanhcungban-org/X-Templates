---
status: accepted
implementation-status: implemented-on-branch
date: 2026-12-08
decision-makers: Phiên chính theo D-775
---

# ADR-0145: Bổ sung ba skill UI/UX chuyên sâu từ catalog stored

- **Trạng thái:** Chấp nhận (D-775); thực thi trên nhánh, chưa merge.

## Bối cảnh

Chủ dự án yêu cầu xem kỹ các repo skill UI/UX ở mục 06 của `stored` và bổ sung phần đáng dùng.
Lát trước đã có `/ui-design`, `/ui-verify` cùng các module token, trạng thái, a11y, responsive và
performance. Nhập thêm nhiều bộ thiết kế tổng quát sẽ chồng trigger, quy tắc và hồ sơ bằng chứng.
[Nghiên cứu](../../research/2026-12-08-stored-ui-ux-skills.md) phân biệt sàng lọc catalog, đọc upstream
ở SHA cụ thể và kiểm hành vi; không dùng số sao/số luật làm bằng chứng chất lượng.

## Phương án

1. Cài nguyên nhiều bộ skill, preset và gate ngoài: nhiều luật trùng, phụ thuộc, license và SSOT cần quản lý.
2. Chọn ba khoảng trống có nhiệm vụ riêng, viết skill ngắn và phương pháp trong framework; tinh chỉnh
   thị giác là reference của `/ui-design`.
3. Dồn mọi kỹ thuật vào `/ui-design`: giảm số entrypoint nhưng tăng nội dung phải đọc và khó chọn nhánh.

## Quyết định

Chọn phương án 2 theo D-775:

- `/ui-system`: inventory có provenance, map token theo role/mode, component contract từ callsite,
  migration parity và drift ba chiều baseline/code/design.
- `/ui-motion`: vòng đời, ý định mới, interruption/re-entry/cancel, gesture, cleanup, phối hợp chuỗi
  và bằng chứng thời gian. Motion không quyết định kết quả nghiệp vụ hoặc thay hợp đồng focus.
- `/ux-flow`: tác vụ, bảng control–route–nhánh, cognitive walkthrough, ma sát, phục hồi và IA theo nhu cầu.
  Số click không phải thời gian; phân tích của agent không trở thành buổi thử người dùng.
- `visual-refinement.md` là tài liệu chuyên sâu của `/ui-design` cho hierarchy, spacing, typography,
  density và vật liệu thị giác. Không thêm skill polish/critique tổng quát cạnh tranh cùng trigger.
- Mỗi skill có bản `.claude/skills` và `.agents/skills` byte-identical. Nội dung sâu có một nhà trong
  `framework/06-design-ux/`, tương thích bộ cài hiện có vốn ánh xạ `SKILL.md`.
- `/ui-design` và index trỏ tới nhánh chuyên sâu theo tín hiệu; không gọi cả ba theo mặc định.
  `factory`/`autopilot` tiếp tục vào qua `/ui-design`; `/ui-verify` giữ nhà của kiểm bản chạy.
- Metadata tập trung nhiệm vụ kích hoạt. Phân biệt yêu cầu thiết kế và chỉ kiểm chuyển vào thân
  `/ui-design` để tránh negative routing chiếm từ khóa của skill khác. Giữ nguyên các prompt cũ,
  ngưỡng định tuyến và ngưỡng trùng description; thêm ba prompt thực tế cho mỗi skill mới.
- Nguồn ngoài được kiểm nội dung/license và ghim SHA khi chọn; tự diễn giải kỹ thuật, ghi attribution
  cho nguồn CC BY. Không nhập code, executable, recipe, dataset, brand asset hoặc preset nguồn ngoài.
- Không thêm schema/validator/SSOT, dependency, hook, CI budget, gate hay reviewer. Không đổi ID/mức
  checklist, quyền, milestone hoặc tiêu chí nghiệm thu của dự án đích.

## Hệ quả

Catalog skill thêm metadata của ba nhiệm vụ riêng; thân skill và phương pháp chỉ đọc khi có việc phù hợp.
Đây là cách tổ chức, chưa có số đo token tiết kiệm hoặc hiệu quả UX tăng. Test định tuyến từ vựng bắt
được va chạm mô tả trong tập câu mẫu, không chứng minh mọi host chọn đúng skill.

Dự án đích nhận skill/method khi cập nhật khung theo installer; file người dùng sửa vẫn theo ownership
và quy trình gộp hiện có. Không cài personal skill toàn tài khoản, không thay ứng dụng hoặc Figma bằng
một thao tác ngầm. Chưa cắt phiên bản mới.

## Xác nhận

- `tests.test_skills_spec`, `tests.test_skill_routing` và parser ADR của repo.
- `xt.py validate`, kiểm liên kết, `gate-fast` với cấu hình hiện hành.
- Installer thật vào repo tạm: skill, mirror, method và routing có mặt đúng bytes.
- Ba lần thử tác vụ với ngữ cảnh mới, đầu vào thô riêng; kiểm mapping/theme, controller panel và
  phân tích onboarding. Không đưa đáp án kỳ vọng vào phiên thử, không dùng kết quả làm benchmark so sánh.
- Kết quả/lệnh/exit code và giới hạn được ghi trong báo cáo nghiên cứu; không suy motion/visual quality
  từ Node test hoặc văn bản walkthrough.

## Đường lùi và điều kiện đọc lại

Hoàn tác commit của lát bổ sung, giữ `/ui-design` và cổng từ ADR-0144. Xem lại khi thử sản phẩm cho thấy
skill trùng trigger, làm quá phạm vi, tạo hồ sơ trùng hoặc tăng chi phí không tương xứng. Với công việc
Figma/native/marketing demo cụ thể, chọn lại nguồn chuyên biệt theo môi trường và giấy phép lúc đó.
