# ADR-0178: Đóng lô nợ cam của guard; nới trần dòng của guard

- **Trạng thái:** Đã chấp nhận ngày 2026-12-22 theo D-926 (T-5793; AUD-HAR-452, 453, 595, 596, 600, 601, 615, 924; AUD-SEC-128, 518, 1032…1043, 1045…1048).
- **Liên quan:** [ADR-0173](0173-guard-perm-setup-apply.md) (trần trước) · [ADR-0119](0119-guard-pr-draft-and-line-ceiling.md) (PR nháp) · [ADR-0043](0043-size-budget.md) · [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

Các phát hiện này được hoãn ở D-857, D-860, D-862 vì `guard.py` ở đúng trần 25.855 dòng. Chủ repo yêu cầu sửa trong 3.48.0 (D-926). Lệnh tái hiện ở base `5a82d918` đều có quyết định rỗng hoặc `ask` mà chính sách mặc định cho qua, trừ AUD-SEC-518.

## Quyết định

| Mục | Luật mới | Dòng |
|---|---|---|
| AUD-HAR-595 | Ghi `.pyc` vào mọi cấp dưới `scripts/` của CLI bị chặn như ghi `__pycache__`; xoá (cả `git rm`, xargs) vẫn qua | +6 |
| AUD-HAR-600 | `find <tổ tiên của gốc> … \| xargs rm` tính đường tương đối từ thư mục thật nên thấy tệp hàng rào | +1 |
| AUD-HAR-601 | `git tag` có tên mà phần trước `$`/backtick còn hợp với `vX.Y.Z` bị chặn như tag phiên bản, kể cả hậu tố (`v1.2.3-rc.$N`) | +3 |
| AUD-HAR-452, 453 | Từ tách được xét ở mọi `gh` trong lệnh đơn, `"$@"`/`"${a[@]}"`/`"${!r}"` tính là tách trong nháy kép; quá 32 chữ `gh` thì chặn | +17 |
| AUD-HAR-453 (gốc) | `-n` sau toán hạng của `bash -s`/`bash /dev/stdin` là tham số vị trí, sau `--rcfile`/`--init-file` là giá trị, `+n` tắt lại; script từ stdin vẫn được quét | +10 |
| AUD-HAR-615 | `POST …/pulls` và `createPullRequest` (cả qua `curl`) phải thấy chắc `draft` là true khi `merge_queue: fifo`; thân `--input` luôn bị chặn | +27 |
| AUD-HAR-924, AUD-SEC-128 | Khoá cấu hình một lần có biến, và `core.hooksPath` một lần trỏ thư mục lạ, là `HOOK_BYPASS` | +19, gồm 1035 |
| AUD-HAR-596 | Lệnh của tool `PowerShell` đọc ba cách, cách chặt nhất thắng: nguyên văn như bash; viết lại cho bash (`\` thành `/`, bỏ chú thích và `&`); từng câu PowerShell dịch sang `rm`/`cat`/`cd`, câu ghi/chạy khác là `BUDGET` | +277, gồm 1034, 1039…1041 |
| AUD-SEC-518 | Các bản sau đã chặn, chỉ thêm test ghim | 0 |
| AUD-SEC-1032 | Endpoint `gh api` có biến đọc thêm với `$R` là cả `chủ/tên`, đầu đường dẫn là một repo | +55, gồm 1036, 1037 |
| AUD-SEC-1033 | `find` in ra chính thư mục hàng rào rồi `xargs rm` là `BUDGET` | +2 |
| AUD-SEC-1034 | `Get-Content`, `Select-String`, `Env:X` xét như `cat`, `printenv`; `Format-Volume` không còn là lệnh đọc | ở 596 |
| AUD-SEC-1035 | Biến `GIT_CONFIG_*` đặt cho lệnh khác git (`make`, `sh -c`) xét như đặt cho git; `GIT_CONFIG_KEY_<i>` thiếu giá trị tính là không biết | ở 924 |
| AUD-SEC-1036, 1037 | `PUT` tới `…/pulls/N/merge`, `merge-async`, `agent-merge`, hay endpoint có biến bung ra được chúng, là merge chưa kiểm; cả qua `curl`. Mutation `enqueuePullRequest` cũng vậy | ở 1032 |
| AUD-SEC-1038 | `find -type f` chỉ được tin trong chuỗi AND đơn: không phủ định, danh sách, or, ngoặc, dấu phẩy | +7 |
| AUD-SEC-1039 | Ở tool PowerShell, lệnh có luật hay lệnh đọc tệp nhận đối số `(…)` là `BUDGET`, trừ lời nhắn `-m (…)` của git | ở 596 |
| AUD-SEC-1040 | `\| foreach X`, `-MemberName:X` là `BUDGET` khi `X` không phải thuộc tính đọc | ở 596 |
| AUD-SEC-1041 | Tên khác của lệnh đã có luật: `fhx`, `ipcsv`, `sal`, `ipmo`, `${HOME}`, `FileSystem::`, `gi env:X` | ở 596 |
| AUD-SEC-1042, 1043 | `xargs cp`, `mv`, `install`, `ln` có đích là thư mục chứa tệp hàng rào là `BUDGET`, nguồn nào cũng vậy; đích `scripts/` thì chỉ khi lệnh nhắc `.pyc`, hay có mẫu tên khớp được nó (`*.*`, `*.py*`) | +35, gồm 1046 |
| AUD-SEC-1045 | Ở tool PowerShell, lệnh gốc (`git`, `gh`, `cp`) trong khối một dòng, hay sau `return`, `exit`, `throw`, được xét như khi đứng một mình | +28 |
| AUD-SEC-1046 | Luật `xargs` đọc cả lệnh một lần cho mọi `xargs`, và dừng ở hạn 15 giây | ở 1043 |
| AUD-SEC-1047 | `xt_adapter.py` đặt một hạn chung cho mọi thư mục, bằng 60 % hạn hook của host (Grok 6 giây, các host khác 18 giây), tính từ lúc nhận payload. Quá hạn là `BUDGET`; `merge-check` chỉ được phần giờ còn lại | 0 |
| AUD-SEC-1048 | Khi `git rev-parse` lỗi hay quá 3 giây, `xt_adapter.py` tự tìm gốc repo như git. Guard ở thư mục cha chỉ được nạp khi thư mục đó là gốc repo, và `.git`, `.claude`, guard thuộc mình hay root, hoặc adapter đang chạy cài trong chính repo đó (ca container uid khác). Repo cha không tin được thì bỏ qua khi git đã từ chối, chặn khi git chưa trả lời. Guard ở chính thư mục đang đứng cũng được xét, một bên chặn là chặn. Kho con không có guard thì dùng guard của kho ngoài | 0 |

Ba sửa đi kèm ở tool PowerShell, đều do bản trước của lô gây ra:

- Mẫu tìm của `rg`, `grep`, `git grep`, `findstr`, `Select-String` giữ nguyên `\` (`rg "process\.env" src`). Tệp của các lệnh đó vẫn xét theo luật đọc bí mật.
- Ba lần đọc và hai bước viết lại dùng chung một hạn 15 giây, và dừng khi đã có `deny`. Bộ đọc câu là tuyến tính (`echo (a) (a) …` 20 KB từng mất 42,7 giây, nay 3,2 giây).
- Phương thức gọi trên đối số trong ngoặc (`return (gi x).Delete(1)`) là `BUDGET`, và `>` trong nháy là chữ thường.

**Trần dòng `.claude/hooks/guard.py` nâng 487 dòng, từ 25.855 lên 26.342** (`wc -l` sau sửa; cột Dòng cộng đúng số này, đếm theo `git diff`). Bản đầu của lô là +75 dòng; bốn lượt rà độc lập tìm thêm các dạng còn lọt và chặn oan, phần sửa thêm 176, 153, 43 rồi 40 dòng. Bộ đọc câu PowerShell chiếm hơn nửa.

Endpoint `PUT /repos/{owner}/{repo}/pulls/{n}/merge-async` (có `bypass_rules`) và `PUT /agents/repos/…/agent-merge` đọc từ `github/rest-api-description`, `api.github.com.json`, ngày 2026-12-22.

Phần sửa gốc của AUD-HAR-453 đóng luôn một lỗ rộng hơn: `echo 'rm -rf ~' | bash -s x -n` từng lọt ở cả hai chính sách.

## Phương án đã loại

- **AUD-HAR-595, đổi `PY_LOADER` cho thư viện chuẩn đứng trước:** `_lib.sh` phải giữ bộ nạp giống hệt, và mô-đun của CLI vẫn bị che được. Rào chỗ ghi nhỏ hơn.
- **AUD-SEC-128, chặn mọi giá trị `core.hooksPath`:** `/dev/null` tương đương `--no-verify` mà D-218 đã chấp nhận, `.husky` là thư mục hook của dự án và có ca đối chứng ghim. Bốn giá trị `""`, `/dev/null`, `.husky`, `.husky/_` giữ như trước.
- **AUD-HAR-596, tìm câu PowerShell bằng một regex trên chữ lệnh** (bản đầu): chặn oan `a && b`, ống vào `Select-Object`, `docker-compose`; lọt `&"Remove-Item"`, đường dẫn `\`; chậm bậc hai với nhiều dòng trống.
- **AUD-HAR-596, xét cả lệnh PowerShell bằng luật `pwsh`:** danh sách chỉ đọc của luật đó chặn cả `git status`.

## Hệ quả

- Luật mới là tập cha của luật cũ. So quyết định thô và quyết định mặc định của base với nhánh trên corpus và chữ lệnh trong test guard: không ca nào nới, trừ một chặn oan được gỡ có chủ đích. Ở `src/deep`, `find .. -name guard.py | xargs rm` nay cho qua vì `..` là `src`, không chứa hàng rào; luật cũ so `..` theo chữ. `find ../..` từ chỗ đó vẫn bị chặn.
- **AUD-HAR-488 không sửa ở đây.** Mục đó là chặn oan (`gh pr merge N --disable-auto -R o/r`), sửa nghĩa là nới guard.
- Chặn oan có chủ đích:
  - `git tag "$V"` bị chặn kể cả khi `$V` không phải phiên bản. Viết tên nguyên văn, hoặc có tiền tố chữ (`nightly-$D`).
  - `git -c "$k=…"` bị chặn, trừ mục `http.`. Viết khoá nguyên văn.
  - `gh api …/pulls --input tệp` bị chặn khi `merge_queue: fifo`. Dùng `gh pr create --draft`.
  - `gh api -X DELETE "$E"` với endpoint chỉ là một biến bị chặn như xoá repo. Viết phần đầu đường dẫn nguyên văn.
  - `gh api -X PUT "$E"` và `"repos/$R/pulls/$X"` bị chặn vì có thể là merge. Viết đuôi đường dẫn nguyên văn (`…/pulls/$N/update-branch`).
  - ở tool PowerShell, cmdlet ghi (`Set-Content`, `New-Item`, `Copy-Item`) là `BUDGET`. Dùng công cụ Write.
  - ở tool PowerShell, lệnh chỉ đọc có đối số `(…)` cũng là `BUDGET`: `gc (Join-Path src a.py)`, `git diff (git merge-base main HEAD)`, `git show (git rev-parse HEAD)`. Luật này rộng hơn Bash, vốn cho `$(…)` ở chỗ giá trị. Với git/gh thì dùng `$(…)`; với lệnh đọc tệp thì viết đường dẫn nguyên văn.
  - ở tool PowerShell, `rm build/$n.txt`, và lệnh xoá đứng sau `cd (…)`, là `BUDGET`. Viết đường dẫn nguyên văn.
  - ở tool PowerShell, `Test-Path .claude\settings.json` và `Get-ChildItem .claude\hooks` bị chặn như dạng `/`, vốn đã bị chặn từ trước. Dùng công cụ Read, Glob.
  - ở tool PowerShell, lệnh trong khối có `'…$GH_TOKEN…'` nháy đơn bị xét như biến thật. Tách lệnh đó ra khỏi khối.
  - `find . -name '*.*' | xargs cp -t scripts` và `ls packages | xargs -I{} cp -r templates/{} .` bị chặn: tên tệp tới từ stdin nên có thể là `.pyc` hay `.claude`. Chép bằng đường dẫn nguyên văn.
  - lệnh mà guard xét lâu hơn 6 giây bị chặn ở Grok, dù trước đây có thể qua (lệnh 16 KB ở hai thư mục mất 9 giây). Chia nhỏ lệnh.
- Giới hạn còn lại:
  - chép cả thư mục vào `scripts/` (`cp -r x/. scripts/`), và mô-đun mở rộng `.so` hay tệp `.py` lạ ở đó. Hai loại tệp sau hiện ở `git status`.
  - câu PowerShell gọi hàm hay alias tự đặt, và `Get-Content $f`, `Get-Content "$(…)"` khi giá trị không đọc được.
  - các dạng viết hiếm gom ở AUD-SEC-1044 (`time ('git') …`, `2>$null ri ~ -r`, `$GHE/api/v3/…/merge`, `GIT_CONFIG_GLOBAL=./evil make`).
