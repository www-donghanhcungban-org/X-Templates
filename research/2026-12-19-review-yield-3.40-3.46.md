---
title: Số đo đợt rà độc lập ở cổng ký, 3.40.0 → 3.46.0 (ghi bù, T-5772)
kind: research
updated: 2026-12-19
---

# Số đo đợt rà độc lập ở cổng ký, 3.40.0 → 3.46.0

> Ghi bù cho mục §2d mới của mẫu GO-NO-GO ([`framework/templates/GO-NO-GO.md`](../framework/templates/GO-NO-GO.md)). Nguồn duy nhất: dòng "Rà độc lập …" và §4 của các `docs/ops/GO-NO-GO-*.md` đã ký, đọc ngày 2026-12-19 ở `origin/main` `6fb1b865`; không sửa các tệp đã ký. Nhãn bằng chứng: **repo tự ghi** (số do GO-NO-GO nêu) · **tự cộng** (tôi cộng tay từ các dòng đó) · **chưa đo** (GO-NO-GO không có số). Chi phí của từng đợt rà **chưa đo**: `docs/ops/COST-BASELINE.md` gán chi phí theo task/vai, không theo đợt rà.

## 1. Bảng theo bản phát hành

| Bản | Lượt rà (vai) | Xác nhận 🔴 / 🟠 / 🟢 | Bác | Bản sửa đã rà lại? | Phát hiện thêm khi rà lại bản sửa | Nhãn |
|---|---|---|---|---|---|---|
| 3.40.0 | không có rà độc lập thứ hai cho T-5336/T-5337 (D-780: không review từng PR; D-782: audit cuối pha) | chưa đo | chưa đo | chưa | chưa đo | repo tự ghi (§4) |
| 3.41.0 | GO-NO-GO không nêu lượt rà độc lập | chưa đo | chưa đo | chưa đo | chưa đo | chưa đo |
| 3.42.0 | rà lần hai diff các bản sửa `adfc4bc4..af79e6da` (`reviewer-alt` xhigh) | 0 / 1 / có (🟢 đã sửa ở #1256) | chưa đo | #1256 **chưa** rà riêng (có test hồi quy, đột biến, CI xanh) | 1 🟠 (lỗ tiền tố BOM UTF-16) | repo tự ghi |
| 3.43.0 | lát F trước merge; bản sửa lát F; lát E; bản sửa lát E (`reviewer-alt` xhigh) | 0 / 3 / có ở lát F+E trước sửa; xem dưới | chưa đo | có cho lát E và F; phần viết lại `motion` vòng hai (#1266) **chưa** rà riêng | 2 🟠 (AUD-HAR-1052 ở lát F; quy tắc lồng SCSS ở lát E) | repo tự ghi |
| 3.44.0 | delta `a187bea3`; `8b6fa2e0`; `4cb55806`; bản sửa `d4742719` (`reviewer-alt` xhigh, bản cuối `reviewer` high) | 1 / 6 / có qua lượt 1–2; lượt 3 và 4: 0 / 0 (1 🟠 có sẵn, 3 🟢 chấp nhận) | chưa đo | có (lượt 2, 3, 4) | 2 🟠 ở lượt 2 sau sửa lượt 1 | repo tự ghi |
| 3.45.0 | delta `837a0043` (#1292); bản sửa `f06197e7` (#1298) (`reviewer-alt` xhigh, `reviewer` high) | 0 / 1 / 7 (4 + 3 🟢, kể cả 1 nghi ngờ ở lượt 1) | chưa đo | có (lượt 2: 0 / 0) | 0 🟠 | repo tự ghi |
| 3.46.0 | delta `4611534d` (ba lô `reviewer-alt` xhigh) | 1 / 5 / 20 | chưa đo | luật guard mới (ADR-0173) **chưa** có lượt rà độc lập lần hai riêng (§4 mục 4) | chưa đo | repo tự ghi |

## 2. Cộng dồn (tự cộng, 3.42.0 → 3.46.0, chỉ các dòng có số)

- Lượt rà có số: 3.42.0 (1) + 3.43.0 (4) + 3.44.0 (4) + 3.45.0 (2) + 3.46.0 (1 lượt gồm 3 lô) = 12 lượt hoặc nhóm lượt.
- 🔴: 2 (3.44.0 một, 3.46.0 một), cả hai sửa trước ký. Không cộng tổng 🟠: các dòng của cùng một đợt không khử trùng được giữa lượt 1 và lượt sau, nên chỉ đọc số 🟠 theo từng dòng ở bảng §1.
- Phát hiện thêm **khi rà lại bản sửa**: 3.42.0 +1 🟠, 3.43.0 +2 🟠, 3.44.0 +2 🟠, 3.45.0 +0 🟠. Trong bốn bản có rà lại, ba bản ra thêm 🟠. Chưa có dữ liệu cho 3.46.0 vì bản sửa chưa được rà.

## 3. Điều số này cho phép và không cho phép kết luận

- **Cho phép:** rà lại bản sửa của phát hiện 🔴/🟠 thường ra thêm 🟠 (3 trong 4 bản có rà lại), nên luật "bản sửa đỏ không được review lại" (ADR-0062) và các bản sửa chưa rà ở 3.40.0, 3.42.0, 3.43.0 (phần `motion`) và 3.46.0 (luật guard) là chỗ rủi ro, không phải chỗ đã chứng minh an toàn.
- **Không cho phép:** kết luận tỉ lệ bắt lỗi, độ chính xác hay chi phí trên mỗi phát hiện. GO-NO-GO chỉ ghi phát hiện **được xác nhận**; số bị bác không được lưu từ sau báo cáo delta 2026-11-29 (68 ca "đã kiểm và bác" so với 39 phát hiện vào sổ, `docs/ops/AUDIT-REPORT-2026-11-29-delta.md`). Chỉ có Recall-không-Noise, đúng kiểu số Anthropic tự báo cáo ("gần 80 %" recall, không kèm precision). Mẫu nhỏ (6 bản, một chủ, một máy), cấu hình đổi giữa chừng (D-780 ngày 2026-12-10).
- **Việc kế tiếp:** điền §2d vào GO-NO-GO của bản sau (3.47.0) với đủ cột "Bác" và "Chi phí"; đó là phần còn thiếu, không thể ghi bù.
