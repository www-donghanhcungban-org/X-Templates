"""D-884: đo theo đề, đọc đúng blueprint và tách bằng chứng từng nền tảng."""

import contextlib
import hashlib
import io
import json
import re
import runpy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "framework/templates"
CONTEXT_TOOL = TEMPLATES / "task-context.py"
NATIVE = TEMPLATES / "ui-gates/native-evidence.py"
CONTEXT = runpy.run_path(str(CONTEXT_TOOL))
BENCH_TOOL = ROOT / "docs/ops/design-first-bench/platforms.py"
BENCH = runpy.run_path(str(BENCH_TOOL))
SHA = "a" * 40
RUN = dict(
    target="linux",
    os="fixture",
    build="1",
    commit=SHA,
    fixture="v1",
    task="save",
    result="pass",
    report="runner",
    image="image",
    runner="fixture-runner 1.0",
    started_at="2026-12-18T03:04:05Z",
    window="900x600",
    scale="2",
    input="keyboard",
)
MOBILE = dict(device="test", runtime="physical", text_size="large")


def cli(tool, *args):
    return subprocess.run([sys.executable, str(tool), *map(str, args)], capture_output=True, text=True)


class TaskContextTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.path = self.tmp / "app.md"
        self.backlog = self.tmp / "app-BACKLOG.md"

    def write(self, main, backlog=None):
        self.path.write_text(main, encoding="utf-8")
        if backlog is not None:
            self.backlog.write_text(backlog, encoding="utf-8")

    def test_reads_both_files_without_promoting_backlog(self):
        self.write("- [x] `ARC-INT-002` **MUST** x\n  tiếp\n- [ ] `OTHER-001` y\n")
        chosen = CONTEXT["select"](self.path, ["retry"])
        self.assertEqual(chosen.missing, ["BE-API-008"])
        self.assertIn("tiếp", chosen.text)
        self.write(self.path.read_text(encoding="utf-8"), "- [ ] `BE-API-008` **SHOULD** z")
        chosen = CONTEXT["select"](self.path, ["retry"])
        self.assertEqual(chosen.missing, [])
        self.assertNotIn("OTHER", chosen.text)
        self.assertIn("**SHOULD**", chosen.text)
        self.assertIn(f"{self.backlog.as_posix()}:1\n", chosen.text)
        self.assertIn(f"{self.path.as_posix()}:1\n", chosen.text)

    def test_duplicate_id_names_the_second_place(self):
        self.write("- [ ] `ARC-INT-002` a\n", "\n- [ ] `ARC-INT-002` b\n")
        with self.assertRaisesRegex(ValueError, r"Trùng ID ARC-INT-002 ở .*app-BACKLOG\.md:2"):
            CONTEXT["select"](self.path, ["ARC-INT-002"])

    def test_every_tick_state_counts_and_fences_do_not(self):
        # Ô tick lấy theo `ITEM_RE` của xt.py: mục `[X]` hay `[~]` vẫn là mục của blueprint.
        self.write(
            "- [X] `AA-ONE-001` hoa\n"
            "- [~] `AA-ONE-002` dở\n"
            "\tthụt bằng tab\n"
            "không thụt nên hết mục\n"
            "  dòng mồ côi\n"
            "```md\n"
            "- [ ] `AA-ONE-003` ví dụ trong khối mã\n"
            "```\n"
            "~~~\n"
            "- [ ] `AA-ONE-004` ví dụ khác\n"
            "~~~\n"
            "- [ ] `AA-ONE-005` sau khối mã\n"
            "- [-] `AA-ONE-006` ô lạ\n"
        )
        ids = [f"AA-ONE-00{n}" for n in range(1, 7)]
        chosen = CONTEXT["select"](self.path, ids)
        self.assertEqual(chosen.missing, ["AA-ONE-003", "AA-ONE-004", "AA-ONE-006"])
        self.assertIn("thụt bằng tab", chosen.text)
        self.assertNotIn("mồ côi", chosen.text)
        self.assertNotIn("hết mục", chosen.text)
        self.assertEqual(re.findall(r":(\d+)$", chosen.text, re.M), ["1", "2", "12"])

    def test_item_pattern_agrees_with_the_blueprint_reader(self):
        xt = (ROOT / "scripts/xt.py").read_text(encoding="utf-8")
        boxes = re.search(r'^ITEM_RE = re\.compile\(\s*r"\^- \\\[\(\?P<state>\[([^\]]+)\]\)\\\] `', xt, re.M)
        self.assertIsNotNone(boxes, "ITEM_RE của scripts/xt.py đổi dạng: xem lại ô tick ở task-context.py")
        for box in boxes[1]:
            self.assertRegex(f"- [{box}] `AA-ONE-001` x", CONTEXT["ITEM"])

    def test_label_is_relative_to_base(self):
        self.write("- [ ] `AA-ONE-001` x\n")
        chosen = CONTEXT["select"](self.path, ["AA-ONE-001"], self.tmp)
        self.assertEqual(chosen.text, "app.md:1\n- [ ] `AA-ONE-001` x")

    def test_named_signals_exist_in_the_library(self):
        library = "\n".join(path.read_text(encoding="utf-8") for path in sorted((ROOT / "framework").rglob("*.md")))
        for name, ids in CONTEXT["SIGNALS"].items():
            for item in ids:
                self.assertRegex(library, rf"(?m)^- \[ \] `{item}` \*\*", f"{name}: {item}")

    def test_exit_code_tells_found_missing_and_broken_apart(self):
        self.write("- [ ] `ARC-INT-002` a\n")
        done = cli(CONTEXT_TOOL, self.path, "ARC-INT-002")
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        self.assertEqual(done.stdout, f"{self.path}:1\n- [ ] `ARC-INT-002` a\n")
        partial = cli(CONTEXT_TOOL, self.path, "retry")
        self.assertEqual(partial.returncode, 1)
        self.assertIn("ARC-INT-002", partial.stdout)
        self.assertIn("Thiếu ID trong blueprint này: BE-API-008.", partial.stderr)
        nothing = cli(CONTEXT_TOOL, self.path, "mobile")
        self.assertEqual((nothing.returncode, nothing.stdout), (1, ""))
        self.backlog.write_text("- [ ] `ARC-INT-002` b\n", encoding="utf-8")
        self.assertEqual(cli(CONTEXT_TOOL, self.path, "ARC-INT-002").returncode, 2)
        self.assertEqual(cli(CONTEXT_TOOL, self.tmp / "none.md", "ARC-INT-002").returncode, 2)

    def test_a_signal_that_is_neither_a_group_nor_an_id_is_bad_input(self):
        self.write("- [ ] `ARC-INT-002` a\n")
        for typo in ("Retry", "retri", "arc-int-002", "ARC-INT-2", ""):
            with self.subTest(typo):
                done = cli(CONTEXT_TOOL, self.path, typo)
                self.assertEqual((done.returncode, done.stdout), (2, ""))
                self.assertIn("không có dạng ID", done.stderr)
        mixed = cli(CONTEXT_TOOL, self.path, "ARC-INT-002", "retri")
        self.assertEqual((mixed.returncode, mixed.stdout), (2, ""))
        self.assertEqual(cli(CONTEXT_TOOL, self.path, "ARC-INT-002").returncode, 0)


class NativeEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())) / "evidence"
        self.root.mkdir()
        (self.root / "runner").write_bytes(b"synthetic report")
        (self.root / "image").write_bytes(b"synthetic image")
        self.run_file = self.root / "run.json"
        self.receipt = self.root / "receipt.json"

    def invoke(self, mode, code, *, target="linux", commit=SHA, extra=(), pin=True):
        file = self.run_file if mode == "build" else self.receipt
        if mode == "check" and pin and "--digest" not in extra:
            # `check` bắt buộc digest: mặc định ghim đúng receipt đang có để các ca khác không phải lặp lại.
            extra = (*extra, "--digest", hashlib.sha256(file.read_bytes()).hexdigest())
        done = cli(NATIVE, mode, file, "--target", target, "--commit", commit, *extra)
        self.assertEqual(done.returncode, code, done.stderr)
        return done

    def build(self, code=0, **changes):
        spec = {key: value for key, value in {**RUN, **changes}.items() if value is not None}
        self.run_file.write_text(json.dumps(spec), encoding="utf-8")
        done = self.invoke("build", code, target=spec.get("target", "linux"), commit=spec.get("commit", SHA))
        if code != 2:
            self.receipt.write_text(done.stdout, encoding="utf-8")
        return done.stderr

    def edit_receipt(self, change):
        doc = json.loads(self.receipt.read_text(encoding="utf-8"))
        change(doc)
        self.receipt.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def test_manifest_binds_target_commit_and_artifacts(self):
        for target in ("ios", "android", "windows", "macos", "linux"):
            shape = dict(MOBILE, window=None, scale=None, input=None) if target in ("ios", "android") else {}
            self.build(target=target, **shape)
            self.invoke("check", 0, target=target)
            self.invoke("check", 2, target=target, commit="b" * 40)
        self.invoke("check", 2, target="ios")
        (self.root / "image").write_bytes(b"changed")
        self.assertIn("tệp bằng chứng đã đổi", self.invoke("check", 2).stderr)

    def test_failed_run_is_recorded_and_reported_by_exit_code(self):
        self.build(1, result="fail")
        self.invoke("check", 1)

    def test_git_sha256_commit_is_accepted(self):
        long = "c" * 64
        self.build(commit=long)
        self.invoke("check", 0, commit=long)

    def test_receipt_keeps_text_readable(self):
        self.build(task="Khôi phục sau khi ra nền")
        self.assertIn("Khôi phục sau khi ra nền", self.receipt.read_text(encoding="utf-8"))

    def test_build_rejects_each_malformed_run(self):
        cases = [
            ("thiếu trường", dict(runner=None), "Thiếu trường: ['runner']"),
            ("thiếu mốc giờ", dict(started_at=None), "Thiếu trường: ['started_at']"),
            ("thừa trường của mobile", dict(device="x"), "Trường không thuộc đích linux: ['device']"),
            ("mobile thiếu trường", dict(target="ios"), "Thiếu trường: ['device', 'runtime', 'text_size']"),
            ("trường không phải chuỗi", dict(build=1), "Trường phải là chuỗi có nội dung: ['build']"),
            ("trường trắng", dict(os="  "), "Trường phải là chuỗi có nội dung: ['os']"),
            ("commit ngắn", dict(commit="a" * 39), "commit phải là SHA đầy đủ"),
            ("commit 41 ký tự", dict(commit="a" * 41), "commit phải là SHA đầy đủ"),
            ("commit chữ hoa", dict(commit="A" * 40), "commit phải là SHA đầy đủ"),
            ("result lạ", dict(result="passed"), "result là pass hoặc fail"),
            ("giờ không có Z", dict(started_at="2026-12-18T03:04:05"), "started_at theo UTC"),
            ("ngày không tồn tại", dict(started_at="2026-02-30T03:04:05Z"), "started_at theo UTC"),
            ("đường dẫn tuyệt đối", dict(image=str(self.root / "image")), "image là đường dẫn tương đối"),
            ("đi lên thư mục cha", dict(report="../evidence/runner"), "report là đường dẫn tương đối"),
            ("tệp không có", dict(report="none"), "none"),
            ("trỏ vào chính run.json", dict(report="run.json"), "report không được là chính tệp đang đọc"),
            ("hai trường một tệp", dict(image="runner"), "hai tệp khác nội dung"),
        ]
        for name, change, message in cases:
            with self.subTest(name):
                self.assertIn(message, self.build(2, **change))
        with self.subTest("runtime lạ"):
            shape = dict(MOBILE, target="ios", runtime="cloud", window=None, scale=None, input=None)
            self.assertIn("runtime là physical, emulator hoặc simulator", self.build(2, **shape))

    def test_build_rejects_evidence_that_proves_nothing(self):
        (self.root / "image").write_bytes(b"")
        self.assertIn("tệp rỗng: image", self.build(2))
        (self.root / "image").write_bytes(b"synthetic report")
        self.assertIn("hai tệp khác nội dung", self.build(2))
        (self.root / "image").unlink()
        (self.root / "image").mkdir()
        self.assertIn("Thiếu tệp bằng chứng", self.build(2))

    def test_build_rejects_a_link_out_of_the_evidence_directory(self):
        outside = self.root.parent / "outside"
        outside.write_bytes(b"other project")
        (self.root / "image").unlink()
        (self.root / "image").symlink_to(outside)
        self.assertIn("image trỏ ra ngoài thư mục hồ sơ", self.build(2))

    def test_build_rejects_documents_that_are_not_one_plain_object(self):
        for name, text, message in (
            ("khoá lặp", '{"target": "ios", "target": "linux"}', "Khoá JSON lặp: ['target']"),
            ("mảng", "[]", "run.json phải là một object JSON"),
            ("không phải JSON", "{", "Expecting"),
            ("đích lạ", json.dumps(dict(RUN, target="web")), "Sai đích hoặc commit"),
        ):
            with self.subTest(name):
                self.run_file.write_text(text, encoding="utf-8")
                self.assertIn(message, self.invoke("build", 2).stderr)

    def test_check_rejects_a_receipt_that_is_not_what_build_wrote(self):
        def schema(value):
            return lambda doc: doc.update(schema=value)

        for name, change in (
            ("schema là true", schema(True)),
            ("schema là 1.0", schema(1.0)),
            ("schema là 2", schema(2)),
            ("thêm khoá", lambda doc: doc.update(note="x")),
            ("đổi băm", lambda doc: doc["sha256"].update(image="0" * 64)),
            ("đổi loại", lambda doc: doc.update(kind="web")),
            ("run không phải object", lambda doc: doc.update(run="x")),
            ("run thiếu trường", lambda doc: doc["run"].pop("runner")),
        ):
            with self.subTest(name):
                self.build()
                self.edit_receipt(change)
                self.invoke("check", 2)

    def test_digest_pins_the_claims_that_hashes_cannot(self):
        self.build(1, result="fail")
        pinned = hashlib.sha256(self.receipt.read_bytes()).hexdigest()
        self.invoke("check", 1, extra=("--digest", pinned))
        # `result` là lời khai: sửa nó trong receipt vẫn tự nhất quán. Chỉ digest ghi ở baseline bắt được.
        self.edit_receipt(lambda doc: doc["run"].update(result="pass"))
        self.assertIn("check cần --digest", self.invoke("check", 2, pin=False).stderr)
        self.invoke("check", 0)  # digest tính lại từ receipt đã sửa thì khớp: lý do phải ghim digest ở baseline
        self.assertIn(
            "Receipt khác digest đã ghi ở baseline", self.invoke("check", 2, extra=("--digest", pinned)).stderr
        )
        self.assertIn("--digest chỉ dùng với check", self.invoke("build", 2, extra=("--digest", pinned)).stderr)

    def test_digest_accepts_what_the_os_tools_print_and_rejects_anything_else(self):
        # AUD-CODE-096: `sha256sum` in `<hex>  tên-tệp`, `Get-FileHash` in hex chữ HOA; hai dạng đó là cùng một digest.
        self.build()
        hexdigest = hashlib.sha256(self.receipt.read_bytes()).hexdigest()
        for name, shown in (
            ("sha256sum", f"{hexdigest}  receipt.json"),
            ("Get-FileHash", hexdigest.upper()),
            ("khoảng trắng hai đầu", f"  {hexdigest}\n"),
        ):
            with self.subTest(name):
                self.invoke("check", 0, extra=("--digest", shown))
        for name, bad in (
            ("quá ngắn", hexdigest[:63]),
            ("quá dài", hexdigest + "0"),
            ("không phải hex", "g" * 64),
            ("chỉ có khoảng trắng", "   "),
            ("tên tệp đứng trước", f"receipt.json  {hexdigest}"),
        ):
            with self.subTest(name):
                self.assertIn("64 ký tự thập lục phân", self.invoke("check", 2, extra=("--digest", bad)).stderr)
        # Dạng đúng nhưng khác receipt vẫn là lệch digest, không phải sai dạng.
        other = "0" * 64
        self.assertIn("Receipt khác digest", self.invoke("check", 2, extra=("--digest", other)).stderr)


class PlatformBenchTest(unittest.TestCase):
    @staticmethod
    def arm(value, **changes):
        return dict(dict.fromkeys(BENCH["METRICS"], value), passed=True, evidence="fixture", **changes)

    def rows(self, cases=None):
        return [dict(case=case, repeat=1, a=self.arm(2), b=self.arm(1)) for case in cases or BENCH["CASES"]]

    def test_pairs_weight_cases_not_repetitions(self):
        rows = [
            dict(case=c, repeat=i, a=self.arm(2), b=self.arm(n))
            for c, i, n in (("news", 1, 1), ("news", 2, 1), ("job", 1, 5))
        ]
        rows[2]["b"]["passed"] = False
        result = BENCH["compare"](rows)
        self.assertEqual(result["mean_delta_b_minus_a"]["errors"], 1)
        self.assertEqual(result["by_case"]["news"]["errors"], -1)
        self.assertEqual(result["failed"], [["job", 1, "b"]])
        self.assertEqual(len(result["missing"]), 8)
        self.assertEqual(result["unmeasured"], [])

    def test_unmeasured_number_stays_out_of_every_mean(self):
        rows = self.rows(["news", "job"])
        rows[0]["a"]["build_usd"] = None
        rows[1]["b"]["input_tokens"] = None
        rows[0]["b"]["input_tokens"] = None
        result = BENCH["compare"](rows)
        self.assertEqual(
            result["unmeasured"],
            [["news", 1, "a", "build_usd"], ["news", 1, "b", "input_tokens"], ["job", 1, "b", "input_tokens"]],
        )
        self.assertIsNone(result["by_case"]["news"]["build_usd"])
        self.assertEqual(result["mean_delta_b_minus_a"]["build_usd"], -1)
        self.assertIsNone(result["mean_delta_b_minus_a"]["input_tokens"])
        self.assertEqual(result["mean_delta_b_minus_a"]["errors"], -1)

    def test_compare_rejects_each_malformed_input(self):
        def changed(path, value):
            rows = self.rows(["news"])
            target = rows[0]
            for key in path[:-1]:
                target = target[key]
            if value is KeyError:
                del target[path[-1]]
            else:
                target[path[-1]] = value
            return rows

        cases = [
            ("không phải mảng", {}, "Thiếu cặp đo"),
            ("mảng rỗng", [], "Thiếu cặp đo"),
            ("hàng không phải object", [1], "Mỗi cặp là một object"),
            ("đề lạ", changed(["case"], "other"), "Sai đề hoặc trùng lượt: 'other' lượt 1"),
            ("đề không băm được", changed(["case"], []), "Sai đề hoặc trùng lượt"),
            ("lượt là bool", changed(["repeat"], True), "Sai đề hoặc trùng lượt"),
            ("lượt 0", changed(["repeat"], 0), "Sai đề hoặc trùng lượt"),
            ("trùng lượt", self.rows(["news"]) * 2, "Sai đề hoặc trùng lượt: 'news' lượt 1"),
            ("thiếu nhánh", changed(["b"], KeyError), "Thiếu nhánh b"),
            ("nhánh không phải object", changed(["a"], 1), "Thiếu nhánh a"),
            ("passed là số", changed(["a", "passed"], 1), "Nhánh a: passed phải là true hoặc false"),
            ("bằng chứng trắng", changed(["b", "evidence"], " "), "Nhánh b: thiếu tham chiếu bằng chứng"),
            ("bằng chứng là số", changed(["b", "evidence"], 7), "Nhánh b: thiếu tham chiếu bằng chứng"),
            ("thiếu số đo", changed(["a", "errors"], KeyError), "Nhánh a: thiếu errors (chưa đo thì ghi null)"),
            ("số âm", changed(["a", "task_ms"], -1), "Nhánh a: số đo không hợp lệ: task_ms"),
            ("bool", changed(["a", "task_ms"], True), "số đo không hợp lệ"),
            ("chuỗi", changed(["a", "task_ms"], "1"), "số đo không hợp lệ"),
            ("NaN", changed(["a", "task_ms"], float("nan")), "số đo không hợp lệ"),
            ("vô cực", changed(["a", "task_ms"], float("inf")), "số đo không hợp lệ"),
        ]
        for name, rows, message in cases:
            with self.subTest(name), self.assertRaises(ValueError) as caught:
                BENCH["compare"](rows)
            self.assertIn(message, str(caught.exception), name)
        self.assertEqual(BENCH["compare"](changed(["a", "task_ms"], 10**400))["failed"], [])

    def run_main(self, document):
        with tempfile.TemporaryDirectory() as tmp:
            pairs = Path(tmp) / "pairs.json"
            pairs.write_text(document if isinstance(document, str) else json.dumps(document), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                try:
                    code = BENCH["main"](["--pairs", str(pairs)])
                except SystemExit as stop:
                    code = stop.code
            return code, out.getvalue(), err.getvalue()

    def test_a_repeated_json_key_is_rejected_not_silently_overwritten(self):
        row = json.dumps(self.rows(["news"])[0])
        repeated = "[" + row.replace('{"case": "news"', '{"case": "news", "case": "job"', 1) + "]"
        self.assertIn('"case": "job"', repeated)
        code, out, err = self.run_main(repeated)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("Khoá JSON lặp: ['case']", err)

    def test_exit_code_is_zero_only_for_a_complete_measured_passing_set(self):
        code, out, _ = self.run_main(self.rows())
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["mean_delta_b_minus_a"]["task_ms"], -1)
        self.assertEqual(self.run_main(self.rows(BENCH["CASES"][1:]))[0], 1)
        failed = self.rows()
        failed[0]["a"]["passed"] = False
        self.assertEqual(self.run_main(failed)[0], 1)
        unmeasured = self.rows()
        unmeasured[0]["a"]["change_usd"] = None
        code, out, _ = self.run_main(unmeasured)
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["unmeasured"], [["news", 1, "a", "change_usd"]])
        for broken in ("{", "[]", '[{"case": "news", "repeat": 1, "a": {"passed": true}}]'):
            code, out, err = self.run_main(broken)
            self.assertEqual((code, out), (2, ""), err)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stop:
            BENCH["main"](["--pairs", str(ROOT / "none.json")])
        self.assertEqual(stop.exception.code, 2)

    def test_measure_reports_bytes_for_each_scale_and_refuses_a_missing_id(self):
        profiles = BENCH["PROFILES"]
        saved = dict(profiles)
        self.addCleanup(lambda: (profiles.clear(), profiles.update(saved)))
        profiles.clear()
        profiles["desktop-app"] = ["desktop"]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(BENCH["main"]([]), 0)
        rows = json.loads(out.getvalue())
        self.assertEqual([(row["profile"], row["scale"]) for row in rows], [("desktop-app", scale) for scale in "SML"])
        for row in rows:
            self.assertGreater(row["bytes"], row["selected_bytes"])
            self.assertGreater(row["selected_bytes"], 0)
        profiles["desktop-app"] = ["AA-NONE-001"]
        with contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as stop:
            BENCH["main"]([])
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("desktop-app S: thiếu ['AA-NONE-001']", err.getvalue())

    def test_command_line_reads_a_pairs_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            pairs = Path(tmp) / "pairs.json"
            pairs.write_text(json.dumps(self.rows()), encoding="utf-8")
            done = cli(BENCH_TOOL, "--pairs", pairs)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            self.assertEqual(json.loads(done.stdout)["missing"], [])
