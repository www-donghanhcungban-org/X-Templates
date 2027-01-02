# SPEC-ADE — Living Blueprint

**Trạng thái:** Draft · 02/01/2027. Chủ dự án đã chọn concept Living Blueprint, hướng native Avalonia/.NET 10 LTS và phát triển Product Atelier thành Orbital Studio phong cách viễn tưởng; chọn theme 05–08. Đồng ý đưa kế hoạch vào PR nháp. Đây chưa là quyết định cho phép triển khai mọi pha, chi tiền hoặc phát hành.

- Kiến trúc: [ADR-0215](../adr/0215-ade-native-desktop.md).
- Lộ trình: [PLAN ADE](../autopilot/PLAN-ade-living-blueprint-2027-01-02.md).
- Theme và Studio: [SPEC-ADE-THEMES](SPEC-ade-themes.md), bốn theme Cryo/Lunar/Void/Titan. Bản đồ Living Blueprint vẫn là chế độ riêng; Studio là màn duyệt thiết kế với preview nhiều thiết bị, pin revision và reel A–G, không đổi theme sản phẩm.
- Mốc khảo sát: main `c8a116558eeb6f8b9968a7b045bff8e108af156e`, ngày 02/01/2027. Đã đọc README, `scripts/xt_app`, `xt_session.py`, `xt_parallel.py`, [harness](../../framework/templates/harness/README.md), [ADR-0209](../adr/0209-issue-intake.md). Chưa chạy ADE thật.

## 1. Mục tiêu và giới hạn

Một người nêu mục tiêu, điều phối Claude Code và Codex bằng một giao diện desktop, nhận bản dev đã thử kèm diff, bằng chứng, điều chưa kiểm và những quyết định cần người. ADE không thay core X-Templates, không là gateway AI, không phát triển IDE hoàn chỉnh trước MVP. Không tự tạo remote, push, merge, deploy production; chỉ thao tác trong phạm vi được duyệt. Local-first là vị trí UI/điều phối, không đồng nghĩa mọi model inference ngoại tuyến.

## 2. Trải nghiệm Living Blueprint

- Bản đồ IDEA → BLUEPRINT → BUILD → REVIEW/GATE → RELEASE/OPERATE; nhánh công việc mở được task, phân công, phụ thuộc, artifact, bằng chứng. Dùng trạng thái thật, không bịa phần trăm.
- Command Dock giao tiếp tiếng Việt/Anh, chọn provider/role, dừng hoặc đổi hướng; ngay trong ADE cho hành động được host hỗ trợ.
- Decision Desk tách quyết định sản phẩm, quyền host, tiền/dữ liệu/production; mỗi nút duyệt gắn hành động, project, ứng viên, phạm vi và hạn. Từ chối hoặc ứng viên đổi thì không dùng lại quyền.
- Agent Session, Evidence Inspector, Code/Diff, Tests, Preview, Project Hub. Viewer native trước; IDE ngoài qua lựa chọn của người dùng.
- Replay tái dựng projection theo seq, mở receipt lịch sử; không chạy lại lệnh, không đổi Git. Rollback là luồng riêng.
- UI: Orbital Studio kiểu viễn tưởng, bốn theme native đã chọn theo SPEC-ADE-THEMES. Nền tĩnh, ít animation, reduced motion, keyboard và screen reader, bảng/list tương đương map, DPI và IME tiếng Việt; theme ADE không đổi giao diện sản phẩm.

## 3. Hợp đồng

Core xt là nguồn sự thật về PLAN, gate, worktree, stage, quyết định và bằng chứng. ADE thêm state điều phối/hiển thị, không sửa sổ bằng tay.

- Preflight xác minh distro, gốc repo, HEAD, trạng thái, bản xt, hook/permission và executable thực. Không xác minh được thì chỉ đọc hoặc dừng. Repo chưa tin cậy không tự load hooks/MCP.
- Một coordinator cấp claim bền theo repo + slice/task + generation + base + scope. Chỉ lên wave khi xt xác nhận độc lập file; worktree song song đăng ký bằng xt. Coordinator là bên ghi sổ. Giữ trần nhánh và hạn task.
- Adapter chính thức có capability: start, events, interrupt, resume, inspect, permission handoff; thiếu capability thì tắt chức năng. Đăng nhập tại luồng gốc; không thu token, không dùng chung tài khoản hoặc lách giới hạn. Hết quota dừng; API trả phí là lựa chọn riêng có cap được duyệt, không fallback ngầm.
- Event tối thiểu: id, seq, project/run/task/claim/generation, provider/session, worktree, subject SHA, kind, UTC time, artifact reference/provenance. Tách message của agent khỏi receipt của core. Event trùng, muộn, không biết hoặc mất ACK phải đối soát, không dispatch lại mù.
- Trạng thái task: Draft, Ready, Claimed, Running, Code ready, Verifying, Verified, Accepted; nhánh Blocked, Awaiting approval, Paused, Failed, Unknown, Cancelled. Agent exit 0 không đồng nghĩa Verified. Receipt chính xác subject SHA/tree, exit code, nguồn, thời gian; stale/missing/unknown không xanh.
- Log/artefact mặc định tối thiểu, có lựa chọn export/xóa, không chứa credential, không gửi telemetry ngầm. Preview browser/surface cách ly không gọi IPC đặc quyền. Không mở mạng ngoài loopback tự động.
- Mất broker/ledger: dừng phát việc, phục hồi/reconcile; không dọn worktree vắng đường dẫn, không reset dirty tree. Đường lùi về CLI với PLAN/DECISIONS giữ nguyên.

## 4. Nghiệm thu đề xuất (chưa đo)

| ID | Ca | Điều kiện |
|---|---|---|
| ADE-AC01 | Chọn repo | Root/HEAD/distro thực khớp, nếu lệch dừng |
| ADE-AC02 | Map từ PLAN | Đúng task/dep/verdict; defer chặn phụ thuộc |
| ADE-AC03 | Hai CLI | Login/permission chính thức; receipt benign đúng host |
| ADE-AC04 | Quota, mất mạng, auth | Giữ phiên, không tự gọi API trả phí, không retry vô hạn |
| ADE-AC05 | Hai worktree độc lập | Đăng ký xt, phạm vi diff thật, một chủ sổ |
| ADE-AC06 | Báo muộn | Generation cũ không tạo evidence xanh |
| ADE-AC07 | Runner nhận, mất ACK, restart | Một start trong fixture, giữ claim/reservation và đối soát |
| ADE-AC08 | Gate đỏ/stale/missing | Không Verify/GO, hiện nguồn và lý do |
| ADE-AC09 | Approval từ chối/hết hạn/đổi SHA | Không thực thi, xin mới đúng scope |
| ADE-AC10 | Replay lịch sử | Không chạy lệnh/call AI, phân biệt lịch sử/current |
| ADE-AC11 | Crash/restart | Reconcile, giữ diff và trạng thái unknown nếu cần |
| ADE-AC12 | Preview | Đúng artifact, không quyền IPC đặc quyền |
| ADE-AC13 | Dữ liệu/log tổng hợp | Không credential, export/delete, không gửi ngầm |
| ADE-AC14 | Upgrade/rollback | Giữ dữ liệu, compatibility, không đổi repo ngoài scope |
| ADE-AC15 | Windows thật | Cài/nâng/lùi/gỡ/cài lại, DPI/IME/AT |
| ADE-AC16 | Ý tưởng đến bản dev | Owner dùng ADE xem patch, test, preview, quyết định |

Mục tiêu P0 đo baseline, P1 thử map 100/1.000 node, log stream, cold/warm RAM/CPU, p95 UI, không tuyên bố native nhanh hơn trước đo. Pilot dùng 3–5 task bản sao, cùng scope/expected result khi đối chiếu CLI. Giữ nguyên Gate, không chạy kiểm thử tấn công bị hạn chế; nếu Gate chọn nhóm đó thì ghi blocker, không bỏ kiểm hoặc thay verdict. CI/tag không thay biên nhận host thật. Không có phí/provider/live test từ PR tài liệu này.
