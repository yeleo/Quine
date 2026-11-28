"""T4.6 tests: dogfood rebuild via tools/rebuild_dogfood.py + quine apply and new node assertions."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, run_cli


class TestT4DogfoodRebuildAndNodes(unittest.TestCase):
    def test_dogfood_rebuild_via_apply_and_t4_node_assertions(self) -> None:
        # 1. Committed dogfood store must check with exit 0
        c_chk, out_chk, err_chk = run_cli(["--root", str(REPO_ROOT / "dogfood"), "--json", "check"])
        self.assertEqual(c_chk, 0, msg=f"{out_chk} {err_chk}")
        chk = json.loads(out_chk)
        self.assertTrue(chk["ok"])
        self.assertEqual(chk["error_count"], 0)

        # 2. Assert D20..D24, G5, C8, F10 exist cleanly with required fields
        expected_ids = ("D20", "D21", "D22", "D23", "D24", "G5", "C8", "F10")
        cards: dict[str, dict] = {}
        for nid in expected_ids:
            c_c, out_c, err_c = run_cli(["--root", str(REPO_ROOT / "dogfood"), "--json", "card", nid])
            self.assertEqual(c_c, 0, msg=f"card {nid} failed: {out_c} {err_c}")
            cards[nid] = json.loads(out_c)

        self.assertIn("委托", cards["D21"]["statement"])
        self.assertEqual(cards["F10"]["kind"], "fact")
        self.assertEqual(cards["F10"]["confidence"], "supported")

        # 3. Proposed edges added by T4 (and T2 D16..D19 8 proposed edges) stay proposed
        c_t4_e, out_c8, _ = run_cli(["--root", str(REPO_ROOT / "dogfood"), "--json", "show", "C8"])
        self.assertEqual(c_t4_e, 0)
        c8_out = json.loads(out_c8)["edges"]["outgoing"]
        self.assertEqual(len(c8_out), 1)
        self.assertEqual(c8_out[0]["dst"], "G5")
        self.assertEqual(c8_out[0]["state"], "proposed")

        # 4. Rebuild dogfood from seed + dogfood/ops/*.json into a fresh temp directory via subprocess
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "tools" / "rebuild_dogfood.py"),
                    "--dogfood-root",
                    tmp,
                    "--ops-dir",
                    str(REPO_ROOT / "dogfood" / "ops"),
                    "--no-pyyaml",
                    "--no-pypi",
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            c_tchk, out_tchk, _ = run_cli(["--root", tmp, "--json", "check"])
            self.assertEqual(c_tchk, 0, msg=out_tchk)
            for nid in expected_ids:
                rc_card, _, _ = run_cli(["--root", tmp, "--json", "card", nid])
                self.assertEqual(rc_card, 0, msg=f"rebuilt store missing {nid}")
