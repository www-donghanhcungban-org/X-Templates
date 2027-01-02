# ADR-0214: Mức tự chủ khi tạo cấu hình dự án

- **Trạng thái:** Đã chấp nhận ngày 2027-01-02 theo D-1056. Đang triển khai trong T-5992.

## Bối cảnh

Ngày 2027-01-02, chủ dự án chọn L4 cho khung và dự án đích. Tại `186b29cf`,
khung dùng L4 nhưng mẫu và hồ sơ autonomous vẫn tạo L3.

## Phương án đã xét

Giữ L3 giảm thay đổi cho người cài mới nhưng buộc họ sửa tay để khớp với khung.

## Quyết định

Chọn L4 khi tạo cấu hình mặc định và autonomous. Chỉ cần đổi mẫu và hồ sơ cài đặt.
Giữ safe ở L1 và giữ lựa chọn của dự án khi cài lại.

## Hệ quả và xác nhận

L4 cho phép thăng cấp canary khi đủ điều kiện theo ADR-0136. Việc gộp vẫn qua
`pr next`, kiểm CI và ghim head. Dự án muốn giới hạn tự động hoá có thể chọn safe
khi cài mới hoặc đặt lại L3 trong `xt.yaml`.

`InstallPresetTest` kiểm các cách cài và việc giữ cấu hình cũ. `DoctorFixTest`
kiểm cảnh báo khi hồ sơ lệch. Xem lại khi L4 thay đổi quyền hoặc trình nâng cấp
bắt đầu ghi lại chính sách của dự án.
