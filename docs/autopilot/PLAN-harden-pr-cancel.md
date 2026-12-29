# Dừng việc đang chờ khi ngắt

Rà sau #1550 tái hiện AUD-HAR-1128 khi luồng rảnh trước lúc dọn hàng đợi.
Theo D-1021, kiểm cờ dừng trước mỗi việc đọc mới và đợi truy vấn đã bắt đầu kết thúc.
Theo D-1022, phát hiện ống đóng cả khi đang chờ ô trên Windows (AUD-HAR-1130).

- [x] `T-5956` Chặn việc đọc mới giữa lúc nhận ngắt và lúc huỷ hàng đợi. (files: scripts/xt_merge_intent.py, tests/test_merge.py, CHANGELOG.md; exec: deep) — Gate: `python3 -m unittest tests.test_merge.MergeRequiredEvidenceTest tests.test_verify_parallel`
- [x] `T-5957` Nhả lượt chờ ô khi tiến trình yêu cầu trên Windows đã thoát. (files: scripts/xt_slots.py, tests/test_slots.py; exec: deep) — Gate: `python3 -m unittest tests.test_slots`
