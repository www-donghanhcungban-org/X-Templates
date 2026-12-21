# Ablation có/không skill — lượt thử thu nhỏ (T-5778, D-919)

> Đo ngày 2026-12-21 bằng `claude plugin eval` (`--ablation with-without --runs 3`), do chủ dự án chạy trên máy của họ; bộ ca ở
> [`tests/fixtures/evaluation/skill-ablation/`](../../tests/fixtures/evaluation/skill-ablation/README.md). Đây là **lượt thử 3 skill,
> mỗi skill một ca, ba lượt mỗi nhánh**, không phải ablation 41 skill của T-5778 gốc. Chi phí thật công cụ báo: **1,67 USD**, 513 giây
> (trần cứng `--max-cost-usd 5`, không bị cắt: `partial: false`). Nhật ký: một lượt dò một ca trước đó 0,24 USD.

## Kết quả (điểm 0–1: tỉ lệ grader tính điểm đạt; Δ = có skill − không skill)

| Ca (skill) | Có skill | Không skill | Δ | Grader tính điểm |
|---|---|---|---|---|
| `adr-postgres` (`adr`) | 1,00 | 0,33 | +0,67 | `sections`, `factors` (khớp chữ mẫu), `quality` (giám khảo) |
| `debug-total-even` (`debug`) | 1,00 | 0,67 | +0,33 | `root-cause`, `process` (giám khảo) |
| `tdd-slugify` (`tdd`) | 0,67 | 0,50 | +0,17 | `final-correct`, `red-first` (giám khảo) |

Δ trung bình +0,39; 2/3 ca đạt ngưỡng 1,0 ở nhánh có skill.

## Đọc đúng (không kết luận quá mức)

- **Mỗi ô chỉ có 3 lượt, mỗi ca một prompt:** khoảng dao động rộng; không xếp hạng skill, không dùng làm mục tiêu hay ngưỡng.
- **`adr` (+0,67) chủ yếu là tuân thủ định dạng:** hai grader khớp đúng chữ mẫu của khung ("Yếu tố quyết định", "Phương án đã xét"); phần nội dung (`quality`) cả hai nhánh đều đạt 3/3. Đo được rằng skill làm model theo mẫu của khung, chưa đo được rằng quyết định tốt hơn.
- **`debug`: skill không được gọi ở cả 3 lượt có skill** (`skill-fired` sai 3/3) nhưng nhánh có plugin vẫn hơn (`process` đạt 3/3 so với 2/3). Δ này **không** thể quy cho việc chạy skill; có thể do mô tả skill nằm trong ngữ cảnh, hoặc do dao động (n=3). Hệ quả thực tế: prompt tự nhiên không tự kích hoạt `debug`.
- **`tdd` (+0,17):** skill được gọi 2/3 lượt; `red-first` đạt 1/3 ở nhánh có skill, 0/3 ở nhánh không. Chênh lệch nhỏ hơn dao động có thể có.
- Grader `tool_used: Skill` là chỉ báo, không tính điểm khi so có/không (do công cụ quy định).
- Giám khảo là model nhẹ mặc định của công cụ; chưa hiệu chuẩn giám khảo với chấm tay.

## Việc còn lại của T-5778

- Ba skill này chỉ là mẫu; 38 skill còn lại chưa có ca. Chi phí theo số thật: khoảng 0,56 USD mỗi skill (3 lượt × 2 nhánh); 41 skill khoảng 23 USD nếu ca nhẹ như ba ca này, dưới trần 50 USD (D-913), **với điều kiện** có ca đủ tốt cho từng skill (việc chính là soạn ca và grader, không phải tiền).
- Ca `debug` nên đổi để skill thật sự được gọi (hoặc ghi rõ đó là kết quả: không tự kích hoạt) trước khi mở rộng.
- Mở rộng chỉ làm khi chủ dự án chạy lệnh (phiên agent không đăng nhập `claude`).
