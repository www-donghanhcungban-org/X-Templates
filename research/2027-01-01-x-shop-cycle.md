# Chu trình nâng rồi lùi x-shop ngày 01/01/2027 · T-5980

**Đủ chu trình trên một bản sao.** x-shop nâng từ 3.51.0 lên v3.53.0, cài lại, qua cổng, lùi bằng `git revert` và
qua cổng lần nữa. Không đẩy gì lên x-shop.

| Mốc | Giá trị |
|---|---|
| x-shop, nhánh `master` | `ab51ccf551de16997f1e65ed2275aa6ce593dafe` |
| Khung cũ | 3.51.0 (`12c010c0`), kèm ba git hook |
| Ứng viên | v3.53.0 (`0114cb11`) |
| Runtime | Node 26.13.1, pnpm 10.28.0 |
| Commit nâng, commit lùi (chỉ có trên bản sao) | `029c5b1`, `5201a90` |

## Kết quả

| Phép kiểm | Sau nâng | Sau lùi |
|---|---|---|
| Cổng commit `gate-fast`: định dạng, lint, typecheck, test | xanh | xanh |
| Test domain, storefront, backend | 302, 1.486, 3.626 qua | 302, 1.486, 3.626 qua |
| `xt.py ci-check` | 12 workflow, đạt | 12 workflow, đạt |
| `xt.py doctor --json` | `ok: true`, 7 cảnh báo | `ok: true`, 6 cảnh báo |
| Tính tiền bằng mô-đun thật | 53.998 đồng, từ chối 0,1 | 53.998 đồng, từ chối 0,1 |

- Tệp thực đổi ngoài `.xtemplates/framework` và `.xtemplates/scripts` khớp kế hoạch của trình cài. Commit nâng đổi 115 tệp.
- Cài lần hai không đổi tệp nào (so mode và sha256).
- Cây sau `git revert` trùng commit gốc (`git diff` rỗng).
- Sau khi cài lại hook 3.51.0, mọi tệp và git hook của mốc ban đầu trùng byte và mode. Tệp thừa duy nhất là
  `apps/storefront/tsconfig.tsbuildinfo` do typecheck sinh. Ảnh chụp bỏ `node_modules`, `dist`, `.next`, `.medusa`,
  `__pycache__`, `.turbo` và `.git` trừ `.git/hooks`.
- Gate của task, `python3 scripts/xt_rollback_drill.py`, đạt.

## Điều cần biết khi đọc số

- Trong phiên Claude Code, git hook `pre-commit` thoát 0 và nhường cho hook của phiên. Phiên chạy diễn tập là phiên
  của khung, nên `git commit` không chạy cổng. Cổng được gọi riêng ngay sau đó bằng chính `.git/hooks/pre-commit`,
  bỏ biến `CLAUDECODE`.
- Cài lại đúng bản đang có vẫn viết lại `.xtemplates/VERSION` và `manifest.json`. Lùi bằng `git revert` rồi cài lại
  hook cũ để lại đúng hai tệp này như lúc dựng mốc.
- Người dùng x-shop còn phải gộp tay `AGENTS.md.xtemplates-new`, `xt.yaml.xtemplates-new` và ghép lại `BLUEPRINT.md`.

**Chưa kiểm.** `pnpm test:integration` (cần PostgreSQL), `pnpm build`, E2E, CI từ xa, phiên agent thật trên bản đã nâng.
