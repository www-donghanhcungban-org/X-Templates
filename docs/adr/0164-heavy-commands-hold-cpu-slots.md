# ADR-0164: Lệnh nặng của `dev-task.sh` và lệnh sàn của `loop verify` giữ ô CPU; người giữ ô tính cho cả cây con

- **Trạng thái:** Đã chấp nhận ngày 2026-12-11 (T-5339, D-791; chủ repo chốt chính sách chia tải 2026-12-11). Bổ sung [ADR-0163](0163-cpu-slots-flock-noise-rerun.md) (lát hai) — không thay quyết định nào của nó.
- **Liên quan:** [ADR-0163](0163-cpu-slots-flock-noise-rerun.md), [ADR-0126](0126-remove-cpu-coordination.md), [ADR-0094](0094-python-313-floor.md), [ADR-0076](0076-guard-positive-grammar-gate.md).

## Bối cảnh

ADR-0163 đặt ô CPU dùng chung (`scripts/xt_slots.py`) nhưng chỉ Gate của `loop verify` giữ ô. Cổng commit và các lệnh nặng của `scripts/dev-task.sh` (`test`, `test_fast`, `test-shard`, mọi lớp test của `gate-fast`; `xt.yaml` của repo khung mở `xargs -P nproc`) và lệnh sàn của `verify` (`_verify_floor`) vẫn tự chia theo số nhân riêng — hai nguồn cộng lại vượt tổng nhân (đo load 29–31 trên 18 nhân). Chính sách của chủ repo: chia theo tổng nhân, mỗi nhân một luồng; việc nhẹ chạy khi tải trống; việc nặng chờ đủ ô; chất lượng trước tốc độ.

## Quyết định

1. **Lệnh nặng của `dev-task.sh` giữ ô** (D-791 phương án 1): trước `test`/`test_fast` (và `test-shard`, gồm mọi lớp test của `gate-fast`) script gọi `python3 -I scripts/xt_slots.py hold N` qua `coproc` — tiến trình con giữ ô tới khi ống stdin của nó đóng (lệnh xong, hoặc bash chết vì bất kỳ lý do gì: hook hết giờ, Ctrl-C, `kill -9`), nên không có ô mồ côi. N = `XT_JOBS` do người dùng đặt, không đặt thì mọi ô (`test-shard`: không quá số id của shard). Chờ có hạn `WAIT` (300 s) dưới trần 1200 s của hook cổng commit; tới hạn chạy với số ô đang giữ. Lệnh chạy với `XT_JOBS` = số ô giữ (tối thiểu 1); lệnh tự dò (`pytest -n`) được phân giải lại theo số đó; `xt.yaml` của repo khung đọc `XT_JOBS` trước `nproc`.
2. **Người giữ ô tính cho cả cây con**: khi giữ ô, cây tiến trình con thấy `XT_SLOTS=0` (`xt_slots.nested`) nên không gom lần nữa — lồng nhau (bộ test chạy `dev-task.sh`, Gate `loop verify` là `dev-task.sh gate`) thì việc con sẽ chờ chính ô tổ tiên đang giữ tới hết hạn. Bể của `verify` đặt `XT_SLOTS=0` cho Gate con (mỗi Gate đã giữ một ô; `XT_JOBS` không đổi); không thêm biến môi trường mới.
3. **Lệnh sàn của `verify` giữ mọi ô** (`whole_machine`): sàn chạy SAU bể (`collect` chờ mọi Gate xong) nên không chồng Gate nào của chính `verify`; lệnh sàn thường tự song song (`test`, coverage) nên giữ mọi ô như lệnh nặng, cây con thấy `XT_JOBS` = số ô giữ. Không có lệnh sàn → không gom ô. Số ô giữ và giây chờ in ra (`[xt] verify sàn Gate: giữ H/T ô CPU, chờ S s`); `dev-task.sh` in dòng tương tự (`ô CPU: giữ H/T ô (muốn N), chờ S s`).
4. **Fail-open**: thiếu Python/`xt_slots.py`, Python cũ hoặc hỏng (dòng trả về không đúng dạng), bash < 4 (không có `coproc`; câu lệnh nằm trong `eval` để bash 3.2 vẫn đọc được script), `XT_SLOTS=0`, lệnh test là no-op → chạy như trước T-5339, không lỗi.

## Phương án đã cân nhắc

- **Chỉ đổi `xt.yaml` của repo khung sang `free_jobs`/`XT_JOBS`** (D-791 phương án 2): không phủ dự án đích, vẫn là ảnh chụp tải tức thời (race) — loại.
- **Python làm tiến trình cha chạy lệnh** (`xt_slots.py run N -- lệnh`): không cần `coproc`, nhưng lệnh tự dò cần số tiến trình lúc phân giải, trước khi biết số ô; phải gọi lại `dev-task.sh` — loại.
- **Tệp FIFO/thay thế tiến trình với fd cố định**: chạy trên bash 3.2 nhưng fd bị tiến trình con kế thừa (daemon giữ ô mãi) và phải thăm dò dòng kết quả — loại.
- **Không đặt `XT_SLOTS=0` cho cây con**: bộ test hay Gate gọi `dev-task.sh` lồng sẽ chờ ô của chính tổ tiên tới 300 s mỗi lần — loại.

## Hệ quả

- Cổng commit (`gate-fast`) có thể chờ tới 300 s khi `verify` hay phiên khác đang giữ ô — giá của "việc nặng chờ đủ ô"; trong lúc nó gom (giữ cửa xoay), Gate mới của `verify` xếp hàng sau.
- `test_fast` của repo khung dùng số ô giữ được (tối đa số nhân) thay cho nửa số nhân.
- Còn hở: Gate tự song song chạy bên trong bể `verify` vẫn chỉ được tính một ô (dùng `free_jobs` như ADR-0163); `test-weights` (chạy tay, tuần tự) không giữ ô; bash 3.2 (macOS mặc định) không giữ ô.
- Đường lùi: `XT_SLOTS=0` (tắt ô), `XT_JOBS=N` (cố định số tiến trình, vẫn giữ N ô), revert PR.
