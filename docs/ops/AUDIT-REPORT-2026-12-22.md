# Rà soát X-Templates ngày 22/12/2026

**Tạm dừng phát hành.** Ba lỗi có thể làm người vận hành tin rằng dữ liệu đã được lưu đủ hoặc giao diện đã đạt kiểm tra. Hai lỗi giao diện được xác nhận bằng Chromium. Lỗi dữ liệu được xác nhận trong kho Git tạm. Chưa có bằng chứng về mất dữ liệu thực tế của người dùng.

Phạm vi là một lượt trên `a807642db087871c6808bcb95311a0ce9a07a78f` của `main`. Ba nhóm đọc độc lập rà công cụ và ứng dụng, cài đặt và mẫu giao diện, CI và quy trình agent. Phiên chính đối chiếu blueprint, hợp đồng dữ liệu, phép đo chi phí và các cổng. Mỗi phát hiện đỏ hoặc cam có lần kiểm tra thứ hai độc lập. Các phép đo không gọi giám khảo trả phí và không thao tác trên dự án đích thật.

| Phát hiện mới | Mở | Đã sửa | Chấp nhận | Bác bỏ |
|---|---:|---:|---:|---:|
| 🔴 Chặn phát hành | 3 | 0 | 0 | 0 |
| 🟠 Cần sửa | 10 | 0 | 0 | 0 |
| 🟢 Nợ kỹ thuật | 2 | 0 | 0 | 0 |

Các số trên chỉ tính lượt này. [Sổ tổng](AUDIT-STATUS.md) giữ nguyên các phát hiện cũ. Báo cáo không thay đổi hành vi của công cụ.

## 1. Ba lỗi chặn phát hành

### AUD-DATA-019 · Hai bản ghi bị ghép thành một dòng hỏng

[xt_flow.py, dòng 452–469](../../scripts/xt_flow.py#L452) mở tệp để nối dữ liệu. Nếu bản ghi cuối thiếu LF, bộ đọc vẫn đọc được JSON đó nhưng bộ ghi nối ngay đối tượng tiếp theo vào dấu đóng ngoặc.

1. Dùng `SliceHistoryTest.setUp()` trong [test_flow.py](../../tests/test_flow.py). Ghi vào `out` một đối tượng JSON schema 1, event từ `_ledger_event("previous")`, origin chứa commit của fixture, **không** thêm LF. Kiểm tra trước khi ghi thấy một bản ghi, không dòng lỗi.
2. Chạy `flow_main("--export-slices", str(out))` để nối hai sự kiện `c1`, `c2`. Lệnh trả 0 và báo `written=2`. Dòng lỗi sẵn trong nguồn của fixture độc lập với lỗi ở đích.
3. Đọc lại bằng `read_history([out])`. Kết quả chỉ còn `c2` và một dòng lỗi. Hai đối tượng vẫn có trong tệp nhưng bộ đọc bỏ qua cả dòng.

**Tiêu chí sửa** — giữ ba bản ghi hoặc từ chối trước khi thay đổi tệp. Kiểm thêm hai tiến trình xuất đồng thời. Sao lưu tệp bị ảnh hưởng trước khi phục hồi, không xóa dòng hỏng theo mặc định.

### AUD-A11Y-016 · Một ngoại lệ miễn cả hai canvas

[verify-render.mjs, dòng 730–731](../../framework/templates/ui-gates/verify-render.mjs#L730) dùng cùng giá trị `shadow` khi thiếu đường dẫn phần tử. Dựng hai host `#left` và `#right`, mỗi host có shadow root mở với một canvas có bitmap rộng 0 và CSS 240 × 120 px.

- Chạy `node verify-render.mjs sample.html --strict --frames --widths 1280` được exit 1 với hai phần tử chưa đo.
- Thêm đúng một ngoại lệ cho viewport 1280, light, default, frames, element `shadow`, bằng chứng chỉ dành cho biểu đồ trái. Cùng lệnh thêm `--exceptions exceptions.json` trả 0 và `measured=0 unmeasured=2 exempted=2`.

**Tiêu chí sửa** — ngoại lệ chỉ áp dụng cho phần tử định danh được. Giữ mã thoát 1 nếu biểu đồ bên phải chưa được kiểm. Kiểm thêm ID trùng trong các iframe.

### AUD-A11Y-017 · Chuyển động nền làm video đứng hình được báo đạt

[verify-render.mjs, dòng 752–753](../../framework/templates/ui-gates/verify-render.mjs#L752) chụp cả phần tử video đã ghép nền. Dùng video có `data-xt-motion`, `object-fit: contain`, kích thước 240 × 150 px và phụ đề. Nguồn `canvas.captureStream(15)` luôn vẽ một màu đỏ ở 160 × 80 px.

- Nền sọc đen trắng tĩnh, `--frames --strict --widths 1280` trả 1 và `FROZEN`, phương sai 0.
- Chỉ thêm hoạt ảnh CSS đổi `background-position` từ 0 đến 120 px trong một giây. Lệnh trả 0, một video đã đo, không có cảnh báo. Nội dung nguồn giữ nguyên.

**Tiêu chí sửa** — đo khung nội tại của video, đánh dấu chưa đo khi không đọc được. Cả hai trang trên phải bị từ chối. Giữ một video thật sự chuyển động làm đối chứng.

## 2. Mười lỗi cần sửa

### Cài đặt, lịch công việc và CI

| ID và vị trí | Cách tái hiện và kết quả | Điều kiện nghiệm thu |
|---|---|---|
| AUD-HAR-1068 · [install.py](../../scripts/install.py#L2187), 2404–2415 | Dùng `PackBase`, thêm package.json vào starter. Giả lập OSError khi ghi src/app.ts sau package.json. Cài lần đầu trả 1, lần hai cùng tham số trả 0, chuyển sang brownfield và thiếu src/app.ts. Khi ngắt sau record_pack, chạy lại chuyển sang upgrade và thiếu cấu hình lint. | Lưu trạng thái cài dở. Chỉ chốt sau khi đủ tệp và cấu hình. Thử cả hai điểm ngắt và bảo toàn tệp người dùng. |
| AUD-XFEAT-063 · [api_plan.py](../../scripts/xt_app/api_plan.py#L104) | Với `Duyệt thiết kế: khách`, T-001 có `ui: yes`, T-002 sau T-001. API trả HTTP 200, hai đợt, không chặn. CLI dùng [design.waves](../../scripts/xt.py#L10912) giữ cả hai. | API và CLI phải khớp về đợt, việc bị chặn và giao tệp. Không có bằng chứng CLI thật bỏ bước duyệt. |
| AUD-DATA-020 · [xt_flow.py](../../scripts/xt_flow.py#L672) | Cùng một lát, yêu cầu lúc 00:00 UTC và triển khai lúc 04:00. `production` trả 4 giờ, `prod` trả no_events dù [bộ ghi](../../scripts/xt_slice.py#L188) giữ tên này và dòng 738 nhận cả hai tên. | Cả hai tên cho 4 giờ, staging không có số. Nếu cùng tồn tại, lấy lần production đầu tiên. |
| AUD-CI-053 · [dev-task.sh](../../scripts/dev-task.sh#L594) | Đặt `test_list: cat ids.txt` với hai dòng `alpha room`, `beta room`. Cho test_unit ghi từng đối số thứ nhất. `test-shard 1 1` báo 2/2 và trả 0 nhưng thực tế gọi bốn lần với alpha, room, beta, room. | Bảo toàn mỗi dòng thành một ID, kể cả dấu cách và dấu nháy. Kiểm thêm test-all. Test Python của chính repo hiện dùng ID không có dấu cách. |

### Ngân sách và độ tin cậy của đánh giá

Dùng [fixture của paired_bench](../../tests/test_paired_bench.py), đặt `pilot=True` trước `setUp()`, sinh bốn kết quả giả bằng `result(s, usd)`. D-802 đang khóa đường chạy thật. Các lỗi dưới đây ảnh hưởng mô phỏng và báo cáo, không chứng minh đã chi vượt ngân sách thật.

| ID và vị trí | Phép thử có đối chứng | Điều kiện nghiệm thu |
|---|---|---|
| AUD-DATA-021 · [paired_bench.py](../../scripts/xt_eng/paired_bench.py#L367), 378 | 14,11 + 17,99 + 17,90 USD thành 49,99999999999999. Lượt thứ tư 1 USD được nhận, tổng hiển thị 51 USD. Với 20 + 20 + 10, bộ đếm dừng đúng. | Cùng giá trị tiền phải cho cùng quyết định dừng. Chọn biểu diễn chính xác và nêu quy tắc làm tròn. |
| AUD-DATA-022 · [paired_bench.py](../../scripts/xt_eng/paired_bench.py#L416), 555–556 | Đưa vào bốn kết quả đã có chi phí 20, 20, 10, 1. Báo cáo ghi lượt bốn not_run, tổng 50 và spent_complete=true. | Tách quyết định cấp lượt mới khỏi hạch toán lượt đã có kết quả. Ghi đủ 51 hoặc báo dữ liệu xung đột, không khẳng định đủ. |
| AUD-DATA-023 · [paired_bench.py](../../scripts/xt_eng/paired_bench.py#L770), 789–791, 803–805 | Giữ manifest và bốn kết quả mỗi lượt 1 USD. Chỉ đổi giá đầu vào m-std từ 4 lên 8. `run --dry-run` trả 2, nhưng report và doc trả 0 và đổi tổng từ 4 lên 8 USD với cùng dấu manifest. check chấp nhận tài liệu vừa sinh. | Dùng cùng kiểm tra giá cho các lệnh. Nếu cần định giá lại, ghi rõ phiên bản giá và tách khỏi số gốc. |
| AUD-TEST-1070 · [paired_bench.py](../../scripts/xt_eng/paired_bench.py#L431), 500 | Dùng variant_report với sáu cặp, A giá 1, B giá 0,4, thời gian bằng nhau, không lỗi critical. A có sáu lần đạt, B một lần đạt và năm giá trị None. Kết luận đạt với gate_n=1. Thay năm None bằng False thì không đạt. | Không kết luận giữ chất lượng khi thiếu quan sát. Pilot hai cặp hiện chưa đủ ngưỡng kết luận này. |
| AUD-TEST-1071 · [reviewer-cases.json](../../tests/fixtures/evaluation/reviewer-cases.json#L399), 495 | B-1180 và B-909 vẫn mang nhãn benign. [Báo cáo](REVIEWER-EVAL.md#L46) ghi B-909 chưa tái hiện dù sổ đã xác nhận AUD-SEC-1027 và hai lỗi AUD-CODE-097/098 của B-1180. | Giữ Noise 2/6 làm số lịch sử theo nhãn cũ. Đánh dấu kết quả chấm lại và xác định lại mẫu số trước khi tái dùng. Không suy ra chỉ số mới khi chưa chấm đủ. |

### Lý do miễn cần cập nhật

**AUD-DOC-363** — [BLUEPRINT.md](../../BLUEPRINT.md#L34) ghi không có trường bí mật, nhưng xt_distribution.py dòng 41–43 và 271 đọc GH_TOKEN hoặc GITHUB_TOKEN. Chưa thấy rò rỉ. Dòng 46 ghi không xử lý tiền dù xt_flow.py dòng 498–532 xử lý USD và có phép so trần ở AUD-DATA-021. Dòng 100 dựa trên L3 và rà độc lập từng PR, trong khi [xt.yaml](../../xt.yaml#L61) dùng L4, review optional, immediate_review off. Cần đối chiếu lại phạm vi ba miễn trừ với D-780 và D-781. Kiểm tra cú pháp blueprint không xác nhận nội dung lý do.

## 3. Hai khoản nợ kỹ thuật

- **AUD-CI-054** — [xt_shard.py](../../scripts/xt_shard.py#L49) cho phép trọng số 0, sau đó phá hòa theo chỉ số. Hai ID cùng 0 giây vào hết shard 1, shard 2 trả 1 dù có đủ ID. Ưu tiên shard có ít ID hơn khi tổng tải bằng nhau.
- **AUD-ARCH-020** — [retrieval_eval.py](../../scripts/xt_eng/retrieval_eval.py#L1031) nhập trễ retrieval_report, còn [retrieval_report.py](../../scripts/xt_eng/retrieval_report.py#L37) nhập ngược. Đồ thị báo chu trình mới. Chưa quan sát lỗi khởi động. Xem xét tách phần chấm chung trước khi cập nhật đường cơ sở.

Chủ xử lý hai mục xanh là phiên chính, hạn rà lại 21/01/2027.

## 4. Phạm vi và bằng chứng

`xt.py audit plan` nhận diện 1.681 tệp, trong đó 424 Python, 78 JS/TS, 20 shell, 405 tệp kiểm thử và 13 workflow. Kiểm kê trên toàn cây, đọc sâu các luồng nêu dưới đây. Cả 13 nhóm được ghi mức rút gọn vì không đọc từng dòng và chưa đo mọi môi trường.

| Nhóm | Đã kiểm | Giới hạn |
|---|---|---|
| ARCH, CODE | `scripts/xt_eng/import_graph.py check`, `boundaries.py check`, `typecheck_scope.py report`, `dead_code.py report` cùng trả 0. 101 mô-đun, 143 cạnh, 2 chu trình. Không có lỗi ranh giới hoặc thiếu phạm vi kiểm kiểu. | Các công cụ này chỉ báo cáo. Một import động chưa phân giải. Trong 33 ứng viên mã thừa có 32 chỉ thấy từ test. Chưa đủ căn cứ để xóa. |
| SEC, DEP, CFG | [Secret scan](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/50860720688) và [Dependency audit](https://github.com/www-donghanhcungban-org/X-Templates/actions/runs/50860720758) thành công trên đúng SHA. Workflow secret-scan dùng toàn lịch sử. Đối chiếu cấu hình môi trường và các ngoại lệ CMS. | Guard chặn lệnh Gitleaks cục bộ do nhận nhầm tùy chọn Git. Dùng kết quả CI đã có. Chưa chạy bộ SAST bổ sung hoặc kiểm trên máy production. |
| TEST, CI | Đối chiếu 56 ca đánh giá, kết quả chấm, từng đối số test-shard, phép chia có trọng số. 11 ca bổ sung trên dữ liệu tạm đều thất bại đúng ở điều kiện kiểm tra, không có lỗi khởi động. | Ca CI-053 áp dụng khi ID có khoảng trắng. Chưa đo lại giám khảo tính phí. |
| PERF | 20 lần gọi mỗi lệnh, tính p95 bằng giá trị thứ 19 sau sắp xếp. `xt.py stats` trung vị 1.186 ms, p95 1.437 ms. `xt.py blueprint-status BLUEPRINT.md --strict --json` trung vị 1.039,5 ms, p95 1.153 ms. | Đo trong khi Gate chạy. Không so với máy rảnh, không dùng các số này để kết luận hồi quy. |
| A11Y | Chromium thật, trạng thái mặc định, theme sáng, hai trang video và một trang shadow DOM. Kiểm thêm 17 test toán ảnh. | Chưa kiểm bàn phím, trình đọc màn hình, trình duyệt khác hoặc toàn bộ trạng thái. |
| DATA, XFEAT | Lịch sử JSONL, thời điểm triển khai, xử lý chi phí A/B, tính nhất quán API/CLI. | Kho tạm và dữ liệu giả. Không chạy phục hồi dữ liệu thật. |
| DOC, HAR | Kiểm quy ước, mẫu, ba miễn trừ có sai lệch, pilot cài đặt bị gián đoạn, 69 lệnh blueprint. `doctor --json` trả 0, cảnh báo khả năng chạy ngoài sandbox và các lần Auto từ chối gần đây. | Không kiểm trực tiếp toàn bộ 886 mục SHOULD đang mở. Không thay đổi quyền hoặc cấu hình máy. |

### Cách dựng lại các phép thử

- Kho tạm dùng các lớp [SliceHistoryTest](../../tests/test_flow.py), [PackBase](../../tests/test_install_pack.py), [PlanApiTest](../../tests/test_app_plan.py) và [DevTaskProject](../../tests/test_ci_shard.py). Đọc đầu ra thực tế sau mỗi lệnh, kể cả khi mã thoát bằng 0.
- Với video và shadow DOM, dùng cùng cách chép hai mô-đun và liên kết phụ thuộc như [fixture Chromium](../../tests_e2e/verify_render.test.mjs#L43). Bộ đôi kết quả đối chứng và thử nghiệm lần lượt là 1/0 cho mỗi lỗi, cần 1/1 sau sửa.
- Kiểm tra chéo độc lập đã xác nhận lại từng trường hợp. Với API/CLI, một lượt dùng phép thử CLI có sẵn làm đối chứng vì guard chặn cách gọi trực tiếp trong tiến trình. Không coi tên của bài kiểm thử là bằng chứng hành vi.

### Các cổng trên a807642d và sổ mới

| Lệnh | Kết quả |
|---|---|
| `scripts/dev-task.sh gate` | Exit 0 trên cây gốc. 51.745 câu lệnh và 17.920 nhánh, coverage 100 %. Cả hai kiểm tra critical đạt. |
| `python3 scripts/xt.py blueprint-status BLUEPRINT.md --strict --run --json` | Exit 0, 69 lệnh đạt, 65 MUST đã đánh dấu, 5 miễn, 0 mở. |
| Bộ kiểm bổ sung cài đặt, pack và adapter | 195 test, một ca bỏ qua theo điều kiện môi trường. |
| `python3 scripts/xt.py audit check docs/ops/AUDIT-STATUS.md` | Exit 0 sau ghi sổ. |
| Cùng lệnh thêm `--strict` | Exit 1 sau ghi sổ vì 13 phát hiện đỏ và cam đang mở. |

Các test hiện có kiểm phần mã đã thực thi. Ca bổ sung kiểm những đầu vào trước đây chưa được bao phủ. Vì vậy kết quả Gate chuẩn và kết luận tạm dừng phát hành cùng có giá trị.

## 5. Thứ tự khắc phục theo D-923

Mỗi hàng là một PR dự kiến, cần đưa ca tái hiện vào bộ test trước khi sửa. Ưu tiên dữ liệu và hai đường báo đạt sai. Lượt này chỉ cập nhật bằng chứng và sổ.

| Đợt | ID | Phép kiểm sau khi bổ sung ca hồi quy |
|---|---|---|
| 1 | DATA-019 | `python3 -m unittest tests.test_flow.SliceHistoryTest` |
| 2 | A11Y-016 | `node --test tests_e2e/verify_render.test.mjs` với hai host và hai iframe |
| 3 | A11Y-017 | Cùng bộ kiểm Chromium, phân biệt video tĩnh và chuyển động |
| 4 | HAR-1068 | `python3 -m unittest tests.test_install_pack` |
| 5 | CI-053, CI-054 | `python3 -m unittest tests.test_ci_shard` |
| 6 | DATA-021, DATA-022, DATA-023 | `python3 -m unittest tests.test_paired_bench` với bốn lệnh dùng cùng manifest |
| 7 | TEST-1070 | Cùng bộ kiểm, phủ thiếu dữ liệu Gate ở cả A và B |
| 8 | XFEAT-063 | `python3 -m unittest tests.test_app_plan tests.test_design_gate` |
| 9 | DATA-020 | `python3 -m unittest tests.test_slice_ledger` |
| 10 | TEST-1071 | Đối chiếu nhãn với sổ và kiểm dữ liệu dev, holdout riêng |
| 11 | DOC-363 | Đọc lại lý do miễn, chạy blueprint strict và kiểm giá trị cấu hình thật |
| 12 | ARCH-020 | `python3 scripts/xt_eng/import_graph.py check`, kiểm nội dung báo cáo |

Điều kiện đánh giá lại phát hành là có bằng chứng xử lý từng phát hiện đỏ và cam, sổ strict đạt và chạy lại G7 trên đúng commit ứng viên.
