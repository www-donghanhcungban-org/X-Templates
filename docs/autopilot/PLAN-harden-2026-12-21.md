# PLAN — Sửa lỗi rà độc lập sau 3.47.0

## Tóm tắt

Rà từ v3.47.0 đến d630c60e. Giữ nguyên cổng, kiểm tra ngoại tuyến. Không chạy dịch vụ tính phí. Tách ba lát theo phạm vi triển khai và kiểm thử.

## Việc

- [x] `T-5785` Chặn ảnh tham chiếu trùng, canvas trống có nền CSS, dữ liệu RGBA và ngưỡng sai. Đồng bộ hướng dẫn (files: framework/templates/ui-gates/, tests_e2e/, CHANGELOG.md) — Gate: `node --test tests_e2e/frame_metrics.test.mjs tests_e2e/verify_render.test.mjs`
- [ ] `T-5786` Kiểm đủ cấu hình định tuyến trong eval, sửa ba grader phủ định, mô tả mức khai và rủi ro vượt ngân sách (files: tests/, framework/templates/harness/, docs/ops/, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_model_tiers tests.test_skill_ablation_suite`
- [ ] `T-5787` Giới hạn ngoại lệ ba gói beta do Astro và trình biên dịch WASM ghim trong CMS, kiểm lockfile (files: docs/adr/, tests/test_packs.py, CHANGELOG.md) — Gate: `python3 -m unittest tests.test_packs`
