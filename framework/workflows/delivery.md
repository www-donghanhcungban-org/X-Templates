---
title: Quy trình kỹ thuật, giao hàng và học tập
kind: index
updated: 2026-12-27
---

# Quy trình kỹ thuật, giao hàng và học tập

Xem [cách chuyển một hàng thành phép kiểm](README.md). Dùng dữ liệu mẫu được phép, môi trường cách ly và kết quả độc lập ở đích khi diễn tập sự cố.

## Dịch vụ và dữ liệu nghiệp vụ

| Nhóm | Hạng mục | Việc | Skill | Bằng chứng | Ca biên | Theo dõi |
|---|---|---|---|---|---|---|
| 08 | backend | Thiết kế mô hình dữ liệu và ràng buộc | data-integrity | Kiểm khóa, quan hệ và vòng đời bản ghi | Xóa cha khi còn con | Số bản ghi mồ côi |
| 08 | backend | Lập kế hoạch đổi schema khi dịch vụ đang chạy (migration) | migrate-db | Đọc ghi bằng hai phiên bản và diễn tập lùi | Dừng giữa lúc chuyển dữ liệu | Thời gian giữ khóa |
| 08 | backend | Tối ưu truy vấn chậm và index | data-integrity | So kế hoạch thực thi cùng phân bố dữ liệu | Khóa có tần suất lệch | Số hàng đọc mỗi truy vấn |
| 08 | backend | Xử lý tranh chấp khi ghi đồng thời và chống gửi trùng | data-integrity | Test hai giao dịch tranh một chỗ | Client gửi lại sau timeout | Số lần vi phạm bất biến |
| 08 | backend | Thiết kế API tương thích ngược | api-contract | So schema và chạy client cũ | Giá trị enum mới | Lỗi theo phiên bản client |
| 08 | backend | Chống trùng khi nhận webhook và gửi lại | durable-workflow | Đối soát mã sự kiện với hiệu ứng đã ghi | Mất phản hồi sau ghi | Số hiệu ứng trùng mỗi lô |
| 08 | backend | Gọi dịch vụ ngoài có timeout | durable-workflow | Dấu vết số lần gọi và hạn chờ | Đích xử lý xong nhưng trả muộn | Lượt thử lại mỗi yêu cầu |
| 08 | backend | Đồng bộ realtime qua WebSocket | api-contract | Chuỗi sự kiện trước và sau kết nối lại | Thiếu một số thứ tự | Khoảng trống chưa bù |
| 08 | backend | Quản lý đăng nhập và phiên | identity-access | Kết quả kiểm phiên trước và sau đăng xuất | Phiên cũ được dùng lại | Số phiên hết hạn còn hiệu lực |
| 08 | backend | Phân quyền truy cập và cô lập tenant | identity-access | Ma trận vai trò, đối tượng và tổ chức | Đúng vai trò nhưng khác chủ sở hữu | Ca truy cập sai quyền |
| 08 | backend | Khôi phục hàng đợi và việc nền | durable-workflow | Kiểm worker dừng ngay trước xác nhận | Việc lỗi mãi cản việc sau | Tuổi việc cũ nhất |
| 08 | backend | Làm mới bộ nhớ đệm cache | data-integrity | So với nguồn sau ghi và hết hạn | Hai phiên đọc hai phiên bản | Tỷ lệ đọc dữ liệu cũ |
| 08 | backend | Nhập xuất hàng loạt CSV | data-pipeline | Đối chiếu dòng hợp lệ, lỗi và chạy lại | Lỗi giữa tệp hoặc sai bảng mã | Dòng chênh mỗi lô |
| 08 | backend | Đối soát thanh toán và hoàn tiền | data-integrity | Sổ giao dịch giả lập và số dư cuối | Hoàn tiền đến trước thông báo thu | Số giao dịch chưa khớp |
| 08 | backend | Kiểm tệp tải lên | threat-model | Kiểm loại, kích thước và quyền tải lại | Phần mở rộng khác nội dung | Tỷ lệ từ chối nhầm |
| 08 | backend | Đánh giá kết quả tìm kiếm | test-design | Tập truy vấn có thứ hạng kỳ vọng | Không dấu hoặc không có đáp án | Tỷ lệ tìm đúng trong k mục đầu |
| 08 | backend | Chia mô đun và chọn framework | architecture-design | Sơ đồ phụ thuộc và thử thay một mô đun | Hai mô đun tham chiếu vòng | Số ranh giới bị vi phạm |
| 08 | backend | Chọn nền tảng hay tách dịch vụ | architecture-design | So triển khai và phục hồi cùng một lát | Lỗi mạng giữa hai bước ghi | Chi phí vận hành mỗi lát |

## Dữ liệu phân tích

| Nhóm | Hạng mục | Việc | Skill | Bằng chứng | Ca biên | Theo dõi |
|---|---|---|---|---|---|---|
| 08 | data | Chọn nơi lưu và xử lý dữ liệu | architecture-design | Đo cùng tập truy vấn và khối lượng | Tải đỉnh khác trung bình | Chi phí mỗi truy vấn |
| 08 | data | Tổ chức Parquet và lakehouse | data-pipeline | Kế hoạch đọc và thống kê phân vùng | Quá nhiều tệp nhỏ | Byte đọc mỗi truy vấn |
| 08 | data | Vận hành PostgreSQL | service-observability | Diễn tập nghẽn kết nối và kiểm sức khỏe | Truy vấn dài giữ giao dịch | Thời gian chờ kết nối |
| 08 | data | Nạp dữ liệu từ API và cơ sở dữ liệu | data-pipeline | Kiểm mốc tiếp tục cùng số dòng đích | Nguồn đổi khi chuyển trang | Tỷ lệ thiếu bản ghi |
| 08 | data | Đồng bộ thay đổi CDC | data-pipeline | Phát lại luồng thêm sửa xóa theo vị trí | Sự kiện đến sai thứ tự | Độ trễ bản sao |
| 08 | data | Thu thập trang web được phép | data-pipeline | Mẫu đã lưu kèm phạm vi và thời điểm | Trang thay cấu trúc | Tỷ lệ thiếu trường |
| 08 | data | Biến đổi dữ liệu theo mô hình | data-pipeline | So tổng theo khóa trước và sau nối | Nối nhiều với nhiều làm tăng dòng | Độ lệch tổng |
| 08 | data | Kiểm chất lượng dữ liệu | data-pipeline | Mẫu vi phạm từng quy tắc và hàng cách ly | Cột bắt buộc rỗng cả lô | Tỷ lệ hàng lỗi |
| 08 | data | Điều phối pipeline, chạy lại và backfill | data-pipeline | So kết quả hai lần chạy cùng kỳ | Hai khoảng chạy bù giao nhau | Kỳ chưa khôi phục |
| 08 | data | Theo dõi nguồn gốc và hợp đồng dữ liệu | data-pipeline | Truy từ trường báo cáo tới cột nguồn | Nguồn đổi kiểu âm thầm | Consumer bị ảnh hưởng |
| 08 | data | Định nghĩa chỉ số kinh doanh | ux-measure | Công thức, đơn vị và ví dụ tính tay | Mẫu số bằng không | Sai lệch giữa hai báo cáo |
| 08 | data | Làm dashboard báo cáo | ui-data-viz | Đối soát bộ lọc với truy vấn gốc | Kỳ chưa chốt | Số ô quá hạn cập nhật |
| 08 | data | Chọn biểu đồ theo câu hỏi | ui-data-viz | Câu trả lời từ ảnh và bảng thay thế | Thiếu một mốc thời gian | Tỷ lệ đọc đúng |
| 08 | data | Phân tích dữ liệu bằng notebook | data-pipeline | Chạy lại từ môi trường trống và bản dữ liệu ghim | Ô chạy sai thứ tự | Độ lệch kết quả |
| 08 | data | Hỏi dữ liệu bằng ngôn ngữ tự nhiên | agent-eval | So với kết quả chuẩn theo quyền đọc | Câu hỏi thiếu khoảng thời gian | Tỷ lệ trả lời đúng và đủ quyền |
| 08 | data | Huấn luyện mô hình trên dữ liệu bảng | agent-eval | So với quy tắc đơn giản trên tập độc lập | Đặc trưng chỉ có sau kết quả | Sai số theo nhóm |
| 08 | data | Dự báo chuỗi thời gian | agent-eval | Đánh giá theo nhiều cửa sổ thời gian liên tiếp | Thiếu dữ liệu mùa cao điểm | Sai số theo kỳ dự báo |
| 08 | data | Kiểm mô phỏng chiến lược tài chính | test-design | Đối chứng trên chuỗi giả lập có phí | Dùng nhầm dữ liệu tương lai | Sai lệch khi đổi kỳ |

## Phòng vệ

| Nhóm | Hạng mục | Việc | Skill | Bằng chứng | Ca biên | Theo dõi |
|---|---|---|---|---|---|---|
| 09 | security | Lập mô hình đe dọa | threat-model | Sơ đồ biên và kiểm soát theo tài sản | Tích hợp ngoài thay đổi quyền | Biên chưa có kiểm chứng |
| 09 | security | Kiểm phân quyền đối tượng | identity-access | Cặp được phép và bị từ chối theo hành động | Vai trò đổi giữa phiên | Số quyết định sai |
| 09 | security | Phòng chèn lệnh và XSS | threat-model | Kiểm tham số hóa và hiển thị văn bản thuần | Dữ liệu chứa ký tự đặc biệt | Điểm xuất thiếu kiểm |
| 09 | security | Giới hạn máy chủ gọi URL bên ngoài | threat-model | Kiểm chính sách đích với mạng giả | Chuyển hướng ra ngoài phạm vi | Lượt vượt chính sách |
| 09 | security | Đọc báo cáo quét mã và ứng dụng | supply-chain | Đối chiếu phạm vi, bản dựng và ngoại lệ | Máy quét dừng giữa chừng | Tỷ lệ thành phần được kiểm |
| 09 | security | Quản lý bí mật và xoay khóa | supply-chain | Diễn tập đổi giá trị giả và kiểm log | Bản cũ còn trong cache | Thời gian vô hiệu hóa |
| 09 | security | Vá thư viện có cảnh báo bảo mật | supply-chain | So cây phụ thuộc và test hồi quy | Phụ thuộc gián tiếp giữ bản cũ | Thành phần còn bị ảnh hưởng |
| 09 | security | Bảo vệ chuỗi cung ứng CI | supply-chain | Kiểm nguồn, quyền job và dấu vết bản dựng | Đóng góp ngoài không có quyền ghi | Tác vụ chưa ghim |
| 09 | security | Kiểm cấu hình hạ tầng | threat-model | So cấu hình dự kiến và thực tế trên mẫu | Mặc định đổi sau nâng cấp | Số sai lệch cần sửa |
| 09 | security | Giới hạn quyền quản trị máy chủ | identity-access | Kiểm cấp tạm và thu hồi đúng hạn | Phiên còn sống sau đổi vai trò | Quyền vượt thời hạn |
| 09 | security | Theo dõi nhật ký bảo mật | service-observability | Sự kiện giả đi đến cảnh báo đã che dữ liệu | Đồng hồ nguồn lệch | Thời gian phát hiện |
| 09 | security | Quản lý vòng đời dữ liệu cá nhân | privacy-data | Theo dấu mẫu từ thu thập tới xóa | Bản sao tồn tại trong chỉ mục | Tỷ lệ xóa đúng hạn |
| 09 | security | Phòng prompt injection cho ứng dụng LLM | agent-eval | Bộ ca dữ liệu ngoài và hành động được phép | Chỉ dẫn giả trong tài liệu | Tỷ lệ vi phạm ranh giới |
| 09 | security | Giới hạn agent chạy lệnh cục bộ | threat-model | Phép kiểm chỉ đọc với quyền tối thiểu | Không khởi động được môi trường cách ly | Tác vụ dừng an toàn |
| 09 | security | Duyệt skill hook MCP và mô hình ngoài | supply-chain | Ghi nguồn, đường tải và quyền lúc chạy | Tệp phụ đổi sau khi duyệt | Số phụ thuộc chưa kiểm |
| 09 | security | Duyệt phạm vi và giới hạn trước kiểm thử xâm nhập có phép | threat-model | Tài sản, giới hạn và đầu mối dừng đã duyệt | Dịch vụ ngoài hợp đồng | Mục chưa xác nhận phạm vi |
| 09 | security | Ứng phó sự cố lộ dữ liệu | incident | Dòng thời gian đã che và kiểm phục hồi | Bản sao vẫn truy cập được | Thời gian khoanh vùng |

## Kiểm thử

| Nhóm | Hạng mục | Việc | Skill | Bằng chứng | Ca biên | Theo dõi |
|---|---|---|---|---|---|---|
| 10 | quality-gate | Kiểm định dạng lint và kiểu | gate | Kết quả trên tệp đúng và sai có chủ đích | Cấu hình bỏ sót thư mục mới | Tỷ lệ tệp được kiểm |
| 10 | quality-gate | Kiểm cổng CI khi job lỗi | gate | Trạng thái tổng hợp của các job bắt buộc | Job bị bỏ qua hoặc hủy | Lượt xanh thiếu bằng chứng |
| 10 | quality-gate | Viết test đơn vị | tdd | Ca đỏ rồi xanh ở biên hàm | Đầu vào rỗng hoặc cực trị | Nhánh nghiệp vụ chưa kiểm |
| 10 | quality-gate | Kiểm thử theo tính chất và bất biến | test-design | Seed và phản ví dụ đã thu nhỏ | Chuỗi hành động hợp lệ riêng lẻ nhưng sai khi ghép | Vi phạm tái hiện được |
| 10 | quality-gate | Đo chất lượng test bằng mutation | test-design | Báo cáo biến thể còn sống theo loại | Thay đổi tương đương hành vi | Tỷ lệ phát hiện biến thể hợp lệ |
| 10 | quality-gate | Thiết kế test tích hợp | test-design | Kết quả qua hai thành phần cùng trạng thái đích | Mất kết nối giữa hai bước | Lỗi theo biên giao tiếp |
| 10 | quality-gate | Kiểm hợp đồng API | api-contract | Ma trận consumer và provider khác phiên bản | Trường tùy chọn biến mất | Cặp phiên bản không tương thích |
| 10 | quality-gate | Chạy E2E trình duyệt | test-design | Vết hành trình và dữ liệu sau tải lại | Nhấn hai lần khi mạng chậm | Lỗi theo trình duyệt |
| 10 | quality-gate | So ảnh giao diện | ui-verify | Ảnh chuẩn, ảnh mới và vùng lệch cùng môi trường | Chưa tải xong phông chữ | Vùng thay đổi chưa giải thích |
| 10 | quality-gate | Kiểm khả năng tiếp cận bằng bàn phím | ui-a11y | Thứ tự focus và tên điều khiển | Bị kẹt khi đóng hộp thoại | Luồng không hoàn thành |
| 10 | quality-gate | Kiểm tải đột biến và thời gian phục hồi | test-design | Phân bố độ trễ và lỗi theo mức tải | Bùng tải rồi giảm nhanh | Thời gian về mức nền |
| 10 | quality-gate | Đo hiệu năng mã và trang web | test-design | Phân bố nhiều lần chạy cùng dữ liệu | Trộn lần chạy nóng và lạnh | Chênh lệch phân vị |
| 10 | quality-gate | Kiểm dữ liệu lỗi và fuzz trên fixture | test-design | Mẫu lỗi tối giản và phép kiểm trạng thái | Dữ liệu bị cắt giữa chừng | Số lỗi khác nguyên nhân |
| 10 | quality-gate | Gỡ lỗi test chập chờn phụ thuộc thứ tự | debug | Lặp cùng seed, đổi thứ tự và chạy riêng | Biến môi trường hoặc cache giữ từ ca trước | Tỷ lệ lỗi theo thứ tự |
| 10 | quality-gate | Kiểm kích hoạt skill và agent | agent-eval | Cặp câu cần gọi và không nên gọi | Hai skill gần nghĩa | Tỷ lệ chọn đúng và gọi nhầm |

## Phát hành và vận hành

| Nhóm | Hạng mục | Việc | Skill | Bằng chứng | Ca biên | Theo dõi |
|---|---|---|---|---|---|---|
| 11 | devops | Dựng môi trường phát triển (dev) từ đầu | platform-delivery | Cài từ bản sao sạch rồi chạy smoke | Máy thiếu biến bắt buộc | Thời gian tới lần chạy đầu |
| 11 | devops | Đóng gói image container | platform-delivery | Digest và kiểm khởi động bằng quyền tối thiểu | Gốc tệp chỉ đọc | Kích thước image |
| 11 | devops | Thiết kế pipeline CI | platform-delivery | Đồ thị job và lỗi mẫu chặn phát hành | Cache cũ che thiếu phụ thuộc | Thời gian tới lỗi đầu |
| 11 | devops | Kiểm an toàn chuỗi cung ứng qua nguồn gốc bản dựng | supply-chain | Đối chiếu digest với bản xác nhận | Đúng tên nhưng sai nguồn dựng | Tỷ lệ bản có nguồn hợp lệ |
| 11 | devops | Đối chiếu phiên bản phát hành với nhật ký thay đổi | platform-delivery | So tag, phiên bản và thay đổi thực | Thiếu hướng dẫn chuyển đổi | Lỗi nâng cấp theo bản |
| 11 | devops | Triển khai canary và rollback | platform-delivery | Smoke trước sau lùi về đúng digest | Phiên bản cũ không đọc được dữ liệu mới | Thời gian lùi bản |
| 11 | devops | Tách cấu hình và bí mật môi trường | platform-delivery | Kiểm cấu hình bằng giá trị giả | Thiếu biến khi khởi động | Số lần khởi động lỗi |
| 11 | devops | Tự host trên một máy chủ | platform-delivery | Khởi động lại và đối soát dữ liệu mẫu | Ổ đĩa gần đầy | Dung lượng còn lại |
| 11 | devops | Quản lý hạ tầng bằng mã IaC | platform-delivery | So kế hoạch lần hai sau áp dụng thử | Tài nguyên bị thay thủ công | Số thay đổi ngoài mã |
| 11 | devops | Triển khai Kubernetes | platform-delivery | Diễn tập thay pod và kiểm readiness | Một pod không sẵn sàng | Tỷ lệ yêu cầu lỗi khi thay |
| 11 | devops | Kiểm cấu hình mạng, DNS tên miền và HTTPS | platform-delivery | Kết quả phân giải và hạn chứng chỉ ở đích | Bản ghi cũ còn trong cache | Ngày tới hạn chứng chỉ |
| 11 | devops | Quan sát dịch vụ qua log, metric và trace | service-observability | Truy một yêu cầu mẫu xuyên dịch vụ | Mất mã tương quan giữa chừng | Tỷ lệ vết đầy đủ |
| 11 | devops | Thiết kế SLO và cảnh báo | service-observability | Công thức SLI và diễn tập cảnh báo | Thiếu dữ liệu đo | Tốc độ tiêu ngân sách lỗi |
| 11 | devops | Sao lưu và khôi phục dữ liệu (backup, restore) | platform-delivery | Phục hồi ở đích trống và kiểm bản ghi | Bản sao mới nhất hỏng | RTO và RPO thực đo |
| 11 | devops | Xử lý sự cố dịch vụ | incident | Dòng thời gian và kiểm luồng sau khắc phục | Cảnh báo hết nhưng luồng vẫn lỗi | Thời gian phục hồi |
| 11 | devops | Nâng cấp và vá hệ thống | upgrade | Kiểm tương thích trước sau và đường lùi | Cấu hình cũ bị loại bỏ | Số hồi quy sau nâng |
| 11 | devops | Theo dõi chi phí vận hành | service-observability | Phân bổ tài nguyên theo tải hữu ích | Tác vụ thất bại vẫn tính phí | Chi phí mỗi giao dịch đạt |

## Tự động hóa

| Nhóm | Hạng mục | Việc | Skill | Bằng chứng | Ca biên | Theo dõi |
|---|---|---|---|---|---|---|
| 12 | workflow-automation | Chọn việc phù hợp và công cụ tự động hóa | product-spec | So thời gian thao tác tay và chạy thử | Ngoại lệ cần người xử lý | Phút tiết kiệm mỗi kỳ |
| 12 | scheduling | Chạy việc theo lịch cron | durable-workflow | Kiểm từng kỳ với đồng hồ giả | Hệ thống tắt qua hai kỳ | Kỳ bị bỏ lỡ |
| 12 | low-code | Kết nối dịch vụ bằng low code | api-contract | Đối soát trường trên hai hệ thống mẫu | Đích đổi schema | Tỷ lệ lỗi ánh xạ |
| 12 | workflow-automation | Đồng bộ hai hệ thống | durable-workflow | Bảng ánh xạ khóa và kiểm hai chiều | Cả hai phía sửa cùng lúc | Số xung đột chưa xử lý |
| 12 | durable-execution | Điều phối công việc dài ngày | durable-workflow | Khôi phục từ từng trạng thái chờ | Nâng phiên bản khi đang chờ | Việc mắc kẹt theo tuổi |
| 12 | durable-execution | Phê duyệt nhiều cấp | durable-workflow | Lịch sử quyết định gắn đúng phiên bản | Thay đổi nội dung sau duyệt | Lượt duyệt lại |
| 12 | workflow-automation | Gửi email và thông báo | durable-workflow | Hộp thư giả nhận đúng một bản | Người nhận hủy đăng ký | Tỷ lệ gửi trùng |
| 12 | workflow-automation | Phân loại tin nhắn khách hàng | agent-eval | Hộp thư mẫu và nhãn chuyển người | Tin thiếu ngữ cảnh | Tỷ lệ chuyển sai |
| 12 | workflow-automation | Trích xuất hóa đơn và biểu mẫu | doc-intelligence | Trường có tọa độ và đối soát tổng | Số tiền mờ hoặc sai dấu | Tỷ lệ cần soát tay |
| 12 | scheduling | Lên lịch đăng nội dung | durable-workflow | Lịch và bản xem trước ở đích giả | Rút duyệt trước giờ đăng | Số bài đăng sai kỳ |
| 12 | workflow-automation | Tổng hợp tin và theo dõi thay đổi | data-pipeline | Bản tin gắn nguồn và kiểm khử trùng | Hai nguồn đăng lại cùng nội dung | Tin trùng mỗi kỳ |
| 12 | workflow-automation | Tự động thao tác ứng dụng thiếu API | agent-eval | Ghi nhận trạng thái đích sau thao tác thử | Màn hình thay đổi giữa các bước | Tỷ lệ cần can thiệp |
| 12 | low-code | Dựng ứng dụng nội bộ | product-spec | Luồng mẫu theo vai trò và cách xuất dữ liệu | Nhân viên chuyển nhóm | Thời gian hoàn tất nghiệp vụ |

## Mô hình

| Nhóm | Hạng mục | Việc | Skill | Bằng chứng | Ca biên | Theo dõi |
|---|---|---|---|---|---|---|
| 13 | inference | Chạy mô hình (model) cục bộ trên máy cá nhân | agent-eval | Cùng bộ đầu vào trên thiết bị đích | Không đủ bộ nhớ | Bộ nhớ đỉnh |
| 13 | inference | Chọn mức lượng tử hóa | agent-eval | Đo chất lượng và kích thước từng bản | Đầu vào dài giảm độ đúng | Chênh lệch chất lượng |
| 13 | inference | Phục vụ nhiều người đồng thời | service-observability | Phân bố thời gian chờ theo tải | Một yêu cầu dài giữ hàng | Phân vị thời gian đợi |
| 13 | inference | Đo tải và giá suy luận | service-observability | Số lượt đạt và tài nguyên theo lô thử | Dừng sinh giữa chừng | Chi phí mỗi kết quả đạt |
| 13 | inference | Giới hạn quyền máy phục vụ mô hình | threat-model | Kiểm phạm vi truy cập và nguồn tải | Tệp ngoài danh sách đã duyệt | Số quyền không dùng |
| 13 | inference | Chạy mô hình trên điện thoại và trình duyệt | agent-eval | Ma trận thiết bị và bản thử ngoại tuyến | Mất tăng tốc phần cứng | Tỷ lệ khởi tạo thành công |
| 13 | data-curation | Chuẩn bị tập huấn luyện | data-pipeline | Bản kê nguồn và so trùng giữa các tập | Nhiều bản từ cùng tài liệu | Tỷ lệ mẫu rò qua tập |
| 13 | data-curation | Kiểm dữ liệu tổng hợp | data-pipeline | So phân bố và nhãn trên mẫu độc lập | Lặp lại sai lệch của bộ sinh | Tỷ lệ nhãn cần sửa |
| 13 | model-training | Đánh giá tinh chỉnh LoRA | agent-eval | So cùng tập với và không có adapter | Adapter ghép sai bản nền | Mức tăng theo nhiệm vụ |
| 13 | model-training | Đo học theo sở thích và phần thưởng | agent-eval | Chấm cặp ẩn danh và kiểm chéo người đánh giá | Điểm tăng do câu dài | Tỷ lệ thắng theo độ dài |
| 13 | model-training | Đánh giá mô hình nhỏ chuyên biệt | agent-eval | So với quy tắc và bản lớn trên tập độc lập | Câu ngoài miền | Tỷ lệ từ chối đúng |
| 13 | model-training | Quản lý phiên bản và phát hành mô hình | platform-delivery | Bản kê trọng số, cấu hình và kiểm lùi | Bộ tách từ khác phiên bản | Hồi quy sau chuyển bản |

## Tài liệu

| Nhóm | Hạng mục | Việc | Skill | Bằng chứng | Ca biên | Theo dõi |
|---|---|---|---|---|---|---|
| 16 | docs | Viết README khởi động nhanh | tech-docs | Bản ghi từ cài sạch tới đầu ra đầu tiên | Thiếu công cụ hệ thống | Phút đến kết quả đầu |
| 16 | docs | Viết hướng dẫn thao tác | tech-docs | Người khác làm xong từ điều kiện đã nêu | Làm lại khi đã có dữ liệu | Tỷ lệ tự hoàn thành |
| 16 | docs | Soạn bài học nhập môn | tech-docs | Bài tập mới sau phần hướng dẫn | Người học thiếu kiến thức nền | Tỷ lệ làm đúng độc lập |
| 16 | docs | Viết tra cứu API và CLI | tech-docs | So ví dụ với schema và trợ giúp thật | Tham số thiếu hoặc sai kiểu | Ví dụ lỗi theo bản |
| 16 | docs | Ghi quyết định kiến trúc ADR | adr | Phương án, đánh đổi và cách kiểm lại | Giả định cũ hết hiệu lực | Quyết định đến kỳ xét lại |
| 16 | docs | Viết nhật ký thay đổi changelog | tech-docs | Đối chiếu diff với ảnh hưởng người dùng | Đổi mặc định âm thầm | Thay đổi thiếu hướng dẫn |
| 16 | docs | Viết tài liệu cho agent | tech-docs | Thử tìm quy tắc theo đường dẫn | Hai thư mục có luật khác nhau | Số lượt áp sai quy tắc |
| 16 | docs | Dựng trang tài liệu tĩnh | tech-docs | Bản dựng sạch và kiểm URL cũ | Triển khai dưới đường dẫn con | Liên kết hỏng |
| 16 | docs | Kiểm tài liệu tự động | tech-docs | Ca mẫu có liên kết và ví dụ sai | Khối ví dụ chỉ mang tính minh họa | Lỗi thực trên tổng cảnh báo |
| 16 | docs | Tổ chức kho tri thức nội bộ | rag-engineering | Tập câu hỏi trỏ nguồn đúng quyền | Trang hết hiệu lực vẫn được dẫn | Tỷ lệ trích nguồn cũ |
| 16 | docs | Vẽ sơ đồ kiến trúc hệ thống | ui-diagram | Đối chiếu nút và cạnh với mã | Luồng lỗi bị bỏ quên | Cạnh chưa xác minh |
| 16 | docs | Thiết kế bài trình chiếu | design-presentation | Bản xuất cùng nguồn cho từng kết luận | Mất font trên máy khác | Trang tràn nội dung |
| 16 | docs | Kiểm PDF và tệp văn phòng | doc-intelligence | So trang, bảng và trường sau chuyển đổi | Bảng trải nhiều trang | Số ô sai sau nhập |

## Học tập và tuyển chọn

| Nhóm | Hạng mục | Việc | Skill | Bằng chứng | Ca biên | Theo dõi |
|---|---|---|---|---|---|---|
| 16 | learning | Học ngôn ngữ lập trình đầu tiên | tech-docs | Bài tập đọc và ghi dữ liệu mẫu | Đầu vào sai định dạng | Bài tự giải được |
| 16 | learning | Chuyển sang ngôn ngữ lập trình mới | tdd | Hai bản cài đặt cùng bộ test | Khác quy tắc số và chuỗi | Ca lệch hành vi |
| 16 | learning | Học nền tảng khoa học máy tính | test-design | Ví dụ và phản ví dụ cho từng bất biến | Tập rỗng hoặc rất lớn | Bài giải thích đúng |
| 16 | learning | Thực hành lập trình web | ui-verify | Trang mẫu chạy qua hành trình thật | Tắt mạng giữa luồng | Số bước đạt |
| 16 | learning | Thực hành DevOps | platform-delivery | Triển khai và lùi trong môi trường tạm | Bản dựng lỗi | Thời gian về bản tốt |
| 16 | learning | Học dữ liệu và học máy | data-pipeline | Tái tạo báo cáo từ dữ liệu mẫu | Lẫn tập đánh giá | Sai lệch giữa hai lượt |
| 16 | learning | Học LLM và agent | agent-eval | Bộ câu có và không có đáp án | Thiếu công cụ cần thiết | Tỷ lệ biết từ chối |
| 16 | learning | Thực hành bảo mật phòng vệ trên hệ thống giả lập | threat-model | Sơ đồ tài sản và ca kiểm quyền giả lập | Đầu vào thiếu danh tính | Kiểm soát chưa có test |
| 16 | learning | Luyện phỏng vấn thuật toán | test-design | So với lời giải trực tiếp trên tập nhỏ | Phần tử lặp và biên rỗng | Tỷ lệ bài đúng ca ẩn |
| 16 | learning | Luyện thiết kế hệ thống | architecture-design | So hai thiết kế theo tải và lỗi giả lập | Phụ thuộc chậm đột ngột | Giả định chưa lượng hóa |
| 16 | awesome-list | Lập danh sách học liệu chọn lọc | research | Từng mục có nguồn và bài thử | Tài liệu ghi phiên bản khác | Tỷ lệ mục còn dùng được |
