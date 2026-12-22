# Tiêu chí chốt trước: gu và chuyển động theo ngành (ADR-0179)

Chốt ngày 23/12/2026, trước lượt dựng đầu tiên. Sau đó không sửa đề, lời giao hay ngưỡng. Lượt hỏng vì công cụ thì ghi lại,
chạy lại và tính chi phí cả hai lần.

- **Đề:** 12 ngành, mỗi ngành một màn: bếp, thi công, trung tâm đào tạo, nhân sự, giá vàng, mạng xã hội, học tập, thời trang,
  đặt món, trẻ em, SaaS, dịch vụ công. Khách sạn đã dùng để chỉnh cách làm nên không tính.
- **Nhánh A:** `/ui-design` ở `59a26e5`. **Nhánh B:** `/ui-design` của ADR-0179: dòng ngành, ba hướng, một lượt chọn độc lập,
  một lượt sửa, chuyển động riêng. Cùng đề, dữ liệu, model dựng, phông có sẵn và cổng máy.
- **Chấm:** đổi tên ngẫu nhiên. Một agent độc lập chọn trên ảnh tĩnh và ba khung của thao tác chính. Người đánh giá chọn
  trên trang chạy được, không thấy lựa chọn của agent.
- **Quyết định theo người đánh giá:** B thắng từ 10/12 thì giữ. 8–9 thì thêm đề. Dưới 8 thì bỏ bước ba hướng, giữ bảng ngành
  làm tham khảo. Kết quả của agent chỉ để đối chiếu.
- **Cổng cứng:** bản nào còn vi phạm axe hoặc tràn ngang, hoặc thao tác chính không chạy, thì thua đề đó.
- **Chi phí:** dừng ở 100 USD ước tính theo giá niêm yết.

Giới hạn biết trước: một màn mỗi ngành, một người đánh giá, agent dựng và agent chọn cùng hãng model, trình bày không có
ảnh chụp thật.

## Nhật ký

- 23/12/2026: dựng xong 24 bản, không lượt nào phải chạy lại. Cả 24 qua cổng máy ở 1280 và 375. Đo thêm 320 thì một bản bị cắt chữ;
  bề rộng này không có trong đề nên không tính là thua.
- Agent đã so mù 12 cặp trên ảnh. Kết quả từng ngành giữ kín tới khi người đánh giá chấm xong.
- Không dùng được ảnh tham chiếu ngoài: công cụ tìm ảnh chỉ trả tiêu đề cho agent, nên nhánh B dựa vào dòng ngành thay cho 4–7 mẫu.
- Chi phí USD không đo được vì không có bản ghi lượt gọi; ước tính khoảng 30 USD theo giá niêm yết.
- Sau khi dựng xong mới sửa `industry-taste.md`: thêm 320 px, nút chính ở màn đầu, vật chạy không che số.

## Kết quả, giải mù 23/12/2026

| Ngành | Bản 1 là | Người đánh giá chọn | Agent chọn |
|---|---|---|---|
| Bếp | A | A | B |
| Thi công | A | A | B |
| Trung tâm đào tạo | A | B | B |
| Nhân sự | B | B | B |
| Giá vàng | A | A | B |
| Mạng xã hội | A | B | B |
| Học tập | B | A | B |
| Thời trang | A | B | B |
| Đặt món | A | B | B |
| Trẻ em | B | B | B |
| SaaS | A | A | B |
| Dịch vụ công | B | A | B |

- **B thắng 6/12, dưới 8: bỏ bước ba hướng, giữ bảng ngành làm tham khảo** (ADR-0179).
- Agent chọn B cả 12 lần nên chỉ trùng người 6/12. Agent chấm cùng tiêu chí và cùng hãng model với agent đã chọn hướng, nên thiên về B.
- Người đánh giá không ghi lý do, nên không biết vì sao A thắng ở sáu ngành. Mẫu quá nhỏ để kết luận theo nhóm ngành.
