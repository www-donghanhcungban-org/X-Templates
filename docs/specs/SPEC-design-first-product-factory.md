# SPEC-design-first-product-factory — prototype giao diện, duyệt thiết kế và bằng chứng trước backend

| Trường | Giá trị |
|---|---|
| ID | F-150…F-158 |
| Trạng thái | F-150…F-156 đã thực thi trong PR #1270; F-157 có công cụ kiểm lệch (T-5731, D-872) chưa nối vào cổng; F-158 đã thực thi qua hai vòng đo (`docs/ops/DESIGN-FIRST-BENCH.md`): vòng 2 kết luận **chưa chứng minh** hiệu quả |
| ADR | [ADR-0168](../adr/0168-design-first-product-factory.md), [ADR-0169](../adr/0169-design-first-default-route.md) (mặc định của `/factory`) |
| Phương pháp | [design-first-prototype-workflow.md](../../framework/06-design-ux/design-first-prototype-workflow.md) |
| Nghiên cứu | [2026-12-17](../../research/2026-12-17-design-first-product-factory.md) |

## 1. Mục tiêu và ngoài phạm vi

Sản phẩm mới có giao diện được dựng thành prototype chạy được bằng dữ liệu tổng hợp trước khi làm backend. Người có thẩm quyền duyệt đúng bản đã trình. Backend và tích hợp sau đó truy được về bản đã duyệt.

Ngoài phạm vi: thay G0–G8; duyệt thay người; coi prototype là bằng chứng production; ép quy trình vào việc chỉ có API hoặc sửa lỗi; chọn một stack, hệ thiết kế hay dịch vụ cho mọi dự án.

## 2. Chọn đường

| Đường | Khi dùng |
|---|---|
| `design_first` | **Mặc định** cho mọi việc có giao diện không tầm thường: sản phẩm mới, thêm màn hoặc luồng, MVP, làm lại lớn, hợp đồng đòi duyệt (ADR-0169) |
| `existing_design_system` | Biến thể gọn của `design_first` (chế độ `lite`): thêm màn hoặc luồng vào sản phẩm đã có hệ thiết kế, không quá hai API mới và một luồng |
| `fast_ui_change` | Sửa lỗi hoặc điều chỉnh cục bộ |
| `non_ui` | API, CLI, thư viện, dữ liệu |
| `uncertain` | Chưa đủ dữ kiện |

Từ ba API mới hoặc từ hai luồng thì đi đường đầy đủ. Đường đã chọn và lý do được ghi lại. Chọn đường không hạ yêu cầu của hợp đồng hay blueprint.

## 3. User story và mức thực thi

| ID | Người dùng cần | Mức thực thi |
|---|---|---|
| F-150 | Đề bài, giả định, việc không làm và phạm vi MVP | Có: mẫu DESIGN-BRIEF (ba trường mới), phương pháp §2 |
| F-151 | So các hướng khác nhau thật trước khi chọn | Có: mẫu DESIGN-OPTIONS (cột khác biệt thực chất) |
| F-152 | Prototype dùng dữ liệu giả lập và nói rõ điều đó | Có: hợp đồng prototype (phương pháp §4), bản mẫu ở gói `web-api-ts` |
| F-153 | Đi các luồng chính trên trình duyệt, xem bằng chứng | Có ở gói `web-api-ts`: `tests_e2e/pack_prototype.py`, hai bề rộng, bốn kịch bản |
| F-154 | Yêu cầu sửa hoặc duyệt một bản | Có: cổng ADR-0106…0108, không đổi |
| F-155 | Baseline có digest, lần ngược được | Một phần: máy băm một tệp; chuỗi tới ảnh và nguồn do baseline ghi tay |
| F-156 | Backend chỉ mở sau khi duyệt | Có: thẻ `design: yes`, `design: prototype` |
| F-157 | Tích hợp phát hiện giao diện lệch bản đã duyệt | Một phần (T-5731, D-872): `python3 scripts/xt_design_receipt.py drift <manifest> --root <gốc>` (hoặc `check --drift`) băm SHA-256 từng tệp ở `sources` và báo tệp lệch, thiếu hay thoát khỏi gốc; ảnh không làm cổng. **Chưa:** nối vào cổng hay CI, chạy trên manifest thật do bài e2e sinh, phân phối cho dự án đích (script mới ở `REPO_ONLY_SCRIPTS`); chỉ phủ các tệp `sources` khai, không bắt lệch do phụ thuộc hay CSS sinh lúc dựng |
| F-158 | So có đối chứng với cách làm cũ | Có: bộ đề (T-5719, `tests/fixtures/design_first/`), bộ chạy cặp đối chứng, người chấm độc lập (D-874) và số đo của hai vòng; vòng 2 theo tiêu chí chốt trước cho "chưa chứng minh" (D-880) |

## 4. Luồng

Tám bước ở phương pháp §2. Điểm bắt buộc về thứ tự: hợp đồng API nháp có trước prototype; bài kiểm trình duyệt chạy trước khi lập baseline; backend chỉ bắt đầu sau khi `stage design-check` trả exit 0.

## 5. Ranh giới của giả lập

- Giả lập đặt ở biên mạng, ngoài cây nguồn phát hành và ngoài bản dựng. Mã sản phẩm không có nhánh riêng cho prototype.
- Giả lập trả đúng đường, mã phản hồi và dạng dữ liệu của hợp đồng API, có test đối chiếu. Mã ngoài hợp đồng chỉ được dùng có chủ đích để xem trạng thái lỗi (ví dụ 500) và phải ghi rõ trong test.
- Chỉ dữ liệu tổng hợp. Không khoá, cơ sở dữ liệu, thanh toán, email, SMS, công cụ phân tích hay dữ liệu người dùng thật.
- Dữ liệu demo lưu ở đâu và đặt lại thế nào phải hiển thị cho người xem.
- Server xem thử chỉ nghe loopback và từ chối header `Host` lạ.
- Giả lập không chứng minh xác thực, phân quyền, cô lập tenant, độ bền dữ liệu, độ trễ hay độ tin cậy của bản thật.

## 6. Trình, duyệt và khoá

- `PROJECT.md` khai `Duyệt thiết kế` theo D-870: `không` cho dự án tự dùng (mặc định), `khách` khi có khách hoặc hợp đồng đòi duyệt. Sổ đã có thì không nới được (ADR-0108).
- PLAN: task dựng prototype và baseline gắn `(design: prototype)`; task backend gắn `(design: yes; sau: <ID-task-prototype>)`; task giao diện làm sau duyệt gắn `(ui: yes)`. Phụ thuộc viết `sau:`; `after: T-NNN` bị bộ đọc báo là liên kết hỏng và chặn task (D-866, thực thi ở T-5729), nên không dùng.
- Tệp bằng chứng là một tệp đã commit theo mẫu `DESIGN-BASELINE.md`, đường dẫn cố định từ lần trình đầu. Chỉ dự án khai `khách` mới trình: `stage design-submit` tạo sổ (từ đó dòng khai dính thành `khách`, ADR-0108), ghi SHA commit và SHA-256 nội dung tệp vào `docs/autopilot/DESIGN.json`.
- Sổ có ba trạng thái: `none`, `awaiting_approval`, `approved`. Yêu cầu sửa khi đang chờ: `stage design-reopen --reason`, sửa, trình lại. Đổi thiết kế sau khi duyệt (dự án `khách`): sửa baseline, commit, `stage design-submit` lại; máy khoá tới khi người duyệt bản mới.
- Chỉ người chạy `stage approve --design`, ngoài phiên agent, kể cả khi `stage_approval: agent`. Mở URL, biểu tượng cảm xúc hay im lặng không phải là duyệt.
- Tệp bằng chứng đổi sau khi trình hoặc duyệt thì khoá lại. Mã giao diện đổi mà baseline không đổi thì cổng duyệt không thấy; phát hiện nằm ở công cụ riêng `drift` (F-157), chưa nối vào cổng.

## 7. Kịch bản nghiệm thu

| ID | Kịch bản | Kiểm bằng |
|---|---|---|
| S-001 | Webapp mới có giao diện → `design_first` | Hướng dẫn trong skill; `tests.test_skill_routing` chỉ kiểm câu lệnh dẫn tới `/factory` |
| S-002 | Việc chỉ có API → không dựng prototype | Hướng dẫn |
| S-003 | Sửa nhãn nhỏ → không so 2–3 phương án | Hướng dẫn |
| S-004 | Đã có hệ thiết kế → kiểm kê, dùng lại trước | Hướng dẫn |
| S-005 | Người xem nhận ra dữ liệu là giả | `tests_e2e/pack_prototype.py`: thanh báo, tài khoản demo, ô mật khẩu chỉ đọc |
| S-006 | Prototype không chạm khoá, DB hay dịch vụ thật | `tests.test_pack_ui`; bài trình duyệt bỏ biến DB và chặn request ngoài origin |
| S-007 | Thiếu trình duyệt → ghi `Not tested`, không ghi đạt | Hướng dẫn |
| S-008 | Thiếu bề rộng bắt buộc → không nói đạt responsive | Bài trình duyệt chạy 1280 và 390 px, đỏ khi tràn ngang; bề rộng khác: hướng dẫn |
| S-009 | Người duyệt yêu cầu sửa → mở lại, bản cũ còn trong lịch sử | `tests.test_design_gate` |
| S-010 | Duyệt bản A, tệp bằng chứng thành B → B không thừa hưởng lời duyệt | `tests.test_design_gate` (tệp bằng chứng); mã giao diện: `tests.test_design_receipt` (`DriftTests`), chạy tay, chưa ở cổng (F-157) |
| S-011 | Agent tự ghi lời duyệt → máy từ chối | `tests.test_design_gate` |
| S-012 | Mở backend khi thiếu mô hình đe doạ hoặc hợp đồng dữ liệu → cổng kỹ thuật đỏ | Các cổng G5–G7 sẵn có; SPEC này không thêm máy |
| S-013 | Tích hợp đổi bố cục → ghi sai khác, lý do, trình lại khi cần | Hướng dẫn; lệch nguồn so manifest: `drift` (F-157, một phần) |
| S-014 | Ảnh khớp nhưng bàn phím hỏng → không đạt | Hướng dẫn; mẫu DESIGN-QUALITY-REVIEW tách từng phép |
| S-015 | Điểm tự chấm cao nhưng người dùng không làm được việc → không đạt | Hướng dẫn; mẫu TASK-TRIAL |
| S-016 | So sánh lệch đề bài, bề rộng hoặc ngân sách → không kết luận | Hướng dẫn (F-158): `round2.py prepare` chép cùng đề cho hai nhánh và tiêu chí chốt trước nêu điều kiện so sánh; `round2_report.py` không tự kiểm đề, bề rộng hay ngân sách |
| S-017 | Task `(design: yes)` khi khai `khách` → bị giữ ở `loop next`, `plan waves`, `loop record` | `tests.test_design_gate` |
| S-018 | Task `design: no` hoặc không thẻ, hoặc dự án không khai `khách` → không bị giữ | `tests.test_design_gate` |
| S-019 | Task `(design: prototype)`, kể cả kèm `ui: yes` → chạy và nhận bằng chứng trước khi duyệt | `tests.test_design_gate` |
| S-020 | PLAN ghi `(after: T-001)` → task bị chặn như liên kết hỏng | Có (T-5729): `PLAN_LINK_LOOSE_RE` nhận `after: T-NNN`, kiểm bằng `tests.test_xt_core.TaskDagTest.test_after_key_is_a_bad_link`; mẫu và PLAN của khung vẫn được `tests.test_design_gate` cấm dùng `after:` |
| S-021 | Bản dựng và `src/` của starter không chứa mã prototype | `tests.test_pack_ui` |
| S-022 | Hợp đồng thêm đường mà giả lập chưa biết, hoặc giả lập trả dạng sai → đỏ | `pnpm test:prototype` trong starter |
| S-023 | Request tới server prototype với `Host` không phải loopback → 421 | `pnpm test:prototype` trong starter |

## 8. Mô hình bằng chứng

Bốn loại ở phương pháp §7: prototype, duyệt thiết kế, bản thật, thử với người dùng. Không loại nào thay loại khác.

## 9. Số đo cho lần thử có đối chứng (đề xuất)

Thời gian tới prototype chạy được, thời gian tới lúc duyệt, thời gian chờ người, số vòng sửa, tỷ lệ hoàn thành tác vụ và lỗi, lỗi giao diện lọt, chi phí. Mỗi số ghi cỡ mẫu, môi trường và phép chưa chạy. Không đặt mục tiêu cải thiện khi chưa có số gốc.

## 10. Bảo vệ

Dữ liệu tổng hợp; ảnh và bản ghi thao tác không chứa thông tin cá nhân, bí mật hay mã phiên; tệp ngoài Git ghi nơi lưu, digest và hạn giữ; kiểm giấy phép trước khi dùng tài sản ngoài; giữ nguyên mọi cổng cứng.

## 11. Câu hỏi còn mở

1. **Đã quyết (ADR-0168):** dùng lại `DESIGN.json` và `stage design-*`; không thêm bộ trạng thái.
2. **Đã quyết (D-865):** task dựng prototype mang `design: prototype` và không bị giữ.
3. **Đã quyết (D-867):** giả lập ở biên mạng, ngoài `src/`.
4. **Đã quyết (D-871):** receipt riêng cho prototype (T-5710), không dùng lại và không mở rộng receipt triển khai. Lý do: schema receipt triển khai đóng chặt (`subject` đúng ba khoá `head`, `content`, `digest`; `artifacts` đúng `path`, `sha256`) và là bằng chứng của một lần đẩy lên môi trường kèm smoke, rollback, `served_digest`; prototype không triển khai. Bảng dưới là phép đối chiếu T-5702.
5. **Đã quyết (D-872):** kiểm lệch mã giao diện (F-157) bằng cách băm tệp nguồn ở `sources`; ảnh chỉ làm bằng chứng cho người xem, không làm cổng, vì kết quả so ảnh khác nhau theo hệ điều hành và trình duyệt.
6. **Đã quyết:** bộ đề (T-5719), ngân sách (D-869 trần 100 USD; D-877 ngưỡng dừng cộng dồn 85 USD cho lát 5 và lát 7) và người chấm độc lập (D-874) cho F-158.

### Đối chiếu trường receipt (T-5702, D-871)

Nguồn: `dev_receipt` ở `scripts/xt_deploy.py`, kiểm `_deploy_subject_ok` ở `scripts/xt.py`. Cột cuối: prototype có cần trường này không.

| Trường của receipt triển khai | Nghĩa | Prototype |
|---|---|---|
| `env` | Môi trường đích | Không: prototype không có môi trường đích |
| `subject` | Danh tính bản đẩy, đúng ba khoá `head`, `content`, `digest` | Chỉ phần `head` (commit nguồn); phần còn lại không áp dụng |
| `artifacts` | Danh sách `path` + `sha256` của bộ artifact | Thay bằng digest của manifest |
| `started` | Thời điểm bắt đầu | Có |
| `previous_digest` | Digest bản trước để quay lui | Không |
| `url` | Địa chỉ phục vụ | Không: chỉ loopback |
| `deploy` | Kết quả bước triển khai | Không |
| `rollback` | Kết quả quay lui | Không |
| `smoke` | Kết quả kiểm sau triển khai | Không: thay bằng bài trình duyệt của gói |
| `served_digest` | Digest bản đang phục vụ | Không |
| `runner` | Chạy ở CI hay máy cục bộ | Có |
| `session` | Phiên điều phối | Có thể |

Prototype cần mà receipt triển khai không có: loại bản (`prototype`), phiên bản dữ liệu mẫu, trình duyệt và phiên bản, các bề rộng đã chạy, digest manifest. Thiếu năm trường này nên không thể tách prototype khỏi bản thật bằng receipt hiện có; mở rộng `subject` hay `artifacts` buộc nới validator đóng của vùng cổng cứng deploy. Vì vậy D-871 chọn receipt riêng.

## 12. Đính chính ADR-0168

ADR giữ nguyên làm lịch sử. Đọc hiện trạng ở đây (đối chiếu 2027-01-01, AUD-DOC-346):

- Quyết định 5 (`after:` là liên kết hỏng) đã thực thi (T-5729, D-868). Các câu ở quyết định 5, mục Hệ quả và Xác minh nói "chưa" đã cũ.
- Bốn mục "Chưa quyết" đều đã có mã hoặc số đo: so lệch nguồn bằng `drift` của `scripts/xt_design_receipt.py` (T-5731, chưa nối vào cổng); receipt riêng cho prototype ở cùng tệp (T-5710); bộ kiểm tĩnh giao diện đại trà ở `scripts/xt_design_lint.py`; đo đối chứng hai vòng ở `docs/ops/DESIGN-FIRST-BENCH.md`, kết luận vẫn là chưa chứng minh hiệu quả.
