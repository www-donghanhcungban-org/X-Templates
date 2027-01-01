# Dự án đích kéo phản hồi về khung

> Danh sách repo đã cài khung (`.xtemplates/`) mà Routine hằng tuần của repo này đọc `docs/xtemplates-feedback/` để gộp
> phản hồi (ADR-0010, `framework/11-autonomous-loop/framework-feedback.md`). Một dòng một repo, dạng `- owner/repo — ghi chú`.
> Repo không còn dùng khung: xoá dòng. Repo private vẫn đọc được nếu phiên có quyền; báo cáo chỉ trích nội dung đã qua `redact`.
> Bản máy đọc (core/gói/owner/release/ngoại lệ — ADR-0068 lát E): [`registry.json`](registry.json), kiểm bằng
> `python3 scripts/xt.py registry`; đổi phiên bản ở đây thì sửa cả hai (`tests/test_registry.py` đối chiếu).
> Mức dùng thật (T-5797): khoá `usage` trong `registry.json` ghi mỗi repo có blueprint hay chỉ dùng harness và số MUST
> đạt có lệnh kiểm. Xem ngày đọc ở `usage.checked` của từng repo. Các lần đo bằng `registry sync` còn ghi
> nhánh nhận và SHA ở `usage.branch` và `usage.revision`. Xem tổng hợp bằng
> `python3 scripts/xt.py registry --usage`. 8 repo có blueprint, 9 repo chỉ dùng harness; lý do chưa dùng blueprint:
> chờ chủ. `type` chỉ điền khi README/PROJECT.md/blueprint của repo đích nói rõ; `risk` chờ chủ khai.

## Danh sách

Trong ngoặc là phiên bản lõi đã vào nhánh nhận PR. Ở lần đồng bộ ngày 2026-12-23, các PR nâng 3.48.0 sau còn mở:
hotel-manager #190, xboss #778, dhcb #1609, x-shop #66 và Hermes-Agents #30 (cài mới, chưa vào danh sách).

- www-donghanhcungban-org/hotel-manager — có `.xtemplates/` (3.34.0), PR #160. 188 tệp phản hồi ngày 2026-10-23.
- www-donghanhcungban-org/X-Company — có `.xtemplates/` (3.48.0), PR #130. 91 tệp phản hồi ngày 2026-10-23.
- www-donghanhcungban-org/xboss — có `.xtemplates/` (3.51.0), kiểm `main` ngày 2026-12-26. 4 tệp phản hồi ngày 2026-10-23.
- www-donghanhcungban-org/dhcb — có `.xtemplates/` (3.53.0), kiểm `main` ngày 2027-01-01. Chưa có phản hồi ở lần gộp 2026-10-23.
- www-donghanhcungban-org/x-shop — có `.xtemplates/` (3.51.0), kiểm `master` ngày 2027-01-01.
- www-donghanhcungban-org/X-Scanner — có `.xtemplates/` (3.29.0), PR #85. Giữ lõi đã cài (ngoại lệ đến 2027-01-21, D-609): cổng đích cấm tệp trên 1 MiB, xt.py và guard.py ở 3.36.0 vượt trần. Backport nhóm Gate, xếp test và vòng lặp Flutter. Điều kiện mở: đích tự miễn hai đường dẫn công cụ; khung đưa hai tệp dưới 1 MiB qua tách module; artefact .pyz nén.
- www-donghanhcungban-org/english-center-manager — có `.xtemplates/` (3.48.0), PR #27.
- www-donghanhcungban-org/stored — có `.xtemplates/` (3.48.0), PR #238.
- www-donghanhcungban-org/X-Advisor — có `.xtemplates/` (3.48.0), PR #83.
- www-donghanhcungban-org/X-Enterprise — có `.xtemplates/` (3.52.0), kiểm `main` ngày 2027-01-01.
- www-donghanhcungban-org/X-System-in4 — có `.xtemplates/` (3.48.0), PR #6.
- www-donghanhcungban-org/X-typing — có `.xtemplates/` (3.48.0), PR #15. Nhánh nhận PR là `claude/phone-shop-mvp`.
- www-donghanhcungban-org/X-Speech — có `.xtemplates/` (3.53.0), kiểm `main` ngày 2027-01-01. Tên cũ là Xgold.
- www-donghanhcungban-org/AI-Launch — có `.xtemplates/` (3.48.0), PR #1. Cài mới.
- www-donghanhcungban-org/Dhcb-Tools — có `.xtemplates/` (3.48.0), PR #239. Cài mới.
- www-donghanhcungban-org/Sales-Hunter — có `.xtemplates/` (3.48.0), PR #60. Cài mới, vào nhánh `bootstrap/base`.
- www-donghanhcungban-org/X-Studio — có `.xtemplates/` (3.48.0), PR #36. Cài mới.

Lần gộp 2026-10-23 (T-2410, `feedback aggregate --from` bản clone nông cả 4 repo public, exit 0): đủ ngưỡng 63 nhóm —
`mien-tru` 47, `cong-cu` 10, `hook-chan-nham` 5, `hook-lot` 1; dưới ngưỡng 61. Mười nhóm `cong-cu` đã được [đối chiếu với phiên bản và commit](FEEDBACK-ROUTINE-CHECK.md): `merge-check` (phân trang `/repositories/{id}` bị proxy 403), `blueprint-status`, `doctor`,
`loop init` (×2), `pr steward`, `feedback collect`, `loop decide`, `loop record` (pipefail — đã sửa `1a877b0`),
`loop record/status` (worktree). Nội dung phản hồi giữ ở repo dự án (dữ liệu dự án), không chép vào đây.

## Thử ghép blueprint trên X-Enterprise (T-5875, D-985)

Ngày 2026-12-26, dùng bản sao tạm tại [ba31a689](https://github.com/www-donghanhcungban-org/X-Enterprise/commit/ba31a6894d698c238060be7848a086f7fe6b0b95).
Chạy `python3 .xtemplates/scripts/xt.py compose --profile cli-tool --scale S --out <thư mục trống>/BLUEPRINT.md`
và so với `compose --refresh --out BLUEPRINT.md` ở gốc bản sao. Hai cách cho cùng 70 ID MUST và 924 ID
SHOULD theo cùng thứ tự. Bản mới để mở cả 70 MUST. Bản ghép lại giữ 68 mục đạt, một mục không áp dụng
và một miễn trừ. Lần ghép lại thứ hai trong ngày giữ nguyên từng byte của cả hai tệp.

Trên Linux, trong bản thử đổi `.venv/Scripts/python.exe` và `.venv/Scripts/mypy.exe` sang
`.venv/bin/python` và `.venv/bin/mypy`. Sau khi cài phụ thuộc theo CI và .NET 10,
`blueprint-status BLUEPRINT-linux.md --strict --run --json` chạy lại thành công **58/58** lệnh trong
68 giây. Mười mục đạt còn lại chỉ dẫn bằng chứng. BASE-GATE-009 cảnh báo thiếu trường `Hạn`.
Thử thêm `· Hạn: 2027-06-24` theo D-038 của dự án, `--strict --today 2027-06-24` trả 0 và ngày kế trả 1.

Thời gian trên chỉ đo chạy lại. Chưa đo công thu thập bằng chứng cho dự án lần đầu ghép blueprint.
Giữ T-5875 mở và chưa mở rộng sang các dự án khác.

## Dự án phát triển từ mã nguồn khung

Bản ghi máy đọc ở [`docs/derived/`](../derived/README.md), dự án tự cập nhật bằng PR (ADR-0087). Mục này không thuộc
danh sách kéo phản hồi. X-Office giữ mã khung ở gốc: [bản ghi](../derived/www-donghanhcungban-org--X-Office.json),
[X-Office #16](https://github.com/www-donghanhcungban-org/X-Office/pull/16).

## Đã xét, không đưa vào

- seeker19110/x-hotel-manager — 2026-10-15 `main` là bản sao lịch sử của chính repo khung (trùng commit `0d1b62c`), chưa cài khung dạng `.xtemplates/`.
- www-donghanhcungban-org/X-Agents — loại khỏi danh sách đích 2026-11-26 theo chủ dự án (D-610); lõi 2.0.0 không theo dõi nâng.
