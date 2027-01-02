# PLAN đề xuất — X-Templates ADE Living Blueprint

**02/01/2027 · Draft.** Chủ dự án đã chọn concept Living Blueprint và stack native Avalonia + C#/.NET 10 LTS, Python core; chọn Orbital Studio phong cách viễn tưởng và theme 05–08 Cryo/Lunar/Void/Titan. Đồng ý đưa tài liệu vào PR nháp. Đây không phải duyệt mở toàn bộ task, ngân sách, merge/deploy hay release.

- [SPEC](../specs/SPEC-ade-living-blueprint.md) · [ADR-0215](../adr/0215-ade-native-desktop.md) · [SPEC-ADE-THEMES](../specs/SPEC-ade-themes.md).
- Giữ [D-1047](PLAN-harden-focus-2027-01-01.md), hai lane, trần ba nhánh, hạn task cũ và các Gate. Không thêm feature trước khi điều kiện kế hoạch khung cho phép. X-shop local đã có receipt nâng/lùi, không đồng nghĩa hook tự chạy hoặc destination CI đạt. Xboss và các nghĩa vụ đến hạn không bị lấn chỗ.
- Mã ADE-nnn là nhãn đề xuất phạm vi, chưa phải T-nnn đã đăng ký để máy dispatch. Trước khi mở mỗi phase, cấp T-ID chưa dùng bằng quy trình hiện hành, ghi `files:`, dependency, Gate thật, đồng bộ OPEN-TASKS/PROGRESS và quyết định. Không tự cấp grant từ PLAN này.

## Thứ tự phát triển

| Pha | Ngày công dự kiến | Lát đề xuất | Điều kiện ra |
|---|---:|---|---|
| P0 — feasibility | 3–5 | ADE-001 SPEC/ADR/host/permissions; 002 capability official CLIs; 003 baseline UI 100/1.000 node và schema | Owner duyệt; bằng chứng actual benign hoặc unknown; không mở write khi thiếu |
| P1 — prototype read-only | 7–10 | ADE-010 design system/Orbital Studio, map và 4 theme; 011 xt read-only APIs; 012 Evidence/diff/AT, fixture preview/pin | Map khớp CLI, 0 write/provider request; theme picker, demo owner duyệt |
| P2 — native + Claude | 8–12 | ADE-020 Avalonia .NET host, WSL bridge; 021 official CLI session; 022 event ledger/reconnect | Actual benign authorized toy run, đúng root, cancel/resume rõ |
| P3 — Codex + adapter chung | 7–10 | ADE-030 exec/app-server; 031 runner contract/permission/quota; 032 role router | Hai clone độc lập, receipt host thật; không parity giả |
| P4 — orchestrate | 12–16 | ADE-040 claim/worktree/scope; 041 restart/reconcile/fencing; 042 reviewer/actual Gate receipt | Hai lát độc lập, deferred dep chặn, stale evidence không xanh, không duplicate |
| P5 — idea→dev | 12–16 | ADE-050 Factory intake; 051 design review/preview (pin revision, reel A–G, so A/B); 052 Decision Desk/Replay/export | Toy app chạy qua plan/code/review/test, nhận đúng artefact, owner duyệt |
| P6 — pilot | 10–14 | ADE-060 vài task bản sao/CLI control; 061 resource/AT/recovery; 062 runbook | So correct patch + test + thời gian + rework; không nói production |
| P7 — desktop release | 12–16 | ADE-070 installer lifecycle/SBOM; 071 Portfolio/lanes; 072 release/support/update | Windows thật install→upgrade→rollback→uninstall/reinstall, exact artifact+CI, owner GO |

Tổng 71–99 ngày công, dự kiến 10–14 tuần lịch với đội nhỏ, không phải cam kết thời hạn. Pha P0/P1 ưu tiên; mã nghiệp vụ và quyền viết chỉ mở sau chốt feasibility, demo và capability. Không thêm remote/multi-user/cloud gateway/editor đầy đủ trước v1; từng kho giữ chính sách của chính nó.

## Test, số đo và stop
- Đối chiếu [SPEC §4](../specs/SPEC-ade-living-blueprint.md). Các phép thử fixture/mock, unit reducer/event/adapter, integration IPC/DB, UI E2E, installer host. Chỉ chạy phép kiểm được phép. Không nới Gate, không chạy kiểm thử tấn công bị hạn chế, không bỏ job/test để làm xanh. Thiếu quyền/Gate đồng nghĩa blocker và NO-GO.
- Mục tiêu đề xuất 100% accepted task có receipt đúng candidate, 0 action ngoài grant, 0 duplicate dispatch trong fixture, 0 credential mẫu trong log. Startup cache ≤3 s, UI p95 ≤100 ms trên tải fixture đã định; benchmark trước khi khẳng định. Đo actual Windows/WSL, runtime, CPU/RAM, số node/event, p50/p95, DPI/IME/AT; không lấy số mô phỏng làm hiệu năng thật.
- Pilot 3–5 task dùng cùng SHA/scope/expected result và CLI baseline; đo time-to-tested-patch, rework, người duyệt, chi phí phát sinh thực, lỗi sau merge (nếu được phép). Không quy subscription token thành hóa đơn hoặc cho rằng số agent nhiều hơn tốt hơn.
- P0–P1 dùng dữ liệu giả/chỉ đọc; gọi model có quyền, trần runtime/turn/concurrency, dừng khi quota/unknown. API trả phí chỉ theo duyệt riêng; không dùng trần CE-07. Không lấy bí mật hoặc dữ liệu learner.
- Khi mất claim/ledger/host, giữ trạng thái và diff, reconcile; ngừng dispatch. Khi fail package/schema, khôi phục bản backup, chuyển về CLI; không tự đẩy, merge, xóa remote refs, xử lý production.

## D-đề xuất cần ghi khi mở phase
Chốt Avalonia native theo chủ dự án; ghi D-NNN bằng quy trình hiện hành sau kiểm tra ID. Sau P0 trình capability, kết quả spike và vị trí companion; sau P1 trình demo; chỉ mở P2 trở đi theo phê duyệt. PR tài liệu không phải triển khai app hoặc thay đổi Gate.
