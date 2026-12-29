# Rà sau #1549 ngày 29/12/2026

## Đối chiếu sau khi gộp #1552

Trên `28566ea6`, cả hai lệnh Gate của T-5956 và T-5957 trả 0 trên Linux.
`git diff --stat 370ed87b 28566ea6` chỉ liệt kê PROGRESS, báo cáo này,
sổ audit và danh sách ID trong `tests/fixtures/autonomy/scope.json`.
Mã và bài kiểm thử khớp bản đã rà độc lập bên dưới. Kết quả Windows
thuộc lượt rà trước khi gộp.

## Rà lại trên `d85986bb..0d8c77da`

Lượt rà độc lập đọc toàn bộ thay đổi, kiểm 86 ca và dựng lại ghim trên ba bản Python.
Các lệnh này trả 0 nhưng hai phép thử bổ sung tái hiện lỗi cam.

- AUD-HAR-1128 mở lại. Nhả luồng ở đầu shutdown sau KeyboardInterrupt, trước khi
  huỷ Future. Truy vấn marks vẫn chạy. Sau D-1021, 9 ca MergeRequiredEvidenceTest qua.
- AUD-HAR-1130. Trên Windows, giữ ô duy nhất rồi dừng tiến trình yêu cầu.
  Sau một giây, turn.lock vẫn bận. Sau D-1022, dừng Git Bash nhả lượt ngay khi
  ô đối chứng còn bận. Build tiếp theo nhận một ô. 23 ca test_slots qua trên
  Linux và Windows. Hai Gate trong [kế hoạch](../autopilot/PLAN-harden-pr-cancel.md) trả 0.

Lượt rà độc lập sau sửa ở `370ed87b` kiểm lại bốn tệp mã và test.
16 ca Linux, 7 ca Windows và phép thử dừng tiến trình yêu cầu khi ô còn bận
đều trả 0. Không phát hiện thêm lỗi trong phạm vi này.

## Lượt đầu

Ba lượt đọc độc lập trên `49e13ed4..d85986bb` phát hiện bốn lỗi cam, không có lỗi đỏ
hoặc xanh mới. Giữ mức rút gọn của [lần quét đủ](AUDIT-REPORT-2026-12-28-full.md).
`python3 scripts/xt.py audit plan` trả 0 và chọn tám nhóm ARCH, SEC, CODE, TEST,
DEP, DOC, XFEAT, HAR. `doctor --json` trả 0, còn cảnh báo sandbox. Kiểm blueprint
nghiêm ngặt trả 0, 65 MUST đã tick và 5 miễn. 72 tham chiếu có tệp thay đổi
cần đối chiếu khi dùng lại bằng chứng, chưa xác minh thủ công toàn bộ.

## Tái hiện và đối chiếu độc lập

- **AUD-HAR-1126**. Cho import fcntl báo ImportError trong bản tạm, chạy build,
  test và gate-par. Ở hai mốc, hold đều trả 0 với số ô 0/0. Chỉ mốc sau
  từ chối cả ba lệnh với mã 1. Trên CPython 3.15.2 Windows, gọi acquire hai lần
  với wait=0 và total=2 trong thư mục trống trả 0 rồi 0, phép kiểm đòi 2 rồi 0 trả 1.
- **AUD-HAR-1127**. Giữ một ô duy nhất, giao ba Gate cho hai luồng, gửi SIGINT lúc
  chờ Future rồi nhả ô. Lượt kiểm độc lập ghi cả ba Gate chạy sau tín hiệu.
  Phép so hai bản bằng mã động bị chặn. Đường API công khai ở mốc sau đủ tái hiện.
- **AUD-HAR-1128**. Cho bốn lượt đọc giả chờ, gửi SIGINT rồi nhả. Hai lượt
  kiểm độc lập đều thấy chạy cả ba truy vấn còn lại trước khi trả KeyboardInterrupt.
  Phép khẳng định không còn truy vấn mới trả 1. Không gọi mạng ở phép thử này.
- **AUD-HAR-1129**. Với XT_JOBS và XT_SLOTS bằng một, mỗi nhóm tạo một tệp và chờ
  hai nhóm kia. Cả ba thấy đủ tệp trong khi gate-par chỉ báo giữ một ô. Lượt kiểm
  độc lập dùng đồng hồ đơn điệu thấy ba nhóm cùng chạy khoảng 0,901 giây.

## Phần đã kiểm và giới hạn

Lô FB-018 và guard chạy 48 ca chọn lọc qua hai lượt unittest, đều trả 0, gồm ghim host,
SHA, lỗi API, điều kiện CI và luật nhánh. Lô nâng cấp, ghim E2E và tài liệu chạy
11 ca unittest, kiểm liên kết và đối chiếu sổ, đều trả 0. Giữ ưu tiên phục hồi giao dịch
và mẫu AGENTS khi cài. Không đổi phiên bản phụ thuộc. Chưa đo p95 trên Windows,
chưa thử cài thư viện hệ thống thật hoặc quét lại toàn lịch sử ở mốc này.

[Kế hoạch](../autopilot/PLAN-harden-cpu-cancel.md) theo D-1018 và D-1019 xử lý bốn lỗi trước khi
xét ký, giữ giới hạn của [báo cáo trước](AUDIT-REPORT-2026-12-29-delta.md).

## Kiểm lại bản sửa

Sáu bài kiểm mới trên mã cũ trả 1. Hai lệnh Gate của T-5953 và T-5954 sau sửa
đều trả 0 trên Linux. Các ca dùng thư mục riêng và nguồn đọc PR giả.
Trên CPython 3.15.2 Windows, `python.exe -B -m unittest tests.test_slots.SlotsTest`
trả 0 cho 15 ca, gồm tranh ô, nhả khi tiến trình chết và chờ đủ ô.
Phép thử hai lần lấy ô trong cùng tiến trình trả 2 rồi 0, sau khi nhả lấy lại đủ 2.
Trên Git Bash với bản sao hai script trong `.xtemplates/scripts`, lệnh build
chạy `printenv XT_JOBS XT_SLOTS` in 2 và 0 sau khi nhận 2/20 ô, exit 0.
Chưa chạy toàn bộ bộ cài hoặc CLI trên Windows gốc.

Trước commit `fa8b67db`, `gate-fast` với 12 tiến trình trả 1 ở ca vòng lặp
1.000 phần tử của guard (BUDGET). Chạy riêng ForNumericSampleTest đạt 4 ca.
Chạy lại toàn bộ `env XT_JOBS=9 scripts/dev-task.sh gate-fast` sau 541,7 giây
chờ đủ ô trả 0. Không đổi hạn quét hoặc cấu hình kiểm thử.
