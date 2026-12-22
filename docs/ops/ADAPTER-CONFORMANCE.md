# Đối chiếu adapter hook với hợp đồng công khai (T-5424)

- **Cập nhật:** 2026-12-22 (T-5789).
- **Đối chiếu:** [ADR-0097](../adr/0097-versioned-tool-artifact-and-target-naming.md) §Hợp đồng công khai mục (4) «giao thức hook: stdin JSON → quyết định» với adapter hook của [ADR-0082](../adr/0082-codex-harness-generated.md) (`scripts/xt_adapter.py <host>`).
- **Tham chiếu:** hook Claude Code — `guard.py bash|edit|mcp` với payload Claude (đường tuyệt đối), chính sách mặc định; hàng `protocol.ask` dùng `XT_GUARD_POLICY=strict`.
- **Nguồn máy đọc:** [`tests/fixtures/adapters/conformance-matrix.json`](../../tests/fixtures/adapters/conformance-matrix.json); test [`tests/test_adapter_conformance.py`](../../tests/test_adapter_conformance.py) đỏ khi bảng dưới lệch fixture.

## Trạng thái ô

| Trạng thái | Nghĩa |
|---|---|
| parity | Đã chạy sự kiện host dựng sẵn qua adapter: quyết định và mã lý do trùng tham chiếu Claude. |
| unsupported | Host không phát thao tác này, hoặc giao thức không biểu đạt được; `probe` ghi adapter làm gì nếu host có phát. |
| not-run | Host có thao tác nhưng dạng payload chưa xác minh; chạy tên đoán không chứng minh gì (review #411). |
| live | Như parity, nhưng sự kiện chụp từ phiên host thật; bắt buộc tệp chụp có `captured_from_host: true`. |

## Ma trận

| Thao tác | Phạm vi | Tham chiếu Claude | codex | opencode2 |
|---|---|---|---|---|
| `shell.deny` | shared | deny | parity | parity |
| `shell.allow` | shared | allow | parity | parity |
| `mcp.merge` | shared | deny | parity | not-run |
| `codex.apply_patch` | codex | deny | parity | unsupported |
| `opencode2.edit` | opencode2 | deny | unsupported | parity |
| `protocol.ask` | protocol | ask | unsupported | unsupported |

Tổng: 7 parity, 4 unsupported, 1 not-run, 0 live. Ô `mcp.merge` × codex là parity ở **nhánh lỗi** của merge-check (test giả `merge_check` thành lỗi ở cả hai phía), chưa phải khớp chính sách merge với PR thật. Chưa có ô live: sự kiện của cả hai host dựng theo schema và mã nguồn đã đọc, chưa chụp từ phiên thật (Codex: research 2026-11-19 §7; OpenCode 2.x: `opencode2-execute-before.json` ghi rõ không phải payload thật).

## Phát hiện

1. **Đã sửa — đường tương đối của tool ghi/sửa.** Nhánh patch ghép đường với `cwd`, còn nhánh ghi/sửa (`edit`, `write`, `delete`…) gửi nguyên đường tương đối; guard ghép nó với gốc dự án. Từ `docs/`, `edit ../.autopilot/state.json` vì thế thành đường ngoài dự án và được cho qua, trong khi tham chiếu Claude (đường tuyệt đối) chặn `EVIDENCE_HANDWRITE`. Thêm nữa, khoá `file_path` của host nằm trong `input` che đường của từng core (guard dùng `setdefault`). Adapter giờ dùng một helper chung (`targets`) cho nhánh ghi/sửa và nhánh patch. Đường tuyệt đối giữ nguyên, thêm dạng gộp `..` theo chữ khi có `..`. Đường tương đối được xét ở mọi dạng host có thể hiểu, một dạng bị chặn là chặn:
   - **nguyên văn**, khi bắt đầu bằng `~`, `~user`, `$HOME`, `${HOME}`: guard mở như shell, và chỉ mở khi chúng đứng đầu. OpenCode 2.x mở `~` và `~/` nên `~/…/.autopilot/state.json` từng lọt khi adapter chỉ ghép `cwd` (review lần 1);
   - **ghép `cwd`**: Codex (`PathUri::join`) không mở home, nên `~`, `~user`, `$HOME` là thư mục tương đối với cwd; OpenCode 2.x cũng coi `$HOME/…`, `~user/…` như vậy. Vì thế `~/../../.autopilot/state.json` từ `docs/` ghi thật vào sổ của repo — chỉ giữ dạng nguyên văn thì lọt (review lần 2);
   - **ghép `cwd` rồi gộp `..` theo chữ**: host gộp theo chữ (Node `path.resolve`, Codex `PathUri::join`), còn guard theo đường vật lý, nên cwd nằm dưới symlink thì hai bên lệch nhau;
   - **ghép gốc dự án** khi khác các dạng trên: host giải theo gốc workspace mà gửi cwd con vẫn bị bắt.

   `input.file_path` ghi đè theo từng core. Bộ ca hợp lệ từ thư mục con của reviewer (12 ca: tài liệu, test mới, mẫu `framework/templates/`) vẫn cho qua. Đổi lại, đường tương đối từ thư mục con có thể bị chặn nhầm nếu dạng ghép gốc trúng tệp được bảo vệ (chiều an toàn).
   **Thư mục làm việc ở OpenCode 2.x (T-5789, AUD-HAR-1028; ngữ nghĩa đọc từ mã nguồn tag v2.4.3, chưa chạy trên host thật):**
   - Tool `cd` (cờ `machines`) đổi thư mục của phiên mà `execute.before` không mang cwd. Plugin nhớ mọi thư mục `cd` đã tới qua `execute.after` và gửi ở khoá `cwds`; adapter xét đường tương đối và lệnh shell ở từng thư mục.
   - Tham số `workdir` của tool `shell` được giải như đường của tool ghi, rồi lệnh được xét thêm ở thư mục đó. Từ T-5795 (AUD-HAR-1072) áp dụng cho mọi host, với cả `dir_path`/`directory` (Gemini), `working_directory` (Cursor) và `cwd`; tên khoá theo tài liệu và payload mẫu, chưa chụp từ phiên thật.
   - Tiền tố `local:` được bỏ khi phần sau bắt đầu bằng `/` hoặc `~`; dạng nguyên chữ vẫn xét.
   - Symlink nằm giữa đường của tool: dạng gộp `..` theo chữ được xét cho cả đường tuyệt đối, đường ghép gốc và `~/`.

   **Giới hạn:** host không cho plugin đọc thư mục đã lưu của phiên. Phiên khôi phục sau khi host khởi động lại thì adapter chỉ bỏ các `..` đầu rồi ghép gốc dự án; nếu trước đó phiên đã `cd` vào thư mục sổ, ghi bằng tên trần hoặc lệnh shell tương đối vẫn chưa bị bắt.

   Danh sách `cd` dùng chung mọi phiên của host và không tự xoá: sau một lần `cd` vào thư mục sổ hay thư mục home, lệnh tương đối vô hại cũng có thể bị chặn. Thoát bằng cách khởi động lại host (AUD-HAR-1074).


2. **Đã sửa — `ask` khi `strict` (T-5789, AUD-HAR-1027, D-840).** Khi `XT_GUARD_POLICY=strict`, Claude Code hỏi người; adapter từng dùng chính sách mặc định nên cho qua. Giờ `ask` thành chặn ở mọi host của adapter, giữ mã của guard, vì các host này không cưỡng chế được câu hỏi (Codex không hỗ trợ `ask`, plugin OpenCode 2.x chỉ có chặn/không). Ô `protocol.ask` vẫn là unsupported: chặn chặt hơn hỏi, không phải cùng quyết định. Chính sách mặc định không đổi.
3. **Chưa xác minh — tên MCP ở OpenCode 2.x.** Ô `mcp.merge` × opencode2 để not-run cho tới khi có nguồn.

## Schema

Không mở rộng `tests/fixtures/contract-surface.json`: mục (4) của hợp đồng đã được giữ bằng hành vi (bảng trên) và các test adapter sẵn có; chưa có nhu cầu đo được nào đòi thêm khoá máy đọc cho giao thức hook.
