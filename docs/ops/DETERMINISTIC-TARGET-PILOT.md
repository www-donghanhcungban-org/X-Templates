# Pilot dự án đích: cài, nâng, lùi (T-5426)

> Chương trình: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) DE-I14 (lớp 7, "Adapter và
> dự án đích"; DE-I09 phần capability theo ô) · [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md)
> `T-5426` · hợp đồng gốc: [ADR-0068](../adr/0068-software-factory-direction.md) (lùi bản = cài lại bằng bản khung cũ).
> Mã: [`test_deterministic_target.py`](../../tests/test_deterministic_target.py), fixture
> [`tests/fixtures/deterministic-target/`](../../tests/fixtures/deterministic-target/) · Gate:
> `python3 -m unittest tests.test_deterministic_target tests.test_install tests.test_packs && python3 scripts/xt.py validate`
> (`python3 tests/test_deterministic_target.py --report` in báo cáo JSON đủ môi trường, layout, digest và capability).
> Báo cáo này chỉ dùng trong repo khung.

## 1. Kết luận

- **Trên máy dev ngày 2026-12-13: cả bốn ô cài–nâng–lùi đều đạt, mỗi ô vẫn `partial`** vì còn capability `not-run` hoặc
  `fixture-only` (§4). Không ô nào được ghi `pass` toàn phần: Gate thật của starter cần `pnpm install` (mạng), và Codex
  thật không chạy trong pilot.
- Tệp do khung quản lý về **đúng digest** sau lùi ở cả bốn ô (§5). Tệp chủ giữ nguyên byte: 47 tệp ở mỗi ô greenfield (45
  tệp starter, AGENTS.md, xt.yaml), 8 tệp ở mỗi ô brownfield. Ngoại lệ có chủ đích duy nhất: `xt.yaml` được **nối thêm**
  một khối dòng chú thích khoá mới của khung; byte cũ vẫn nằm nguyên ở đầu tệp (§6).
- Xung đột với tệp chủ được **báo** (`<tệp>.xtemplates-new` + dòng "giữ file của dự án") và tệp chủ không bị ghi. Installer
  **không dừng** ở xung đột mà tiếp tục thoát 0 (§8, câu hỏi 1).
- Phát hiện thật khi chạy ca đồng thời: hai `install.py` cùng đích từng đua nhau ở `.xtemplates/framework.tmp`, kết cục
  không tất định (3 tiến trình: có lần 1 thành công + 2 chết "File exists", có lần cả ba chết). Đã thêm **khoá đích** vào
  `scripts/install.py` (§7); bên đến sau thoát 2 với thông báo rõ và chưa ghi gì.
- Đây là bằng chứng về **một máy, một bản sao khung "cũ" dựng từ cây hiện tại** (§2), không phải về hai bản phát hành thật
  và không phải về CI (§9).

## 2. Cách làm

Mỗi ô dựng thư mục tạm `xt-dtp-*` gồm `repo/` (dự án đích), `home/` (HOME giả) và `tmp/` (TMPDIR giả), rồi chạy `install.py`
bằng tiến trình con (`python3 <nguồn>/scripts/install.py <repo> …`). Bốn bước, mỗi bước là một lần cài thật:

| Bước | Nguồn | Nhãn | Việc kiểm |
|---|---|---|---|
| `install` | bản "cũ" | `3.39.0` | cài đầu (greenfield dùng `--new`: compose, commit đầu, doctor offline) |
| (chủ sửa) | — | — | greenfield: chủ sửa AGENTS.md và `src/server.ts`; brownfield: tệp chủ có sẵn từ fixture |
| `upgrade` | cây hiện tại | `3.40.0` | managed đổi theo bản mới, tệp chủ giữ byte, đề xuất `.xtemplates-new` |
| `rollback` | bản "cũ" | `3.39.0` | managed về đúng digest lần cài đầu; tệp chủ giữ byte |
| `reinstall` | bản "cũ" | `3.39.0` | cài lại cùng bản không đổi một byte nào |

**Bản "cũ"** là bản sao của khung (`framework/`, `research/`, `scripts/`, `.claude/`, `.github/`, `VERSION`, CHANGELOG) ở
thư mục tạm, cộng `old_delta` của [`matrix.json`](../../tests/fixtures/deterministic-target/matrix.json): ba dòng nối vào
mẫu `AGENTS.md`, hook `session-start.sh` và tệp managed `ops/dev/compose.yaml` của gói. Một test riêng chứng minh bản sao
không delta cài ra **đúng cây tệp** của bản gốc (chỉ `source` của manifest khác vì bản sao không có `.git`).

**Fixture brownfield** ([`brownfield/`](../../tests/fixtures/deterministic-target/brownfield/)): `common/` (AGENTS.md không
dòng cuối và có khoảng trắng thừa, CLAUDE.md CRLF dựng lúc chạy vì `.gitattributes` ép LF, PROGRESS.md, `package.json`,
`src/app.ts`, `.github/workflows/ci.yml` của chủ) cộng `M/` hoặc `L/` (xt.yaml và BLUEPRINT.md theo quy mô; bản L có
`merge_autonomy: L1`, `merge_review: required`, `merge_hard_exceptions: human`, `delivery_phase: harden`, đường dẫn rủi ro và
`acceptance_paths`). Chép vào repo git tạm, commit, rồi cài.

**Không ghi ngoài thư mục tạm.** Khi có bubblewrap, mọi tiến trình con chạy với `--ro-bind / /` cộng một mount ghi được duy
nhất là thư mục ô (`/tmp` là tmpfs riêng); ghi ra ngoài gặp `EROFS` ngay ở môi trường (bước thăm dò xác nhận điều này
trước khi dùng). Không có bubblewrap thì chỉ còn so sánh trước/sau (HOME giả và TMPDIR giả phải còn trống, thư mục ô không
có mục lạ) và báo cáo ghi rõ chế độ đã dùng. Test cũng bắt lỗi của chính harness: lần chạy đầu phát hiện `.git` rơi ra
ngoài `repo/` vì lệnh `git` chạy sai thư mục.

## 3. Môi trường

Đo bằng `--report` (khối `environment`), máy dev ngày 2026-12-13:

| Mục | Giá trị |
|---|---|
| Hệ điều hành | Linux 6.18.33.1-microsoft-standard-WSL2, x86_64, glibc 2.43 (WSL2) |
| Python | CPython 3.15.2 (harness và `install.py` chạy bằng cùng trình thông dịch) |
| git | 2.53.0 |
| Node / pnpm | v24.21.0 / 10.28.0 có trên máy nhưng **không dùng**: `pnpm install` cần mạng |
| Cô lập | bubblewrap (`bwrap`), chế độ `bwrap`: mọi thứ ngoài thư mục ô chỉ đọc |
| Hệ tệp | phân biệt hoa thường, hỗ trợ symlink |

macOS, Windows và runner CI **chưa kiểm** (§9).

## 4. Bảng ô và capability

Bốn ô theo [tài liệu gốc §5](../../research/2026-12-10-deterministic-engineering-plan.md) "Pilot dự án đích": S và M là
greenfield (`install.py --new --pack web-api-ts --scale S|M`), M và L là brownfield. Trạng thái mong đợi nằm ở
`matrix.json` (viết trước khi chạy), test so từng capability với nó.

| Ô | Layout | Quy mô | Cờ cài | Tệp chủ | Tệp managed (có trên đĩa) | Kết quả |
|---|---|---|---|---|---|---|
| `GF-S` | greenfield `--new`, gói `web-api-ts`, 45 tệp starter | S | `--pack web-api-ts` | 47 | 101 | partial |
| `GF-M` | như `GF-S` | M | `--pack web-api-ts` | 47 | 101 | partial |
| `BF-M` | brownfield (fixture M, đã có `package.json`), gói chỉ đề xuất | M | `--with-github --pack web-api-ts` | 8 | 94 | partial |
| `BF-L` | brownfield (fixture L, chính sách critical), adapter Codex | L | `--with-github --harness codex` | 8 | 160 | partial |

Trạng thái: `pass` · `fail` · `not-run` (chưa chạy được, kèm lý do) · `unsupported` (không áp cho layout/cờ này, đã kiểm
rằng đúng là không làm) · `fixture-only` (chỉ kiểm tệp sinh, không có host thật).

| Capability | GF-S | GF-M | BF-M | BF-L | Điều đã kiểm |
|---|---|---|---|---|---|
| `install` | pass | pass | pass | pass | thoát 0; manifest, công cụ, `xt.yaml`, `AGENTS.md` có mặt; nhãn đúng |
| `compose` | pass | pass | unsupported | unsupported | BLUEPRINT.md ghép đúng `scale:` của ô; brownfield thì BLUEPRINT.md là của chủ, installer không ghép |
| `starter-copy` | pass | pass | unsupported | unsupported | greenfield chép 45 tệp starter; brownfield có `package.json` thì không chép và `package.json` của chủ nguyên byte; `BF-L` không cài gói |
| `managed-in-place` | pass | pass | unsupported | unsupported | greenfield: `ops/dev/compose.yaml` bản cũ → bản mới tại chỗ → bản cũ; brownfield: managed chỉ thành `.xtemplates-new`, tệp đích không được tạo |
| `conflict-reported` | pass | pass | pass | pass | `AGENTS.md` khác mẫu: giữ tệp chủ, `AGENTS.md.xtemplates-new` mang mẫu của bản đang cài (bản cũ sau lùi), installer in dòng báo |
| `owner-files-kept` | pass | pass | pass | pass | sau nâng và sau lùi: nguyên byte (xt.yaml: chỉ nối chú thích) |
| `upgrade` | pass | pass | pass | pass | thoát 0, digest managed đổi |
| `rollback` | pass | pass | pass | pass | thoát 0, nhãn về `3.39.0`, digest managed trùng lần cài đầu, cây tệp chỉ khác ở `*.xtemplates-new` và `PROGRESS.md` (đóng dấu SHA HEAD) |
| `reinstall-idempotent` | pass | pass | pass | pass | cài lại cùng bản: cây tệp (trừ `.git`) không đổi một byte |
| `no-write-outside` | pass | pass | pass | pass | HOME giả, TMPDIR giả và thư mục ô không có dấu vết ngoài `repo/`; bwrap chỉ đọc ngoài ô |
| `concurrent-install` | not-run | not-run | pass | not-run | chỉ kiểm ở `BF-M` (một ô đủ cho cùng installer): 3 tiến trình song song |
| `critical-policy-kept` | — | — | — | pass | `merge_autonomy`, `merge_review`, `merge_hard_exceptions`, `delivery_phase`, `merge_risk_paths`, `acceptance_paths` của chủ còn nguyên |
| `adapter-files:codex` | — | — | — | pass | sinh `.codex/hooks.json`, `.codex/agents/*.toml`, `.agents/skills/*/SKILL.md` |
| `adapter-live:codex` | — | — | — | fixture-only | không có host Codex chạy thật; chỉ kiểm tệp sinh |
| `gate-real-work` | not-run | not-run | not-run | not-run | greenfield: Gate của starter cần `pnpm install --frozen-lockfile` (mạng), cây không có `node_modules`; Gate chạy ở [T-5411](../../tests/test_delivery_integration.py) và CI `pack-acceptance`. Brownfield: `make verify` của fixture chỉ là một tên |

Ô "—" là capability không thuộc ô đó (không phải `pass`).

## 5. Digest trước và sau

Digest tổng hợp SHA-256 trên danh sách "đường dẫn + digest" đã sắp xếp (`--report` in đủ 64 ký tự; đây là 12 ký tự đầu).
**Tệp chủ** = tệp đã có/đã sửa của chủ (brownfield: toàn bộ fixture; greenfield: 45 tệp starter, AGENTS.md đã sửa, xt.yaml).
**Tệp managed** = khoá `files` (và `codex_files`) của `.xtemplates/manifest.json` đang có trên đĩa, trừ tệp chủ và
`PROGRESS.md`.

| Ô | Chủ trước | Chủ sau lùi | Managed sau cài | Managed sau nâng | Managed sau lùi | Chủ đổi |
|---|---|---|---|---|---|---|
| `GF-S` | `f6633f2b38f7` | `f6633f2b38f7` | `943f9dd87b82` | `1be87d49fb78` | `943f9dd87b82` | không |
| `GF-M` | `ad59b864e96c` | `ad59b864e96c` | `943f9dd87b82` | `1be87d49fb78` | `943f9dd87b82` | không |
| `BF-M` | `a06a211a38f5` | `fed0892740bd` | `202d307183c1` | `cc4f8f75324f` | `202d307183c1` | `xt.yaml` (nối chú thích) |
| `BF-L` | `c1f7fbb1f005` | `9fd9c890495e` | `95b30bf30179` | `f0506352a8ec` | `95b30bf30179` | `xt.yaml` (nối chú thích) |

Managed sau lùi trùng managed sau cài ở cả bốn ô, và khác managed sau nâng: nâng và lùi đều có tác dụng thật. Greenfield `S`
và `M` có cùng digest managed vì quy mô chỉ đổi BLUEPRINT.md (tệp của dự án), không đổi tệp khung.

## 6. Hành vi đã quan sát (không phải suy ra từ tài liệu)

- **Brownfield, gói `web-api-ts`:** starter không chép (có `package.json`); năm tệp managed chỉ thành `*.xtemplates-new`
  (`ops/dev/compose.yaml`, `ops/dev/Dockerfile`, `ops/dev/seed.mjs`, `scripts/dev-preview.mjs`,
  `.github/workflows/pack-acceptance.yml`), tệp đích không được tạo.
- **`xt.yaml` của chủ** là tệp duy nhất installer sửa tại chỗ: nối đúng một khối "Khoá mới của khung (bản …)" gồm các dòng
  `# khoá: …` (28 khoá ở bản L, 31 ở bản M). Cài lại, nâng và lùi không nối thêm khối thứ hai. **Lùi không gỡ khối đã
  nối**: digest `xt.yaml` sau lùi vẫn khác trước, và nhãn trong dòng đầu khối là nhãn của lần cài đầu.
- **`PROGRESS.md`** của greenfield chưa sửa được cài lại tại chỗ với SHA HEAD của repo (thiết kế đã ghi ở `install.py`):
  đổi theo trạng thái git, không theo bản khung. Vì vậy nó nằm ngoài digest managed. Ở brownfield, PROGRESS.md đã sửa của
  chủ giữ nguyên và chỉ có `PROGRESS.md.xtemplates-new`.
- **Hạ bản:** lùi in "Bước làm tay từ CHANGELOG (3.40.0 → 3.39.0): bỏ qua — bản khung 3.39.0 cũ hơn bản đã cài (hạ bản)",
  thoát 0.
- **Đề xuất sau lùi:** `AGENTS.md.xtemplates-new` được ghi lại bằng mẫu của bản cũ (kiểm trong `conflict-reported`).
  Các `*.xtemplates-new` sinh ở lần nâng **còn lại sau lùi** (nội dung theo bản đang cài); chủ xoá khi đã gộp.

## 7. Thay đổi ở `scripts/install.py` (từ ca đồng thời)

Trước thay đổi: hai lần cài song song vào cùng đích cùng ghi `.xtemplates/framework.tmp`, một bên thoát 1 với
"install dừng giữa chừng khi ghi …/framework.tmp: File exists" và lời khuyên khôi phục sai hướng; cả ba tiến trình có
thể chết cùng lúc (quan sát một lần, exit `[1, 1, 1]`). Test đỏ trước (`ConcurrentInstallTest`), rồi thêm:

- `install_lock(target)`: `flock` độc quyền không chặn trên **chính thư mục đích** (không tạo tệp, nên không có khoá mồ côi
  khi tiến trình chết; khoá tự nhả khi đóng). `main` gọi `install_guarded` bọc `install(...)`; `--plan`, `--new` và
  `--sync-codex` không đi qua khoá.
- Đích bận → in "một lần cài khác đang chạy vào <đích> — chờ nó xong rồi chạy lại (lần này chưa ghi gì, cài lại luôn hội
  tụ)", **thoát 2**, không ghi gì. Đích không mở được → không khoá, `install` tự báo lỗi đích như cũ. Hệ tệp không hỗ trợ
  `flock` (`OSError` khác `BlockingIOError`) → cài như trước, không chặn.
- Kết quả đo: 3 tiến trình song song cho exit `[0, 2, 2]` (hoặc `[0, 0, 0]` khi chạy nối đuôi), cây cuối giống hệt một lần
  cài tuần tự; 8 lần chạy lặp lại đều như vậy. Test tất định riêng giữ khoá bằng `flock` rồi chạy `install.py` thật →
  exit 2, cây tệp không đổi, nhả khoá thì cài bình thường.

## 8. Ca âm và câu hỏi cần ghi sổ

**Ca âm (pilot phải đỏ khi bản installer hỏng cố ý).** Bản sao `install.py` ở thư mục tạm bị sửa đúng một chỗ (mẫu thay
phải khớp đúng một lần, không khớp là lỗi test):

| Mutant | Cách hỏng | Kết quả mong đợi | Quan sát |
|---|---|---|---|
| `overwrite-owner` | lần cài đầu ghi đè tệp chủ thay vì tạo `.xtemplates-new` | `owner-files-kept` đỏ, ô `fail`, nêu `AGENTS.md: đổi byte` | đỏ |
| `rollback-noop` | tệp managed chưa sửa không được cập nhật khi lùi | `rollback` đỏ, nêu `.claude/hooks/session-start.sh`, `owner-files-kept` vẫn `pass` | đỏ |

Thêm: bộ phát hiện vi phạm (`violations`) có test riêng cho tệp bị đổi byte, bị xoá, bị thêm dòng không phải chú thích,
và xt.yaml chỉ nối chú thích (đạt); trạng thái ngoài bộ năm giá trị bị từ chối (không có "xanh giả").

**Câu hỏi để phiên chính ghi sổ (không tự quyết):**

1. **Xung đột có phải dừng?** DE-I14 ghi "xung đột với tệp chủ → báo và dừng". Installer hiện **báo và tiếp tục** (thoát 0,
   ghi `.xtemplates-new`). Phương án A: giữ, đọc "dừng" là "dừng việc ghi đè" (đã được kiểm). Phương án B: thêm cờ
   (vd. `--strict-conflicts`) thoát khác 0 khi có `.xtemplates-new` mới. Dữ kiện: B đổi hợp đồng công khai (ADR-0097) và
   nâng cấp tự động đang dựa vào thoát 0.
2. **Mã thoát của đích bận:** chọn 2 (như lỗi đích, chưa ghi gì). Phương án khác: 1 (như lỗi ghi giữa chừng) hoặc mã riêng.
   Đổi mã thoát công khai của installer cần ghi ADR nếu coi đây là đổi hợp đồng.
3. **`xt.yaml` bị nối chú thích** là ngoại lệ của "tệp chủ giữ nguyên byte" (SPEC §5 viết "tệp chủ giữ nguyên byte"). Test
   hiện cho phép đúng dạng nối chú thích. Nếu SPEC cần nghiêm hơn: chuyển khối chú thích sang `xt.yaml.xtemplates-new`.

## 9. Giới hạn

- **Một máy, hai "bản".** Bản "cũ" là cây hiện tại cộng delta tổng hợp, không phải một bản phát hành thật trước đó. Ca
  có migration của file managed đổi **tên** hoặc **bị xoá** giữa hai bản chưa được kiểm (delta chỉ đổi nội dung).
- **Chưa kiểm** macOS, Windows, runner CI (Ubuntu 24.04 thường tắt user namespace không đặc quyền và không cài bubblewrap
  — chưa xác minh trên runner của repo): ở đó `no-write-outside` vẫn chạy nhưng chỉ bằng so sánh trước/sau, và
  `environment.isolation.mode` ghi `none`.
- `gate-real-work` là `not-run` ở mọi ô (offline). Không có bằng chứng ở đây rằng starter chạy được sau khi nâng hay lùi.
- Không kiểm hành vi của hook git mà installer đặt vào dự án đích (chỉ chạy cài, không commit thêm sau đó), không kiểm
  `--stage-init`, `--force-harness`, `--preset` và symlink đích (đã có test riêng ở `tests/test_install.py`).
- Ca đồng thời chỉ phủ lần cài song song cùng nhãn và cùng nguồn vào brownfield; hai `--new` vào cùng thư mục rỗng chưa
  được kiểm.
