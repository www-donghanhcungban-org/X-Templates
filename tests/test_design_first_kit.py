"""Bộ giả lập biên mạng prototype-kit (T-5734): chạy thật bằng `node --test`, kèm đột biến để chứng minh test bắt được lỗi.

Chạy trên bản sao tạm ngoài `framework/templates/` để không tạo thư mục phụ nào trong cây mẫu.
"""

import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "framework/templates/prototype-kit"
MODULE = "mock-edge.js"
SUITE = "mock-edge.test.mjs"
WORKFLOW = ROOT / "framework/06-design-ux/design-first-prototype-workflow.md"
EXPECTED_NODE_TESTS = 25
NODE_TIMEOUT_S = 120
# Đột biến: (mô tả, đoạn gốc, đoạn thay). Mỗi đột biến phải làm bộ test Node đỏ.
MUTATIONS = (
    ("bỏ kiểm origin", "url.origin !== new URL(origin).origin ||", "false ||"),
    ("bỏ kiểm tiền tố", "!url.pathname.startsWith(prefix)", "false"),
    ("flaky đổi chu kỳ", "FLAKY_EVERY = 3", "FLAKY_EVERY = 4"),
    ("error lỗi mãi mãi", "!edge.failedOnce", "true"),
    ("slow không chờ", 'if (active === "slow") await wait(slowMs);', ""),
    ("uninstall không trả fetch", "target.fetch = restore;", ""),
    ("mã không thân vẫn có thân", "NO_BODY_STATUS.has(result.status)", "false"),
    ("phong bì nhận theo trường status", "out?.[ENVELOPE] === true", 'typeof out?.status === "number"'),
    ("Request mất thân", "await input.clone().text()", "null"),
    ("URL không được nhận", "(input.href ?? input.url)", "input.url"),
    ("mã phần trăm hỏng ném ra ngoài", "return { malformed: true };", 'throw new URIError("hỏng");'),
    ("gỡ đạp lên bản cài sau", "if (target.fetch !== mocked) return;", ""),
    ("gỡ không bỏ qua lớp đã gỡ", "lower?.removed", "false"),
    ("lớp đã gỡ vẫn trả dữ liệu giả", "if (layer.removed) return layer.below(input, init);", ""),
    ("mã không hợp lệ lọt qua", "!Number.isInteger(status) || status < 200 || status > 599", "false"),
    ("mã không ép số", "const status = Number(result.status);", "const status = result.status;"),
    ("thân undefined không thành null", "result.body === undefined ? null : result.body", "result.body"),
    ("handler async không được chờ", "await found.route.run(", "found.route.run("),
    (
        "thân không phải chuỗi bị bỏ",
        "else if (init.body !== undefined && init.body !== null) rawBody = await new Response(init.body).text();",
        "else if (init.body !== undefined && init.body !== null) rawBody = null;",
    ),
    ("thân form bị parse JSON", "form === null && asJson && typeof rawBody", "asJson && typeof rawBody"),
    ("thân form không nhận ra", '(typeof FormData !== "undefined" && value instanceof FormData) ||', ""),
    (
        "URLSearchParams không nhận ra",
        '(typeof URLSearchParams !== "undefined" && value instanceof URLSearchParams)',
        "false",
    ),
    ("File không đổi thành tên tệp", 'typeof field === "string" ? field : field.name', "field"),
    (
        "thân form không đọc rawBody",
        "form = formFields(init.body);\n      rawBody = await new Response(init.body).text();",
        "form = formFields(init.body);",
    ),
    ("form không tới handler", "      form,\n      state: edge.state,", "      form: null,\n      state: edge.state,"),
    ("thân khác JSON vẫn bị parse", "form === null && asJson && typeof", "form === null && typeof"),
    ("kiểu nội dung bỏ qua init.headers", "new Headers(init.headers ?? fromRequest)", "new Headers(fromRequest)"),
    ("urlencoded qua init không cho form", "/^application\\/x-www-form-urlencoded/i.test(contentType)", "false"),
    ("formData hỏng làm ném lỗi", "formData().then(formFields, () => null)", "formData().then(formFields)"),
    ("Request mang form bị parse JSON", "if (FORM_TYPE.test(", "if (false && FORM_TYPE.test("),
    ("rawBody không tới handler", "      rawBody,\n      form,", "      rawBody: null,\n      form,"),
)


def run_node(directory: Path) -> subprocess.CompletedProcess[str]:
    node = shutil.which("node")
    if node is None:
        raise AssertionError("Không thấy `node` trong PATH: bộ giả lập cần Node ≥ 20 để kiểm hành vi thật.")
    return subprocess.run(
        [node, "--test"],
        cwd=directory,
        capture_output=True,
        text=True,
        timeout=NODE_TIMEOUT_S,
        check=False,
        env={**os.environ, "NODE_NO_WARNINGS": "1"},
    )


def copy_kit(destination: Path, source_text: str | None = None) -> None:
    shutil.copy(KIT / SUITE, destination / SUITE)
    text = (KIT / MODULE).read_text(encoding="utf-8") if source_text is None else source_text
    (destination / MODULE).write_text(text, encoding="utf-8")


class KitBehaviourTest(unittest.TestCase):
    def test_node_suite_passes_on_a_clean_copy(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-kit-") as tmp:
            copy_kit(Path(tmp))
            proc = run_node(Path(tmp))
        self.assertEqual(proc.returncode, 0, proc.stdout[-1500:] + proc.stderr[-500:])
        self.assertRegex(proc.stdout, rf"ℹ pass {EXPECTED_NODE_TESTS}\b")
        self.assertRegex(proc.stdout, r"ℹ fail 0\b")

    def test_every_mutation_turns_the_suite_red(self) -> None:
        original = (KIT / MODULE).read_text(encoding="utf-8")
        for name, old, new in MUTATIONS:
            with self.subTest(mutation=name):
                self.assertEqual(original.count(old), 1, f"đoạn gốc phải xuất hiện đúng một lần: {old!r}")
                with tempfile.TemporaryDirectory(prefix="xt-kit-") as tmp:
                    copy_kit(Path(tmp), original.replace(old, new))
                    proc = run_node(Path(tmp))
                self.assertNotEqual(proc.returncode, 0, f"đột biến '{name}' lọt qua bộ test")

    def test_the_kit_directory_stays_clean_after_running(self) -> None:
        names = sorted(p.name for p in KIT.iterdir())
        self.assertEqual(names, sorted(["README.md", SUITE, MODULE]))


class KitContractTest(unittest.TestCase):
    """Khoá văn bản của hợp đồng §4: giả lập ở biên, không nhánh prototype, không gọi mạng, ngoài cây nguồn."""

    def setUp(self) -> None:
        self.source = (KIT / MODULE).read_text(encoding="utf-8")
        self.readme = (KIT / "README.md").read_text(encoding="utf-8")
        self.workflow = WORKFLOW.read_text(encoding="utf-8")

    def test_module_has_no_prototype_branches_and_no_dependencies(self) -> None:
        self.assertIsNone(re.search(r"\bif\s*\(\s*(?:is)?[Pp]rototype\b", self.source))
        self.assertIsNone(re.search(r"^\s*import\s", self.source, re.M), "bộ giả lập không phụ thuộc gói nào")
        self.assertIsNone(re.search(r"\brequire\(", self.source))

    def test_module_exports_the_documented_api_and_five_scenarios(self) -> None:
        for name in ("installMockEdge", "scenarioFrom", "describeRoutes", "contractTable", "SCENARIOS", "json"):
            with self.subTest(name=name):
                self.assertRegex(self.source, rf"export (?:async )?(?:function|const) {name}\b")
        scenarios = re.search(r"SCENARIOS = \[([^\]]*)\]", self.source)
        assert scenarios is not None
        self.assertEqual(re.findall(r'"(\w+)"', scenarios.group(1)), ["default", "empty", "error", "slow", "flaky"])

    def test_readme_states_the_placement_rule_the_cleanup_rule_and_the_limits(self) -> None:
        flat = " ".join(self.readme.split())
        for needle in (
            "ngoài `src/`",
            "Xoá thư mục `prototype/`",
            "ghi D-NNN",
            "Không chứng minh",
            "Chưa thử trong khung này",
            "không bịa",
            "node --test",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, flat)

    def test_readme_example_uses_only_exported_names(self) -> None:
        imports = re.search(r"import \{([^}]*)\} from \"\./mock-edge\.js\"", self.readme)
        assert imports is not None
        for name in (n.strip() for n in imports.group(1).split(",")):
            self.assertRegex(self.source, rf"export (?:async )?(?:function|const) {name}\b")

    def test_workflow_points_to_the_kit_and_both_are_indexed(self) -> None:
        self.assertIn("../templates/prototype-kit/README.md", self.workflow)
        index = (ROOT / "framework/templates/README.md").read_text(encoding="utf-8")
        self.assertIn("[`prototype-kit/`](prototype-kit/README.md)", index)

    def test_framework_docs_of_the_kit_do_not_link_into_repo_only_docs(self) -> None:
        self.assertNotRegex(self.readme, r"\]\((?:\.\./)+docs/")


if __name__ == "__main__":
    unittest.main()
