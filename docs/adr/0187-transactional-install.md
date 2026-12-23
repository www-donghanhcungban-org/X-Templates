# ADR-0187: Cài theo giao dịch chạy thử trên bản chép, lùi bản bằng hoàn lại commit nâng

- **Trạng thái:** Đề xuất ngày 2026-12-24, chờ phiên chính ghi số quyết định (T-5838; R-73 của
  [hồ sơ quét](../../research/2026-12-23-deep-scan-v3.49.0.md)).
- **Thực hiện:** [SPEC-upgrade-by-scale](../specs/SPEC-upgrade-by-scale.md) mục 3, INS-01…INS-05.
- **Sửa một điểm của:** [ADR-0068](0068-software-factory-direction.md), câu "lùi bản = cài lại bằng bản khung cũ".

## Bối cảnh

Diễn tập nâng 3.34.0 → 3.49.0 trên bản chép của hai dự án thật
([UPGRADE-REHEARSAL](../ops/UPGRADE-REHEARSAL.md)) cho hai dữ kiện:

- `git revert` commit nâng trả cây về đúng từng byte và mode. Cài lại bằng bản khung cũ thì còn hơn 180 tệp mới, và
  `settings.json` vẫn gọi hook mới bên cạnh guard cũ.
- Một lần nâng đổi hơn 540 đường dẫn. Bộ cài ghi từng tệp an toàn nhưng đứt giữa chừng thì cây nằm giữa hai bản; cách sửa duy
  nhất là chạy lại.

SPEC đòi kế hoạch có mã băm, áp dụng đúng kế hoạch, journal, phục hồi và biên nhận, đặt cạnh đường cài mặc định.

## Phương án

1. **Viết lại luật cài thành danh sách thao tác.** Rõ nhất về mặt mô hình, nhưng hai bộ luật song song sẽ lệch nhau: `install.py`
   có hơn mười nhóm quyết định (hash, settings, `xt.yaml`, gói, gương Codex, đổi tên từ bản 2.x).
2. **Chạy chính `install.py` trên một bản chép của dự án rồi so hai cây.** Một bộ luật. Đổi lại phải chép dự án, mỗi lần khoảng 2 giây
   ở hai dự án đã đo.
3. **Chụp ảnh cả dự án rồi trả lại khi lỗi.** Đơn giản, nhưng không có kế hoạch để duyệt và đè mất sửa đổi của người dùng làm trong
   lúc chờ phục hồi.

## Quyết định

1. Chọn phương án 2, đặt ở `scripts/xt_upgrade_txn.py`. `--write-plan` ghi hiệu của hai cây. `--apply-plan` làm lại đúng việc đó và
   chỉ ghi khi từng thao tác trùng kế hoạch, nên mọi đầu vào mà bộ cài đọc đều được kiểm, kể cả tệp không có trong kế hoạch.
2. Đường cài mặc định giữ nguyên. Hai đường dùng chung khoá `flock`. Còn giao dịch dở thì đường mặc định dừng và chỉ sang
   `--recover`.
3. Journal, bản sao lưu và biên nhận ở `<dự án>/.xt-install/`, có `.gitignore` riêng nên git không thấy. Chỗ này luôn cùng hệ tệp với
   gốc dự án và dùng được cả khi dự án chưa có git.
4. Nguồn được khoá bằng `source.tree_sha256`, tính trên các tệp bộ cài đọc, thay cho `archive_sha256` mà SPEC đề xuất. Người dùng chạy
   từ cây đã giải nén nên không còn tệp `.tar.gz` để băm, và chính cây đó mới là thứ được cài.
5. Phục hồi mặc định trả về bản cũ. Chỉ hoàn tất khi journal đã tới bước kiểm và mọi tệp đúng dấu vết sau cài. Gặp tệp bị sửa ngoài
   giao dịch thì không trả tệp nào, nêu danh sách và chờ người. Từng tệp được so lại ngay trước khi trả về; người dùng sửa đúng lúc đó
   thì dừng ở đó, giữ bản sao lưu và journal.
6. Từ chối trước khi ghi, có lý do: git hook (nằm ngoài cây, cần `--no-git-hooks`), `--stage-init`, thư mục con của repo git, hệ tệp khác,
   hệ điều hành khác Linux.
7. Hướng dẫn lùi bản của khung đổi thành `git revert` commit nâng. Khi cài lại bản cũ, trình cài nêu các tệp nó bỏ lại. Git hook nằm
   ngoài commit nên gỡ tay.
8. Không tin `.xt-install/` có sẵn: nó có thể đến cùng một repo tải về. Bộ cài từ chối (`INVALID_STATE`) khi thư mục này là liên kết,
   đang được git theo dõi, sai dạng, hoặc có thao tác trỏ ra ngoài dự án, vào `.git` hay qua một liên kết. Có `.git` mà git không
   trả lời được (repo của người dùng khác, thiếu git) cũng từ chối. Kế hoạch không được có thao tác nằm dưới một tệp hay liên kết
   của chính nó. Liên kết ở thư mục cha được kiểm lại ngay trước mỗi lần ghi.
9. Repo lồng trong dự án (worktree, submodule) và `.xt-install/` của dự án con không được chép, không được so. Bộ cài cần ghi vào đó thì
   từ chối.

## Hệ quả

- Kế hoạch gắn với đường dẫn và HEAD của một dự án, nên không dùng lại được cho dự án khác hay sau một commit mới.
- `git clean -fdx` xoá cả `.xt-install/`. Chạy lệnh đó khi còn giao dịch dở là mất bản sao lưu; lúc đó dùng git để lùi.
- Bản chép thử nằm ở thư mục tạm, quyền 0700, và chứa cả tệp git bỏ qua như khoá cục bộ. Tiến trình bị giết thì bản chép ở lại tới lần
  gọi kế cho cùng dự án, kể cả `--recover`, hoặc tới `xt.py tmp-clean`.
- Thư mục dữ liệu lớn không phải repo riêng vẫn bị chép. Thư mục tạm đầy thì bộ cài dừng trước khi đụng dự án; đặt `TMPDIR` sang ổ rộng
  hơn.
- Giữa lần so cuối và lần đổi tên của một tệp vẫn còn một khoảng rất ngắn mà sửa đổi có thể mất. Hệ điều hành không có thao tác so rồi
  đổi, nên đừng sửa tệp khung trong lúc `--apply-plan` hay `--recover` đang chạy.
- Chưa chuyển `xt.py upgrade open-pr` sang đường này: nó làm trong bản chép dùng một lần và phục hồi bằng cách bỏ bản chép.
- Điều kiện để xét chuyển mặc định: đường này đã nâng thật ít nhất hai dự án và git hook ghi được vào journal.

## Cách gỡ

Xoá mô-đun, ba cờ và đoạn kiểm giao dịch dở trong `install_guarded`. Dự án đã dùng chỉ cần xoá `.xt-install/` khi không còn giao dịch dở.
