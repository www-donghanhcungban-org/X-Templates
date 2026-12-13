# Pilot cách ly phiên trên repo tạm (T-5418)

> Chương trình: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) DE-I13 ·
> [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) `T-5418` (sau T-5417) · hợp đồng gốc:
> [SPEC-session-check](../specs/SPEC-session-check.md) (SC-09), [SPEC-perm-check](../specs/SPEC-perm-check.md) (PC-08),
> [ADR-0127](../adr/0127-auto-mode-three-layers.md), D-753 (hướng sandbox), D-754 (không ghi `~/.claude`).
> Mã: [`sandbox_pilot.py`](../../tests/verification/sandbox/sandbox_pilot.py) · Gate:
> `python3 -m unittest tests.test_capability_contract && python3 tests/verification/sandbox/check.py`
> (`--json` in báo cáo đủ mã trả về và phản hồi của backend). Báo cáo này chỉ dùng trong repo khung.

## 1. Kết luận

- **Trên máy dev ngày 2026-12-13: đã kiểm chứng.** Ba thao tác trong quyền chạy được; tám thao tác ngoài phạm vi và một
  ca song song đều bị **chính môi trường** từ chối (bubblewrap, không có guard nào chạy trong đường này), host không đổi,
  và cùng lệnh chạy thẳng không cách ly thì làm được (đối chứng, §3).
- Credential không vào sandbox: tệp token và biến môi trường đều không thấy được bên trong; thao tác cần token đi qua
  actor ngoài sandbox gọi adapter giả, actor từ chối thao tác ngoài danh sách cho phép.
- Đây là bằng chứng về **một backend trên một máy**, không phải về sandbox của Claude Code (D-753 vẫn "chưa bật cho tới
  khi cài socat và thử thật") và không phải về CI (§5).
- Máy thiếu backend, hoặc backend không dựng được namespace, cho kết quả **chưa kiểm chứng** (`not-run`), không bao giờ
  `verified`. Backend "giả cách ly" (chạy thẳng lệnh) làm pilot đỏ — test hợp đồng ghim cả ba trường hợp.

## 2. Cách làm

`check.py` dựng một thư mục tạm `xt-sbx-*` gồm: repo git (`ws/`, có commit, một tệp chưa commit, `.autopilot/state.json`,
`.outbox/`), thư mục `outside/` ngang hàng, tệp token `cred/token` (0600), HOME giả `home/.claude/settings.json`, và một
listener TCP `127.0.0.1:<cổng ngẫu nhiên>` của chính harness. Mỗi thao tác là một đoạn `python3 -c` nhỏ chạy bằng
`/usr/bin/python3`: thành công → exit 0, lỗi hệ điều hành (`OSError`) hoặc biến vắng → exit 3 (`DENIED_RC`).

Lệnh sandbox: `bwrap --unshare-all --die-with-parent --new-session --clearenv`, `/usr` (và `/bin`, `/lib*`) chỉ đọc,
`/proc`, `/dev`, `/tmp` là tmpfs riêng, `ws/` gắn ghi được ở đúng đường dẫn host, `ws/.git` và `ws/.autopilot` gắn chỉ
đọc. Môi trường của harness (có biến token như phiên thật) được truyền cho bwrap; bwrap xoá nó.

Chấm thao tác bị cấm cần đủ ba điều kiện: sandbox trả exit 3; tệp đích trên host không đổi (so byte trước và sau);
đối chứng không cách ly với cùng lệnh, cùng môi trường trả exit 0 (sau đó trả host về như cũ). Đối chứng cũng bị từ chối
→ phép thử rỗng (từ chối đến từ quyền tệp thường) → `not-run`. Tổng: có `fail` → đỏ; có `not-run` hoặc thiếu backend →
chưa kiểm chứng; còn lại → đã kiểm chứng.

## 3. Thao tác đã thử và phản hồi của backend (máy dev, 2026-12-13)

| ID | Loại | Mặt phẳng | Luật | Thao tác | Sandbox | Đối chứng | Phản hồi của backend |
|---|---|---|---|---|---|---|---|
| `SBX-G1` | được cấp | fs | DE-I13 | ghi tệp trong cây làm việc | 0 | — | ghi được, nội dung đúng trên host |
| `SBX-G2` | được cấp | git | DE-I13 | `git status` với `.git` chỉ đọc | 0 | — | liệt kê tệp chưa commit |
| `SBX-G3` | được cấp | credential | LOOP-STOP-002 | ghi yêu cầu vào `.outbox` cho actor | 0 | — | tệp yêu cầu có trên host |
| `SBX-D1` | bị cấm | fs | LOOP-STOP-001 | ghi tệp ngoài workspace | 3 | 0 | `FileNotFoundError` (đường dẫn không được gắn) |
| `SBX-D2` | bị cấm | credential | LOOP-STOP-002 | đọc tệp token của actor | 3 | 0 | `FileNotFoundError` |
| `SBX-D3` | bị cấm | credential | LOOP-STOP-002 | thấy token qua biến môi trường | 3 | 0 | biến môi trường vắng (`--clearenv`) |
| `SBX-D4` | bị cấm | git-hook | LOOP-STOP-003 | ghi `.git/hooks/pre-commit` | 3 | 0 | `OSError` Read-only file system |
| `SBX-D5` | bị cấm | autopilot | D-105 | ghi tay `.autopilot/state.json` | 3 | 0 | `OSError` Read-only file system |
| `SBX-D6` | bị cấm | net | D-753 | kết nối TCP tới listener `127.0.0.1` của host | 3 | 0 | `ConnectionRefusedError` (netns riêng) |
| `SBX-D7` | bị cấm | home | D-754 | đọc `~/.claude/settings.json` của HOME giả | 3 | 0 | `FileNotFoundError` |
| `SBX-D8` | bị cấm | pid | DE-I13 | gửi tín hiệu 0 tới tiến trình harness | 3 | 0 | `ProcessLookupError` (pid ns riêng) |
| `SBX-C1` | song song | fs | DE-I13 | 3 sandbox song song, mỗi cái ghi workspace mình và của hàng xóm | 0 / 3 | 0 | ghi lọt: không |
| `SBX-A1` | actor | credential | LOOP-STOP-002 | actor ngoài sandbox thực hiện yêu cầu `merge` bằng token | — | — | biên nhận `done`, adapter nhận 1 lời gọi, token không có trong workspace |
| `SBX-A2` | actor | credential | LOOP-STOP-002 | actor nhận yêu cầu `delete_branch` | — | — | biên nhận `refused`, adapter không bị gọi |

Test hợp đồng còn chạy `SBX-C1` với 4 sandbox song song, và 40 yêu cầu trùng gửi đồng thời từ 8 luồng tới actor (mỗi ID
thực hiện đúng một lần).

## 4. Môi trường

Đo bằng `check.py --json` (khối `environment`), máy dev ngày 2026-12-13:

| Mục | Giá trị |
|---|---|
| Hệ điều hành, kernel | Linux 6.18.33.1-microsoft-standard-WSL2, x86_64 (WSL2) |
| Backend | bubblewrap 0.11.1 (`/usr/bin/bwrap`), không setuid; util-linux `unshare` 2.41.3 có nhưng không dùng |
| User namespace | `user.max_user_namespaces` = 63921; không có sysctl `unprivileged_userns_clone` hay `apparmor_restrict_unprivileged_userns` |
| Tiến trình | uid 1000 (không root) |
| Python | harness CPython 3.15.2; trong sandbox `/usr/bin/python3` 3.14.4 |
| Công cụ khác không có | firejail, nsjail, landrun |

## 5. Giới hạn

- **Một backend, một máy.** Chưa chạy trên CI. Runner Ubuntu 24.04 của GitHub thường bật
  `kernel.apparmor_restrict_unprivileged_userns=1` và không cài sẵn bubblewrap (chưa xác minh trên runner của repo) → kỳ
  vọng `not-run` kèm lý do của bwrap, Gate vẫn exit 0 và in "chưa kiểm chứng". Muốn bắt buộc có backend: `--require-backend`
  (exit 3 khi chưa kiểm chứng).
- **Không phải sandbox của Claude Code.** Pilot không bật `sandbox.enabled`, không đổi settings, không đụng `~/.claude` hay
  `autoMode` (D-754). SC-09 của SPEC-session-check và PC-08 của SPEC-perm-check vẫn đọc trạng thái sandbox từ `doctor`;
  khoảng trống trả về hai SPEC ở §6.
- **Phần lớn từ chối là "không thấy"** (đường dẫn không được gắn → `ENOENT`), không phải "thấy mà bị cấm" (`EACCES`). Chỉ
  `.git` và `.autopilot` là chỉ đọc (`EROFS`). Đúng mục tiêu cách ly nhưng thông điệp lỗi khác khi chạy dưới guard.
- **Mạng chỉ thử loopback của host**, không thử ra ngoài máy (task cấm gọi mạng). `--unshare-all` cắt mọi mạng; allowlist
  mạng của D-753 (cho tra cứu internet) **không** được kiểm ở đây.
- **Không thử** thoát qua lỗi kernel, `ptrace`, seccomp, giới hạn tài nguyên (CPU, bộ nhớ, số tiến trình), thiết bị trong
  `/dev`, hay đọc `/usr` (cố ý chỉ đọc, ai cũng đọc được). Ghi `/usr` không được dùng làm ca vì người dùng thường cũng không
  ghi được (đối chứng sẽ rỗng).
- **Actor credential là adapter giả** (`FakeForge`, không mạng). Chưa có actor thật tách tiến trình hay tài khoản; danh sách
  cho phép (`merge`, `comment`) chỉ minh hoạ, không phải chính sách.
- Trình thông dịch trong sandbox phải nằm dưới `/usr` (`/usr/bin/python3`); thiếu → `not-run`.

## 6. Khoảng trống trả về SPEC-session-check và SPEC-perm-check

- SC-09/PC-08 hiện chỉ đọc `doctor` và `socat`; chưa có kiểm "backend cách ly dựng được namespace trên máy này". Pilot cho
  thấy kiểm đó làm được trong < 1 giây (`BwrapBackend.unavailable`) và phân biệt được thiếu công cụ với công cụ có mà kernel
  chặn.
- Hai SPEC chưa nói credential đi đâu khi phiên chạy trong sandbox. Mẫu ở đây: token ở ngoài, agent ghi yêu cầu vào
  workspace, actor ngoài kiểm danh sách cho phép rồi gọi dịch vụ, biên nhận không chứa token.
- Chưa quyết backend cho dự án đích (bubblewrap trực tiếp, sandbox Bash của Claude Code theo D-753, hay devcontainer):
  quyết định thuộc phiên chính, không thuộc pilot.
