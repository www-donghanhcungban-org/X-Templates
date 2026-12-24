# ADR-0193: Dự án đích giữ một tệp `xt.pyz` thay cho cây mã công cụ

- **Trạng thái:** Đã chấp nhận ngày 2026-12-25 theo D-968 của phiên chính (T-5852, phạm vi thu hẹp). Tuỳ chọn, mặc định không đổi.
- **Liên quan:** [ADR-0097](0097-versioned-tool-artifact-and-target-naming.md) (làm một phần của pha P5), [ADR-0187](0187-transactional-install.md) (cài theo
  giao dịch), [ADR-0190](0190-pinned-guard-bytecode.md) (băm ghim ở hook guard).

## Bối cảnh

Mỗi dự án đích nhận 51.308 dòng Python ở `.xtemplates/scripts/`. PR nâng khung vì thế có hàng nghìn dòng mã mà không ai ở dự án rà. ADR-0097 đã chọn hướng
một artefact có băm; `xt_pack.py` dựng được nó nhưng chưa có đường cài.

## Quyết định

1. `install.py --layout artifact` đặt mã công cụ vào một tệp `.xtemplates/scripts/xt.pyz`. `--layout tree` trả về cây mã. Không ghi cờ thì giữ layout đang
   dùng, lần cài đầu là `tree`.
2. **Đường gọi của khung không đổi.** Hook, CI, `dev-task.sh` và tài liệu vẫn gọi `python3 .xtemplates/scripts/xt.py …`; công cụ phụ khác xem Hệ quả. Tệp đó là tệp khởi động 41 dòng
   (`scripts/xt_launcher.py`); nâng bản chỉ đổi dòng ghim băm của nó.
3. **Kiểm băm ở mọi lần chạy.** Thiếu hoặc lệch thì in một câu nêu cách sửa và thoát 126, mã mà `dev-task.sh` hiểu là chặn. Không tìm mã ở chỗ khác. Đo được
   khoảng 2 mili giây mỗi lần, nên không có lý do bớt phép kiểm.
4. **Chín mô-đun ở lại trên đĩa** vì hook, adapter, workflow hoặc tài liệu chạy thẳng bằng đường dẫn, hoặc được các tệp đó nhập: danh sách `ON_DISK` ở
   `scripts/xt_layout.py`. Test dò lại nơi gọi trong hook, tài liệu và mọi tệp `--with-github` chép sang dự án. Khi chúng `import xt`, tệp khởi động kiểm băm rồi đưa ra `xt` trong artefact.
5. **Manifest ghi layout và băm mọi tệp công cụ** ở khoá `tool`, cho cả hai layout. Đổi layout chỉ xoá hay đè tệp còn đúng băm. Có tệp bị sửa, hoặc tệp
   riêng của dự án nằm đúng chỗ sắp đặt hay trong thư mục sắp bị thay, thì dừng trước khi ghi và nêu tên. Nâng cùng layout vẫn đè như trước, có nêu tên. Bản cài cũ chưa có băm thì so với khung đang cài; khác thì phải nâng một lần trước rồi mới đổi.
6. `doctor --drift` so thêm các tệp này: sửa thì liệt kê, mất thì đỏ.
7. **Layout `artifact` kèm `.xtemplates/scripts/.gitattributes` có một dòng `* -text`.** Repo khai `* text eol=crlf` thì git thêm ký tự xuống dòng vào cả
   `xt.pyz` lúc clone, làm lệch băm, và `git checkout` lặp lại đúng lỗi đó. Dòng này giữ nguyên từng byte của thư mục công cụ.
8. Manifest không ghi layout thì chỉ coi là `artifact` khi `xt.py` trên đĩa là tệp khởi động. Một `xt.pyz` sót lại sau khi cài lại bản cũ không tính.

## Phạm vi hẹp hơn P5 của ADR-0097

Chưa làm: đưa guard, hook và `dev-task.sh` vào artefact, đổi lệnh hook, thư mục tuỳ biến riêng, tên công cụ riêng. Vì vậy tiêu chí "không còn tệp mã nào của
khung" của ADR-0097 chưa đạt. Phần dễ làm kế tiếp là các mô-đun ở mục 4; guard và hook cần quyết định riêng vì chúng phải chặn được cả khi artefact hỏng.

## Hệ quả

| Đo ngày 2026-12-25 | `tree` | `artifact` |
|---|---|---|
| Dòng Python ở `.xtemplates/scripts/` | 51.308 | 4.836 |
| Số tệp ở đó | 112 | 26 |
| `xt.py loop status`, trung vị 10 lần | 558 ms | 562 ms |
| `xt_flow.py --json`, khi cây mã đã có bytecode của `xt.py` | 256 ms | 576 ms |
| `xt_progress.py --help`, như trên | 159 ms | 478 ms |
| Hook `post-tool-failure`, như trên | 698 ms | 1.020 ms |

- **Tệp chạy thẳng rồi `import xt` chậm hơn khoảng 320 mili giây** khi cây mã có sẵn `__pycache__/xt.*.pyc`, vì artefact luôn biên dịch lại `xt.py`. Bản vừa
  cài, bản vừa clone và lệnh thường ngày của khung không tạo tệp đó; khi thiếu nó, hai layout chậm như nhau. Không đặt sẵn bytecode vào artefact: nó khác nhau
  theo phiên bản Python, nên cùng nguồn không còn cho cùng băm và người rà không dựng lại để so được. Xét lại nếu độ trễ của hook thành vấn đề.
- Thử ngày 2026-12-25 trên một dự án mẫu và bản chép của hai dự án thật (một nâng từ 3.37.0, một chưa có khung): bảy lệnh chỉ đọc cho cùng đầu ra ở
  hai layout, sửa một byte của artefact thì thoát 126, chuyển về `tree` không để lại khác biệt nào. Hook guard vẫn chặn đẩy đè khi artefact hỏng.
- PR nâng khung có một tệp nhị phân mà người rà không đọc được. Nó dựng tất định từ nguồn: tải khung đúng thẻ rồi chạy
  `xt_pack.py verify` là kiểm được. Mỗi lần nâng thêm khoảng 2,6 MB (chưa nén) vào lịch sử git.
- Băm ghim bắt hỏng tệp và sửa nhầm. Nó không chặn người cố ý sửa cả artefact lẫn dòng ghim; `doctor --drift` sẽ liệt kê cả hai, còn quyền ghi thư mục này
  vẫn do git và người rà giữ.
- Công cụ phụ chưa ai gọi thẳng ở dự án (ví dụ `xt_toil.py`) không còn chạy được bằng đường dẫn ở layout này.

## Phương án đã loại

- **Tải artefact về bộ nhớ đệm ngoài repo:** cần mạng ở mọi máy và phiên cloud; guard chặn mọi lệnh khi tải lỗi.
- **Kiểm băm một lần mỗi phiên:** nhanh hơn 2 mili giây nhưng mở khoảng trống giữa hai lần kiểm.
- **Biến cả các tệp ở mục 4 thành tệp khởi động:** ít dòng hơn nữa, nhưng thêm một phép băm và một chỗ hỏng mới trên đường của hook và ô CPU. Để lại cho lát sau.
- **Bật mặc định ngay:** chưa có dự án thật nào dùng hằng ngày (T-5853).

**Đường lùi:** `install.py <dự-án> --layout tree`, hoặc `git revert` commit đổi layout. Bỏ hẳn: gỡ cờ, `xt_layout.py` và `xt_launcher.py`; dự án ở layout `tree`
không bị ảnh hưởng.
