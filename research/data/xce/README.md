# Bộ dữ liệu truy xuất mã XCE (T-5512)

Máy sinh, không sửa tay. Giao ước, định nghĩa nhãn, số đo và tiêu chí: [SPEC-context-retrieval](../../../docs/specs/SPEC-context-retrieval.md).

| Tệp | Nội dung | Ai đọc |
|---|---|---|
| `tasks.json` | 24 task lịch sử (8 `fix`, 8 `review`, 8 `ci`): `id`, `class`, `split` (`tune`/`eval`), `group`, `snapshot` (SHA trước thay đổi), `query` | bộ truy xuất (duy nhất tệp này) |
| `labels.json` | nhãn `any`/`full` (đường dẫn tương đối, symbol, khoảng byte/dòng, sha256, provenance), SHA commit sửa, luật chọn, số ứng viên đã xét và lý do loại | chỉ bộ chấm |
| `baseline.json` | A0/A1 ở 2k/8k/16k token ước tính, theo tập × lớp, tử/mẫu và macro | báo cáo |

Không chứa nội dung tệp mã. Tái lập và kiểm (cần lịch sử git đầy đủ, không gọi mạng):

```sh
python3 scripts/xt_eng/retrieval_eval.py manifest --upto 396d1dd166660ce9aae5999b0f797058610ae0e9
python3 scripts/xt_eng/retrieval_eval.py baseline --write
python3 scripts/xt_eng/retrieval_eval.py check
```
