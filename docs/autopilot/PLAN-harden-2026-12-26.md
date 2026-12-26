# PLAN — Đồng bộ blueprint của khung 3.51.0

D-986 giữ quy mô S và bố cục tách tệp. Chỉ cập nhật hướng dẫn dọn nhánh theo ADR-0196 và thông tin bản ghép. Đối chiếu 65 MUST đã đạt, 5 miễn trừ và cảnh báo của doctor sau khi ghép. T-5904 vẫn theo lịch của PLAN lean-quality.

- [x] `T-5905` Ghép lại blueprint và kiểm bằng chứng MUST (cỡ S; files: BLUEPRINT.md, BLUEPRINT-BACKLOG.md) — Gate: `python3 scripts/xt.py blueprint-status BLUEPRINT.md --strict --run`
