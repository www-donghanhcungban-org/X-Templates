# Chính sách L4 cho bản cài mới · D-1056

Ngày 02/01/2027, chủ dự án yêu cầu áp dụng L4 và tự gộp qua `pr next` ở khung và dự án đích.
Khung đã ở L4. Cần khớp mẫu với hồ sơ phiên mặc định, giữ `safe`, CI và quyền của kho đã cài.
Rủi ro lớn nhất là tự đổi chính sách khi nâng. Dùng kho tạm để so trước và sau khi cài lại.

- [x] `T-5992` Khi cài mới mặc định hoặc autonomous thì dùng L4 và steward, safe vẫn L1. Cài lại dự án L3 không tự nâng và doctor vẫn cảnh báo khi hồ sơ lệch. (files: scripts/install.py, framework/templates/xt.yaml, framework/11-autonomous-loop/stop-points-and-escalation.md, tests/test_install.py, tests/test_doctor.py, README.md, docs/adr/) — Gate: `python3 -m unittest tests.test_install.InstallPresetTest tests.test_doctor.DoctorFixTest tests.test_session_check`
