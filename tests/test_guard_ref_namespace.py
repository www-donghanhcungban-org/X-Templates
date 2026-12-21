"""T-5096: phân loại đích ref bằng chuỗi, không gọi Git."""

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nonet import HOOKS, ROOT

sys.path.insert(0, str(HOOKS))
import guard


class RefNamespaceTest(unittest.TestCase):
    def test_literal_non_tag_destination_uses_general_policy(self):
        for namespace in ("heads", "notes", "archive"):
            with self.subTest(namespace=namespace):
                ref = f"refs/{namespace}/v0.0.0/status-*"
                self.assertFalse(guard._release_ref_write("update-ref", ref))
                self.assertFalse(guard._release_ref_write("symbolic-ref", ref))
                self.assertFalse(guard._fetch_spec_tag(f"refs/heads/status-*:{ref}"))
                # Đẩy: glob trong tên có thể sinh `:refs/tags/…` (AUD-SEC-1028, D-917), nên chỉ đích chữ không glob mới đi
                # chính sách chung.
                self.assertEqual(guard._push_ref_rule(f"HEAD:refs/{namespace}/v0.0.0/status-1", False), ("", ""))
                self.assertEqual(guard._push_ref_rule(f"HEAD:{ref}", False)[0], "deny")

    def test_glob_without_a_literal_colon_cannot_hide_a_release_tag(self):
        # AUD-SEC-1027: bash mở `?`/`*` thành ký tự bất kỳ, kể cả `:`. `refs/heads/main?refs/tags/v1.2.3` có thể thành
        # `refs/heads/main:refs/tags/v1.2.3`, nên namespace chữ ở đầu không đủ để bỏ qua luật chặn tag phát hành.
        for ref in ("refs/heads/main?refs/tags/v1.2.3", "refs/heads/main*refs/tags/v1.2.3", "HEAD?refs/tags/v1.2.3"):
            with self.subTest(ref=ref):
                self.assertEqual(guard._push_ref_rule(ref, False)[0], "deny")

    def test_full_decision_denies_the_glob_forms(self):
        env = {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}
        for ref in ("refs/heads/main?refs/tags/v1.2.3", "refs/heads/main*refs/tags/v1.2.3"):
            with self.subTest(ref=ref):
                with mock.patch.dict(os.environ, env), mock.patch.object(guard, "_current_branch", return_value="feat"):
                    decision = guard.apply_policy(guard.bash_decision(f"git push origin {ref}", str(ROOT)))
                self.assertEqual(decision.get("decision"), "deny")

    def test_glob_that_cannot_look_like_a_release_tag_still_uses_general_policy(self):
        # Đối chứng: glob không khớp dạng tag phát hành thì vẫn đi chính sách chung.
        for ref in ("HEAD:refs/heads/status-*", "refs/heads/a?b:refs/heads/c", "HEAD:refs/heads/feat-x"):
            with self.subTest(ref=ref):
                self.assertEqual(guard._push_ref_rule(ref, False), ("", ""))

    def test_git_splits_at_the_last_colon_so_extra_colons_cannot_hide_a_release_tag(self):
        # AUD-SEC-1028: git tách refspec ở dấu `:` cuối; tách ở dấu đầu thì `HEAD:x:refs/tags/v1.2.3` trông như đích `x`.
        refs = (
            "HEAD@{12:00}:refs/tags/v1.2.3",
            "HEAD:x:refs/tags/v1.2.3",
            "HEAD::refs/tags/v1.2.3",
            "HEAD:refs/heads/x?refs/tags/v1.2.3",
            "HEAD:refs/notes/v1.2.3-*",
            "refs/heads/main[!a]refs/tags/v1.2.3",
        )
        env = {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}
        for ref in refs:
            with self.subTest(ref=ref):
                self.assertEqual(guard._push_ref_rule(ref, False)[0], "deny")
                with mock.patch.dict(os.environ, env), mock.patch.object(guard, "_current_branch", return_value="feat"):
                    decision = guard.apply_policy(guard.bash_decision(f"git push origin '{ref}'", str(ROOT)))
                self.assertEqual(decision.get("decision"), "deny")

    def test_colon_x_colon_is_a_push_not_a_delete(self):
        # AUD-SEC-1029: vế trái `:x` khác rỗng (blob/tree tại đường dẫn x), nên `:x:refs/tags/…` tạo tag, không xoá gì.
        env = {"CLAUDE_PROJECT_DIR": str(ROOT), "XT_GUARD_POLICY": ""}
        for ref in (":x:refs/tags/v1.2.3", ":x:tags/v1.2.3"):
            with self.subTest(ref=ref):
                self.assertEqual(guard._push_ref_rule(ref, False)[0], "deny")
                self.assertEqual(guard._push_deleted([ref], False), [])
                with mock.patch.dict(os.environ, env), mock.patch.object(guard, "_current_branch", return_value="feat"):
                    decision = guard.apply_policy(guard.bash_decision(f"git push . {ref}", str(ROOT)))
                self.assertEqual(decision.get("decision"), "deny")
        # `:x:main` đẩy blob vào main: hỏi như mọi lần đẩy thẳng nhánh chính, không phải "xoá nhánh chính".
        self.assertEqual(guard._push_ref_rule(":x:main", False)[0], "ask")
        # Xoá thật (một dấu `:` ở đầu) giữ nguyên.
        self.assertEqual(guard._push_ref_rule(":main", False)[0], "deny")
        self.assertEqual(guard._push_deleted([":feat-z"], False), ["feat-z"])
        self.assertEqual(guard._push_ref_rule(":refs/tags/v1.2.3", False)[0], "")

    def test_primary_branch_policy_still_applies(self):
        refspec = "HEAD:refs/heads/main"
        self.assertEqual(guard._push_ref_rule(refspec, False)[0], "ask")
        self.assertEqual(guard._push_ref_rule(refspec, True)[0], "deny")
