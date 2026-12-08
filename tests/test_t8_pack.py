"""T8 Part 3 tests for read-only deterministic `quine pack` context recovery command."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from typing import Any

from quine_belief import CLI_SCHEMA_VERSION, __version__
from quine_belief.core.events import iter_events_sorted
from quine_belief.core.models import ReplayIssue
from quine_belief.core.store import get_data_dir
from tests.helpers import (
    REPO_ROOT,
    SRC_DIR,
    append_events_cli,
    make_event,
    run_cli,
    snapshot_tree_bytes,
)


def _init_repo(root: Path, *, lang: str = "zh") -> None:
    code, _, err = run_cli(["--root", str(root), "--lang", lang, "--json", "init"])
    if code != 0:
        raise AssertionError(f"quine init failed: {err}")


def _extract_min_budget(text: str) -> int:
    match = re.search(r"(\d+)[^\d]*$", text.strip())
    if not match:
        raise AssertionError(f"Could not extract minimum budget from message: {text!r}")
    return int(match.group(1))


class TestQuinePack(unittest.TestCase):
    def test_empty_store_without_and_with_now(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "empty_proj"
            root.mkdir()
            _init_repo(root, lang="zh")

            snap_before = snapshot_tree_bytes(root / "quine-data")

            code_j, out_j, err_j = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json"])
            self.assertEqual(code_j, 0, err_j)
            data_j = json.loads(out_j)
            self.assertTrue(data_j["ok"])
            self.assertEqual(data_j["command"], "pack")
            self.assertEqual(data_j["version"], __version__)
            self.assertEqual(data_j["project"], "empty_proj")
            self.assertIsNone(data_j["as_of"])
            self.assertEqual(data_j["stats"]["nodes"], 0)
            self.assertEqual(data_j["stats"]["edges"], 0)
            self.assertEqual(data_j["stats"]["events"], 0)
            self.assertEqual(data_j["stats"]["error_count"], 0)
            self.assertEqual(data_j["stats"]["warning_count"], 0)
            self.assertEqual(data_j["historical_provenance_warning_count"], 0)
            self.assertEqual(data_j["truncated_count"], 0)

            code_m, out_m, err_m = run_cli(["--root", str(root), "--lang", "en", "pack"])
            self.assertEqual(code_m, 0, err_m)
            self.assertIn("Project: `empty_proj`", out_m)
            self.assertIn("as_of (baseline time): `(none)`", out_m)
            self.assertIn("After reading this pack, restate the key points first before continuing work.", out_m)

            code_now, out_now, err_now = run_cli(
                ["--root", str(root), "--lang", "en", "pack", "--format", "json", "--now", "2026-12-01T00:00:00.000Z"]
            )
            self.assertEqual(code_now, 0, err_now)
            data_now = json.loads(out_now)
            self.assertEqual(data_now["as_of"], "2026-12-01T00:00:00.000Z")

            snap_after = snapshot_tree_bytes(root / "quine-data")
            self.assertEqual(snap_before, snap_after)

            # Removing .cache/ and views/ then running pack must not recreate them
            shutil.rmtree(root / "quine-data" / ".cache")
            shutil.rmtree(root / "quine-data" / "views")
            code_clean, _, err_clean = run_cli(["--root", str(root), "--lang", "zh", "pack"])
            self.assertEqual(code_clean, 0, err_clean)
            self.assertFalse((root / "quine-data" / ".cache").exists())
            self.assertFalse((root / "quine-data" / "views").exists())
            self.assertFalse((root / "quine-data" / "telemetry").exists())

    def test_invalid_cli_arguments_and_now(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "arg_proj"
            root.mkdir()
            _init_repo(root)

            for bad_argv in (
                ["--root", str(root), "--json", "pack", "--now", "not-a-ts"],
                ["--root", str(root), "--json", "pack", "--max-chars", "0"],
                ["--root", str(root), "--json", "pack", "--max-chars", "-5"],
                ["--root", str(root), "--json", "pack", "--format", "md"],
            ):
                code, out, _ = run_cli(bad_argv)
                self.assertEqual(code, 2, f"Expected exit 2 for {bad_argv}")
                err_obj = json.loads(out)
                self.assertEqual(err_obj["code"], "INVALID_ARGS")

    def test_strictly_readonly_and_byte_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "det_proj"
            root.mkdir()
            _init_repo(root)

            ev_g = make_event(
                "node.created",
                "G1",
                {"kind": "goal", "statement": "Deliver deterministic pack"},
                ts_offset_ms=1000,
                source={"kind": "human_utterance", "quote": "Build pack", "confirmation": {"same_as_quote": True}},
            )
            ev_f = make_event(
                "node.created",
                "F1",
                {"kind": "fact", "statement": "Pack reads log only"},
                ts_offset_ms=2000,
                source={"kind": "evidence", "ref": "pack-spec"},
            )
            code, res = append_events_cli(root, [ev_g, ev_f])
            self.assertEqual(code, 0, res)

            shutil.rmtree(root / "quine-data" / ".cache")
            snap_before = snapshot_tree_bytes(root / "quine-data")

            c1, m1, e1 = run_cli(["--root", str(root), "--lang", "zh", "pack"])
            c2, m2, e2 = run_cli(["--root", str(root), "--lang", "zh", "pack"])
            self.assertEqual(c1, 0, e1)
            self.assertEqual(c2, 0, e2)
            self.assertEqual(m1, m2)

            cj1, j1, ej1 = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json"])
            cj2, j2, ej2 = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json"])
            self.assertEqual(cj1, 0, ej1)
            self.assertEqual(cj2, 0, ej2)
            self.assertEqual(j1, j2)

            snap_after = snapshot_tree_bytes(root / "quine-data")
            self.assertEqual(snap_before, snap_after)
            self.assertFalse((root / "quine-data" / ".cache").exists())

            parsed = json.loads(j1)
            self.assertEqual(parsed["project"], "det_proj")
            self.assertNotIn(str(tmp), m1)
            self.assertNotIn(str(tmp), j1)
            self.assertIn(parsed["events_sha256"], m1)

    def test_now_baseline_and_check_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "now_proj"
            root.mkdir()
            _init_repo(root)

            ev_d = make_event(
                "node.created",
                "D1",
                {
                    "kind": "decision",
                    "statement": "Time-bounded review decision",
                    "review_after": "2026-11-28",
                },
                ts_offset_ms=5000,
                source={"kind": "human_utterance", "quote": "Review later", "confirmation": {"same_as_quote": True}},
            )
            code, res = append_events_cli(root, [ev_d])
            self.assertEqual(code, 0, res)

            c_def, out_def, _ = run_cli(["--root", str(root), "pack", "--format", "json"])
            self.assertEqual(c_def, 0)
            p_def = json.loads(out_def)
            self.assertEqual(p_def["as_of"], "2026-11-25T00:00:05.000Z")
            self.assertNotIn("REVIEW_DUE", p_def["stats"]["warnings_by_code"])
            self.assertFalse(p_def["decisions"][0]["review_due"])

            later = "2026-12-01T00:00:00.000Z"
            c_now, out_now, _ = run_cli(["--root", str(root), "pack", "--format", "json", "--now", later])
            self.assertEqual(c_now, 0)
            p_now = json.loads(out_now)
            self.assertEqual(p_now["as_of"], later)
            self.assertEqual(p_now["stats"]["warnings_by_code"].get("REVIEW_DUE"), 1)
            self.assertTrue(p_now["decisions"][0]["review_due"])
            self.assertTrue(any(it["code"] == "REVIEW_DUE" and it["id"] == "D1" for it in p_now["todos"]))

            c_chk, out_chk, _ = run_cli(["--root", str(root), "--json", "check", "--now", later])
            self.assertEqual(c_chk, 0)
            chk = json.loads(out_chk)
            self.assertEqual(p_now["stats"]["error_count"], chk["error_count"])
            self.assertEqual(p_now["stats"]["warning_count"], chk["warning_count"])
            self.assertEqual(p_now["stats"]["warnings_by_code"], chk["counts"]["warnings"])

    def test_decisions_filtering_badges_options_and_provenance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "dec_proj"
            root.mkdir()
            _init_repo(root)

            long_quote = "Q" * 135
            events: list[dict[str, Any]] = [
                make_event("node.created", "Q1", {"kind": "question", "statement": "Open blocker"}, ts_offset_ms=100),
                make_event("node.created", "F1", {"kind": "fact", "statement": "Upstream fact"}, ts_offset_ms=200),
                make_event(
                    "node.created",
                    "D_norm",
                    {"kind": "decision", "statement": "Initial text"},
                    ts_offset_ms=300,
                    source={"kind": "conversation_summary", "ref": "old-ref"},
                ),
                make_event(
                    "node.revised",
                    "D_norm",
                    {"statement": "Revised decision text", "reason": "clarified scope"},
                    ts_offset_ms=400,
                    source={
                        "kind": "human_utterance",
                        "quote": long_quote,
                        "confirmation": {"same_as_quote": True},
                        "ref": "important-section-ref",
                    },
                ),
                make_event("node.created", "D_conf", {"kind": "decision", "statement": "Conflicting decision"}, ts_offset_ms=500),
                make_event(
                    "edge.proposed",
                    "D_conf->contradicts->D_norm",
                    {"edge": {"src": "D_conf", "type": "contradicts", "dst": "D_norm"}, "rationale": "mutually exclusive"},
                    ts_offset_ms=600,
                ),
                make_event(
                    "edge.resolved",
                    "D_conf->contradicts->D_norm",
                    {"edge": {"src": "D_conf", "type": "contradicts", "dst": "D_norm"}, "state": "confirmed", "note": "confirmed conflict"},
                    ts_offset_ms=700,
                ),
                make_event(
                    "node.created",
                    "D_blk_del",
                    {"kind": "decision", "statement": "Blocked delegated decision"},
                    ts_offset_ms=800,
                    source={"kind": "delegated", "quote": "You decide this", "rationale": "authorized by owner", "ref": "delegation-1"},
                ),
                make_event(
                    "edge.proposed",
                    "D_blk_del->depends->Q1",
                    {"edge": {"src": "D_blk_del", "type": "depends", "dst": "Q1"}, "rationale": "blocked by Q1"},
                    ts_offset_ms=900,
                ),
                make_event(
                    "edge.resolved",
                    "D_blk_del->depends->Q1",
                    {"edge": {"src": "D_blk_del", "type": "depends", "dst": "Q1"}, "state": "confirmed", "note": "confirmed block"},
                    ts_offset_ms=1000,
                ),
                make_event("node.created", "D_nr", {"kind": "decision", "statement": "Needs review decision"}, ts_offset_ms=1100),
                make_event(
                    "edge.proposed",
                    "D_nr->depends->F1",
                    {"edge": {"src": "D_nr", "type": "depends", "dst": "F1"}, "rationale": "depends on F1"},
                    ts_offset_ms=1200,
                ),
                make_event(
                    "edge.resolved",
                    "D_nr->depends->F1",
                    {"edge": {"src": "D_nr", "type": "depends", "dst": "F1"}, "state": "confirmed", "note": "confirmed dep"},
                    ts_offset_ms=1300,
                ),
                make_event(
                    "node.revised",
                    "F1",
                    {"statement": "Updated upstream fact", "reason": "new finding"},
                    ts_offset_ms=1400,
                    source={"kind": "evidence", "ref": "rev-f1"},
                ),
                make_event("node.created", "D_opts", {"kind": "decision", "statement": "Options host", "selection": "single"}, ts_offset_ms=1500),
                make_event(
                    "option.defined",
                    "D_opts",
                    {"key": "opt_a", "summary": "Option A", "state": "reserved"},
                    ts_offset_ms=1600,
                ),
                make_event(
                    "option.defined",
                    "D_opts",
                    {"key": "opt_b", "summary": "Option B", "state": "reserved"},
                    ts_offset_ms=1700,
                ),
                make_event(
                    "option.state_set",
                    "D_opts",
                    {"key": "opt_a", "state": "chosen", "reason": "pick A"},
                    ts_offset_ms=1800,
                ),
                make_event(
                    "option.state_set",
                    "D_opts",
                    {"key": "opt_b", "state": "rejected", "reason": "slower"},
                    ts_offset_ms=1900,
                ),
                make_event("node.created", "D_out", {"kind": "decision", "statement": "Out branch decision"}, ts_offset_ms=2000),
                make_event(
                    "edge.proposed",
                    "D_out->under->D_opts[opt_b]",
                    {"edge": {"src": "D_out", "type": "under", "dst": "D_opts", "option": "opt_b"}, "rationale": "under opt_b"},
                    ts_offset_ms=2100,
                ),
                make_event(
                    "edge.resolved",
                    "D_out->under->D_opts[opt_b]",
                    {"edge": {"src": "D_out", "type": "under", "dst": "D_opts", "option": "opt_b"}, "state": "confirmed", "note": "confirmed under"},
                    ts_offset_ms=2200,
                ),
                make_event("node.created", "D_dep", {"kind": "decision", "statement": "Deprecated decision"}, ts_offset_ms=2300),
                make_event("node.deprecated", "D_dep", {"reason": "obsolete"}, ts_offset_ms=2400),
            ]
            code, res = append_events_cli(root, events)
            self.assertEqual(code, 0, res)

            cj, out_j, _ = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json"])
            self.assertEqual(cj, 0)
            p = json.loads(out_j)

            dec_map = {d["id"]: d for d in p["decisions"]}
            self.assertEqual(sorted(dec_map.keys()), ["D_blk_del", "D_conf", "D_norm", "D_nr", "D_opts"])
            self.assertNotIn("D_dep", dec_map)
            self.assertNotIn("D_out", dec_map)

            src_norm = dec_map["D_norm"]["source"]
            self.assertEqual(src_norm["kind"], "human_utterance")
            self.assertEqual(src_norm["ref"], "important-section-ref")
            self.assertTrue(src_norm.get("quote_truncated"))
            self.assertIn("[已截断]", src_norm["quote"])
            self.assertLess(len(src_norm["quote"]), len(long_quote))

            self.assertTrue(dec_map["D_conf"]["conflict"])
            self.assertTrue(dec_map["D_norm"]["conflict"])
            self.assertEqual(dec_map["D_blk_del"]["blocked_by_open_question"], ["Q1"])
            self.assertTrue(dec_map["D_blk_del"]["delegated"])
            self.assertTrue(dec_map["D_nr"]["needs_review"])
            self.assertEqual(
                {o["key"]: o["state"] for o in dec_map["D_opts"]["options"]},
                {"opt_a": "chosen", "opt_b": "rejected"},
            )

            cm, out_m, _ = run_cli(["--root", str(root), "--lang", "zh", "pack"])
            self.assertEqual(cm, 0)
            self.assertIn('ref="important-section-ref"', out_m)
            self.assertIn("opt_a=chosen", out_m)
            self.assertIn("[冲突]", out_m)
            self.assertIn("[需复核]", out_m)
            self.assertIn("[被问题阻塞:Q1]", out_m)
            self.assertIn("[已委托]", out_m)

    def test_conclusions_facts_only_and_refuted_evidence_or_defeater(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "ep_proj"
            root.mkdir()
            _init_repo(root)

            events = [
                make_event("node.created", "F_ver", {"kind": "fact", "statement": "Verified fact"}, ts_offset_ms=100),
                make_event(
                    "evidence.added",
                    "F_ver",
                    {
                        "evidence_id": "ev-fv",
                        "kind": "observation",
                        "method": "pytest",
                        "result": "supports",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=200,
                    actor={"type": "ai", "id": "verifier"},
                    source={"kind": "evidence", "ref": "ci-run-1"},
                ),
                make_event("node.created", "F_sup", {"kind": "fact", "statement": "Supported testimony fact"}, ts_offset_ms=300),
                make_event(
                    "evidence.added",
                    "F_sup",
                    {
                        "evidence_id": "ev-fs",
                        "kind": "testimony",
                        "method": "human report",
                        "result": "supports",
                        "basis": "observed_firsthand",
                        "certainty": "sure",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": False,
                    },
                    ts_offset_ms=400,
                ),
                make_event("node.created", "F_unk", {"kind": "fact", "statement": "Unsupported fact"}, ts_offset_ms=500),
                make_event(
                    "node.created",
                    "C_sup",
                    {"kind": "conjecture", "statement": "Supported conjecture not promoted", "falsifier": "benchmark fails"},
                    ts_offset_ms=600,
                ),
                make_event(
                    "evidence.added",
                    "C_sup",
                    {
                        "evidence_id": "ev-cs",
                        "kind": "experiment",
                        "method": "bench",
                        "result": "supports",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=700,
                    source={"kind": "evidence", "ref": "bench-1"},
                ),
                make_event(
                    "node.created",
                    "C_ref_ev",
                    {"kind": "conjecture", "statement": "Refuted by evidence", "falsifier": "fails threshold"},
                    ts_offset_ms=800,
                ),
                make_event(
                    "evidence.added",
                    "C_ref_ev",
                    {
                        "evidence_id": "ev-cr",
                        "kind": "observation",
                        "method": "runner",
                        "result": "refutes",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=900,
                    actor={"type": "ai", "id": "bench-bot"},
                    source={"kind": "evidence", "ref": "bench-fail"},
                ),
                make_event(
                    "node.created",
                    "C_ref_def",
                    {"kind": "conjecture", "statement": "Refuted by defeater", "falsifier": "counterexample"},
                    ts_offset_ms=1000,
                ),
                make_event(
                    "defeater.raised",
                    "C_ref_def",
                    {"defeater_id": "def-1", "statement": "Counterexample reproduced"},
                    ts_offset_ms=1100,
                ),
                make_event(
                    "defeater.resolved",
                    "C_ref_def",
                    {"defeater_id": "def-1", "resolution": "accepted", "note": "confirmed bug"},
                    ts_offset_ms=1200,
                    actor={"type": "human", "id": "author"},
                ),
            ]
            code, res = append_events_cli(root, events)
            self.assertEqual(code, 0, res)

            cj, out_j, _ = run_cli(["--root", str(root), "--lang", "en", "pack", "--format", "json"])
            self.assertEqual(cj, 0)
            p = json.loads(out_j)

            self.assertEqual([c["id"] for c in p["conclusions"]], ["F_sup", "F_ver"])
            self.assertTrue(any(t["code"] == "PROMOTABLE_CONJECTURE" and t["id"] == "C_sup" for t in p["todos"]))

            ref_map = {r["id"]: r for r in p["refuted"]}
            self.assertEqual(sorted(ref_map.keys()), ["C_ref_def", "C_ref_ev"])
            self.assertEqual(ref_map["C_ref_ev"]["refuted_by"][0]["evidence_id"], "ev-cr")
            self.assertEqual(ref_map["C_ref_ev"]["refuted_by"][0]["actor"], "ai:bench-bot")
            self.assertEqual(ref_map["C_ref_ev"]["refuted_by"][0]["source"]["ref"], "bench-fail")
            self.assertEqual(ref_map["C_ref_def"]["refuted_by"][0]["defeater_id"], "def-1")

            cm, out_m, _ = run_cli(["--root", str(root), "--lang", "en", "pack"])
            self.assertEqual(cm, 0)
            self.assertIn("ev-cr", out_m)
            self.assertIn("def-1", out_m)

    def test_refuted_markdown_no_nested_parens_or_source_brackets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "rf_fmt_proj"
            root.mkdir()
            _init_repo(root)

            events = [
                make_event(
                    "node.created",
                    "C1",
                    {"kind": "conjecture", "statement": "Hypothesis one", "falsifier": "benchmark fails"},
                    ts_offset_ms=100,
                    source={"kind": "derivation", "ref": "hyp-ref-1"},
                ),
                make_event(
                    "evidence.added",
                    "C1",
                    {
                        "evidence_id": "ev-1",
                        "kind": "observation",
                        "method": "python bench.py --mode (fast & `safe`)",
                        "result": "refutes",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=200,
                    actor={"type": "ai", "id": "tester"},
                    source={"kind": "evidence", "ref": "ev-ref-1"},
                ),
                make_event(
                    "node.created",
                    "C2",
                    {"kind": "conjecture", "statement": "Hypothesis two", "falsifier": "counterexample"},
                    ts_offset_ms=300,
                    source={"kind": "conversation_summary", "ref": "hyp-ref-2"},
                ),
                make_event(
                    "defeater.raised",
                    "C2",
                    {"defeater_id": "def-2", "statement": "Counterexample found"},
                    ts_offset_ms=400,
                ),
                make_event(
                    "defeater.resolved",
                    "C2",
                    {"defeater_id": "def-2", "resolution": "accepted", "note": "verified"},
                    ts_offset_ms=500,
                    actor={"type": "human", "id": "author"},
                    source={"kind": "human_utterance", "quote": "Confirmed", "confirmation": {"same_as_quote": True}},
                ),
            ]
            code, res = append_events_cli(root, events)
            self.assertEqual(code, 0, res)

            for lang, lbl, src_lbl, ref_src_lbl in (
                ("zh", "推翻方", "来源", "推翻方来源"),
                ("en", "refuted_by", "source", "refuter source"),
            ):
                cm, out_m, err_m = run_cli(["--root", str(root), "--lang", lang, "pack"])
                self.assertEqual(cm, 0, err_m)
                c1_line = next(ln for ln in out_m.splitlines() if ln.startswith("- **C1**"))
                c2_line = next(ln for ln in out_m.splitlines() if ln.startswith("- **C2**"))

                for ln in (c1_line, c2_line):
                    self.assertNotIn("]) [", ln)
                    self.assertNotIn(", [", ln)
                    self.assertLess(ln.index(f"[{src_lbl}:"), ln.index(f"| {lbl}:"))
                    self.assertLess(ln.index(f"| {lbl}:"), ln.index(f"[{ref_src_lbl}:"))

                self.assertIn(
                    "ev-1 [observation | actor=ai:tester] method=``python bench.py --mode (fast & `safe`)``",
                    c1_line,
                )
                self.assertIn(f'[{ref_src_lbl}: kind=evidence | ref="ev-ref-1"]', c1_line)
                self.assertIn(f"defeater def-2 [actor=human:author]: Counterexample found [{ref_src_lbl}:", c2_line)

    def test_truncation_order_json_valid_and_md_footer(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "trunc_proj"
            root.mkdir()
            _init_repo(root)

            events = [
                make_event("node.created", "G1", {"kind": "goal", "statement": "Goal alpha " + "a" * 30}, ts_offset_ms=100),
                make_event("node.created", "G2", {"kind": "goal", "statement": "Goal beta " + "b" * 30}, ts_offset_ms=200),
                make_event("node.created", "Q1", {"kind": "question", "statement": "Open question " + "q" * 30}, ts_offset_ms=300),
                make_event("node.created", "D_conf", {"kind": "decision", "statement": "Conflict D " + "c" * 30}, ts_offset_ms=400),
                make_event("node.created", "D_norm", {"kind": "decision", "statement": "Normal D " + "d" * 30}, ts_offset_ms=500),
                make_event(
                    "edge.proposed",
                    "D_conf->contradicts->G1",
                    {"edge": {"src": "D_conf", "type": "contradicts", "dst": "G1"}, "rationale": "conflict"},
                    ts_offset_ms=600,
                ),
                make_event(
                    "edge.resolved",
                    "D_conf->contradicts->G1",
                    {"edge": {"src": "D_conf", "type": "contradicts", "dst": "G1"}, "state": "confirmed", "note": "confirmed conflict"},
                    ts_offset_ms=700,
                ),
                make_event(
                    "edge.proposed",
                    "D_norm->depends->G2",
                    {"edge": {"src": "D_norm", "type": "depends", "dst": "G2"}, "rationale": "proposed dep"},
                    ts_offset_ms=800,
                ),
                make_event("node.created", "F1", {"kind": "fact", "statement": "Fact one " + "f" * 30}, ts_offset_ms=900),
                make_event(
                    "evidence.added",
                    "F1",
                    {
                        "evidence_id": "ev-f1",
                        "kind": "observation",
                        "method": "check",
                        "result": "supports",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=1000,
                ),
                make_event("node.created", "C_ref", {"kind": "conjecture", "statement": "Refuted conj " + "r" * 30, "falsifier": "fails"}, ts_offset_ms=1100),
                make_event(
                    "evidence.added",
                    "C_ref",
                    {
                        "evidence_id": "ev-cr",
                        "kind": "observation",
                        "method": "run",
                        "result": "refutes",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=1200,
                ),
                make_event("node.created", "C_prom", {"kind": "conjecture", "statement": "Promotable conj " + "p" * 30, "falsifier": "fails"}, ts_offset_ms=1300),
                make_event(
                    "evidence.added",
                    "C_prom",
                    {
                        "evidence_id": "ev-cp",
                        "kind": "observation",
                        "method": "run",
                        "result": "supports",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=1400,
                ),
            ]
            code, res = append_events_cli(root, events)
            self.assertEqual(code, 0, res)

            cm_full, out_m_full, _ = run_cli(["--root", str(root), "--lang", "zh", "pack"])
            self.assertEqual(cm_full, 0)
            self.assertNotIn("已裁剪：", out_m_full)

            cj_full, out_j_full, _ = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json"])
            self.assertEqual(cj_full, 0)
            _, err_j_small, _ = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json", "--max-chars", "1"])
            min_b = _extract_min_budget(err_j_small)

            stage_seen: list[tuple[int, int, int, int, int, int]] = []
            edge_dropped_before_error = False
            prom_dropped_before_error = False
            flagged_outlived_normal = False

            budget = len(out_j_full) - 1
            while budget >= min_b:
                cb, out_b, err_b = run_cli(
                    ["--root", str(root), "--lang", "zh", "pack", "--format", "json", "--max-chars", str(budget)]
                )
                self.assertEqual(cb, 0, err_b)
                self.assertLessEqual(len(out_b), budget)
                obj = json.loads(out_b)
                self.assertGreater(obj["truncated_count"], 0)
                self.assertEqual(obj["truncated_count"], sum(obj["truncated_by_section"].values()))
                counts = obj["section_counts"]
                stage_seen.append(
                    (
                        counts["conclusions"],
                        counts["refuted"],
                        counts["todos"],
                        counts["decisions"],
                        counts["open_questions"],
                        counts["goals"],
                    )
                )
                todo_codes = {it["code"] for it in obj["todos"]}
                if "UNRESOLVED_EDGE" not in todo_codes and "PROMOTABLE_CONJECTURE" in todo_codes and "ACTIVE_CONFLICT" in todo_codes:
                    edge_dropped_before_error = True
                if "PROMOTABLE_CONJECTURE" not in todo_codes and "ACTIVE_CONFLICT" in todo_codes:
                    prom_dropped_before_error = True
                if len(obj["decisions"]) == 1 and obj["decisions"][0]["id"] == "D_conf":
                    flagged_outlived_normal = True
                budget = len(out_b) - 1

            self.assertTrue(any(st[0] == 0 and st[5] == 2 for st in stage_seen), stage_seen)
            self.assertTrue(edge_dropped_before_error)
            self.assertTrue(prom_dropped_before_error)
            self.assertTrue(flagged_outlived_normal)

            cm_part, out_m_part, err_mp = run_cli(
                ["--root", str(root), "--lang", "zh", "pack", "--max-chars", str(len(out_m_full) - 120)]
            )
            self.assertEqual(cm_part, 0, err_mp)
            self.assertLessEqual(len(out_m_part), len(out_m_full) - 120)
            self.assertIn("已裁剪：", out_m_part)
            self.assertIn("## 0. 新会话须知", out_m_part)
            self.assertIn("## 1. 头部概览", out_m_part)

    def test_budget_too_small_and_exact_min_budget_rerun(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "budget_proj"
            root.mkdir()
            _init_repo(root)
            ev = make_event("node.created", "G1", {"kind": "goal", "statement": "Some goal"})
            code, res = append_events_cli(root, [ev])
            self.assertEqual(code, 0, res)

            for lang in ("zh", "en"):
                for extra in ([], ["--format", "json"]):
                    base = ["--root", str(root), "--lang", lang, "pack", *extra]
                    c1, out1, err1 = run_cli([*base, "--max-chars", "1"])
                    self.assertEqual(c1, 1)
                    if extra:
                        err_obj = json.loads(out1)
                        self.assertEqual(err_obj["code"], "PACK_BUDGET_TOO_SMALL")
                        min_b = _extract_min_budget(err_obj["message"])
                    else:
                        self.assertIn("PACK_BUDGET_TOO_SMALL", err1)
                        min_b = _extract_min_budget(err1)

                    c_below, _, _ = run_cli([*base, "--max-chars", str(min_b - 1)])
                    self.assertEqual(c_below, 1)

                    c_ok, out_ok, err_ok = run_cli([*base, "--max-chars", str(min_b)])
                    self.assertEqual(c_ok, 0, err_ok)
                    self.assertLessEqual(len(out_ok), min_b)

    def test_json_flag_equivalence_and_bilingual_parity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "eq_proj"
            root.mkdir()
            _init_repo(root)
            ev = make_event(
                "node.created",
                "G1",
                {"kind": "goal", "statement": "Keep bilingual parity"},
                source={"kind": "conversation_summary", "ref": "parity-ref"},
            )
            code, res = append_events_cli(root, [ev])
            self.assertEqual(code, 0, res)

            _, out_fmt, _ = run_cli(["--root", str(root), "--lang", "en", "pack", "--format", "json"])
            _, out_glb, _ = run_cli(["--root", str(root), "--lang", "en", "--json", "pack"])
            _, out_both, _ = run_cli(["--root", str(root), "--lang", "en", "--json", "pack", "--format", "json"])
            self.assertEqual(out_fmt, out_glb)
            self.assertEqual(out_fmt, out_both)

            en_obj = json.loads(out_fmt)
            self.assertEqual(en_obj["schema_version"], CLI_SCHEMA_VERSION)

            _, out_zh, _ = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json"])
            zh_obj = json.loads(out_zh)
            self.assertEqual(sorted(en_obj.keys()), sorted(zh_obj.keys()))
            self.assertEqual(en_obj["section_totals"], zh_obj["section_totals"])
            self.assertEqual(en_obj["section_counts"], zh_obj["section_counts"])
            self.assertEqual(en_obj["historical_provenance_warning_count"], 1)
            self.assertEqual(zh_obj["historical_provenance_warning_count"], 1)

            _, md_zh, _ = run_cli(["--root", str(root), "--lang", "zh", "pack"])
            _, md_en, _ = run_cli(["--root", str(root), "--lang", "en", "pack"])
            self.assertIn("**读完后先复述要点，再继续工作。**", md_zh)
            self.assertIn("**After reading this pack, restate the key points first before continuing work.**", md_en)
            self.assertIn("另有 1 条历史来源警告，用 `quine check --verbose` 查看", md_zh)
            self.assertIn("1 additional historical provenance warning(s); run `quine check --verbose` to inspect", md_en)

    def test_cp1252_console_safety_subprocess(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "cp_proj"
            root.mkdir()
            _init_repo(root)
            ev = make_event(
                "node.created",
                "G1",
                {"kind": "goal", "statement": "中文与符号测试 — “引号” ✓"},
                source={"kind": "human_utterance", "quote": "测试中文原话 — 确认", "confirmation": {"same_as_quote": True}},
            )
            code, res = append_events_cli(root, [ev])
            self.assertEqual(code, 0, res)

            env = os.environ.copy()
            env["PYTHONUTF8"] = "0"
            env["PYTHONIOENCODING"] = "cp1252"
            py_path = str(SRC_DIR)
            env["PYTHONPATH"] = f"{py_path}{os.pathsep}{env['PYTHONPATH']}" if env.get("PYTHONPATH") else py_path

            for extra in ([], ["--format", "json"]):
                proc = subprocess.run(
                    [sys.executable, "-X", "utf8=0", "-m", "quine_belief", "--root", str(root), "--lang", "zh", "pack", *extra],
                    env=env,
                    capture_output=True,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr.decode("utf-8", errors="replace"))
                self.assertNotIn(b"\r\n", proc.stdout)
                decoded = proc.stdout.decode("utf-8")
                self.assertIn("中文与符号测试", decoded)

            # Subprocess stdout length also respects --max-chars without CRLF inflation
            min_proc = subprocess.run(
                [sys.executable, "-m", "quine_belief", "--root", str(root), "--lang", "zh", "pack", "--max-chars", "1"],
                env=env,
                capture_output=True,
            )
            self.assertEqual(min_proc.returncode, 1)
            min_b = _extract_min_budget(min_proc.stderr.decode("utf-8"))
            ok_proc = subprocess.run(
                [sys.executable, "-m", "quine_belief", "--root", str(root), "--lang", "zh", "pack", "--max-chars", str(min_b)],
                env=env,
                capture_output=True,
            )
            self.assertEqual(ok_proc.returncode, 0)
            self.assertNotIn(b"\r\n", ok_proc.stdout)
            self.assertLessEqual(len(ok_proc.stdout.decode("utf-8")), min_b)

    def test_dogfood_end_to_end_and_check_parity(self) -> None:
        dogfood_root = REPO_ROOT / "dogfood"
        data_dir = get_data_dir(dogfood_root)
        log_issues: list[ReplayIssue] = []
        edge_states: dict[tuple[str, str, str, str], str] = {}
        expected_as_of: str | None = None
        for _, _, ev in iter_events_sorted(data_dir, log_issues):
            expected_as_of = str(ev["ts"])
            ev_type = ev.get("type")
            if ev_type in ("edge.proposed", "edge.resolved"):
                pl = ev.get("payload", {})
                edge = pl.get("edge", {})
                ekey = (
                    str(edge.get("src", "")),
                    str(edge.get("type", "")),
                    str(edge.get("dst", "")),
                    str(edge.get("option", "")),
                )
                edge_states[ekey] = "proposed" if ev_type == "edge.proposed" else str(pl.get("state", ""))
        self.assertEqual(log_issues, [])
        self.assertIsNotNone(expected_as_of)

        unresolved_keys = [k for k, st_val in edge_states.items() if st_val in ("proposed", "investigating")]
        expected_unresolved_total = len(unresolved_keys)
        expected_by_type = dict(sorted(Counter(k[1] for k in unresolved_keys).items()))
        expected_shown = min(expected_unresolved_total, 10)
        expected_unresolved_summary = {
            "total": expected_unresolved_total,
            "by_type": expected_by_type,
            "shown": expected_shown,
            "remaining": max(0, expected_unresolved_total - expected_shown),
            "inspect_command": "quine check --verbose",
        }

        c_pack, out_pack_j, err_j = run_cli(["--root", str(dogfood_root), "--lang", "zh", "pack", "--format", "json"])
        self.assertEqual(c_pack, 0, err_j)
        pack = json.loads(out_pack_j)

        self.assertEqual(pack["version"], __version__)
        self.assertEqual(pack["project"], "dogfood")
        self.assertEqual(pack["as_of"], expected_as_of)

        c_chk, out_chk, err_chk = run_cli(
            ["--root", str(dogfood_root), "--lang", "zh", "--json", "check", "--now", pack["as_of"]]
        )
        self.assertEqual(c_chk, 0, err_chk)
        chk = json.loads(out_chk)
        self.assertEqual(pack["stats"]["nodes"], chk["nodes"])
        self.assertEqual(pack["stats"]["edges"], chk["edges"])
        self.assertEqual(pack["stats"]["events"], chk["events"])
        self.assertEqual(pack["stats"]["error_count"], chk["error_count"])
        self.assertEqual(pack["stats"]["warning_count"], chk["warning_count"])
        self.assertEqual(pack["stats"]["errors_by_code"], chk["counts"]["errors"])
        self.assertEqual(pack["stats"]["warnings_by_code"], chk["counts"]["warnings"])
        self.assertEqual(
            pack["historical_provenance_warning_count"],
            chk["counts"]["warnings"].get("CONVERSATION_SUMMARY_SOURCE", 0)
            + chk["counts"]["warnings"].get("TESTIMONY_NO_BASIS", 0)
            + chk["counts"]["warnings"].get("NO_CONFIRMATION", 0),
        )

        ref_ids = [r["id"] for r in pack["refuted"]]
        self.assertIn("C5", ref_ids)
        c5 = next(r for r in pack["refuted"] if r["id"] == "C5")
        self.assertTrue(any(rb.get("evidence_id") == "ev-C5-1" for rb in c5["refuted_by"]))

        q_ids = [q["id"] for q in pack["open_questions"]]
        self.assertIn("Q1", q_ids)
        self.assertNotIn("Q2", q_ids)
        q1 = next(q for q in pack["open_questions"] if q["id"] == "Q1")
        self.assertIn("C8", q1["why_it_matters"])

        conc_ids = {c["id"] for c in pack["conclusions"]}
        self.assertFalse(any(cid.startswith("C") for cid in conc_ids))
        for conj_id in ("C3", "C4", "C6"):
            self.assertNotIn(conj_id, conc_ids)
            self.assertTrue(
                any(it["code"] == "PROMOTABLE_CONJECTURE" and it["id"] == conj_id for it in pack["todos"]),
                f"Expected promotable conjecture {conj_id} in todos",
            )

        self.assertEqual(pack["unresolved_edges_summary"], expected_unresolved_summary)
        self.assertEqual(expected_unresolved_total, chk["counts"]["warnings"].get("UNRESOLVED_EDGE", 0))

        # Active conjectures section (e.g., C8 now listed directly with statement/falsifier/confidence)
        conj_items = pack["active_conjectures"]
        self.assertEqual(pack["section_totals"]["active_conjectures"], len(conj_items))
        self.assertEqual(pack["section_counts"]["active_conjectures"], len(conj_items))
        conj_map = {c["id"]: c for c in conj_items}
        self.assertIn("C8", conj_map)
        c_show_c8, out_show_c8, err_show_c8 = run_cli(["--root", str(dogfood_root), "--json", "show", "C8"])
        self.assertEqual(c_show_c8, 0, err_show_c8)
        show_c8 = json.loads(out_show_c8)
        self.assertEqual(conj_map["C8"]["statement"], show_c8["statement"])
        self.assertEqual(conj_map["C8"]["falsifier"], show_c8["falsifier"])
        self.assertEqual(conj_map["C8"]["confidence"], show_c8["confidence"])

        # Referenced unlisted nodes (e.g., Q2 referenced by D30->depends->F13 rationale; C8 must NOT duplicate here)
        ref_nodes = pack["referenced_nodes"]
        self.assertEqual(pack["section_totals"]["referenced_nodes"], len(ref_nodes))
        self.assertEqual(pack["section_counts"]["referenced_nodes"], len(ref_nodes))
        ref_map = {r["id"]: r for r in ref_nodes}
        self.assertNotIn("C8", ref_map)
        self.assertIn("Q2", ref_map)
        c_show_q2, out_show_q2, err_show_q2 = run_cli(["--root", str(dogfood_root), "--json", "show", "Q2"])
        self.assertEqual(c_show_q2, 0, err_show_q2)
        show_q2 = json.loads(out_show_q2)
        self.assertEqual(
            ref_map["Q2"],
            {
                "id": "Q2",
                "kind": show_q2["kind"],
                "validity": show_q2["validity"],
                "deprecated": show_q2["deprecated"],
                "statement": show_q2["statement"],
            },
        )
        for ref_item in ref_nodes:
            c_sh, out_sh, err_sh = run_cli(["--root", str(dogfood_root), "--json", "show", ref_item["id"]])
            self.assertEqual(c_sh, 0, err_sh)
            sh = json.loads(out_sh)
            self.assertEqual(ref_item["statement"], sh["statement"])
            self.assertEqual(ref_item["kind"], sh["kind"])
            self.assertEqual(ref_item["validity"], sh["validity"])

        dec_map = {d["id"]: d for d in pack["decisions"]}
        self.assertIn("ref", dec_map["D24"]["source"])
        self.assertEqual(dec_map["D30"]["source"]["kind"], "human_utterance")
        self.assertEqual(dec_map["D30"]["source"]["quote"], "可以")
        self.assertEqual(dec_map["D30"]["source"]["confirmation_quote"], "可以")
        self.assertEqual(dec_map["D30"]["source"]["ref"], "作者对预览的回复,经第二个 AI(Claude)转述")

        c_md_zh, out_md_zh, _ = run_cli(["--root", str(dogfood_root), "--lang", "zh", "pack"])
        c_md_en, out_md_en, _ = run_cli(["--root", str(dogfood_root), "--lang", "en", "pack"])
        self.assertEqual(c_md_zh, 0)
        self.assertEqual(c_md_en, 0)
        self.assertIn(f"## 7. 活跃猜想（{len(conj_items)}/{len(conj_items)}）", out_md_zh)
        self.assertIn(f"## 7. Active Conjectures ({len(conj_items)}/{len(conj_items)})", out_md_en)
        self.assertIn(f"- **C8** [{show_c8['confidence']}]: {show_c8['statement']} | 证伪条件: {show_c8['falsifier']}", out_md_zh)
        self.assertIn(f"- **C8** [{show_c8['confidence']}]: {show_c8['statement']} | falsifier: {show_c8['falsifier']}", out_md_en)
        self.assertIn(f"## 8. 被推翻的假设（{len(pack['refuted'])}/{len(pack['refuted'])}）", out_md_zh)
        self.assertIn(f"## 8. Refuted Hypotheses ({len(pack['refuted'])}/{len(pack['refuted'])})", out_md_en)
        self.assertIn(f"## 9. 引用节点（{len(ref_nodes)}/{len(ref_nodes)}）", out_md_zh)
        self.assertIn(f"## 9. Referenced Nodes ({len(ref_nodes)}/{len(ref_nodes)})", out_md_en)
        self.assertIn(f"- 引用节点: **Q2** {show_q2['statement']} ({show_q2['kind']}, {show_q2['validity']})", out_md_zh)
        self.assertIn(f"- Referenced node: **Q2** {show_q2['statement']} ({show_q2['kind']}, {show_q2['validity']})", out_md_en)
        c5_zh = next(ln for ln in out_md_zh.splitlines() if ln.startswith("- **C5**"))
        c5_en = next(ln for ln in out_md_en.splitlines() if ln.startswith("- **C5**"))
        self.assertNotIn("]) [", c5_zh)
        self.assertNotIn("]) [", c5_en)
        self.assertIn('[来源: kind=derivation | ref="T2 task book approved by author (2026-11-25)"] | 推翻方: ev-C5-1 [observation | actor=ai:seed-builder] method=`python bench/run.py --scales 1000000 --skip-impact (T1 90370e2 baseline & P1 b0b8308 on Windows-11)` [推翻方来源:', c5_zh)
        self.assertIn('[source: kind=derivation | ref="T2 task book approved by author (2026-11-25)"] | refuted_by: ev-C5-1 [observation | actor=ai:seed-builder] method=`python bench/run.py --scales 1000000 --skip-impact (T1 90370e2 baseline & P1 b0b8308 on Windows-11)` [refuter source:', c5_en)
        self.assertNotIn("quine edges", out_pack_j)
        self.assertNotIn("quine edges", out_md_zh)
        self.assertNotIn("quine edges", out_md_en)

    def test_referenced_nodes_unlisted_sources_parity_and_first_truncation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "ref_proj"
            root.mkdir()
            _init_repo(root)

            events = [
                make_event("node.created", "G1", {"kind": "goal", "statement": "Listed goal G1"}, ts_offset_ms=100),
                make_event("node.created", "F1", {"kind": "fact", "statement": "Listed verified fact F1"}, ts_offset_ms=200),
                make_event(
                    "evidence.added",
                    "F1",
                    {
                        "evidence_id": "ev-f1",
                        "kind": "observation",
                        "method": "pytest",
                        "result": "supports",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=300,
                    source={"kind": "evidence", "ref": "ev-f1"},
                ),
                # Unlisted unverified fact F2 (should NOT false-match F20 prefix)
                make_event(
                    "node.created",
                    "F2",
                    {"kind": "fact", "statement": "Unmentioned prefix fact F2"},
                    ts_offset_ms=400,
                ),
                # Unlisted unverified fact F20 referenced in Q1.why_it_matters (Chinese adjacent text without spaces)
                make_event(
                    "node.created",
                    "F20",
                    {"kind": "fact", "statement": "Unverified fact referenced by Q1"},
                    ts_offset_ms=500,
                ),
                # Unlisted unverified fact F3 referenced by UNRESOLVED_EDGE endpoint in todos
                make_event(
                    "node.created",
                    "F3",
                    {"kind": "fact", "statement": "Endpoint unverified fact F3"},
                    ts_offset_ms=600,
                ),
                # Answered question Q2 (not in open_questions) referenced in edge rationale
                make_event("node.created", "Q2", {"kind": "question", "statement": "Answered earlier question"}, ts_offset_ms=700),
                make_event(
                    "question.answered",
                    "Q2",
                    {"answer_node": "F1", "note": "answered by F1"},
                    ts_offset_ms=800,
                    actor={"type": "human", "id": "author"},
                ),
                # Promotable conjecture C3 listed in active_conjectures & todos -> must NOT duplicate into referenced_nodes
                make_event(
                    "node.created",
                    "C3",
                    {"kind": "conjecture", "statement": "Promotable conjecture already listed", "falsifier": "fails"},
                    ts_offset_ms=900,
                ),
                make_event(
                    "evidence.added",
                    "C3",
                    {
                        "evidence_id": "ev-c3",
                        "kind": "observation",
                        "method": "check",
                        "result": "supports",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=1000,
                    source={"kind": "evidence", "ref": "ev-c3"},
                ),
                make_event(
                    "node.created",
                    "Q1",
                    {"kind": "question", "statement": "Open question Q1", "why_it_matters": "决定F20能否继续（相关 C3）"},
                    ts_offset_ms=1100,
                ),
                make_event(
                    "edge.proposed",
                    "F3->depends->G1",
                    {"edge": {"src": "F3", "type": "depends", "dst": "G1"}, "rationale": "follows after Q2 resolved"},
                    ts_offset_ms=1200,
                ),
            ]
            code, res = append_events_cli(root, events)
            self.assertEqual(code, 0, res)

            c_zh_j, out_zh_j, err_zh_j = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json"])
            c_en_j, out_en_j, err_en_j = run_cli(["--root", str(root), "--lang", "en", "pack", "--format", "json"])
            self.assertEqual(c_zh_j, 0, err_zh_j)
            self.assertEqual(c_en_j, 0, err_en_j)
            zh_obj = json.loads(out_zh_j)
            en_obj = json.loads(out_en_j)

            self.assertEqual(sorted(zh_obj.keys()), sorted(en_obj.keys()))
            self.assertEqual(zh_obj["section_totals"], en_obj["section_totals"])
            self.assertEqual(zh_obj["section_counts"], en_obj["section_counts"])
            self.assertEqual(zh_obj["referenced_nodes"], en_obj["referenced_nodes"])
            self.assertEqual([r["id"] for r in zh_obj["referenced_nodes"]], ["F3", "F20", "Q2"])
            self.assertEqual(zh_obj["section_totals"]["referenced_nodes"], 3)
            self.assertEqual(zh_obj["section_counts"]["referenced_nodes"], 3)

            for nid in ("F3", "F20", "Q2"):
                c_sh, out_sh, _ = run_cli(["--root", str(root), "--json", "show", nid])
                self.assertEqual(c_sh, 0)
                sh = json.loads(out_sh)
                item = next(r for r in zh_obj["referenced_nodes"] if r["id"] == nid)
                self.assertEqual(item["statement"], sh["statement"])
                self.assertEqual(item["kind"], sh["kind"])
                self.assertEqual(item["validity"], sh["validity"])

            c_zh_m, out_zh_m, _ = run_cli(["--root", str(root), "--lang", "zh", "pack"])
            c_en_m, out_en_m, _ = run_cli(["--root", str(root), "--lang", "en", "pack"])
            self.assertEqual(c_zh_m, 0)
            self.assertEqual(c_en_m, 0)
            self.assertIn("## 9. 引用节点（3/3）", out_zh_m)
            self.assertIn("## 9. Referenced Nodes (3/3)", out_en_m)
            self.assertIn("- 引用节点: **F3** Endpoint unverified fact F3 (fact, in)", out_zh_m)
            self.assertIn("- Referenced node: **F3** Endpoint unverified fact F3 (fact, in)", out_en_m)
            self.assertIn("- 引用节点: **F20** Unverified fact referenced by Q1 (fact, in)", out_zh_m)
            self.assertIn("- Referenced node: **Q2** Answered earlier question (question, in)", out_en_m)

            # Truncation check: referenced_nodes MUST drop before conclusions
            _, err_min, _ = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json", "--max-chars", "1"])
            min_b = _extract_min_budget(err_min)
            budget = len(out_zh_j) - 1
            saw_partial_ref_with_full_conclusions = False
            saw_zero_ref_with_full_conclusions = False
            while budget >= min_b:
                cb, out_b, err_b = run_cli(
                    ["--root", str(root), "--lang", "zh", "pack", "--format", "json", "--max-chars", str(budget)]
                )
                self.assertEqual(cb, 0, err_b)
                obj = json.loads(out_b)
                sc = obj["section_counts"]
                st_tot = obj["section_totals"]
                tb = obj["truncated_by_section"]
                self.assertEqual(obj["truncated_count"], sum(tb.values()))
                if sc["referenced_nodes"] > 0:
                    self.assertEqual(sc["conclusions"], st_tot["conclusions"])
                if 0 < sc["referenced_nodes"] < st_tot["referenced_nodes"] and sc["conclusions"] == st_tot["conclusions"]:
                    saw_partial_ref_with_full_conclusions = True
                    # Drops tail backwards: Q2 dropped first
                    self.assertEqual([r["id"] for r in obj["referenced_nodes"]], ["F3", "F20"][: sc["referenced_nodes"]])
                if sc["referenced_nodes"] == 0 and sc["conclusions"] == st_tot["conclusions"]:
                    saw_zero_ref_with_full_conclusions = True
                    self.assertEqual(tb["referenced_nodes"], 3)
                budget = len(out_b) - 1

            self.assertTrue(saw_partial_ref_with_full_conclusions)
            self.assertTrue(saw_zero_ref_with_full_conclusions)

            # Markdown truncation footer reports referenced_nodes for both zh and en
            budget_zh_md = len(out_zh_m) - 20
            c_tm_zh, out_tm_zh, _ = run_cli(
                ["--root", str(root), "--lang", "zh", "pack", "--max-chars", str(budget_zh_md)]
            )
            self.assertEqual(c_tm_zh, 0)
            self.assertIn("## 9. 引用节点（", out_tm_zh)
            self.assertIn("已裁剪：引用节点 ", out_tm_zh)

            budget_en_md = len(out_en_m) - 20
            c_tm_en, out_tm_en, _ = run_cli(
                ["--root", str(root), "--lang", "en", "pack", "--max-chars", str(budget_en_md)]
            )
            self.assertEqual(c_tm_en, 0)
            self.assertIn("## 9. Referenced Nodes (", out_tm_en)
            self.assertIn("Truncated: referenced_nodes ", out_tm_en)

    def test_active_conjectures_section_bilingual_json_and_truncation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "conj_proj"
            root.mkdir()
            _init_repo(root)

            events = [
                make_event("node.created", "G1", {"kind": "goal", "statement": "Keep core invariant"}, ts_offset_ms=100),
                make_event(
                    "node.created",
                    "C1",
                    {
                        "kind": "conjecture",
                        "statement": "Open active conjecture C1",
                        "falsifier": "fails baseline check",
                    },
                    ts_offset_ms=200,
                    source={"kind": "derivation", "ref": "c1-ref"},
                ),
                make_event(
                    "node.created",
                    "C2",
                    {
                        "kind": "conjecture",
                        "statement": "Supported active conjecture C2",
                        "falsifier": "fails benchmark run",
                    },
                    ts_offset_ms=300,
                    source={"kind": "derivation", "ref": "c2-ref"},
                ),
                make_event(
                    "evidence.added",
                    "C2",
                    {
                        "evidence_id": "ev-c2",
                        "kind": "experiment",
                        "method": "bench run",
                        "result": "supports",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=400,
                    source={"kind": "evidence", "ref": "ev-c2"},
                ),
                # Deprecated conjecture -> excluded
                make_event(
                    "node.created",
                    "C3",
                    {"kind": "conjecture", "statement": "Deprecated conjecture C3", "falsifier": "never"},
                    ts_offset_ms=500,
                ),
                make_event("node.deprecated", "C3", {"reason": "obsolete"}, ts_offset_ms=600),
                # Refuted conjecture -> goes to refuted, excluded from active_conjectures
                make_event(
                    "node.created",
                    "C4",
                    {"kind": "conjecture", "statement": "Refuted conjecture C4", "falsifier": "fails check"},
                    ts_offset_ms=700,
                ),
                make_event(
                    "evidence.added",
                    "C4",
                    {
                        "evidence_id": "ev-c4",
                        "kind": "observation",
                        "method": "obs",
                        "result": "refutes",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=800,
                ),
                # Out conjecture (confirmed depends on refuted C4) -> excluded
                make_event(
                    "node.created",
                    "C5",
                    {"kind": "conjecture", "statement": "Out conjecture C5", "falsifier": "out upstream"},
                    ts_offset_ms=900,
                ),
                make_event(
                    "edge.proposed",
                    "C5->depends->C4",
                    {"edge": {"src": "C5", "type": "depends", "dst": "C4"}, "rationale": "depends on C4"},
                    ts_offset_ms=1000,
                ),
                make_event(
                    "edge.resolved",
                    "C5->depends->C4",
                    {"edge": {"src": "C5", "type": "depends", "dst": "C4"}, "state": "confirmed", "note": "confirmed"},
                    ts_offset_ms=1100,
                ),
                # Verified fact -> in conclusions so truncation ordering can verify conclusions survive after active_conjectures
                make_event("node.created", "F1", {"kind": "fact", "statement": "Settled fact F1"}, ts_offset_ms=1200),
                make_event(
                    "evidence.added",
                    "F1",
                    {
                        "evidence_id": "ev-f1",
                        "kind": "observation",
                        "method": "check",
                        "result": "supports",
                        "observed_at": "2026-11-25T00:00:00Z",
                        "reproducible": True,
                    },
                    ts_offset_ms=1300,
                ),
            ]
            code, res = append_events_cli(root, events)
            self.assertEqual(code, 0, res)

            c_zh_j, out_zh_j, err_zh_j = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json"])
            c_en_j, out_en_j, err_en_j = run_cli(["--root", str(root), "--lang", "en", "pack", "--format", "json"])
            self.assertEqual(c_zh_j, 0, err_zh_j)
            self.assertEqual(c_en_j, 0, err_en_j)
            zh_obj = json.loads(out_zh_j)
            en_obj = json.loads(out_en_j)

            self.assertEqual(sorted(zh_obj.keys()), sorted(en_obj.keys()))
            self.assertEqual(zh_obj["section_totals"], en_obj["section_totals"])
            self.assertEqual(zh_obj["section_counts"], en_obj["section_counts"])
            self.assertEqual(zh_obj["active_conjectures"], en_obj["active_conjectures"])
            self.assertEqual([c["id"] for c in zh_obj["active_conjectures"]], ["C1", "C2"])
            self.assertEqual(zh_obj["section_totals"]["active_conjectures"], 2)
            self.assertEqual(zh_obj["section_counts"]["active_conjectures"], 2)
            self.assertEqual(zh_obj["active_conjectures"][0]["confidence"], "conjecture")
            self.assertEqual(zh_obj["active_conjectures"][0]["statement"], "Open active conjecture C1")
            self.assertEqual(zh_obj["active_conjectures"][0]["falsifier"], "fails baseline check")
            self.assertEqual(zh_obj["active_conjectures"][1]["confidence"], "supported")
            self.assertEqual(zh_obj["active_conjectures"][1]["falsifier"], "fails benchmark run")

            c_zh_m, out_zh_m, _ = run_cli(["--root", str(root), "--lang", "zh", "pack"])
            c_en_m, out_en_m, _ = run_cli(["--root", str(root), "--lang", "en", "pack"])
            self.assertEqual(c_zh_m, 0)
            self.assertEqual(c_en_m, 0)
            self.assertIn("## 7. 活跃猜想（2/2）", out_zh_m)
            self.assertIn("## 7. Active Conjectures (2/2)", out_en_m)
            self.assertIn("- **C1** [conjecture]: Open active conjecture C1 | 证伪条件: fails baseline check", out_zh_m)
            self.assertIn("- **C1** [conjecture]: Open active conjecture C1 | falsifier: fails baseline check", out_en_m)
            self.assertIn("- **C2** [supported]: Supported active conjecture C2 | 证伪条件: fails benchmark run", out_zh_m)
            self.assertIn("- **C2** [supported]: Supported active conjecture C2 | falsifier: fails benchmark run", out_en_m)

            # Truncation drops active_conjectures before conclusions and never drops silently
            _, err_min, _ = run_cli(["--root", str(root), "--lang", "zh", "pack", "--format", "json", "--max-chars", "1"])
            min_b = _extract_min_budget(err_min)
            budget = len(out_zh_j) - 1
            saw_partial = False
            saw_zero_with_conclusions = False
            while budget >= min_b:
                cb, out_b, err_b = run_cli(
                    ["--root", str(root), "--lang", "zh", "pack", "--format", "json", "--max-chars", str(budget)]
                )
                self.assertEqual(cb, 0, err_b)
                obj = json.loads(out_b)
                sc = obj["section_counts"]
                st_tot = obj["section_totals"]
                tb = obj["truncated_by_section"]
                self.assertEqual(obj["truncated_count"], sum(tb.values()))
                if sc["active_conjectures"] == 1 and sc["conclusions"] == st_tot["conclusions"]:
                    saw_partial = True
                    self.assertEqual([c["id"] for c in obj["active_conjectures"]], ["C1"])
                    self.assertEqual(tb["active_conjectures"], 1)
                if sc["active_conjectures"] == 0 and sc["conclusions"] == st_tot["conclusions"]:
                    saw_zero_with_conclusions = True
                    self.assertEqual(tb["active_conjectures"], 2)
                budget = len(out_b) - 1
            self.assertTrue(saw_partial)
            self.assertTrue(saw_zero_with_conclusions)

            c_md_trunc, out_md_trunc, _ = run_cli(
                ["--root", str(root), "--lang", "zh", "pack", "--max-chars", str(len(out_zh_m) - 40)]
            )
            self.assertEqual(c_md_trunc, 0)
            self.assertIn("已裁剪：", out_md_trunc)
            self.assertIn("活跃猜想 ", out_md_trunc)
            c_en_trunc, out_en_trunc, _ = run_cli(
                ["--root", str(root), "--lang", "en", "pack", "--max-chars", str(len(out_en_m) - 40)]
            )
            self.assertEqual(c_en_trunc, 0)
            self.assertIn("Truncated: ", out_en_trunc)
            self.assertIn("active_conjectures ", out_en_trunc)

    def test_pack_files_clean_of_privacy_and_legacy_name(self) -> None:
        legacy_name = bytes([100, 116, 114, 101, 101]).decode("ascii")
        targets = [
            REPO_ROOT / "src" / "quine_belief" / "core" / "pack.py",
            REPO_ROOT / "src" / "quine_belief" / "cli" / "main.py",
            REPO_ROOT / "src" / "quine_belief" / "cli" / "output.py",
            REPO_ROOT / "src" / "quine_belief" / "i18n" / "en.py",
            REPO_ROOT / "src" / "quine_belief" / "i18n" / "zh.py",
            Path(__file__).resolve(),
        ]
        for path in targets:
            txt = path.read_text(encoding="utf-8")
            self.assertNotIn(legacy_name, txt.lower(), f"Legacy project token found in {path}")

        scanner = REPO_ROOT / "tools" / "scan_privacy.py"
        generic_pat = REPO_ROOT / "tools" / "privacy_patterns.generic.json"
        if scanner.is_file() and generic_pat.is_file():
            proc = subprocess.run(
                [sys.executable, str(scanner), "--patterns", str(generic_pat), "--worktree-only"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
