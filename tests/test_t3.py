"""Tests for T3: dogfood provenance whitelist, D10/D11 checks, and dependency views (why, tree --from, tree --view layers)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, append_events_cli, make_event, run_cli, snapshot_tree_bytes

AUTHOR_CONFIRMED_CONVERSATION_NODES = frozenset(
    {
        "G1",
        "G2",
        "G3",
        "G4",
        "F1",
        "F2",
        "F3",
        "F4",
        "F5",
        "F6",
        "F7",
        "C1",
        "C2",
        "C3",
        "C4",
        "C6",
        "D1",
        "D2",
        "D3",
        "D4",
        "D5",
        "D6",
        "D7",
        "D8",
        "D9",
        "D10",
        "D11",
        "D12",
        "D13",
        "D14",
        # T5 task book author-approved nodes (2026-11-28)
        "D25",
        "D26",
        "D27",
        "D28",
        "F11",
        "Q1",
    }
)


class TestT3DogfoodAndViews(unittest.TestCase):
    def test_dogfood_d10_d11_and_conversation_summary_whitelist(self) -> None:
        dogfood_root = REPO_ROOT / "dogfood"
        events_dir = dogfood_root / "quine-data" / "events"
        events: list[dict] = []
        for path in sorted(events_dir.glob("*.jsonl")):
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    events.append(json.loads(line))

        self.assertGreater(len(events), 0)

        # Explicit whitelist check: no node outside AUTHOR_CONFIRMED_CONVERSATION_NODES may have conversation_summary
        # and no event may claim human_utterance without verbatim author quote from dialogue.
        d5_d15_expected_summary = {
            "kind": "conversation_summary",
            "ref": "T2/T3 task book relayed by author, 2026-11-25",
        }
        for ev in events:
            src = ev.get("source", {})
            subj = ev["subject"]
            if ev["type"] == "option.defined" and subj == "D5":
                self.assertEqual(src, d5_d15_expected_summary)
                continue
            if ev["type"] == "edge.resolved" and subj == "D15->under->D5[3.12]":
                self.assertEqual(src, d5_d15_expected_summary)
                continue
            if src.get("kind") == "conversation_summary":
                if ev["type"] == "node.created":
                    self.assertIn(
                        subj,
                        AUTHOR_CONFIRMED_CONVERSATION_NODES,
                        msg=f"Unauthorized conversation_summary on node.created {subj}",
                    )
                elif ev["type"] in ("node.revised", "option.defined", "option.state_set"):
                    self.fail(f"Unexpected conversation_summary on {ev['type']} for {subj}")
                elif ev["type"] == "edge.resolved":
                    edge_src = ev["payload"]["edge"]["src"]
                    self.assertIn(
                        edge_src,
                        AUTHOR_CONFIRMED_CONVERSATION_NODES,
                        msg=f"Unauthorized conversation_summary on edge {subj}",
                    )
                elif ev["type"] == "evidence.added":
                    self.assertIn(
                        subj,
                        AUTHOR_CONFIRMED_CONVERSATION_NODES,
                        msg=f"Unauthorized conversation_summary on evidence for {subj}",
                    )

        # Check D10 & D11 exist with required keywords
        for nid, kw in (("D10", "ERROR"), ("D11", "testimony")):
            c, out, err = run_cli(["--root", str(dogfood_root), "--json", "show", nid])
            self.assertEqual(c, 0, msg=err)
            data = json.loads(out)
            self.assertIn(kw, data["statement"])

        # Check D12, D13 (depends F7, C6), D14, F6 (no search.recorded), F7, C6
        c_d13, out_d13, _ = run_cli(["--root", str(dogfood_root), "--json", "card", "D13"])
        self.assertEqual(c_d13, 0)
        d13 = json.loads(out_d13)
        self.assertEqual({d["id"] for d in d13["depends"]}, {"F7", "C6"})

        f6_searches = [ev for ev in events if ev["type"] == "search.recorded" and ev["subject"] == "F6"]
        self.assertEqual(f6_searches, [])

        c_f7, out_f7, _ = run_cli(["--root", str(dogfood_root), "--json", "show", "F7"])
        self.assertEqual(c_f7, 0)
        f7 = json.loads(out_f7)
        self.assertEqual([e["kind"] for e in f7["evidence"]], ["document", "experiment"])
        self.assertEqual(f7["confidence"], "supported")

        c_c6, out_c6, _ = run_cli(["--root", str(dogfood_root), "--json", "show", "C6"])
        self.assertEqual(c_c6, 0)
        c6 = json.loads(out_c6)
        self.assertEqual(c6["evidence"][0]["kind"], "experiment")
        self.assertEqual(c6["evidence"][0]["result"], "supports")
        self.assertIn("quine-web", c6["evidence"][0].get("note") or "")

        # Check T2-derived nodes D16..D19, F8, F9, C7, D15 exist and do NOT use conversation_summary
        created_by_subj = {ev["subject"]: ev for ev in events if ev["type"] == "node.created"}
        for nid in ("D15", "D16", "D17", "D18", "D19", "F8", "F9", "C5", "C7"):
            self.assertIn(nid, created_by_subj)
            self.assertNotEqual(created_by_subj[nid]["source"]["kind"], "conversation_summary")
        for did in ("D16", "D17", "D18", "D19"):
            self.assertEqual(
                created_by_subj[did]["source"],
                {"kind": "derivation", "ref": "T2 task book approved by author (2026-11-25)"},
            )

        c_d15, out_d15, _ = run_cli(["--root", str(dogfood_root), "--json", "card", "D15"])
        self.assertEqual(c_d15, 0)
        d15 = json.loads(out_d15)
        self.assertIn("3.12", d15["statement"])
        self.assertIn("3.15", d15["statement"])
        self.assertEqual(d15["under"]["decision_id"], "D5")
        self.assertEqual(d15["under"]["option"], "3.12")

    def test_why_out_chain_and_json_structure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(run_cli(["--root", str(root), "init"])[0], 0)
            evs = [
                make_event("node.created", "F5", {"kind": "fact", "statement": "Python 3.10 EOL"}, ts_offset_ms=1),
                make_event("node.created", "D9", {"kind": "decision", "statement": "External python"}, ts_offset_ms=2),
                make_event("node.created", "D5", {"kind": "decision", "statement": "Min Python 3.12"}, ts_offset_ms=3),
                make_event("option.defined", "D5", {"key": "3.12", "summary": "3.12", "state": "chosen"}, ts_offset_ms=4),
                make_event("node.created", "D15", {"kind": "decision", "statement": "CI 3.12-3.15"}, ts_offset_ms=5),
                make_event(
                    "edge.resolved",
                    "D5->depends->F5",
                    {"edge": {"src": "D5", "dst": "F5", "type": "depends"}, "state": "confirmed", "note": "n"},
                    ts_offset_ms=6,
                ),
                make_event(
                    "edge.resolved",
                    "D5->depends->D9",
                    {"edge": {"src": "D5", "dst": "D9", "type": "depends"}, "state": "confirmed", "note": "n"},
                    ts_offset_ms=7,
                ),
                make_event(
                    "edge.resolved",
                    "D15->under->D5[3.12]",
                    {"edge": {"src": "D15", "dst": "D5", "type": "under", "option": "3.12"}, "state": "confirmed", "note": "n"},
                    ts_offset_ms=8,
                ),
            ]
            self.assertEqual(append_events_cli(root, evs)[0], 0)
            self.assertEqual(run_cli(["--root", str(root), "rebuild"])[0], 0)

            # Before refutation: why D5 reports in
            c_ok, out_ok, _ = run_cli(["--root", str(root), "--json", "--lang", "zh", "why", "D5"])
            self.assertEqual(c_ok, 0)
            j_ok = json.loads(out_ok)
            self.assertEqual(j_ok["schema_version"], "2.0")
            self.assertEqual(j_ok["command"], "why")
            self.assertEqual(j_ok["validity"], "in")
            self.assertEqual(j_ok["out_causes"], [])
            self.assertIn("in", j_ok["conclusion"])

            # Refute F5 -> why D5 and why D15 mark out nodes and explain root cause
            ref_ev = make_event(
                "evidence.added",
                "F5",
                {
                    "evidence_id": "e_ref",
                    "kind": "experiment",
                    "method": "check",
                    "result": "refutes",
                    "observed_at": "2026-11-25",
                    "reproducible": True,
                },
                ts_offset_ms=9,
            )
            self.assertEqual(append_events_cli(root, [ref_ev])[0], 0)

            snap_before = snapshot_tree_bytes(root / "quine-data")

            c_w, out_w, _ = run_cli(["--root", str(root), "--json", "--lang", "zh", "why", "D5"])
            self.assertEqual(c_w, 0)
            jw = json.loads(out_w)
            self.assertEqual(jw["schema_version"], "2.0")
            self.assertEqual(jw["validity"], "out")
            self.assertEqual(jw["out_causes"][0]["node_id"], "F5")
            self.assertEqual(jw["out_causes"][0]["reason"], "refuted")
            self.assertEqual(jw["out_causes"][0]["chain"], "D5 ← F5(refuted)")
            self.assertIn("D5 现为 out", jw["conclusion"])
            self.assertIn("F5 refuted", jw["conclusion"])

            c_wh, out_wh, _ = run_cli(["--root", str(root), "--lang", "zh", "why", "D5"])
            self.assertEqual(c_wh, 0)
            self.assertIn("OUT (refuted)", out_wh)
            self.assertIn("D5 现为 out", out_wh)

            c_w15, out_w15, _ = run_cli(["--root", str(root), "--json", "--lang", "en", "why", "D15"])
            self.assertEqual(c_w15, 0)
            jw15 = json.loads(out_w15)
            self.assertEqual(jw15["validity"], "out")
            self.assertEqual(jw15["out_causes"][0]["node_id"], "F5")
            self.assertIn("D15 is currently out", jw15["conclusion"])

            # Missing node -> exit 1
            c_miss, _, _ = run_cli(["--root", str(root), "why", "NOPE"])
            self.assertEqual(c_miss, 1)

            self.assertEqual(snap_before, snapshot_tree_bytes(root / "quine-data"))

    def test_tree_directed_up_down_duplicate_folding_layers_and_cycle_termination(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(run_cli(["--root", str(root), "init"])[0], 0)
            evs = [
                make_event("node.created", "G1", {"kind": "goal", "statement": "top goal"}, ts_offset_ms=1),
                make_event("node.created", "F0", {"kind": "fact", "statement": "base fact"}, ts_offset_ms=2),
                make_event("node.created", "F1", {"kind": "fact", "statement": "mid fact 1"}, ts_offset_ms=3),
                make_event("node.created", "F2", {"kind": "fact", "statement": "mid fact 2"}, ts_offset_ms=4),
                make_event("node.created", "D1", {"kind": "decision", "statement": "diamond dec"}, ts_offset_ms=5),
                make_event("option.defined", "D1", {"key": "k1", "summary": "opt 1", "state": "chosen"}, ts_offset_ms=6),
                make_event("node.created", "C1", {"kind": "conjecture", "statement": "child conj", "falsifier": "f"}, ts_offset_ms=7),
                # Diamond: D1 -> F1 -> F0, D1 -> F2 -> F0; plus C1 -> under -> D1[k1], G1 -> depends -> D1
                make_event("edge.resolved", "F1->depends->F0", {"edge": {"src": "F1", "dst": "F0", "type": "depends"}, "state": "confirmed", "note": "n"}, ts_offset_ms=8),
                make_event("edge.resolved", "F2->depends->F0", {"edge": {"src": "F2", "dst": "F0", "type": "depends"}, "state": "confirmed", "note": "n"}, ts_offset_ms=9),
                make_event("edge.resolved", "D1->depends->F1", {"edge": {"src": "D1", "dst": "F1", "type": "depends"}, "state": "confirmed", "note": "n"}, ts_offset_ms=10),
                make_event("edge.resolved", "D1->depends->F2", {"edge": {"src": "D1", "dst": "F2", "type": "depends"}, "state": "confirmed", "note": "n"}, ts_offset_ms=11),
                make_event("edge.resolved", "C1->under->D1[k1]", {"edge": {"src": "C1", "dst": "D1", "type": "under", "option": "k1"}, "state": "confirmed", "note": "n"}, ts_offset_ms=12),
                make_event("edge.resolved", "G1->depends->D1", {"edge": {"src": "G1", "dst": "D1", "type": "depends"}, "state": "confirmed", "note": "n"}, ts_offset_ms=13),
            ]
            self.assertEqual(append_events_cli(root, evs)[0], 0)
            self.assertEqual(run_cli(["--root", str(root), "rebuild"])[0], 0)

            snap_before = snapshot_tree_bytes(root / "quine-data")

            # 1. Direction down from F0: D1 appears under F1 (expanded with C1 and G1) and under F2 (folded with see_above=True)
            c_down, out_down, err_down = run_cli(["--root", str(root), "--json", "tree", "--from", "F0", "--direction", "down"])
            self.assertEqual(c_down, 0, msg=err_down)
            jd = json.loads(out_down)
            self.assertEqual(jd["schema_version"], "2.0")
            self.assertEqual(jd["command"], "tree")
            self.assertEqual(jd["view"], "directed")
            self.assertEqual(jd["direction"], "down")
            self.assertEqual(jd["root_id"], "F0")
            f1_node, f2_node = jd["root"]["children"]
            self.assertEqual(f1_node["id"], "F1")
            self.assertEqual(f2_node["id"], "F2")
            d1_first = f1_node["children"][0]
            d1_second = f2_node["children"][0]
            self.assertEqual(d1_first["id"], "D1")
            self.assertFalse(d1_first["see_above"])
            self.assertEqual([ch["id"] for ch in d1_first["children"]], ["C1", "G1"])
            self.assertEqual(d1_second["id"], "D1")
            self.assertTrue(d1_second["see_above"])
            self.assertEqual(d1_second["children"], [])

            c_down_h, out_down_h, _ = run_cli(["--root", str(root), "tree", "--from", "F0", "--direction", "down"])
            self.assertEqual(c_down_h, 0)
            self.assertIn("(see above)", out_down_h)
            self.assertEqual(out_down_h.count("[D1]"), 2)
            self.assertEqual(out_down_h.count("[C1]"), 1)

            # 2. Direction up from C1: C1 -> D1 -> F1/F2 -> F0 (F0 folded under F2)
            c_up, out_up, _ = run_cli(["--root", str(root), "--json", "tree", "--from", "C1", "--direction", "up"])
            self.assertEqual(c_up, 0)
            ju = json.loads(out_up)
            self.assertEqual(ju["schema_version"], "2.0")
            self.assertEqual(ju["direction"], "up")
            d1_up = ju["root"]["children"][0]
            self.assertEqual(d1_up["id"], "D1")
            f0_first = d1_up["children"][0]["children"][0]
            f0_second = d1_up["children"][1]["children"][0]
            self.assertFalse(f0_first["see_above"])
            self.assertTrue(f0_second["see_above"])
            self.assertEqual(f0_second["children"], [])

            # 3. Layers view: goal -> decision -> question -> conjecture -> fact
            c_lay, out_lay, _ = run_cli(["--root", str(root), "--json", "tree", "--view", "layers"])
            self.assertEqual(c_lay, 0)
            jl = json.loads(out_lay)
            self.assertEqual(jl["schema_version"], "2.0")
            self.assertEqual(jl["view"], "layers")
            self.assertEqual(jl["layer_order"], ["goal", "decision", "question", "conjecture", "fact"])
            self.assertEqual([layer["kind"] for layer in jl["layers"]], ["goal", "decision", "question", "conjecture", "fact"])
            by_kind = {layer["kind"]: layer["nodes"] for layer in jl["layers"]}
            self.assertEqual(by_kind["goal"][0]["dependencies"], ["D1"])
            self.assertEqual(by_kind["decision"][0]["dependencies"], ["F1", "F2"])
            self.assertEqual(by_kind["conjecture"][0]["dependencies"], ["D1"])
            self.assertEqual(by_kind["conjecture"][0]["under"]["decision_id"], "D1")

            c_lay_h, out_lay_h, _ = run_cli(["--root", str(root), "tree", "--view", "layers"])
            self.assertEqual(c_lay_h, 0)
            self.assertIn("[C1] conjecture/in", out_lay_h)
            self.assertIn("| deps: D1[k1]", out_lay_h)

            # Invalid combinations & --root / --from separation -> exit 2
            self.assertEqual(run_cli(["--root", str(root), "tree", "--direction", "up"])[0], 2)
            self.assertEqual(run_cli(["--root", str(root), "tree", "--from", "D1"])[0], 2)
            self.assertEqual(run_cli(["--root", str(root), "tree", "--view", "layers", "--from", "D1"])[0], 2)
            self.assertEqual(run_cli(["tree", "--root", "F0", "--direction", "down"])[0], 2)

            # Strictly read-only
            self.assertEqual(snap_before, snapshot_tree_bytes(root / "quine-data"))

            # 4. Manual cycle in log still terminates cleanly in why and tree --from
            log_path = root / "quine-data" / "events" / "2026-11.jsonl"
            manual_cycle = make_event(
                "edge.resolved",
                "F0->depends->G1",
                {"edge": {"src": "F0", "dst": "G1", "type": "depends"}, "state": "confirmed", "note": "manual cycle"},
                ts_offset_ms=50,
            )
            with log_path.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(manual_cycle, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")

            c_cyc_why, out_cyc_why, _ = run_cli(["--root", str(root), "--json", "why", "G1"])
            self.assertEqual(c_cyc_why, 0)
            self.assertEqual(json.loads(out_cyc_why)["id"], "G1")

            c_cyc_tree, out_cyc_tree, _ = run_cli(["--root", str(root), "--json", "tree", "--from", "G1", "--direction", "up"])
            self.assertEqual(c_cyc_tree, 0)
            self.assertEqual(json.loads(out_cyc_tree)["root_id"], "G1")


if __name__ == "__main__":
    unittest.main()
