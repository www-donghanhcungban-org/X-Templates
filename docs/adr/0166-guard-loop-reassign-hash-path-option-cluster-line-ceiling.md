# ADR-0166: Guard coi biến gán lại trong thân vòng lặp là không biết; nới trần dòng của guard

- **Trạng thái:** Đã chấp nhận ngày 2026-12-14 (T-5607, AUD-SEC-1003; cổng ký harden D-854).
- **Liên quan:** [ADR-0165](0165-guard-func-name-closed-list-body-assign-line-ceiling.md), [ADR-0043](0043-size-budget.md), [ADR-0018](0018-deny-dangerous-allow-rest.md).

## Bối cảnh

ADR-0165 ghi lại các lỗ còn hở sau T-5601. Ở base `d620f9e2` và sau T-5601 (`a95aac2a`), cả hai chính sách đều cho qua (`NONE`):

- **AUD-SEC-1003 (🔴).** Thân vòng lặp chạy nhiều lần. Biến gán ở cuối thân được lần dùng ở vòng sau thấy, còn guard tính theo giá trị gán trước vòng: `d=build; for i in 1 2; do rm -rf $d; d=.claude; done`. Dạng `while`/`until`, hàm định nghĩa trong vòng, và gán trong cùng lệnh với lần dùng (`t=…json.bak; for i in 1 2 3 4; do t=${t%?}; done; rm $t`) cũng lọt.

Ở `a95aac2a`, `guard.py` có 25.566 dòng, bằng trần của ADR-0165.

## Quyết định

1. **Vùng vòng lặp** (1003, bảo thủ, D-611). Mỗi từ khoá `for`/`while`/`until`/`select` ở mã mở một vùng.
   - Vùng kết thúc ở `done` chỉ khi chứng minh được bằng cùng danh sách trắng của thân hàm (`_simple_close(…, "done")`): `done` mã đầu tiên sau từ khoá, đứng sau `;`/`&` đơn/xuống dòng, theo sau là ký tự tách; mọi ký tự từ từ khoá tới `done` thuộc `SIMPLE_BODY_RE`, không `<<`; không có từ khoá vòng nào khác trong vùng (vòng lồng).
   - Không chứng minh được (thân có `[`, `(`, `{`, glob, `case`, comment, heredoc, vòng lồng, view guard bỏ dở, quá 64 vòng…): vùng kéo tới hết lệnh.
2. **Biến không biết trong vùng** (`BUDGET`) khi:
   - có lần gán sau lần dùng đầu;
   - lần gán cuối trước lần dùng đầu không cách nó bằng `;`, xuống dòng, `&&`, `||` — gán trong cùng lệnh với lần dùng (`t=${t%?}`, `for x in a; do y=${y}$x; done`) mang giá trị vòng trước. Trừ tên gán lại chắc chắn đầu mỗi vòng: biến của `for`/`select NAME`, tên của `read` khi `read` (cờ trong `-r`/`-s`/`-e`, có thể kèm `IFS=…`) là cả điều kiện `while`;
   - có builtin gán với tên đích viết bằng nháy (`_quoted_decl`) bắt đầu từ lệnh của lần dùng đầu tới hết vùng.
   - `${a[@]}`/`${#a[@]}`/`${a[i]}` là đọc, không tính là vị trí gán; `${a[0]:=…}` vẫn là gán.
3. **Trần dòng `.claude/hooks/guard.py` nâng 63 dòng, từ 25.566 (ADR-0165) lên 25.629** (`wc -l` sau sửa). Phần thêm: `_loop_reassigned`, `_loop_definite`, `_loop_late`, tham số `word` của `_simple_close`, tham số `end` của `_quoted_decl`, các hằng `LOOP_RE`, `LOOP_SEP_RE`, `LOOP_DO_RE`, `LOOP_HEAD_RE`, `ELEM_READ_RE`, `LOOP_SCOPE_WHY` cùng chú thích.

Phương án đã xét cho 1003:

- **A — mọi biến vừa dùng vừa gán trong vùng vòng → `BUDGET`.** Chặn oan cả biến vòng (`for f in a b; do echo $f; done` nếu vùng tới hết lệnh có `f=1`) và mẫu `while read … s; do s="${s%…}"` đang ghim ở fixture `aud811-ctl-read-trim`.
- **B — đoán `done` bằng đếm cặp từ khoá.** Đoán sai được bằng chữ `done` làm đối số, tên tệp (`>& done`), chỉ số mảng, `case`, vòng lồng. Trái D-611.
- **C — danh sách trắng như thân hàm, vùng không chứng minh được kéo tới hết lệnh; chỉ "gán sau lần dùng" và "gán cùng lệnh" (chọn).** Tên gán lại chắc chắn đầu mỗi vòng chỉ nhận theo danh sách đóng hai dạng.

Phương án cho trần dòng như ADR-0165 (dời mã sang mô-đun riêng cần sửa `scripts/install.py`, ngoài `files:` của task): chọn nâng trần.

## Phép đo

So quyết định sau chính sách của base `d620f9e2` với nhánh, ở cả mặc định lẫn `XT_GUARD_POLICY=strict`.

| Tập | Base chặn (mặc định / strict) | Nới | Siết trên lệnh base cho qua |
|---|---|---|---|
| Corpus ADR-0157 dựng lại từ nhánh (49.431 chuỗi) | 14.724 / 14.727 | **0 mặc định; 0 strict** | 39 mặc định; 39 strict |
| Corpus 7k của rà #1227 (7.318 chuỗi) | 4.378 / 4.378 | **0 mặc định; 0 strict** | 7 mặc định; 7 strict |

Mọi lệnh bị siết là literal "phải chặn" do test của T-5601 và T-5607 viết (PoC, ca đơn vị, fixture). Bản nháp đầu (chưa có tên gán lại chắc chắn đầu vòng, chưa coi `${a[@]}` là đọc, quét tên trong nháy từ đầu vòng) siết thêm 5 lệnh lành của corpus, gồm fixture đối chứng `aud811-ctl-read-trim`; bản chọn không siết lệnh nào trong số đó.

Ngoài corpus:

- **106 lệnh lành của ba lượt rà #1227** (`r4-ben-all.txt`): không lệnh hợp lệ cú pháp nào base cho qua mà nhánh chặn (lệnh duy nhất bị siết vẫn là đối chứng `SYN-ERR` của ADR-0165).
- **PoC của ba lượt rà** (`allpoc.txt`, 144 lệnh): 9 lệnh vòng lặp từng `NONE` nay bị chặn; còn 6 lệnh `NONE` ở cả base lẫn nhánh: `perl $ENV` (AUD-HAR-906), `hash -p` (AUD-SEC-1004, T-5608), `"g"()`/`function 'g'` (bash không định nghĩa hàm), hai thân `( … )` (shell con).

## Hệ quả

- Dạng của 1003 bị `BUDGET` ở cả hai chính sách, giữ bởi `tests.test_guard_func_digit.LoopReassignTest` (ca dòng sổ, 1.320 biến thể sinh = 6 đích × 10 dạng gán × 22 dạng vòng/ranh giới `done` giả, vòng lành, ca đơn vị, ca tuyến tính, ca đồng thời), `GuardFuncScopeTest` và fixture `guard-sec1003-*`.
- Chặn oan có chủ đích: vòng mà biến dùng rồi gán lại trong cùng vòng (bộ đếm `i=$((i+1))`; base đã `BUDGET` dạng `[ $i -lt 3 ]`); gán trong cùng lệnh với lần dùng mà tên không gán lại chắc chắn đầu vòng; vòng có thân không chứng minh được mà biến dùng trong vòng bị gán lại ở sau vòng. Viết lại: gán trước lần dùng ở lệnh riêng, đổi tên biến, hoặc ghi script bằng Write.
- Còn hở, ngoài phạm vi: gán có điều kiện trước lần dùng (`cond && t=x; …$t`) — guard coi là gán chắc, kể cả ngoài vòng (`d=.claude; false && d=build; rm -rf $d` → `NONE` ở base).
- Dự án đích nhận luật khi cài lại khung.
- Nới trần lần sau vẫn cần ADR riêng.
