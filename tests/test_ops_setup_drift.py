"""T-5826: kiểm chỉ đọc cấu hình GitHub (job dùng khoá, ruleset lệch) và SBOM hai gói mẫu trong bản phát hành."""

from __future__ import annotations

import argparse
import contextlib
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from textwrap import dedent
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "tests"))

setup = importlib.import_module("xt_ops_setup")
test_ci = importlib.import_module("test_ci")

WORKFLOW = ROOT / ".github" / "workflows" / "release-tag.yml"
SHA = "a" * 40
RULESET = {
    "name": "release tags",
    "target": "tag",
    "enforcement": "active",
    "bypass_actors": [],
    "conditions": {"ref_name": {"include": ["refs/tags/v*"], "exclude": []}},
    "rules": [{"type": "deletion"}, {"type": "update"}],
}


class FakeOrigin:
    """Chỉ đọc: `get`/`pages`/`file` trả dữ liệu dựng sẵn, thiếu khoá là không đọc được."""

    def __init__(self, base: Path, docs: dict[str, Any], files: dict[str, str]) -> None:
        self.base, self.docs, self.files = base, docs, files
        self.has_origin = True
        self.sha: str | None = SHA

    def get(self, path: str) -> Any:
        return self.docs.get(path)

    def pages(self, path: str, key: str | None = None) -> Any:
        return self.docs.get(path)

    def file(self, path: str, *, repo_root: bool = False) -> str | None:
        return self.files.get(path)


class Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)


class SecretJobs(Base):
    def origin(self, workflows: dict[str, str], envs: dict[str, Any] | None = None) -> FakeOrigin:
        listing = [{"name": n, "type": "file"} for n in workflows] + [{"name": "ghi chú.txt", "type": "file"}]
        docs: dict[str, Any] = {f"contents/.github/workflows?ref={SHA}": listing}
        docs.update({f"environments/{n}": doc for n, doc in (envs or {}).items()})
        return FakeOrigin(self.base, docs, {f".github/workflows/{n}": t for n, t in workflows.items()})

    def item(self, workflow: str, envs: dict[str, Any] | None = None) -> dict[str, Any]:
        found: dict[str, Any] = setup.secret_jobs_item(self.origin({"w.yml": dedent(workflow)}, envs))
        return found

    def test_job_with_secret_and_no_environment_is_reported(self) -> None:
        item = self.item("""
            jobs:
              steward:
                runs-on: ubuntu-latest
                steps:
                  - run: echo
                    env:
                      A: ${{ secrets.XT_STEWARD_TOKEN || github.token }}
                      B: ${{ secrets['OTHER'] }}
                      C: ${{ secrets.GITHUB_TOKEN }}
              clean:
                steps:
                  - run: echo "secrets.NOT_AN_EXPRESSION" # ${{ secrets.COMMENTED }}
                  # ${{ secrets.ALSO_COMMENTED }}
            """)
        self.assertEqual(item["status"], setup.OPTIONAL)
        self.assertEqual(
            item["changes"], ["w.yml · job steward: dùng OTHER, XT_STEWARD_TOKEN mà không khai environment:"]
        )

    def test_environment_must_restrict_branches(self) -> None:
        workflow = """
            jobs:
              one:
                environment: open
                steps: [{run: "${{ secrets.K }}"}]
              two:
                environment:
                  name: 'locked'
                  deployment: false
                env:
                  K: ${{ secrets.K }}
              three:
                environment: { name: locked, url: x }
                env:
                  K: ${{ secrets.K }}
            """
        envs = {
            "open": {"deployment_branch_policy": None},
            "locked": {"deployment_branch_policy": {"protected_branches": True}},
        }
        item = self.item(workflow, envs)
        self.assertEqual(item["status"], setup.OPTIONAL)
        self.assertEqual(item["changes"], ["w.yml · job one: environment open không giới hạn nhánh"])
        ok = self.item(workflow, {"open": envs["locked"], "locked": envs["locked"]})
        self.assertEqual((ok["status"], ok["changes"]), (setup.OK, []))

    def test_unreadable_or_dynamic_environment_is_unknown_never_ok(self) -> None:
        for env, docs in (
            ("missing", {}),
            ("partial", {"partial": {"name": "partial"}}),
            ("${{ inputs.env }}", {}),
            ("", {}),
        ):
            with self.subTest(env=env):
                item = self.item(
                    f"jobs:\n  a:\n    environment: {env}\n    env:\n      K: ${{{{ secrets.K }}}}\n",
                    docs,
                )
                self.assertEqual(item["status"], setup.UNKNOWN, item)
                self.assertIn("job a", item["action"])

    def test_anchored_steps_count_for_every_job_that_reuses_them(self) -> None:
        item = self.item("""
            jobs:
              first:
                environment: locked
                steps:
                  - &push
                    run: git push
                    env:
                      T: ${{ secrets.PUSH }}
              second:
                steps:
                  - *push
            """)
        self.assertIn("w.yml · job second: dùng PUSH mà không khai environment:", item["changes"])

    def test_workflow_level_env_and_inherited_or_whole_secrets(self) -> None:
        item = self.item("""
            env:
              TOKEN: ${{ secrets.GLOBAL }}
            jobs:
              a:
                steps: []
              call:
                uses: ./.github/workflows/other.yml
                secrets: inherit
              dump:
                env:
                  ALL: ${{ toJSON(secrets) }}
            """)
        self.assertEqual(
            item["changes"],
            [
                "w.yml · job a: dùng GLOBAL mà không khai environment:",
                "w.yml · job call: dùng GLOBAL, mọi khoá mà không khai environment:",
                "w.yml · job dump: dùng GLOBAL, mọi khoá mà không khai environment:",
            ],
        )

    def test_job_without_a_body_declares_no_environment(self) -> None:
        self.assertIsNone(setup._job_environment(["  build:"]))

    def test_no_secret_job_is_not_applicable(self) -> None:
        for text in ("jobs:\n  a:\n    steps: []\n", "", "name: x\njobs:\n\non: push\n"):
            with self.subTest(text=text):
                self.assertEqual(self.item(text)["status"], setup.SKIP)

    def test_secrets_in_a_workflow_that_cannot_be_split_into_jobs_is_unknown(self) -> None:
        item = self.item("jobs: {a: {env: {K: '${{ secrets.K }}'}}}\n")
        self.assertEqual(item["status"], setup.UNKNOWN)

    def test_unreadable_listing_or_file(self) -> None:
        origin = self.origin({"w.yml": "x"})
        origin.files.clear()
        self.assertEqual(setup.secret_jobs_item(origin)["status"], setup.UNKNOWN)
        origin.docs.clear()
        self.assertEqual(setup.secret_jobs_item(origin)["status"], setup.SKIP)
        (self.base / ".github" / "workflows").mkdir(parents=True)
        self.assertEqual(setup.secret_jobs_item(origin)["status"], setup.UNKNOWN)
        origin.sha = None
        self.assertEqual(setup.secret_jobs_item(origin)["status"], setup.UNKNOWN)
        origin.has_origin = False
        self.assertEqual(setup.secret_jobs_item(origin)["status"], setup.SKIP)


class RulesetDrift(Base):
    def origin(self, files: dict[str, Any], live: list[dict[str, Any]]) -> FakeOrigin:
        listing = [{"name": n, "type": "file"} for n in files]
        docs: dict[str, Any] = {
            f"contents/.github/rulesets?ref={SHA}": listing,
            "rulesets": [{"id": i, "name": r["name"], "target": r["target"]} for i, r in enumerate(live, 1)],
        }
        docs.update({f"rulesets/{i}": r for i, r in enumerate(live, 1)})
        texts = {f".github/rulesets/{n}": v if isinstance(v, str) else json.dumps(v) for n, v in files.items()}
        return FakeOrigin(self.base, docs, texts)

    def test_same_content_in_any_order_matches(self) -> None:
        live = {**RULESET, "rules": RULESET["rules"][::-1], "id": 1}
        item = setup.ruleset_drift_item(self.origin({"tags.json": RULESET}, [live]))
        self.assertEqual((item["status"], item["changes"]), (setup.OK, []))

    def test_difference_names_file_key_and_both_values(self) -> None:
        app = [{"actor_id": 7, "actor_type": "Integration", "bypass_mode": "always"}]
        live = {**RULESET, "bypass_actors": app, "rules": [{"type": "deletion"}]}
        item = setup.ruleset_drift_item(self.origin({"tags.json": RULESET}, [live]))
        self.assertEqual(item["status"], setup.OPTIONAL)
        (rules, bypass) = item["changes"]
        self.assertIn("tags.json: bypass_actors lệch — tệp [], đang chạy [{", bypass)
        self.assertIn('"actor_id":7', bypass)
        self.assertIn("tags.json: rules lệch", rules)

    def test_missing_on_either_side_is_reported(self) -> None:
        extra = {**RULESET, "name": "ngoài tệp", "rules": [{"type": "creation"}]}
        organisation = {**RULESET, "name": "của tổ chức"}
        origin = self.origin({"tags.json": RULESET}, [extra, organisation])
        origin.docs["rulesets"][1]["source_type"] = "Organization"
        item = setup.ruleset_drift_item(origin)
        self.assertEqual(item["status"], setup.OPTIONAL)
        self.assertEqual(
            item["changes"],
            [
                "tags.json: không có đúng một ruleset đang chạy ứng với tên 'release tags' (0)",
                "đang chạy 'ngoài tệp' (tag) nhưng không tệp nào khai",
            ],
        )

    def test_renamed_ruleset_is_still_compared_key_by_key(self) -> None:
        live = {**RULESET, "name": "tên khác", "enforcement": "disabled"}
        item = setup.ruleset_drift_item(self.origin({"tags.json": RULESET}, [live]))
        self.assertEqual([c.split(" lệch")[0] for c in item["changes"]], ["tags.json: name", "tags.json: enforcement"])
        origin = self.origin({"tags.json": RULESET}, [live])
        del origin.docs["rulesets/1"]
        self.assertEqual(setup.ruleset_drift_item(origin)["status"], setup.UNKNOWN)

    def test_unreadable_is_unknown_never_matching(self) -> None:
        def no_file(o: FakeOrigin) -> None:
            o.files.clear()

        def bad_json(o: FakeOrigin) -> None:
            o.files[".github/rulesets/tags.json"] = "{"

        def not_object(o: FakeOrigin) -> None:
            o.files[".github/rulesets/tags.json"] = "[]"

        def no_listing(o: FakeOrigin) -> None:
            del o.docs["rulesets"]

        def no_detail(o: FakeOrigin) -> None:
            del o.docs["rulesets/1"]

        def hidden_bypass(o: FakeOrigin) -> None:
            del o.docs["rulesets/1"]["bypass_actors"]

        for spoil in (no_file, bad_json, not_object, no_listing, no_detail, hidden_bypass):
            with self.subTest(spoil.__name__):
                origin = self.origin({"tags.json": RULESET}, [dict(RULESET)])
                spoil(origin)
                self.assertEqual(setup.ruleset_drift_item(origin)["status"], setup.UNKNOWN)

    def test_file_without_a_key_is_a_difference(self) -> None:
        spec = {k: v for k, v in RULESET.items() if k != "conditions"}
        item = setup.ruleset_drift_item(self.origin({"tags.json": spec}, [dict(RULESET)]))
        self.assertIn("tags.json: conditions lệch — tệp null", item["changes"][0])

    def test_no_ruleset_files(self) -> None:
        origin = self.origin({}, [])
        self.assertEqual(setup.ruleset_drift_item(origin)["status"], setup.SKIP)
        origin.has_origin = False
        self.assertEqual(setup.ruleset_drift_item(origin)["status"], setup.SKIP)

    def test_both_items_are_selectable_and_use_get_only(self) -> None:
        self.assertIn("secret-jobs", setup.REMOTE_ITEMS)
        self.assertIn("ruleset-drift", setup.REMOTE_ITEMS)
        origin = self.origin({"tags.json": RULESET}, [dict(RULESET)])
        origin.cfg = {}
        for name in ("secret-jobs", "ruleset-drift"):
            (item,) = setup.remote_items(origin, name)
            self.assertEqual(item["id"], name)


class AdvisoryExit(Base):
    """CHANGELOG hứa hai mục này không chặn: không đọc được thì vẫn nói rõ, nhưng mã thoát không đổi."""

    def run_plan(self, *items: dict[str, Any], only: str | None = None) -> tuple[int, str]:
        head = {"dev": {"state": "ok", "digest": "sha256:0"}, "only": only, "head": SHA, "at": "2026-12-24"}
        core = mock.Mock(project_dir=lambda: self.base, loop_root=lambda base: base)
        out = io.StringIO()
        doc = {**head, "items": list(items)}
        with mock.patch.object(setup, "inventory", return_value=doc), contextlib.redirect_stdout(out):
            code = setup.command(core, argparse.Namespace(only=only, out=None, json=False, script=False))
        return code, out.getvalue()

    def unreadable(self, name: str) -> dict[str, Any]:
        item: dict[str, Any] = setup._report(name, ["lệch x"], ["w.yml: không đọc được"], True, "vì", "làm", "GET")
        return item

    def test_unreadable_advisory_item_is_shown_but_does_not_fail(self) -> None:
        for name in ("secret-jobs", "ruleset-drift"):
            with self.subTest(name=name):
                code, text = self.run_plan(self.unreadable(name))
                self.assertEqual(code, 0)
                self.assertIn("Không còn việc thiết lập bắt buộc.", text)
                self.assertIn(f"- {name}: không đọc được — w.yml: không đọc được; lệch x\n", text)
                self.assertEqual(self.run_plan(self.unreadable(name), only=name)[0], 0)

    def test_other_unreadable_items_still_fail(self) -> None:
        code, text = self.run_plan(self.unreadable("bot-token"), self.unreadable("secret-jobs"))
        self.assertEqual(code, 1)
        self.assertIn("| bot-token | không đọc được |", text)
        self.assertNotIn("| secret-jobs |", text)

    def test_dynamic_environment_does_not_fail_the_plan(self) -> None:
        text = "jobs:\n  a:\n    environment: ${{ inputs.env }}\n    env:\n      K: ${{ secrets.K }}\n"
        listing = {f"contents/.github/workflows?ref={SHA}": [{"name": "w.yml", "type": "file"}]}
        item = setup.secret_jobs_item(FakeOrigin(self.base, listing, {".github/workflows/w.yml": text}))
        self.assertEqual((item["status"], self.run_plan(item)[0]), (setup.UNKNOWN, 0))


class SbomRelease(Base):
    def setUp(self) -> None:
        super().setUp()
        self.text = WORKFLOW.read_text(encoding="utf-8")
        self.jobs = test_ci.ci_jobs(self.text)

    def test_sbom_is_built_in_the_read_only_job(self) -> None:
        approve = self.jobs["approve"]
        self.assertIn("pnpm sbom --sbom-format cyclonedx --lockfile-only", approve)
        self.assertRegex(approve, r"uses: pnpm/action-setup@[0-9a-f]{40} ")
        self.assertRegex(approve, r"uses: actions/upload-artifact@[0-9a-f]{40} ")
        self.assertNotIn(": write", approve)
        for job in ("tag", "tag-app"):
            self.assertNotIn("pnpm", self.jobs[job])

    def test_release_holds_attested_and_byte_compared_sboms(self) -> None:
        tag = self.jobs["tag"]
        self.assertRegex(tag, r"uses: actions/download-artifact@[0-9a-f]{40} ")
        self.assertIn("subject-path: ${{ runner.temp }}/sbom/*.cdx.json", tag)
        self.assertIn('"${sboms[@]}"', tag)
        self.assertIn('cmp -s "$sbom" "$dir/${sbom##*/}"', tag)
        self.assertLess(tag.index('cmp -s "$sbom"'), tag.index("--draft=false"))

    def build(self, target: Path, pnpm: str) -> tuple[subprocess.CompletedProcess[str], str]:
        step = test_ci.step_run(self.jobs["approve"], "sbom")
        bindir = self.base / "bin"
        bindir.mkdir(exist_ok=True)
        stub = bindir / "pnpm"
        stub.write_text(f"#!/bin/sh\n{pnpm}\n", encoding="utf-8")
        stub.chmod(0o755)
        out = self.base / "output"
        out.write_text("", encoding="utf-8")
        env = dict(
            os.environ,
            PATH=f"{bindir}:{os.environ['PATH']}",
            RUNNER_TEMP=str(self.base),
            GITHUB_OUTPUT=str(out),
            GITHUB_REPOSITORY="org/Kho",
            V="1.2.3",
        )
        done = subprocess.run(["bash", "-c", step], cwd=target, env=env, capture_output=True, text=True, check=False)
        return done, out.read_text(encoding="utf-8")

    def test_step_writes_one_sbom_per_pack_lockfile(self) -> None:
        for pack in ("web", "cms"):
            starter = self.base / "candidate" / "framework/templates/packs" / pack / "starter"
            starter.mkdir(parents=True)
            (starter / "pnpm-lock.yaml").write_text("lock", encoding="utf-8")
        done, output = self.build(self.base, 'while [ "$1" != --out ]; do shift; done; echo "{}" > "$2"')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(
            sorted(p.name for p in (self.base / "sbom").iterdir()),
            ["Kho-v1.2.3-cms.cdx.json", "Kho-v1.2.3-web.cdx.json"],
        )
        self.assertIn("found=true", output)

    def test_failure_stops_the_release_and_no_packs_is_fine(self) -> None:
        (self.base / "candidate").mkdir()
        done, output = self.build(self.base, "exit 9")
        self.assertEqual((done.returncode, output), (0, ""), done.stderr)
        starter = self.base / "candidate/framework/templates/packs/web/starter"
        starter.mkdir(parents=True)
        (starter / "pnpm-lock.yaml").write_text("lock", encoding="utf-8")
        done, output = self.build(self.base, "exit 9")
        self.assertNotEqual(done.returncode, 0)
        self.assertEqual(output, "")


if __name__ == "__main__":
    unittest.main()
