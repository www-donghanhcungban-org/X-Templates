# ADR-0194: Tool PowerShell tắt theo mặc định

- **Trạng thái:** Đã chấp nhận ngày 2026-12-25 (AUD-SEC-1049, hạn 2027-01-21).
- **Bổ sung:** [ADR-0184](0184-guard-covers-powershell-and-mcp.md). Hook guard cho PowerShell giữ nguyên làm lớp sau.

## Bối cảnh

Windows gốc không có sandbox, nên guard là lớp duy nhất ở đó, mà danh sách lệnh nguy hiểm của PowerShell không có điểm
dừng. Bản vá theo mẫu (nhánh `fix/guard-350-orange`) bị rà đối kháng trả lại: vừa còn lọt, vừa chặn oan (D-967). Khung đã
đòi Git Bash trên Windows để hook chạy, nên tắt tool PowerShell không làm mất shell.

Tài liệu Claude Code ([Tools reference](https://code.claude.com/docs/en/tools-reference), mục PowerShell tool, đọc
2026-12-25): `CLAUDE_CODE_USE_POWERSHELL_TOOL=0` tắt tool trên Windows có Git Bash; Linux, macOS, WSL phải chủ động bật;
luật `Bash(...)` trong `deny` cũng tắt nó, còn biến đặt `1` hoặc một luật `PowerShell(...)` bật lại. Tài liệu **không** nói
`0` hay luật `PowerShell(...)` thắng khi có cả hai.

## Các phương án

1. Tắt tool ở settings, `doctor` báo khi bị bật lại.
2. Tiếp tục thêm mẫu vào guard: đã thử, không hội tụ.
3. Để nguyên, dựa vào hiệu ứng phụ của luật `Bash(...)`: một luật `PowerShell(...)` là mất mà không ai báo.

## Quyết định

Chọn phương án 1.

- `.claude/settings.json` đặt `env.CLAUDE_CODE_USE_POWERSHELL_TOOL` là `"0"`.
- `install.py` thêm biến đó vào settings dự án còn thiếu; giá trị dự án đã đặt thì giữ và báo.
- `doctor` và `install.py` báo khi biến được bật hoặc có luật `PowerShell(...)` ở `settings.json`,
  `settings.local.json`: `doctor` trên Windows gốc là lỗi (chuyển sang WSL2), nơi khác là cảnh báo (cần sandbox).

## Hệ quả

- Dự án đích đang dùng PowerShell mà chưa đặt biến sẽ bị tắt tool khi cài lại. Bật lại: đặt biến là `"1"`.
- Không phủ: Windows không có Git Bash (tool tự bật, tài liệu không nói `0` tắt được), tool MCP chạy PowerShell, `"shell": "powershell"` của hook, settings người dùng và biến môi trường ngoài dự án.
- Chưa kiểm trên Windows thật.
- Đường lùi: bỏ biến khỏi settings; gỡ `_merge_env` và phần báo ở `xt_hook_cover.py`.
