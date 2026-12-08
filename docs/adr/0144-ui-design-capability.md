---
status: accepted
implementation-status: implemented-on-branch
date: 2026-12-07
decision-makers: Phiên chính theo D-774
---

# ADR-0144: Một skill thiết kế UI theo tác vụ, dùng kiểm chứng hiện có

- **Trạng thái:** Chấp nhận (D-774); đã thực thi trên nhánh, chưa merge.

## Bối cảnh

Chủ dự án yêu cầu nâng năng lực frontend/UI/UX bằng nguồn internet và repo trong tài khoản, đồng thời
giữ hướng tự chủ và giảm review. Khung có module token, states, a11y, responsive, performance, brief,
phương án, thử tác vụ và `/ui-verify`; thiếu một kỹ năng dẫn từ brief tới lựa chọn thị giác và thực thi.
Một số mô tả đang dùng cổng máy/grep như bằng chứng về thẩm mỹ.

[Nghiên cứu](../../research/2026-12-07-frontend-design-capability.md) phân biệt nguồn hướng dẫn,
mã kiểm có sẵn và chất lượng sản phẩm thực sự đã đo. Kế hoạch tự chủ ở PR #1117 vẫn là đề xuất chưa merge.

## Phương án

1. Nạp nhiều skill ngoài và thêm review UI cho mọi thay đổi: tăng nguồn luật chồng chéo và chi phí,
   chưa có bằng chứng làm giao diện tốt hơn.
2. Thêm `/ui-design` tự viết, nạp kiến thức cần thiết, dùng `/ui-verify` và cổng đang có.
3. Chỉ thêm checklist vào các module: ít thay cấu trúc nhưng chưa giải quyết cách agent ra quyết định
   và nhìn lại sản phẩm.

## Quyết định

Chọn phương án 2 (D-774):

- `.claude/skills/ui-design/SKILL.md` là entrypoint gọn; `.agents/skills` giữ bản giống hệt cho harness tương ứng.
- Phương pháp có một nhà tại `framework/06-design-ux/interface-design-workflow.md`.
  Tài liệu sâu nằm trong framework được cài sẵn; không thêm resource tương đối vào skill vì bộ sinh
  gương hiện chỉ ánh xạ `SKILL.md`.
- `factory` và `autopilot` dẫn tới skill khi task có UI, trong giai đoạn đang chạy.
  Giữ milestone, quyền và chính sách review; không thêm review/review-alt mặc định.
- Extend/refresh/redesign có phạm vi; dùng token/component/nội dung thật. UI mới hoặc đổi hướng so sánh
  phương án nhẹ rồi chỉ triển khai hướng chọn; sửa nhỏ không dựng lại design system.
- Mở rộng ghi chú trong brief và thêm rubric tùy chọn; không thay JSON schema của design-evidence,
  design-outcome hoặc eval-report. Điểm tự chấm không là bằng chứng nghiệm thu độc lập.
- `ui-verify` chọn vùng bị ảnh hưởng, tái dùng test, giữ suite/ma trận bắt buộc và ngưỡng hiện có;
  ảnh, thao tác và accessibility có kết luận riêng.
- Giữ mức MUST của `UX-A11Y-001`, bổ sung tag `wcag21a` đang thiếu vào module, skill và default của
  `verify-render.mjs`. Tag AA không bao gồm tag A; sửa này giúp cổng phát hiện lỗi nhãn nhìn thấy/tên
  truy cập mà bộ tag cũ bỏ sót. Giữ nguyên ngưỡng vi phạm; mở rộng ca E2E thật đang có để kiểm hồi quy.
- Làm rõ `UX-VISUAL-011`/`UX-VISUAL-012`, giữ mức SHOULD: pattern thẩm mỹ là heuristic cần đối chiếu
  brief; mật độ/màu theo tác vụ và semantic role. Không đổi ngưỡng tương phản, motion,
  Lighthouse, coverage, CI, guard hoặc tự chấp nhận screenshot mới.
- Không thêm hay vendor skill, CLI, dataset, font, ảnh từ nguồn ngoài vào khung. Chắt lọc nguyên tắc và ghi nguồn;
  tích hợp executable sau này cần quyết định riêng theo luật supply chain hiện có.

## Hệ quả

Chỉ tăng metadata của một skill ở bước khám phá; thân skill và hướng dẫn sâu được đọc khi làm UI.
Đây là thiết kế về cách nạp, chưa phải số đo token tiết kiệm. Cần thử trên sản phẩm để biết khả năng
trigger và mức cải thiện thực tế. Test từ vựng không dự đoán đầy đủ cách mọi host chọn skill.

Không yêu cầu ứng dụng đích cài dependency hoặc công cụ mới. Cài lại khung nhận skill/method theo bộ cài;
các tài liệu gốc do người dùng sửa vẫn theo luật sở hữu của installer. Chưa phát hành phiên bản mới.
Ứng dụng đã chép `verify-render.mjs` cần cập nhật bản script và kiểm helper có bộ tag tùy chỉnh;
lỗi nhãn trước đây lọt có thể làm cổng đỏ đúng sau cập nhật.

## Xác nhận

- `tests.test_skills_spec`: frontmatter, kích thước và hai cây skill giống nhau.
- `tests.test_skill_routing`: câu tạo UI phân biệt với kiểm UI và các tác vụ khác.
- `scripts/xt.py validate`, `scripts/check-links.py`, `scripts/dev-task.sh gate-fast`.
- Cài bằng installer thật vào repo tạm, kiểm skill mới và các tài liệu tham chiếu cùng có mặt.
- Thử một sửa đổi UI nhỏ bằng phiên tách ngữ cảnh; kết quả chỉ nói về hành vi trong fixture.
  Benchmark so sánh thiết kế và thử người dùng chưa được thay thế bởi các kiểm này.

## Đường lùi và xem lại

Hoàn tác thay đổi của lát này; giữ module, cổng, `ui-verify` và chính sách review ở mốc trước.
Xem lại khi paired eval cho thấy skill làm quá phạm vi, không tăng chất lượng hoặc tăng chi phí không
tương xứng. Không xoá ca thất bại hay hạ tiêu chí sau khi xem kết quả.
