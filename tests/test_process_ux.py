"""T-5894: kiểm các chuyển trạng thái độc lập khỏi trình duyệt."""

import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).parent / "fixtures/process/ux"


class UXTest(unittest.TestCase):
    def test_state_transitions(self):
        source = """
import assert from 'node:assert/strict';
import {initial,input,submit} from './state.js';
const s=initial();
assert.equal(submit(s,{online:true,version:1,currentVersion:1}).status,'error');
const filled=input(s,'Xin hỗ trợ');
const offline=submit(filled,{online:false,version:1,currentVersion:1});
assert.equal(offline.status,'offline'); assert.equal(offline.value,'Xin hỗ trợ');
const stale=submit(filled,{online:true,version:1,currentVersion:2});
assert.equal(stale.status,'stale'); assert.equal(stale.savedVersion,null);
const saved=submit(filled,{online:true,version:2,currentVersion:2});
assert.equal(saved.status,'saved'); assert.equal(saved.savedVersion,2);
assert.equal(input(offline,' ').status,'empty');
"""
        result = subprocess.run(
            ["node", "--input-type=module", "-e", source], cwd=ROOT, text=True, capture_output=True, check=False
        )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
