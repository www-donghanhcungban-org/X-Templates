# Bài thử biểu mẫu

Mẫu dùng giả định người dùng cần gửi yêu cầu. Nội dung, màu và giá trị token chỉ phục vụ thử kỹ thuật. Chạy máy chủ tĩnh cục bộ để mở `index.html`. `state.js` là mô hình không gửi dữ liệu thật, giá trị phiên bản trên trang được cố định. Ca bộ nhớ cũ được chạy trực tiếp qua hàm `submit`.

Ngày 26/12/2026 chạy `browser.cjs` trên Chromium headless 159.0.8154.6, viewport 375×812 và 1440×900. Các bước Tab, Enter, focus sau lỗi, vai trò và tên textbox, thông báo lỗi, mất mạng và giữ dữ liệu đạt. Kiểm phiên bản cũ gọi thẳng hàm trạng thái, vì trang mẫu chưa có server hay cơ chế làm mới phiên bản.

Trên cùng máy, 30 lần gửi đồng bộ mỗi viewport, p95 đo thời gian xử lý `requestSubmit()` lần lượt khoảng 0,2 ms và 0,3 ms. Đây không phải p95 mạng, thời gian server hay độ trễ người dùng thực tế, không đặt ngưỡng từ số đo này. Chưa chạy người dùng thật hoặc trình đọc màn hình. Truy vấn role và accessible name của Playwright không chứng minh trải nghiệm trình đọc màn hình. `browser.cjs` cần Playwright và Chromium tương thích cài sẵn, truyền `XT_PLAYWRIGHT_MODULE` trỏ tới `package.json` của Playwright. Gate Python mặc định chỉ kiểm mô hình và không chạy trình duyệt.
