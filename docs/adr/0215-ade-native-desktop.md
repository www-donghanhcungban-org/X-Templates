# ADR-0215: ADE native local-first trên Avalonia, giữ core X-Templates

- **Trạng thái:** Đề xuất đưa vào PR nháp ngày 02/01/2027. Chủ dự án đã chọn hướng native Avalonia/.NET 10 LTS. Chưa có mã triển khai hay quyết định chi tiền.
- Phạm vi: [SPEC-ADE](../specs/SPEC-ade-living-blueprint.md), [PLAN](../autopilot/PLAN-ade-living-blueprint-2027-01-02.md).
- Mốc khảo sát: `c8a116558eeb6f8b9968a7b045bff8e108af156e`.

## Bối cảnh
Living Blueprint cần map trực quan, log/event theo thời gian thực, Decision Desk, Replay, preview và giao tiếp trực tiếp với các agent chính thức. X-Templates có CLI, dashboard chủ yếu đọc, harness cho nhiều host (Codex còn thử nghiệm), worktree scope và vòng đời. Không cần thay bộ máy nghiệp vụ.

## Phương án
1. Tauri + React/TypeScript: demo nhanh, hệ sinh thái graph phong phú; UI nằm trong WebView.
2. WPF hoặc WinUI 3: desktop Windows, WPF vector/XAML, WinUI hiện đại; giới hạn Windows.
3. Avalonia/C#/.NET 10 LTS: desktop tự render qua Skia, có custom control, Windows/macOS/Linux; cần đo hiệu năng/AT và tích hợp editor/terminal.
4. Rust + Slint: desktop không WebView, footprint đáng khảo sát; thêm rủi ro tooling/UX phức tạp.

## Quyết định đề xuất
Chọn 3 do owner ưu tiên native, có khả năng mở rộng sang Mac/Linux; không cam kết NativeAOT hay tốc độ chưa đo. Avalonia XAML/MVVM, DrawingContext và virtualized list, C# host cho IPC/stdio, lifecycle, native services và typed commands. Python ≥3.13 tiếp tục là core/điều phối nghiệp vụ. SQLite ledger riêng cho claim/event (single-writer, generation, reconciliation) không thay PLAN/DECISIONS/evidence. Dự kiến companion first-party phân phối riêng để tránh đưa UI vào bản cài mọi repo; vị trí repo/gói chờ ADR phê duyệt triển khai. Windows + WSL trước, Linux/macOS sau pilot.

Giữ dashboard hiện tại chạy độc lập, bridge không tự nới quyền hoặc chạy shell từ UI. Đăng ký worktree theo xt. Agent adapters official CLI/app-server; Claude Code binary nguyên bản với đăng nhập chính thức của từng người; Codex theo native login/app-server được hỗ trợ; không thu token, chia sẻ tài khoản, né quota hay tự API trả phí. Capability chưa xác minh thì tắt hoặc chuyển người dùng sang thao tác native. Các quyền chính sách vẫn nằm trong xt/host, không cấp bằng prompt hay nội dung repo.

Chủ dự án chọn nhóm theme 05–08 Cryo, Lunar, Void, Titan cho Orbital Studio. Dùng một bộ native view với ResourceDictionary và semantic token versioned; không fork layout, không tự tải code hoặc đổi preview sản phẩm. [SPEC-ADE-THEMES](../specs/SPEC-ade-themes.md) quy định theme picker, pin theo revision, nền tĩnh và kiểm chứng.

## Rủi ro và kiểm chứng
Prototype map 100/1.000 node, event burst, log virtualization, DPI/IME Việt, keyboard/AT, cold/warm resource. Đo Windows thực, pipeline package và rollback; nếu không đạt, so sánh WPF/WinUI cho Windows-only hoặc Tauri và ghi quyết định mới. Không viết lại Python bằng Rust. Giao tiếp JSON-lines/versioned; native app không cấp command tổng quát cho preview. Không dùng kết quả fixture thay acceptance.

Nguồn chính thức đã đọc ngày 02/01/2027:
- [Avalonia kiến trúc đa nền tảng](https://docs.avaloniaui.net/docs/fundamentals/cross-platform-architecture), [custom rendering](https://docs.avaloniaui.net/docs/graphics-animation/custom-rendering), [accessibility](https://docs.avaloniaui.net/docs/app-development/accessibility).
- [WinUI 3](https://learn.microsoft.com/windows/apps/winui/winui3/), [.NET support](https://dotnet.microsoft.com/en-us/platform/support/policy/dotnet-core).
- [WSL filesystem/interoperability](https://learn.microsoft.com/windows/wsl/filesystems).
- [Claude Code legal/compliance](https://code.claude.com/docs/en/legal-and-compliance), [CLI programmatic](https://code.claude.com/docs/en/headless).
- [Codex platform](https://developers.openai.com/blog/codex-as-a-platform), [Codex plan](https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan), [Sign in with ChatGPT](https://developers.openai.com/siwc).

## Đường lùi
Tắt launcher, giữ ledger và artifact; quay lại CLI/harness hiện có; không tự xoá dữ liệu/worktree, không đổi Gate. Nếu thay stack, ADR mới giữ lịch sử và contract. Không mở scope mới trái [D-1047](../autopilot/PLAN-harden-focus-2027-01-01.md).
