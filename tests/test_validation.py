"""Tests for Category 1 (envelope/payload validation), 9 (kind transition), and 12 (exit codes)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests.helpers import REPO_ROOT, append_events_cli, make_event, run_cli


class TestValidationAndExitCodes(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        code, _, _ = run_cli(["--root", str(self.root), "init"])
        self.assertEqual(code, 0)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_cat1_envelope_unknown_and_missing_fields(self) -> None:
        base = make_event("node.created", "G1", {"kind": "goal", "statement": "goal 1"})
        bad_unknown = dict(base)
        bad_unknown["extra"] = 123
        code, res = append_events_cli(self.root, [bad_unknown])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "UNKNOWN_FIELD")

        bad_missing = dict(base)
        del bad_missing["source"]
        code, res = append_events_cli(self.root, [bad_missing])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "MISSING_FIELD")

        bad_actor = dict(base)
        bad_actor["actor"] = {"type": "human", "id": "u1", "rogue": "x"}
        code, res = append_events_cli(self.root, [bad_actor])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "UNKNOWN_FIELD")

        bad_source = dict(base)
        bad_source["source"] = {"kind": "human_utterance", "extra": "x"}
        code, res = append_events_cli(self.root, [bad_source])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "UNKNOWN_FIELD")

    def test_cat1_unknown_type_schema_v_and_bool_int_trap(self) -> None:
        ev_type = make_event("node.invented", "G1", {"statement": "x"})
        code, res = append_events_cli(self.root, [ev_type])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "UNKNOWN_EVENT_TYPE")

        for bad_sv in (1, 3, "2", True):
            ev_sv = make_event("node.created", "G1", {"kind": "goal", "statement": "x"}, schema_v=bad_sv)
            code, res = append_events_cli(self.root, [ev_sv])
            self.assertEqual(code, 1)
            self.assertEqual(res["code"], "UNKNOWN_SCHEMA_VERSION")

    def test_cat1_payload_unknown_missing_enums_and_dangling_causes(self) -> None:
        # Payload unknown field
        ev1 = make_event("node.created", "G1", {"kind": "goal", "statement": "x", "bogus": 1})
        code, res = append_events_cli(self.root, [ev1])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "UNKNOWN_FIELD")

        # Invalid enum
        ev2 = make_event("node.created", "G1", {"kind": "mystery", "statement": "x"})
        code, res = append_events_cli(self.root, [ev2])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "VALIDATION_ERROR")

        # Conjecture without falsifier
        ev3 = make_event("node.created", "C1", {"kind": "conjecture", "statement": "maybe"})
        code, res = append_events_cli(self.root, [ev3])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "CONJECTURE_NEEDS_FALSIFIER")

        # Dangling cause
        ev4 = make_event(
            "node.created",
            "G1",
            {"kind": "goal", "statement": "x"},
            causes=["1795564800000-deadbeef"],
        )
        code, res = append_events_cli(self.root, [ev4])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "DANGLING_CAUSE")

    def test_cat9_kind_transition_conjecture_to_fact_rules(self) -> None:
        c1 = make_event(
            "node.created",
            "C1",
            {"kind": "conjecture", "statement": "s", "falsifier": "f"},
            ts_offset_ms=1,
        )
        code, _ = append_events_cli(self.root, [c1])
        self.assertEqual(code, 0)

        # Denied when conjecture (not verified)
        rev_early = make_event(
            "node.revised",
            "C1",
            {"kind": "fact", "reason": "promote"},
            ts_offset_ms=2,
            source={"kind": "human_utterance", "quote": "approved"},
        )
        code, res = append_events_cli(self.root, [rev_early])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "KIND_TRANSITION_DENIED")

        # Add reproducible experiment + defeater_search(none_found) -> verified
        ev_exp = make_event(
            "evidence.added",
            "C1",
            {
                "evidence_id": "e1",
                "kind": "experiment",
                "method": "bench",
                "result": "supports",
                "observed_at": "2026-11-25",
                "reproducible": True,
            },
            ts_offset_ms=3,
        )
        ev_srch = make_event(
            "search.recorded",
            "C1",
            {"search_kind": "defeater_search", "outcome": "none_found", "note": "checked"},
            ts_offset_ms=4,
        )
        code, _ = append_events_cli(self.root, [ev_exp, ev_srch])
        self.assertEqual(code, 0)

        # Denied when source.quote is empty/missing
        rev_no_quote = make_event(
            "node.revised",
            "C1",
            {"kind": "fact", "reason": "promote"},
            ts_offset_ms=5,
            source={"kind": "human_utterance", "quote": "   "},
        )
        code, res = append_events_cli(self.root, [rev_no_quote])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "KIND_TRANSITION_DENIED")

        # Succeeds when verified + non-empty quote
        rev_ok = make_event(
            "node.revised",
            "C1",
            {"kind": "fact", "reason": "verified by experiment"},
            ts_offset_ms=6,
            source={"kind": "human_utterance", "quote": "Confirmed fact."},
        )
        code, _ = append_events_cli(self.root, [rev_ok])
        self.assertEqual(code, 0)

        # Disallow fact -> conjecture or any non-fact target
        rev_back = make_event(
            "node.revised",
            "C1",
            {"kind": "conjecture", "reason": "demote"},
            ts_offset_ms=7,
            source={"kind": "human_utterance", "quote": "Demote"},
        )
        code, res = append_events_cli(self.root, [rev_back])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "KIND_TRANSITION_DENIED")

    def test_cat12_exit_codes_and_single_line_no_traceback(self) -> None:
        # 1. Invalid CLI flag -> exit 2, single line, no Traceback
        proc = subprocess.run(
            [sys.executable, "-m", "quine_belief", "--bogus-flag", "doctor"],
            cwd=str(REPO_ROOT),
            env={"PYTHONPATH": str(REPO_ROOT / "src")},
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("Traceback", proc.stderr)
        self.assertEqual(len(proc.stderr.strip().splitlines()), 1)

        # 2. Uninitialized root -> exit 2, single line, no Traceback
        with tempfile.TemporaryDirectory() as empty_dir:
            code, out, err = run_cli(["--root", empty_dir, "check"])
            self.assertEqual(code, 2)
            self.assertEqual(out, "")
            self.assertNotIn("Traceback", err)
            self.assertEqual(len(err.strip().splitlines()), 1)

        # 3. Missing --file -> exit 2, single line
        code, out, err = run_cli(["--root", str(self.root), "append", "--file", str(self.root / "missing.jsonl")])
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        self.assertEqual(len(err.strip().splitlines()), 1)

        # 4. Unexpected internal exception -> exit 2, single line, no Traceback
        with patch("quine_belief.cli.main.run_doctor", side_effect=RuntimeError("boom\nsecond line")):
            code, out, err = run_cli(["--root", str(self.root), "doctor"])
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", err)
            self.assertEqual(len(err.strip().splitlines()), 1)

        # 5. Missing node -> exit 1, single line
        code, out, err = run_cli(["--root", str(self.root), "show", "NOPE"])
        self.assertEqual(code, 1)
        self.assertNotIn("Traceback", err)
        self.assertEqual(len(err.strip().splitlines()), 1)
        # JSON mode check
        code, out, err = run_cli(["--root", str(self.root), "--json", "show", "NOPE"])
        self.assertEqual(code, 1)
        parsed = json.loads(out)
        self.assertEqual(parsed["schema_version"], "2.0")
        self.assertFalse(parsed["ok"])


if __name__ == "__main__":
    unittest.main()
