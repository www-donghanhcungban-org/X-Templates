# SPEC-context-retrieval — Truy xuất mã theo task (XCE): truy vấn, block, nhãn và bộ chấm ngoại tuyến

| Trường | Giá trị |
|---|---|
| ID tính năng | XCE P0 — `T-5512` (SPEC này, bộ dữ liệu, bộ chấm, baseline A0/A1); `T-5513`…`T-5516` dùng giao ước ở đây |
| Trạng thái | Approved for implementation (PLAN đã duyệt ở D-807; các ngưỡng chọn nhãn ở §2.4 chờ phiên chính ghi D-NNN) |
| Phiên bản | 1.0 (T-5512) |
| Luật sẵn có (không chép lại) | Sổ chi phí và quy tắc kết luận CE-07 ([COST-BENCH](../ops/COST-BENCH.md)); mặc định giữ cũ (D-804); `xt.py context --symbols` |
| Kế hoạch | [`PLAN-context-retrieval-2026-12-11.md`](../autopilot/PLAN-context-retrieval-2026-12-11.md) · [nghiên cứu](../../research/2026-12-11-context-retrieval.md) |

## 1. User story
Là phiên điều phối, tôi muốn giao cho executor đúng các đoạn mã cần để bắt đầu task (thân hàm phải sửa, caller và test liên
quan), kèm vị trí và phiên bản kiểm chứng được, để giảm lượt đọc thăm dò mà không làm thiếu ngữ cảnh. Trước khi chỉnh bất kỳ
bộ xếp hạng nào phải có thước đo cố định: bộ task lịch sử có nhãn, cách chấm và baseline đơn giản. SPEC này chốt thước đo đó.

## 2. Giao ước

### 2.1 Truy vấn
Truy vấn chỉ chứa dữ kiện có **ở thời điểm truy vấn**, theo lớp task:

| Lớp | Snapshot | Query (`tasks.json`) |
|---|---|---|
| `fix` (sửa theo PLAN) | cha first-parent của commit đánh `[x]` | dòng task chưa tick nguyên văn trong PLAN ở snapshot (`text`), `files:`, Gate, đường dẫn PLAN, mã task |
| `review` | cha của commit được review | tiêu đề PR, mọi đường dẫn đổi, vị trí hunk phía cũ (`path`, `old: [dòng đầu, số dòng]`) của tệp Python trong phạm vi; không nội dung |
| `ci` (CI triage) | cha của commit sửa | định danh test bị thêm/sửa ở commit sửa (`tests/x.py::Lớp.test_y`, tối đa 10): đúng các test đỏ trên mã cũ, tín hiệu CI có trước khi sửa; không nội dung test, không tiêu đề commit |

Phần diff gợi ý chỗ liên quan; quyền sửa vẫn do PLAN/SPEC cấp. Lớp `ci` là **xấp xỉ**: lịch sử repo không giữ log CI, nên tên
test của commit sửa thay cho frame lỗi thật (T-5519 ghép frame thật khi nối CI triage).

### 2.2 Block, khoảng byte và dòng
- Block Python = hàm, hàm `async`, lớp và định nghĩa lồng trong lớp (method, lớp lồng); không xuống thân hàm. Định danh
  `đường/dẫn.py::Lớp.method`.
- Khoảng byte **nửa mở** `[start, end)` trên đúng byte của blob ở snapshot: `start` là đầu dòng đầu tiên của block (decorator
  đầu nếu có), `end` là byte ngay sau ký tự xuống dòng của dòng cuối (`end_lineno`); dòng cuối không có xuống dòng thì `end` là
  hết tệp. `head` là byte sau dòng chứa từ khoá `def`/`class` (vùng skeleton tối thiểu).
- Dòng **1-based**, đóng hai đầu `[line0, line1]`, tách theo LF; CRLF giữ nguyên trong byte (CR thuộc dòng). Tệp có CR đơn lẻ,
  byte NUL hay không phải UTF-8 không được đọc (dòng của `ast` sẽ lệch, hoặc là binary). BOM nằm trong byte của dòng 1.
- Đối chiếu nguồn: mỗi block mang `sha256` của đúng `[start, end)`; khớp sha256 ở snapshot là điều kiện "khoảng đối chiếu đúng
  nguồn".

### 2.3 Trường `retrieval` (giao ước cho T-5515, bản 1)
Chỉ xuất khi bật `--retrieve`; bỏ cờ thì output và exit cũ không đổi. Khoá: `schema_version` (1), `backend` (vd `exact+lexical`,
`fts5`), `snapshot` (`sha`, `dirty`), `status` (`ok` · `partial` · `fallback`), `budget` (`limit`, `used`, `estimator`),
`blocks` (mỗi mục: `path`, `symbol`, `kind`, `mode` = `full` · `skeleton` · `location`, `bytes`, `lines`, `sha256`, `reason`),
`dropped` (số block bỏ vì budget), `read_next` (vị trí và lý do cần đọc tiếp), `fallback_reason`. Nội dung `full`/`skeleton`
chỉ lấy byte từ nguồn đã hash; chú thích ở metadata. Bộ chấm §2.6 nhận cùng hình dạng mục (`path`, `symbol`, `mode`, khoảng
nội dung).

### 2.4 Nhãn `any` và `full`
- `full` (phải thấy nguyên thân): block nguồn ngoài `tests/` ở snapshot chứa dòng bị sửa của diff (phía cũ). Hunk chèn `-a,0`
  thuộc block chứa dòng `a` khi `a` chưa là dòng cuối của block (chèn sau dòng cuối coi là anh em mới). Lấy block trong cùng.
- `any` (phải thấy ít nhất vị trí): `full` cộng block test bị sửa (lớp `fix`, `review`) cộng caller/test **ngoài diff** có tham
  chiếu tên block bị sửa (`Name` đọc hoặc `Attribute`), khi tên đó có ≤ 3 block tham chiếu; quá 3 thì ghi `refs_skipped` (tên phổ
  biến không phải nhãn đáng tin).
- Provenance mỗi nhãn: `source` = `diff` · `caller` · `test`, `via` (block bị sửa dẫn tới nhãn), khoảng byte/dòng, `sha256`;
  mỗi task: `change` (SHA commit sửa), `primary` (tệp nguồn đổi nhiều dòng nhất), `unlabeled_hunks` (hunk cấp tệp), `renamed`
  (cặp cũ → mới; nhãn luôn dùng đường dẫn cũ, có ở snapshot).
- Nhãn suy **tất định** từ diff sau sửa và AST của snapshot; không gán tay. Task không suy được nhãn thì không vào bộ dữ liệu
  và lý do được đếm ở `selection.<lớp>.rejected`.
- Ngưỡng chọn ứng viên (ghi trong `labels.json` → `rules`): ≤ 3 tệp nguồn đổi, ≤ 300 dòng Python đổi, 1…12 block `full`,
  ≤ 6 task cùng tệp chính, hạt `T-5512/D-807`.

### 2.5 Estimator và budget
Token ước tính = ⌈byte UTF-8 / 4⌉, tính cả metadata mỗi mục (`path`, `symbol`, khoảng byte); **không phải** usage của host.
Budget thử: 2 000, 8 000, 16 000 token ước tính, cùng estimator cho mọi nhánh. Mục lấy theo thứ tự tới mục đầu tiên không vừa;
mục đọc tệp không vừa thì lấy phần đầu vừa budget, cắt ở cuối dòng.

### 2.6 Số đo
Mỗi task: recall-any = nhãn `any` thấy / số nhãn `any`; recall-full = nhãn `full` có nguyên thân trong mục `full` / số nhãn
`full`; precision = byte nội dung trả về nằm trong khoảng nhãn / byte nội dung trả về; "đủ block" = đủ mọi nhãn `any` và
`full`. "Thấy" = đúng định danh, hoặc nội dung trả về phủ từ `start` tới `head`. Tổng hợp theo tập (`all`, `tune`, `eval`) ×
lớp (`all`, `fix`, `review`, `ci`): tử/mẫu cộng dồn (`micro`) và **macro** = trung bình tỉ lệ từng task có mẫu > 0, kèm `n`.
Mẫu số 0 hay task thiếu nhãn → `chưa đo` (task thiếu nhãn đếm ở `missing_labels`), không bao giờ 0 giả.

### 2.7 Baseline
- **A0**: đúng `xt_guard_profile.symbols_for` (đường `context --symbols`) chạy trên bản sao snapshot của các tệp khai (`files:`
  với `fix`, đường dẫn đổi với `review`, tệp test với `ci`): mục `location`, không thân hàm, nên recall-full và precision của A0
  luôn 0 hay `chưa đo` theo định nghĩa. Trace đọc của Explore ở snapshot lịch sử không có: phần trace của A0 ghi `chưa đo`.
- **A1**: tìm lexical — hạng tệp theo số token truy vấn khác nhau (định danh, tách `snake_case`/`camelCase`, ≥ 3 ký tự, bỏ từ
  dừng) có trong đường dẫn + nội dung, hoà theo đường dẫn — rồi đọc nguyên tệp theo hạng tới hết budget.
- B1…B4 và ranker (T-5514…T-5520) chấm cùng bộ dữ liệu, cùng estimator; chọn tham số trên `tune`, báo kết quả trên `eval`.

### 2.8 Tiêu chí quyết định
Mốc **đề xuất** ở 8k token ước tính trên tập `eval`: recall-any ≥ 90 %, recall-full ≥ 80 %, 100 % khoảng `full` đối chiếu đúng
nguồn (sha256 khớp). Mốc chỉ quyết **mở pilot** (T-5521, quy tắc CE-07, mặc định giữ cũ theo D-804); không quyết bật mặc định.
Mỗi tín hiệu B chỉ được giữ khi tăng recall hoặc giảm byte với chất lượng tương đương so với bước trước ở cùng budget.

### 2.9 Bộ dữ liệu
`research/data/xce/` ([README](../../research/data/xce/README.md)): `tasks.json` (đầu vào duy nhất của bộ truy xuất: `id`,
`class`, `split`, `group`, `snapshot`, `query`), `labels.json` (nhãn, provenance, `rules`, `selection`), `baseline.json` (máy
sinh). 24 task = 8 `fix` + 8 `review` + 8 `ci`, chọn tất định từ lịch sử first-parent tới `upto` (ghim SHA): ứng viên xếp
theo sha256(hạt, lớp, SHA), `fix` lấy từ commit đánh đúng một `[x]`, `ci` rồi `review` lấy từ commit không chạm PLAN; mỗi
commit tối đa một task. **Nhóm thay đổi**: hai task cùng nhóm khi block `full` của task này là nhãn của task kia (bao đóng
bắc cầu); cả nhóm về một phía. Nhóm xếp theo sha256 rồi vào phía đang ít task cùng lớp hơn (hoà → `tune`).

### 2.10 Ranh giới dữ liệu và riêng tư
- Chỉ đọc qua git (`ls-tree`, `cat-file`, `diff`), không checkout, không đụng working tree; biến `GIT_*` của môi trường bị bỏ để
  gốc luôn là checkout được chỉ định.
- Chỉ regular file `.py` dưới `scripts/`, `.claude/hooks/`, `tests/`: bỏ symlink (kể cả trỏ ra ngoài gốc), submodule, đường có
  `..`, tên nhạy cảm (`secret`, `credential`, `passw`, `.env`, `.pem`, `.key`), binary và tệp không UTF-8.
- Dữ liệu không chép nội dung tệp mã: chỉ SHA, đường dẫn tương đối, định danh symbol, khoảng byte/dòng, sha256; query giữ dòng
  PLAN, tiêu đề PR, tên test. Output không in đường dẫn tuyệt đối. Không gọi mô hình, mạng hay API (0 USD).

### 2.11 Điểm dừng của P0
Dừng sau báo cáo T-5516 và giữ đường Explore khi: A0 hoặc A1 đã đạt mốc §2.8; hoặc pack ở 8k thiếu thân hàm `full` của tập
`eval` dưới mốc và không bước B nào cải thiện được; hoặc bộ dữ liệu không còn đủ task có nhãn tự động cho một lớp (ghi số
thực có và lý do, không bịa nhãn). Chạy trả phí bất kỳ cần manifest, trần và phê duyệt riêng (PLAN §Phạm vi).

### 2.12 Baseline hiện tại (T-5512)
Bộ dữ liệu ở `upto` `396d1dd1`: đủ 24 task có nhãn tự động (8/8/8; `tune` 12, `eval` 12, mỗi lớp 4/4), 161 nhãn `any`
trong đó 66 nhãn `full`. Số xét và lý do loại từng lớp ở `labels.json` → `selection`. Tử/mẫu cộng dồn, macro trong ngoặc;
precision A0 là `chưa đo` vì A0 không trả byte nội dung (mẫu số 0).

| Nhánh | Budget | Recall-any (all) | Recall-full (all) | Recall-any (eval) | Recall-full (eval) | Precision byte (all) | Đủ block |
|---|---:|---|---|---|---|---|---|
| A0 | 2k | 40/161 (0,24) | 0/66 | 20/79 (0,22) | 0/36 | chưa đo | 0/24 |
| A0 | 8k | 45/161 (0,25) | 0/66 | 20/79 (0,22) | 0/36 | chưa đo | 0/24 |
| A0 | 16k | 55/161 (0,32) | 0/66 | 25/79 (0,32) | 0/36 | chưa đo | 0/24 |
| A1 | 2k | 0/161 | 0/66 | 0/79 | 0/36 | 0/190 431 | 0/24 |
| A1 | 8k | 0/161 | 0/66 | 0/79 | 0/36 | 0/766 093 | 0/24 |
| A1 | 16k | 2/161 (0,01) | 0/66 | 0/79 | 0/36 | 4 387/1 534 058 | 0/24 |

Theo lớp ở 8k, tập `eval`: A0 review 20/34 (0,65) vì tệp khai chính là tệp trong diff, A0 fix 0/21 và ci 0/24. Với A1, tệp
lớn (`scripts/xt.py`, `.claude/hooks/guard.py`) có nhiều token truy vấn nhất nên đứng đầu hạng và chiếm hết budget từ đầu tệp,
không tới thân hàm cần. Không nhánh nào đạt mốc §2.8; trace Explore `chưa đo`. Số máy sinh đầy đủ:
`research/data/xce/baseline.json`.

### 2.13 Trích block từ worktree (T-5513)
Nhà của mã: `scripts/xt_context/blocks.py`; bộ chấm `xt_eng/retrieval_eval.py` **dùng lại** `Block`, `parse_blocks`, `source_ok`
từ đây (một bộ phân tích cho nhãn và đoạn trả cho agent, nên khoảng §2.2 không thể lệch giữa hai nơi). Parser là `ast.parse`
trên **byte** của tệp (không phải `xt_guard_profile.parse_python`, vốn đọc `Path` và chỉ trả cây cấp tệp): byte/dòng phải khớp
đúng nguồn nên không giải mã rồi mã hoá lại; `symbols_for` của A0 giữ nguyên.
- Diễn giải byte/dòng là §2.2: block gồm decorator đầu, nửa mở `[start, end)`, `head` là byte sau dòng có `def`/`class`;
  `skeleton` = `[start, head)`; `sha256` = băm đúng `[start, end)`. Mọi khoảng được kiểm round-trip với dòng tách theo LF cho tệp
  LF, CRLF, BOM, Unicode và không xuống dòng cuối, và trên mọi tệp `scripts/*.py` của repo.
- Đọc worktree (`read_source`/`file_blocks`) chỉ nhận regular file `.py` dưới gốc: đường dẫn tương đối sạch (không rỗng, không
  tuyệt đối, không `.`/`..`/phần rỗng, không `\`/NUL); **không thành phần nào** (cả thư mục cha) là symlink — mở từng thành phần
  bằng chuỗi `openat` (`dir_fd` của thư mục cha, `O_NOFOLLOW`; thư mục mở `O_PATH` nếu nền có, chỉ cần quyền đi qua), tệp cuối
  `O_NOFOLLOW|O_NONBLOCK`, kiểm lại `fstat` là regular file — không có khoảng hở kiểm-rồi-mở, FIFO/thiết bị không làm treo;
  nền không có `dir_fd` thì từ chối; gốc tự nó được theo symlink;
  không thành phần đường dẫn nào khớp tên nhạy cảm (`secret`, `credential`, `passw`, `.env`, `.pem`, `.key`; chặt hơn §2.10,
  vốn chỉ xét tên tệp); không quá `MAX_BYTES` (2 000 000, vượt là bỏ cả tệp, không cắt); UTF-8, không NUL, không CR đơn lẻ.
  Tệp bị loại hay không phân tích được trả `None`: không block, không metadata, không lỗi ném ra, không đường dẫn tuyệt đối.
  Tệp hợp lệ không có định nghĩa nào trả `(byte, [])`, khác với bị loại.
- Chưa làm ở lát này (thuộc T-5515): phạm vi thư mục quét mặc định của CLI, đóng gói theo budget, nối CLI.

### 2.14 Index, exact và lexical (T-5514)
Mã: `scripts/xt_context/{tokens,index,search}.py`. Chỉ đọc, 0 USD, không mạng.
- **Index theo băm nội dung.** Mỗi lần dựng/làm mới đọc và băm (sha256) mọi tệp `.py` đủ điều kiện (§2.13) và chỉ phân tích
  lại tệp có băm đổi; `mtime` không bao giờ được tin, nên bản sửa cùng kích thước cùng `mtime` vẫn bị thấy. Tệp đã xoá khỏi
  đĩa nhưng còn trong `git ls-files` bị loại (`rejected`); đổi tên là đường dẫn mới cùng băm tệp. Danh sách tệp: `git ls-files
  --cached --others --exclude-standard` (biến `GIT_*` bị bỏ), không phải repo/git lỗi → duyệt cây, bỏ symlink và `.git`,
  `__pycache__`, `node_modules`, `.venv`. Tối đa 20 000 tệp (phần dư đếm ở `over_cap`). `digest` = sha256 các cặp (đường dẫn,
  băm tệp) đã sắp: hai index cùng `digest` có cùng nội dung. `stats`: `files`, `blocks`, `parsed`, `reused`, `rejected`,
  `removed`, `over_cap`.
- **Token** (`tokens.py`): mỗi từ ứng viên cho cả phần (`parse`, `blocks`, `003`) lẫn tên ghép (`parseblocks`, `basegate003`,
  `t5514`); camelCase, `snake_case`, `ID-có-gạch-nối` và `a.b` đều tách; chỉ `[a-z0-9]`, ≥ 2 ký tự, bỏ từ dừng của Python; cùng
  bộ tách cho tài liệu và truy vấn. Ba trường mỗi block: `symbol` (trọng số 3), `path`, `body`.
- **Exact** (`exact`): khớp từng ký tự, phân biệt hoa thường, theo `path::Lớp.method` (`key`), `Lớp.method` (`symbol`) hoặc
  đuôi (`suffix`, gồm tên trần của method). Trùng tên giữa mô-đun trả mọi ứng viên theo thứ tự lớp khớp, đường dẫn, dòng và
  đặt `ambiguous`; không tự chọn một.
- **Lexical** (`lexical`): BM25 (`k1` 1,2, `b` 0,75) tính bằng `fts5` (bm25() của SQLite, cột `symbol`/`path`/`body` trọng số
  3/1/1) hoặc `bm25` (stdlib thuần, cùng công thức: độ dài = tổng token mọi trường, tần suất có trọng số, idf ≤ 0 → 1e-6).
  Kết quả ghi `backend` thật sự dùng và lý do; SQLite không dựng được bảng FTS5 thì tự dùng `bm25` và nói rõ. Hoà điểm (làm
  tròn 9 chữ số) xếp theo đường dẫn rồi dòng. Trên repo này hai backend cho **cùng điểm và cùng thứ tự** (test so từng cặp).
- `search` = exact cho các symbol được chỉ định (`identifiers(text)` gợi ý tên có dạng mã: trong dấu huyền, có `_`/`.`/`::`
  hay chữ hoa giữa từ) rồi lexical cho phần còn lại, không lặp block; `backend` dạng `exact+fts5`/`exact+bm25`/`exact+none`.
- **Số đo thô** (máy 4 CPU, Python 3.13.18, 385 tệp, 16 890 block gồm test): dựng nguội 8,4 giây; làm mới ấm 0,04 giây (385
  tệp dùng lại); một truy vấn lexical 0,86 giây (`bm25`) và 1,44 giây (`fts5`) vì kho đảo/bảng FTS5 dựng lại mỗi lần gọi. Đây là
  số tham khảo của lát này, không phải kết luận; T-5516 đo lại có manifest và quyết backend mặc định theo số, cùng việc có nên
  giữ kho đảo giữa các lần gọi.

### 2.15 Đóng gói và CLI (T-5515, T-5523)
Mã: `scripts/xt_context/pack.py` (`retrieval_for(base, {"text", "gate", "files"}, budget)`, T-5515, đã có). Móc ở `xt.py` là
`context --task T-NNN --json --retrieve [--budget N]` — **T-5523, chưa nối** (D-851: mọi commit chạm `xt.py` làm cổng commit chọn
gần như mọi test, ~1 070 giây và 3 747 giây CPU trên máy 4 nhân, vượt hạn 1 200 giây của hook; làm ở máy ≥ 8 CPU). `--retrieve`
chỉ với `--json` như `--symbols`; mặc định tắt; chế độ chữ không đổi. Tắt cờ: đầu ra và exit code **y nguyên** như trước; bật
cờ: chỉ thêm khoá `retrieval`, mọi khoá cũ (spec, Gate, files, bytes…) bất biến. Patch của móc (đã chạy xanh ở phiên viết):
```python
def _retrieval(base: Path, pack: Dict[str, Any], budget: int) -> Dict[str, Any]:  # trước cmd_context
    _sibling_imports()
    try:
        mod = importlib.import_module("xt_context.pack")
    except ImportError:  # bản cài không có xt_context
        return {"schema_version": 1, "status": "fallback", "blocks": [], "fallback_reason": "xt_context không có trong bản cài"}
    return dict(mod.retrieval_for(base, {"text": pack["spec"], "gate": pack["gate"], "files": pack["files"]}, budget))
# trong cmd_context, sau khối `if args.symbols:`
    if args.retrieve:
        pack["retrieval"] = _retrieval(base, pack, args.budget)
# trong parser của `context`, trước `--json`
    pcx.add_argument("--retrieve", action="store_true", help="chỉ với --json: thêm `retrieval` (block mã theo task, XCE; tắt mặc định)")
    pcx.add_argument("--budget", type=_positive_int, default=8000, help="với --retrieve: token ước tính (mặc định 8000, tối thiểu 256)")
```
Ca kiểm của T-5523 (`tests/test_retrieval_cli.py`, dựng trên repo git tạm có PLAN): tắt cờ so với bật cờ — gỡ khoá `retrieval` thì
từng khoá cũ bằng nhau; `--budget` truyền xuống (`budget.limit`) và `tokens(retrieval) ≤ limit`; chế độ chữ không đổi khi có cờ;
`--budget 0` bị bộ phân tích từ chối (exit 2) và `--help` nêu `--retrieve`/"chỉ với --json"; `import_module` giả lỗi `ImportError`
→ `status: fallback` mà phần còn lại không đổi; chạy `install.py` thật vào thư mục tạm rồi `xt.py context --retrieve` ở dự án cài:
không có `.xtemplates/scripts/xt_context`, `status: fallback`, `fallback_reason` chứa "không có trong bản cài", exit 0, các khoá còn lại
bằng khi không có cờ.
- Khối `retrieval` đúng §2.3, thêm `backend_reason` và mỗi mục thêm `text` (chỉ `full`/`skeleton`: byte nguồn đã đối chiếu).
  Chế độ thử theo thứ tự xếp hạng: `full` (nguyên thân) → `skeleton` (decorator tới hết dòng `def`/`class`) → `location`;
  `full` lớn hơn nửa budget (`FULL_SHARE`) bị hạ xuống `skeleton`; không vừa mọi chế độ thì bỏ. Hạ chế độ hay bỏ mục ghi ở
  `read_next` (≤ 10 mục, vị trí và lý do). Block một dòng không có skeleton riêng.
- **Budget** (mặc định 8 000, tối thiểu 256, token ước tính = ceil(byte JSON gọn UTF-8 / 4)) tính trên **cả khối** gồm metadata,
  nội dung và `read_next`; mỗi mục chỉ nhận khi cả khối vẫn ≤ budget, nên `tokens(khối) ≤ budget.used ≤ budget.limit` ở mọi
  budget (test quét 256…16 000). `used` là cận trên (trường đếm đặt trước bằng giá trị lớn nhất rồi thay bằng giá trị thật).
- **Đối chiếu nguồn khi đọc**: đọc lại tệp và so sha256 của `[start, end)` với bản ghi index; lệch (kể cả sửa cùng kích thước) hay
  tệp mất thì bỏ mục, đếm vào `dropped`, `status: partial`, ghi `read_next` "nguồn đã đổi sau khi lập index". `status`: `ok`
  (không mục nào bị bỏ/lệch), `partial`, `fallback` (budget < 256, không có tệp Python đủ điều kiện, không có block khớp, lỗi
  I/O/SQLite khi truy xuất; `fallback_reason` nêu lý do; lệnh vẫn thoát 0 với phần còn lại của gói cũ).
- `files:` của task là tín hiệu ưu tiên (`prefer_files`, mặc định bật): block thuộc tệp/thư mục khai xếp trước, giữ thứ tự xếp hạng
  trong từng nhóm. Mục `files:` so như `files:` của PLAN (`xt_parallel.in_scope`): trùng, dưới thư mục, glob từng đoạn, `**`
  (gộp `**/**` liên tiếp), `.` = cả repo; mục rỗng không khớp gì. Truy vấn = spec + Gate + `files:`; exact cho định danh có dạng mã trong đó, lexical cho phần còn lại. Mặc định
  `prefer_files` và `FULL_SHARE` là giá trị khởi đầu, chọn lại trên tập `tune` ở T-5516.
- **Chỉ đọc**: không tạo/sửa/xoá tệp (test so mtime và byte mọi tệp ngoài `.git`, và byte `.git/index`: `git` chạy với
  `--no-optional-locks`); không lộ đường dẫn tuyệt đối; tất định (hai lần chạy cùng kết quả).
- **Dự án đã cài**: `xt_context` chỉ ở repo khung (không vào `.pyz`, bộ cài hay digest), nên ở dự án đích `--retrieve` trả
  `status: fallback`, `fallback_reason: "xt_context không có trong bản cài"` và vẫn thoát 0 với gói cũ nguyên vẹn (T-5523 kiểm bằng
  `install.py` thật rồi `xt.py context --retrieve` ở dự án cài). Đưa `xt_context` vào bản cài là quyết định riêng (đổi digest `.pyz`).
- Số đo thô (máy 4 CPU, repo này, task T-5515): mỗi lần gọi dựng index nguội ~10 giây; ở 2 000 token: 7 mục `full`, 53 bị bỏ; ở
  8 000: 28 `full` + 4 `skeleton`. Chưa phải kết luận; T-5516 chấm theo bộ nhãn và quyết có cần giữ index giữa các lần gọi.

### 2.16 Báo cáo P0 ngoại tuyến (T-5516)
Mã: `scripts/xt_eng/retrieval_report.py` (gọi qua `retrieval_eval.py report [--write]` và `check <báo cáo>`); số liệu `research/data/xce/offline.json`,
báo cáo `docs/ops/XCE-OFFLINE.md` (máy sinh, không sửa tay). 0 USD: không gọi mô hình hay mạng.
- **Nhánh B** (cùng bộ task, nhãn và snapshot với A0/A1 ở §2.7): **B1** = exact + lexical BM25 trên spec/Gate/đường dẫn, đóng gói theo
  budget bằng `xt_context.pack`; **B2** = B1 + `prefer_files` (block thuộc `files:`/đường dẫn đổi/tệp test của task xếp trước). Index dựng
  từ blob của snapshot (`index.build_from` với bộ đọc `git`, dùng lại bản ghi cùng băm), không chạm cây làm việc; mỗi mục `full`/
  `skeleton` đối chiếu sha256 với blob (`pack_index`), nên "nguồn khớp" đo được. Ba budget 2 000 / 8 000 / 16 000; ước lượng §2.15
  (cả khối JSON, chặt hơn baseline đếm theo mục).
- **Số báo cáo**: recall-any/full, precision byte, nguồn khớp, đủ block, theo budget × tập (`eval`/`tune`/`all`) × lớp; trạng thái pack; task
  thiếu nhãn; thời gian nguội/ấm/cập nhật/một truy vấn và kích thước index (**phụ thuộc máy, không kiểm**); manifest (upto, sha256 tasks và
  labels, tham số, lệnh tái lập).
- **Quyết định** (`decide`, tất định từ số ở 8 000/eval): `stop-baseline` nếu A0/A1 đã đạt mốc §2.8 (any ≥ 0,90, full ≥ 0,80, nguồn
  100 %); `open-pilot` nếu B đạt mốc; `continue-p1` nếu B hơn baseline mà chưa đạt; `stop-no-gain` nếu không hơn (§2.11). Cũng ghi có giữ
  tín hiệu `files:` (B2 so B1).
- **Kiểm** (`check REPORT`, không cần git, chạy được trên CPython 3.13): `data_sha256` khớp tasks/labels, quyết định tính lại bằng số trong
  `offline.json`, báo cáo Markdown bằng đúng `render_md(offline.json)`. Sinh lại cần lịch sử git đầy đủ và CPython ≥ 3.14 (bộ dữ liệu
  có cú pháp 3.14; trên 3.13 `check` baseline lệch ở A0 XCE-R03 — có sẵn từ trước).

### 2.17 Tín hiệu đồ thị một bước (T-5517)
Mã: `scripts/xt_context/graph.py` (hàm thuần: `parse_log`, `cochange_neighbours`, `import_neighbours`, `merge`), `search.lexical(scope=)`,
`pack.pack_index(expand=, policy=)`; nhánh đo `G-<tín hiệu>-<k>` trong `retrieval_report.py`. Tắt `expand` thì kết quả **y nguyên** (B2).
- **Tín hiệu** (mỗi tín hiệu cho `{tệp lân cận: lý do}` của tệp hạt giống = tệp của 10 hit đầu): `imp` = import một bước qua cạnh **chắc**
  (`static`, đồ thị T-5403; `deferred`/`optional`/`typing`/`dynamic` và import chưa giải được bị loại, cả hai chiều); `co` = tệp
  `.py` từng đổi cùng commit trong 400 commit gần nhất **trước** snapshot (bỏ commit > 30 tệp `.py` và commit một tệp); `both` = hợp.
  Tối đa k ∈ {3, 5, 10} tệp lân cận mỗi hạt giống, hoà thì theo tên. Không dựng parser mới (T-5403 đã có); đồ thị call/test chưa làm vì
  trần mức tệp của import đã bằng 0 (dưới).
- **Ghép**: block khớp truy vấn (BM25 trên cả index, lọc theo tệp lân cận, tối đa 20) ghép vào danh sách hit theo `interleave` (xen kẽ
  1:1) hoặc `append` (sau 60 hit chính; ở 8k không bao giờ vào kịp budget nên trùng B2 — thăm dò, không đưa vào báo cáo).
- **Clone nông / lịch sử thiếu**: `git log` không đọc được SHA thì bảng đồng thay đổi rỗng và nhánh G = B2; không bao giờ lỗi. Số
  commit đọc/dùng được/bỏ ghi trong báo cáo.
- **Quy trình chọn**: chọn cấu hình theo recall-any ở 8k trên tập `tune` (hoà: đứng trước), đo lợi so với B2 trên `eval`; điểm dừng
  D-852: lợi < 0,15 → `stop-p1` (dừng P1/P2, giữ Explore, không mở pilot).
- **Kết quả** (8k): `G-imp-*` 18/79 (0,23) < B2 20/79 (0,25) trên eval; `G-co-*`/`G-both-*` tốt hơn B2 trên tune (16–17/82 so 13/82) nhưng
  **kém hơn** trên eval (16–17/79); cấu hình chọn `G-co-3`: lợi −0,04 → **dừng P1/P2** (D-853).
- **Chẩn đoán** (trần mức tệp): tệp của nhãn nằm trong hạt giống ở 54/79 (eval) nhưng recall block chỉ 20/79; import một bước không thêm tệp
  nhãn nào (54 → 54); đồng thay đổi đưa trần lên 78/79 nhưng kéo thêm ~8 tệp mỗi task, và BM25 không chọn được đúng block trong các tệp
  đó. Nút thắt là **chọn block trong tệp**, không phải tìm tệp; đồ thị không giải được. Hướng còn lại (ranker cấp block) cần model và
  tiền thật, ngoài phạm vi P1 ngoại tuyến.

## 3. Ca biên (Given/When/Then)
- Given query của task chứa SHA commit sửa của chính nó, When `check`, Then báo lộ diff tương lai.
- Given query `fix` không còn nguyên văn ở PLAN của snapshot, Then báo lộ tương lai.
- Given nhãn trỏ tên tệp sau đổi tên (không có ở snapshot), Then "nhãn trỏ ra ngoài snapshot"; Given sha256 lệch, Then "nhãn
  lệch nguồn".
- Given task không có nhãn, Then `check` báo thiếu nhãn và bộ chấm ghi `chưa đo`, đếm `missing_labels`, không tính 0.
- Given A0 chỉ trả vị trí (0 byte nội dung), Then precision `chưa đo` (mẫu số 0).
- Given `tasks.json` có khoá ngoài `id/class/split/group/snapshot/query`, Then từ chối (nhãn có thể lộ cho bộ truy xuất).
- Given snapshot không phải cha first-parent của commit sửa, Then báo lỗi.
- Given tệp CRLF, Unicode, decorator nhiều dòng, method async, lớp lồng, Then khoảng byte/dòng khớp byte nguồn.
- Given tệp binary, CR đơn lẻ, không UTF-8, lỗi cú pháp, symlink ra ngoài hay tên nhạy cảm, Then không đọc, không có block.
- Given chạy `manifest` hai lần cùng `--upto`, Then cùng tệp; tệp đã có khác nội dung thì không ghi đè.

## 4. Không làm
Không trích block ngôn ngữ khác Python (T-5518), không index hay BM25 (T-5514), không pack (T-5515), không ranker (T-5520),
không đổi `xt.py`, không chạy agent hay đo usage thật.

## 5. Kiểm
- `python3 -m unittest tests.test_retrieval_eval` (repo git tổng hợp; phủ 100 % dòng và nhánh của `scripts/xt_eng/retrieval_eval.py`).
- `python3 scripts/xt_eng/retrieval_eval.py check`: bộ dữ liệu và `baseline.json` khớp bản máy sinh (cần lịch sử đầy đủ).
- Tái lập: `python3 scripts/xt_eng/retrieval_eval.py manifest --upto <upto>` rồi `baseline --write`.
