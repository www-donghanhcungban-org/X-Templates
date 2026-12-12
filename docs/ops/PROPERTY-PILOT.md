# Pilot kiểm thuộc tính bằng stdlib (T-5409)

> Chương trình: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) lớp 2 ·
> [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) `T-5409` (sau T-5408). Chứng cứ:
> `python3 -m unittest tests.test_policy_properties`. Fixture: `tests/fixtures/autonomy/property_pilot.json`.

## 1. Phạm vi và cách chạy

Đối tượng: hàm thuần `xt_merge_actor.check_verdict(decision, ActorFacts)` (T-5407): verdict `merge` của PR thành `merge`
(phiên tự merge), `wait` (steward có workflow) hay `human`. Chỉ stdlib; không có phụ thuộc mới.

- **Sinh input:** `random.Random(5409)`, 1000 ca mỗi thuộc tính (cả hai ghi ở fixture và test ghim). Quyết định có
  `verdict`, `reasons`, `pr`, `next` và khoá phụ ngẫu nhiên (`eligible`, `auto_merge_ok`, `next_rest`, `live_selector`,
  `base_stale`), chữ có Unicode, chuỗi rỗng, chuỗi dài. Cùng seed cho cùng dãy ca (test ghim).
- **Rút gọn tay:** tham lam, mỗi bước thử ứng viên đơn giản hơn đúng một bước (bỏ khoá phụ, bỏ một lý do, rút ngắn chuỗi,
  đổi cờ `true` thành `false`, đổi verdict về `merge`), nhận ứng viên đầu tiên còn thoả tiền điều kiện mà vẫn vi phạm.
  Không bỏ `verdict`/`reasons` (lược đồ tối thiểu). Test ghim: phản ví dụ lưu đã tối giản cục bộ (không bước nào còn vi
  phạm).
- **Replay độc lập:** phản ví dụ lưu ở fixture, chạy lại chỉ bằng fixture + hàm thật; test vá `random.Random` để văng lỗi
  khi replay nên không thể lén sinh lại. Fixture so với bản sinh lại từ seed (lệch là đỏ); sinh lại bằng
  `python3 tests/test_policy_properties.py --write-fixture`, rồi đọc diff.

## 2. Tính đơn điệu: chỉ dưới tiền điều kiện đã khai

Thứ hạng "cho đi tiếp": `merge` > `wait` > `human`. Claim ở fixture (dạng dữ liệu): `pre` là tiền điều kiện,
`chain` là dãy cấu hình `[actor, steward_workflow]` mà cấu hình đứng trước không bao giờ tệ hơn cấu hình đứng sau.

| Claim | Tiền điều kiện | Kết quả (1000 ca, seed 5409) |
|---|---|---|
| `R-ACTOR`: `session` ≥ `steward`(workflow) ≥ `human` | verdict vào là `merge`, **không có** `base_stale` | đúng, 427 ca được thử |
| `R-ACTOR-NO-WORKFLOW`: `session` ≥ `steward`(không workflow) ≥ `human` | như trên | đúng, 427 ca |
| `R-WORKFLOW`: `steward` có workflow ≥ không có | verdict vào là `merge` | đúng, 597 ca |
| thuộc tính `stale-monotone`: gỡ `base_stale` không làm verdict tệ đi | verdict vào là `merge`, có `base_stale` | đúng, 170 ca |

Bỏ tiền điều kiện `no_stale` thì `R-ACTOR` sai (claim cố ý sai `W-ACTOR-NO-PRECONDITION`): phiên tự merge mà fetch nhánh
đích lỗi trả `human`, còn steward có workflow trả `wait`, nên "chặt hơn không bao giờ dễ hơn" không đúng vô điều kiện.
Phản ví dụ tối giản (tìm thấy ở ca thứ 3): `{"verdict": "merge", "reasons": [], "base_stale": "<1 ký tự>"}`. Claim đảo
chiều `W-WORKFLOW-REVERSED` (không workflow ≥ có workflow) bị bắt ngay ca thứ 1: `{"verdict": "merge", "reasons": []}`.
Test ghim cặp `R-ACTOR`/`W-ACTOR-NO-PRECONDITION` chỉ khác nhau đúng ở tiền điều kiện đó, và mọi tiền điều kiện phải được
thử đủ (`tested ≥ 100`) để "đúng" không rỗng vì lọc hết ca.

## 3. Bộ test có nhận ra sai cố ý không

- **Claim cố ý sai** (ở fixture): hai claim, cả hai bị tìm ra phản ví dụ trong ≤ 3 ca, kết quả rút gọn khớp bản lưu.
- **Mutant của hàm** (ở test): ba bản sai cố ý; mỗi bản bị ít nhất thuộc tính khai trước bắt, hàm thật không bị thuộc
  tính nào bắt.

| Mutant | Bị bắt bởi (thuộc tính giữ cho hàm thật), ca đầu tiên bắt |
|---|---|
| đảo `wait` ↔ `human` | `model` (1), `R-ACTOR` (1), `R-WORKFLOW` (1), `passthrough` (2) |
| bỏ qua `base_stale` | `model` (3), và `passthrough` (0, do dựng lại dict nên mất tính đồng nhất đối tượng; không phải do luật stale) |
| sửa tại chỗ quyết định đầu vào | `no-mutation` (4) |

Bài học đo được: các claim đơn điệu **không** bắt mutant "bỏ qua `base_stale`" (cả hai phía so sánh cùng mù); chỉ mô
hình đối chiếu độc lập `model` (bảng quyết định 5 dòng) bắt được. Đơn điệu bổ sung cho mô hình, không thay nó.

## 4. Khoảng trống tìm thấy (chưa sửa, ngoài phạm vi T-5409)

`GAP-ELIGIBLE-NOT-CLEARED`: khi `check_verdict` đổi `merge` thành `human` (actor `human`, hoặc `steward` không workflow),
quyết định trả về vẫn mang `eligible: true` (và `auto_merge_ok: true`), trong khi nhánh `wait` và `hold_stale` đặt
`eligible: false`. Guard chỉ chặn khi `verdict` là `merge`, nên chưa có đường lọt merge; nhưng bên đọc JSON `merge-check`
chỉ nhìn `eligible` sẽ hiểu sai. Phản ví dụ tối giản: `{"verdict": "merge", "reasons": [], "eligible": true}`. Hành vi này
đang bị `tests/test_policy_types.py` ghim (parity với bản trước T-5407), nên sửa phải đi kèm cập nhật test đó; pilot ghi
phản ví dụ ở fixture (`gaps`) và test ghim rằng nó còn mở: khi sửa, test này đỏ để cập nhật fixture.

## 5. Có đề xuất Hypothesis không

**Không (chưa có số đo chứng minh).** Số đo của bộ stdlib (máy dev, thời gian chỉ để tham khảo, không phải ngưỡng):

- 1000 ca × (4 thuộc tính + 5 claim + 1 khoảng trống) chạy trong khoảng 0,08 giây; cả lớp test 16 test khoảng 0,4 giây.
- Mọi sai cố ý (2 claim, 3 mutant) bị bắt trong ≤ 4 ca đầu; không bỏ sót mutant nào trong số khai trước.
- Số lỗi thật bắt được: 1 khoảng trống nhất quán (mục 4), 1 điều kiện cần của tính đơn điệu (mục 2).
- Hypothesis chưa được cài và không đo trên cùng bộ mutant nên **không có số so sánh** (chưa xác minh). Điều kiện đủ để
  mở đề xuất dev-only ở lát sau: có ít nhất một mutant hoặc lỗi thật mà bộ stdlib này bỏ sót (hoặc cần > 10 000 ca mới
  bắt) trong khi Hypothesis bắt được, đo bằng cùng mutant và cùng ngân sách thời gian, kèm chi phí phụ thuộc (cài, CI).
  Hàm đối tượng có miền đầu vào nhỏ (4 cấu hình bên merge × dạng quyết định) nên lợi ích dự kiến thấp.

Giới hạn pilot: một hàm; sinh ngẫu nhiên không có hướng (không phủ biên chủ động); rút gọn theo bước cố định; không có
shrinker cho cấu trúc lồng sâu hơn dict phẳng + danh sách chuỗi.
