# XCE — báo cáo P0 ngoại tuyến (T-5516, T-5517)

Máy sinh từ `research/data/xce/offline.json`; không sửa tay. Tái lập (cần lịch sử git đầy đủ và CPython ≥ 3.14): `python3 scripts/xt_eng/retrieval_eval.py report --write`; kiểm không cần git: `python3 scripts/xt_eng/retrieval_eval.py check docs/ops/XCE-OFFLINE.md`. 0 USD, không gọi mô hình hay mạng.

## Dữ liệu
- upto `396d1dd166660ce9aae5999b0f797058610ae0e9`; tasks sha256 `a4cd7d1889290290`, labels `bd61995abb8495c2`.
- 24 task (ci 8, fix 8, review 8; tập eval 12, tune 12); nhãn 161 any, trong đó 66 full; task thiếu nhãn: không.
- Estimator: token ước tính = ceil(byte JSON gọn UTF-8 / 4), tính cả metadata, nội dung và read_next; không phải usage của host. Nhánh A0/A1 lấy từ `baseline.json` (estimator theo byte mục); B tính cả khối JSON, chặt hơn.
- B1: exact (định danh có dạng mã) + lexical BM25 trên spec/Gate/đường dẫn, đóng gói theo budget (`xt_context.pack`)
- B2: B1 + block thuộc `files:`/đường dẫn đổi/tệp test của task xếp trước
- Tham số: backend=bm25, full_share=0.5, max_hits=60, min_budget=256, read_next_cap=10.

## Mốc §2.8 ở 8000 token, tập eval
| Nhánh | Budget | Tập | Lớp | Recall-any | Recall-full | Precision byte | Nguồn khớp | Đủ block |
|---|---:|---|---|---|---|---|---|---|
| A0 | 8000 | eval | all | 20/79 (0,25) | 0/36 (0,00) | 0/0 | n/a | 0/12 |
| A1 | 8000 | eval | all | 0/79 (0,00) | 0/36 (0,00) | 0/383038 (0,00) | n/a | 0/12 |
| B1 | 8000 | eval | all | 17/79 (0,22) | 8/36 (0,22) | 27898/280869 (0,10) | 8/8 (1,00) | 0/12 |
| B2 | 8000 | eval | all | 20/79 (0,25) | 8/36 (0,22) | 34566/277374 (0,12) | 8/8 (1,00) | 0/12 |

## Ba budget, tập eval và tất cả
| Nhánh | Budget | Tập | Lớp | Recall-any | Recall-full | Precision byte | Nguồn khớp | Đủ block |
|---|---:|---|---|---|---|---|---|---|
| A0 | 2000 | eval | all | 20/79 (0,25) | 0/36 (0,00) | 0/0 | n/a | 0/12 |
| A1 | 2000 | eval | all | 0/79 (0,00) | 0/36 (0,00) | 0/95139 (0,00) | n/a | 0/12 |
| B1 | 2000 | eval | all | 5/79 (0,06) | 2/36 (0,06) | 7794/60128 (0,13) | 2/2 (1,00) | 0/12 |
| B2 | 2000 | eval | all | 7/79 (0,09) | 3/36 (0,08) | 8903/57996 (0,15) | 3/3 (1,00) | 0/12 |
| A0 | 8000 | eval | all | 20/79 (0,25) | 0/36 (0,00) | 0/0 | n/a | 0/12 |
| A1 | 8000 | eval | all | 0/79 (0,00) | 0/36 (0,00) | 0/383038 (0,00) | n/a | 0/12 |
| B1 | 8000 | eval | all | 17/79 (0,22) | 8/36 (0,22) | 27898/280869 (0,10) | 8/8 (1,00) | 0/12 |
| B2 | 8000 | eval | all | 20/79 (0,25) | 8/36 (0,22) | 34566/277374 (0,12) | 8/8 (1,00) | 0/12 |
| A0 | 16000 | eval | all | 25/79 (0,32) | 0/36 (0,00) | 0/0 | n/a | 0/12 |
| A1 | 16000 | eval | all | 0/79 (0,00) | 0/36 (0,00) | 0/767189 (0,00) | n/a | 0/12 |
| B1 | 16000 | eval | all | 20/79 (0,25) | 7/36 (0,19) | 35178/612160 (0,06) | 7/7 (1,00) | 0/12 |
| B2 | 16000 | eval | all | 23/79 (0,29) | 8/36 (0,22) | 40123/608908 (0,07) | 8/8 (1,00) | 0/12 |
| A0 | 2000 | all | all | 40/161 (0,25) | 0/66 (0,00) | 0/0 | n/a | 0/24 |
| A1 | 2000 | all | all | 0/161 (0,00) | 0/66 (0,00) | 0/190431 (0,00) | n/a | 0/24 |
| B1 | 2000 | all | all | 15/161 (0,09) | 3/66 (0,05) | 15586/115347 (0,14) | 3/3 (1,00) | 1/24 |
| B2 | 2000 | all | all | 16/161 (0,10) | 4/66 (0,06) | 22569/112629 (0,20) | 4/4 (1,00) | 1/24 |
| A0 | 8000 | all | all | 45/161 (0,28) | 0/66 (0,00) | 0/0 | n/a | 0/24 |
| A1 | 8000 | all | all | 0/161 (0,00) | 0/66 (0,00) | 0/766093 (0,00) | n/a | 0/24 |
| B1 | 8000 | all | all | 29/161 (0,18) | 11/66 (0,17) | 53529/570954 (0,09) | 11/11 (1,00) | 1/24 |
| B2 | 8000 | all | all | 33/161 (0,20) | 9/66 (0,14) | 74108/562604 (0,13) | 9/9 (1,00) | 1/24 |
| A0 | 16000 | all | all | 55/161 (0,34) | 0/66 (0,00) | 0/0 | n/a | 0/24 |
| A1 | 16000 | all | all | 2/161 (0,01) | 0/66 (0,00) | 4387/1534058 (0,00) | n/a | 0/24 |
| B1 | 16000 | all | all | 40/161 (0,25) | 10/66 (0,15) | 83722/1222873 (0,07) | 10/10 (1,00) | 1/24 |
| B2 | 16000 | all | all | 37/161 (0,23) | 9/66 (0,14) | 89540/1224361 (0,07) | 9/9 (1,00) | 1/24 |

## Theo lớp ở 8000 token, tập eval
| Nhánh | Budget | Tập | Lớp | Recall-any | Recall-full | Precision byte | Nguồn khớp | Đủ block |
|---|---:|---|---|---|---|---|---|---|
| A0 | 8000 | eval | fix | 0/21 (0,00) | 0/9 (0,00) | 0/0 | n/a | 0/4 |
| A1 | 8000 | eval | fix | 0/21 (0,00) | 0/9 (0,00) | 0/127780 (0,00) | n/a | 0/4 |
| B1 | 8000 | eval | fix | 6/21 (0,29) | 2/9 (0,22) | 11474/99140 (0,12) | 2/2 (1,00) | 0/4 |
| B2 | 8000 | eval | fix | 7/21 (0,33) | 2/9 (0,22) | 12220/97411 (0,13) | 2/2 (1,00) | 0/4 |
| A0 | 8000 | eval | review | 20/34 (0,59) | 0/12 (0,00) | 0/0 | n/a | 0/4 |
| A1 | 8000 | eval | review | 0/34 (0,00) | 0/12 (0,00) | 0/127620 (0,00) | n/a | 0/4 |
| B1 | 8000 | eval | review | 9/34 (0,26) | 6/12 (0,50) | 13500/93926 (0,14) | 6/6 (1,00) | 0/4 |
| B2 | 8000 | eval | review | 12/34 (0,35) | 6/12 (0,50) | 21109/87428 (0,24) | 6/6 (1,00) | 0/4 |
| A0 | 8000 | eval | ci | 0/24 (0,00) | 0/15 (0,00) | 0/0 | n/a | 0/4 |
| A1 | 8000 | eval | ci | 0/24 (0,00) | 0/15 (0,00) | 0/127638 (0,00) | n/a | 0/4 |
| B1 | 8000 | eval | ci | 2/24 (0,08) | 0/15 (0,00) | 2924/87803 (0,03) | 0/0 | 0/4 |
| B2 | 8000 | eval | ci | 1/24 (0,04) | 0/15 (0,00) | 1237/92535 (0,01) | 0/0 | 0/4 |

## Trạng thái pack (B1/B2, mọi task)
- B1 2000: {'partial': 24}
- B1 8000: {'partial': 24}
- B1 16000: {'partial': 24}
- B2 2000: {'partial': 24}
- B2 8000: {'partial': 24}
- B2 16000: {'partial': 24}

## Tín hiệu đồ thị một bước (T-5517) ở 8000 token
- Hạt giống = tệp của 10 hit đầu; mỗi tín hiệu cho tối đa k tệp lân cận mỗi hạt giống (k ∈ 3, 5, 10), block khớp truy vấn trong các tệp đó (tối đa 20) ghép vào danh sách xếp hạng theo chính sách `interleave` rồi đóng gói như B2.
- G-imp-K: tệp import hoặc được import bởi hạt giống qua cạnh chắc (`static`, T-5403).
- G-co-K: tệp từng đổi cùng commit với hạt giống trong 400 commit trước snapshot (bỏ commit > 30 tệp `.py`).
- G-both-K: hợp của hai tín hiệu trên.
- Lịch sử: trung bình 380.1 commit đọc mỗi task (211.7 dùng được; bỏ 0 commit hàng loạt và 4043 commit một tệp trên 24 task); clone nông cho ít commit hơn và không bao giờ lỗi.

| Nhánh | Budget | Tập | Lớp | Recall-any | Recall-full | Precision byte | Nguồn khớp | Đủ block |
|---|---:|---|---|---|---|---|---|---|
| B2 | 8000 | tune | all | 13/82 (0,16) | 1/30 (0,03) | 39542/285230 (0,14) | 1/1 (1,00) | 1/12 |
| G-imp-3 | 8000 | tune | all | 12/82 (0,15) | 1/30 (0,03) | 37144/285217 (0,13) | 1/1 (1,00) | 1/12 |
| G-imp-5 | 8000 | tune | all | 12/82 (0,15) | 1/30 (0,03) | 37144/285217 (0,13) | 1/1 (1,00) | 1/12 |
| G-imp-10 | 8000 | tune | all | 12/82 (0,15) | 1/30 (0,03) | 37144/285217 (0,13) | 1/1 (1,00) | 1/12 |
| G-co-3 | 8000 | tune | all | 17/82 (0,21) | 3/30 (0,10) | 34907/281907 (0,12) | 3/3 (1,00) | 1/12 |
| G-co-5 | 8000 | tune | all | 16/82 (0,20) | 3/30 (0,10) | 34084/283106 (0,12) | 3/3 (1,00) | 1/12 |
| G-co-10 | 8000 | tune | all | 16/82 (0,20) | 3/30 (0,10) | 33545/284249 (0,12) | 3/3 (1,00) | 1/12 |
| G-both-3 | 8000 | tune | all | 17/82 (0,21) | 3/30 (0,10) | 34907/281907 (0,12) | 3/3 (1,00) | 1/12 |
| G-both-5 | 8000 | tune | all | 16/82 (0,20) | 3/30 (0,10) | 34084/283106 (0,12) | 3/3 (1,00) | 1/12 |
| G-both-10 | 8000 | tune | all | 16/82 (0,20) | 3/30 (0,10) | 33545/284249 (0,12) | 3/3 (1,00) | 1/12 |
| B2 | 8000 | eval | all | 20/79 (0,25) | 8/36 (0,22) | 34566/277374 (0,12) | 8/8 (1,00) | 0/12 |
| G-imp-3 | 8000 | eval | all | 18/79 (0,23) | 7/36 (0,19) | 26256/273810 (0,10) | 7/7 (1,00) | 0/12 |
| G-imp-5 | 8000 | eval | all | 18/79 (0,23) | 7/36 (0,19) | 26256/273810 (0,10) | 7/7 (1,00) | 0/12 |
| G-imp-10 | 8000 | eval | all | 18/79 (0,23) | 7/36 (0,19) | 26256/273810 (0,10) | 7/7 (1,00) | 0/12 |
| G-co-3 | 8000 | eval | all | 17/79 (0,22) | 7/36 (0,19) | 25452/268628 (0,09) | 7/7 (1,00) | 0/12 |
| G-co-5 | 8000 | eval | all | 16/79 (0,20) | 7/36 (0,19) | 30138/270919 (0,11) | 7/7 (1,00) | 0/12 |
| G-co-10 | 8000 | eval | all | 17/79 (0,22) | 7/36 (0,19) | 31001/272487 (0,11) | 7/7 (1,00) | 0/12 |
| G-both-3 | 8000 | eval | all | 17/79 (0,22) | 7/36 (0,19) | 25452/270627 (0,09) | 7/7 (1,00) | 0/12 |
| G-both-5 | 8000 | eval | all | 16/79 (0,20) | 7/36 (0,19) | 30138/272918 (0,11) | 7/7 (1,00) | 0/12 |
| G-both-10 | 8000 | eval | all | 17/79 (0,22) | 7/36 (0,19) | 31001/274486 (0,11) | 7/7 (1,00) | 0/12 |

### Trần mức tệp (tệp của nhãn có nằm trong tập ứng viên không; không phải recall block)
| Tập | Nhãn | Hạt giống | + import | + đồng thay đổi | + cả hai | Số tệp trung bình (hạt giống → cả hai) |
|---|---:|---|---|---|---|---|
| tune | 82 | 55/82 | 55/82 | 79/82 | 79/82 | 4.2 → 12.1 |
| eval | 79 | 54/79 | 54/79 | 78/79 | 78/79 | 4.2 → 12.2 |

- Chọn theo tune: `G-co-3` (recall-any 0.21); trên eval 0.22 so với B2 0.25, lợi -0.04 (cần ≥ 0.15).

## Thời gian và kích thước index (phụ thuộc máy, không kiểm)
- Máy: 18 CPU, CPython 3.15.2. Dựng nguội (snapshot đầu) 3.86 giây; làm mới ấm cùng snapshot không đổi 36.0 ms (chỉ đọc và băm); cập nhật tăng dần giữa hai snapshot xa nhau trong lịch sử (không phải một lần sửa) trung bình 4683.2 ms; một truy vấn + đóng gói trung bình 622.4 ms (BM25 stdlib).
- Index theo snapshot: 12–280 tệp, 1125–13698 block, 67883–882480 mục token-theo-trường.

## Quyết định
- Dừng P1/P2 theo D-852: đồ thị một bước không nâng recall-any đủ mức; giữ đường Explore, không mở pilot. (outcome `stop-p1`).
- Tốt nhất ở 8000/eval: baseline any 0.25, full 0.00; B any 0.25, full 0.22; mốc any ≥ 0.9, full ≥ 0.8, nguồn 100 %.
- Khoảng cách tới mốc của nhánh B tốt nhất: any 0.65, full 0.58.
- Tín hiệu `files:` (B2 so B1): giữ — tăng recall.
