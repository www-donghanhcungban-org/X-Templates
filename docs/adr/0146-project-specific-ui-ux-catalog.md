---
status: accepted
implementation-status: implemented-on-branch
date: 2026-12-08
decision-makers: Phiên chính theo D-776
---

# ADR-0146: Danh mục UI/UX chuyên biệt để agent chọn theo dự án

- **Trạng thái:** Chấp nhận (D-776); thực thi trên nhánh, chưa merge.

## Bối cảnh

Sau ADR-0145, chủ dự án yêu cầu đưa hết skill hữu ích vào repo để agent có lựa chọn theo yêu cầu dự án.
Điều này mở rộng phạm vi từ ba khoảng trống chung sang chuyên môn Figma, native, nghiên cứu, nội dung,
marketing và tài sản thiết kế. Một capability chỉ cần ở vài loại dự án vẫn có giá trị để phân phối sẵn.
Nguồn là mục 06 của `stored`, các file upstream ghim SHA và tài liệu nền tảng đã đối chiếu.

## Phương án

1. Giữ ba specialist và các link ngoài: ít metadata, nhưng agent phải nghiên cứu lại khi gặp task chuyên biệt.
2. Viết bộ specialist có trigger/đầu ra riêng, method đọc theo nhu cầu và bảng chọn chung; phân phối qua installer.
3. Vendor toàn bộ upstream packs, scripts, assets, presets và nối thành pipeline mặc định: nhiều luật xung đột,
   artifact riêng, quyền/license và chi phí context; không tương xứng mục tiêu dùng đúng theo dự án.

## Quyết định

Chọn phương án 2 theo **D-776**, bổ sung phạm vi ADR-0145, giữ lịch sử quyết định cũ.

- Thêm **19 skill**, tổng **40 skill** trong repo, gồm **24 skill UI/UX**.
- Platform/Figma: `ui-figma`, `ui-swiftui`, `ui-material3`, `ui-mobile`.
- Research/measurement: `ux-research`, `ux-measure`, `ux-experiment`.
- Nội dung/khả năng đọc: `ui-a11y`, `ui-content`, `ui-data-viz`, `ui-diagram`.
- Tài sản/câu chuyện: `ui-illustration`, `brand-identity`, `design-presentation`.
- Marketing/nguồn: `ui-marketing`, `ui-demo`, `ui-store-assets`, `ui-rebuild`, `ui-reference`.
- Mỗi skill có hai mirror byte-identical `.claude/skills` và `.agents/skills`; mỗi chuyên môn có một method
  tại `framework/06-design-ux/`. [Catalog](../../framework/06-design-ux/skill-catalog.md) chọn theo task,
  stack, đầu ra và tool capability; không bắt agent đọc tất cả phương pháp.
- Giữ `/ui-design` cho prototype chức năng, `/optimize` cho performance, `/ui-system` cho adoption hệ thống.
  Không thêm entrypoint cho capability đã có nhà chỉ để tăng số lượng.
- Giữ mọi prompt routing cũ và hai ngưỡng hiện hành; thêm ba prompt tự nhiên cho mỗi skill mới.
  Negative routing đặt trong body; mô tả metadata tập trung nhiệm vụ riêng để giảm giành trigger.
- Tích hợp vào entrypoint/index/AGENTS. Dự án đích nhận qua installer hiện có; method không phụ thuộc
  skill-local reference vốn không thuộc ánh xạ installer.
- Có skill không có nghĩa có sẵn tài khoản Figma, browser, SDK, device, analytics hoặc người tham gia.
  Thực thi phần độc lập và báo **Not tested** cho lớp chưa chạy; phân biệt demo/simulation với sản phẩm thật.
- Tự diễn giải kỹ thuật có ích, giữ source pin/read-depth/license. Không vendor executable, dataset,
  asset, preset, package, external harness hoặc artifact schema. Không nhập quy tắc SDK/size/aesthetic cứng.
- Không đổi quyền, gate, ID/mức checklist, CI budget, dependency, schema, SSOT, release hoặc reviewer.
  Agent chọn specialist phù hợp; không nối tất cả thành vòng kiểm bắt buộc.

## Hệ quả

Agent có nhiều lựa chọn sẵn trong repo cho nhiệm vụ hiếm nhưng có giá trị, đổi lại metadata catalog lớn hơn.
Thân skill ngắn, phương pháp sâu theo nhu cầu; chưa có phép đo tiết kiệm token hoặc tăng UX theo phần trăm.
Routing tất định bắt lỗi trong tập prompt, không bảo đảm mọi host/model định tuyến giống nhau.
Các integration/native/export được kiểm ở mức thực sự có môi trường; không quảng bá như đã chạy trên mọi stack.

Đây là repo-owned skills. Không cài personal skills toàn tài khoản; không đổi ứng dụng hoặc workspace Figma
ngoài nhiệm vụ được giao. Không cắt phiên bản mới ở lát này.

## Xác nhận và đường lùi

Kiểm spec/mirror/routing, parser ADR, validate/links và `gate-fast` hiện hành; installer vào repo tạm.
Thử tác vụ với ngữ cảnh mới trên các mẫu đại diện; ghi input, output và giới hạn, không gọi đó là benchmark tăng chất lượng.
Kết quả cụ thể tại [báo cáo](../../research/2026-12-08-ui-ux-specialist-catalog.md).
Hoàn tác commit mở rộng và index/routing tương ứng; giữ năm skill UI/UX cùng method đã có trước D-776.
Xem lại khi có evidence task định tuyến sai, overlap gây làm thừa hoặc SDK/source thay đổi đáng kể.
