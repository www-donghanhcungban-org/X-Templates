# PLAN — Cắt bản 3.45.0: đưa `[Unreleased]` (#1292, #1297, #1298) tới dự án đích

> Khởi tạo 2026-12-18. Quyết định: D-890 (cắt bản), D-889 (CE-07 đóng defer). Lý do có PLAN riêng: `loop verify --all` chỉ chạy Gate của PLAN đang hoạt động, mà task cắt bản T-5727 của PLAN Design-First có Gate `release-check` (chỉ xanh sau khi bản kế ký) nên làm vòng kiểm lại cuối tự khoá; Gate của task đã tick không sửa (D-794).

## Phạm vi

- Gồm: Factory chọn gói theo nền tảng, starter `web-api-ts` gửi lại có khoá (ADR-0170), ba công cụ nền tảng từ chối đầu vào sai, các sửa sau rà độc lập.
- Không gồm: starter native cho mobile và desktop, đo mười cặp sản phẩm thật (hiệu quả đa nền tảng giữ "chưa chứng minh"), CE-07.
- Mỗi lần một PR mở; sau mỗi squash-merge chạy lại `loop verify --all` (vân tay gắn SHA HEAD).

## Việc

- [x] `T-5740` Rà độc lập delta #1292 (`reviewer-alt` xhigh) và bản sửa #1298 (`reviewer` high): 0 🔴, 1 🟠 đã sửa, các 🟢 ghi sổ có chủ và hạn (files: docs/ops/AUDIT-STATUS.md, tests/test_platform_delivery.py) — Gate: `python3 -m unittest tests.test_platform_delivery`
- [x] `T-5741` PR cắt bản: `VERSION` 3.45.0, `CHANGELOG.md`, GO-NO-GO nháp (sau: T-5740; files: VERSION, CHANGELOG.md, docs/ops/GO-NO-GO-2026-12-18-v3.45.0.md) — Gate: `python3 scripts/xt.py changelog-check`
- [x] `T-5742` PR dời mốc quét về commit cắt bản, ghi các 🟢 mới của rà bản sửa, điền `subject:` của GO-NO-GO (sau: T-5741; files: docs/ops/AUDIT-STATUS.md, docs/ops/GO-NO-GO-2026-12-18-v3.45.0.md) — Gate: `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md` — xong 2026-12-18 (#1300 PLAN và sổ, #1301 mốc quét về `0d6e1dbe` và `subject`)
- [x] `T-5743` Agent ký (`release-sign`, ADR-0074), ghi PROGRESS; `release-tag.yml` gắn thẻ `v3.45.0` khi PR ký merge (sau: T-5742; files: docs/ops/GO-NO-GO-2026-12-18-v3.45.0.md, PROGRESS.md) — Gate: `python3 scripts/xt.py release-check` — xong 2026-12-18 (#1302; `release-check` exit 0 ở `c823b43a` trước khi ký; thẻ `v3.45.0` ở `e579c950`, `release-verify --tag v3.45.0` exit 0; Gate này chỉ chạy lại được ở cây sạch có verify mới, nên không ghi `loop record`)
