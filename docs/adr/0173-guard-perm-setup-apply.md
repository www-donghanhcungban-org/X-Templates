# ADR-0173: Guard chặn `xt-perm-setup.sh --apply`; nới trần dòng của guard

- **Trạng thái:** Đã chấp nhận ngày 2026-12-19 theo D-898 (sửa phát hiện 🔴 của rà độc lập lô B).
- **Liên quan:** [ADR-0171](0171-perm-check-read-only.md) (perm-check, script chủ chạy) · [ADR-0166](0166-guard-loop-reassign-hash-path-option-cluster-line-ceiling.md) (trần trước) · [ADR-0043](0043-size-budget.md) · [ADR-0018](0018-deny-dangerous-allow-rest.md) · [SPEC-perm-check](../specs/SPEC-perm-check.md) §3.3.

## Bối cảnh

- **Lô B 🔴.** SPEC-perm-check §3.3 hứa "guard vẫn áp dụng nếu agent thử chạy" script cài quyền.
- Ở base `4611534d`, guard cho qua (`NONE`, cả hai chính sách) ba dạng gọi: `scripts/xt-perm-setup.sh --apply`, `bash scripts/xt-perm-setup.sh --apply` và `.xtemplates/scripts/xt-perm-setup.sh --apply`.
- Trong khi đó, gọi thẳng `gh secret set XT_STEWARD_TOKEN …` hay `gh api --method PUT …/rulesets/…` thì bị `deny DESTROY`. Agent làm được qua script điều mà guard chặn khi gọi thẳng.
- Agent còn sửa được `.github/rulesets/*` (lớp gate chỉ đòi nêu lý do), rồi chạy `--apply` để hạ bảo vệ nhánh phía máy chủ.
- `guard.py` có 25.833 dòng, đúng trần của ADR-0166.

## Quyết định

1. **Thêm `_perm_setup_applies`**, đặt cạnh `_steward_applies`.
   - Dùng lại `normalize`, `_no_redirects`, `_shell_script_arg`, `_vague`, `STDIN_FEEDERS`.
   - **Chương trình:** `xt-perm-setup.sh` ở bất kỳ đường dẫn nào. Nhận các dạng gọi:
     - gọi trực tiếp;
     - sau wrapper mà `normalize` bóc (`env`, `exec`, `nohup`…);
     - qua shell `bash`/`sh`… không có `-c` (dạng `-c` do bước quét lồng xét);
     - qua `source`/`.`.
   - **Điều kiện chặn** (một trong các ý):
     - có `--apply` ở vị trí bất kỳ;
     - có đối số mờ (`$M`, glob);
     - cờ đến từ stdin (`xargs`/`parallel`);
     - chương trình là token mờ (`$S --apply`) và có `--apply` nguyên văn.
   - **Mức chặn:** lý do mang dấu `DESTROY_ASK`, tức mã `DESTROY`, giống `gh secret set` gọi thẳng. Mặc định là `deny`, chính sách `strict` thì hỏi.
   - **Vẫn cho qua:** không cờ, `--dry-run`, `--help`, và lệnh chỉ đọc chữ (`grep`, `shellcheck`, `bash -n`).
2. **Chủ chạy `--apply` ở terminal riêng** của mình, không qua agent. SESSION-SETUP §6 và SPEC §3.3 bỏ hướng dẫn `! scripts/xt-perm-setup.sh`.
3. **Trần dòng `.claude/hooks/guard.py` nâng 22 dòng, từ 25.833 (ADR-0166) lên 25.855** (`wc -l` sau sửa). Phần thêm gồm hằng `PERM_SETUP_APPLY_WHY`, hàm `_perm_setup_applies` và dòng gọi trong `bash_decision`.

## Chưa xác minh

- Chưa biết lệnh `!` (chế độ bash người gõ trong phiên Claude Code) có đi qua hook PreToolUse hay không. Chưa thử, chưa có nguồn.
- Nếu có đi qua, `! …--apply` cũng bị chặn. Vì vậy hướng dẫn chỉ nêu cách chạy ở terminal riêng.

## Hệ quả

- **Luật mới là tập cha của luật cũ:** chỉ thêm `ask`/`deny`, không bỏ quyết định chặn nào.
- **Giới hạn còn lại** (giống luật `pr steward --apply`): bản chép đổi tên (`cp … x.sh; ./x.sh --apply`) không nhận được theo tên.
- **Chặn oan có chủ đích:** `bash scripts/xt-perm-setup.sh "$MODE"` bị chặn kể cả khi `$MODE` rỗng, vì guard không biết giá trị.
