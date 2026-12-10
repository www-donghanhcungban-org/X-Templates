---
status: accepted
implementation-status: implemented-on-branch
date: 2026-12-08
decision-makers: Phiên chính theo phạm vi đã phê duyệt ở PR #1119
---

# ADR-0147: Đặt chỗ review cục bộ trước khi gọi reviewer

- **Trạng thái:** Chấp nhận theo phạm vi đã phê duyệt ở PR #1119; thực thi trên nhánh, chưa merge.

## Bối cảnh

[Roadmap review](../../research/2026-11-30-review-optimization.md) phân biệt khử trùng khi ghi kết quả và khi khởi chạy. Hai phiên cùng thấy `pr next = review` có thể gọi hai model trước khi một kết quả được đăng. Không được dùng tình trạng đang chạy làm review sạch.

## Phương án

- Chỉ nhắc agent chờ: không nguyên tử.
- Dùng comment PR: không loại được race đọc rồi ghi giữa hai host.
- Đặt chỗ cục bộ dưới `state.lock` đã có: nhỏ, không cần dịch vụ, bảo đảm trong cùng store nếu mọi caller tham gia. Khóa chung local/cloud là lát riêng.

## Quyết định

Chọn đặt chỗ cục bộ. `pr claim-review --pr N --head H` giữ một claim mỗi PR trong `.autopilot/review-claims.json`, ghi nguyên tử dưới `state.lock`, kiểm live `pr next` sau khi đặt chỗ, nhả nếu head/action lệch hay lỗi. Không giữ flock qua mạng hay lúc model chạy. Ngay sau preflight, kiểm lại đúng ID/head/hạn dưới `state.lock`; claim mất hoặc bị thay → `stale` với `reason: claim-lost`, không cấp quyền gọi model. Kiểm này không biến lease thành khóa xuyên host hay chứng minh thời gian đơn điệu. PR khác không bị giữ; head đổi của cùng PR chờ lượt cũ nhả để tránh đọc trùng. `pr release-review` nhận đúng ID đã cấp; ID cũ không xóa lượt mới. Lượt hết hạn sau 60 phút; owner phải dừng trước hết hạn hoặc không dùng kết quả làm bằng chứng của lượt mới. Không dùng snapshot để cấp claim. Nếu engine báo `base_stale` do fetch nhánh đích thất bại, trả `error` và nhả claim, không gọi model dựa trên policy cũ. Khi đọc lại thành công có thể xin claim mới; không biến lỗi này thành review sạch hay quyền merge. Sổ hỏng hoặc symlink → lỗi, không ghi đè. Reader kiểm mọi mục trong sổ trước khi cấp/nhả claim; từ chối khóa JSON trùng (kể cả trong từng claim), khóa PR không phải số thập phân dương dạng chuẩn và mục của PR khác bị hỏng. Không tự chữa hay xóa dữ liệu lỗi.

## Hệ quả và giới hạn

Claim chỉ là trạng thái điều phối, tách khỏi `reviews.json`, không được đọc như review, approval, waiver hay quyền merge. Giữ nguyên nguồn và cổng của ADR-0028/0062/0095. Không bảo đảm chống trùng qua clone, worktree có store riêng, host khác, workflow, caller không tham gia hoặc lượt tiếp tục chạy sau hạn. Dựa vào đồng hồ cục bộ; không phải distributed lock. Hoàn tất `pr reviewed`/publish hoặc dừng rồi mới nhả; lỗi publish tiếp tục theo `republish-review`, không tự gọi model lại. Rollback bằng revert lát này; file claim cục bộ còn lại không ảnh hưởng cổng merge cũ. Test tranh chấp, head đổi, expiry, stale release, dữ liệu lỗi và nhánh kiểm live; CI đầy đủ và pilot chi phí vẫn cần xác minh.
