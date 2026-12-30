# Rà sau #1560 ngày 30/12/2026

`python3 scripts/xt.py audit plan` trả 0 tại `aa62ad3f`. So với `626d980b`
có 36 tệp đổi. Sáu nhóm không có tệp cần quét lại. Giữ mức rút gọn của
[lần rà trước](AUDIT-REPORT-2026-12-29-watch.md).

- ARCH, SEC, XFEAT và HAR. Đối chiếu đường chuyển thao tác xoá và đổi tên
  thành kiểm đường ghi và kiểm gỡ nguồn. Bộ adapter và conformance chạy
  77 ca, exit 0, bỏ qua một ca. Bảy cấu hình còn thiếu phiên thật.
- DOC. Đối chiếu hướng dẫn thao tác tệp và phạm vi bằng chứng T-5961,
  T-5962. Còn 28 tham chiếu hạn hỗ trợ và 114 tham chiếu luật cần kiểm lại.
- CODE và TEST. Rà độc lập 18 tệp mã và kiểm thử. Tám bộ kiểm tĩnh và
  tương đương công cụ qua 266 ca, exit 0. Phát hiện hai lỗi cam và một lỗi
  xanh trên dữ liệu ngoài bộ kiểm cũ.

## Tái hiện và kiểm lại

1. AUD-CODE-114. Với tiêu đề `variant,unit_id, unit_id`, cho năm mã lặp ở
   hai nhóm, cột cuối chứa mã riêng. Bộ kiểm không báo giao nhau. T-5963
   yêu cầu SRM000 ở cả hai thứ tự cột.
2. AUD-CODE-115. Đưa cùng ảnh vào danh sách hai lần, bảng ghi tên ảnh
   một lần. CRD001 báo sai. T-5966 giữ kiểm hai ảnh khác thư mục cùng tên.
3. AUD-CODE-116. Đặt chữ `srcdoc = value` trong title của iframe. LOC005
   báo sai cả khi có dấu nháy mã hoá. Kiểm đối chứng thêm thuộc tính thật.

Các ca mới đỏ trước sửa. Sau sửa ở `7ecaa44e`, hai Gate của
[kế hoạch](../autopilot/PLAN-harden-srm-header.md) và
`scripts/dev-task.sh gate-fast` trả 0. Rà lại độc lập chạy riêng
`python3 -B -m unittest tests.test_check_i18n.HtmlTest` qua 9 ca.
Trên mốc main, `loop verify --all` trả 0 cho một Gate và 69 lệnh blueprint.
`release-check` trả 1 vì còn nợ rà. Cần kiểm lại sau gộp.

## Kiểm tích hợp trên nền e26818f6

T-5966 là số mới của phần chưa gộp ở 7ecaa44e sau khi #1561 dùng T-5964.
Giữ phép kiểm hậu tố của #1562, nhóm theo thư mục cha đã giải liên kết và tên tệp.
So khớp cả các tên đầu vào. Khi `..` đứng sau liên kết thư mục, Linux có
thể mở hai tệp khác nhau trong khi Windows mở cùng một tệp.

Trên Windows, hai ca RootTest `test_existing_and_missing` và
`test_web_links_and_existing_directories` báo LLM008 ở e26818f6.
Sau sửa, hai ca và `test_nul_byte_in_destination` qua trên CPython 3.15.2.
Kiểm thêm junction thật trỏ tới thư mục cha bằng `_winapi.CreateJunction`.
Cả liên kết thư mục và tệp bên dưới bị từ chối, `./` vẫn qua.
[CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew)
được đối chiếu ngày 30/12/2026 cho cờ mở thư mục và reparse point.
Khi rà độc lập, chỉ yêu cầu READ_ATTRIBUTES vẫn cho phép đổi tên.
Thêm READ_DATA hoặc LIST_DIRECTORY để giữ khoá chia sẻ. Đích thiếu
quyền đọc có thể báo LLM008 dù người dùng đọc được metadata.

Kiểm chung bốn bộ llms-txt, i18n, srm và credits qua 206 ca trên Linux.
Giữ mở việc xác minh bảy host và trường hợp dòng ngữ cảnh bản vá có chữ
`*** Delete File:` vì quy tắc cắt khoảng trắng của các host có thể khác nhau.

## Kiểm lại #1561–1564

Sau khi gộp #1564, `git diff --exit-code 39f5603c 1a688782` trả 0.
Đối chiếu thêm hai mã trong fixture phạm vi với nhóm CRD001 có sẵn.
`audit plan` tại `1a688782` liệt kê ARCH, SEC, CODE, TEST, DOC và XFEAT.
Giữ mức rút gọn cho sáu nhóm đó. Bảy nhóm khác không có thay đổi cần rà.

Rà độc lập `aa62ad3f..bfb00a47` trên 18 tệp. Năm bộ kiểm qua 226 ca
trên Linux. Trên Windows, 11 ca RootTest qua nhưng kiểm ghi công chỉ
qua 23/24 ca. T-5968 theo D-1032 xử lý hai phát hiện.

- AUD-CODE-117. Trong thư mục WSL phân biệt hoa thường, WindowsPath coi
  hai tên Logo.png và logo.png là bằng nhau dù samefile trả False.
- AUD-CODE-118. Test cố định kết quả theo Linux dù samefile trả True
  trên Windows khi đi qua liên kết rồi quay lên thư mục cha.

Sau sửa ở `dcf21715`, cả 26 ca ghi công qua trên Linux và Windows.
Kiểm lại bằng Python Windows trên thư mục WSL cho đúng một CRD001
ở logo.png khi bảng chỉ ghi Logo.png. Rà lại ARCH, XFEAT và DOC
không thấy thay đổi giao diện dòng lệnh, phụ thuộc hay quy tắc guard.

Hai giới hạn của bộ test Windows có từ trước vẫn còn. Ca i18n gọi
`os.mkfifo` và phép đo walker cũ không quan sát được thao tác native.
