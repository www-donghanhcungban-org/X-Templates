# Phân loại mục 🟢 mở theo tác động (T-5983, 2027-01-01)

Nguồn là 255 dòng 🟢 mở của [sổ audit](AUDIT-STATUS.md), chia theo tác động (D-1040). Đây là đề xuất để chủ dự án
quyết. Sổ chưa đổi: không mục nào được đóng, gộp hay gia hạn.

Cách xếp dựa trên dòng tóm tắt trong sổ. Chưa tái hiện lại từng mục, nên mục đề xuất đóng phải được kiểm trước khi đóng.

| Nhóm | Số | Đề xuất |
|---|---|---|
| Đã có task | 14 | Giữ hạn của task |
| A. Chạm cài, nâng, lùi, quyền, guard, dữ liệu hoặc tiền | 104 | Giữ hạn |
| B. Đề xuất đóng | 11 | Chủ dự án quyết |
| B. Đề xuất gộp | 18 | Chủ dự án quyết |
| B. Đề xuất dời sau 27/03/2027 | 108 | Chủ dự án quyết |

## Đã có task

| Task | Số | ID (bỏ tiền tố AUD-) |
|---|---|---|
| T-5969 | 1 | CI-052 |
| T-5970 | 2 | TEST-167, TEST-169 |
| T-5971 | 2 | CI-017, HAR-105 |
| T-5972 | 1 | CODE-088 |
| T-5973 | 3 | TEST-1050, TEST-1051, DOC-353 |
| T-5974 | 1 | DOC-346 |
| T-5975, T-5976 | 3 | A11Y-001, A11Y-002, A11Y-003 |
| T-5760 | 1 | HAR-1067 |

## A. Giữ hạn

| Nhóm | Số | ID (bỏ tiền tố AUD-) |
|---|---|---|
| Guard, quyền, hook và quyền merge | 83 | SEC-995, SEC-025, SEC-043, SEC-050, SEC-070, SEC-090, SEC-101, SEC-110, SEC-111, SEC-113, SEC-131, SEC-146, SEC-150, SEC-159, SEC-161, SEC-162, SEC-166, SEC-167, SEC-171, SEC-172, SEC-173, SEC-185, SEC-187, SEC-194, SEC-227, SEC-228, SEC-282, SEC-283, SEC-293, SEC-538, SEC-576, SEC-584, SEC-617, SEC-627, SEC-631, SEC-784, SEC-788, SEC-789, SEC-794, SEC-798, SEC-809, SEC-853, SEC-891, SEC-980, SEC-983, SEC-991, SEC-993, SEC-998, SEC-1044, SEC-1057, PERF-009, XFEAT-012, XFEAT-022, CI-045, HAR-066, HAR-074, HAR-083, HAR-115, HAR-130, HAR-144, HAR-148, HAR-156, HAR-157, HAR-158, HAR-159, HAR-160, HAR-220, HAR-421, HAR-426, HAR-446, HAR-451, HAR-456, HAR-489, HAR-619, HAR-620, HAR-1002, HAR-1004, HAR-1031, HAR-1059, HAR-1062, HAR-1071, HAR-1074, HAR-1088 |
| Cài, nâng, lùi | 8 | HAR-439, HAR-1020, HAR-1021, HAR-1034, HAR-1087, CODE-031, CODE-107, DEP-042 |
| Dữ liệu, bí mật, tài khoản | 11 | DATA-003, DATA-004, DATA-005, XFEAT-067, CFG-009, SEC-104, SEC-147, SEC-148, SEC-184, SEC-618, ARCH-013 |
| Tiền và sổ chi phí | 2 | HAR-483, HAR-654 |

## B. Đề xuất đóng

| Lý do đề xuất đóng | Số | ID (bỏ tiền tố AUD-) |
|---|---|---|
| Số đo hoặc ghi chú, không phải lỗi cần sửa | 2 | DOC-250, TEST-172 |
| Đã bị quyết định sau thay thế (ADR-0110, trần dòng xt.py) | 3 | DOC-083, XFEAT-025, ARCH-008 |
| Bản ghi lịch sử đã ký hoặc đã lưu, không sửa lại | 3 | DOC-329, TEST-062, HAR-441 |
| Nghi ngờ hoặc lệch giả định, chiều an toàn | 3 | HAR-321, HAR-464, HAR-474 |

## B. Đề xuất gộp

| Đề xuất gộp thành một mục | Số | ID (bỏ tiền tố AUD-) |
|---|---|---|
| Test phụ thuộc tải hoặc môi trường | 3 | TEST-007, TEST-134, TEST-157 |
| Bằng chứng blueprint lệch chữ | 2 | HAR-089, HAR-104 |
| Phép đo perf trial | 4 | PERF-020, PERF-021, PERF-022, PERF-023 |
| Vệ sinh test của audit delta 3.35.0 | 4 | TEST-137, TEST-138, TEST-139, TEST-141 |
| Ứng dụng cục bộ xt app | 5 | ARCH-003, CODE-020, CODE-022, PERF-002, PERF-014 |

## B. Đề xuất dời sau 27/03/2027

| Tiền tố | Số | Mã số |
|---|---|---|
| ARCH | 2 | 012, 018 |
| CI | 4 | 010, 011, 025, 046 |
| CODE | 8 | 074, 075, 016, 021, 026, 029, 030, 047 |
| DEP | 2 | 008, 009 |
| DOC | 12 | 339, 052, 055, 059, 079, 082, 089, 128, 179, 327, 332, 359 |
| HAR | 53 | 599, 570, 575, 029, 045, 082, 084, 086, 090, 098, 109, 117, 129, 134, 140, 141, 145, 146, 150, 152, 153, 195, 370, 294, 295, 296, 297, 1003, 1007, 1010, 1011, 1014, 1015, 1016, 1018, 1024, 1025, 1029, 1030, 1032, 1035, 1036, 1051, 436, 450, 455, 472, 444, 482, 657, 1061, 1073, 1075 |
| PERF | 3 | 001, 030, 035 |
| SEC | 6 | 118, 120, 137, 140, 144, 1026 |
| TEST | 11 | 011, 029, 082, 126, 135, 128, 129, 131, 132, 151, 149 |
| XFEAT | 7 | 021, 029, 033, 034, 035, 044, 054 |
