# Pilot kiểm model merge hữu hạn (T-5412)

> Chương trình: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) §3 (DE-I01, DE-I02, DE-I03) ·
> [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) `T-5412` · cách làm pilot:
> [tài liệu nguồn §Property, mutation và mô hình](../../research/2026-12-10-deterministic-engineering-plan.md).
> Đặc tả: [`merge_model.py`](../../tests/verification/merge/merge_model.py) · cấu hình chạy và số đã ghi:
> [`config.json`](../../tests/verification/merge/config.json) · trace phản ví dụ:
> [`traces/`](../../tests/verification/merge/traces/) · Gate: `python3 -m unittest tests.test_merge_model_contract && python3 tests/verification/merge/check.py`.
> Báo cáo này chỉ dùng trong repo khung; mô-đun `framework/` không dẫn tới nó (test hợp đồng kiểm).

## 1. Kết luận

- **Công cụ: bộ liệt kê trạng thái stdlib, chưa chạy TLC.** Không có số trạng thái, mã thoát hay trace nào của TLC trong
  báo cáo này. Theo tài liệu nguồn (pilot thiếu backend), phần TLC của DE-I02 ghi **chưa kiểm chứng**.
- Trong phạm vi đã duyệt (§3), model đúng giữ cả bốn invariant ở mọi trạng thái đạt được (BFS đầy đủ, 180 600 trạng
  thái) và từ mọi trạng thái, mỗi PR chưa vào vẫn còn đường vào nhánh đích (0 trạng thái kẹt).
- Sáu biến thể sai cố ý đều bị bắt, mỗi biến thể kèm trace phản ví dụ ngắn nhất (5–6 bước) đã lưu và phát lại được
  độc lập với BFS. Biến thể bỏ mọi kiểm head mà tài liệu nguồn yêu cầu (`bo_kiem_head`) vỡ `INV_HEAD` sau 4 thao tác.
- Bỏ **riêng** ghim head (`bo_ghim_rieng`) không vỡ invariant nào: model coi merge là nguyên tử (A2) nên lần kiểm lại
  lúc merge đã đủ. Giá trị của ghim head nằm ở cửa sổ giữa lần đọc lại và lệnh merge, mà model này không có. Đây là
  giới hạn của model, không phải bằng chứng rằng ghim head thừa.
- Đây là bằng chứng về **model**, chưa về mã thật. Chiếu cùng trace sang `merge_decision`/`check_verdict` là T-5413.

## 2. Đặc tả

Model viết bằng Python (kiểu TLA+: biến, thao tác, invariant), chỉ stdlib, không import `scripts/`. Chi tiết biến và thao
tác ở docstring của `merge_model.py`. Tóm tắt:

- Biến toàn cục: số commit ngoài vào nhánh đích, contract của đích (`strict`/`loose`). Biến mỗi PR: thuộc diện review hay
  không, bản head, tụt sau đích hay không, check, review, quyết định merge đã ghim head, ảnh chụp bằng chứng lúc vào đích.
- Thao tác: `base_push`, `policy(x)`, và mỗi PR chưa vào: `push`, `update`, `ci(pass|fail)`, `review(ok|changes)`,
  `decide` (`pr next` quyết merge, ghim head), `merge` (kiểm lại rồi vào đích, hoặc `merge→giữ` bỏ quyết định).
- Invariant: `TYPE_OK` (miền và phạm vi), `INV_HEAD` (DE-I01, DE-I02: check pass ở đúng head được merge), `INV_REVIEW`
  (DE-I03: PR diện D-781 có review ok ở đúng head), `INV_STRICT` (DE-I02: contract strict thì cây được kiểm là cây vào
  đích). Thuộc tính `CAN_LAND`: từ mọi trạng thái, PR chưa vào còn đường vào (EF).
- Biến thể: model đúng (`dung`) bật mọi chốt; mỗi biến thể sai tắt đúng chốt ghi ở cột "Chốt bị tắt" dưới đây.

## 3. Cấu hình chạy và kết quả

Lệnh: `python3 tests/verification/merge/check.py` (exit 0 = khớp bản ghi). Máy: CPython 3.15.2, ngày 2026-12-12; số trạng
thái tất định, không phụ thuộc phiên bản Python hay máy. BFS theo thứ tự thao tác cố định, dừng ở trạng thái vi phạm đầu
tiên (trace ngắn nhất, như chế độ mặc định của TLC); model đúng và `bo_ghim_rieng` duyệt hết không gian. Bảng dưới sinh
bằng `check.py --table`; test hợp đồng đỏ khi bảng lệch `config.json`.

Phạm vi đã duyệt: 2 PR, 2 head mỗi PR, 1 commit ngoài vào nhánh đích, contract strict / loose; 8 trạng thái đầu.

| Biến thể | Chốt bị tắt | Invariant mong đợi | Trạng thái | Cạnh | Độ sâu | Vi phạm | Độ dài trace | Kẹt |
|---|---|---|---|---|---|---|---|---|
| `dung` | — | không | 180 600 | 1 926 720 | 16 | không | 0 | 0 |
| `bo_kiem_head` | `check_head=false`, `review_head=false`, `pin_head=false` | INV_HEAD | 4 952 | 17 266 | 5 | INV_HEAD | 5 | — |
| `check_moi_head` | `check_head=false` | INV_HEAD | 4 936 | 17 250 | 5 | INV_HEAD | 5 | — |
| `review_moi_head` | `review_head=false` | INV_REVIEW | 13 022 | 56 909 | 6 | INV_REVIEW | 6 | — |
| `bo_strict` | `strict=false` | INV_STRICT | 4 804 | 16 768 | 5 | INV_STRICT | 5 | — |
| `khong_kiem_lai` | `recheck="none"` | INV_STRICT | 4 875 | 17 135 | 5 | INV_STRICT | 5 | — |
| `policy_cu` | `recheck="decision"` | INV_STRICT | 17 036 | 80 882 | 6 | INV_STRICT | 6 | — |
| `bo_ghim_rieng` | `pin_head=false` | không | 180 600 | 1 926 720 | 16 | không | 0 | — |

"Trạng thái" là số trạng thái phân biệt đã sinh tới lúc dừng; "Cạnh" đếm cả bước quay về trạng thái đã có; "Độ dài
trace" tính cả trạng thái đầu; "Kẹt" là số trạng thái trái `CAN_LAND` (chỉ tính cho model đúng).

## 4. Trace phản ví dụ

Mỗi tệp ở `traces/` ghi phạm vi, invariant vỡ và từng bước (thao tác + trạng thái đầy đủ). Test hợp đồng phát lại trace
dưới biến thể của nó (từng bước phải bật và cho đúng trạng thái đã ghi) và dưới model đúng (bước bị chặn hoặc không vỡ gì).

- `bo_kiem_head` (bỏ mọi kiểm head): trạng thái đầu `strict`, hai PR không cần review → `ci(PR0,pass)` → `push(PR0)` (check
  thành dấu của head cũ) → `decide(PR0)` → `merge(PR0)`: PR0 vào đích với check của head cũ, vỡ `INV_HEAD`.
- `review_moi_head`: `review(PR1,ok)` → `push(PR1)` → `ci(PR1,pass)` → `decide(PR1)` → `merge(PR1)`: vào đích với
  review của head cũ, vỡ `INV_REVIEW`.
- `policy_cu` (kiểm lại theo contract lúc quyết): đầu `loose`, `base_push` → `ci(PR0,pass)` → `decide(PR0)` →
  `policy(strict)` → `merge(PR0)`: contract đã siết mà PR tụt sau vẫn vào, vỡ `INV_STRICT`.
- `khong_kiem_lai` (chỉ ghim head, không kiểm lại): `ci(PR0,pass)` → `decide(PR0)` → `base_push` → `merge(PR0)`.

## 5. Ranh giới trừu tượng

Có trong model:

- **M1** 2 PR cùng nhánh đích, mỗi PR 2 head khả dĩ, nhánh đích nhận tối đa 1 commit từ ngoài cộng các PR đã vào.
- **M2** Contract strict hoặc loose của nhánh đích, đổi qua lại tuỳ ý.
- **M3** Check bắt buộc và review D-781 cùng cờ đúng head, kể cả dấu ở head cũ.
- **M4** Quyết merge (pr next, ghim head) tách khỏi lệnh merge; giữa hai bước mọi thao tác khác xen vào được: đẩy head,
  cập nhật, đích dịch, đổi contract, PR kia merge.
- **M5** Kiểm lại lúc merge (cổng nhánh đích, before_action) theo contract hiện tại, và ghim head của lệnh merge.

Không có trong model:

- **N1** Nhiều check bắt buộc, danh tính app, trạng thái skipped, neutral, cancelled, stale hay lạ: thuộc corpus T-5408 ở
  mức bảng.
- **N2** Xung đột, nháp, tiêu đề, nhãn risk, ngoại lệ cứng, mức tự chủ L1 đến L4, làn derived, PR từ fork.
- **N3** merge_actor và workflow steward (xem A7); check_verdict có test riêng từ T-5407 và T-5408.
- **N4** Độ trễ và nhất quán cuối của API GitHub (mergeable chưa tính, ruleset không đọc được), fetch nhánh đích lỗi
  (base_stale).
- **N5** Hàng đợi merge quá 2 PR, quá 2 head mỗi PR, quá 1 commit ngoài: không gian lớn hơn chưa duyệt.
- **N6** Tính sống dưới fairness và rút gọn đối xứng PR0 với PR1 (bộ đếm tính cả hai).
- **N7** Chiếu trace sang hàm quyết định thật (merge_decision, check_verdict): việc của T-5413.

## 6. Assumptions

- **A1** Một check bắt buộc duy nhất, kết quả chỉ pass hoặc fail, chạy lại được bất kỳ lúc nào trên head hiện tại.
- **A2** Merge là nguyên tử: lần kiểm lại lúc merge và việc đưa vào nhánh đích là một bước, không có cửa sổ xen giữa.
- **A3** Head chỉ đi tới: mỗi lần đẩy hay cập nhật tạo sha chưa từng có, nên sha được trừu tượng thành cờ khớp head hiện
  tại; force-push về sha cũ không có trong model.
- **A4** Nhánh đích dịch chuyển không đổi head của PR (check và review không cũ đi), chỉ làm PR tụt sau; cập nhật theo đích
  tạo head mới.
- **A5** Contract loose chấp nhận PR tụt sau vào nhánh đích; contract đổi bất kỳ lúc nào và có hiệu lực ngay ở lần merge
  kế.
- **A6** PR thuộc diện review được cố định từ đầu; review ở head cũ không bị tự gỡ (cách hiểu chặt nhất).
- **A7** Bên merge (session, steward, human) không đổi bằng chứng cần có, nên mọi bên gộp thành một thao tác merge.
- **A8** CAN_LAND chỉ là khả năng còn đường (EF), không phải tính sống dưới fairness: không giả định check kết thúc hay
  steward chắc chắn chạy.

## 7. TLC: trạng thái riêng

**Chưa chạy TLC.** Máy phát triển và CI không có `tla2tools.jar` (khảo sát 2026-12-10: TLC 1.8.0 cần Java 11+, CI chưa cài
Java); task giao bộ liệt kê stdlib. Hai việc tài liệu nguồn giao cho T-5412 đo nên vẫn mở: mã thoát của TLC khi vi phạm
invariant, và số trạng thái phân biệt TLC đếm cho cùng phạm vi để so với bảng §3. Muốn chạy TLC sau này: viết lại đặc tả
thành `.tla` + `.cfg` cùng phạm vi, ghim jar theo tag và SHA-256 (tài liệu nguồn), đổi `tlc.status` sang `đã chạy` kèm
`version`, `command`, `states`, `exit_code` (test hợp đồng đỏ khi khai đã chạy mà thiếu một trong bốn), chưa đưa vào cổng
bắt buộc.

## 8. Chưa phủ và việc tiếp

- Mọi mục N1–N7; phạm vi lớn hơn (3 PR, 3 head) chưa duyệt — số trạng thái tăng nhanh, cần đo trước khi mở rộng.
- Cửa sổ không nguyên tử giữa lần đọc lại và lệnh merge (bỏ A2) là nơi ghim head có giá trị; model hiện tại không phân
  biệt được (`bo_ghim_rieng`).
- T-5413 dùng cùng trace và trạng thái để đối chiếu với hàm quyết định thật (kết quả ở §9).
- Chạy lại sau khi cố ý đổi model hoặc phạm vi: `python3 tests/verification/merge/check.py --update`, rồi chép khối số liệu
  `--table` vào §3; diff của `config.json`, `traces/` và báo cáo nằm trong cùng PR.

## 9. Chiếu sang hàm quyết định thật (T-5413)

Cùng bộ dữ kiện (check, review, tụt sau, contract, ghim head: 240 dòng) và cùng trace được chiếu sang state của model và
sang PR dạng `xt`; mỗi phía có oracle viết riêng. Bảng ánh xạ, dòng, trace đã chiếu, ca lệch và đột biến nằm ở
`tests/fixtures/autonomy/merge_model_conformance.json`; chạy lại: `python3 tests/verification/merge/conformance.py --check`.

- 0 dòng lệch giữa model đúng và hàm thật (`merge_check_result`, `check_verdict`, guard); hàm thật chặn mọi landing của 6
  phản ví dụ T-5412. Ba ca lệch có chủ ý được ghi ở `divergences`: `DIV-CARRY` (hàm thật mang review sạch qua lần cập
  nhật nhánh sạch, model chặt hơn), `DIV-ACTOR` và `DIV-BASE-STALE` (hàm thật chặt hơn model, N3/N4).
- `bo_ghim_rieng` không vỡ invariant ở BFS (§1) nhưng lộ ngay ở bước merge khi đối chiếu guard thật: giá trị của ghim head
  quan sát được ở mức một bước, dù chưa ở mức trace. `policy_cu` chỉ lộ ở trace (hàm thật không có "contract lúc quyết").
- Không đổi kết luận §1: vẫn chưa chạy TLC; chưa phủ cửa sổ giữa lần đọc lại và lệnh merge.
