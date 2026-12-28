# Rà nâng phụ thuộc ngày 28/12/2026

Mốc `58cc8960`. Ba lượt rà độc lập bao phủ phần thay đổi theo `audit plan`. Không có phát hiện đỏ hoặc cam mới trên cây đã gộp. Hai điểm xanh về kiểm kê được sửa ở `b3e3b307` theo D-1010.

| Phạm vi | Bằng chứng |
|---|---|
| DOC, HAR · #1528 | Bảy hàng giữ lịch sử và phát hiện. Kiểm liên kết, ghim guard trên CPython 3.13–3.15 và 118 ca hồi quy qua. `doctor --json` còn cảnh báo sandbox, không có lỗi. |
| SEC, DEP, TEST, DOC · [#1531](https://github.com/www-donghanhcungban-org/X-Templates/pull/1531) | 11 SHA-256 khớp [nguồn PyPI](DEPENDENCIES.md). Tám ca về lịch nâng, quét phụ thuộc, ghim mẫu và danh sách nâng qua. [CI](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/52253711126) qua. `git diff --exit-code aa6da470 1db0d49e` trả 0. AUD-DOC-378 và AUD-DEP-046 ghi trong sổ. |
| SEC, CI, TEST · [#1532](https://github.com/www-donghanhcungban-org/X-Templates/pull/1532) | [Action 3.5.0](https://github.com/actions/create-github-app-token/blob/acaece7d8da19e4b5d04e168913c70a76932682e/main.js#L22-L29) có thể dùng OIDC khi khóa trống. Bản đề xuất ban đầu bị trả lại. Đã thêm kiểm trước khi tạo token. Kiểm bằng khóa giả và chuỗi trống, giữ phạm vi kho và quyền. `python3 -m unittest tests.test_release_assets.ReleaseAssetsTest tests.test_feedback_enforcement.RealReportTest` qua 22 ca. `git diff --exit-code ce2272b4 58cc8960` trả 0. |

Trên `ce2272b4`, `loop verify --all` qua 3 Gate và 69 lệnh. G7 trước khi cập nhật sổ chỉ chặn ở review_debt. Chạy với /tmp riêng, giữ đường dẫn worktree đã đăng ký. Lượt dùng /tmp chung có lỗi khởi tạo vòng và socket trong sandbox. Một lượt lệch perm-check giữa bản đóng gói và cây nguồn, chạy lại qua, chưa kết luận nguyên nhân.

Đã chạy `install.py --plan` từ `aa6da470` trên bản sao x-shop `386f469a` và xboss `1d3d837d`, cùng bản 3.51.0. Cả hai trả 0, không thêm allow hay gỡ deny. Đây chỉ là dự báo. Chưa chạy hành trình nghiệp vụ, nâng và lùi trên hai kho. Chưa thử gỡ pyee, đo tải hoặc dùng khóa thật. Không dùng chữ ký 3.52.0 cho cây mới.
