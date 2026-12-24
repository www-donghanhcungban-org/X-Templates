"""So trước khi ghi blueprint (ADR-0183, T-5807): mọi đường làm mất trạng thái phải dừng và nêu ID; `--refresh`; đích lạ."""

from __future__ import annotations

import io
import os
import re
import shlex
import shutil
import sys
import tempfile
import unittest
import unittest.mock
from contextlib import chdir, redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt
import xt_blueprint
from test_xt import make_framework
from xt_app import api_compose, server

WAIVER = ' — Miễn: hoãn V2 · Duyệt: "được, để V2" 2026-12-01 · Hạn: 2027-03-01'


def states(*paths: Path) -> dict[str, tuple[str, str]]:
    """ID → (ô trạng thái, chữ + ghi chú sau mức) của mọi mục."""
    lines = (ln for p in paths if p.exists() for ln in p.read_text(encoding="utf-8").splitlines())
    return {m["id"]: (m["state"], m["text"]) for m in map(xt.ITEM_RE.match, lines) if m}


def tick(*paths: Path) -> None:
    """Đánh dấu đạt mọi mục, kèm bằng chứng riêng của từng mục."""
    for p in paths:
        text = p.read_text(encoding="utf-8")
        p.write_text(
            re.sub(r"^- \[ \] (`([A-Z0-9-]+)`.*)$", r"- [x] \1 — Bằng chứng: e/\2.txt", text, flags=re.M), "utf-8"
        )


class DiffCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.fw = make_framework(self.tmp)
        self.bp = self.tmp / "BLUEPRINT.md"
        self.bl = self.tmp / "BLUEPRINT-BACKLOG.md"

    def run_xt(self, *args: object) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = xt.main(["--framework", str(self.fw), "compose", *(str(a) for a in args)])
        return rc, out.getvalue(), err.getvalue()

    def compose(self, *args: object) -> tuple[int, str, str]:
        return self.run_xt("--out", self.bp, *args)

    def start(self, *args: object) -> None:
        """Bản đầu đã đánh dấu đạt hết."""
        rc, _, err = self.compose("--profile", "web-app", *args)
        self.assertEqual(rc, 0, err)
        tick(*[p for p in (self.bp, self.bl) if p.exists()])

    def edit(self, path: Path, old: str, new: str) -> None:
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def snapshot(self) -> dict[str, bytes]:
        return {p.name: p.read_bytes() for p in self.tmp.glob("*.md")}

    def refuse(self, *args: object, ids: tuple[str, ...] = (), says: tuple[str, ...] = ()) -> str:
        """Lệnh dừng với exit 1, không đổi byte nào, và nêu đủ ID cùng lý do."""
        before = self.snapshot()
        rc, out, err = self.compose(*args)
        self.assertEqual((rc, out), (1, ""), err)
        self.assertEqual(self.snapshot(), before)
        for text in (*ids, *says, "chưa ghi gì", "--accept-drop"):
            self.assertIn(text, err)
        self.assertNotIn("↺", err)
        return err


class LossTest(DiffCase):
    def test_profile_change_then_accept(self) -> None:
        self.start("--scale", "S")
        err = self.refuse(
            "--profile", "cli-tool", ids=("BE-API-001", "PRF-WEB-001"), says=("đổi hồ sơ web-app → cli-tool", " (2): ")
        )
        self.assertIn("compose --refresh --out", err)
        rc, out, err = self.compose("--profile", "cli-tool", "--accept-drop")
        self.assertEqual(rc, 0, err)
        self.assertIn("✓ Đã ghi", out)
        self.assertIn("⚠ Đã bỏ theo --accept-drop.", err)
        self.assertEqual(set(states(self.bp, self.bl)) & {"BE-API-001", "PRF-WEB-001"}, set())
        self.assertEqual(states(self.bp)["BASE-SEC-001"][0], "x")

    def test_forgotten_flags(self) -> None:
        cases = (
            (("--industry", "fintech"), "IND-FIN-001", "thiếu --industry fintech"),
            (("--add", "08-backend/cli-only"), "BE-CLI-001", "thiếu --add 08-backend/cli-only"),
            (("--include-may",), "BASE-SEC-003", "thiếu --include-may"),
        )
        for flags, lost, why in cases:
            with self.subTest(why=why):
                self.start("--scale", "M", *flags)
                self.refuse("--profile", "web-app", ids=(lost,), says=(why, " (1): "))
                self.assertEqual(self.compose("--profile", "web-app", *flags)[0], 0)
                self.assertEqual(states(self.bp, self.bl)[lost][0], "x")
                self.bp.unlink()
                self.bl.unlink()

    def test_feature_is_named_and_alone_loses_nothing(self) -> None:
        self.start("--scale", "M", "--feature", "auth", "--industry", "fintech")
        self.refuse("--profile", "web-app", says=("bỏ --feature auth", "thiếu --industry fintech"))
        rc, _, err = self.compose("--profile", "web-app", "--industry", "fintech")
        self.assertEqual(rc, 0, err)  # bỏ feature chỉ đổi mức, không mục nào rơi

    def test_untouched_items_drop_freely(self) -> None:
        self.assertEqual(self.compose("--profile", "web-app", "--industry", "fintech")[0], 0)
        self.assertEqual(self.compose("--profile", "cli-tool")[0], 0)

    def test_note_without_tick_counts(self) -> None:
        self.assertEqual(self.compose("--profile", "web-app", "--industry", "fintech")[0], 0)
        self.edit(self.bp, "`IND-FIN-001`", "`IND-FIN-001`")
        line = next(ln for ln in self.bp.read_text(encoding="utf-8").splitlines() if "`IND-FIN-001`" in ln)
        self.edit(self.bp, line, line + " chữ tự do của dự án")
        self.refuse("--profile", "web-app", ids=("IND-FIN-001",))

    def test_framework_demotes_item_to_may(self) -> None:
        self.start("--scale", "S")
        api = self.fw / "08-backend" / "api.md"
        api.write_text(
            api.read_text(encoding="utf-8").replace("`BE-API-001` **MUST**", "`BE-API-001` **MAY**"), encoding="utf-8"
        )
        self.refuse("--profile", "web-app", ids=("BE-API-001",), says=("khung đã đổi",))
        self.assertEqual(self.compose("--refresh", "--include-may")[0], 0)
        self.assertEqual(states(self.bp, self.bl)["BE-API-001"][0], "x")

    def test_long_list_is_cut(self) -> None:
        loss = xt_blueprint.StateLoss([("vì thế", [f"A-{n:03d}" for n in range(25)]), ("trùng", ["A-000"])])
        self.assertIn(" (25): A-000, ", str(loss))
        self.assertIn("A-019 … và còn 5 mục", str(loss))
        self.assertNotIn("A-020", str(loss))
        self.assertEqual(len(loss.removed), 25)

    def test_rerun_commands_work(self) -> None:
        self.start("--scale", "S", "--industry", "fintech")
        err = self.refuse("--profile", "web-app")
        cmds = [shlex.split(ln.split(": ", 1)[1]) for ln in err.splitlines() if ": python3 " in ln]
        self.assertEqual(len(cmds), 2)
        self.assertEqual(Path(cmds[0][1]).resolve(), ROOT / "scripts" / "xt.py")
        for cmd in cmds:
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(xt.main(cmd[2:]), 0, cmd)
        self.assertNotIn("IND-FIN-001", states(self.bp, self.bl))  # lệnh thứ hai: chấp nhận mất

    def test_default_framework_is_not_repeated_in_command(self) -> None:
        args = xt.build_parser().parse_args(
            ["compose", "--profile", "web-app", "--scale", "S", "--out", "B.md", "--full"]
        )
        args.framework, args.refresh, args.include_may = xt.DEFAULT_FRAMEWORK, True, True
        err = io.StringIO()
        with redirect_stderr(err):
            xt_blueprint._print_loss(xt, args, xt_blueprint.StateLoss([("x", ["A-001"])]))
        self.assertNotIn("--framework", err.getvalue())
        self.assertNotIn("Giữ cấu hình cũ", err.getvalue())  # lần này đã là --refresh
        self.assertIn("--include-may --full --out B.md --accept-drop", err.getvalue())


class BrokenPairTest(DiffCase):
    def test_backlog_file_missing(self) -> None:
        self.start("--scale", "S")
        self.bl.unlink()
        says = ("BLUEPRINT-BACKLOG.md mất", "không biết đã mất trạng thái nào", f"git restore -- {self.bl}\n")
        self.assertNotIn("Giữ cấu hình cũ", self.refuse("--profile", "web-app", says=says))
        self.bl.write_text("\n", encoding="utf-8")  # tệp rỗng cũng là mất
        self.refuse("--refresh", says=("BLUEPRINT-BACKLOG.md mất",))
        self.assertEqual(self.compose("--refresh", "--accept-drop")[0], 0)
        self.assertEqual(states(self.bp)["BASE-SEC-001"][0], "x")

    def test_main_file_missing(self) -> None:
        self.start("--scale", "S")
        self.bp.unlink()
        self.refuse("--profile", "web-app", says=("còn BLUEPRINT-BACKLOG.md nhưng mất BLUEPRINT.md",))
        self.refuse("--profile", "cli-tool", ids=("BE-API-001",), says=("không đọc được cấu hình của bản cũ",))
        self.assertEqual(self.compose("--profile", "web-app", "--accept-drop")[0], 0)
        self.assertEqual(states(self.bl)["BE-API-001"][0], "x")  # phần còn đọc được vẫn mang sang

    def test_backlog_key_removed(self) -> None:
        self.start("--scale", "S")
        want = states(self.bp, self.bl)
        self.edit(self.bp, "backlog: BLUEPRINT-BACKLOG.md\n", "")
        self.assertEqual(self.compose("--profile", "web-app")[0], 0)  # `layout: split` đủ để biết cặp
        self.assertEqual(states(self.bp, self.bl), want)
        # tệp định dạng 1 không có `layout`: mục chỉ còn ở backlog được nêu tên
        text = re.sub(r"^(?:backlog|layout|format): .*\n", "", self.bp.read_text(encoding="utf-8"), flags=re.M)
        self.bp.write_text(text, encoding="utf-8")
        self.refuse("--profile", "web-app", ids=("BE-API-001", "PRF-WEB-001"), says=("tệp chính không khai",))
        self.assertEqual(self.compose("--profile", "web-app", "--accept-drop")[0], 0)

    def test_backlog_with_other_name(self) -> None:
        self.start("--scale", "S")
        self.bl.rename(self.tmp / "KHAC.md")
        self.edit(self.bp, "backlog: BLUEPRINT-BACKLOG.md", "backlog: KHAC.md")
        self.refuse("--profile", "web-app", says=("khai backlog `KHAC.md`",))
        shutil.copy(self.tmp / "KHAC.md", self.bl)  # đủ cả hai tệp: không có gì để lấy lại từ git
        self.assertNotIn("git restore", self.refuse("--profile", "web-app", says=("khai backlog `KHAC.md`",)))

    def test_leftover_backlog_after_full_is_fine(self) -> None:
        self.start("--scale", "S")
        want = states(self.bp, self.bl)
        for args in (("--full",), ("--refresh",), ("--refresh", "--no-full")):
            with self.subTest(args=args):
                rc, _, err = self.compose(*args, *(() if "--refresh" in args else ("--profile", "web-app")))
                self.assertEqual(rc, 0, err)
                got = states(self.bp) if args[-1] != "--no-full" else states(self.bp, self.bl)
                self.assertEqual(got, want)


class UnreadableLineTest(DiffCase):
    def test_star_and_plus_bullets_are_read(self) -> None:
        """R-15: `* [x]` từng bị bỏ khi ghép mà không báo."""
        self.start("--scale", "S")
        want = states(self.bp, self.bl)
        self.edit(self.bp, "- [x] `BASE-SEC-001`", "* [x] `BASE-SEC-001`")
        self.edit(self.bl, "- [x] `BE-API-001`", "+ [x] `BE-API-001`")
        self.assertEqual(self.compose("--refresh")[0], 0)
        self.assertEqual(states(self.bp, self.bl), want)

    def test_malformed_rows_stop(self) -> None:
        for bad in ("  - [x] `BASE-SEC-001`", "- [-] `BASE-SEC-001`", "- [x] BASE-SEC-001"):
            with self.subTest(bad=bad):
                self.start("--scale", "S")
                self.edit(self.bp, "- [x] `BASE-SEC-001`", bad)
                self.refuse("--refresh", ids=("BASE-SEC-001",), says=("Dòng không đọc được",))
                self.bp.unlink()
                self.bl.unlink()

    def test_blank_malformed_row_of_framework_is_rebuilt(self) -> None:
        self.assertEqual(self.compose("--profile", "web-app")[0], 0)
        self.edit(self.bp, "- [ ] `BASE-SEC-001`", "  - [ ] `BASE-SEC-001`")
        self.assertEqual(self.compose("--refresh")[0], 0)
        self.assertIn("\n- [ ] `BASE-SEC-001`", self.bp.read_text(encoding="utf-8"))
        with self.bp.open("a", encoding="utf-8") as f:
            f.write("\n  - [ ] `HM-X-001` **MUST** mục riêng thụt lề\n")
        self.refuse("--refresh", ids=("HM-X-001",))  # mục riêng của dự án thì không dựng lại được

    def test_same_id_twice(self) -> None:
        self.start("--scale", "S")
        want = states(self.bp, self.bl)
        row = next(ln for ln in self.bp.read_text(encoding="utf-8").splitlines() if "`BASE-SEC-001`" in ln)
        text = self.bl.read_text(encoding="utf-8")
        for extra in (row, row.replace("**MUST**", "**SHOULD**"), row.replace("[x]", "[ ]").split(" — ")[0]):
            self.bl.write_text(f"{text}\n{extra}\n", encoding="utf-8")  # giống hệt, khác mức, hoặc chưa đánh dấu
            self.assertEqual(self.compose("--refresh")[0], 0)
            self.assertEqual(states(self.bp, self.bl), want)
        self.bl.write_text(f"{text}\n{row.replace('e/BASE', 'khac/BASE')}\n", encoding="utf-8")
        self.refuse("--refresh", ids=("BASE-SEC-001",), says=("hai nơi ghi khác nhau",))


class ForeignTargetTest(DiffCase):
    def test_never_overwrites_other_files(self) -> None:
        """R-13: `--out README.md` từng xoá sạch nội dung với exit 0."""
        readme = self.tmp / "README.md"
        for body in (b"# Chu tay\n", b"---\nkind: note\n---\nx\n", b"\xff\xfe", b"---\nten-khoa: 1\n---\n"):
            for flags in ((), ("--accept-drop",), ("--scale", "S"), ("--full",)):
                with self.subTest(body=body, flags=flags):
                    readme.write_bytes(body)
                    before = self.snapshot()
                    rc, out, err = self.run_xt("--profile", "web-app", "--out", readme, *flags)
                    self.assertEqual((rc, out), (2, ""))
                    self.assertIn(f"{readme} có sẵn và không phải tệp `kind: blueprint`", err)
                    self.assertEqual(self.snapshot(), before)

    def test_backlog_target_too(self) -> None:
        self.bl.write_text("việc riêng\n", encoding="utf-8")
        rc, _, err = self.compose("--profile", "web-app", "--accept-drop")
        self.assertEqual(rc, 2)
        self.assertIn("BLUEPRINT-BACKLOG.md có sẵn", err)
        self.assertEqual((self.bl.read_text(encoding="utf-8"), self.bp.exists()), ("việc riêng\n", False))

    def test_empty_target_is_free(self) -> None:
        self.bp.write_text("\n", encoding="utf-8")
        self.assertEqual(self.compose("--profile", "web-app", "--scale", "S")[0], 0)

    def test_library_call_is_guarded(self) -> None:
        self.bp.write_text("chữ tay\n", encoding="utf-8")
        with self.assertRaises(xt_blueprint.ForeignTarget):
            xt.compose_write(self.fw, "web-app", [], "S", False, self.bp, accept_drop=True)


class RefreshTest(DiffCase):
    def test_reads_whole_configuration(self) -> None:
        flags = ("--industry", "fintech", "--add", "08-backend/cli-only", "--feature", "auth", "--include-may")
        self.start("--scale", "M", *flags)
        want, front = states(self.bp, self.bl), self.bp.read_text(encoding="utf-8").split("\n---\n")[0]
        with chdir(self.tmp):  # không `--out`: BLUEPRINT.md
            rc, out, err = self.run_xt("--refresh")
        self.assertEqual(rc, 0, err)
        self.assertIn("✓ Đã ghi BLUEPRINT.md + BLUEPRINT-BACKLOG.md", out)
        self.assertIn("ghép lại theo cấu hình của BLUEPRINT.md: --profile web-app --scale M --industry fintech", err)
        self.assertEqual(states(self.bp, self.bl), want)
        self.assertEqual(self.bp.read_text(encoding="utf-8").split("\n---\n")[0], front)

    def test_given_flags_win(self) -> None:
        self.start("--scale", "S", "--include-may")
        rc, _, err = self.compose("--refresh", "--scale", "M", "--industry", "fintech")
        self.assertEqual(rc, 0, err)
        cfg = xt.blueprint_config(self.bp)
        self.assertEqual((cfg.scale, cfg.industries, cfg.include_may), ("M", ["fintech"], True))
        self.refuse("--refresh", "--no-include-may", ids=("BASE-SEC-003",), says=("thiếu --include-may",))
        err = self.refuse("--refresh", "--profile", "cli-tool", says=("đổi hồ sơ",))
        self.assertNotIn("Giữ cấu hình cũ", err)

    def test_needs_a_readable_blueprint(self) -> None:
        for body, says in (
            (None, "chưa có"),
            ("", "chưa có"),
            ("---\nkind: blueprint\nscale: S\n---\n", "hồ sơ hoặc quy mô"),
        ):
            with self.subTest(body=body):
                if body is not None:
                    self.bp.write_text(body, encoding="utf-8")
                rc, out, err = self.compose("--refresh")
                self.assertEqual((rc, out), (2, ""))
                self.assertIn(says, err)
        rc, _, err = self.run_xt()
        self.assertEqual(rc, 2)
        self.assertIn("cần --profile, hoặc --refresh", err)

    def test_project_keys_quotes_and_comments_are_tolerated(self) -> None:
        self.start("--scale", "S", "--industry", "fintech")
        want = states(self.bp, self.bl)
        self.edit(self.bp, "kind: blueprint\n", 'kind: "blueprint"  # máy sinh\nreviewed-by: lead\n\n')
        self.edit(self.bp, "industries: [fintech]", 'industries: ["fintech"] # ngành')
        self.bp.write_bytes(self.bp.read_bytes().replace(b"\n", b"\r\n"))
        rc, _, err = self.compose("--refresh")
        self.assertEqual(rc, 0, err)
        self.assertEqual(states(self.bp, self.bl), want)

    def test_format_1_file(self) -> None:
        self.start("--scale", "S", "--include-may", "--full")
        want = states(self.bp)
        text = re.sub(
            r"^(?:format|framework|include_may|layout|compose_id): .*\n",
            "",
            self.bp.read_text(encoding="utf-8"),
            flags=re.M,
        )
        self.bp.write_text(text, encoding="utf-8")
        self.edit(self.bp, "→ Kiểm: test contract. — Bằng", "→ Kiểm: cách cũ; Bằng")
        rc, _, err = self.compose("--refresh")
        self.assertEqual(rc, 0)
        self.assertIn("không mang được ghi chú (Bằng chứng/Kiểm/Miễn)", err)  # không tách được thì báo tên mục
        want["BE-API-001"] = ("x", "Lỗi theo RFC 9457. → Kiểm: test contract.")
        self.assertEqual((states(self.bp), self.bl.exists()), (want, False))
        self.assertIn("format: 2\n", self.bp.read_text(encoding="utf-8"))


class PlainNoteTest(DiffCase):
    """Mục của khung không có `→ Kiểm:`/`· Nguồn:`: ghi chú tự do của dự án không phải chữ yêu cầu."""

    def fresh(self) -> None:
        for p in (self.bp, self.bl):
            p.unlink(missing_ok=True)
        self.assertEqual(self.compose("--profile", "web-app", "--scale", "M", "--include-may")[0], 0)

    def refreshed(self) -> tuple[tuple[str, str], str]:
        rc, _, err = self.compose("--refresh")
        self.assertEqual(rc, 0, err)
        return states(self.bp, self.bl)["BASE-SEC-003"], err

    def test_state_and_note_survive(self) -> None:
        for state, note in (("x", " — xong ở PR #12"), ("~", " (để bản sau)"), ("x", " — xong — Bằng chứng: e/1.txt")):
            with self.subTest(note=note):
                self.fresh()
                row = "] `BASE-SEC-003` **MAY** Bug bounty."
                self.edit(self.bl, "- [ " + row, f"- [{state}{row}{note}")
                got, err = self.refreshed()
                self.assertEqual(got, (state, "Bug bounty." + note))
                self.assertNotIn("đổi chữ yêu cầu", err)

    def test_changed_text_still_resets(self) -> None:
        source = self.fw / "01-baseline" / "security.md"
        text = source.read_text(encoding="utf-8")
        cases = (
            ("Bug bounty.", "Bug bounty có thưởng."),
            ("Bug bounty.", "Bug"),
            ("Bug bounty. — có thưởng → Kiểm: hợp đồng.", "Bug bounty."),
            ("Bug bounty. — có thưởng → Kiểm: hợp đồng.", "Bug bounty. → Kiểm: hợp đồng."),
        )
        for old, new in cases:
            with self.subTest(old=old, new=new):
                source.write_text(text.replace("Bug bounty.", old), encoding="utf-8")
                self.fresh()
                self.edit(self.bl, "- [ ] `BASE-SEC-003`", "- [x] `BASE-SEC-003`")
                source.write_text(text.replace("Bug bounty.", new), encoding="utf-8")
                got, err = self.refreshed()
                self.assertEqual(got[0], " ")
                self.assertIn("đổi chữ yêu cầu", err)


class ChangedTextTest(DiffCase):
    def change(self, old: str, new: str) -> None:
        api = self.fw / "08-backend" / "api.md"
        text = api.read_text(encoding="utf-8")
        self.assertIn(old, text)
        api.write_text(text.replace(old, new), encoding="utf-8")

    def row(self) -> str:
        lines = [ln for p in (self.bp, self.bl) for ln in p.read_text(encoding="utf-8").splitlines()]
        return next(ln for ln in lines if "`BE-API-001`" in ln)

    def mark(self, state: str, note: str) -> None:
        old = self.row()
        self.edit(self.bp, old, old.replace("- [ ]", f"- [{state}]") + note)

    def test_waiver_survives_as_history_only(self) -> None:
        """R-15: lời duyệt từng mất hẳn khi khung đổi chữ. Nay còn đọc được nhưng không máy nào nhận là miễn trừ."""
        self.assertEqual(self.compose("--profile", "web-app", "--scale", "M")[0], 0)
        self.mark("~", WAIVER)
        self.assertEqual(xt.blueprint_status(self.bp)["bad_waivers"], [])
        self.change("Lỗi theo RFC 9457", "Lỗi theo RFC 9999")
        rc, _, err = self.compose("--refresh")
        self.assertEqual(rc, 0, err)
        self.assertIn("⚠ 1 mục đổi chữ yêu cầu", err)
        want = (
            r"- \[ \] `BE-API-001` \*\*MUST\*\* Lỗi theo RFC 9999\. → Kiểm: test contract\. — Cũ \(rev [0-9a-f]{8}, "
            r'trước đó \[~\]\) · ghi chú cũ: Miễn \(cũ\): hoãn V2 · Duyệt \(cũ\): "được, để V2" 2026-12-01 · '
            r"Hạn \(cũ\): 2027-03-01"
        )
        self.assertRegex(self.row(), rf"\A{want}\Z")
        self.assertIn("BE-API-001", xt.blueprint_status(self.bp)["stale"])
        # tự đổi ô thành [~] mà không xin duyệt lại: vẫn đỏ, kể cả khi viết lý do mới cạnh lời duyệt cũ
        first = self.row()
        for note in ("", " — Miễn: lại hoãn"):
            text = first.replace("- [ ]", "- [~]") + note + "\n"
            self.assertEqual(len(xt.blueprint_status_text(text)["bad_waivers"]), 1, text)
        # ghép lại, đổi mức, rồi khung đổi cả cách kiểm: không nhân đôi, không mất
        for args in ((), ("--scale", "S"), ("--scale", "M")):
            self.assertEqual(self.compose("--refresh", *args)[0], 0)
        self.assertEqual(self.row(), first)
        self.change("Kiểm: test contract.", "Kiểm: test khác.")
        self.assertEqual(self.compose("--refresh")[0], 0)
        self.assertEqual(self.row(), first.replace("Kiểm: test contract.", "Kiểm: test khác."))
        self.change("RFC 9999", "RFC 1111")  # đổi yêu cầu lần nữa khi mục còn mở
        self.assertEqual(self.compose("--refresh")[0], 0)
        self.assertEqual(self.row().split(" — Cũ ")[1], first.split(" — Cũ ")[1])

    def test_link_root_is_not_part_of_requirement(self) -> None:
        """Ghép ở nơi có gốc liên kết khác (`XT_FRAMEWORK_LINK`) từng đặt lại hàng loạt mục có liên kết về `[ ]`."""
        self.change("Lỗi theo RFC 9457", "Lỗi theo [nền](../01-baseline/security.md)")
        self.start("--scale", "S")
        self.assertIn("](.xtemplates/framework/01-baseline/security.md)", self.row())
        with unittest.mock.patch.dict(os.environ, {"XT_FRAMEWORK_LINK": "framework"}):
            rc, _, err = self.compose("--refresh")
        self.assertEqual(rc, 0, err)
        self.assertNotIn("đổi chữ yêu cầu", err)
        self.assertRegex(
            self.row(), r"\A- \[x\] .*\]\(framework/01-baseline/security\.md\).* — Bằng chứng: e/BE-API-001\.txt\Z"
        )
        self.change("../01-baseline/security.md", "../01-baseline/README.md")  # trỏ tệp khác thì vẫn là đổi yêu cầu
        self.assertIn("đổi chữ yêu cầu", self.compose("--refresh")[2])

    def test_old_check_command_is_not_run(self) -> None:
        self.assertEqual(self.compose("--profile", "web-app", "--scale", "M")[0], 0)
        self.mark("x", " — Kiểm: `test -f a`")
        self.change("Lỗi theo RFC 9457", "Lỗi theo RFC 9999")
        self.assertEqual(self.compose("--refresh")[0], 0)
        self.assertIn("· ghi chú cũ: Kiểm (cũ): `test -f a`", self.row())
        self.edit(self.bp, self.row(), self.row().replace("- [ ]", "- [x]"))
        self.assertEqual(xt.blueprint_checks(self.bp), {"checks": [], "unchecked_must": ["BE-API-001"]})
        self.edit(self.bp, self.row(), self.row() + " — Kiểm: `test -f b`")
        self.assertEqual([c["cmd"] for c in xt.blueprint_checks(self.bp)["checks"]], ["test -f b"])
        self.change("RFC 9999", "RFC 1111")  # đổi lần hai: lịch sử lần một còn nguyên
        self.assertEqual(self.compose("--refresh")[0], 0)
        self.assertIn("Kiểm (cũ): `test -f a` — Kiểm (cũ): `test -f b`", self.row())

    def test_free_note_kept_when_level_or_source_changes(self) -> None:
        def carry(old: str, new: str) -> tuple[str, list[str]]:
            dropped: list[str] = []
            return xt.carry_states(old, new, dropped=dropped)[0].splitlines()[0], dropped

        cases = (
            # (bản cũ, bản mới, dòng ra, ID không mang được ghi chú)
            ("- [x] `A-001` **MUST** a. · Nguồn: n xong ở PR 12", "- [ ] `A-001` **SHOULD** a. · Nguồn: n",
             "- [x] `A-001` **SHOULD** a. · Nguồn: n xong ở PR 12", []),
            ("- [x] `A-001` **MUST** a. → Kiểm: k1. · Nguồn: n — PR 12", "- [ ] `A-001` **MUST** a. → Kiểm: k2. · Nguồn: n",
             "- [x] `A-001` **MUST** a. → Kiểm: k2. · Nguồn: n — PR 12", []),
            ("- [x] `A-001` **MUST** a. → Kiểm: k1. · Nguồn: n", "- [ ] `A-001` **MUST** a. → Kiểm: k2. · Nguồn: n",
             "- [x] `A-001` **MUST** a. → Kiểm: k2. · Nguồn: n", []),
            ("- [x] `A-001` **MUST** a. → Kiểm: k1. · Nguồn: n cũ", "- [ ] `A-001` **MUST** a. → Kiểm: k2. · Nguồn: n",
             "- [x] `A-001` **MUST** a. → Kiểm: k2. · Nguồn: n", ["A-001"]),
        )  # fmt: skip
        for old, new, want, dropped in cases:
            with self.subTest(old=old):
                self.assertEqual(carry(old, new), (want, dropped))
        # đổi yêu cầu mà không tách được ghi chú: giữ cả phần sau nguồn; không có nguồn thì không có gì để giữ
        out, _ = carry("- [x] `A-001` **MUST** a. · Nguồn: n cũ, xong", "- [ ] `A-001` **MUST** b. · Nguồn: n")
        self.assertTrue(out.endswith("trước đó [x]) · ghi chú cũ: Nguồn (cũ): n cũ, xong"), out)
        out, _ = carry("- [x] `A-001` **MUST** a.", "- [ ] `A-001` **MUST** b. · Nguồn: n")
        self.assertTrue(out.endswith("trước đó [x])"), out)


class ApiTest(DiffCase):
    def post(self, **body: object) -> tuple[int, dict[str, object]]:
        return api_compose._blueprint(server.Ctx(xt, base=self.tmp, framework=self.fw, query={}, body=body))

    def test_conflict_lists_ids_and_writes_nothing(self) -> None:
        self.start("--scale", "S", "--include-may")
        before = self.snapshot()
        status, res = self.post(profile="cli-tool", scale="S")
        self.assertEqual(status, 409, res)
        self.assertEqual(set(res["removed"]), {"BE-API-001", "PRF-WEB-001", "BASE-SEC-003"})
        self.assertIn("đổi hồ sơ", str(res["error"]))
        self.bl.unlink()
        status, res = self.post(profile="web-app", scale="S")
        self.assertEqual((status, res["removed"]), (409, ["BASE-SEC-003"][:0]))
        self.assertIn("không biết đã mất trạng thái nào", str(res["error"]))
        self.assertEqual(self.snapshot(), {"BLUEPRINT.md": before["BLUEPRINT.md"]})


class RepoBlueprintTest(unittest.TestCase):
    """Blueprint thật của repo: S → M → S và hai tệp → một tệp → hai tệp giữ nguyên trạng thái lẫn ghi chú từng mục."""

    def test_round_trips_keep_every_state(self) -> None:
        self.enterContext(unittest.mock.patch.dict(os.environ, {"XT_FRAMEWORK_LINK": "framework"}))
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        pair = [tmp / "BLUEPRINT.md", tmp / "BLUEPRINT-BACKLOG.md"]
        for p in pair:
            shutil.copy(ROOT / p.name, p)

        def refresh(*args: str) -> dict[str, tuple[str, str]]:
            err = io.StringIO()
            with redirect_stdout(io.StringIO()), redirect_stderr(err):
                rc = xt.main(["compose", "--refresh", "--out", str(pair[0]), *args])
            self.assertEqual(rc, 0, err.getvalue())
            return states(*pair[: 1 if "--full" in args else 2])

        base = refresh("--scale", "S")
        self.assertGreater(sum(1 for s, _ in base.values() if s != " "), 50)
        for args in (
            ("--scale", "M"),
            ("--scale", "S"),
            ("--full",),
            ("--no-full",),
            ("--scale", "L"),
            ("--scale", "S"),
        ):
            with self.subTest(args=args):
                self.assertEqual(refresh(*args), base)
        tick(*pair)  # đánh dấu cả phần còn lại rồi đi một vòng nữa
        full = states(*pair)
        self.assertNotIn(" ", {s for s, _ in full.values()})
        self.assertEqual(refresh("--scale", "M"), full)
        self.assertEqual(refresh("--scale", "S"), full)


if __name__ == "__main__":
    unittest.main()
