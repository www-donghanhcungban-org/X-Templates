# T-5990 · ui-design trước và sau #1610

Ngày 2027-01-02. Hai agent `sonnet`, mỗi agent một bản `SKILL.md` (trước là `dfb8e708~1`, sau là `main`), cùng
bốn đề. Agent chỉ đọc và kể lại sẽ làm gì. Một lượt mỗi bản, không dựng giao diện, nên đây chỉ đo đường gọi.

| Đề | Trước | Sau |
|---|---|---|
| Trang khách sạn Quiet Luxury | Đọc bảng ngành, phác 2–3 hướng | Thêm `style-and-motion.md`, giữ ý phong cách đã nêu |
| Sửa khoảng cách nút lọc | Chỉ sửa khoảng cách | Như trước |
| Chỉ nhận xét dashboard | Không sửa, agent tự suy ra vì skill không nêu nhánh này | Không sửa, theo câu "dừng trước khi sửa" |
| Không có brief | Suy từ repo, repo trống thì hỏi (agent tự suy) | Như trước |

Quyết định: **giữ đoạn #1610, không sửa thêm skill.** Đề chỉ nhận xét cho thấy đoạn đó có tác dụng dẫn đường,
đề sửa nhỏ không bị ảnh hưởng. Hai bản `.claude` và `.agents` được test giữ cùng đường gọi.

Chỗ hở ghi lại, chưa có ca lỗi nên chưa sửa:

- Skill không nói khi nào phải hỏi lại lúc thiếu brief. Cả hai lượt vẫn hỏi khi repo trống.
- Dòng "Khách sạn, nhà trọ" của `industry-taste.md` viết cho màn vận hành, ca thử Quiet Luxury viết cho cửa
  hàng. Trang giới thiệu khách sạn không có dòng khớp hẳn.

Đối chiếu ADR-0213: các skill `ui-system`, `ui-motion`, `ui-verify`, `ui-design` không ghi ngưỡng tương phản
bằng số, nên không có ngưỡng cũ để sửa.
