"""T7 tests: example quote ID rules, Rule 24 & adapters, README, and --transcript verification."""

from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, run_cli


class TestT7RulesAndTranscripts(unittest.TestCase):
    def test_t7_2_examples_no_node_ids_in_human_quotes_and_real_data_allowed(self) -> None:
        id_pat = re.compile(r"(?<![A-Za-z0-9_])[GFCDQ]\d+(?![A-Za-z0-9_])")
        ex_dir = REPO_ROOT / "docs" / "examples"
        files = sorted(ex_dir.glob("*.json"))
        self.assertEqual(len(files), 18)

        for ex_path in files:
            data = json.loads(ex_path.read_text(encoding="utf-8"))
            for idx, op in enumerate(data["ops"], start=1):
                src = op.get("source", {})
                sq = src.get("quote")
                if isinstance(sq, str):
                    self.assertIsNone(
                        id_pat.search(sq),
                        msg=f"{ex_path.name} op#{idx} source.quote contains node ID: {sq!r}",
                    )
                conf = src.get("confirmation")
                if isinstance(conf, dict) and isinstance(conf.get("quote"), str):
                    self.assertIsNone(
                        id_pat.search(conf["quote"]),
                        msg=f"{ex_path.name} op#{idx} confirmation.quote contains node ID: {conf['quote']!r}",
                    )

        # Annotations in EN & ZH dialogue-examples.md explain the examples-only boundary
        en_doc = (REPO_ROOT / "docs" / "en" / "dialogue-examples.md").read_text(encoding="utf-8")
        zh_doc = (REPO_ROOT / "docs" / "zh" / "dialogue-examples.md").read_text(encoding="utf-8")
        self.assertIn("only to examples", en_doc)
        self.assertIn("仅适用于示例", zh_doc)

        # Real data: human quotes referencing AI-numbered node IDs remain valid with zero warnings/errors
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(run_cli(["--root", str(root), "init"])[0], 0)
            ops = {
                "schema": "quine-ops/1",
                "ops": [
                    {
                        "op": "add_node",
                        "kind": "decision",
                        "statement": "Use stdlib argparse",
                        "source": {
                            "kind": "human_utterance",
                            "quote": "For D1, pick argparse",
                            "confirmation": {
                                "quote": "Confirmed, log D1",
                                "readback": "Decision D1: use stdlib argparse",
                            },
                        },
                    }
                ],
            }
            ops_file = root / "ops.json"
            ops_file.write_text(json.dumps(ops, ensure_ascii=False), encoding="utf-8", newline="\n")
            rc_p, out_p, err_p = run_cli(
                ["--root", str(root), "--json", "apply", "--file", str(ops_file), "--actor-type", "ai", "--actor-id", "a"]
            )
            self.assertEqual(rc_p, 0, msg=f"{out_p} {err_p}")
            digest = json.loads(out_p)["digest"]
            rc_c, out_c, err_c = run_cli(
                [
                    "--root", str(root), "--json", "apply", "--file", str(ops_file),
                    "--actor-type", "ai", "--actor-id", "a", "--commit", "--expect-digest", digest,
                ]
            )
            self.assertEqual(rc_c, 0, msg=f"{out_c} {err_c}")
            rc_chk, out_chk, _ = run_cli(["--root", str(root), "--json", "check"])
            self.assertEqual(rc_chk, 0)
            self.assertEqual(json.loads(out_chk)["warning_count"], 0)
