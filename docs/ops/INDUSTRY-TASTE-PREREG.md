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
