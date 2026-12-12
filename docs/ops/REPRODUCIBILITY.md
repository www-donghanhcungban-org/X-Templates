# Tái lập bản dựng artefact `.pyz` (T-5419, DE-I08)

> Chương trình: [SPEC-deterministic-engineering](../specs/SPEC-deterministic-engineering.md) ·
> [PLAN](../autopilot/PLAN-deterministic-engineering-2026-12-10.md) `T-5419` · ADR:
> [0097](../adr/0097-versioned-tool-artifact-and-target-naming.md). Bộ dựng: `scripts/xt_pack.py` (T-4203). Chứng cứ:
> `python3 -m unittest tests.test_reproducibility tests.test_pack tests.test_distribution_bytes`.
> Định nghĩa dùng: [Reproducible Builds](https://reproducible-builds.org/docs/definition/) (cùng đầu vào đã khai, cùng
> môi trường dựng đã khai, cùng byte đầu ra).

## 1. Được tuyên bố tái lập: đúng một artefact

**`xt.pyz` do `python3 scripts/xt_pack.py build --out <đích> --strict`**, dựng từ một cây nguồn đã khai. Khai trước:

| Hạng mục | Giá trị |
|---|---|
| Nguồn | cây git ở một commit (hoặc thư mục sạch chép từ `git archive`); chỉ các tệp ở dòng sau được đọc |
| Đầu vào đọc | `xt.py` + `ARTIFACT_SCRIPTS`, mọi `*.py` dưới `xt_app/` và `xt_checks/`, `VERSION`, `framework/templates/harness/model-tiers.json` (hằng `TABLE_MEMBER`) |
| Không đọc | `install.py`, `dev-task.sh`, `check-links.py`, `app/`, guard, hook, `xt_eng/`, `xt_derived.py`, `xt_history.py`, `xt_resource_baseline.py`, `xt_pack.py`, tệp `.pyc` |
| Toolchain | chỉ stdlib; CPython ≥ 3.13 (ADR-0094); không phụ thuộc phiên bản `zlib` vì mọi thành viên `ZIP_STORED` |
| Lệnh | `python3 -I scripts/xt_pack.py --scripts <thư mục scripts> build --out <đích> --strict` |
| Đầu ra | một tệp; so bằng `sha256` và từng byte |

Bất biến do bộ dựng giữ: thành viên sắp theo tên, `mtime` = `FIXED_TIME`, quyền = `FILE_MODE`, hệ tạo cố định, không nén,
dòng shebang cố định, mọi `ZipInfo` dựng tay (`writestr(ZipInfo, …)`, không dùng `writestr(tên, …)` hay `ZipFile.write`).

Câu tuyên bố mẫu, chỉ đúng khi đã chạy test trên môi trường được nêu: "`xt.pyz` dựng `--strict` từ commit X cho cùng
`sha256` ở hai thư mục sạch, trên CPython a.b.c, Linux". Không mở rộng sang môi trường chưa chạy.

## 2. Ngoài phạm vi (không tuyên bố tái lập; có hợp đồng riêng)

- Archive release (`framework-vX.Y.Z.tar.gz`, `*.promotion.json`), chữ ký và chứng thực: `release-verify` so bytes đã tải với
  chứng thực (`tests.test_distribution_bytes`), không dựng lại và không hứa hai lần `git archive` cho cùng byte gzip.
- Nội dung cài vào dự án đích (`.xtemplates/`): chỉ kiểm rằng các tệp `.py` được cài trùng từng byte với thành viên của
  artefact (§3, dòng "bộ cài"); phần còn lại của bộ cài thuộc `tests.test_install`.
- Bản dựng không `--strict` (thiếu module được bỏ qua nên tập thành viên phụ thuộc cây nguồn).
- macOS, Windows, kiến trúc không phải x86-64, CPython < 3.13: chưa kiểm (chưa xác minh).
- `pip`/`zipapp` chạy bằng tay, hay nén `ZIP_DEFLATED`: không phải đường của bộ dựng.

## 3. Điều kiện đã thay đổi và test giữ nó

| Điều kiện thay đổi | Test (`tests.test_reproducibility` trừ khi ghi khác) |
|---|---|
| Hai thư mục sạch, khác đường dẫn và độ sâu; mtime nguồn khác nhau từng tệp; tệp nguồn được `chmod 755`; thêm tệp ngoài đầu vào và `.pyc` | `CleanRebuildTest.test_two_clean_directories_give_identical_bytes` (so cả với bản dựng từ cây làm việc) |
| Hai lần giải nén riêng của `git archive HEAD`, mỗi lần dựng bằng bộ dựng đã commit | `GitArchiveRebuildTest` |
| `TZ` khác nhau, `umask` 000/077 | `InterpreterMatrixTest`, `CleanRebuildTest.test_umask_does_not_change_bytes` |
| `SOURCE_DATE_EPOCH` không đặt, `0`, `1700000000`, `4102444800` | `InterpreterMatrixTest.test_pack_bytes_are_independent_of_interpreter_epoch_and_zone` |
| CPython 3.13 so với 3.14 trở lên | cùng test trên mọi CPython tìm được; tiền đề ở `test_writestr_honours_source_date_epoch_only_from_3_14` |
| Sai một byte, thiếu/đổi thành viên, VERSION khác | `test_one_changed_byte_is_detected_and_pinned_to_its_member`, `test_member_diagnosis_for_missing_module_and_changed_version`, `tests.test_pack.DiagnoseTest` |
| Cây `scripts/` đối chiếu phân loại | `tests.test_pack.TreeClassificationTest`, `TreeInstallerManifestTest.test_artifact_members_are_exactly_the_tree_minus_repo_only` |
| Bộ cài (`install_framework`) | `TreeInstallerManifestTest.test_installer_copies_the_same_bytes_as_the_artifact_holds` |
| Ghim `sha256` đã khớp thì `verify` đạt | `CleanRebuildTest.test_digest_is_the_pin_that_verify_accepts` |

**CPython 3.13 so với 3.14+ khi đặt `SOURCE_DATE_EPOCH`.** Đo 2026-12-12 trên 3.13.15, 3.14.6, 3.15.2: `ZipFile.writestr(tên, …)`
đọc `SOURCE_DATE_EPOCH` từ 3.14, còn 3.13 dùng giờ hiện tại. Múi giờ của giá trị đọc được khác nhau theo bản vá: 3.14.6 đo là
UTC, còn 3.14.4 ở CI (2026-12-12) ra giờ địa phương theo `TZ`; test ma trận vì vậy chỉ kiểm epoch có được đọc, không kiểm múi giờ. `writestr(ZipInfo(...), …)` luôn dùng
`date_time` của `ZipInfo`, nên bộ dựng không đổi theo biến này. Đổi thành `writestr(tên, …)` làm test ma trận đỏ trên cả ba bản
(thử ngược ngày 2026-12-12). `ZipFile.write` và `ZipInfo.from_file` không đọc biến này ở ba bản trên (lấy mtime tệp) — bộ dựng cũng
không dùng chúng.

Ma trận CPython: test dùng trình đang chạy, `python3.13`/`python3.14`/`python3.15` trên `PATH` và các đường dẫn ở
`XT_REPRO_PYTHONS` (ngăn bằng `:`); phiên bản nào không có trên máy thì không được tính. Chạy đủ ba bản:
`XT_REPRO_PYTHONS=<đường dẫn python3.13> python3 -m unittest -v tests.test_reproducibility`. Lần chạy 2026-12-12 (Linux WSL2,
x86-64) phủ 3.13.15, 3.14.6, 3.15.2: cùng `sha256` ở cả ba. CI chạy test này ở hai job riêng: shard test trên CPython 3.13 và
job coverage trên 3.15.2 (`ci.yml`); mỗi job chỉ có một CPython trên `PATH` (chưa đọc được runner nào có thêm bản), nên ở CI
không có so chéo giữa hai bản và không có 3.14. So chéo cần `XT_REPRO_PYTHONS` (đổi `ci.yml` thuộc T-5423).

## 4. Khi hai bản dựng lệch

1. Không tuyên bố tái lập cho tới khi tìm ra nguyên nhân; ghi môi trường hai bên (CPython, hệ điều hành, lệnh, commit).
2. `python3 scripts/xt_pack.py compare A.pyz B.pyz` (hoặc dòng thụt vào dưới lỗi của `verify`) in theo thứ tự: offset byte khác đầu
   tiên của cả tệp; thành viên chỉ có ở một bên, trùng tên, đổi thứ tự; ở thành viên lệch đầu tiên: trường `external_attr`
   (quyền), `date_time` (mtime), `compress_type`, `create_system`, `flag_bits`, `extra`, `comment` và offset byte khác
   đầu tiên (kèm kích thước). Mọi thành viên giống nhau mà tệp vẫn khác: lệch ở shebang, mục lục trung tâm hoặc chú thích ZIP.
3. Sửa nguồn của sự lệch (bộ dựng hoặc đầu vào chưa khai), thêm ca vào `tests.test_reproducibility`; không nới phép so.

Mã thoát của `compare`: 0 giống từng byte · 1 khác · 2 tệp không đọc được.
