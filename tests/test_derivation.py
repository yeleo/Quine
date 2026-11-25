"""Tests for Categories 4 (confidence), 5 (validity & cycles), 6 (conflict & impact), 7 (cards)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import append_events_cli, make_event, run_cli, snapshot_tree_bytes


class TestDerivationAndGraph(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        code, _, _ = run_cli(["--root", str(self.root), "init"])
        self.assertEqual(code, 0)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _card(self, nid: str) -> dict:
        code, out, err = run_cli(["--root", str(self.root), "--json", "card", nid])
        self.assertEqual(code, 0, msg=err)
        return json.loads(out)

    def test_cat4_confidence_levels_boundaries_and_retraction(self) -> None:
        evs = [
            make_event("node.created", "G1", {"kind": "goal", "statement": "goal"}, ts_offset_ms=1),
            make_event("node.created", "D1", {"kind": "decision", "statement": "dec"}, ts_offset_ms=2),
            make_event(
                "node.created",
                "C1",
                {"kind": "conjecture", "statement": "conj", "falsifier": "f", "scope": {"os": "linux"}},
                ts_offset_ms=3,
            ),
        ]
        self.assertEqual(append_events_cli(self.root, evs)[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])

        # goal/decision have confidence=null; conjecture starts at conjecture
        self.assertIsNone(self._card("G1")["confidence"])
        self.assertIsNone(self._card("D1")["confidence"])
        self.assertEqual(self._card("C1")["confidence"], "conjecture")

        # Scope conflict evidence does NOT move conjecture to supported
        ev_conflict = make_event(
            "evidence.added",
            "C1",
            {
                "evidence_id": "e_scope_bad",
                "kind": "experiment",
                "method": "m",
                "result": "supports",
                "scope": {"os": "windows"},
                "observed_at": "2026-11-25",
                "reproducible": True,
            },
            ts_offset_ms=4,
        )
        self.assertEqual(append_events_cli(self.root, [ev_conflict])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        self.assertEqual(self._card("C1")["confidence"], "conjecture")

        # Check warns about scope conflict
        chk_code, chk_out, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(chk_code, 0)
        self.assertIn("SCOPE_CONFLICT", [w["code"] for w in json.loads(chk_out)["warnings"]])

        # Testimony reaches supported, never verified (even with defeater_search none_found)
        ev_test = make_event(
            "evidence.added",
            "C1",
            {
                "evidence_id": "e_test",
                "kind": "testimony",
                "method": "verbal",
                "result": "supports",
                "observed_at": "2026-11-25",
                "reproducible": False,
            },
            ts_offset_ms=5,
        )
        ev_search = make_event(
            "search.recorded",
            "C1",
            {"search_kind": "defeater_search", "outcome": "none_found", "note": "none"},
            ts_offset_ms=6,
        )
        self.assertEqual(append_events_cli(self.root, [ev_test, ev_search])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        self.assertEqual(self._card("C1")["confidence"], "supported")

        # Reproducible observation -> verified (because defeater_search none_found exists)
        ev_obs = make_event(
            "evidence.added",
            "C1",
            {
                "evidence_id": "e_obs",
                "kind": "observation",
                "method": "obs",
                "result": "supports",
                "observed_at": "2026-11-25",
                "reproducible": True,
            },
            ts_offset_ms=7,
        )
        self.assertEqual(append_events_cli(self.root, [ev_obs])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        self.assertEqual(self._card("C1")["confidence"], "verified")

        # Open defeater drops verified -> supported; mitigated restores verified
        d_raise = make_event(
            "defeater.raised", "C1", {"defeater_id": "def1", "statement": "maybe edge case"}, ts_offset_ms=8
        )
        self.assertEqual(append_events_cli(self.root, [d_raise])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        self.assertEqual(self._card("C1")["confidence"], "supported")

        d_mit = make_event(
            "defeater.resolved",
            "C1",
            {"defeater_id": "def1", "resolution": "mitigated", "note": "handled"},
            ts_offset_ms=9,
        )
        self.assertEqual(append_events_cli(self.root, [d_mit])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        self.assertEqual(self._card("C1")["confidence"], "verified")

        # Retract e_obs -> downgrades back to supported; retract e_test -> downgrades to conjecture
        r1 = make_event("evidence.retracted", "C1", {"evidence_id": "e_obs", "reason": "flawed"}, ts_offset_ms=10)
        self.assertEqual(append_events_cli(self.root, [r1])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        self.assertEqual(self._card("C1")["confidence"], "supported")

        r2 = make_event("evidence.retracted", "C1", {"evidence_id": "e_test", "reason": "withdrawn"}, ts_offset_ms=11)
        self.assertEqual(append_events_cli(self.root, [r2])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        self.assertEqual(self._card("C1")["confidence"], "conjecture")

        # Accepted defeater -> refuted & permanently blocks verified even with new observation
        d_raise2 = make_event(
            "defeater.raised", "C1", {"defeater_id": "def2", "statement": "fatal flaw"}, ts_offset_ms=12
        )
        d_acc = make_event(
            "defeater.resolved",
            "C1",
            {"defeater_id": "def2", "resolution": "accepted", "note": "confirmed flaw"},
            ts_offset_ms=13,
        )
        ev_obs2 = make_event(
            "evidence.added",
            "C1",
            {
                "evidence_id": "e_obs2",
                "kind": "experiment",
                "method": "retry",
                "result": "supports",
                "observed_at": "2026-11-25",
                "reproducible": True,
            },
            ts_offset_ms=14,
        )
        self.assertEqual(append_events_cli(self.root, [d_raise2, d_acc, ev_obs2])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        c1_card = self._card("C1")
        self.assertEqual(c1_card["confidence"], "refuted")
        self.assertEqual(c1_card["validity"], "out")

    def test_cat5_validity_propagation_diamond_proposed_and_cycle_rejection(self) -> None:
        evs = [
            make_event("node.created", "A", {"kind": "fact", "statement": "A"}, ts_offset_ms=1),
            make_event("node.created", "B", {"kind": "decision", "statement": "B"}, ts_offset_ms=2),
            make_event("node.created", "C", {"kind": "decision", "statement": "C"}, ts_offset_ms=3),
            make_event("node.created", "D", {"kind": "decision", "statement": "D"}, ts_offset_ms=4),
            make_event("node.created", "P", {"kind": "decision", "statement": "P"}, ts_offset_ms=5),
            make_event("node.created", "I", {"kind": "decision", "statement": "I"}, ts_offset_ms=6),
            # Diamond: B -> A, C -> A, D -> B, D -> C
            make_event("edge.resolved", "B->depends->A", {"edge": {"src": "B", "dst": "A", "type": "depends"}, "state": "confirmed", "note": "1"}, ts_offset_ms=7),
            make_event("edge.resolved", "C->depends->A", {"edge": {"src": "C", "dst": "A", "type": "depends"}, "state": "confirmed", "note": "2"}, ts_offset_ms=8),
            make_event("edge.resolved", "D->depends->B", {"edge": {"src": "D", "dst": "B", "type": "depends"}, "state": "confirmed", "note": "3"}, ts_offset_ms=9),
            make_event("edge.resolved", "D->depends->C", {"edge": {"src": "D", "dst": "C", "type": "depends"}, "state": "confirmed", "note": "4"}, ts_offset_ms=10),
            # Proposed & investigating edges do NOT propagate validity
            make_event("edge.proposed", "P->depends->A", {"edge": {"src": "P", "dst": "A", "type": "depends"}, "rationale": "maybe"}, ts_offset_ms=11),
            make_event("edge.resolved", "I->depends->A", {"edge": {"src": "I", "dst": "A", "type": "depends"}, "state": "investigating", "note": "checking"}, ts_offset_ms=12),
        ]
        self.assertEqual(append_events_cli(self.root, evs)[0], 0)

        # Cycle attempt A -> depends -> D must be rejected!
        cyc = make_event(
            "edge.resolved",
            "A->depends->D",
            {"edge": {"src": "A", "dst": "D", "type": "depends"}, "state": "confirmed", "note": "cycle"},
            ts_offset_ms=13,
        )
        code, res = append_events_cli(self.root, [cyc])
        self.assertEqual(code, 1)
        self.assertEqual(res["code"], "CYCLE_DETECTED")

        # Refute A -> A, B, C, D become out, while P and I remain in
        ref_a = make_event(
            "evidence.added",
            "A",
            {
                "evidence_id": "e_ref",
                "kind": "experiment",
                "method": "test",
                "result": "refutes",
                "observed_at": "2026-11-25",
                "reproducible": True,
            },
            ts_offset_ms=14,
        )
        self.assertEqual(append_events_cli(self.root, [ref_a])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])

        for out_id in ("A", "B", "C", "D"):
            self.assertEqual(self._card(out_id)["validity"], "out")
        for in_id in ("P", "I"):
            self.assertEqual(self._card(in_id)["validity"], "in")

    def test_cat6_conflict_impact_and_simulate_readonly(self) -> None:
        evs = [
            make_event("node.created", "X", {"kind": "fact", "statement": "X"}, ts_offset_ms=1),
            make_event("node.created", "Y", {"kind": "fact", "statement": "Y"}, ts_offset_ms=2),
            make_event("node.created", "D_CONF", {"kind": "decision", "statement": "confirmed dep"}, ts_offset_ms=3),
            make_event("node.created", "D_PROP", {"kind": "decision", "statement": "proposed dep"}, ts_offset_ms=4),
            make_event("node.created", "D_INV", {"kind": "decision", "statement": "investigating dep"}, ts_offset_ms=5),
            make_event("evidence.added", "D_CONF", {"evidence_id": "ed1", "kind": "testimony", "method": "m", "result": "supports", "observed_at": "2026-11-25", "reproducible": False}, ts_offset_ms=6),
            make_event("edge.resolved", "D_CONF->depends->X", {"edge": {"src": "D_CONF", "dst": "X", "type": "depends"}, "state": "confirmed", "note": "c"}, ts_offset_ms=7),
            make_event("edge.proposed", "D_PROP->depends->X", {"edge": {"src": "D_PROP", "dst": "X", "type": "depends"}, "rationale": "p"}, ts_offset_ms=8),
            make_event("edge.resolved", "D_INV->depends->D_CONF", {"edge": {"src": "D_INV", "dst": "D_CONF", "type": "depends"}, "state": "investigating", "note": "i"}, ts_offset_ms=9),
            make_event("edge.resolved", "X->contradicts->Y", {"edge": {"src": "X", "dst": "Y", "type": "contradicts"}, "state": "confirmed", "note": "clash"}, ts_offset_ms=10),
        ]
        self.assertEqual(append_events_cli(self.root, evs)[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])

        # check must fail with ACTIVE_CONFLICT
        chk_code, chk_out, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(chk_code, 1)
        self.assertIn("ACTIVE_CONFLICT", [e["code"] for e in json.loads(chk_out)["errors"]])

        # Snapshot disk bytes before --simulate
        data_dir = self.root / "dtree-data"
        before = snapshot_tree_bytes(data_dir)

        imp_code, imp_out, _ = run_cli(["--root", str(self.root), "--json", "impact", "X", "--simulate", "refute"])
        self.assertEqual(imp_code, 0)
        imp = json.loads(imp_out)
        self.assertEqual([n["id"] for n in imp["will_be_out"]], ["D_CONF"])
        self.assertEqual(imp["will_be_out"][0]["evidence_count"], 1)
        self.assertEqual([n["id"] for n in imp["possible"]], ["D_INV", "D_PROP"])

        imp_dep_code, _, _ = run_cli(["--root", str(self.root), "--json", "impact", "X", "--simulate", "deprecate"])
        self.assertEqual(imp_dep_code, 0)

        after = snapshot_tree_bytes(data_dir)
        self.assertEqual(before, after)

        # Deprecate Y clears active conflict
        dep_y = make_event("node.deprecated", "Y", {"reason": "superseded"}, ts_offset_ms=11)
        self.assertEqual(append_events_cli(self.root, [dep_y])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        chk_code2, _, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(chk_code2, 0)

    def test_cat7_card_digest_upstream_propagation_and_verify(self) -> None:
        evs = [
            make_event("node.created", "U", {"kind": "fact", "statement": "upstream"}, ts_offset_ms=1),
            make_event("node.created", "D", {"kind": "decision", "statement": "downstream"}, ts_offset_ms=2),
            make_event("edge.resolved", "D->depends->U", {"edge": {"src": "D", "dst": "U", "type": "depends"}, "state": "confirmed", "note": "ok"}, ts_offset_ms=3),
        ]
        self.assertEqual(append_events_cli(self.root, evs)[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])

        old_card = self._card("D")
        old_digest = old_card["status_digest"]

        # Verify match -> 0
        c_ok, _, _ = run_cli(["--root", str(self.root), "card", "--verify", "D", old_digest])
        self.assertEqual(c_ok, 0)

        # Mutate upstream U (even without changing U validity!) -> D's status_digest must change
        ev_u = make_event(
            "evidence.added",
            "U",
            {"evidence_id": "eu1", "kind": "testimony", "method": "m", "result": "supports", "observed_at": "2026-11-25", "reproducible": False},
            ts_offset_ms=4,
        )
        self.assertEqual(append_events_cli(self.root, [ev_u])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])

        new_digest = self._card("D")["status_digest"]
        self.assertNotEqual(old_digest, new_digest)

        c_fail, _, _ = run_cli(["--root", str(self.root), "card", "--verify", "D", old_digest])
        self.assertEqual(c_fail, 1)
        c_ok2, _, _ = run_cli(["--root", str(self.root), "card", "--verify", "D", new_digest])
        self.assertEqual(c_ok2, 0)


if __name__ == "__main__":
    unittest.main()
