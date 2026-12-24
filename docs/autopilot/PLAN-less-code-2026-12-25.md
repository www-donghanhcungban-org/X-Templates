# PLAN — Viết ít mã hơn, để máy giữ chất lượng

> Lập 2026-12-25 theo yêu cầu của chủ dự án; duyệt D-968. Bằng chứng: [hồ sơ](../../research/2026-12-25-next-level-less-code.md).

## Mục tiêu

Một tính năng quản lý dữ liệu thông thường chỉ cần khai báo, không viết lại bảng, form, quyền và nhật ký. Nút tự chế, màu lạ, tệp phình và mã chép do máy bắt.

**Không làm:** không đổi nền của dự án đang chạy; không thêm luật bằng chữ khi máy kiểm được; không chạy dịch vụ trả phí.

## Ngân sách

- Số vòng: 60 · Chi phí dịch vụ ngoài: 0 USD · Timeout Gate: 1200 giây

## Việc

- [x] `T-5848` Lệnh `xt.py reuse-check`: đếm năm loại nợ dùng lại theo tệp, so với mốc chỉ hạ, dùng được ở dự án cũ (cỡ M; files: scripts/xt_reuse.py, tests/test_reuse.py, docs/adr/0191-reuse-ratchet.md) — Gate: `python3 -m unittest tests.test_reuse`
- [x] `T-5849` Gói `web-app-ts`: Next.js, React, Tailwind, Base UI, Better Auth, PostgreSQL có RLS; khai một tài nguyên thì có bảng, form, quyền, kiểm dữ liệu, nhật ký; dev và test không cần Docker (cỡ L; sau: T-5848; topo: review; files: framework/templates/packs/web-app-ts/, tests/test_packs.py, docs/adr/) — Gate: `python3 -m unittest tests.test_packs`
- [x] `T-5850` CI nghiệm thu gói `web-app-ts` trên PostgreSQL thật, kèm ca đột biến cho cô lập tổ chức, kiểm quyền và kiểm dữ liệu; gói có mặt trong lần chạy đầu (cỡ M; sau: T-5849; files: .github/workflows/, tests/test_ci.py) — Gate: `python3 -m unittest tests.test_ci`
- [ ] `T-5851` Bật `reuse-check` ở các dự án web sau khi cắt bản có lệnh này: mỗi dự án một PR gồm tệp mốc và một bước CI; `xboss` và `dhcb` thêm danh sách mười tệp nên dọn trước (cỡ M; sau: T-5848; files: docs/ops/TARGETS.md) — Gate: `python3 -m unittest tests.test_registry`
- [x] `T-5852` Phần đầu pha P5 của ADR-0097: `install.py --layout artifact` để dự án đích giữ một artefact có băm thay cho cây mã công cụ, lùi được bằng `--layout tree` (cỡ L; sau: T-5848; topo: review; exec: deep; files: scripts/install.py, scripts/xt_layout.py, scripts/xt_launcher.py, docs/adr/) — Gate: `python3 -m unittest tests.test_artifact_layout`
- [ ] `T-5853` Bật `--layout artifact` ở một dự án thật qua một bản nâng, rồi mới quyết việc đặt làm mặc định và đưa bảy mô-đun còn trên đĩa, `dev-task.sh`, hook vào artefact (cỡ L; sau: T-5852; topo: review; exec: deep; files: scripts/xt_layout.py, .claude/hooks/, docs/adr/) — Gate: `python3 -m unittest tests.test_artifact_layout`

## Khi nào coi là đạt

| Việc | Mốc đo | Hiện tại |
|---|---|---|
| T-5849 | Thêm một tài nguyên có bảng, form, quyền, nhật ký bằng một tệp khai báo dưới 60 dòng | Riêng giao diện một màn tương đương ở `X-Workspace` là 518 dòng |
| T-5851 | Không PR nào ở dự án web làm tăng nợ dùng lại mà CI vẫn xanh | Không có cổng |
| T-5852 | Mã Python ở `.xtemplates/scripts/` giảm trên 90 %, đường gọi không đổi | Đạt: 51.308 còn 4.332 dòng |
| T-5853 | Dự án nhỏ giữ dưới 1.000 dòng mã khung | Chưa đạt: còn 4.332 dòng, cộng `dev-task.sh` và hook |

## Việc cần chủ dự án

| Việc | Nếu chưa trả lời |
|---|---|
| Cắt bản kế tiếp để dự án đích nhận `reuse-check` | T-5851 chờ |
