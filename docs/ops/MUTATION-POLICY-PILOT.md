# Pilot đo mutation cho hàm thuần critical (T-5410)

> Chương trình: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) DE-I06/DE-I11 ·
> [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) `T-5410` (sau T-5409). Chứng cứ:
> `python3 -m unittest tests.test_mutate_guard tests.test_policy_mutation`. Đo lại trên bộ test thật:
> `python3 tests/test_policy_mutation.py --measure` (in JSON). Số đo ngày 2026-12-12, CPython 3.15.2, máy dev.

## 1. Chuyển mô-đun, contract cũ giữ nguyên

Khối `mutate-guard` (`GuardMutator`, `cmd_mutate_guard`, tiến trình con `--run-one`) chuyển nguyên từ `scripts/xt.py`
sang `scripts/xt_mutate.py`, nạp bằng `addon("mutate")` như các mô-đun anh em, có trong trình cài và `.pyz`. `xt.py`
giảm 136 dòng (23 595 → 23 459, trần 23 626). Đối chiếu với `xt.py` của `489856cd`: `mutate-guard --list` trên guard
thật ra cùng 36 chỗ đột biến, byte giống hệt; `mutate-guard --help` giống hệt; `tests.test_mutate_guard` xanh không đổi
khẳng định nào (chỉ đổi nơi import `GuardMutator`). Bảng thay chữ của guard (`GUARD_SWAPS`) cho cùng kết quả với điều
kiện cũ (`deny/ask/allow` → `""`, `""` → `deny`; chỉ chữ, không bool).

## 2. Bộ đo song song: `xt_mutate.measure`

- **Đối tượng:** `check_verdict`, `hold_stale`, `actor_of` của `scripts/xt_merge_actor.py` (quyết định merge, T-5407):
  25 mutant. Toán tử: thay verdict/bên merge (`merge`→`human`, `wait`→`human`, `human`→`merge`, `session`↔`steward`),
  đảo bool, bỏ `not`, `and↔or`, `==↔!=`, `in↔not in`, `is↔is not`. Khoá dict và số nguyên không đột biến.
- **Kết quả mỗi mutant** (tiến trình con riêng): `killed` (test đỏ), `survived` (test xanh), `timeout` (quá hạn),
  `error` = lỗi bộ chạy: mutant hay module test không nạp được, không test nào chạy, tiến trình con chết với mã lạ.
- **Điểm** = killed / (killed + survived); `timeout` và `error` liệt kê riêng, không tính vào điểm (không kết luận).
  Không mutant nào có kết luận → điểm rỗng. Bộ test đỏ, treo hay lỗi khi chưa đột biến → `MutationInputError`.
- **Khung `legacy`** trong cùng báo cáo: cách `mutate-guard` tính (mọi kết quả khác `survived` là bị giết, exit 1 khi
  còn mutant sống), để so hai cách đọc trên cùng lần chạy.

## 3. Kết quả

| Bộ test | giết | sống | treo | lỗi bộ chạy | điểm | `legacy` (giết/sống/exit) |
|---|---|---|---|---|---|---|
| fixture mạnh (`t_strong`) | 25 | 0 | 0 | 0 | 1.00 | 25 / 0 / 0 |
| fixture yếu (`t_weak`, một khẳng định) | 1 | 24 | 0 | 0 | 0.04 | 1 / 24 / 1 |
| fixture treo khi `actor_of` nới giá trị lạ (hạn 8 s) | 22 | 0 | 3 | 0 | 1.00 | 25 / 0 / 0 |
| fixture kiểm lúc import | 0 | 21 | 0 | 4 | 0.00 | 4 / 21 / 1 |
| bộ thật `tests.test_policy_types`, `tests.test_policy_properties`, `tests.test_merge_actor` | 24 | 1 | 0 | 0 | 0.96 | 24 / 1 / 1 |

Bộ thật chạy 30 giây với 4 tiến trình. Test ghim: mạnh = 1.0, yếu < 0.2, treo và lỗi bộ chạy tách riêng, `jobs` 1 và 4
cho cùng báo cáo, tài liệu này ghi đúng số mutant hiện tại.

**Mutant sống trên bộ thật** (`GAP-HOLD-STALE-KEYS`): `hold_stale` dòng `k != "next_rest"` → `==`. Khi phiên tự merge
mà fetch nhánh đích lỗi, kết quả `human` mất mọi khoá khác (`pr`, `base_stale`…) và chỉ giữ `next_rest`; không test nào
bắt vì `LegacyParityTest` gọi chính `ma.hold_stale` ở cả hai phía so sánh. Verdict vẫn là `human` nên không có đường lọt
merge; nơi đọc JSON mất `pr`. Sửa thuộc chủ `xt_merge_actor` (test ở `tests/test_merge_actor.py`, ngoài phạm vi T-5410).

**Chỗ hai cách đọc khác nhau:** fixture kiểm lúc import cho `legacy` 4 mutant "bị giết" trong khi không test nào chạy
— contract cũ đếm lỗi bộ chạy là phát hiện. Fixture treo: `legacy` đếm 3 mutant treo là bị giết; cách mới liệt kê
riêng. Guard thật qua contract cũ sau khi chuyển mô-đun (`mutate-guard --jobs 4 --timeout 300`, máy dev): exit 0,
36 mutant, giết 36, không mutant treo, khoảng 15 phút (chú thích của `mutation.yml` ghi ~4 phút với 37 mutant, đo
2026-11-02; trần job 25 phút). Lần chạy đó không có treo, nên hai cách đọc cho cùng kết quả.

## 4. Đề xuất (chưa áp dụng)

Chưa đổi phần tổng hợp của `mutate-guard` và workflow `mutation.yml` vì chưa có số đo cho thấy lỗi bộ chạy hay treo
xảy ra thật trên guard. Điều kiện để đề xuất thành thay đổi ở lát sau:

1. `mutate-guard` báo `error`/`timeout` riêng (exit khác 0 khi có lỗi bộ chạy) — khi có ít nhất một lần chạy tuần mà
   `legacy` khác cách đọc mới, hoặc khi thêm bộ test có kiểm lúc import.
2. Thêm bước đo `measure` hàm quyết định merge vào job tuần — sau khi `GAP-HOLD-STALE-KEYS` được sửa (để job xanh), chi
   phí ~30 s/4 tiến trình.
3. Mở rộng sang hàm thuần critical khác (`xt_policy_types.actor_from`, `ActorFacts.__post_init__`) theo cùng bộ đo.

Giới hạn: toán tử cố định, không đột biến số, khoá dict hay giá trị trả về; mutant tương đương (không đổi hành vi) chưa
được lọc nên điểm là cận dưới; số giây chỉ để tham khảo, không phải ngưỡng.
