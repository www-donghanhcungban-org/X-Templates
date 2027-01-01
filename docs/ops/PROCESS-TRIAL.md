# Diễn tập ghép quy trình D-983

T-5903 chạy ba cặp đối chứng trên cùng fixture, dữ liệu, Python và máy. Mỗi cặp so kiểm từng phần với kiểm xuyên bước. Hai lượt dùng bản sao mới, mỗi lượt chạy mốc sạch, đưa lỗi vào chỗ bàn giao, rồi lùi về bản sạch và chạy lại. Kết quả được giữ theo từng lượt. Thí nghiệm này tách khỏi sáu cặp D-980. [PLAN](../autopilot/PLAN-lean-quality-2026-12-26.md)

## Mẫu và cơ chế phát hiện

| Hành trình | Tình huống đưa lỗi | Phục hồi và kiểm lại |
|---|---|---|
| Site song ngữ | Giữ trang gốc, dữ liệu danh mục và đường dẫn qua lại vi/en. Bàn giao câu trả lời với liên kết trang giá cũ | Dùng lại nguồn canonical từ bản sạch. Dựng lại cache và đối chiếu nguồn với đường dẫn sau khi đổi locale |
| Thuê bao | Đăng ký dùng thử, trả tiền giả, đổi gói, xử lý yêu cầu hỗ trợ rồi hủy. Khi callback tới muộn và được phát lại, lớp ngoài vẫn cấp quyền cũ | Đọc lại quyền từ sổ đã hủy. Đối chiếu đúng hai khoản thu, không ghi khoản gia hạn |
| Dịch vụ nội bộ | Nhập dữ liệu SQLite, tra cứu và xuất JSON qua CLI. Lỗi giữa lượt khiến yêu cầu phải thử lại, sau đó tài khoản mất quyền. Lớp nối vẫn thực thi bằng quyền cũ | Chặn yêu cầu sau khi kiểm lại quyền. Đối chiếu số phiếu thực thi và đơn vị chi phí đều bằng 0. Lùi dấu phiên bản và đọc lại dữ liệu cũ |

## Kết quả đo

Mỗi hàng ghi kết quả theo thứ tự sạch / đưa lỗi / phục hồi. `đạt` là bộ kiểm chấp nhận đầu ra. `phát hiện` là bộ kiểm từ chối đầu ra có lỗi.

| Lượt | Hành trình | Kiểm từng phần | Kiểm xuyên bước |
|---:|---|---|---|
| 1 | Site song ngữ | đạt / lọt / đạt | đạt / phát hiện / đạt |
| 1 | Thuê bao | đạt / lọt / đạt | đạt / phát hiện / đạt |
| 1 | Dịch vụ nội bộ | đạt / lọt / đạt | đạt / phát hiện / đạt |
| 2 | Site song ngữ | đạt / lọt / đạt | đạt / phát hiện / đạt |
| 2 | Thuê bao | đạt / lọt / đạt | đạt / phát hiện / đạt |
| 2 | Dịch vụ nội bộ | đạt / lọt / đạt | đạt / phát hiện / đạt |

`python3 -m unittest tests.test_process_trial` exit 0. Bộ kiểm chạy 18 bản sao riêng, gồm 6 sạch, 6 có lỗi và 6 phục hồi. Kiểm từng phần lọt 6/6 lỗi bàn giao đã chủ đích đưa vào. Kiểm xuyên bước phát hiện 6/6 lỗi và cả 6 ca phục hồi đạt. Tỷ lệ chỉ mô tả đúng sáu lần thử lỗi đã chọn, chưa có mẫu độc lập hay phép đo hiệu quả thực địa.

## Kỳ quan sát

| Kỳ | Trạng thái | Bằng chứng |
|---|---|---|
| Ngày 7 | chưa tới kỳ | chưa có |
| Ngày 30 | chưa tới kỳ | chưa có |

Tổng chi phí trên tính năng đạt, thời gian giao, tỷ lệ mở lại và sự cố thực địa đều chưa xác định. Giữ phạm vi fixture và kết luận mở rộng ở mức chưa kết luận. Lượt này chưa dùng để nâng độ sâu của bất kỳ dự án đích nào.

## T-5904 · Quyết định theo kỳ

Ngày chạy mẫu là 26/12/2026. Hẹn đọc ngày 02/01 và 25/01/2027 cho mẫu này. Một lượt trên đích thật phải ghim lại mốc, tập mẫu và ngày bắt đầu của chính nó. Không thay ngày thực bằng ngày hẹn. Lưu riêng từng lần thất bại, chi phí, thời gian, sự cố, tỷ lệ mở lại, nợ và phiếu nghiệm thu. Không có số liệu thì giữ trống.

Kỳ 02/01/2027: đọc sớm ngày 01/01, chưa có số liệu, chưa kết luận (D-1049). Đọc tiếp ở kỳ 25/01.

Mốc gốc của mẫu là `63252e5399c964cea282c70036d6051fc3580726`. Nội dung `tests/fixtures/process` và `tests/test_process_trial.py` tại mốc `91d333a4` trên main tương đương với mốc gốc theo `git diff --exit-code`.

| Quy trình | Quyết định hiện tại | Điều kiện còn thiếu |
|---|---|---|
| Phạm vi, quyền và thiết kế T-5887…5891 | Giữ bộ kiểm cục bộ | Kiểm từng blueprint và quyền thực, đối soát miễn, kiểm lại nợ |
| Dữ liệu, phát hành và UI T-5892…5894 | Giữ thử nghiệm | Diễn tập trên đích, thử trình đọc màn hình và p95 toàn luồng |
| Phân phối T-5895…5898 | Chưa mở rộng | Dữ liệu từng kênh và liên kết trên thiết bị |
| Tăng trưởng, thuê bao và hỗ trợ T-5899…5901 | Chưa mở rộng | Đối soát hai kỳ và rủi ro dữ liệu, quyền, tiền |
| AI và tích hợp T-5902…5903 | Giữ fixture | Kiểm trên hệ đại diện, giới hạn và nợ DE |

Bộ kiểm chỉ xét tính đầy đủ của phiếu theo kỳ. Ngay cả khi đủ kỳ, quyết định còn cần đối chiếu [ma trận](PROCESS-DEPTH.md), [nợ](AUDIT-STATUS.md) và điều kiện D-980. Mốc dưới đây định danh cây chạy cặp thử trước khi bổ sung bộ kiểm kỳ.

<!-- outcome -->
```json
{
  "start": "2026-12-26",
  "revision": "63252e5399c964cea282c70036d6051fc3580726",
  "cohort": [
    {"case":"site","day":7,"ids":["baseline","candidate"]},
    {"case":"site","day":30,"ids":["baseline","candidate"]},
    {"case":"subscription","day":7,"ids":["baseline","candidate"]},
    {"case":"subscription","day":30,"ids":["baseline","candidate"]},
    {"case":"internal","day":7,"ids":["baseline","candidate"]},
    {"case":"internal","day":30,"ids":["baseline","candidate"]}
  ],
  "observations": [],
  "decision": "chưa kết luận"
}
```
