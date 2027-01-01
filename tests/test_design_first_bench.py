"""Bộ đề đo có đối chứng lát dọc cũ so với Design-First (T-5719).

Các hàm `check_*` ở mức module trả danh sách lỗi (rỗng là đạt) để T-5720 dùng lại khi chạy cặp đối chứng.
Bộ đề không chạy model, không gọi mạng; mọi dữ liệu mẫu là dữ liệu tổng hợp.
"""

import copy
from datetime import date, timedelta
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import re
import tempfile
import unicodedata
from typing import Any, Callable
import unittest

ROOT = Path(__file__).resolve().parent.parent
BENCH = Path(__file__).resolve().parent / "fixtures" / "design_first"
HOLDOUT_REF = "fixtures/design_first/holdout"
# Thư mục tài liệu tinh chỉnh quy trình: không được dẫn tới tập giữ riêng.
TUNING_DOC_DIRS = ("framework", ".claude/skills")

KINDS = ("saas-dashboard", "education", "commerce", "content", "data-admin", "mobile")
SPLITS = ("tuning", "holdout")
MANIFEST_KEYS = {"schema", "license", "pinned", "viewport_widths", "tasks"}
LICENSE_KEYS = {"spdx", "holder", "note"}
TASK_KEYS = {"id", "kind", "split", "brief", "sample_data", "widths", "sha256"}
ASSET_KEYS = {"url", "license", "sha256"}
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
WIDTH_MIN, WIDTH_MAX = 320, 2560
BRIEF_SECTIONS = (
    "## Người dùng",
    "## Việc cần làm",
    "## Tác vụ chấm được",
    "## Ràng buộc: không làm",
    "## Tiêu chí hoàn thành quan sát được",
)
# Từ gợi ý bố cục/thị giác: đề bài không được dẫn dắt thiết kế.
LAYOUT_HINTS = ("bố cục", "layout", "sidebar", "thanh bên", "biểu đồ", "màu", "lưới", "card", "thẻ ", "giao diện tối")
EMAIL_RE = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)")
# 9–11 chữ số liền, hoặc dạng số điện thoại có dấu phân cách.
PHONE_RES = (re.compile(r"(?<!\d)\d{9,11}(?!\d)"), re.compile(r"(?<!\d)\+?\d{2,3}[ .-]\d{3}[ .-]\d{3,4}(?!\d)"))
SECRET_RES = (
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"),
    re.compile(r"\bghp_[A-Za-z0-9]{8,}"),
    re.compile(r"\bAKIA[0-9A-Z]{8,}"),
    re.compile(r"\bxox[abp]-[A-Za-z0-9-]{8,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
)

Reader = Callable[[str], "bytes | None"]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_manifest(root: Path = BENCH) -> dict[str, Any]:
    return json.loads((root / "manifest.json").read_text(encoding="utf-8"))


def file_reader(root: Path = BENCH) -> Reader:
    """Đọc tệp theo đường dẫn tương đối trong bộ đề; `None` khi không có tệp."""

    def read(relative: str) -> "bytes | None":
        path = root / relative
        return path.read_bytes() if path.is_file() else None

    return read


def license_spdx(text: str) -> "str | None":
    """SPDX của `LICENSE` ở gốc repo; chỉ nhận dạng MIT (giấy phép của repo), còn lại `None`."""
    if text.lstrip().startswith("MIT License") and "Permission is hereby granted, free of charge" in text:
        return "MIT"
    return None


def normalize_text(text: str) -> str:
    """Chuẩn hoá để so trùng: NFC, hạ chữ, bỏ dấu câu, gộp khoảng trắng."""
    folded = unicodedata.normalize("NFC", text).casefold()
    return " ".join(re.sub(r"[^\w\s]", " ", folded).split())


def brief_title(text: str) -> str:
    first = text.lstrip().splitlines()[0] if text.strip() else ""
    return first.removeprefix("# ").strip()


def _is_relative(path: Any) -> bool:
    if not isinstance(path, str) or not path:
        return False
    parts = Path(path).parts
    return not Path(path).is_absolute() and ".." not in parts


def _check_license_schema(lic: Any) -> list[str]:
    if not isinstance(lic, dict) or set(lic) != LICENSE_KEYS or not all(isinstance(v, str) and v for v in lic.values()):
        return [f"license phải có đúng các khoá {sorted(LICENSE_KEYS)} là chuỗi không rỗng"]
    return []


def _check_pinned_schema(pinned: Any) -> list[str]:
    if (
        not isinstance(pinned, dict)
        or set(pinned) != {"external_assets"}
        or not isinstance(pinned["external_assets"], list)
    ):
        return ["pinned phải có đúng khoá external_assets là danh sách"]
    errors: list[str] = []
    for asset in pinned["external_assets"]:
        if not isinstance(asset, dict) or set(asset) != ASSET_KEYS:
            errors.append(f"tài sản ngoài phải có đúng khoá {sorted(ASSET_KEYS)}")
        elif not (str(asset["url"]).startswith("https://") and asset["license"] and SHA_RE.match(str(asset["sha256"]))):
            errors.append(f"tài sản ngoài ghim sai: {asset['url']}")
    return errors


def _check_viewport_schema(vw: Any) -> list[str]:
    if not isinstance(vw, list) or not vw or not all(type(w) is int and WIDTH_MIN <= w <= WIDTH_MAX for w in vw):
        return [f"viewport_widths phải là danh sách số nguyên trong [{WIDTH_MIN}, {WIDTH_MAX}]"]
    return []


def check_manifest_schema(manifest: Any) -> list[str]:
    """Lược đồ đóng: khoá thừa hay thiếu đều là lỗi."""
    if not isinstance(manifest, dict):
        return ["manifest không phải đối tượng JSON"]
    if set(manifest) != MANIFEST_KEYS:
        return [f"khoá manifest sai: {sorted(set(manifest) ^ MANIFEST_KEYS)}"]
    errors: list[str] = []
    if manifest["schema"] != 1:
        errors.append("schema phải là 1")
    errors += _check_license_schema(manifest["license"])
    errors += _check_pinned_schema(manifest["pinned"])
    errors += _check_viewport_schema(manifest["viewport_widths"])
    tasks = manifest["tasks"]
    if not isinstance(tasks, list) or not tasks:
        return errors + ["tasks phải là danh sách không rỗng"]
    for task in tasks:
        errors.extend(_check_task_schema(task))
    return errors


def _check_task_schema(task: Any) -> list[str]:
    if not isinstance(task, dict) or set(task) != TASK_KEYS:
        return [f"khoá của đề sai: {task.get('id') if isinstance(task, dict) else task!r}"]
    tid = task["id"]
    errors: list[str] = []
    if not (isinstance(tid, str) and ID_RE.match(tid)):
        errors.append(f"id không hợp lệ: {tid!r}")
    if task["kind"] not in KINDS:
        errors.append(f"{tid}: kind ngoài sáu loại: {task['kind']!r}")
    if task["split"] not in SPLITS:
        errors.append(f"{tid}: split phải là tuning hoặc holdout")
    for field in ("brief", "sample_data"):
        path = task[field]
        if not _is_relative(path):
            errors.append(f"{tid}: {field} phải là đường dẫn tương đối, không có ..")
        elif task["split"] in SPLITS and not path.startswith(task["split"] + "/"):
            errors.append(f"{tid}: {field} phải nằm dưới thư mục {task['split']}/")
    sha = task["sha256"]
    if (
        not isinstance(sha, dict)
        or set(sha) != {"brief", "sample_data"}
        or not all(isinstance(v, str) and SHA_RE.match(v) for v in sha.values())
    ):
        errors.append(f"{tid}: sha256 phải có hai khoá brief, sample_data là chuỗi hex 64 ký tự")
    return errors


def check_widths(manifest: dict[str, Any]) -> list[str]:
    """Mỗi đề có ít nhất hai bề rộng khác nhau, đều thuộc `viewport_widths`."""
    allowed = set(manifest["viewport_widths"])
    errors: list[str] = []
    for task in manifest["tasks"]:
        widths = task["widths"]
        if not isinstance(widths, list) or len(set(widths)) < 2:
            errors.append(f"{task['id']}: cần ít nhất hai bề rộng khác nhau")
        elif not set(widths) <= allowed:
            errors.append(f"{task['id']}: widths ngoài viewport_widths")
    return errors


def check_coverage(manifest: dict[str, Any]) -> list[str]:
    """Id không trùng; ít nhất hai loại sản phẩm, mỗi loại có cả tuning lẫn holdout."""
    errors: list[str] = []
    ids = [task["id"] for task in manifest["tasks"]]
    if len(ids) != len(set(ids)):
        errors.append("id đề trùng nhau")
    splits_by_kind: dict[str, set[str]] = {}
    for task in manifest["tasks"]:
        splits_by_kind.setdefault(task["kind"], set()).add(task["split"])
    if len(splits_by_kind) < 2:
        errors.append("cần ít nhất hai loại sản phẩm")
    for kind, splits in sorted(splits_by_kind.items()):
        if splits != set(SPLITS):
            errors.append(f"{kind}: thiếu tuning hoặc holdout")
    return errors


def check_files(manifest: dict[str, Any], read: Reader) -> list[str]:
    """Tệp liệt kê phải tồn tại và khớp SHA-256 (băm thật nội dung)."""
    errors: list[str] = []
    for task in manifest["tasks"]:
        for field in ("brief", "sample_data"):
            data = read(task[field])
            if data is None:
                errors.append(f"{task['id']}: thiếu tệp {task[field]}")
            elif sha256_bytes(data) != task["sha256"][field]:
                errors.append(f"{task['id']}: sha256 lệch ở {task[field]}")
    return errors


def check_brief(text: str) -> list[str]:
    """Đề bài đủ năm mục, 3–5 tác vụ đánh số, không gợi ý bố cục/thị giác."""
    errors = [f"thiếu mục {s!r}" for s in BRIEF_SECTIONS if s not in text]
    match = re.search(r"## Tác vụ chấm được\n(.*?)(?=\n## |\Z)", text, re.S)
    if match is not None:
        count = len(re.findall(r"^\d+\. ", match.group(1), re.M))
        if not 3 <= count <= 5:
            errors.append(f"số tác vụ chấm được phải từ 3 đến 5, đang có {count}")
    lowered = text.casefold()
    errors.extend(f"đề gợi ý bố cục/thị giác: {hint.strip()!r}" for hint in LAYOUT_HINTS if hint in lowered)
    return errors


def check_split_isolation(manifest: dict[str, Any], read: Reader) -> list[str]:
    """Đề holdout không trùng đề tuning (nguyên văn hay sau chuẩn hoá); không đề nào trùng tiêu đề."""
    errors: list[str] = []
    texts: dict[str, tuple[str, str]] = {}
    for task in manifest["tasks"]:
        raw = read(task["brief"])
        if raw is not None:
            text = raw.decode("utf-8")
            texts[task["id"]] = (normalize_text(text), normalize_text(brief_title(text)))
    by_split: dict[str, list[str]] = {
        s: [t["id"] for t in manifest["tasks"] if t["split"] == s and t["id"] in texts] for s in SPLITS
    }
    for hid in by_split["holdout"]:
        for tid in by_split["tuning"]:
            if texts[hid][0] == texts[tid][0]:
                errors.append(f"{hid} trùng đề {tid}")
    titles = [title for _, title in texts.values()]
    if len(titles) != len(set(titles)):
        errors.append("hai đề trùng tiêu đề")
    return errors


def check_sample_data(text: str) -> list[str]:
    """Dữ liệu mẫu hợp lệ JSON và tổng hợp: email miền dành riêng, không số điện thoại, không giống khoá."""
    errors: list[str] = []
    try:
        json.loads(text)
    except json.JSONDecodeError as exc:
        errors.append(f"JSON không hợp lệ: {exc.msg}")
    for match in EMAIL_RE.finditer(text):
        domain = match.group(1).lower()
        if not (domain.endswith(".test") or domain == "example.com"):
            errors.append(f"email ngoài miền dành riêng: {match.group(0)}")
    errors.extend(f"giống số điện thoại: {m.group(0)}" for rx in PHONE_RES for m in rx.finditer(text))
    errors.extend(f"giống khoá/bí mật: {m.group(0)[:12]}" for rx in SECRET_RES for m in rx.finditer(text))
    return errors


def check_secrets_in_brief(text: str) -> list[str]:
    return [f"giống khoá/bí mật: {m.group(0)[:12]}" for rx in SECRET_RES for m in rx.finditer(text)]


def check_holdout_unreferenced(root: Path, dirs: tuple[str, ...] = TUNING_DOC_DIRS) -> list[str]:
    """Tài liệu tinh chỉnh không được nhắc đường dẫn tập giữ riêng."""
    errors: list[str] = []
    for directory in dirs:
        base = root / directory
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and HOLDOUT_REF in path.read_text(encoding="utf-8", errors="ignore"):
                errors.append(f"{path.relative_to(root)} nhắc tới tập giữ riêng")
    return errors


def check_license(manifest: dict[str, Any], license_text: str) -> list[str]:
    spdx = license_spdx(license_text)
    if spdx is None:
        return ["LICENSE ở gốc không nhận dạng được"]
    if manifest["license"]["spdx"] != spdx:
        return [f"license.spdx {manifest['license']['spdx']!r} khác LICENSE {spdx!r}"]
    return []


def check_all(root: Path = BENCH, license_text: "str | None" = None) -> list[str]:
    """Toàn bộ kiểm lược đồ, tệp, tách tập và dữ liệu mẫu; T-5720 gọi trước khi chạy cặp đối chứng."""
    manifest = load_manifest(root)
    errors = check_manifest_schema(manifest)
    if errors:
        return errors
    read = file_reader(root)
    errors += (
        check_widths(manifest)
        + check_coverage(manifest)
        + check_files(manifest, read)
        + check_split_isolation(manifest, read)
    )
    for task in manifest["tasks"]:
        brief, data = read(task["brief"]), read(task["sample_data"])
        if brief is not None:
            errors += [
                f"{task['id']}: {e}"
                for e in check_brief(brief.decode("utf-8")) + check_secrets_in_brief(brief.decode("utf-8"))
            ]
        if data is not None:
            errors += [f"{task['id']}: {e}" for e in check_sample_data(data.decode("utf-8"))]
    if license_text is not None:
        errors += check_license(manifest, license_text)
    return errors


def mutated_reader(read: Reader, relative: str) -> Reader:
    """Bản đọc có sửa đúng một byte của một tệp, để thử ca âm trong bộ nhớ."""

    def mutated(path: str) -> "bytes | None":
        data = read(path)
        if path == relative and data:
            return bytes([data[0] ^ 1]) + data[1:]
        return data

    return mutated


class ManifestTest(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = load_manifest()
        self.read = file_reader()

    def test_schema_is_closed_and_valid(self) -> None:
        self.assertEqual(check_manifest_schema(self.manifest), [])

    def test_whole_bench_passes(self) -> None:
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertEqual(check_all(BENCH, license_text), [])
        self.assertEqual(check_all(BENCH), [])

    def test_no_external_assets_pinned(self) -> None:
        self.assertEqual(self.manifest["pinned"]["external_assets"], [])

    def test_at_least_two_kinds_each_with_both_splits(self) -> None:
        self.assertEqual(check_coverage(self.manifest), [])
        kinds = {t["kind"] for t in self.manifest["tasks"]}
        self.assertGreaterEqual(len(kinds), 2)
        for kind in kinds:
            self.assertEqual({t["split"] for t in self.manifest["tasks"] if t["kind"] == kind}, set(SPLITS))

    def test_widths_inside_viewports(self) -> None:
        self.assertEqual(check_widths(self.manifest), [])
        self.assertEqual(self.manifest["viewport_widths"], [390, 1280])

    def test_files_exist_and_hash_matches(self) -> None:
        self.assertEqual(check_files(self.manifest, self.read), [])
        for task in self.manifest["tasks"]:
            self.assertTrue((BENCH / task["brief"]).is_file())
            self.assertTrue((BENCH / task["sample_data"]).is_file())

    def test_holdout_is_physically_separate(self) -> None:
        for task in self.manifest["tasks"]:
            self.assertTrue(task["brief"].startswith(task["split"] + "/"))
            self.assertTrue(task["sample_data"].startswith(task["split"] + "/"))
        self.assertEqual(sorted(p.name for p in BENCH.iterdir() if p.is_dir()), ["holdout", "tuning"])

    def test_split_isolation(self) -> None:
        self.assertEqual(check_split_isolation(self.manifest, self.read), [])

    def test_holdout_not_referenced_in_tuning_docs(self) -> None:
        self.assertEqual(check_holdout_unreferenced(ROOT), [])

    def test_license_matches_repo(self) -> None:
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertEqual(license_spdx(license_text), "MIT")
        self.assertEqual(check_license(self.manifest, license_text), [])

    def test_sample_data_is_synthetic(self) -> None:
        for task in self.manifest["tasks"]:
            text = (BENCH / task["sample_data"]).read_text(encoding="utf-8")
            self.assertEqual(check_sample_data(text), [], task["id"])
            self.assertGreater(len(text), 100)

    def test_briefs_are_well_formed(self) -> None:
        for task in self.manifest["tasks"]:
            text = (BENCH / task["brief"]).read_text(encoding="utf-8")
            self.assertEqual(check_brief(text), [], task["id"])
            self.assertEqual(check_secrets_in_brief(text), [])


class NegativeCaseTest(unittest.TestCase):
    """Ca âm: bản sao đột biến trong bộ nhớ phải bị hàm kiểm phát hiện."""

    def setUp(self) -> None:
        self.manifest = load_manifest()
        self.read = file_reader()

    def mutate(self, edit: Callable[[dict[str, Any]], None]) -> dict[str, Any]:
        clone = copy.deepcopy(self.manifest)
        edit(clone)
        return clone

    def test_one_byte_flip_changes_sha_and_is_detected(self) -> None:
        for task in self.manifest["tasks"]:
            for field in ("brief", "sample_data"):
                errors = check_files(self.manifest, mutated_reader(self.read, task[field]))
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("sha256 lệch", errors[0])

    def test_missing_file_is_detected(self) -> None:
        errors = check_files(self.manifest, lambda _p: None)
        self.assertEqual(len(errors), 2 * len(self.manifest["tasks"]))
        self.assertIn("thiếu tệp", errors[0])

    def test_mutated_reader_leaves_other_files_and_empty_files_alone(self) -> None:
        first = self.manifest["tasks"][0]
        reader = mutated_reader(self.read, first["brief"])
        self.assertEqual(reader(first["sample_data"]), self.read(first["sample_data"]))
        self.assertIsNone(reader("khong-co-tep.md"))
        self.assertEqual(mutated_reader(lambda _p: b"", "x")("x"), b"")

    def test_schema_rejects_mutations(self) -> None:
        cases: dict[str, Callable[[dict[str, Any]], None]] = {
            "khoá thừa": lambda m: m.update(extra=1),
            "schema": lambda m: m.update(schema=2),
            "license thiếu khoá": lambda m: m["license"].pop("holder"),
            "license rỗng": lambda m: m["license"].update(note=""),
            "pinned sai": lambda m: m.update(pinned={"external_assets": "x"}),
            "pinned thiếu": lambda m: m.update(pinned={}),
            "tài sản thiếu khoá": lambda m: m["pinned"]["external_assets"].append({"url": "https://example.test/a"}),
            "tài sản không ghim": lambda m: m["pinned"]["external_assets"].append(
                {"url": "http://example.test/a", "license": "MIT", "sha256": "0"}
            ),
            "viewport sai": lambda m: m.update(viewport_widths=[10]),
            "viewport rỗng": lambda m: m.update(viewport_widths=[]),
            "tasks rỗng": lambda m: m.update(tasks=[]),
            "đề thiếu khoá": lambda m: m["tasks"][0].pop("kind"),
            "id xấu": lambda m: m["tasks"][0].update(id="Xấu id"),
            "kind lạ": lambda m: m["tasks"][0].update(kind="game"),
            "split lạ": lambda m: m["tasks"][0].update(split="dev"),
            "đường dẫn tuyệt đối": lambda m: m["tasks"][0].update(brief="/etc/passwd"),
            "đường dẫn .. ": lambda m: m["tasks"][0].update(sample_data="tuning/../x.json"),
            "đường dẫn rỗng": lambda m: m["tasks"][0].update(brief=""),
            "sai thư mục tách tập": lambda m: m["tasks"][0].update(brief="holdout/x/brief.md"),
            "sha sai": lambda m: m["tasks"][0]["sha256"].update(brief="abc"),
            "sha thiếu khoá": lambda m: m["tasks"][0].update(sha256={}),
        }
        for name, edit in cases.items():
            with self.subTest(name):
                self.assertNotEqual(check_manifest_schema(self.mutate(edit)), [])
        self.assertEqual(check_manifest_schema([]), ["manifest không phải đối tượng JSON"])
        self.assertIn("khoá của đề sai", check_manifest_schema(self.mutate(lambda m: m["tasks"].append(5)))[0])

    def test_valid_pinned_asset_is_accepted(self) -> None:
        asset = {"url": "https://example.test/a.png", "license": "CC0-1.0", "sha256": "0" * 64}
        manifest = self.mutate(lambda m: m["pinned"]["external_assets"].append(asset))
        self.assertEqual(check_manifest_schema(manifest), [])

    def test_widths_rejects_mutations(self) -> None:
        self.assertNotEqual(check_widths(self.mutate(lambda m: m["tasks"][0].update(widths=[390]))), [])
        self.assertNotEqual(check_widths(self.mutate(lambda m: m["tasks"][0].update(widths=[390, 390]))), [])
        self.assertNotEqual(check_widths(self.mutate(lambda m: m["tasks"][0].update(widths=[390, 999]))), [])
        self.assertNotEqual(check_widths(self.mutate(lambda m: m["tasks"][0].update(widths="x"))), [])

    def test_coverage_rejects_mutations(self) -> None:
        dup = self.mutate(lambda m: m["tasks"][1].update(id=m["tasks"][0]["id"]))
        self.assertIn("id đề trùng nhau", check_coverage(dup))
        one_kind = self.mutate(lambda m: [t.update(kind="education") for t in m["tasks"]])
        self.assertIn("cần ít nhất hai loại sản phẩm", check_coverage(one_kind))
        no_holdout = self.mutate(lambda m: [t.update(split="tuning") for t in m["tasks"]])
        self.assertTrue(any("thiếu tuning hoặc holdout" in e for e in check_coverage(no_holdout)))

    def test_split_isolation_rejects_copy_and_title_clash(self) -> None:
        tuning = next(t for t in self.manifest["tasks"] if t["split"] == "tuning")
        holdout = next(t for t in self.manifest["tasks"] if t["split"] == "holdout")
        original = self.read(tuning["brief"])
        assert original is not None

        def clone(path: str) -> "bytes | None":
            # Đề holdout là bản chép của đề tuning, chỉ khác hoa/thường, dấu câu và khoảng trắng.
            if path == holdout["brief"]:
                return original.decode("utf-8").upper().replace(" ", "  ").encode("utf-8")
            return self.read(path)

        errors = check_split_isolation(self.manifest, clone)
        self.assertTrue(any(holdout["id"] in e and "trùng đề" in e for e in errors), errors)
        self.assertIn("hai đề trùng tiêu đề", errors)

        def missing(path: str) -> "bytes | None":
            return None if path == holdout["brief"] else self.read(path)

        self.assertEqual(check_split_isolation(self.manifest, missing), [])

    def test_sample_data_rejects_unsafe_content(self) -> None:
        bad = {
            "email thật": '{"e": "ai.do@gmail.com"}',
            "số điện thoại liền": '{"p": "0912345678"}',
            "số điện thoại có dấu": '{"p": "091 234 5678"}',
            "khoá sk": '{"k": "sk-abcdefghijkl"}',
            "khoá github": '{"k": "ghp_abcdefghijkl"}',
            "khoá aws": '{"k": "AKIAABCDEFGHIJ"}',
            "khoá riêng": '{"k": "-----BEGIN RSA PRIVATE KEY"}',
            "JSON hỏng": '{"a": ',
        }
        for name, text in bad.items():
            with self.subTest(name):
                self.assertNotEqual(check_sample_data(text), [])
        for ok in ('{"e": "a@example.test"}', '{"e": "a@x.example.test"}', '{"e": "a@example.com"}', '{"n": 123456}'):
            self.assertEqual(check_sample_data(ok), [], ok)

    def test_brief_rejects_hints_and_wrong_task_count(self) -> None:
        text = (BENCH / self.manifest["tasks"][0]["brief"]).read_text(encoding="utf-8")
        self.assertNotEqual(check_brief(text + "\nDùng bố cục hai cột."), [])
        self.assertNotEqual(check_brief(text.replace("## Người dùng", "## Khác")), [])
        self.assertNotEqual(check_brief(re.sub(r"^[345]\. .*$", "", text, flags=re.M)), [])
        self.assertNotEqual(check_brief(text.replace("\n5. ", "\n5. a\n6. ")), [])
        self.assertNotEqual(check_secrets_in_brief("khoá sk-abcdefghijkl"), [])

    def test_holdout_reference_in_docs_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            docs = root / "framework"
            docs.mkdir()
            (docs / "ok.md").write_text("không nhắc gì", encoding="utf-8")
            self.assertEqual(check_holdout_unreferenced(root), [])
            (docs / "bad.md").write_text(f"xem tests/{HOLDOUT_REF}/x", encoding="utf-8")
            errors = check_holdout_unreferenced(root)
            self.assertEqual(len(errors), 1)
            self.assertIn("bad.md", errors[0])

    def test_license_mismatch_is_detected(self) -> None:
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        wrong = self.mutate(lambda m: m["license"].update(spdx="Apache-2.0"))
        self.assertIn("khác LICENSE", check_license(wrong, license_text)[0])
        self.assertIn("không nhận dạng", check_license(self.manifest, "Giấy phép riêng")[0])
        self.assertIsNone(license_spdx("MIT License\nkhông đủ điều khoản"))

    def test_check_all_stops_at_schema_errors(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "manifest.json").write_text('{"schema": 1}', encoding="utf-8")
            self.assertEqual(len(check_all(root)), 1)

    def test_check_all_reports_tampered_and_missing_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "bench"
            root.mkdir()
            manifest = copy.deepcopy(self.manifest)
            for task in manifest["tasks"][:2]:
                for field in ("brief", "sample_data"):
                    target = root / task[field]
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes((BENCH / task[field]).read_bytes())
            (root / manifest["tasks"][0]["brief"]).write_text("# Hỏng\nsk-abcdefghijkl", encoding="utf-8")
            (root / manifest["tasks"][1]["sample_data"]).write_text('{"e": "a@gmail.com"}', encoding="utf-8")
            (root / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
            errors = check_all(root)
            self.assertTrue(any("thiếu tệp" in e for e in errors))
            self.assertTrue(any("sha256 lệch" in e for e in errors))
            self.assertTrue(any("email ngoài miền" in e for e in errors))
            self.assertTrue(any("giống khoá" in e for e in errors))
            self.assertTrue(any("thiếu mục" in e for e in errors))


# ------------------------------------------------------------------ kết quả đo lát 5 (T-5720, D-874)

RESULTS_PATH = ROOT / "docs" / "ops" / "design-first-bench-results.json"
REPORT_PATH = ROOT / "docs" / "ops" / "DESIGN-FIRST-BENCH.md"
PAIR_IDS = ("fleet-1", "fleet-2", "fleet-3", "edu-1", "edu-2", "edu-3")
ARM_KEYS = {"ux", "ux_total", "tasks_pass", "cost_usd", "probe_clean", "lint_findings"}
RESULT_KEYS = {"schema", "recorded", "decision", "fixture_commit", "arms", "scale", "pairs"}
SPEND_CAP_USD = 100  # D-869: trần của lát 5
TASKS_PASS_RE = re.compile(r"^[0-5]/5$")


def vn(value: float, digits: int) -> str:
    """Số theo cách viết của báo cáo: dấu phẩy thập phân."""
    return f"{value:.{digits}f}".replace(".", ",")


def _check_arm(pair_id: str, arm: str, doc: Any, widths: list[int], total_max: int) -> list[str]:
    where = f"{pair_id}/{arm}"
    if not isinstance(doc, dict) or set(doc) != ARM_KEYS:
        return [f"{where}: khoá của nhánh sai"]
    errors: list[str] = []
    ux = doc["ux"]
    if not isinstance(ux, dict) or set(ux) != {str(w) for w in widths}:
        return [f"{where}: ux phải có đúng các bề rộng {widths}"]
    for width, items in ux.items():
        if not (isinstance(items, list) and len(items) == 5 and all(type(i) is int and 1 <= i <= 5 for i in items)):
            errors.append(f"{where}: ux[{width}] phải là 5 số nguyên 1–5")
    if not errors and doc["ux_total"] != sum(sum(items) for items in ux.values()):
        errors.append(f"{where}: ux_total không bằng tổng các mục")
    if not errors and not 0 < doc["ux_total"] <= total_max:
        errors.append(f"{where}: ux_total ngoài thang")
    if not (
        isinstance(doc["tasks_pass"], dict) and all(TASKS_PASS_RE.match(str(v)) for v in doc["tasks_pass"].values())
    ):
        errors.append(f"{where}: tasks_pass phải có dạng n/5 cho mỗi bề rộng")
    if not (isinstance(doc["cost_usd"], float) and doc["cost_usd"] > 0):
        errors.append(f"{where}: cost_usd phải là số dương")
    if type(doc["probe_clean"]) is not bool or type(doc["lint_findings"]) is not int or doc["lint_findings"] < 0:
        errors.append(f"{where}: probe_clean/lint_findings sai kiểu")
    return errors


def check_results(doc: Any, holdout_briefs: set[str]) -> list[str]:
    """Lược đồ đóng của tệp kết quả; rỗng là đạt. `holdout_briefs` là các thư mục đề holdout của manifest."""
    if not isinstance(doc, dict) or set(doc) != RESULT_KEYS:
        return ["khoá của tệp kết quả sai"]
    errors: list[str] = []
    if doc["schema"] != 1 or doc["decision"] != "D-874":
        errors.append("schema phải là 1 và decision là D-874")
    scale = doc["scale"]
    if not (isinstance(scale, dict) and set(scale) == {"ux_items", "item_max", "widths", "total_max"}):
        return errors + ["scale sai khoá"]
    if scale["total_max"] != scale["ux_items"] * scale["item_max"] * len(scale["widths"]):
        errors.append("scale.total_max không khớp các thành phần")
    pairs = doc["pairs"]
    if not isinstance(pairs, list) or [p.get("id") if isinstance(p, dict) else None for p in pairs] != list(PAIR_IDS):
        return errors + [f"pairs phải đúng các cặp {PAIR_IDS} theo thứ tự"]
    for pair in pairs:
        if set(pair) != {"id", "brief", "arms"} or set(pair["arms"]) != {"a", "b"}:
            errors.append(f"{pair['id']}: khoá của cặp sai")
            continue
        if pair["brief"] not in holdout_briefs:
            errors.append(f"{pair['id']}: đề {pair['brief']!r} không phải đề holdout của manifest")
        for arm, arm_doc in pair["arms"].items():
            errors.extend(_check_arm(pair["id"], arm, arm_doc, scale["widths"], scale["total_max"]))
    return errors


def summarize_results(doc: dict[str, Any]) -> dict[str, Any]:
    """Thống kê cặp từ dữ liệu; hoán vị dấu chính xác hai phía, kiểm định dấu hai phía."""
    from itertools import product
    from math import comb
    from statistics import mean

    a = [p["arms"]["a"]["ux_total"] for p in doc["pairs"]]
    b = [p["arms"]["b"]["ux_total"] for p in doc["pairs"]]
    diffs = [y - x for x, y in zip(a, b)]
    n = len(diffs)
    observed = abs(sum(diffs))
    extreme = sum(
        1 for signs in product((1, -1), repeat=n) if abs(sum(s * d for s, d in zip(signs, diffs))) >= observed
    )
    wins = sum(1 for d in diffs if d > 0)
    one_sided = sum(comb(n, k) for k in range(wins, n + 1)) / 2**n
    cost_a = round(sum(p["arms"]["a"]["cost_usd"] for p in doc["pairs"]), 2)
    cost_b = round(sum(p["arms"]["b"]["cost_usd"] for p in doc["pairs"]), 2)
    return {
        "diffs": diffs,
        "mean_a": mean(a),
        "mean_b": mean(b),
        "mean_diff": mean(diffs),
        "wins": wins,
        "n": n,
        "perm_p": extreme / 2**n,
        "sign_p": min(1.0, 2 * one_sided),
        "cost_a": cost_a,
        "cost_b": cost_b,
        "loo": [mean(diffs[:i] + diffs[i + 1 :]) for i in range(n)],
    }


def _holdout_briefs() -> set[str]:
    """Đề holdout của vòng 1; đề vòng 2 (khai ở round2.json) không có trong kết quả vòng 1."""
    manifest = json.loads((BENCH / "manifest.json").read_text(encoding="utf-8"))
    round2 = {t["id"] for t in json.loads((BENCH / "round2.json").read_text(encoding="utf-8"))["tasks"]}
    return {
        str(Path(t["brief"]).parent) for t in manifest["tasks"] if t["split"] == "holdout" and t["id"] not in round2
    }


class BenchResultsTest(unittest.TestCase):
    """T-5720: kết quả đo gắn với bộ đề holdout, thống kê tính lại được, báo cáo khớp dữ liệu."""

    def setUp(self) -> None:
        self.doc = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        self.report = REPORT_PATH.read_text(encoding="utf-8")
        self.stats = summarize_results(self.doc)

    def test_results_file_is_clean_and_uses_holdout_briefs_only(self) -> None:
        self.assertEqual(check_results(self.doc, _holdout_briefs()), [])
        self.assertEqual({p["brief"] for p in self.doc["pairs"]}, _holdout_briefs())

    def test_results_schema_rejects_mutations(self) -> None:
        holdout = _holdout_briefs()
        cases: list[Callable[[dict[str, Any]], None]] = [
            lambda d: d.pop("scale"),
            lambda d: d.update(decision="D-1"),
            lambda d: d["scale"].update(total_max=99),
            lambda d: d["pairs"].pop(),
            lambda d: d["pairs"][0].update(brief="tuning/saas-support-tickets"),
            lambda d: d["pairs"][0]["arms"].pop("b"),
            lambda d: d["pairs"][0]["arms"]["a"].update(ux_total=1),
            lambda d: d["pairs"][0]["arms"]["a"]["ux"]["390"].append(3),
            lambda d: d["pairs"][0]["arms"]["a"]["ux"]["390"].__setitem__(0, 6),
            lambda d: d["pairs"][0]["arms"]["a"]["ux"].pop("1280"),
            lambda d: d["pairs"][0]["arms"]["a"].update(tasks_pass={"390": "7/5"}),
            lambda d: d["pairs"][0]["arms"]["a"].update(cost_usd=-1.0),
            lambda d: d["pairs"][0]["arms"]["a"].update(probe_clean="yes"),
            lambda d: d["pairs"][0]["arms"]["a"].update(extra=1),
        ]
        for index, mutate in enumerate(cases):
            with self.subTest(case=index):
                copy_doc = copy.deepcopy(self.doc)
                mutate(copy_doc)
                self.assertNotEqual(check_results(copy_doc, holdout), [])

    def test_ux_totals_are_recomputed_not_trusted(self) -> None:
        for pair in self.doc["pairs"]:
            for arm in pair["arms"].values():
                self.assertEqual(arm["ux_total"], sum(sum(items) for items in arm["ux"].values()))

    def test_report_states_the_recomputed_summary(self) -> None:
        s = self.stats
        self.assertEqual(s["diffs"], [-7, 1, 13, 2, 3, 9])
        for needle in (
            f"{vn(s['mean_b'], 1)} (Design-First) so với {vn(s['mean_a'], 1)} (lát dọc)",
            f"**+{vn(s['mean_diff'], 1)} trên thang 50**",
            f"Design-First hơn ở {s['wins']} trong {s['n']} cặp",
            f"p = {vn(s['perm_p'], 2)}",
            f"p = {vn(s['sign_p'], 2)}",
            f"+{vn(min(s['loo']), 1)} đến +{vn(max(s['loo']), 1)}",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.report)
        self.assertGreater(min(s["loo"]), 0)
        self.assertGreater(s["perm_p"], 0.05)  # kết luận "chưa đủ bằng chứng" chỉ đúng khi p lớn

    def test_report_table_matches_every_pair(self) -> None:
        for pair in self.doc["pairs"]:
            a, b = pair["arms"]["a"], pair["arms"]["b"]
            diff = b["ux_total"] - a["ux_total"]
            sign = f"+{diff}" if diff > 0 else f"−{-diff}"
            row = f"| `{pair['id']}` |"
            line = next((ln for ln in self.report.splitlines() if ln.startswith(row)), "")
            with self.subTest(pair=pair["id"]):
                self.assertNotEqual(line, "", "thiếu hàng của cặp trong báo cáo")
                cells = [c.strip() for c in line.strip("|").split("|")]
                self.assertEqual(cells[2:5], [str(a["ux_total"]), str(b["ux_total"]), sign])
                self.assertEqual(cells[5:7], [vn(a["cost_usd"], 2), vn(b["cost_usd"], 2)])

    def test_spend_rows_add_up_and_stay_under_the_cap(self) -> None:
        s = self.stats
        self.assertIn(f"6 lát dọc {vn(s['cost_a'], 2)}; 6 Design-First {vn(s['cost_b'], 2)}", self.report)
        section = self.report.split("## 4. Chi tiêu", 1)[1].split("## 5.", 1)[0]
        amounts: dict[str, float] = {}
        for line in section.splitlines():
            cells = [c.strip().strip("*") for c in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(cells) == 2 and re.fullmatch(r"\d+,\d\d", cells[1]):
                amounts[cells[0]] = float(cells[1].replace(",", "."))
        total = amounts.pop("Tổng")
        self.assertAlmostEqual(sum(amounts.values()), total, places=2)
        self.assertEqual(
            round(s["cost_a"] + s["cost_b"], 2), next(v for k, v in amounts.items() if k.startswith("12 bản"))
        )
        self.assertLess(total, SPEND_CAP_USD)

    def test_report_names_its_limits(self) -> None:
        for needle in (
            "Chưa có bằng chứng đủ",
            "không đo được lợi ích chính của Design-First",
            "Không phải đường chạy của khung",
            "Mù không hoàn hảo",
            "T-5721 (thử trên ≥ 2 sản phẩm thật):",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.report)


# ------------------------------------------------------------------ sản phẩm thật (T-5721, D-875)

REAL_PATH = ROOT / "docs" / "ops" / "design-first-bench-real.json"
REAL_IDS = ("xboss", "dhcb")
REAL_KEYS = {"schema", "recorded", "decision", "arms", "scale", "products", "spend_usd"}
REAL_ARM_KEYS = ARM_KEYS - {"probe_clean", "lint_findings"} | {
    "consistency",
    "files_changed",
    "lines_added",
    "lines_deleted",
    "new_api",
}


def _check_real_arm(where: str, doc: Any, widths: list[int], total_max: int) -> list[str]:
    if not isinstance(doc, dict) or set(doc) != REAL_ARM_KEYS:
        return [f"{where}: khoá của nhánh sai"]
    errors: list[str] = []
    ux = doc["ux"]
    if not isinstance(ux, dict) or set(ux) != {str(w) for w in widths}:
        return [f"{where}: ux phải có đúng các bề rộng {widths}"]
    for width, items in ux.items():
        if not (isinstance(items, list) and len(items) == 5 and all(type(i) is int and 1 <= i <= 5 for i in items)):
            errors.append(f"{where}: ux[{width}] phải là 5 số nguyên 1–5")
    if not errors and not 0 < doc["ux_total"] <= total_max:
        errors.append(f"{where}: ux_total ngoài thang")
    if not errors and doc["ux_total"] != sum(sum(items) for items in ux.values()):
        errors.append(f"{where}: ux_total không bằng tổng các mục")
    consistency = doc["consistency"]
    if not (
        isinstance(consistency, dict)
        and set(consistency) == set(ux)
        and all(type(v) is int and 1 <= v <= 5 for v in consistency.values())
    ):
        errors.append(f"{where}: consistency phải là điểm 1–5 cho mỗi bề rộng")
    if not (
        isinstance(doc["tasks_pass"], dict) and all(TASKS_PASS_RE.match(str(v)) for v in doc["tasks_pass"].values())
    ):
        errors.append(f"{where}: tasks_pass phải có dạng n/5 cho mỗi bề rộng")
    if not (isinstance(doc["cost_usd"], float) and doc["cost_usd"] > 0):
        errors.append(f"{where}: cost_usd phải là số dương")
    return errors + _check_real_footprint(where, doc)


def _check_real_footprint(where: str, doc: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    counts = (doc["files_changed"], doc["lines_added"], doc["lines_deleted"])
    if not all(type(n) is int and n >= 0 for n in counts) or doc["files_changed"] == 0:
        errors.append(f"{where}: số tệp/dòng phải là số nguyên không âm")
    if type(doc["new_api"]) is not bool:
        errors.append(f"{where}: new_api phải là bool")
    return errors


def check_real_results(doc: Any) -> list[str]:
    """Lược đồ đóng của tệp thử trên sản phẩm thật; rỗng là đạt."""
    if not isinstance(doc, dict) or set(doc) != REAL_KEYS:
        return ["khoá của tệp sản phẩm thật sai"]
    errors: list[str] = []
    if doc["schema"] != 1 or doc["decision"] != "D-875":
        errors.append("schema phải là 1 và decision là D-875")
    scale = doc["scale"]
    if not (isinstance(scale, dict) and set(scale) == {"ux_items", "item_max", "widths", "total_max"}):
        return errors + ["scale sai khoá"]
    products = doc["products"]
    if not isinstance(products, list) or [p.get("id") if isinstance(p, dict) else None for p in products] != list(
        REAL_IDS
    ):
        return errors + [f"products phải đúng {REAL_IDS} theo thứ tự"]
    for product in products:
        if set(product) != {"id", "feature", "arms"} or set(product["arms"]) != {"a", "b"} or not product["feature"]:
            errors.append(f"{product['id']}: khoá của sản phẩm sai")
            continue
        for arm, arm_doc in product["arms"].items():
            errors.extend(_check_real_arm(f"{product['id']}/{arm}", arm_doc, scale["widths"], scale["total_max"]))
    return errors


class RealProductsTest(unittest.TestCase):
    """T-5721: dữ liệu thử trên hai sản phẩm thật khớp báo cáo và đúng lược đồ."""

    def setUp(self) -> None:
        self.doc = json.loads(REAL_PATH.read_text(encoding="utf-8"))
        self.report = REPORT_PATH.read_text(encoding="utf-8")
        self.section = self.report.split("## 8. Thử trên hai sản phẩm thật", 1)[1].split("## 9.", 1)[0]

    def test_file_is_clean(self) -> None:
        self.assertEqual(check_real_results(self.doc), [])

    def test_schema_rejects_mutations(self) -> None:
        cases: list[Callable[[dict[str, Any]], None]] = [
            lambda d: d.pop("spend_usd"),
            lambda d: d.update(decision="D-1"),
            lambda d: d["products"].pop(),
            lambda d: d["products"][0].update(feature=""),
            lambda d: d["products"][0]["arms"].pop("b"),
            lambda d: d["products"][0]["arms"]["a"].update(ux_total=1),
            lambda d: d["products"][0]["arms"]["a"]["ux"]["390"].append(3),
            lambda d: d["products"][0]["arms"]["a"].update(consistency={"390": 9, "1280": 4}),
            lambda d: d["products"][0]["arms"]["a"].update(tasks_pass={"390": "9/5"}),
            lambda d: d["products"][0]["arms"]["a"].update(cost_usd=0.0),
            lambda d: d["products"][0]["arms"]["a"].update(files_changed=0),
            lambda d: d["products"][0]["arms"]["a"].update(new_api="no"),
            lambda d: d["products"][0]["arms"]["a"].update(extra=1),
        ]
        for index, mutate in enumerate(cases):
            with self.subTest(case=index):
                copy_doc = copy.deepcopy(self.doc)
                mutate(copy_doc)
                self.assertNotEqual(check_real_results(copy_doc), [])

    def test_report_table_matches_every_product(self) -> None:
        for product in self.doc["products"]:
            a, b = product["arms"]["a"], product["arms"]["b"]
            diff = b["ux_total"] - a["ux_total"]
            line = next((ln for ln in self.section.splitlines() if ln.startswith(f"| `{product['id']}` |")), "")
            with self.subTest(product=product["id"]):
                self.assertNotEqual(line, "", "thiếu hàng của sản phẩm trong báo cáo")
                cells = [c.strip() for c in line.strip("|").split("|")]
                self.assertEqual(
                    cells[2:5], [str(a["ux_total"]), str(b["ux_total"]), f"+{diff}" if diff > 0 else f"−{-diff}"]
                )
                self.assertEqual(cells[5], f"{a['consistency']['390']} / {b['consistency']['390']}")
                self.assertEqual(cells[6:8], [vn(a["cost_usd"], 2), vn(b["cost_usd"], 2)])

    def test_spend_adds_up_and_stays_under_the_cap(self) -> None:
        spend = self.doc["spend_usd"]
        builds = round(sum(arm["cost_usd"] for p in self.doc["products"] for arm in p["arms"].values()), 2)
        self.assertEqual(builds, spend["builds"])
        self.assertAlmostEqual(spend["builds"] + spend["graders"] + spend["lookup"], spend["total"], places=2)
        synthetic = summarize_results(json.loads(RESULTS_PATH.read_text(encoding="utf-8")))
        self.assertLess(spend["total"] + 20.22, SPEND_CAP_USD)  # 20,22 = tổng chi của phép đo tổng hợp (mục 4)
        for needle in (vn(spend["builds"], 2), vn(spend["graders"], 2), vn(spend["total"], 2), "32,46"):
            self.assertIn(needle, self.section)
        self.assertGreater(synthetic["n"], 0)

    def test_section_states_the_decision_and_limits(self) -> None:
        for needle in (
            "giữ `design_first` là tuỳ chọn, không đổi mặc định",
            "Kho gốc không bị sửa",
            "mỗi sản phẩm một cặp",
            "Không kiểm được",
            "Giới hạn của chính phép thử",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.section)


# ------------------------------------------------------------------ tiêu chí chốt trước của vòng 2 (T-5733, D-876)

PREREG_PATH = ROOT / "docs" / "ops" / "DESIGN-FIRST-PREREG.md"
PLAN_PATH = ROOT / "docs" / "autopilot" / "PLAN-design-first-product-factory.md"
DECISIONS_PATH = ROOT / "docs" / "autopilot" / "DECISIONS.md"
# Ngưỡng chốt trước: mã tiêu chí -> chuỗi số phải có trong ô điều kiện của bảng.
PREREG_THRESHOLDS = {
    "E1": ("+2", "2/3"),
    "E2": ("1,25",),
    "E3": ("0,75",),
    "E4": ("1,15",),
    "E5": ("5/5",),
    "E6": ("+1", "2/3", "thang 25"),
}


class PreregTest(unittest.TestCase):
    """T-5733: tiêu chí khai "hiệu quả" được chốt trước vòng 2, đủ cụ thể để không chỉnh theo kết quả."""

    def setUp(self) -> None:
        self.text = PREREG_PATH.read_text(encoding="utf-8")
        self.flat = " ".join(self.text.split())
        self.rows = {
            cells[0].split()[0]: cells
            for cells in (
                [c.strip() for c in line.strip().strip("|").split("|")]
                for line in self.text.splitlines()
                if line.startswith("| E")
            )
        }

    def test_table_has_exactly_the_five_criteria_with_numeric_thresholds(self) -> None:
        self.assertEqual(sorted(self.rows), sorted(PREREG_THRESHOLDS))
        for code, needles in PREREG_THRESHOLDS.items():
            with self.subTest(code=code):
                self.assertEqual(len(self.rows[code]), 2, "mỗi tiêu chí có đúng hai ô: tên và điều kiện")
                for needle in needles:
                    self.assertIn(needle, self.rows[code][1])

    def test_claim_rule_and_rollback_rule_are_explicit(self) -> None:
        for needle in (
            "E1 **và** E6 **và** (E2 **hoặc** E3) **và** E4 **và** E5",
            "không hạ ngưỡng, không bỏ cặp, không đổi cách chấm sau khi thấy số",
            "**3 điểm**",
            "> **1,5**",
            "E5 hỏng ở ít nhất một cặp",
            "chủ quyết",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.flat)

    def test_it_is_frozen_before_any_round_2_run_and_names_what_it_cannot_measure(self) -> None:
        for needle in (
            "Chốt ngày **2026-12-17, trước khi chạy bất kỳ lượt đo nào của vòng 2**",
            "không sửa tệp này",
            "Cổng người duyệt thiết kế",
            "mẫu nhỏ",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.flat)

    def test_budget_matches_the_decision_log_and_stays_under_the_ceiling(self) -> None:
        self.assertIn("**85 USD** (D-877)", self.flat)
        decisions = DECISIONS_PATH.read_text(encoding="utf-8")
        d877 = decisions.split("### D-877", 1)[1].split("\n### ", 1)[0]
        self.assertIn("85 USD", d877)
        self.assertLess(85, SPEND_CAP_USD)

    def test_plan_has_the_slice_with_gates_and_the_release_waits_for_the_report(self) -> None:
        plan = PLAN_PATH.read_text(encoding="utf-8")
        for task in ("T-5733", "T-5734", "T-5735", "T-5736", "T-5737", "T-5738", "T-5739"):
            line = next((ln for ln in plan.splitlines() if f"`{task}`" in ln), "")
            with self.subTest(task=task):
                self.assertTrue(line.startswith("- ["), "thiếu task trong PLAN")
                self.assertIn("— Gate: `", line)
        t5727 = next(ln for ln in plan.splitlines() if "`T-5727`" in ln)
        self.assertIn("sau: T-5726, T-5739", t5727)
        self.assertIn("DESIGN-FIRST-PREREG.md", plan)

    def test_links_to_round_1_and_the_decisions_resolve(self) -> None:
        self.assertTrue((ROOT / "docs" / "ops" / "DESIGN-FIRST-BENCH.md").exists())
        for decision in ("D-876", "D-877"):
            with self.subTest(decision=decision):
                self.assertIn(f"### {decision}", DECISIONS_PATH.read_text(encoding="utf-8"))
                self.assertIn(decision, self.text)


# ------------------------------------------------------------------ đề vòng 2 và yêu cầu đổi giữa chừng (T-5737, D-876)

ROUND2_PATH = BENCH / "round2.json"
ROUND2_RETURNS = "holdout/saas-warehouse-returns"
ROUND2_ATTENDANCE = "holdout/edu-class-attendance"
OVERDUE_DAYS = 3
ATTENTION_ABSENCES = 2
ATTENTION_WEEKS = 4


def check_round2(round2: Any, manifest: dict[str, Any], read: Reader) -> list[str]:
    """Mỗi đề vòng 2 có trong manifest ở tập holdout, có yêu cầu đổi nằm cạnh đề và băm khớp."""
    errors: list[str] = []
    if not isinstance(round2, dict) or not isinstance(round2.get("tasks"), list) or not round2["tasks"]:
        return ["round2.json phải có danh sách tasks không rỗng"]
    by_id = {t["id"]: t for t in manifest["tasks"]}
    for entry in round2["tasks"]:
        tid = entry.get("id")
        task = by_id.get(tid)
        if task is None:
            errors.append(f"{tid}: không có trong manifest")
            continue
        if task["split"] != "holdout":
            errors.append(f"{tid}: đề vòng 2 phải ở tập holdout")
        path = str(entry.get("change_request", ""))
        if str(Path(path).parent) != str(Path(task["brief"]).parent):
            errors.append(f"{tid}: yêu cầu đổi phải nằm cạnh đề")
        data = read(path)
        if data is None:
            errors.append(f"{tid}: thiếu tệp {path}")
        elif sha256_bytes(data) != entry.get("sha256", {}).get("change_request"):
            errors.append(f"{tid}: sha256 lệch ở {path}")
        else:
            text = data.decode("utf-8")
            if len(re.findall(r"^\d+\. ", text, re.M)) != 3:
                errors.append(f"{tid}: yêu cầu đổi phải có đúng 3 ý đánh số (cùng cỡ giữa hai đề)")
            errors.extend(check_secrets_in_brief(text))
    return errors


def warehouse_answers(data: dict[str, Any]) -> dict[str, int]:
    """Đáp án tác vụ 1 của đề kho, tính độc lập từ dữ liệu mẫu."""
    ref = date.fromisoformat(data["reference_time"])
    waiting = [r for r in data["returns"] if r["status"] == "chờ kiểm"]
    overdue = [r for r in waiting if (ref - date.fromisoformat(r["received_on"])).days > OVERDUE_DAYS]
    return {"returns": len(data["returns"]), "waiting": len(waiting), "overdue": len(overdue)}


def attendance_answers(data: dict[str, Any]) -> dict[str, int]:
    """Đáp án tác vụ 1 của đề điểm danh: số học sinh vắng từ 2 buổi trong 4 tuần gần nhất."""
    since = date.fromisoformat(data["reference_time"]) - timedelta(weeks=ATTENTION_WEEKS)
    absences: dict[str, int] = {}
    for session in data["sessions"]:
        if date.fromisoformat(session["date"]) >= since:
            for rec in session["records"]:
                if rec["mark"] == "vắng":
                    absences[rec["student"]] = absences.get(rec["student"], 0) + 1
    attention = sum(1 for n in absences.values() if n >= ATTENTION_ABSENCES)
    return {"students": len(data["students"]), "sessions": len(data["sessions"]), "attention": attention}


class Round2FixturesTest(unittest.TestCase):
    def setUp(self) -> None:
        self.manifest = load_manifest()
        self.round2 = json.loads(ROUND2_PATH.read_text(encoding="utf-8"))
        self.read = file_reader()

    def data(self, folder: str) -> dict[str, Any]:
        loaded: dict[str, Any] = json.loads((BENCH / folder / "sample-data.json").read_text(encoding="utf-8"))
        return loaded

    def brief(self, folder: str) -> str:
        return (BENCH / folder / "brief.md").read_text(encoding="utf-8")

    def test_whole_bench_and_round2_pass_every_check(self) -> None:
        self.assertEqual(check_all(), [])
        self.assertEqual(check_round2(self.round2, self.manifest, self.read), [])

    def test_round2_tasks_are_two_kinds_in_the_holdout_and_new_to_round_1(self) -> None:
        ids = {t["id"] for t in self.round2["tasks"]}
        self.assertEqual(ids, {"saas-holdout-warehouse-returns", "edu-holdout-class-attendance"})
        kinds = {t["kind"] for t in self.manifest["tasks"] if t["id"] in ids}
        self.assertEqual(kinds, {"saas-dashboard", "education"})
        round1 = json.loads((ROOT / "docs/ops/design-first-bench-results.json").read_text(encoding="utf-8"))
        used = {p["brief"] for p in round1["pairs"]}
        self.assertTrue(used.isdisjoint({ROUND2_RETURNS, ROUND2_ATTENDANCE}))

    def test_brief_counts_match_the_data_so_graders_are_not_misled(self) -> None:
        returns = warehouse_answers(self.data(ROUND2_RETURNS))
        self.assertIn(f"({returns['returns']} đơn)", self.brief(ROUND2_RETURNS))
        attendance = attendance_answers(self.data(ROUND2_ATTENDANCE))
        brief = self.brief(ROUND2_ATTENDANCE)
        self.assertIn(f"{attendance['students']} học sinh", brief)
        self.assertIn(f"{attendance['sessions']} buổi đã điểm danh", brief)
        self.assertIn(f"từ {ATTENTION_ABSENCES} buổi trở lên trong {ATTENTION_WEEKS} tuần", brief)
        self.assertIn(f"quá {OVERDUE_DAYS} ngày", self.brief(ROUND2_RETURNS))

    def test_answers_are_not_degenerate(self) -> None:
        returns = warehouse_answers(self.data(ROUND2_RETURNS))
        self.assertTrue(0 < returns["overdue"] < returns["waiting"] < returns["returns"])
        attendance = attendance_answers(self.data(ROUND2_ATTENDANCE))
        self.assertTrue(0 < attendance["attention"] < attendance["students"])

    def test_data_is_synthetic_and_deterministic_shapes_hold(self) -> None:
        for folder in (ROUND2_RETURNS, ROUND2_ATTENDANCE):
            text = (BENCH / folder / "sample-data.json").read_text(encoding="utf-8")
            with self.subTest(folder=folder):
                self.assertEqual(check_sample_data(text), [])
        returns = self.data(ROUND2_RETURNS)["returns"]
        self.assertEqual(len({r["id"] for r in returns}), len(returns))
        for entry in returns:
            self.assertEqual(entry["history"][-1]["status"], entry["status"])
        attendance = self.data(ROUND2_ATTENDANCE)
        roster = {s["id"] for s in attendance["students"]}
        for session in attendance["sessions"]:
            self.assertEqual({r["student"] for r in session["records"]}, roster)

    def test_change_request_is_new_scope_and_not_in_the_original_brief(self) -> None:
        returns_cr = (BENCH / ROUND2_RETURNS / "change-request.md").read_text(encoding="utf-8")
        self.assertIn("kệ", returns_cr)
        self.assertNotIn("kệ", self.brief(ROUND2_RETURNS))
        attendance_cr = (BENCH / ROUND2_ATTENDANCE / "change-request.md").read_text(encoding="utf-8")
        self.assertIn("vắng có phép", attendance_cr)
        self.assertNotIn("vắng có phép", self.brief(ROUND2_ATTENDANCE))
        for text in (returns_cr, attendance_cr):
            self.assertNotIn("hạn chót", text)
            self.assertIsNone(re.search(r"bố cục|layout|màu|biểu đồ", text.casefold()))

    def test_checker_catches_mutations(self) -> None:
        def mutated(change: Callable[[dict[str, Any]], object]) -> list[str]:
            doc = json.loads(json.dumps(self.round2))
            change(doc)
            return check_round2(doc, self.manifest, self.read)

        cases = {
            "id lạ": lambda d: d["tasks"][0].update(id="khong-co"),
            "sai thư mục": lambda d: d["tasks"][0].update(change_request="holdout/x/change-request.md"),
            "băm lệch": lambda d: d["tasks"][0]["sha256"].update(change_request="0" * 64),
            "tệp mất": lambda d: d["tasks"][0].update(change_request=ROUND2_RETURNS + "/khong-co.md"),
        }
        for name, change in cases.items():
            with self.subTest(case=name):
                self.assertNotEqual(mutated(change), [])
        self.assertNotEqual(check_round2({}, self.manifest, self.read), [])
        in_tuning = json.loads(json.dumps(self.manifest))
        in_tuning["tasks"][-1]["split"] = "tuning"
        self.assertTrue(any("holdout" in e for e in check_round2(self.round2, in_tuning, self.read)))

    def test_holdout_is_still_not_referenced_in_tuning_docs(self) -> None:
        self.assertEqual(check_holdout_unreferenced(ROOT), [])


# ------------------------------------------------------------------ chấm thị giác và chuyển động (D-878)

CAPTURE_PATH = ROOT / "docs" / "ops" / "design-first-bench" / "capture.py"
VISUAL_ITEMS = ("a Thứ bậc và đọc nhanh", "b Nhất quán", "c Trạng thái", "d Chuyển động", "e Lỗi hiển thị")


def load_capture() -> Any:
    spec = importlib.util.spec_from_file_location("xt_bench_capture", CAPTURE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CaptureToolTest(unittest.TestCase):
    """Phần thuần của bộ chụp; phần chạy trình duyệt được thử tay và ghi ở PR (cần Chromium)."""

    def setUp(self) -> None:
        self.cap = load_capture()

    def test_import_needs_no_browser_and_no_user_path(self) -> None:
        text = CAPTURE_PATH.read_text(encoding="utf-8")
        self.assertNotRegex(text, r"/home/|/Users/|C:\\")
        self.assertNotIn("import playwright", text.split("def capture", 1)[0])
        self.assertNotIn("from playwright", text.split("def capture", 1)[0])

    def test_parse_state_accepts_a_name_and_a_path_and_rejects_the_rest(self) -> None:
        self.assertEqual(self.cap.parse_state("empty=/?scenario=empty"), ("empty", "/?scenario=empty"))
        self.assertEqual(self.cap.parse_state("danh-sach-2=/a"), ("danh-sach-2", "/a"))
        for bad in ("empty", "=/x", "Empty=/x", "a_b=/x", "a=relative", "a b=/x", "-a=/x"):
            with self.subTest(arg=bad), self.assertRaises(ValueError):
                self.cap.parse_state(bad)

    def test_burst_summary_counts_distinct_frames(self) -> None:
        self.assertEqual(self.cap.burst_summary(["a", "a", "a"]), {"frames": 3, "distinct": 1, "moving": False})
        self.assertEqual(self.cap.burst_summary(["a", "b", "b", "c"]), {"frames": 4, "distinct": 3, "moving": True})
        self.assertEqual(self.cap.burst_summary([]), {"frames": 0, "distinct": 0, "moving": False})

    def test_motion_verdict_has_three_outcomes(self) -> None:
        still = {"moving": False}
        moving = {"moving": True}
        self.assertEqual(self.cap.motion_verdict(still, moving), "không có chuyển động để xem")
        self.assertEqual(self.cap.motion_verdict(moving, still), "tôn trọng giảm chuyển động")
        self.assertEqual(self.cap.motion_verdict(moving, moving), "vẫn chuyển động khi đã yêu cầu giảm")

    def test_plan_is_ordered_defaults_to_the_root_page_and_adds_click_bursts(self) -> None:
        steps = self.cap.plan([], [], (390, 1280))
        self.assertEqual(
            [(s["kind"], s["width"], s["state"]) for s in steps],
            [
                ("page", 390, "default"),
                ("load-burst", 390, "default"),
                ("page", 1280, "default"),
                ("load-burst", 1280, "default"),
            ],
        )
        states = [("data", "/"), ("empty", "/?scenario=empty")]
        full = self.cap.plan(states, ["#go"], (390,))
        self.assertEqual([s["kind"] for s in full], ["page", "load-burst", "page", "load-burst", "click-burst"])
        self.assertEqual(full[-1]["click"], "#go")
        self.assertEqual(full[-1]["state"], "data")
        self.assertEqual(self.cap.plan(states, ["#go"], (390,)), full)

    def test_main_rejects_bad_arguments_without_a_browser(self) -> None:
        self.assertEqual(self.cap.main(["capture.py"]), 2)
        self.assertEqual(self.cap.main(["capture.py", "http://x", "out", "--bogus", "1"]), 2)
        self.assertEqual(self.cap.main(["capture.py", "http://x", "out", "--width", "abc"]), 2)
        with self.assertRaises(ValueError):
            self.cap.main(["capture.py", "http://x", "out", "--state", "bad"])

    def test_sha256_file_matches_hashlib(self) -> None:
        with tempfile.TemporaryDirectory(prefix="xt-cap-") as tmp:
            target = Path(tmp) / "f.bin"
            target.write_bytes(b"abc")
            self.assertEqual(self.cap.sha256_file(target), hashlib.sha256(b"abc").hexdigest())


class VisualCriteriaTest(unittest.TestCase):
    """D-878: tiêu chí thị giác nằm trong tiêu chí chốt trước và bắt người chấm xem ảnh."""

    def setUp(self) -> None:
        self.flat = " ".join(PREREG_PATH.read_text(encoding="utf-8").split())

    def test_five_visual_items_scale_and_threshold_are_fixed_in_advance(self) -> None:
        for item in VISUAL_ITEMS:
            with self.subTest(item=item):
                self.assertIn(f"| {item} |", self.flat)
        for needle in ("tối đa 25", "bổ sung 2026-12-17, D-878, trước lượt đo đầu tiên của vòng 2", "**+1**"):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.flat)

    def test_grader_must_open_images_and_does_not_know_the_arm(self) -> None:
        for needle in (
            "phải mở và xem ảnh, khung hình",
            "không chỉ đọc tóm tắt",
            "không biết nhánh",
            "độc lập với người chấm E1",
            "prefers-reduced-motion: reduce",
        ):
            with self.subTest(needle=needle):
                self.assertIn(needle, self.flat)

    def test_limits_of_frame_capture_are_stated(self) -> None:
        self.assertIn("xấp xỉ của chuyển động thật", self.flat)
        self.assertIn("không khai chất lượng chuyển động hơn điều ảnh cho thấy", self.flat)

    def test_the_tool_named_in_the_prereg_exists(self) -> None:
        self.assertIn("docs/ops/design-first-bench/capture.py", self.flat)
        self.assertTrue(CAPTURE_PATH.is_file())


ROUND2_TOOL_PATH = ROOT / "docs" / "ops" / "design-first-bench" / "round2.py"


def load_round2() -> Any:
    spec = importlib.util.spec_from_file_location("xt_bench_round2", ROUND2_TOOL_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Round2HarnessTest(unittest.TestCase):
    """Công cụ chuẩn bị và đo dấu chân của vòng 2 (E3, E4)."""

    def setUp(self) -> None:
        self.r2 = load_round2()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)

    def _write(self, base: Path, rel: str, text: str) -> None:
        target = base / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def test_prepare_makes_two_arms_and_only_b_gets_the_framework_reference(self) -> None:
        info = self.r2.prepare(self.tmp, "wh-1", "holdout/saas-warehouse-returns")
        a, b = Path(info["dirs"]["a"]), Path(info["dirs"]["b"])
        for arm in (a, b):
            self.assertTrue((arm / "brief.md").is_file())
            self.assertTrue((arm / "sample-data.json").is_file())
        self.assertFalse((a / "reference").exists())
        names = sorted(p.name for p in (b / "reference").iterdir())
        self.assertEqual(names, ["README.md", "design-first-prototype-workflow.md", "mock-edge.js"])
        self.assertFalse((b / "reference" / "mock-edge.js").stat().st_mode & 0o222)
        self.assertFalse((a / "change-request.md").exists())

    def test_prepare_refuses_a_task_without_inputs_and_an_existing_pair(self) -> None:
        with self.assertRaises(FileNotFoundError):
            self.r2.prepare(self.tmp, "x", "holdout/khong-co")
        self.r2.prepare(self.tmp, "ok", "holdout/edu-class-attendance")
        with self.assertRaises(FileExistsError):
            self.r2.prepare(self.tmp, "ok", "holdout/edu-class-attendance")

    def test_measure_counts_product_code_and_skips_docs_tests_and_prototype(self) -> None:
        build = self.tmp / "build"
        self._write(build, "server.js", "a\nb\nc\n")
        self._write(build, "public/app.js", "1\n2\n")
        self._write(build, "prototype/mock-api.js", "x\ny\nz\nw\n")
        self._write(build, "tests/t.js", "t\n")
        self._write(build, "README.md", "doc\n")
        self._write(build, "reference/mock-edge.js", "ref\n")
        self._write(build, "brief.md", "đề\n")
        result = self.r2.measure(build, None)
        self.assertEqual(result["product_lines"], 5)
        self.assertEqual(result["files"], 2)
        self.assertEqual(result["mock_on_real_path"], [])

    def test_a_mock_served_from_public_or_required_by_the_server_is_unisolated(self) -> None:
        build = self.tmp / "build"
        self._write(build, "server.js", "const m = require('./lib/mock-data.js');\n")
        self._write(build, "lib/mock-data.js", "module.exports = {};\n")
        self._write(build, "public/prototype.js", "x\n")
        self._write(build, "prototype/mock-api.js", "isolated\n")
        self.assertEqual(self.r2.measure(build, None)["mock_on_real_path"], ["lib/mock-data.js", "public/prototype.js"])

    def test_the_detector_also_catches_camel_case_names_handlers_and_folders_the_server_names(self) -> None:
        """Bản rà T-5726: `public/mockApi.js`, `public/mocks/handlers.js`, `public/handlers.js` và cả thư mục lọt."""
        build = self.tmp / "build"
        self._write(build, "server.js", "app.use(serve('./sandbox/'));\n")
        self._write(build, "public/mockApi.js", "x\n")
        self._write(build, "public/mocks/handlers.js", "x\n")
        self._write(build, "public/handlers.js", "x\n")
        self._write(build, "public/app.js", "real\n")
        self.assertEqual(
            self.r2.measure(build, None)["mock_on_real_path"],
            ["public/handlers.js", "public/mockApi.js", "public/mocks/handlers.js"],
        )
        other = self.tmp / "other"
        self._write(other, "server.js", "require('./_prototype/boot.js');\n")
        self._write(other, "_prototype/boot.js", "x\n")
        self._write(other, "prototype/handlers.js", "isolated, không ai nhắc\n")
        self.assertEqual(self.r2.measure(other, None)["mock_on_real_path"], ["_prototype/boot.js"])

    def test_the_detector_catches_a_mock_required_without_extension_or_by_folder_only(self) -> None:
        """Bản rà delta: `require('./lib/mock')`, thư mục `mocks` có index, và tệp chỉ lộ qua tên thư mục."""
        by_stem = self.tmp / "stem"
        self._write(by_stem, "server.js", "const m = require('./lib/mock');\n")
        self._write(by_stem, "lib/mock.js", "x\n")
        self.assertEqual(self.r2.measure(by_stem, None)["mock_on_real_path"], ["lib/mock.js"])
        by_index = self.tmp / "index"
        self._write(by_index, "server.js", "const m = require('./lib/mocks');\n")
        self._write(by_index, "lib/mocks/index.js", "x\n")
        self.assertEqual(self.r2.measure(by_index, None)["mock_on_real_path"], ["lib/mocks/index.js"])
        by_folder = self.tmp / "folder"
        self._write(by_folder, "server.js", "app.use(serve('./_prototype/'));\n")
        self._write(by_folder, "_prototype/boot.js", "x\n")
        self.assertEqual(self.r2.measure(by_folder, None)["mock_on_real_path"], ["_prototype/boot.js"])
        isolated = self.tmp / "isolated"
        self._write(isolated, "server.js", "const real = require('./lib/routes');\n")
        self._write(isolated, "prototype/boot.js", "x\n")
        self.assertEqual(self.r2.measure(isolated, None)["mock_on_real_path"], [])

    def test_the_detector_follows_indirect_loads_and_static_folders(self) -> None:
        """AUD-TEST-1050: giả lập nạp qua mô-đun trung gian, hoặc nằm trong thư mục được phục vụ tĩnh."""
        indirect = self.tmp / "indirect"
        self._write(indirect, "server.js", "const r = require('./lib/routes');\n")
        self._write(indirect, "lib/routes.js", "const m = require('../prototype/mock-api');\nrequire('./routes');\n")
        self._write(indirect, "prototype/mock-api.js", "x\n")
        self.assertEqual(self.r2.measure(indirect, None)["mock_on_real_path"], ["prototype/mock-api.js"])
        served = self.tmp / "served"
        self._write(served, "server.js", "app.use(express.static(path.join(__dirname, 'src')));\n")
        self._write(served, "src/mockApi.js", "x\n")
        self._write(served, "src/app.js", "real\n")
        self.assertEqual(self.r2.measure(served, None)["mock_on_real_path"], ["src/mockApi.js"])

    def test_the_detector_ignores_names_outside_path_strings(self) -> None:
        """AUD-TEST-1051: `Object.prototype` và chữ trong chú thích không phải đường dẫn nạp."""
        build = self.tmp / "build"
        self._write(
            build,
            "server.js",
            "// thư mục 'prototype' và mock-api.js chỉ để xem thử\n"
            "/* require('./prototype/boot') */\n"
            "if (Object.prototype.hasOwnProperty.call(a, 'k')) log('bỏ mock (prototype)');\n",
        )
        self._write(build, "prototype/boot.js", "x\n")
        self._write(build, "prototype/mock-api.js", "x\n")
        self.assertEqual(self.r2.measure(build, None)["mock_on_real_path"], [])

    def test_change_cost_counts_added_and_removed_lines_against_the_snapshot(self) -> None:
        build = self.tmp / "build"
        self._write(build, "server.js", "a\nb\nc\n")
        self._write(build, "public/app.js", "1\n2\n")
        snap = self.tmp / "snap"
        self.assertEqual(self.r2.snapshot(build, snap), 2)
        self._write(build, "server.js", "a\nB\nc\nd\ne\n")
        self._write(build, "public/new.js", "n1\nn2\n")
        (build / "public" / "app.js").unlink()
        change = self.r2.measure(build, snap)["change"]
        self.assertEqual(change, {"added": 5, "removed": 3})

    def test_cli_rejects_unknown_commands_and_prints_usage(self) -> None:
        self.assertEqual(self.r2.main(["round2.py"]), 2)
        self.assertEqual(self.r2.main(["round2.py", "measure"]), 2)

    def test_blind_copies_leave_out_the_reference_folder(self) -> None:
        blind = self.r2.load_blind()
        self.assertEqual(
            blind.ignore("x", ["reference", "docs", "evidence", "DESIGN-BRIEF.md", "server.js", "brief.md"]),
            {"reference", "docs", "evidence", "DESIGN-BRIEF.md"},
        )

    def test_blind_root_keeps_only_allowlisted_entries_and_nested_code_uses_exclude(self) -> None:
        blind = self.r2.load_blind()
        root = self.tmp / "arm"
        root.mkdir()
        names = [
            "server.js",
            "public",
            "lib",
            "src",
            "brief.md",
            "check_api.js",
            "e2e",
            "ui_slice1.py",
            "DESIGN-BRIEF.md",
        ]
        dropped = blind.ignore_for(root)(str(root), names)
        self.assertEqual(dropped, {"check_api.js", "e2e", "ui_slice1.py", "DESIGN-BRIEF.md"})
        self.assertEqual(blind.ignore_for(root)(str(root / "public"), ["app.js", "tests"]), {"tests"})

    def test_product_lines_count_only_the_allowlisted_code_not_root_check_scripts(self) -> None:
        build = self.tmp / "build"
        self._write(build, "server.js", "a\nb\n")
        self._write(build, "check_api.js", "1\n2\n3\n4\n5\n6\n")
        self._write(build, "make_testdata.js", "x\ny\n")
        self._write(build, "lib/routes.js", "r1\nr2\nr3\n")
        self._write(build, "package.json", "{}\n")
        result = self.r2.measure(build, None)
        self.assertEqual((result["files"], result["product_lines"]), (2, 5))

    def test_round2_prompts_give_b_prime_only_a_pointer_to_the_framework_path(self) -> None:
        text = (ROOT / "docs" / "ops" / "design-first-bench" / "PROMPTS-ROUND2.md").read_text(encoding="utf-8")
        section = text.split("## 3. ", 1)[1].split("## 4. ", 1)[0]
        self.assertIn("design-first-prototype-workflow.md", section)
        self.assertIn("mock-edge.js", section)
        for leaked in ("?scenario=", "api-contract", "Bước 1", "Bước 2", "prototype/mock-api.js"):
            with self.subTest(leaked=leaked):
                self.assertNotIn(leaked, section)
        self.assertIn("LÁT DỌC", text.split("## 2. ", 1)[1].split("## 3. ", 1)[0])
        for needed in ("PHẢI MỞ VÀ XEM ẢNH", "s1/blind", "s2/blind", "dùng lại nhãn"):
            with self.subTest(needed=needed):
                self.assertIn(needed, text)

    def test_blind_labels_are_reused_from_an_earlier_map_and_random_otherwise(self) -> None:
        blind = self.r2.load_blind()
        earlier = self.tmp / "blind-map.json"
        earlier.write_text(json.dumps({"x1": "b", "x2": "a"}), encoding="utf-8")
        self.assertEqual(blind.choose_arms(["a", "b"], earlier), ["b", "a"])
        seen = {tuple(blind.choose_arms(["a", "b"], None)) for _ in range(60)}
        self.assertEqual(seen, {("a", "b"), ("b", "a")})
        earlier.write_text(json.dumps({"x1": "a", "x2": "c"}), encoding="utf-8")
        with self.assertRaises(ValueError):
            blind.choose_arms(["a", "b"], earlier)


REPORT_TOOL_PATH = ROOT / "docs" / "ops" / "design-first-bench" / "round2_report.py"


def load_report_tool() -> Any:
    spec = importlib.util.spec_from_file_location("xt_bench_round2_report", REPORT_TOOL_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def make_pair(
    pair_id: str,
    usage: tuple[int, int],
    visual: tuple[int, int],
    build: tuple[float, float] = (1.0, 1.0),
    change: tuple[float, float] = (1.0, 0.5),
    lines: tuple[int, int] = (600, 600),
    all_pass: tuple[bool, bool] = (True, True),
    mock_b: "list[str] | None" = None,
) -> dict[str, Any]:
    """Một cặp giả: usage/visual/build/change/lines/all_pass theo thứ tự (A, B′)."""
    return {
        "id": pair_id,
        "usage_ux": {"a": {"total": usage[0]}, "b_prime": {"total": usage[1]}},
        "visual": {"a": {"total": visual[0]}, "b_prime": {"total": visual[1]}},
        "functional": {"all_pass": {"a": all_pass[0], "b_prime": all_pass[1]}},
        "cost_usd_estimated": {
            "build": {"a": build[0], "b_prime": build[1]},
            "change": {"a": change[0], "b_prime": change[1]},
        },
        "footprint": {
            "a": {"first_lines": lines[0], "change": {"added": 50, "removed": 10}},
            "b_prime": {"first_lines": lines[1], "change": {"added": 50, "removed": 10}},
        },
        "mock_on_real_path": {"a": [], "b_prime": mock_b or []},
    }


class Round2ReportTest(unittest.TestCase):
    """Công cụ tính E1–E6 phải đúng ngưỡng đã chốt, kể cả ca biên và các cách đọc tỷ số."""

    def setUp(self) -> None:
        self.rep = load_report_tool()

    def run_doc(self, pairs: list[dict[str, Any]]) -> dict[str, Any]:
        protocol = {"min_pairs": len(pairs), "pair_ids": [p["id"] for p in pairs]}
        result: dict[str, Any] = self.rep.evaluate({"pairs": pairs}, protocol)
        return result

    def test_claim_needs_the_sample_locked_in_advance(self) -> None:
        pairs = self.winning()
        ids = [p["id"] for p in pairs]
        cases: dict[str, Any] = {
            "không protocol": None,
            "thiếu cặp": {"min_pairs": 3, "pair_ids": [*ids, "p9"]},
            "thừa cặp": {"min_pairs": 2, "pair_ids": ids[:2]},
        }
        for name, protocol in cases.items():
            with self.subTest(name):
                out = self.rep.evaluate({"pairs": pairs}, protocol)
                self.assertFalse(out["sample"]["ok"])
                self.assertEqual(out["claim"], "chưa chứng minh")
        twice = self.rep.evaluate({"pairs": [*pairs, pairs[0]]}, {"min_pairs": 3, "pair_ids": ids})
        self.assertEqual(twice["sample"]["duplicated"], ["p0"])
        self.assertEqual(twice["claim"], "chưa chứng minh")

    def test_invalid_protocol_is_rejected(self) -> None:
        for floor, ids in ((0, ["p0"]), (True, ["p0"]), (2, ["p0"]), (1, ["p0", "p0"])):
            with self.subTest(floor=floor, ids=ids), self.assertRaises(ValueError):
                self.rep.evaluate({"pairs": self.winning()}, {"min_pairs": floor, "pair_ids": ids})

    def test_functional_failures_are_split_by_arm(self) -> None:
        outcomes = [(False, True), (True, False), (False, False), (True, True)]
        pairs = [make_pair(f"p{i}", (40, 44), (18, 20), all_pass=o) for i, o in enumerate(outcomes)]
        self.assertEqual(self.run_doc(pairs)["e5_failures"], {"only_a": ["p0"], "only_b_prime": ["p1"], "both": ["p2"]})

    def test_round_two_conclusion_is_unchanged(self) -> None:
        doc = json.loads((ROOT / "docs" / "ops" / "design-first-bench-round2.json").read_text(encoding="utf-8"))
        out = self.rep.evaluate(doc)
        self.assertEqual(out["claim"], "chưa chứng minh")
        self.assertEqual(out["criteria"], {"E1": False, "E2": False, "E3": False, "E4": True, "E5": True, "E6": True})
        self.assertTrue(out["rollback"]["cost_over_1_5"])

    def winning(self) -> list[dict[str, Any]]:
        return [make_pair(f"p{i}", (40, 44), (18, 20)) for i in range(3)]

    def test_all_criteria_met_is_declared_effective(self) -> None:
        out = self.run_doc(self.winning())
        self.assertEqual(out["criteria"], {"E1": True, "E2": True, "E3": True, "E4": True, "E5": True, "E6": True})
        self.assertEqual(out["claim"], "hiệu quả")
        self.assertFalse(out["rollback_proposed"])

    def test_each_criterion_alone_can_block_the_claim(self) -> None:
        cases = {
            "E1": [make_pair(f"p{i}", (40, 41), (18, 20)) for i in range(3)],
            "E6": [make_pair(f"p{i}", (40, 44), (18, 18)) for i in range(3)],
            "E4": [make_pair(f"p{i}", (40, 44), (18, 20), lines=(600, 760)) for i in range(3)],
            "E5": [make_pair(f"p{i}", (40, 44), (18, 20), all_pass=(True, i != 0)) for i in range(3)],
        }
        for blocked, pairs in cases.items():
            with self.subTest(blocked=blocked):
                out = self.run_doc(pairs)
                self.assertFalse(out["criteria"][blocked])
                self.assertEqual(out["claim"], "chưa chứng minh")

    def test_cost_needs_only_one_of_e2_and_e3(self) -> None:
        dear_build = [make_pair(f"p{i}", (40, 44), (18, 20), build=(1.0, 2.0), change=(1.0, 0.5)) for i in range(3)]
        out = self.run_doc(dear_build)
        self.assertEqual((out["criteria"]["E2"], out["criteria"]["E3"]), (False, True))
        self.assertEqual(out["claim"], "hiệu quả")
        dear_both = [make_pair(f"p{i}", (40, 44), (18, 20), build=(1.0, 2.0), change=(1.0, 1.0)) for i in range(3)]
        self.assertEqual(self.run_doc(dear_both)["claim"], "chưa chứng minh")

    def test_boundary_values_pass_exactly_at_the_threshold(self) -> None:
        pairs = [
            make_pair(f"p{i}", (40, 42), (18, 19), build=(1.0, 1.25), change=(1.0, 0.75), lines=(100, 115))
            for i in range(3)
        ]
        out = self.run_doc(pairs)
        self.assertEqual(out["criteria"], {"E1": True, "E2": True, "E3": True, "E4": True, "E5": True, "E6": True})

    def test_ratio_of_sums_can_fail_where_mean_of_ratios_passes(self) -> None:
        pairs = [
            make_pair("p0", (40, 44), (18, 20), build=(0.1, 0.1), change=(1.0, 0.5)),
            make_pair("p1", (40, 44), (18, 20), build=(0.1, 0.1), change=(1.0, 0.5)),
            make_pair("p2", (40, 44), (18, 20), build=(10.0, 14.0), change=(1.0, 0.5)),
        ]
        out = self.run_doc(pairs)
        self.assertLessEqual(out["cost_build"]["mean_of_ratios"], 1.25)
        self.assertGreater(out["cost_build"]["ratio_of_sums"], 1.25)
        self.assertFalse(out["criteria"]["E2"])

    def test_a_prototype_mock_on_the_real_path_fails_e4_and_is_listed(self) -> None:
        pairs = self.winning()
        pairs[1] = make_pair("p1", (40, 44), (18, 20), mock_b=["public/mock-api.js"])
        out = self.run_doc(pairs)
        self.assertFalse(out["criteria"]["E4"])
        self.assertEqual(out["unisolated_mock"]["b_prime"], ["public/mock-api.js"])

    def test_rollback_conditions_are_proposed_but_do_not_change_the_claim_rule(self) -> None:
        worse = [make_pair(f"p{i}", (45, 40), (20, 20)) for i in range(3)]
        out = self.run_doc(worse)
        self.assertTrue(out["rollback"]["usage_worse_by_3"])
        self.assertTrue(out["rollback_proposed"])
        dear = [make_pair(f"p{i}", (40, 44), (18, 20), build=(1.0, 1.6)) for i in range(3)]
        self.assertTrue(self.run_doc(dear)["rollback"]["cost_over_1_5"])
        broken = [make_pair(f"p{i}", (40, 44), (18, 20), all_pass=(True, i != 1)) for i in range(3)]
        self.assertTrue(self.run_doc(broken)["rollback"]["e5_failed"])

    def test_sign_flip_p_is_exact(self) -> None:
        self.assertEqual(self.rep.sign_flip_p([1, 1]), 0.5)
        self.assertEqual(self.rep.sign_flip_p([2, 2, 2]), 0.25)
        self.assertEqual(self.rep.sign_flip_p([3, -3]), 1.0)
        self.assertEqual(self.rep.sign_flip_p([0, 0, 0]), 1.0)

    def test_cli_prints_json_and_rejects_missing_arguments(self) -> None:
        path = Path(tempfile.mkdtemp(prefix="xt-bench-")) / "doc.json"
        self.addCleanup(lambda: (path.unlink(), path.parent.rmdir()))
        path.write_text(json.dumps({"pairs": self.winning()}), encoding="utf-8")
        self.assertEqual(self.rep.main(["round2_report.py", str(path)]), 0)
        self.assertEqual(self.rep.main(["round2_report.py"]), 2)
        locked = path.parent / "protocol.json"
        locked.write_text(json.dumps({"min_pairs": 3, "pair_ids": ["p0", "p1", "p2"]}), encoding="utf-8")
        self.addCleanup(locked.unlink)
        self.assertEqual(self.rep.main(["round2_report.py", "--protocol", str(locked), str(path)]), 0)
        self.assertEqual(self.rep.main(["round2_report.py", "--protocol", str(locked)]), 2)

    def test_load_pairs_accepts_one_file_per_pair(self) -> None:
        folder = Path(tempfile.mkdtemp(prefix="xt-bench-"))
        files = []
        for pair in self.winning()[:2]:
            target = folder / f"{pair['id']}.json"
            target.write_text(json.dumps(pair), encoding="utf-8")
            files.append(target)

        def cleanup() -> None:
            for target in files:
                target.unlink()
            folder.rmdir()

        self.addCleanup(cleanup)
        loaded = self.rep.load_pairs([str(f) for f in files])
        self.assertEqual([p["id"] for p in loaded["pairs"]], ["p0", "p1"])


class Round2ResultsTest(unittest.TestCase):
    """T-5739: tệp kết quả vòng 2, đánh giá tính lại từ nó và báo cáo phải nói cùng một điều."""

    RESULTS = ROOT / "docs" / "ops" / "design-first-bench-round2.json"
    REPORT = ROOT / "docs" / "ops" / "DESIGN-FIRST-BENCH.md"

    def setUp(self) -> None:
        self.doc: dict[str, Any] = json.loads(self.RESULTS.read_text(encoding="utf-8"))
        self.out: dict[str, Any] = load_report_tool().evaluate(self.doc)

    def test_results_hold_every_pair_that_was_run_with_both_arms_revealed(self) -> None:
        ids = [pair["id"] for pair in self.doc["pairs"]]
        self.assertEqual(ids, ["wh-1", "wh-2", "wh-3", "ed-1", "ed-2", "ed-3"])
        for pair in self.doc["pairs"]:
            with self.subTest(pair=pair["id"]):
                self.assertEqual(sorted(pair["label_map"].values()), ["a", "b_prime"])
                self.assertEqual(pair["footprint"]["a"]["files"] > 0, True)

    def test_recomputed_verdict_is_not_proven_and_proposes_rollback_on_cost(self) -> None:
        self.assertEqual(self.out["claim"], "chưa chứng minh")
        self.assertEqual(
            self.out["criteria"],
            {"E1": False, "E2": False, "E3": False, "E4": True, "E5": True, "E6": True},
        )
        self.assertTrue(self.out["rollback"]["cost_over_1_5"])
        self.assertFalse(self.out["rollback"]["usage_worse_by_3"])
        self.assertTrue(self.out["rollback_proposed"])

    def test_report_states_the_measured_numbers_and_the_verdict(self) -> None:
        flat = " ".join(self.REPORT.read_text(encoding="utf-8").split())
        build = self.out["cost_build"]["mean_of_ratios"]
        change = self.out["cost_change"]["mean_of_ratios"]
        needles = (
            "Kết luận: chưa chứng minh",
            f"{build:.2f}".replace(".", ","),
            f"{change:.2f}".replace(".", ","),
            f"{self.out['usage']['mean']:+.2f}".replace(".", ","),
            f"{self.out['visual']['mean']:+.2f}".replace(".", ","),
            "D-880",
        )
        for needle in needles:
            with self.subTest(needle=needle):
                self.assertIn(needle, flat)


TASTE_DIR = ROOT / "docs" / "ops" / "design-first-bench"


def load_taste_tool() -> Any:
    spec = importlib.util.spec_from_file_location("xt_bench_taste", TASTE_DIR / "taste_cases.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TasteCasesTest(unittest.TestCase):
    """Ca cài lỗi và đối chứng giữ nguyên của nghiên cứu mục 06 (T-5986)."""

    def setUp(self) -> None:
        self.tool = load_taste_tool()
        self.spec = json.loads((TASTE_DIR / "taste-cases.json").read_text(encoding="utf-8"))
        self.cases = self.tool.build_cases(self.spec)

    def test_moi_tinh_huong_co_ca_loi_va_doi_chung(self) -> None:
        self.assertEqual(len(self.cases), 8)
        for case in self.cases:
            with self.subTest(case=case["id"]):
                fixes = list(case["expected"].values()).count("fix")
                self.assertEqual(fixes, 1 if case["id"].endswith(":defective") else 0)
                self.assertGreaterEqual(list(case["expected"].values()).count("keep"), 2)

    def test_loi_de_khong_lo_khoa_va_thu_tu_duoc_dao(self) -> None:
        case = self.cases[0]
        orders = set()
        for seed in range(20):
            prompt, schema = self.tool.render(case, random.Random(seed))
            for leak in ("defective", "clean", "defect", "expected", case["id"]):
                self.assertNotIn(leak, prompt + schema)
            orders.add(tuple(json.loads(schema)["required"]))
        self.assertGreater(len(orders), 1)

    def test_bo_lot_va_sua_oan_duoc_dem_rieng(self) -> None:
        rows = [
            {"expected": {"a": "fix", "b": "keep"}, "answer": {"a": "keep", "b": "fix"}},
            {"expected": {"a": "fix"}, "answer": None},
        ]
        self.assertEqual(
            self.tool.score(rows),
            {"planted": 1, "missed": 1, "controls": 1, "false_fixes": 1, "insufficient": 1},
        )

    def test_tra_loi_hong_la_mau_chua_du(self) -> None:
        bad_value = json.dumps({"usage": {"input_tokens": 1, "output_tokens": 1}, "structured_output": {"a": "maybe"}})
        for reply in ("", "không phải JSON", "{}", "[]", bad_value):
            with self.subTest(reply=reply):
                self.assertIsNone(self.tool.parse_reply(reply, ["a"])[0])

    def test_run_ghi_thoi_gian_va_token(self) -> None:
        def ask(prompt: str, schema: str) -> str:
            answer = {key: "keep" for key in json.loads(schema)["required"]}
            usage = {"input_tokens": 10, "cache_read_input_tokens": 5, "output_tokens": 2}
            return json.dumps({"usage": usage, "structured_output": answer})

        result = self.tool.run(self.spec, ask, 2, random.Random(1))
        self.assertEqual(result["score"]["missed"], 8)
        self.assertEqual(result["score"]["false_fixes"], 0)
        self.assertEqual({row["input_tokens"] for row in result["rows"]}, {15})
        self.assertTrue(all("seconds" in row for row in result["rows"]))

    def test_ket_qua_da_luu_khop_bo_ca_va_tai_lieu(self) -> None:
        saved = json.loads((TASTE_DIR / "taste-pilot-2027-01-02.json").read_text(encoding="utf-8"))
        expected = {case["id"]: case["expected"] for case in self.cases}
        self.assertEqual({row["case"] for row in saved["rows"]}, set(expected))
        for row in saved["rows"]:
            self.assertEqual(row["expected"], expected[row["case"]])
        self.assertEqual(self.tool.score(saved["rows"]), saved["score"])
        flat = " ".join((ROOT / "docs" / "ops" / "UI-QUALITY-PILOT.md").read_text(encoding="utf-8").split())
        score = saved["score"]
        self.assertIn(f"bỏ lọt {score['missed']}/{score['planted']}", flat)
        self.assertIn(f"sửa oan {score['false_fixes']}/{score['controls']}", flat)


if __name__ == "__main__":
    unittest.main()
