# X-Templates — Xác nhận triển khai toàn bộ

Ngày 08/12/2026 (Việt Nam). Chủ dự án đã xác nhận triển khai hai hạng mục dưới đây, tạo commit và PR; chỉ merge thay đổi triển khai khi CI xanh, test đạt và các cổng bắt buộc được thỏa mãn.

**Trạng thái: đã phê duyệt phạm vi; chưa xác nhận triển khai runtime hoặc kiểm thử.** Tài liệu này không cấp quyền runtime mới, không thay thế consent/grant, không tự miễn review và không chứng nhận chất lượng.

## Phạm vi

- Tối giản review và review-alt: điều phối một owner, chống trùng, phân loại theo rủi ro, tái sử dụng bằng chứng đúng subject/scope/policy; giữ kiểm độc lập và mọi gate bắt buộc. Không hạ gate chỉ vì chi phí.
- Nâng cấp toàn bộ skill ngoài UI/UX: kiểm kê skill hiện hữu; nghiên cứu nguồn gốc và license; chọn lọc kỹ thuật có ích cho backend, kiến trúc, dữ liệu, bảo mật, testing, DevOps, deploy và điều phối agent. Ưu tiên nạp theo nhu cầu, không nhân bản hướng dẫn; đồng bộ mirror và installer.
- Tiếp tục roadmap agent tự chủ năm bước đã merge, theo thứ tự phụ thuộc và phạm vi đã chốt.

## Kế hoạch và tiêu chí

Thực hiện theo [roadmap năm bước](2026-12-07-autonomous-five-step-workflow.md) và [nghiên cứu tối ưu review](2026-11-30-review-optimization.md). Không coi PR tài liệu là PR triển khai. PR-5 (miễn bổ sung) vẫn cần dữ liệu pilot theo roadmap.

- [ ] Kiểm kê trạng thái main, xác định các thay đổi đã có và phần thiếu.
- [ ] Triển khai review theo rủi ro, chống trùng và kiểm tra bằng chứng; test các trường hợp stale, scope/policy đổi, retry và blocker.
- [ ] Nâng cấp skill ngoài UI/UX dựa trên nguồn có kiểm chứng; test routing, mirror, installer và hành vi đại diện.
- [ ] Hoàn thiện checkpoint/revision/resume và giao hàng theo roadmap; kiểm quyền và rollback.
- [ ] Chạy gate-fast và CI đầy đủ trên đúng head; ghi kết quả thực tế, giới hạn runtime và usage/pilot.
- [ ] Merge từng PR đủ điều kiện, kiểm main sau merge; không bypass branch protection.

Mỗi hạng mục chỉ được đánh dấu hoàn tất khi có commit, test và bằng chứng phù hợp. Chủ dự án không cần xác nhận lại các quyết định kỹ thuật trong phạm vi đã giao; thay đổi mục tiêu, quyền hoặc ngân sách thực sự mới vẫn tuân thủ chính sách hiện hành.
