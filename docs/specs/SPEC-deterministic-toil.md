# SPEC-deterministic-toil — Công cụ tất định thay việc AI lặp (CE-09)

| Trường | Giá trị |
|---|---|
| ID tính năng | `T-5507` (CE-09) |
| Trạng thái | Approved for implementation (phiên chính tự duyệt, D-790, ADR-0008) |
| Phiên bản | 1.0 |
| Kế hoạch | [`PLAN-cost-efficiency-2026-12-11.md`](../autopilot/PLAN-cost-efficiency-2026-12-11.md) |
| Nguồn | [`research/2026-12-11-agent-cost-efficiency-plan.md`](../../research/2026-12-11-agent-cost-efficiency-plan.md) §9 mục 5 |
| Mã | `scripts/xt_toil.py` (chỉ stdlib; vào trình cài, `.pyz` và `typecheck`; không đổi `xt.py`) · `tests/test_toil.py` |

## 1. User story
Là chủ repo, tôi không muốn trả token cho những việc mà luật hoặc thuật toán làm được: gộp nhánh đích kèm gỡ xung đột sổ
dùng chung, đóng dấu lại nhóm audit, dựng thân PR, chờ CI, đếm số liệu sổ. Mỗi việc như thế thành một lệnh tất định có
test, chạy hai lần cho cùng kết quả, từ chối mọi trường hợp không chắc thay vì đoán.

## 2. Kiểm kê (đo 2026-12-11)
Đo bằng `python3 scripts/xt_toil.py measure` trên transcript của host cho repo khung: 976 tệp (phiên chính và subagent),
81 038 lần gọi tool. Mỗi lần gọi được xếp vào một ứng viên theo **mẫu lệnh chuẩn hoá** (regex trên lệnh Bash, đường dẫn và
dấu hiệu trong Edit/Write); đầu ra chỉ có số đếm, không có nội dung lệnh, kết quả hay đường dẫn. `out_tokens` là output
token của message chứa lần gọi, chia đều theo số lần gọi trong message; `result_chars` là độ dài kết quả tool đã đọc vào
ngữ cảnh. Cả hai là **cận dưới**: chưa tính ngữ cảnh đọc lại ở các lượt sau.

| Ứng viên | Lần gọi | Lần chạy agent | Output token | Ký tự kết quả | Lệnh đã có | Quyết định |
|---|---|---|---|---|---|---|
| Gộp `origin/main`, gỡ xung đột | 974 | 223 | 611 411 | 481 531 | không | lệnh mới `merge-main`, `resolve` |
| Đóng dấu lại bảng Nhóm | 12 | 8 | 10 940 | 3 033 | không | lệnh mới `audit-restamp` |
| Dựng thân PR | 669 | 144 | 469 831 | 170 219 | không (`pr title-check` chỉ kiểm tiêu đề) | lệnh mới `pr-body` |
| Chờ CI, poll | 2 554 | 305 | 927 566 | 2 089 963 | `merge-watch`, `pr next` | nối vào lệnh đã có (§5) |
| Đếm số liệu sổ (`grep -c`, `wc -l` trên `.md`) | 940 | 398 | 575 123 | 1 651 564 | `audit check`, `changelog-check`, `plan waves`, `loop status` | nối vào lệnh đã có (§5) |

Không ứng viên nào trùng task của PLAN kỹ thuật tất định (`T-5401…T-5428`): các task đó kiểm hợp đồng, kiến trúc, bằng
chứng và phát hành, không gỡ xung đột hay đóng dấu sổ.

## 3. Giao ước
- **Opt-in, đường lùi là làm tay.** Không hook, vòng hay cổng nào gọi `xt_toil.py`; không lệnh nào thì làm như cũ. Không
  có biến môi trường hay khoá cấu hình mới. Tắt = không gọi.
- **Không lệnh nào** commit, push, force-push, đổi lịch sử, mở PR hay ghi sổ có guard (`DECISIONS*.md`, `GO-NO-GO*.md`,
  `.autopilot/`). `merge-main` để lại lần gộp chưa commit; người gọi xem `git diff --cached` rồi tự commit.
- `merge-main [--ref origin/main] [--file F]… [--ours-first]`: từ chối khi HEAD tách rời, đang ở chính nhánh đích, đang
  có lần gộp dở, cây có thay đổi chưa commit, hoặc không thấy `--ref` (không tự fetch). Nhánh đã chứa `--ref` → exit 0,
  không làm gì. Gộp bằng `git merge --no-ff --no-commit`; xung đột thì gọi `resolve` cho các tệp `--file` (mặc định
  `CHANGELOG.md`).
- `resolve [--file F]… [--ours-first] [--dry-run]`: với mỗi tệp đang xung đột, dựng lại bản gộp ba phía bằng
  `git merge-file --diff3` từ ba stage (tệp làm việc có thể không ở dạng diff3). Một khối gỡ được khi và chỉ khi: phần gốc
  có mặt và rỗng (hai phía cùng **thêm**, không phải cùng sửa), và mỗi phía có ít nhất một mục, mọi dòng là mục danh sách
  một dòng `- …` hoặc dòng trống phân cách. Gỡ = giữ cả hai phía, mặc định phía nhánh đích trước (thứ tự khớp nhiều nhất
  khi phát lại lịch sử, §4), bỏ dòng trùng nguyên văn. Một khối trong tệp không gỡ được → cả tệp để nguyên như git để lại
  và báo dòng cùng lý do. Gỡ xong thì `git add` tệp đó. Exit 0 khi không còn xung đột, 1 khi còn, 2 khi điều kiện sai.
- `audit-restamp --sha REV --note TEXT [--date] [--group MÃ]… [--status] [--dry-run]`: chỉ sửa cột SHA, Ngày và thêm
  ``(mốc `<mới>`: `<cũ>..<mới>` <note>)`` vào đầu Ghi chú ở bảng `## Nhóm`, cho nhóm `đã quét`/`rút gọn` (nhóm khác báo bỏ
  qua: không biến `chưa quét` thành đã quét). Tiêu đề bảng phải đúng bảy cột của mẫu; SHA cũ phải đủ 40 ký tự và là tổ
  tiên của SHA mới (không đóng dấu lùi). Nhóm đã ở SHA mới thì giữ nguyên (luỹ đẳng). `note` một dòng, không có `|`. Ghi
  xong chạy `audit check --strict` (cùng hàm `xt.audit_check`); có lỗi mới so với trước khi ghi → trả lại tệp cũ, exit 1.
  Phần phán đoán (phạm vi mốc, có cần rà độc lập theo D-782 không) vẫn do người gọi viết trong `--note`.
- `pr-body [--base origin/main] [--evidence .autopilot/evidence]`: in Markdown gồm subject và thân commit không phải merge
  của `base..HEAD`, ô loại thay đổi theo tiền tố Conventional Commits, và với mỗi `T-NNNN` trong commit: lệnh Gate, exit
  code, bằng chứng ở HEAD hay ở head khác (đọc `.autopilot/evidence/T-NNNN.json`, chỉ đọc). Không tick ô cổng của mẫu PR.
- `measure [--transcripts DIR] [--json]`: như §2; tái dùng bộ đọc transcript của `xt_cost_ingest` (tìm tệp, đọc theo dòng
  có trần, đếm ký tự kết quả).

## 4. Chạy thử so với đường làm tay
- **Gỡ CHANGELOG**: phát lại 142 merge commit có `CHANGELOG.md` trong lịch sử; 61 lần gộp ba phía có xung đột. Lệnh gỡ
  26, từ chối 35 (mục nhiều dòng hoặc dòng thụt lề). Trong 26 lần gỡ: 25 cùng nội dung với bản gỡ tay (12 trùng cả thứ
  tự, 13 khác thứ tự dòng), 1 khác vì người gỡ sửa thêm chữ của một mục trong commit gộp (không phải việc cơ học).
- **Đóng dấu nhóm**: phát lại hai lần đóng dấu theo mẫu `old..new` (#1161, #1172): bảng Nhóm do lệnh sinh trùng từng ô
  với bản làm tay.

## 5. Nối vào lệnh đã có (không làm trùng)
- Chờ CI: `python3 scripts/xt.py merge-watch --pr <N>` (chạy nền) và `pr next --pr <N>` thay vòng `gh pr checks`/`sleep`.
- Đếm số liệu sổ: `audit check`, `changelog-check`, `progress-check`, `plan waves`, `loop status` thay `grep -c`/`wc -l`.
- Hai việc này chỉ cần dùng đúng lệnh có sẵn; số đo §2 là đường cơ sở để so sau khi đổi thói quen (CE-07 đo).

## 6. Ca biên và giới hạn
- Ca biên có test: nhiều khối trong một tệp, một khối hỏng làm cả tệp đứng yên, phía không phải mục một dòng, một phía
  rỗng, gốc có nội dung, thiếu phần gốc, dấu sai thứ tự, khối không đóng, `=======` ngoài khối (gạch chân tiêu đề), tệp
  rỗng, CRLF, Unicode, stage không phải UTF-8, sổ có guard, tệp ngoài `--file`, thiếu stage, chạy lại cho cùng kết quả.
- Không gỡ: DECISIONS (trùng số D-NNN cần người cấp lại), PLAN có sửa cùng dòng, trần dòng/ngân sách tài liệu, mọi mục
  nhiều dòng. Không đọc nội dung hội thoại ra ngoài bộ nhớ; `measure` chỉ in số.
