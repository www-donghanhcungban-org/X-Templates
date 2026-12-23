# ADR-0184: Guard phủ tool PowerShell và tool MCP chạy lệnh, ghi tệp cục bộ

- **Trạng thái:** Đã chấp nhận ngày 2026-12-23 theo D-947 của phiên chính (T-5823; R-40, R-41, R-42 của
  [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
- **Bổ sung:** [ADR-0018](0018-deny-dangerous-allow-rest.md) (chặn nguy hiểm, còn lại cho chạy) và
  [ADR-0178](0178-guard-accepted-debt-lot-line-ceiling.md) (cách đọc lệnh PowerShell). Không luật nào của guard bị nới.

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
   | `command`, `cmd`, `commands`, `command_line`, `shell_command` (chuỗi hoặc danh sách, ghép `args`) | Lệnh Bash; tên tool hoặc `shell` nói PowerShell thì lệnh PowerShell |
   | `script` và tên tool có từ chỉ shell | Lệnh Bash; `script` của tool trình duyệt là JavaScript nên không xét |
   | Đường dẫn kèm nội dung mới (`content`, `text`, `new_string`, `edits`, `patch`…) | Sửa tệp |
   | Tên có `move`, `rename`, `copy`, `delete`, `remove` kèm đường dẫn | `mv`, `cp`, `rm` |

4. Hook không trả `allow` cho tool MCP. Không đọc được tham số, hoặc một lời gọi đụng hơn 40 tệp hay lệnh, thì chặn (`strict` thì
   hỏi). Thiếu `python3` thì theo đúng hành vi hiện có của hook Bash.
5. **`claude_min_version` có một nhà:** `xt.yaml` của khung, nơi đã ghi con số và lý do. `install.py` đọc ở đó để điền cho dự án
   khi khoá vắng hoặc rỗng. Giá trị dự án đã đặt giữ nguyên; thấp hơn mức hook cần thì chỉ báo.
6. `doctor` cảnh báo nhóm `hook-cover` khi hook guard không phủ PowerShell hay MCP, hoặc `claude_min_version` thiếu, sai dạng.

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
- Trên Windows không có Git Bash, hook của khung không chạy được, nên với `onFailure: block` mọi lệnh PowerShell bị chặn, như Edit
  và Write hiện nay. Dự án dùng khung trên Windows cần Git Bash.
- Bản mẫu cho host khác không đổi.

**Giới hạn:** đây là nhận dạng theo hình dạng, không phải ranh giới cách ly. Vẫn lọt: tool đặt khoá lạ (`payload`, `q`), gửi phím vào
phiên shell đang mở (`input`), chạy mã không phải shell (`code`, `function`), sửa mã theo ký hiệu (`body`). Lớp đỡ là sandbox hệ điều
hành (`LOOP-HARNESS-022`).

**Kiểm:** `python3 -m unittest tests.test_hook_matchers`. Một test so bộ lọc của shell với các khoá mà `mcp_local.py` hiểu.

**Đường lùi:** bỏ mục `mcp__.*` khỏi settings và trả matcher về `Bash`; hai tệp hook mới không còn ai gọi.
