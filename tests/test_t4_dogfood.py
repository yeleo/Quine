"""T4.6 & T5.5 tests: dogfood rebuild via tools/rebuild_dogfood.py, T5 node/question checks, and CI parity."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from quine_belief.core.store import get_data_dir
from tests.helpers import REPO_ROOT, run_cli


class TestT4DogfoodRebuildAndNodes(unittest.TestCase):
    def test_dogfood_rebuild_via_apply_and_t5_node_assertions(self) -> None:
        dogfood_root = REPO_ROOT / "dogfood"

        # 1. Committed dogfood store must check with exit 0
        c_chk, out_chk, err_chk = run_cli(["--root", str(dogfood_root), "--json", "check"])
        self.assertEqual(c_chk, 0, msg=f"{out_chk} {err_chk}")
        chk = json.loads(out_chk)
        self.assertTrue(chk["ok"])
        self.assertEqual(chk["error_count"], 0)
        self.assertEqual(chk["counts"]["warnings"].get("NO_CONFIRMATION", 0), 0)

        # 2. Assert T4 + T5 nodes D20..D28, G5, C8, F10, F11, Q1 exist cleanly with required fields
        expected_ids = (
            "D20", "D21", "D22", "D23", "D24", "D25", "D26", "D27", "D28",
            "G5", "C8", "F10", "F11", "Q1",
        )
        cards: dict[str, dict] = {}
        for nid in expected_ids:
            c_c, out_c, err_c = run_cli(["--root", str(dogfood_root), "--json", "card", nid])
            self.assertEqual(c_c, 0, msg=f"card {nid} failed: {out_c} {err_c}")
            cards[nid] = json.loads(out_c)

        self.assertIn("委托", cards["D21"]["statement"])
        self.assertIn("source.confirmation", cards["D25"]["statement"])
        self.assertIn("conjecture", cards["D26"]["statement"])
        self.assertIn("telemetry/apply.jsonl", cards["D27"]["statement"])
        self.assertIn("yeleo/Quine", cards["D28"]["statement"])

        # F10 exact §1.3 statement, scope_universal, testimony(no basis/certainty) + document evidence, supported, no search
        self.assertEqual(cards["F10"]["kind"], "fact")
        self.assertEqual(cards["F10"]["statement"], "dsh 指 DeepSeek Harness,DeepSeek 开源的 Agent 程序。")
        self.assertTrue(cards["F10"]["scope_universal"])
        self.assertEqual(cards["F10"]["confidence"], "supported")
        self.assertFalse(cards["F10"]["hearsay_only"])
        c_f10s, out_f10s, _ = run_cli(["--root", str(dogfood_root), "--json", "show", "F10"])
        self.assertEqual(c_f10s, 0)
        f10_show = json.loads(out_f10s)
        self.assertEqual(len(f10_show["searches"]), 0)
        ev_kinds = {e["kind"]: e for e in f10_show["evidence"]}
        self.assertIn("testimony", ev_kinds)
        self.assertIsNone(ev_kinds["testimony"]["basis"])
        self.assertIsNone(ev_kinds["testimony"]["certainty"])
        self.assertIn("document", ev_kinds)
        self.assertEqual(ev_kinds["document"]["uri"], "https://www.deepseek.com/harness/")
        self.assertTrue(ev_kinds["document"]["reproducible"])

        # F11 verified via live GitHub API probe
        self.assertEqual(cards["F11"]["kind"], "fact")
        self.assertTrue(cards["F11"]["scope_universal"])
        self.assertEqual(cards["F11"]["confidence"], "supported")
        self.assertGreaterEqual(cards["F11"]["evidence_counts"]["supports"], 1)

        # Q1 open question
        self.assertEqual(cards["Q1"]["kind"], "question")
        self.assertEqual(cards["Q1"]["question_status"], "open")
        self.assertEqual(cards["Q1"]["validity"], "in")
        self.assertIsNone(cards["Q1"]["confidence"])

        # 3. Verify confirmation & source.kind on T4 AI human_utterance events (G5, D20, D21, D23, D24, F10) and F11
        events = [
            json.loads(line)
            for p in sorted((get_data_dir(dogfood_root) / "events").glob("*.jsonl"))
            for line in p.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        by_sub = {
            (ev["type"], ev["subject"]): ev
            for ev in events
            if ev["type"] == "node.created" and ev["subject"] in {"G5", "D20", "D21", "D23", "D24", "F10", "F11"}
        }
        self.assertEqual(len(by_sub), 7)
        for key, ev in by_sub.items():
            if key[1] == "F11":
                self.assertEqual(ev["source"]["kind"], "conversation_summary")
                continue
            self.assertEqual(ev["source"]["kind"], "human_utterance", msg=f"wrong kind on {key}")
            conf = ev["source"].get("confirmation")
            self.assertIsInstance(conf, dict, msg=f"missing confirmation on {key}")
            self.assertTrue(conf.get("readback"), msg=f"missing readback on {key}")

        # 4. Proposed edges remain proposed
        for src, expected_dst in (("C8", "G5"), ("D25", "G1"), ("D26", "G1"), ("D27", "G1"), ("D28", "Q1")):
            c_e, out_e, _ = run_cli(["--root", str(dogfood_root), "--json", "show", src])
            self.assertEqual(c_e, 0)
            outgoing = json.loads(out_e)["edges"]["outgoing"]
            self.assertTrue(
                any(e["dst"] == expected_dst and e["state"] == "proposed" for e in outgoing),
                msg=f"expected proposed edge {src}->{expected_dst} in {outgoing}",
            )

        # 5. Offline CI parity check: rebuild_dogfood.py --check-temp --no-pyyaml --no-pypi --no-github
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "tools" / "rebuild_dogfood.py"),
                    "--dogfood-root",
                    tmp,
                    "--ops-dir",
                    str(dogfood_root / "ops"),
                    "--no-pyyaml",
                    "--no-pypi",
                    "--no-github",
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

            # Verify node/edge parity per docs/en/evaluation-plan.md (CI offline probes omit live PyYAML/PyPI/GitHub evidence on F7, F11, C6)
            _, out_tree_commit, _ = run_cli(["--root", str(dogfood_root), "--json", "tree"])
            _, out_tree_tmp, _ = run_cli(["--root", tmp, "--json", "tree"])
            # Compare every committed node's card fields cleanly
            c_q, out_q, _ = run_cli(["--root", str(dogfood_root), "--json", "questions"])
            self.assertEqual(c_q, 0)
            self.assertEqual(json.loads(out_q)["count"], 1)
            c_qt, out_qt, _ = run_cli(["--root", tmp, "--json", "questions"])
            self.assertEqual(c_qt, 0)
            self.assertEqual(json.loads(out_qt)["count"], 1)

            probe_nodes = {"F7", "F11", "C6"}
            c_l, out_l, _ = run_cli(["--root", str(dogfood_root), "--json", "tree", "--view", "layers"])
            c_lt, out_lt, _ = run_cli(["--root", tmp, "--json", "tree", "--view", "layers"])
            self.assertEqual(c_l, 0)
            self.assertEqual(c_lt, 0)
            commit_obj = json.loads(out_l)
            tmp_obj = json.loads(out_lt)
            self.assertEqual(commit_obj["layer_order"], tmp_obj["layer_order"])
            commit_ids = [n["id"] for layer in commit_obj["layers"] for n in layer["nodes"]]
            tmp_ids = [n["id"] for layer in tmp_obj["layers"] for n in layer["nodes"]]
            self.assertEqual(sorted(commit_ids), sorted(tmp_ids))
            for nid in commit_ids:
                rc1, o1, _ = run_cli(["--root", str(dogfood_root), "--json", "card", nid])
                rc2, o2, _ = run_cli(["--root", tmp, "--json", "card", nid])
                self.assertEqual(rc1, 0, msg=nid)
                self.assertEqual(rc2, 0, msg=nid)
                c1, c2 = json.loads(o1), json.loads(o2)
                for fld in (
                    "kind", "statement", "scope", "scope_universal", "question_status",
                    "answer_node", "validity", "delegated", "hearsay_only",
                    "blocked_by_open_question", "options", "under", "depends",
                ):
                    self.assertEqual(c1[fld], c2[fld], msg=f"node {nid} field {fld} mismatch")
                if nid not in probe_nodes:
                    self.assertEqual(c1["confidence"], c2["confidence"], msg=f"node {nid} confidence mismatch")
