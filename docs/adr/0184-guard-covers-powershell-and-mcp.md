# ADR-0184: Guard phủ tool PowerShell và tool MCP chạy lệnh, ghi tệp cục bộ

- **Trạng thái:** Đã chấp nhận ngày 2026-12-23 theo D-949 của phiên chính (T-5823; R-40, R-41, R-42 của
  [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
- **Bổ sung:** [ADR-0018](0018-deny-dangerous-allow-rest.md) (chặn nguy hiểm, còn lại cho chạy) và
  [ADR-0178](0178-guard-accepted-debt-lot-line-ceiling.md) (cách đọc lệnh PowerShell). Chỉ nới hai chỗ chặn oan, nêu ở quyết định 7 và 8.

## Bối cảnh

Guard đã có luật cho PowerShell, nhưng hook `PreToolUse` chỉ khớp `Bash`. Trên Windows, khi tool PowerShell bật thì Claude
dùng nó làm shell chính, nên lệnh chạy không qua guard lẫn cổng commit. Tool MCP cũng vậy: hook cũ chỉ khớp các tool ghi PR và
commit lên GitHub, còn `execute_command` hay `write_file` của một server cục bộ thì không.

Dữ kiện từ tài liệu Claude Code, đọc ngày 2026-12-23:

- Tên tool là `PowerShell`, lệnh ở `tool_input.command` như Bash; tài liệu khuyên matcher `Bash|PowerShell`
  (<https://code.claude.com/docs/en/hooks>, mục PowerShell).
- Matcher chỉ gồm chữ, số, `_`, `-`, khoảng trắng, `,`, `|` thì so đúng tên; có ký tự khác thì là regex không neo. Mọi tool MCP:
  `mcp__.*` (cùng trang, mục Matcher patterns và Match MCP tools).
- Trên Windows có Git Bash, một luật `deny` dạng `Bash(...)` tắt tool PowerShell của phiên. Thêm một luật `PowerShell(...)`
  hoặc đặt `CLAUDE_CODE_USE_POWERSHELL_TOOL=1` thì tool bật lại
  (<https://code.claude.com/docs/en/tools-reference>, mục Bash deny rules also turn off the PowerShell tool; cú pháp luật ở
  <https://code.claude.com/docs/en/permissions>).

Điểm cuối giải thích vì sao lỗ này ít lộ: `deny` của khung có luật `Bash(...)` nên máy Windows có Git Bash thường đang tắt
PowerShell. Dự án chỉ cần thêm một luật `PowerShell(...)` là tool chạy lại.

## Quyết định

1. **PowerShell đi cùng đường với Bash** ở `PreToolUse`, `PermissionRequest`, `PostToolUseFailure`. Cổng commit chạy cho
   `git commit` gõ trong PowerShell. Sổ từ chối, tín hiệu tiến triển và thống kê đọc lệnh PowerShell như lệnh Bash.
2. **Matcher có trước luật quyền.** Không thêm luật `PowerShell(...)` vào settings của khung ở ADR này; ai thêm thì matcher
   phải có trước hoặc trong cùng commit, vì luật đó bật lại tool.
3. **Tool MCP: khớp rộng, lọc rẻ, không có luật riêng.** Hook `pre-mcp-local-guard.sh` khớp `mcp__.*`. Biểu thức lọc trong shell
   cho tool chỉ đọc thoát trước khi khởi động Python. Phần còn lại do `mcp_local.py` đọc thành payload tương đương rồi đưa qua
   chính `pre-bash-guard.sh` (gồm cổng commit) hoặc `pre-edit-guard.sh`:

   | Hình dạng tham số | Xét như |
   |---|---|
   | `command`, `cmd`, `commands`, `command_line`, `shell_command` (chuỗi hoặc danh sách, ghép `args`) | Lệnh Bash; lệnh PowerShell khi tên server, tên tool hoặc `shell` chứa `powershell` hay `pwsh`, không kể hoa thường và dấu nối. Không khai shell mà lệnh có dấu hiệu PowerShell hoặc cmd thì xét cả hai cách |
   | `script` và tên tool có từ chỉ shell | Lệnh Bash; `script` của tool trình duyệt là JavaScript nên không xét |
   | `directory`, `dir`, `folder`, `path` đi cùng lệnh mà không có `cwd` | Thư mục chạy lệnh |
   | Đường dẫn kèm nội dung mới (`content`, `text`, `new_string`, `repl`, `edits`, `patch`…) | Sửa tệp. `content` là cả tệp khi tên hay `mode` nói ghi đè; là một phần khi tên có `append`, `insert`, `replace`, `lines` hoặc có khoá `line`, `append`, `offset`…; tên hoặc khoá có chữ khung không nhận ra (`write_to_end`, `flag`, `options`) thì xét cả hai |
   | `patch`, `diff` | Mọi đường dẫn ở dòng nêu tệp (`---`, `+++`, `***`, `diff --git`, `rename`, `copy`, `Index:`) vừa bị sửa vừa có thể bị xoá, không đọc xem bản vá tạo, sửa hay xoá. Đường trong nháy giải mã kiểu C như git; giải mã không được thì chặn |
   | Tên, hoặc `mode`, `action`, `operation`, `command`, có `move`, `rename`, `copy`, `delete`, `remove` kèm đường dẫn | `mv`, `cp`, `rm` |

4. Hook không trả `allow` cho tool MCP. Không đọc được tham số, hoặc lời gọi vượt trần, thì chặn, kể cả ở `strict`. Trần: 40
   tệp hay lệnh khác nhau, đếm sau khi chuẩn hoá đường dẫn; 100 payload phải xét (một tệp có thể có vài cách hiểu); 500.000 ký
   tự tham số, mỗi giá trị tính thêm 16; tổng chữ sinh ra gấp 16 lần số đó. Vượt là dừng ngay lúc đang đọc, nên chi phí tuyến
   tính theo cỡ lời gọi. Tool mở đầu bằng `review`, `analyze`, `summarize`, `check`…, hay có chữ `review` trong tên, nhận diff
   để đọc nên tệp nêu trong diff không bị xét như ghi, trừ khi tên hay `mode` còn có động từ ghi, xoá, chạy; `path` kèm nội dung và lệnh
   đi kèm luôn được xét. Lời gọi có nhiều mục thì mục bị cấm và cổng commit thắng mục chỉ cần hỏi. Thiếu `_lib.sh` cũng chặn. Thiếu `python3` thì theo đúng hành vi hiện có của hook Bash.
5. **`claude_min_version` có một nhà:** `xt.yaml` của khung, nơi đã ghi con số và lý do. `install.py` đọc ở đó để điền cho dự án
   khi khoá vắng hoặc rỗng. Giá trị dự án đã đặt giữ nguyên; thấp hơn mức hook cần thì chỉ báo.
   `install.py` ghi con số vào `.xtemplates/manifest.json` để `doctor` ở dự án so được.
6. `doctor` cảnh báo nhóm `hook-cover` khi hook guard không phủ PowerShell hay MCP, hoặc `claude_min_version` thiếu, sai dạng,
   thấp hơn mức cần. Mỗi cảnh báo nêu cách sửa làm được: chạy lại `install.py`, hoặc sửa tay khi `install.py` giữ giá trị của dự
   án. Dự án gộp hook riêng vào mục `Bash` thì `install.py` thêm một mục `PowerShell` bên cạnh, không sửa mục đó.
7. **Rút gọn lệnh PowerShell trước khi xét** (`pwsh_plain.py`). Khi hook thật sự chạy cho PowerShell, guard chặn mọi câu bắt đầu
   bằng `$`, kể cả `$env:PATH`. Nay biểu thức chỉ đọc (biến, thuộc tính, so sánh) thành `echo 1`, phép gán đơn giản thành lệnh ở vế
   phải hoặc `echo 1`, trước khi guard đọc. Đây là danh sách được phép: câu không khớp nguyên dạng đã khai thì để nguyên văn.
   Phép gán chỉ được bỏ khi mọi chỗ dùng biến là in ra hoặc so sánh; biến dùng làm lệnh, đường dẫn hay đưa qua ống tới lệnh
   khác thì vẫn chặn (`$c='rm'; & $c`, `$p='.env'; gc $p`). Câu có biến môi trường, ở bất kỳ độ sâu nào, chỉ được viết lại khi cả câu là
   `$env:X`, `$env:X -split <hằng>` hoặc `$env:X = <hằng>` và tên nằm trong danh sách khai sẵn (`PATH`, `TEMP`, `NODE_ENV`, `CI`…);
   `$env:GITHUB_TOKEN | Out-Host` hay `$env:NODE_OPTIONS='…'` để nguyên nên vẫn chặn. Một test so quyết định có và không có tệp này
   trên hơn 900 câu nguy hiểm: chỉ các câu nêu trong test được thoáng hơn. Tệp này vắng hoặc lỗi thì guard đọc nguyên văn,
   tức chặt hơn.
8. **`delete_file` không nêu `owner`, `repo`, `workspace`, `branch`, `project_id`, `message` hay `sha`, ở server không mang tên git, là xoá tệp trên đĩa**: xét như
   `rm`. Trước đây bị chặn với lý do push nhánh chính. `create_or_update_file`, `push_files`, `delete_file` chỉ được coi là ghi
   ở máy chủ git, và để `pre-mcp-guard.sh` xét, khi tên server có `git` hoặc lời gọi có đủ `owner` và `repo`.

## Phương án đã loại

- **Matcher MCP liệt kê theo tên** (`execute_command|write_file|…`): không tốn gì cho tool khác, nhưng server đặt tên tuỳ ý nên
  sót nhiều hơn hẳn.
- **Mở matcher của `pre-mcp-guard.sh` thành `mcp__.*`:** mỗi tool chỉ đọc phải nạp guard, đo 598 ms mỗi lần gọi.
- **Viết luật MCP trong `guard.py`:** tệp ở đúng trần dòng, và luật thứ hai sẽ lệch dần với luật Bash. Đi qua hook Bash còn được
  luôn cổng commit.
- **Chép số phiên bản vào mẫu `xt.yaml`:** hai nơi ghi cùng con số thì sẽ lệch.

## Hệ quả

- Đo trên máy dev (WSL2, trung vị 21 lần): tool MCP chỉ đọc 5 ms; tool xoá không có đường dẫn 40 ms; tool chạy lệnh 641 ms và tool
  ghi tệp 658 ms, ngang một lệnh Bash (675 ms). Trên Git Bash của Windows tool chỉ đọc tốn 124 ms, gần hết là chi phí tạo
  tiến trình (riêng `bash -c :` đã 69 ms).
- Tool MCP từ xa có tham số `command` (SSH, container) cũng bị xét như lệnh cục bộ: có thể chặn oan theo hướng chặt.
- Trên Windows không có Git Bash, hook của khung không chạy được, nên với `onFailure: block` mọi lệnh PowerShell và mọi
  tool MCP, kể cả tool chỉ đọc, bị chặn, như Edit và Write hiện nay. Dự án dùng khung trên Windows cần Git Bash.
- Danh sách 105 lệnh PowerShell thường ngày: chặn oan từ 22 xuống 11. Còn chặn vì guard chưa có luật đọc đích của chúng:
  `New-Item`, `Copy-Item`, `Move-Item`, `Set-Content`, `Out-File`, `Compress-Archive`, `Start-Process`, `Stop-Process`,
  `Invoke-WebRequest`, `Invoke-RestMethod`. Cũng còn chặn: in hay gán biến môi trường ngoài danh sách khai sẵn; lọc bằng `Where-Object { … }` rồi đưa tới lệnh đọc tệp; gán từ chuỗi có biến, từ
  `(…)`, `@(…)`, `$(…)`; gán thuộc tính; `$x += …`; lệnh có chú thích hoặc backtick đi cùng câu bắt đầu bằng `$`. Cách làm: dùng tool
  Write, Edit, hoặc Bash.
- `git commit` qua MCP không khai shell mà có dấu hiệu PowerShell thì cổng commit chạy hai lần.
- Bản mẫu cho host khác không đổi. Đính chính 2026-12-24 (HOOK-4, trước khi phát hành): quyết định 8 làm `delete_file` được
  cho qua ở các host đó, vì ở đó không có hook nào gọi `mcp_local.py`. `xt_adapter.py` nay tự đọc lời gọi MCP bằng
  `mcp_local.py` của dự án rồi xét từng payload như Bash và Edit; không đọc được thì chặn. Luật cho chính tên tool MCP
  trả lời trước, và cả hai phần dùng chung hạn giờ của host, vì host khác có thể cho chạy khi hook trả lời muộn.
- Đo 2026-12-24 trên máy dev: lời gọi sát trần 500.000 ký tự thì `mcp_local.py` đọc xong trong 1,2 giây ở dạng xấu nhất trong 54
  dạng dựng để phình to. Qua adapter grok (hạn 10 giây): `merge_pull_request` kèm bản vá 8.000 dòng nêu tệp bị chặn sau 1,1 đến 2,3
  giây tuỳ tải máy, bản vá 1.500 tệp 3 MB sau 1,1 đến 2,2 giây, bản vá 40 tệp 89 KB được cho qua sau 1,5 đến 2,2 giây. Hook của Claude Code xét bản vá 40 tệp mất 28
  đến 45 giây khi guard chưa ghim bytecode, vì mỗi payload nạp guard một lần.
- Bản vá sửa tệp mà guard cấm xoá (`.claude/settings.json`…) bị chặn dù chỉ sửa. Dùng tool Edit cho các tệp đó. Ở `strict`, bản vá sửa một
  tệp test đã có cũng bị hỏi như xoá test.
- Bản vá bỏ hơn 40 dòng khác nhau bắt đầu bằng `-- ` (chú thích SQL, Lua) trông như dòng `--- <tệp>` nên có thể chạm trần: chia nhỏ. Một
  dòng như `-- .env …` cũng bị đọc là tên tệp và bị chặn: dùng tool Edit. Tool xem xét
  có `commit`, `run` hay `create` trong tên (`review_commit`) vẫn bị xét như ghi, nên bị chặn khi diff nêu tệp hàng rào hay hơn 40 tệp.

**Giới hạn:** đây là nhận dạng theo hình dạng, không phải ranh giới cách ly. Vẫn lọt: tool đặt khoá lạ (`payload`, `q`), gửi phím vào
phiên shell đang mở (`input`), chạy mã không phải shell (`code`, `function`), sửa mã theo ký hiệu (`body`), và lệnh PowerShell không có dấu
hiệu nào khi server lấy PowerShell làm shell mặc định mà không nêu. Tool ghi một phần tệp có tên hay khoá lạ được xét
theo cả hai cách (cả tệp và một phần), nhưng không biết vị trí ghi. Bản vá còn lọt khi nằm ở khoá `input`, `patchText`, là danh
sách, bị mã hoá, dùng định dạng nêu tệp bằng dòng khác các dòng ở quyết định 3 (`ed`, khối `<<<<<<< SEARCH`), được áp bằng `-p2` trở
lên, hoặc gửi cho tool mà tên mở đầu bằng từ chỉ đọc nhưng thật ra ghi. Lớp đỡ là sandbox hệ điều
hành (`LOOP-HARNESS-022`).

**Kiểm:** `python3 -m unittest tests.test_hook_matchers`. Một test so bộ lọc của shell với các khoá mà `mcp_local.py` hiểu.
Ca của `pwsh_plain.py` gồm cả câu nguy hiểm giấu sau biến và khối lệnh.

**Đường lùi:** bỏ mục `mcp__.*` khỏi settings và trả matcher về `Bash`; các tệp hook mới không còn ai gọi. Xoá `pwsh_plain.py` thì guard trở lại chặn mọi câu bắt đầu bằng `$`.
