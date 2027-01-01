# Đường cơ sở x-shop ngày 01/01/2027 · T-5978

**Cổng commit của x-shop xanh ở mốc sạch.** 641 lỗi lint của [lượt 28/12](2026-12-28-upgrade-x-shop.md) biến mất
khi cài đủ phụ thuộc toàn kho, nên không cần `T-5979`. Chưa nâng khung, chưa lùi, không đẩy gì lên x-shop.

| Mốc | Giá trị |
|---|---|
| x-shop, nhánh `master` | `ab51ccf551de16997f1e65ed2275aa6ce593dafe` |
| Khung đang cài | 3.51.0 (`12c010c0`) |
| Runtime | Node 26.13.1, pnpm 10.28.0 |
| Cài đặt | `pnpm install --frozen-lockfile`, 1.739 gói. pnpm bỏ qua script dựng của 8 gói theo cấu hình của x-shop |

## Kết quả

| Phép kiểm | Kết quả |
|---|---|
| `pnpm format:check` | exit 0 |
| `pnpm lint` | exit 0 |
| `pnpm typecheck` | exit 0 |
| `pnpm test` (chạy gộp) | exit 1. Một test đo thời gian CPU của storefront quá 5.000 ms khi chạy cùng backend |
| `pnpm --filter @x-shop/storefront test` (chạy riêng) | 1.486/1.486, 82 tệp, exit 0 |
| `pnpm --filter @x-shop/backend test` (chạy riêng) | 3.626/3.626, 100 bộ, exit 0 |
| Test domain, trong lượt `pnpm test` | 302/302, 20 tệp |
| `python3 .xtemplates/scripts/xt.py ci-check` | 12 workflow, exit 0 |
| `python3 .xtemplates/scripts/xt.py doctor --json` | `ok: true`, 6 cảnh báo: provenance, sandbox, session (2), github-text, blueprint-drift |
| Tính tiền bằng mô-đun thật | 59.997 − 5.999 = 53.998, chia 18.000, 17.999, 17.999. Từ chối 0,1 |
| `git status --porcelain` sau khi đo | rỗng |
| Cổng commit `bash .xtemplates/scripts/dev-task.sh gate-fast`, bản sao mới cùng SHA, Node 26.13.1 | exit 0, `GATE-FAST XANH (4 lệnh)`. 302, 1.486 và 3.626 test đều qua |

Bản sao của dòng cuối được cài khi vỏ còn dùng Node 24.21.0 (pnpm cảnh báo `Unsupported engine`), còn cổng chạy bằng Node 26.13.1.

**Lưu ý cho `T-5980`.** Ca `ký tự nở khi chuẩn hoá không làm chậm` nhạy với tải. `pnpm test` gộp có thể đỏ ở cổng
commit. Chạy lại đúng lệnh khi máy rảnh, ghi cả lượt đỏ, không bỏ cổng.

**Chưa chạy.** `pnpm test:integration` (cần PostgreSQL), `pnpm build`, E2E và CI từ xa.
