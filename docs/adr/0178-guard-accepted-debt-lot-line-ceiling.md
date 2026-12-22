# ADR-0178: Đóng lô nợ cam của guard; nới trần dòng của guard

- **Trạng thái:** Đã chấp nhận ngày 2026-12-22 theo D-926 (T-5793; AUD-HAR-452, 453, 595, 596, 600, 601, 615, 924; AUD-SEC-128, 518).
- **Liên quan:** [ADR-0173](0173-guard-perm-setup-apply.md) (trần trước) · [ADR-0119](0119-guard-pr-draft-and-line-ceiling.md) (PR nháp) · [ADR-0043](0043-size-budget.md) · [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

Các phát hiện này được hoãn ở D-857, D-860, D-862 vì `guard.py` ở đúng trần 25.855 dòng. Chủ repo yêu cầu sửa trong 3.48.0 (D-926). Lệnh tái hiện ở base `5a82d918` đều có quyết định rỗng hoặc `ask` mà chính sách mặc định cho qua, trừ AUD-SEC-518.

## Quyết định

| Mục | Luật mới | Dòng |
|---|---|---|
| AUD-HAR-595 | Ghi `.pyc` vào `scripts/`, `xt_app/`, `xt_checks/` của CLI bị chặn như ghi `__pycache__`; xoá thì vẫn qua | +5 |
| AUD-HAR-600 | `find <tổ tiên của gốc> … \| xargs rm` tính đường tương đối từ thư mục thật nên thấy tệp hàng rào | +1 |
| AUD-HAR-601 | `git tag` có tên mà phần trước `$`/backtick còn hợp với `vX.Y.Z` bị chặn như tag phiên bản | +2 |
| AUD-HAR-452, 453 | Từ tách được xét ở mọi `gh` trong lệnh đơn, `"$@"`/`"${a[@]}"` tính là tách trong nháy kép | +12 |
| AUD-HAR-453 (gốc) | `-n` sau toán hạng của `bash -s`/`bash /dev/stdin` là tham số vị trí, script từ stdin vẫn được quét | +1 |
| AUD-HAR-615 | `POST …/pulls` và `createPullRequest` (cả qua `curl`) phải thấy chắc `draft` là true khi `merge_queue: fifo` | +23 |
| AUD-HAR-924, AUD-SEC-128 | Khoá cấu hình một lần có biến, và `core.hooksPath` một lần trỏ thư mục lạ, là `HOOK_BYPASS` | +9 |
| AUD-HAR-596 | Lệnh của tool `PowerShell`: cách đọc bash cộng câu PowerShell xét như `pwsh -Command`, cách chặt hơn thắng | +22 |
| AUD-SEC-518 | Các bản sau đã chặn, chỉ thêm test ghim | 0 |

**Trần dòng `.claude/hooks/guard.py` nâng 75 dòng, từ 25.855 lên 25.930** (`wc -l` sau sửa).

Phần sửa gốc của AUD-HAR-453 đóng luôn một lỗ rộng hơn: `echo 'rm -rf ~' | bash -s x -n` từng lọt ở cả hai chính sách.

## Phương án đã loại

- **AUD-HAR-595, đổi `PY_LOADER` cho thư viện chuẩn đứng trước:** `_lib.sh` phải giữ bộ nạp giống hệt, và mô-đun của CLI vẫn bị che được. Rào chỗ ghi nhỏ hơn.
- **AUD-SEC-128, chặn mọi giá trị `core.hooksPath`:** `/dev/null` tương đương `--no-verify` mà D-218 đã chấp nhận, `.husky` là thư mục hook của dự án và có ca đối chứng ghim. Bốn giá trị `""`, `/dev/null`, `.husky`, `.husky/_` giữ như trước.
- **AUD-HAR-596, xét cả lệnh PowerShell bằng luật `pwsh`:** danh sách chỉ đọc của luật đó chặn cả `git status`.

## Hệ quả

- Luật mới là tập cha của luật cũ. So quyết định thô và quyết định mặc định của base với nhánh trên corpus và chữ lệnh trong test guard: không ca nào nới.
- **AUD-HAR-488 không sửa ở đây.** Mục đó là chặn oan (`gh pr merge N --disable-auto -R o/r`), sửa nghĩa là nới guard.
- Chặn oan có chủ đích:
  - `git tag "$V"` bị chặn kể cả khi `$V` không phải phiên bản. Viết tên nguyên văn, hoặc có tiền tố chữ (`nightly-$D`).
  - `git -c "$k=…"` bị chặn, trừ mục `http.`. Viết khoá nguyên văn.
  - `gh api …/pulls --input tệp` bị chặn khi `merge_queue: fifo`. Dùng `gh pr create --draft`.
- Giới hạn còn lại:
  - chép cả thư mục vào `scripts/` (`cp -r x/. scripts/`), và mô-đun mở rộng `.so` hay tệp `.py` lạ ở đó. Hai loại tệp sau hiện ở `git status`.
  - câu PowerShell gọi hàm hay alias tự đặt.
