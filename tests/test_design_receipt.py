"""Test receipt của prototype (T-5710, D-871): dạng receipt, đối chiếu tệp, CLI ba exit code."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
import runpy
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "xt_design_receipt.py"
sys.path.insert(0, str(ROOT / "scripts"))

import xt_design_receipt as receipt

HEAD = "a" * 40
SHA = "b" * 64
STARTED = "2026-12-17T08:30:00Z"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def good(**over: Any) -> dict[str, Any]:
    doc = receipt.build(
        head=HEAD,
        dirty=False,
        manifest_path="docs/design/evidence/manifest.json",
        manifest_sha256=SHA,
        sample_version="v1",
        sample_sha256=SHA,
        os_name="linux",
        runner="ci",
        browser_name="chromium",
        browser_version="140.0",
        widths=[390, 1280],
        started=STARTED,
        evidence=[("docs/design/evidence/a.png", SHA)],
    )
    doc.update(over)
    return doc


def run_main(argv: list[str]) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = receipt.main(argv)
    return code, out.getvalue(), err.getvalue()


class ValidateTests(unittest.TestCase):
    def test_valid(self) -> None:
        self.assertEqual(receipt.validate(good()), [])

    def test_valid_with_empty_evidence_and_dirty(self) -> None:
        doc = good(evidence=[])
        doc["source"]["dirty"] = True
        doc["environment"]["runner"] = "local"
        self.assertEqual(receipt.validate(doc), [])

    def test_not_object(self) -> None:
        values: tuple[object, ...] = (None, [], "x", 1)
        for value in values:
            self.assertEqual(receipt.validate(value), ["receipt: phải là đối tượng JSON"])

    def test_missing_each_top_key(self) -> None:
        for key in sorted(receipt.TOP_KEYS):
            doc = good()
            del doc[key]
            with self.subTest(key=key):
                self.assertEqual(receipt.validate(doc), [f"receipt: thiếu khoá `{key}`"])

    def test_extra_top_key(self) -> None:
        self.assertEqual(receipt.validate(good(extra=1)), ["receipt: thừa khoá `extra`"])

    def test_schema(self) -> None:
        for value in (2, "1", True, None):
            with self.subTest(value=value):
                self.assertEqual(receipt.validate(good(schema=value)), ["schema: phải là số nguyên 1"])

    def test_kind_must_be_prototype(self) -> None:
        for value in ("deploy", "Prototype", "", None):
            with self.subTest(value=value):
                self.assertEqual(receipt.validate(good(kind=value)), ["kind: phải là `prototype`"])

    def test_section_not_object(self) -> None:
        for key in ("source", "manifest", "sample_data", "environment", "browser"):
            with self.subTest(key=key):
                self.assertEqual(receipt.validate(good(**{key: []})), [f"{key}: phải là đối tượng JSON"])

    def test_section_missing_and_extra_keys(self) -> None:
        for key, sub in (
            ("source", "dirty"),
            ("manifest", "sha256"),
            ("sample_data", "version"),
            ("environment", "os"),
            ("browser", "name"),
        ):
            doc = good()
            del doc[key][sub]
            with self.subTest(key=key, sub=sub):
                self.assertEqual(receipt.validate(doc), [f"{key}: thiếu khoá `{sub}`"])
            doc = good()
            doc[key]["more"] = 1
            with self.subTest(key=key, extra=True):
                self.assertEqual(receipt.validate(doc), [f"{key}: thừa khoá `more`"])

    def test_head(self) -> None:
        for value in ("a" * 39, "a" * 41, "A" * 40, "g" * 40, 5, None):
            doc = good()
            doc["source"]["head"] = value
            with self.subTest(value=value):
                self.assertEqual(receipt.validate(doc), ["source.head: phải là SHA commit gồm 40 ký tự hex thường"])

    def test_dirty_must_be_bool(self) -> None:
        for value in (0, 1, "false", None):
            doc = good()
            doc["source"]["dirty"] = value
            with self.subTest(value=value):
                self.assertEqual(receipt.validate(doc), ["source.dirty: phải là true hoặc false"])

    def test_sha_wrong_everywhere(self) -> None:
        for value in ("b" * 63, "b" * 65, "B" * 64, "z" * 64, 7, None):
            doc = good()
            doc["manifest"]["sha256"] = value
            doc["sample_data"]["sha256"] = value
            doc["evidence"][0]["sha256"] = value
            with self.subTest(value=value):
                errors = receipt.validate(doc)
                self.assertEqual(len(errors), 3)
                self.assertIn("manifest.sha256", errors[0])
                self.assertIn("sample_data.sha256", errors[1])
                self.assertIn("evidence[0].sha256", errors[2])

    def test_paths(self) -> None:
        bad = ("/etc/passwd", "../x", "a/../../x", "a\\b", "C:/x", "c:x", "", "  ", ".", "a\0b", 3, None)
        for value in bad:
            doc = good()
            doc["manifest"]["path"] = value
            doc["evidence"][0]["path"] = value
            with self.subTest(value=value):
                errors = receipt.validate(doc)
                self.assertEqual(len(errors), 2)
                self.assertIn("manifest.path", errors[0])
                self.assertIn("evidence[0].path", errors[1])
        doc = good()
        doc["manifest"]["path"] = "docs/thiết-kế/ảnh đầu.json"
        self.assertEqual(receipt.validate(doc), [])

    def test_sample_version(self) -> None:
        for value in ("", "   ", 1, None):
            doc = good()
            doc["sample_data"]["version"] = value
            with self.subTest(value=value):
                self.assertEqual(receipt.validate(doc), ["sample_data.version: phải là chuỗi không rỗng"])

    def test_environment(self) -> None:
        doc = good()
        doc["environment"] = {"os": "", "runner": "cloud"}
        self.assertEqual(
            receipt.validate(doc),
            ["environment.os: phải là chuỗi không rỗng", "environment.runner: phải là một trong ci, local"],
        )

    def test_browser(self) -> None:
        doc = good()
        doc["browser"] = {"name": "", "version": 140}
        self.assertEqual(
            receipt.validate(doc),
            ["browser.name: phải là chuỗi không rỗng", "browser.version: phải là chuỗi không rỗng"],
        )

    def test_widths_not_list_or_bad_items(self) -> None:
        self.assertEqual(receipt.validate(good(widths="390,1280")), ["widths: phải là danh sách số nguyên"])
        for items in ([390, 0], [390, -1], [390, 1280.0], [390, "1280"], [390, True], [390, None]):
            with self.subTest(items=items):
                self.assertEqual(receipt.validate(good(widths=items)), ["widths: mỗi phần tử phải là số nguyên dương"])

    def test_widths_count(self) -> None:
        for items in ([], [390]):
            with self.subTest(items=items):
                self.assertEqual(receipt.validate(good(widths=items)), ["widths: cần ít nhất 2 bề rộng"])

    def test_widths_order(self) -> None:
        for items in ([390, 390], [1280, 390], [390, 768, 768], [390, 1280, 768]):
            with self.subTest(items=items):
                self.assertEqual(receipt.validate(good(widths=items)), ["widths: phải tăng dần và không trùng"])
        self.assertEqual(receipt.validate(good(widths=[360, 768, 1280])), [])

    def test_started(self) -> None:
        bad = (
            "2026-12-17",
            "2026-12-17T08:30:00",
            "2026-12-17T08:30:00+00:00",
            "2026-12-17 08:30:00Z",
            "2026-13-17T08:30:00Z",
            "2026-02-30T08:30:00Z",
            "2026-12-17T25:30:00Z",
            "",
            5,
            None,
        )
        for value in bad:
            with self.subTest(value=value):
                self.assertEqual(
                    receipt.validate(good(started=value)),
                    ["started: phải là ISO 8601 UTC dạng YYYY-MM-DDTHH:MM:SSZ"],
                )

    def test_evidence_shape(self) -> None:
        self.assertEqual(receipt.validate(good(evidence={})), ["evidence: phải là danh sách (có thể rỗng)"])
        self.assertEqual(receipt.validate(good(evidence=["a.png"])), ["evidence[0]: phải là đối tượng JSON"])
        self.assertEqual(receipt.validate(good(evidence=[{"path": "a.png"}])), ["evidence[0]: thiếu khoá `sha256`"])


class DeployFormTests(unittest.TestCase):
    def test_deploy_markers_rejected(self) -> None:
        for extra in ({"served_digest": SHA}, {"smoke": None}, {"rollback": None}):
            with self.subTest(extra=extra):
                doc = good(**extra)
                self.assertTrue(receipt.looks_like_deploy_receipt(doc))
                errors = receipt.validate(doc)
                self.assertEqual(len(errors), 1)
                self.assertIn("dạng receipt triển khai", errors[0])

    def test_env_plus_subject_rejected(self) -> None:
        doc = {"env": "dev", "subject": {"head": HEAD, "content": SHA, "digest": SHA}}
        self.assertTrue(receipt.looks_like_deploy_receipt(doc))
        self.assertIn("dạng receipt triển khai", receipt.validate(doc)[0])

    def test_full_deploy_shape_rejected(self) -> None:
        doc: dict[str, Any] = {
            "env": "dev",
            "subject": {"head": HEAD, "content": SHA, "digest": SHA},
            "artifacts": [],
            "started": STARTED,
            "previous_digest": None,
            "url": "http://127.0.0.1:4317",
            "deploy": None,
            "rollback": None,
            "smoke": None,
            "served_digest": None,
            "runner": {"kind": "local", "run_id": None, "run_url": None},
            "session": None,
        }
        self.assertIn("dạng receipt triển khai", receipt.validate(doc)[0])

    def test_single_deploy_key_is_not_enough_alone(self) -> None:
        self.assertFalse(receipt.looks_like_deploy_receipt({"env": "dev"}))
        self.assertFalse(receipt.looks_like_deploy_receipt({"subject": {}}))
        self.assertFalse(receipt.looks_like_deploy_receipt(good()))
        self.assertFalse(receipt.looks_like_deploy_receipt([]))


class CheckFilesTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "ev").mkdir()
        self.manifest = "{}\n".encode()
        self.shot = "ảnh".encode()
        (self.root / "ev" / "manifest.json").write_bytes(self.manifest)
        (self.root / "ev" / "ảnh.png").write_bytes(self.shot)

    def doc(self) -> dict[str, Any]:
        doc = good()
        doc["manifest"] = {"path": "ev/manifest.json", "sha256": digest(self.manifest)}
        doc["evidence"] = [{"path": "ev/ảnh.png", "sha256": digest(self.shot)}]
        return doc

    def test_match(self) -> None:
        self.assertEqual(receipt.check_files(self.root, self.doc()), [])

    def test_manifest_mismatch(self) -> None:
        doc = self.doc()
        (self.root / "ev" / "manifest.json").write_bytes(b"{ }\n")
        errors = receipt.check_files(self.root, doc)
        self.assertEqual(len(errors), 1)
        self.assertIn("manifest: `ev/manifest.json` lệch SHA-256", errors[0])

    def test_evidence_mismatch(self) -> None:
        (self.root / "ev" / "ảnh.png").write_bytes(b"khac")
        errors = receipt.check_files(self.root, self.doc())
        self.assertEqual(len(errors), 1)
        self.assertIn("evidence[0]: `ev/ảnh.png` lệch SHA-256", errors[0])

    def test_missing_files(self) -> None:
        (self.root / "ev" / "manifest.json").unlink()
        (self.root / "ev" / "ảnh.png").unlink()
        errors = receipt.check_files(self.root, self.doc())
        self.assertEqual(len(errors), 2)
        self.assertTrue(all("không đọc được" in line for line in errors))

    def test_directory_is_not_a_file(self) -> None:
        doc = self.doc()
        doc["evidence"] = [{"path": "ev", "sha256": SHA}]
        errors = receipt.check_files(self.root, doc)
        self.assertEqual(errors, ["evidence[0]: `ev` không phải tệp thường"])

    def test_unreadable_file(self) -> None:
        with mock.patch.object(Path, "open", side_effect=PermissionError()):
            errors = receipt.check_files(self.root, self.doc())
        self.assertEqual(len(errors), 2)
        self.assertTrue(all("không đọc được (PermissionError)" in line for line in errors))

    def test_path_escape_rejected_before_reading(self) -> None:
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(outside.rmdir)
        secret_file = outside / "x.txt"
        secret_file.write_bytes(b"x")
        self.addCleanup(secret_file.unlink)
        for bad in ("../x.txt", str(secret_file), "ev/../../x.txt"):
            doc = self.doc()
            doc["manifest"]["path"] = bad
            with self.subTest(path=bad):
                errors = receipt.check_files(self.root, doc)
                self.assertEqual(len(errors), 1)
                self.assertIn("manifest.path", errors[0])

    def test_symlink_escape(self) -> None:
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(outside.rmdir)
        target = outside / "t.json"
        target.write_bytes(self.manifest)
        self.addCleanup(target.unlink)
        link = self.root / "ev" / "link.json"
        link.symlink_to(target)
        doc = self.doc()
        doc["manifest"] = {"path": "ev/link.json", "sha256": digest(self.manifest)}
        self.assertEqual(receipt.check_files(self.root, doc), ["manifest: `ev/link.json` thoát khỏi root"])

    def test_invalid_receipt_returns_validate_errors(self) -> None:
        self.assertEqual(receipt.check_files(self.root, {"kind": "prototype"})[0], "receipt: thiếu khoá `browser`")
        self.assertEqual(receipt.check_files(self.root, []), ["receipt: phải là đối tượng JSON"])


class DriftTests(unittest.TestCase):
    """Kiểm lệch nguồn theo `sources` của manifest (T-5731, D-872): băm nguồn, ảnh không làm cổng."""

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "src" / "notes-ui").mkdir(parents=True)
        (self.root / "prototype").mkdir()
        self.files = {"src/notes-ui/app.js": b"render();\n", "prototype/index.html": "<h1>Ghi chú</h1>".encode()}
        for rel, data in self.files.items():
            (self.root / rel).write_bytes(data)
        (self.root / "ev").mkdir()
        (self.root / "ev" / "390.png").write_bytes(b"png-390")

    def manifest(self) -> dict[str, Any]:
        """Cùng dạng `write_manifest` của `pack_prototype.py`: `sources` là {đường dẫn: SHA-256}."""
        return {
            "schema": 1,
            "kind": "frontend-prototype",
            "sources": {rel: digest(data) for rel, data in self.files.items()},
            "screenshots": ["ev/390.png"],
        }

    def test_no_drift(self) -> None:
        self.assertEqual(receipt.check_drift(self.root, self.manifest()), [])

    def test_one_byte_mutation_is_drift(self) -> None:
        doc = self.manifest()
        (self.root / "src" / "notes-ui" / "app.js").write_bytes(b"render();\r")
        errors = receipt.check_drift(self.root, doc)
        self.assertEqual(len(errors), 1)
        line = errors[0]
        self.assertIn("`src/notes-ui/app.js` lệch", line)
        self.assertIn(f"SHA đã duyệt {digest(b'render();' + bytes([10]))}", line)
        self.assertIn(f"SHA hiện tại {digest(b'render();' + bytes([13]))}", line)
        self.assertIn("phải trình lại để duyệt (stage design-submit) nếu thay đổi có chủ ý", line)

    def test_screenshot_change_without_source_change_is_not_drift(self) -> None:
        doc = self.manifest()
        (self.root / "ev" / "390.png").write_bytes(b"png-390-render-khac-tren-may-khac")
        (self.root / "ev" / "1280.png").write_bytes(b"anh-moi")
        self.assertEqual(receipt.check_drift(self.root, doc), [])

    def test_missing_file(self) -> None:
        (self.root / "prototype" / "index.html").unlink()
        errors = receipt.check_drift(self.root, self.manifest())
        self.assertEqual(len(errors), 1)
        self.assertIn("`prototype/index.html` không đọc được", errors[0])
        self.assertIn("stage design-submit", errors[0])

    def test_sources_missing_or_empty_is_error(self) -> None:
        doc = self.manifest()
        del doc["sources"]
        self.assertIn("thiếu khoá `sources`", receipt.check_drift(self.root, doc)[0])
        bads: tuple[object, ...] = ({}, [], None, "x")
        for bad in bads:
            with self.subTest(sources=bad):
                errors = receipt.check_drift(self.root, {"sources": bad})
                self.assertEqual(len(errors), 1)
                self.assertIn("không rỗng", errors[0])
        self.assertEqual(receipt.check_drift(self.root, []), ["manifest: phải là đối tượng JSON"])

    def test_bad_sha_in_sources(self) -> None:
        doc = self.manifest()
        doc["sources"]["prototype/index.html"] = "ABC"
        errors = receipt.check_drift(self.root, doc)
        self.assertEqual(len(errors), 1)
        self.assertIn("manifest.sources[`prototype/index.html`]: phải là SHA-256", errors[0])

    def test_path_escape_rejected_before_reading(self) -> None:
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(outside.rmdir)
        target = outside / "x.js"
        target.write_bytes(b"x")
        self.addCleanup(target.unlink)
        for bad in ("../x.js", str(target), "src/../../x.js", "C:/x.js", "src\\x.js"):
            with self.subTest(path=bad):
                errors = receipt.check_drift(self.root, {"sources": {bad: digest(b"x")}})
                self.assertEqual(len(errors), 1)
                self.assertIn("phải là đường dẫn tương đối trong root", errors[0])

    def test_symlink_escape(self) -> None:
        outside = Path(tempfile.mkdtemp())
        self.addCleanup(outside.rmdir)
        target = outside / "app.js"
        target.write_bytes(b"render();\n")
        self.addCleanup(target.unlink)
        (self.root / "src" / "notes-ui" / "link.js").symlink_to(target)
        errors = receipt.check_drift(self.root, {"sources": {"src/notes-ui/link.js": digest(b"render();\n")}})
        self.assertEqual(len(errors), 1)
        self.assertIn("`src/notes-ui/link.js` thoát khỏi root", errors[0])

    def test_symlink_inside_root_is_followed(self) -> None:
        (self.root / "src" / "alias.js").symlink_to(self.root / "src" / "notes-ui" / "app.js")
        doc = {"sources": {"src/alias.js": digest(self.files["src/notes-ui/app.js"])}}
        self.assertEqual(receipt.check_drift(self.root, doc), [])

    def test_concurrent_checks_agree(self) -> None:
        doc = self.manifest()
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: receipt.check_drift(self.root, doc), range(32)))
        self.assertEqual(results, [[]] * 32)

    def test_cli_drift_exit_codes(self) -> None:
        path = self.root / "ev" / "manifest.json"
        path.write_text(json.dumps(self.manifest()), encoding="utf-8")
        code, out, err = run_main(["drift", str(path), "--root", str(self.root)])
        self.assertEqual((code, out), (0, ""))
        self.assertIn("hạn chế: chỉ phủ các tệp `sources` khai", err)
        self.assertNotIn("lỗi:", err)
        (self.root / "prototype" / "index.html").write_bytes(b"<h1>khac</h1>")
        code, out, err = run_main(["drift", str(path), "--root", str(self.root)])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("lỗi: sources: `prototype/index.html` lệch", err)
        self.assertIn("không bắt lệch do phụ thuộc hay CSS sinh lúc dựng", err)

    def test_cli_drift_default_root_is_cwd(self) -> None:
        path = self.root / "m.json"
        path.write_text(json.dumps(self.manifest()), encoding="utf-8")
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(self.root)
        self.assertEqual(run_main(["drift", "m.json"])[0], 0)

    def test_cli_drift_usage_errors_exit_2(self) -> None:
        bad_json = self.root / "bad.json"
        bad_json.write_text("{hỏng", encoding="utf-8")
        cases = {
            "tệp thiếu": ["drift", str(self.root / "none.json"), "--root", str(self.root)],
            "JSON hỏng": ["drift", str(bad_json), "--root", str(self.root)],
            "root không phải thư mục": ["drift", str(bad_json), "--root", str(self.root / "none")],
            "thiếu đối số": ["drift"],
        }
        for name, argv in cases.items():
            with self.subTest(name):
                code, out, err = run_main(argv)
                self.assertEqual((code, out), (2, ""))
                self.assertNotEqual(err, "")

    def receipt_for(self, manifest_doc: object) -> Path:
        data = json.dumps(manifest_doc).encode()
        (self.root / "ev" / "manifest.json").write_bytes(data)
        doc = good(evidence=[{"path": "ev/390.png", "sha256": digest(b"png-390")}])
        doc["manifest"] = {"path": "ev/manifest.json", "sha256": digest(data)}
        path = self.root / "r.json"
        path.write_text(json.dumps(doc), encoding="utf-8")
        return path

    def test_check_with_drift_flag(self) -> None:
        path = self.receipt_for(self.manifest())
        argv = ["check", str(path), "--root", str(self.root)]
        self.assertEqual(run_main(argv), (0, "", ""))
        code, _, err = run_main([*argv, "--drift"])
        self.assertEqual(code, 0)
        self.assertIn("hạn chế:", err)
        (self.root / "src" / "notes-ui" / "app.js").write_bytes(b"doi")
        self.assertEqual(run_main(argv), (0, "", ""), "check không --drift giữ hành vi cũ")
        code, _, err = run_main([*argv, "--drift"])
        self.assertEqual(code, 1)
        self.assertIn("`src/notes-ui/app.js` lệch", err)

    def test_check_drift_flag_reports_receipt_errors_first(self) -> None:
        path = self.receipt_for(self.manifest())
        (self.root / "ev" / "390.png").write_bytes(b"doi")
        code, _, err = run_main(["check", str(path), "--root", str(self.root), "--drift"])
        self.assertEqual(code, 1)
        self.assertIn("evidence[0]", err)
        self.assertNotIn("hạn chế:", err)

    def test_check_drift_flag_manifest_without_sources(self) -> None:
        path = self.receipt_for({"schema": 1})
        code, _, err = run_main(["check", str(path), "--root", str(self.root), "--drift"])
        self.assertEqual(code, 1)
        self.assertIn("thiếu khoá `sources`", err)

    def test_check_drift_flag_manifest_not_json_exit_2(self) -> None:
        path = self.receipt_for({})
        data = b"{hong"
        (self.root / "ev" / "manifest.json").write_bytes(data)
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["manifest"]["sha256"] = digest(data)
        path.write_text(json.dumps(doc), encoding="utf-8")
        code, _, err = run_main(["check", str(path), "--root", str(self.root), "--drift"])
        self.assertEqual(code, 2)
        self.assertIn("không đọc được manifest", err)


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "ev").mkdir()
        for name, data in (("manifest.json", b"{}\n"), ("data.json", b"[1]\n"), ("a.png", b"png")):
            (self.root / "ev" / name).write_bytes(data)

    def build_args(self, *extra: str) -> list[str]:
        return [
            "build",
            "--root",
            str(self.root),
            "--head",
            HEAD,
            "--manifest",
            "ev/manifest.json",
            "--sample-version",
            "v2",
            "--sample-data",
            "ev/data.json",
            "--runner",
            "local",
            "--browser",
            "chromium",
            "--browser-version",
            "140.0",
            "--widths",
            "390,1280",
            "--started",
            STARTED,
            "--os",
            "linux",
            *extra,
        ]

    def test_build_stdout_then_check_ok(self) -> None:
        code, out, err = run_main(self.build_args("--evidence", "ev/a.png", "--dirty"))
        self.assertEqual((code, err), (0, ""))
        doc = json.loads(out)
        self.assertEqual(receipt.validate(doc), [])
        self.assertTrue(doc["source"]["dirty"])
        self.assertEqual(doc["manifest"]["sha256"], digest(b"{}\n"))
        self.assertEqual(doc["sample_data"]["sha256"], digest(b"[1]\n"))
        self.assertEqual(doc["evidence"], [{"path": "ev/a.png", "sha256": digest(b"png")}])
        path = self.root / "r.json"
        path.write_text(out, encoding="utf-8")
        self.assertEqual(run_main(["check", str(path), "--root", str(self.root)]), (0, "", ""))

    def test_build_out_file_and_defaults(self) -> None:
        argv = [a for a in self.build_args() if a not in ("--started", STARTED, "--os", "linux")]
        out_path = self.root / "out.json"
        code, out, _ = run_main([*argv, "--out", str(out_path)])
        self.assertEqual((code, out), (0, ""))
        doc = json.loads(out_path.read_text(encoding="utf-8"))
        self.assertEqual(receipt.validate(doc), [])
        self.assertEqual(doc["environment"]["os"], sys.platform)
        self.assertEqual(doc["evidence"], [])

    def test_build_usage_errors_exit_2(self) -> None:
        cases = {
            "thiếu tham số": ["build"],
            "không lệnh": [],
            "runner lạ": self.build_args("--runner", "cloud"),
            "widths không phải số": [*self.build_args(), "--widths", "a,b"],
            "manifest thiếu": [*self.build_args(), "--manifest", "ev/none.json"],
            "đường dẫn thoát": [*self.build_args(), "--evidence", "../x"],
            "widths trùng": [*self.build_args(), "--widths", "390,390"],
            "head sai": [*self.build_args(), "--head", "abc"],
        }
        for name, argv in cases.items():
            with self.subTest(name):
                code, out, err = run_main(argv)
                self.assertEqual((code, out), (2, ""))
                self.assertNotEqual(err, "")

    def test_build_out_unwritable_exit_2(self) -> None:
        code, _, err = run_main(self.build_args("--out", str(self.root / "no" / "dir" / "r.json")))
        self.assertEqual(code, 2)
        self.assertIn("không ghi được", err)

    def test_help_exit_0(self) -> None:
        self.assertEqual(run_main(["--help"])[0], 0)

    def test_check_failures_exit_1(self) -> None:
        _, out, _ = run_main(self.build_args())
        path = self.root / "r.json"
        path.write_text(out, encoding="utf-8")
        (self.root / "ev" / "manifest.json").write_bytes(b"doi\n")
        code, _, err = run_main(["check", str(path), "--root", str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("lệch SHA-256", err)

    def test_check_deploy_form_exit_1(self) -> None:
        path = self.root / "d.json"
        path.write_text(json.dumps({"env": "dev", "subject": {}, "smoke": None}), encoding="utf-8")
        code, _, err = run_main(["check", str(path), "--root", str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("dạng receipt triển khai", err)

    def test_check_usage_errors_exit_2(self) -> None:
        bad_json = self.root / "bad.json"
        bad_json.write_text("{không phải json", encoding="utf-8")
        cases = {
            "tệp thiếu": ["check", str(self.root / "none.json"), "--root", str(self.root)],
            "JSON hỏng": ["check", str(bad_json), "--root", str(self.root)],
            "root không phải thư mục": ["check", str(bad_json), "--root", str(self.root / "none")],
            "thiếu đối số": ["check"],
        }
        for name, argv in cases.items():
            with self.subTest(name):
                code, out, err = run_main(argv)
                self.assertEqual((code, out), (2, ""))
                self.assertNotEqual(err, "")

    def test_check_default_root_is_cwd(self) -> None:
        _, out, _ = run_main(self.build_args())
        path = self.root / "r.json"
        path.write_text(out, encoding="utf-8")
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        os.chdir(self.root)
        self.assertEqual(run_main(["check", "r.json"])[0], 0)

    def test_run_as_script(self) -> None:
        argv = ["xt_design_receipt", "check", str(self.root / "none.json"), "--root", str(self.root)]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as caught:
                runpy.run_path(str(SCRIPT), run_name="__main__")
        self.assertEqual(caught.exception.code, 2)

    def test_receipt_shape_differs_from_deploy_receipt(self) -> None:
        doc = good()
        for key in ("env", "subject", "artifacts", "smoke", "rollback", "served_digest", "url", "deploy"):
            self.assertNotIn(key, doc)
        self.assertEqual(doc["kind"], "prototype")


if __name__ == "__main__":
    unittest.main()
