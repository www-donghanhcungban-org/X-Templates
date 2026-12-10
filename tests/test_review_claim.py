"""Local review claims: lease contention, stale input, release ownership and live preflight."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import xt
import xt_review_claim as claims

HEAD = "a" * 40
OTHER_HEAD = "b" * 40


class ReviewClaimTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.state = self.base / ".autopilot"
        self.path = self.state / claims.CLAIMS_FILE
        self.args = argparse.Namespace(pr="7", pr_cmd="claim-review", head=HEAD, pr_json=None)
        self.load = self.enterContext(mock.patch.object(xt, "load_pr", return_value={}))
        self.enterContext(mock.patch.object(xt, "_pr_next_state", return_value=({}, {}, {})))
        self.decision = self.enterContext(
            mock.patch.object(xt, "_eval_pr_next", return_value=({}, {"pr": 7, "head": HEAD, "action": "review"}))
        )

    def call(self, args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = claims.run(xt, args, self.base)
        return rc, json.loads(out.getvalue())

    def test_two_threads_only_one_reserves(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: claims.reserve(xt, self.base, "7", HEAD), range(2)))
        self.assertEqual(sorted(r["status"] for r in results), ["acquired", "busy"])
        busy = next(r for r in results if r["status"] == "busy")
        self.assertNotIn("id", busy)
        self.assertFalse((self.state / "reviews.json").exists())

    def test_head_change_and_other_pr(self):
        first = claims.reserve(xt, self.base, "7", HEAD)
        self.assertEqual(claims.reserve(xt, self.base, "7", OTHER_HEAD)["status"], "busy")
        self.assertEqual(claims.reserve(xt, self.base, "8", OTHER_HEAD)["status"], "acquired")
        self.assertEqual(claims.release(xt, self.base, "7", "0" * 32)["status"], "not-owner")
        self.assertEqual(claims.release(xt, self.base, "7", first["id"])["status"], "released")
        self.assertEqual(claims.release(xt, self.base, "7", first["id"])["status"], "absent")
        self.assertEqual(set(json.loads(self.path.read_text())), {"8"})

    def test_expiry_and_late_release(self):
        with mock.patch.object(claims.time, "time", return_value=100):
            first = claims.reserve(xt, self.base, "7", HEAD)
        with mock.patch.object(claims.time, "time", return_value=first["expires"]):
            second = claims.reserve(xt, self.base, "7", HEAD)
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(claims.release(xt, self.base, "7", first["id"])["status"], "not-owner")
        self.assertEqual(json.loads(self.path.read_text())["7"]["id"], second["id"])

    def test_busy_does_not_query_live_again(self):
        rc, result = self.call(self.args)
        self.assertEqual((rc, result["status"]), (0, "acquired"))
        self.assertEqual(self.call(self.args)[0], 1)
        self.load.assert_called_once()
        args = argparse.Namespace(pr="7", pr_cmd="release-review", claim_id=result["id"])
        self.assertEqual(self.call(args), (0, {"status": "released"}))
        self.assertEqual(self.call(args), (0, {"status": "absent"}))

    def test_live_mismatch_and_no_obligation_release(self):
        for changed, expected in (
            ({"pr": 8}, "stale"),
            ({"head": OTHER_HEAD}, "stale"),
            ({"action": "merge"}, "not-required"),
        ):
            with self.subTest(changed=changed):
                self.decision.return_value = ({}, {"pr": 7, "head": HEAD, "action": "review", **changed})
                rc, result = self.call(self.args)
                self.assertEqual((rc, result["status"]), (1, expected))
                self.assertEqual(json.loads(self.path.read_text()), {})

    def test_stale_base_policy_blocks_claim_before_model_and_allows_fresh_retry(self):
        why = "cannot refresh target branch"
        with mock.patch.object(xt, "_pr_next_state", return_value=({"base_stale": why}, {}, {})):
            self.assertEqual(self.call(self.args), (2, {"status": "error", "reason": why}))
        self.decision.assert_not_called()
        self.assertEqual(json.loads(self.path.read_text()), {})
        self.assertFalse((self.state / "reviews.json").exists())
        rc, result = self.call(self.args)
        self.assertEqual((rc, result["status"]), (0, "acquired"))
        self.decision.assert_called_once()
        self.assertEqual(json.loads(self.path.read_text())["7"]["id"], result["id"])

    def test_live_error_and_unexpected_failure_release(self):
        self.load.side_effect = xt.PrInputError("offline")
        self.assertEqual(self.call(self.args), (2, {"status": "error", "reason": "offline"}))
        self.load.side_effect = OSError("offline")
        with self.assertRaisesRegex(OSError, "offline"):
            self.call(self.args)
        self.assertEqual(json.loads(self.path.read_text()), {})

    def test_expires_during_preflight(self):
        with mock.patch.object(claims.time, "time", side_effect=[100, 100 + claims.LEASE_SECONDS]):
            self.assertEqual(self.call(self.args), (1, {"status": "expired"}))
        self.assertEqual(json.loads(self.path.read_text()), {})

    def test_replaced_during_preflight_even_if_clock_moves_back(self):
        successor = {}

        def replace_claim(*_):
            successor.update(claims.reserve(xt, self.base, "7", HEAD))
            self.assertEqual(successor["status"], "acquired")
            return {}, {"pr": 7, "head": HEAD, "action": "review"}

        self.decision.side_effect = replace_claim
        with mock.patch.object(claims.time, "time", side_effect=[100, 100 + claims.LEASE_SECONDS, 101]):
            self.assertEqual(self.call(self.args), (1, {"status": "stale", "reason": "claim-lost"}))
        self.assertEqual(json.loads(self.path.read_text())["7"]["id"], successor["id"])

    def test_removed_during_preflight(self):
        def remove_claim(*_):
            row = json.loads(self.path.read_text())["7"]
            self.assertEqual(claims.release(xt, self.base, "7", row["id"])["status"], "released")
            return {}, {"pr": 7, "head": HEAD, "action": "review"}

        self.decision.side_effect = remove_claim
        self.assertEqual(self.call(self.args), (1, {"status": "stale", "reason": "claim-lost"}))
        self.assertEqual(json.loads(self.path.read_text()), {})

    def test_invalid_inputs_and_non_owner(self):
        for args in (
            argparse.Namespace(pr="0", pr_cmd="claim-review", head=HEAD),
            argparse.Namespace(pr="7", pr_cmd="claim-review", head="short"),
            argparse.Namespace(pr="7", pr_cmd="release-review", claim_id="short"),
        ):
            self.assertEqual(self.call(args)[0], 2)
        self.load.assert_not_called()
        claims.reserve(xt, self.base, "7", HEAD)
        args = argparse.Namespace(pr="7", pr_cmd="release-review", claim_id="0" * 32)
        self.assertEqual(self.call(args), (1, {"status": "not-owner"}))

    def test_corrupt_store_fails_closed(self):
        self.state.mkdir()
        good = {"id": "1" * 32, "head": HEAD, "expires": 100}
        for raw in (
            "{",
            "[]",
            json.dumps({"7": None}),
            json.dumps({"7": {"id": "1" * 32}}),
            json.dumps({"7": {**good, "id": "short"}}),
            json.dumps({"7": {**good, "id": 1}}),
            json.dumps({"7": {**good, "head": "short"}}),
            json.dumps({"7": {**good, "head": 1}}),
            json.dumps({"7": {**good, "expires": True}}),
            json.dumps({"7": {**good, "expires": 0}}),
        ):
            with self.subTest(raw=raw):
                self.path.write_text(raw)
                with self.assertRaises(OSError):
                    claims.reserve(xt, self.base, "7", HEAD)
                self.assertEqual(self.path.read_text(), raw)
        self.path.unlink()
        outside = self.base / "outside"
        outside.write_text("{}")
        self.path.symlink_to(outside)
        with self.assertRaisesRegex(OSError, "symlink"):
            claims.reserve(xt, self.base, "7", HEAD)
        self.assertEqual(outside.read_text(), "{}")

    def test_invalid_unrelated_claim_or_duplicate_keys_never_rewrite_store(self):
        first = claims.reserve(xt, self.base, "7", HEAD)
        good = json.loads(self.path.read_text())["7"]
        encoded = json.dumps(good)
        for raw in (
            json.dumps({"7": good, "8": None}),
            json.dumps({"7": good, "08": good}),
            '{"7": ' + encoded + ', "7": ' + encoded + "}",
            '{"7": ' + encoded.replace('"id":', '"id": "ignored", "id":', 1) + "}",
        ):
            with self.subTest(raw=raw):
                self.path.write_text(raw, encoding="utf-8")
                with self.assertRaises(OSError):
                    claims.reserve(xt, self.base, "9", OTHER_HEAD)
                with self.assertRaises(OSError):
                    claims.release(xt, self.base, "7", first["id"])
                self.assertEqual(self.path.read_text(encoding="utf-8"), raw)
        self.load.assert_not_called()

    def test_parser_registration(self):
        parser = argparse.ArgumentParser()
        claims.add_parsers(parser.add_subparsers(dest="pr_cmd", required=True), xt)
        parsed = parser.parse_args(["claim-review", "--pr", "7", "--head", HEAD])
        self.assertIsNone(parsed.pr_json)
        with (
            mock.patch.object(xt, "project_dir", return_value=self.base),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(parsed.fn(parsed), 0)
        result = json.loads(out.getvalue())
        drop = parser.parse_args(["release-review", "--pr", "7", "--claim-id", result["id"]])
        with mock.patch.object(xt, "project_dir", return_value=self.base), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(drop.fn(drop), 0)

    def test_core_dispatch(self):
        with (
            mock.patch.object(xt, "project_dir", return_value=self.base),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(xt.main(["pr", "claim-review", "--pr", "7", "--head", HEAD]), 0)
        result = json.loads(out.getvalue())
        self.assertEqual(result["status"], "acquired")
        with mock.patch.object(xt, "project_dir", return_value=self.base), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(xt.main(["pr", "release-review", "--pr", "7", "--claim-id", result["id"]]), 0)
