"""Định dạng blueprint 2 (ADR-0183, T-5806): khoá frontmatter, `compose_id`, backlog ba phần, đọc tệp định dạng 1."""

from __future__ import annotations

import re
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import xt
import xt_blueprint
from test_xt import AUTHX_MODULE, make_framework, write

DAY = "2026-12-23"
HEADINGS = {"M": "## Bắt buộc khi lên M", "L": "## Bắt buộc khi lên L", "MAY": "## Tuỳ chọn"}


def meta(text: str) -> dict[str, object]:
    return xt.parse_frontmatter(text)[0]


def parts(backlog: str) -> dict[str, set[str]]:
    """Tiêu đề phần (`## …`) → tập ID mục của phần đó."""
    out: dict[str, set[str]] = {}
    head = ""
    for line in backlog.splitlines():
        if line.startswith("## "):
            head = line
            out[head] = set()
        elif m := xt.ITEM_RE.match(line):
            out[head].add(m["id"])
    return out


class FormatCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.fw = make_framework(self.tmp)
        write(self.fw / "08-backend" / "authx.md", AUTHX_MODULE)
        (self.tmp / "VERSION").write_text("9.8.7\n", encoding="utf-8")

    def split(self, scale: str = "S", may: bool = False, **kw: object) -> tuple[str, str]:
        main, backlog = xt.compose_split(self.fw, "web-app", ["fintech"], scale, may, **{"today": DAY, **kw})
        return main, backlog


class FrontmatterTest(FormatCase):
    def test_split_records_every_input(self) -> None:
        main, backlog = self.split("M", True, extra=["08-backend/cli-only"], features=["auth"])
        got = meta(main)
        self.assertEqual(
            {k: got[k] for k in ("format", "framework", "include_may", "layout", "scale", "extra", "features")},
            {
                "format": "2",
                "framework": "9.8.7",
                "include_may": "true",
                "layout": "split",
                "scale": "M",
                "extra": ["08-backend/cli-only"],
                "features": ["auth"],
            },
        )
        self.assertRegex(str(got["compose_id"]), r"\A[0-9a-f]{12}\Z")
        bl = meta(backlog)
        for key in ("format", "framework", "compose_id"):
            self.assertEqual(bl[key], got[key], key)
        self.assertEqual(meta(self.split()[0])["include_may"], "false")

    def test_single_file_layout_and_unknown_framework_version(self) -> None:
        text = xt.compose(self.fw, "web-app", [], "S", False, today=DAY)
        self.assertEqual((meta(text)["layout"], "backlog" in meta(text)), ("single", False))
        self.assertNotIn("## Bắt buộc khi lên", text)  # bản một tệp giữ thứ tự cũ
        (self.tmp / "VERSION").unlink()
        for part in self.split():
            self.assertNotIn("framework", meta(part))
            self.assertIn("compose_id", meta(part))

    def test_compose_id_follows_inputs_only(self) -> None:
        def cid(scale: str = "S", may: bool = False, **kw: object) -> str:
            return str(meta(self.split(scale, may, **kw)[0])["compose_id"])

        base = cid()
        self.assertEqual(base, cid(today="2027-01-01"))
        with unittest.mock.patch.dict("os.environ", {"XT_FRAMEWORK_LINK": "khac/framework"}):
            self.assertEqual(base, cid())
        single = str(meta(xt.compose(self.fw, "web-app", ["fintech"], "S", False, today=DAY))["compose_id"])
        others = [cid("M"), cid(may=True), cid(extra=["08-backend/cli-only"]), cid(features=["auth"]), single]
        api = self.fw / "08-backend" / "api.md"
        text = api.read_text(encoding="utf-8")
        api.write_text(text.replace("Kiểm: test contract.", "Kiểm: cách khác."), encoding="utf-8")
        self.assertEqual(base, cid())  # đổi cách kiểm không phải đổi yêu cầu
        api.write_text(text.replace("RFC 9457", "RFC 7807"), encoding="utf-8")
        others.append(cid())
        api.write_text(text, encoding="utf-8")
        (self.tmp / "VERSION").write_text("9.8.8\n", encoding="utf-8")
        others.append(cid())
        self.assertEqual(len({base, *others}), 1 + len(others))


class BacklogPartsTest(FormatCase):
    def test_parts_follow_effective_level(self) -> None:
        m, last, opt = HEADINGS.values()
        authx = {f"BE-AUTHX-00{n}" for n in range(2, 7)}
        self.assertEqual(
            parts(self.split("S", True)[1]),
            {
                m: {"BE-API-001", "BE-AUTHX-001"},
                last: {"BASE-SEC-002"} | authx,
                opt: {"PRF-WEB-001", "BASE-SEC-003"},
            },
        )
        # fact bật: mục thiết yếu thành MUST ngay khi lên M dù chữ ghi MUST@L
        with_auth = parts(self.split("S", False, features=["auth"])[1])
        self.assertEqual(with_auth[m], {"BE-API-001", "BE-AUTHX-001", "BE-AUTHX-002", "BE-AUTHX-003"})
        self.assertEqual(with_auth[last], {"BASE-SEC-002", "BE-AUTHX-004", "BE-AUTHX-005", "BE-AUTHX-006"})

    def test_part_predicts_must_after_scale_up(self) -> None:
        """Phần "khi lên M" đúng bằng tập mục rời backlog sang tệp chính khi ghép ở M; tương tự với L."""

        def must(scale: str) -> set[str]:
            return {m["id"] for m in map(xt.ITEM_RE.match, self.split(scale)[0].splitlines()) if m}

        small = parts(self.split("S")[1])
        self.assertEqual(small[HEADINGS["M"]], must("M") - must("S"))
        self.assertEqual(small[HEADINGS["L"]], must("L") - must("M"))

    def test_empty_parts_are_left_out(self) -> None:
        self.assertEqual(list(parts(self.split("M")[1])), [HEADINGS["L"], HEADINGS["MAY"]])
        self.assertEqual(list(parts(self.split("L")[1])), [HEADINGS["MAY"]])

    def test_count_table_and_row_shape(self) -> None:
        main, backlog = self.split("S", True)
        table = dict(re.findall(r"^\| (Bắt buộc khi lên [ML]|Tuỳ chọn) \| (\d+) \|$", backlog, re.M))
        self.assertEqual(table, {k.removeprefix("## "): str(len(v)) for k, v in parts(backlog).items()})
        self.assertIn("\n- [ ] `BE-API-001` **SHOULD** Lỗi theo RFC 9457. → Kiểm: test contract.", backlog)
        self.assertIn("## Bắt buộc khi lên M\n\n### API\n\nNguồn khung: ", backlog)
        # công cụ cũ đọc bằng cùng biểu thức dòng mục và bảng MUST: số đếm không đổi vì có phần mới
        target = self.tmp / "BLUEPRINT.md"
        target.write_text(main, encoding="utf-8")
        (self.tmp / "BLUEPRINT-BACKLOG.md").write_text(backlog, encoding="utf-8")
        st = xt.blueprint_status(target)
        self.assertEqual((st["bad_lines"], sum(st["levels"]["SHOULD"].values())), ([], 9))


class ReadConfigTest(FormatCase):
    def write_pair(self, main: str, backlog: str = "") -> Path:
        target = self.tmp / "BLUEPRINT.md"
        target.write_text(main, encoding="utf-8")
        if backlog:
            (self.tmp / "BLUEPRINT-BACKLOG.md").write_text(backlog, encoding="utf-8")
        return target

    def test_reads_back_what_compose_wrote(self) -> None:
        main, backlog = self.split("M", True, extra=["08-backend/cli-only"], features=["auth"])
        cfg = xt.blueprint_config(self.write_pair(main, backlog))
        self.assertEqual(
            cfg[:8],
            ("web-app", ["fintech"], ["08-backend/cli-only"], "M", ["auth"], True, "split", "9.8.7"),
        )
        self.assertEqual((cfg.compose_id, cfg.fmt), (meta(main)["compose_id"], 2))

    def test_format_1_is_inferred(self) -> None:
        def old(text: str) -> str:
            return re.sub(r"^(?:format|framework|include_may|layout|compose_id): .*\n", "", text, flags=re.M)

        main, backlog = (old(t) for t in self.split("S", True))
        cfg = xt.blueprint_config(self.write_pair(main, backlog))
        self.assertEqual(
            (cfg.include_may, cfg.layout, cfg.framework, cfg.compose_id, cfg.fmt), (True, "split", "", "", 1)
        )
        main, backlog = (old(t) for t in self.split("S"))
        cfg = xt.blueprint_config(self.write_pair(main, backlog))
        self.assertEqual((cfg.include_may, cfg.layout), (False, "split"))
        (self.tmp / "BLUEPRINT-BACKLOG.md").unlink()  # khai mà mất tệp: vẫn đọc được phần còn lại
        self.assertFalse(xt.blueprint_config(self.tmp / "BLUEPRINT.md").include_may)
        single = old(xt.compose(self.fw, "web-app", [], "S", False, today=DAY))
        own = f"\n{xt_blueprint.OWN_HEADING}\n\n- [ ] `HM-X-001` **MAY** việc riêng của dự án\n"
        cfg = xt.blueprint_config(self.write_pair(single + own))
        self.assertEqual((cfg.include_may, cfg.layout), (False, "single"))  # MAY của dự án không phải --include-may

    def test_unreadable_is_none(self) -> None:
        self.assertIsNone(xt.blueprint_config(self.tmp / "khong-co.md"))
        self.assertIsNone(xt.blueprint_config(self.write_pair("không frontmatter\n")))
        cfg = xt.blueprint_config(self.write_pair("---\nformat: hai\nscale: X\n---\n"))
        self.assertEqual((cfg.profile, cfg.scale, cfg.fmt), ("", "", 1))


class WaiverDeadlineSyntaxTest(unittest.TestCase):
    def test_documented_syntax_passes_today(self) -> None:
        """Cú pháp `· Hạn:` của ADR-0183 không làm hỏng phép kiểm miễn trừ đang có."""
        line = (
            '- [~] `A-001` **MUST** a. · Nguồn: x — Miễn: hoãn · Duyệt: "được, để sau" 2026-12-23 · Hạn: 2027-03-01\n'
        )
        self.assertEqual(xt.blueprint_status_text(line)["bad_waivers"], [])
        self.assertIn("· Hạn: YYYY-MM-DD", (ROOT / "framework/00-method/composition.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
