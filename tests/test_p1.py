"""Tests for P1 features: options & subtrees, needs_review, tree command, human-gated validation."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import append_events_cli, make_event, run_cli, snapshot_tree_bytes
from tests.test_projection_cli_seed import _dump_db_tables


class TestP1OptionsTreeReviewAndGates(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.assertEqual(run_cli(["--root", str(self.root), "init"])[0], 0)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _card(self, nid: str) -> dict:
        code, out, err = run_cli(["--root", str(self.root), "--json", "card", nid])
        self.assertEqual(code, 0, msg=err)
        return json.loads(out)

    def _show(self, nid: str, *, now: str | None = None) -> dict:
        args = ["--root", str(self.root), "--json", "show", nid]
        if now:
            args.extend(["--now", now])
        code, out, err = run_cli(args)
        self.assertEqual(code, 0, msg=err)
        return json.loads(out)

    def test_options_rules_single_multi_rejected_reopen_and_bool_key(self) -> None:
        d_single = make_event(
            "node.created",
            "D_S",
            {"kind": "decision", "statement": "choose python", "selection": "single", "revisit_if": "EOL"},
            ts_offset_ms=1,
        )
        d_multi = make_event(
            "node.created",
            "D_M",
            {"kind": "decision", "statement": "choose backends", "selection": "multi"},
            ts_offset_ms=2,
        )
        f_node = make_event("node.created", "F1", {"kind": "fact", "statement": "fact"}, ts_offset_ms=3)
        self.assertEqual(append_events_cli(self.root, [d_single, d_multi, f_node])[0], 0)

        # Boolean option key must be rejected (YAML 1.1 trap)
        bad_bool = make_event(
            "option.defined",
            "D_S",
            {"key": True, "summary": "bool", "state": "chosen"},
            ts_offset_ms=4,
        )
        c, res = append_events_cli(self.root, [bad_bool])
        self.assertEqual(c, 1)
        self.assertEqual(res["code"], "VALIDATION_ERROR")

        # state=rejected without reason_rejected must be rejected
        bad_rej = make_event(
            "option.defined",
            "D_S",
            {"key": "3.10", "summary": "old", "state": "rejected"},
            ts_offset_ms=5,
        )
        c, res = append_events_cli(self.root, [bad_rej])
        self.assertEqual(c, 1)
        self.assertEqual(res["code"], "REASON_REJECTED_REQUIRED")

        # Option on non-decision must be rejected
        bad_non_dec = make_event(
            "option.defined",
            "F1",
            {"key": "a", "summary": "s", "state": "reserved"},
            ts_offset_ms=6,
        )
        c, res = append_events_cli(self.root, [bad_non_dec])
        self.assertEqual(c, 1)
        self.assertEqual(res["code"], "OPTION_ON_NON_DECISION")

        # Valid option definitions (0 chosen initially allowed, 1 chosen allowed)
        ok_defs = [
            make_event(
                "option.defined",
                "D_S",
                {"key": "3.10", "summary": "py 3.10", "state": "rejected", "reason_rejected": "EOL"},
                ts_offset_ms=7,
            ),
            make_event(
                "option.defined",
                "D_S",
                {"key": "3.12", "summary": "py 3.12", "state": "chosen"},
                ts_offset_ms=8,
            ),
            make_event(
                "option.defined",
                "D_M",
                {"key": "fts5", "summary": "fts5", "state": "chosen"},
                ts_offset_ms=9,
            ),
            make_event(
                "option.defined",
                "D_M",
                {"key": "like", "summary": "like", "state": "chosen"},
                ts_offset_ms=10,
            ),
        ]
        self.assertEqual(append_events_cli(self.root, ok_defs)[0], 0)

        # Single selection rejects second chosen
        bad_second = make_event(
            "option.defined",
            "D_S",
            {"key": "3.13", "summary": "py 3.13", "state": "chosen"},
            ts_offset_ms=11,
        )
        c, res = append_events_cli(self.root, [bad_second])
        self.assertEqual(c, 1)
        self.assertEqual(res["code"], "OPTION_SINGLE_CONFLICT")

        # rejected -> chosen without reopen_reason must fail
        # First unchoose 3.12 so single cardinality isn't the blocker
        unchoose_312 = make_event(
            "option.state_set",
            "D_S",
            {"key": "3.12", "state": "reserved", "reason": "testing"},
            ts_offset_ms=12,
        )
        self.assertEqual(append_events_cli(self.root, [unchoose_312])[0], 0)

        reopen_no_reason = make_event(
            "option.state_set",
            "D_S",
            {"key": "3.10", "state": "chosen", "reason": "try again"},
            ts_offset_ms=13,
        )
        c, res = append_events_cli(self.root, [reopen_no_reason])
        self.assertEqual(c, 1)
        self.assertEqual(res["code"], "REOPEN_REASON_REQUIRED")

        reopen_ok = make_event(
            "option.state_set",
            "D_S",
            {"key": "3.10", "state": "chosen", "reason": "legacy target", "reopen_reason": "customer req"},
            ts_offset_ms=14,
        )
        self.assertEqual(append_events_cli(self.root, [reopen_ok])[0], 0)

        run_cli(["--root", str(self.root), "rebuild"])
        card_ds = self._card("D_S")
        self.assertEqual({o["key"]: o["state"] for o in card_ds["options"]}, {"3.10": "chosen", "3.12": "reserved"})
        show_ds = self._show("D_S")
        self.assertEqual(show_ds["selection"], "single")
        self.assertEqual(show_ds["revisit_if"], "EOL")

    def test_under_edges_subtree_invalidation_reattach_and_mixed_cycle(self) -> None:
        evs = [
            make_event("node.created", "D5", {"kind": "decision", "statement": "min python"}, ts_offset_ms=1),
            make_event("option.defined", "D5", {"key": "3.10", "summary": "3.10", "state": "rejected", "reason_rejected": "EOL"}, ts_offset_ms=2),
            make_event("option.defined", "D5", {"key": "3.12", "summary": "3.12", "state": "chosen"}, ts_offset_ms=3),
            make_event("node.created", "D15", {"kind": "decision", "statement": "CI matrix"}, ts_offset_ms=4),
            make_event("node.created", "G1", {"kind": "goal", "statement": "fast CI"}, ts_offset_ms=5),
            make_event(
                "edge.resolved",
                "D15->under->D5[3.12]",
                {"edge": {"src": "D15", "dst": "D5", "type": "under", "option": "3.12"}, "state": "confirmed", "note": "child"},
                ts_offset_ms=6,
            ),
            make_event(
                "edge.resolved",
                "G1->depends->D15",
                {"edge": {"src": "G1", "dst": "D15", "type": "depends"}, "state": "confirmed", "note": "dep"},
                ts_offset_ms=7,
            ),
        ]
        self.assertEqual(append_events_cli(self.root, evs)[0], 0)

        # Second confirmed under edge on D15 without rejecting old one must fail
        dup_under = make_event(
            "edge.resolved",
            "D15->under->D5[3.10]",
            {"edge": {"src": "D15", "dst": "D5", "type": "under", "option": "3.10"}, "state": "confirmed", "note": "dup"},
            ts_offset_ms=8,
        )
        c, res = append_events_cli(self.root, [dup_under])
        self.assertEqual(c, 1)
        self.assertEqual(res["code"], "MULTIPLE_CONFIRMED_UNDER")

        # Mixed under + depends cycle (D5 -> depends -> G1, while G1 -> depends -> D15 -> under -> D5) must fail
        cyc = make_event(
            "edge.resolved",
            "D5->depends->G1",
            {"edge": {"src": "D5", "dst": "G1", "type": "depends"}, "state": "confirmed", "note": "cycle"},
            ts_offset_ms=9,
        )
        c, res = append_events_cli(self.root, [cyc])
        self.assertEqual(c, 1)
        self.assertEqual(res["code"], "CYCLE_DETECTED")

        # Flip D5 option 3.12 -> rejected: whole subtree (D15 and G1) becomes out!
        flip = make_event(
            "option.state_set",
            "D5",
            {"key": "3.12", "state": "rejected", "reason": "flip"},
            ts_offset_ms=10,
        )
        self.assertEqual(append_events_cli(self.root, [flip])[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        self.assertEqual(self._card("D15")["validity"], "out")
        self.assertEqual(self._card("G1")["validity"], "out")

        chk_c, chk_out, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(chk_c, 1)
        errs = {e["subject"]: e for e in json.loads(chk_out)["errors"] if e["code"] == "NODE_OUT_UNRESOLVED"}
        self.assertEqual(set(errs.keys()), {"D15", "G1"})
        self.assertIn("D5[3.12:rejected]", errs["D15"]["details"]["chain"])
        self.assertIn("D5[3.12:rejected]", errs["G1"]["details"]["chain"])

        # Re-attach D15 under a valid chosen option (3.10 reopened to chosen) -> subtree restored!
        reattach = [
            make_event(
                "option.state_set",
                "D5",
                {"key": "3.10", "state": "chosen", "reason": "fallback", "reopen_reason": "need LTS"},
                ts_offset_ms=11,
            ),
            make_event(
                "edge.resolved",
                "D15->under->D5[3.12]",
                {"edge": {"src": "D15", "dst": "D5", "type": "under", "option": "3.12"}, "state": "rejected", "note": "move"},
                ts_offset_ms=12,
            ),
            make_event(
                "edge.resolved",
                "D15->under->D5[3.10]",
                {"edge": {"src": "D15", "dst": "D5", "type": "under", "option": "3.10"}, "state": "confirmed", "note": "reattached"},
                ts_offset_ms=13,
            ),
        ]
        self.assertEqual(append_events_cli(self.root, reattach)[0], 0)
        run_cli(["--root", str(self.root), "rebuild"])
        self.assertEqual(self._card("D15")["validity"], "in")
        self.assertEqual(self._card("G1")["validity"], "in")
        self.assertEqual(self._card("D15")["under"]["option"], "3.10")

        # Reaffirm D15 and G1 -> clears needs_review and check exits 0
        reaff = [
            make_event("node.reaffirmed", "D15", {"note": "reviewed on 3.10"}, ts_offset_ms=14),
            make_event("node.reaffirmed", "G1", {"note": "reviewed"}, ts_offset_ms=15),
        ]
        self.assertEqual(append_events_cli(self.root, reaff)[0], 0)
        chk_c2, chk_out2, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(chk_c2, 0, msg=chk_out2)

    def test_impact_simulate_option_readonly(self) -> None:
        evs = [
            make_event("node.created", "D5", {"kind": "decision", "statement": "py min", "selection": "single"}, ts_offset_ms=1),
            make_event("option.defined", "D5", {"key": "3.10", "summary": "3.10", "state": "rejected", "reason_rejected": "EOL"}, ts_offset_ms=2),
            make_event("option.defined", "D5", {"key": "3.12", "summary": "3.12", "state": "chosen"}, ts_offset_ms=3),
            make_event("node.created", "C_OLD", {"kind": "decision", "statement": "child of 3.10"}, ts_offset_ms=4),
            make_event("node.created", "C_NEW", {"kind": "decision", "statement": "child of 3.12"}, ts_offset_ms=5),
            make_event("node.created", "C_PROP", {"kind": "goal", "statement": "proposed child"}, ts_offset_ms=6),
            make_event(
                "edge.resolved",
                "C_OLD->under->D5[3.10]",
                {"edge": {"src": "C_OLD", "dst": "D5", "type": "under", "option": "3.10"}, "state": "confirmed", "note": "ok"},
                ts_offset_ms=7,
            ),
            make_event(
                "edge.resolved",
                "C_NEW->under->D5[3.12]",
                {"edge": {"src": "C_NEW", "dst": "D5", "type": "under", "option": "3.12"}, "state": "confirmed", "note": "ok"},
                ts_offset_ms=8,
            ),
            make_event(
                "edge.proposed",
                "C_PROP->depends->C_NEW",
                {"edge": {"src": "C_PROP", "dst": "C_NEW", "type": "depends"}, "rationale": "maybe"},
                ts_offset_ms=9,
            ),
        ]
        self.assertEqual(append_events_cli(self.root, evs)[0], 0)
        self.assertEqual(run_cli(["--root", str(self.root), "rebuild"])[0], 0)

        data_dir = self.root / "quine-data"
        before = snapshot_tree_bytes(data_dir)

        # Simulate flipping 3.12 (chosen -> rejected): C_NEW in will_be_out, C_NEW in will_need_review, C_PROP in possible
        c1, out1, err1 = run_cli(["--root", str(self.root), "--json", "impact", "D5", "--simulate-option", "D5", "3.12"])
        self.assertEqual(c1, 0, msg=err1)
        j1 = json.loads(out1)
        self.assertEqual([n["id"] for n in j1["will_be_out"]], ["C_NEW"])
        self.assertEqual(j1["restored"], [])
        self.assertIn("C_NEW", [n["id"] for n in j1["will_need_review"]])
        self.assertEqual([n["id"] for n in j1["possible"]], ["C_PROP"])

        # Simulate flipping 3.10 (rejected -> chosen, single temporarily has 2 chosen): C_OLD restored!
        c2, out2, err2 = run_cli(["--root", str(self.root), "--json", "impact", "--simulate-option", "D5", "3.10"])
        self.assertEqual(c2, 0, msg=err2)
        j2 = json.loads(out2)
        self.assertEqual(j2["will_be_out"], [])
        self.assertEqual([n["id"] for n in j2["restored"]], ["C_OLD"])
        self.assertIn("C_OLD", [n["id"] for n in j2["will_need_review"]])

        after = snapshot_tree_bytes(data_dir)
        self.assertEqual(before, after)

    def test_needs_review_triggers_reaffirmed_and_incremental_parity(self) -> None:
        evs = [
            make_event("node.created", "U1", {"kind": "conjecture", "statement": "u1", "falsifier": "f"}, ts_offset_ms=1),
            make_event("node.created", "D1", {"kind": "decision", "statement": "d1"}, ts_offset_ms=2),
            make_event(
                "edge.resolved",
                "D1->depends->U1",
                {"edge": {"src": "D1", "dst": "U1", "type": "depends"}, "state": "confirmed", "note": "ok"},
                ts_offset_ms=3,
            ),
        ]
        self.assertEqual(append_events_cli(self.root, evs)[0], 0)
        self.assertEqual(run_cli(["--root", str(self.root), "rebuild"])[0], 0)
        self.assertFalse(self._card("D1")["needs_review"])

        # Confidence upgrade (conjecture -> supported -> verified) must NOT trigger needs_review!
        upgrades = [
            make_event(
                "evidence.added",
                "U1",
                {"evidence_id": "e1", "kind": "experiment", "method": "m", "result": "supports", "observed_at": "2026-11-25", "reproducible": True},
                ts_offset_ms=4,
            ),
            make_event(
                "search.recorded",
                "U1",
                {"search_kind": "defeater_search", "outcome": "none_found", "note": "ok"},
                ts_offset_ms=5,
            ),
        ]
        self.assertEqual(append_events_cli(self.root, upgrades)[0], 0)
        self.assertEqual(run_cli(["--root", str(self.root), "rebuild"])[0], 0)
        self.assertEqual(self._card("U1")["confidence"], "verified")
        self.assertFalse(self._card("D1")["needs_review"])

        # Confidence downgrade (open defeater -> verified drops to supported) MUST trigger needs_review!
        def_open = make_event("defeater.raised", "U1", {"defeater_id": "def1", "statement": "edge"}, ts_offset_ms=6)
        self.assertEqual(append_events_cli(self.root, [def_open])[0], 0)
        self.assertEqual(run_cli(["--root", str(self.root), "rebuild"])[0], 0)
        self.assertEqual(self._card("U1")["confidence"], "supported")
        self.assertTrue(self._card("D1")["needs_review"])
        digest_needs_review = self._card("D1")["status_digest"]

        # check warns NEEDS_REVIEW; show reflects needs_review=True
        chk_c, chk_out, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(chk_c, 0)
        self.assertIn("NEEDS_REVIEW", [w["code"] for w in json.loads(chk_out)["warnings"]])
        self.assertTrue(self._show("D1")["needs_review"])

        # Reaffirm clears needs_review and updates status_digest
        reaff1 = make_event("node.reaffirmed", "D1", {"note": "checked downgrade"}, ts_offset_ms=7)
        self.assertEqual(append_events_cli(self.root, [reaff1])[0], 0)
        self.assertEqual(run_cli(["--root", str(self.root), "rebuild"])[0], 0)
        self.assertFalse(self._card("D1")["needs_review"])
        self.assertNotEqual(digest_needs_review, self._card("D1")["status_digest"])

        # Statement / scope / kind change triggers needs_review
        rev_stmt = make_event("node.revised", "U1", {"statement": "u1 updated", "reason": "clarify"}, ts_offset_ms=8)
        self.assertEqual(append_events_cli(self.root, [rev_stmt])[0], 0)
        self.assertEqual(run_cli(["--root", str(self.root), "rebuild"])[0], 0)
        self.assertTrue(self._card("D1")["needs_review"])
        self.assertEqual(append_events_cli(self.root, [make_event("node.reaffirmed", "D1", {"note": "ack stmt"}, ts_offset_ms=9)])[0], 0)

        rev_scope = make_event("node.revised", "U1", {"scope": {"env": "prod"}, "reason": "narrow"}, ts_offset_ms=10)
        self.assertEqual(append_events_cli(self.root, [rev_scope])[0], 0)
        self.assertEqual(run_cli(["--root", str(self.root), "rebuild"])[0], 0)
        self.assertTrue(self._card("D1")["needs_review"])
        self.assertEqual(append_events_cli(self.root, [make_event("node.reaffirmed", "D1", {"note": "ack scope"}, ts_offset_ms=11)])[0], 0)

        # Verify incremental vs full rebuild table parity
        c_inc, out_inc, _ = run_cli(["--root", str(self.root), "--json", "rebuild"])
        self.assertEqual(c_inc, 0)
        self.assertEqual(json.loads(out_inc)["mode"], "incremental")
        db_path = self.root / "quine-data" / ".cache" / "projection.sqlite"
        inc_dump = _dump_db_tables(db_path)

        c_full, out_full, _ = run_cli(["--root", str(self.root), "--json", "rebuild", "--full"])
        self.assertEqual(c_full, 0)
        self.assertEqual(json.loads(out_full)["mode"], "full")
        full_dump = _dump_db_tables(db_path)
        self.assertEqual(inc_dump, full_dump)

    def test_tree_command_structure_filters_and_badges(self) -> None:
        long_stmt = "A" * 75
        evs = [
            make_event("node.created", "D_ROOT", {"kind": "decision", "statement": long_stmt, "review_after": "2026-11-20"}, ts_offset_ms=1),
            make_event("option.defined", "D_ROOT", {"key": "optA", "summary": "option A", "state": "chosen"}, ts_offset_ms=2),
            make_event("node.created", "C_CHILD", {"kind": "decision", "statement": "child dec"}, ts_offset_ms=3),
            make_event("option.defined", "C_CHILD", {"key": "sub1", "summary": "sub 1", "state": "rejected", "reason_rejected": "nope"}, ts_offset_ms=4),
            make_event("node.created", "F_LEAF", {"kind": "fact", "statement": "leaf fact"}, ts_offset_ms=5),
            make_event("node.created", "F_CLEAN", {"kind": "fact", "statement": "clean root fact"}, ts_offset_ms=6),
            make_event(
                "edge.resolved",
                "C_CHILD->under->D_ROOT[optA]",
                {"edge": {"src": "C_CHILD", "dst": "D_ROOT", "type": "under", "option": "optA"}, "state": "confirmed", "note": "ok"},
                ts_offset_ms=7,
            ),
            make_event(
                "edge.resolved",
                "F_LEAF->under->C_CHILD[sub1]",
                {"edge": {"src": "F_LEAF", "dst": "C_CHILD", "type": "under", "option": "sub1"}, "state": "confirmed", "note": "ok"},
                ts_offset_ms=8,
            ),
            make_event(
                "edge.resolved",
                "C_CHILD->depends->F_CLEAN",
                {"edge": {"src": "C_CHILD", "dst": "F_CLEAN", "type": "depends"}, "state": "confirmed", "note": "ok"},
                ts_offset_ms=9,
            ),
        ]
        self.assertEqual(append_events_cli(self.root, evs)[0], 0)
        self.assertEqual(run_cli(["--root", str(self.root), "rebuild"])[0], 0)

        # Full tree human output
        c_t, out_t, err_t = run_cli(["--root", str(self.root), "tree", "--now", "2026-11-25T12:00:00.000Z"])
        self.assertEqual(c_t, 0, msg=err_t)
        self.assertIn("[D_ROOT] decision null/in [review_due]", out_t)
        self.assertIn("A" * 60 + "...", out_t)
        self.assertIn("option optA [chosen]: option A", out_t)
        self.assertIn("depends: F_CLEAN(in)", out_t)
        self.assertIn("[F_LEAF] fact conjecture/out [out-unresolved]", out_t)

        # --depth 0 hides children
        c_d0, out_d0, _ = run_cli(["--root", str(self.root), "--json", "tree", "--depth", "0"])
        self.assertEqual(c_d0, 0)
        j_d0 = json.loads(out_d0)
        self.assertEqual(j_d0["schema_version"], "2.0")
        self.assertEqual(j_d0["node_count"], 2)  # D_ROOT and F_CLEAN

        # --only-issues keeps D_ROOT -> C_CHILD -> F_LEAF chain and drops F_CLEAN
        c_iss, out_iss, _ = run_cli(["--root", str(self.root), "--json", "tree", "--only-issues", "--now", "2026-11-25T12:00:00.000Z"])
        self.assertEqual(c_iss, 0)
        j_iss = json.loads(out_iss)
        root_ids = [r["id"] for r in j_iss["roots"]]
        self.assertEqual(root_ids, ["D_ROOT"])
        self.assertIn("review_due", j_iss["roots"][0]["badges"])
        leaf = j_iss["roots"][0]["options"][0]["children"][0]["options"][0]["children"][0]
        self.assertEqual(leaf["id"], "F_LEAF")
        self.assertIn("out-unresolved", leaf["badges"])

        # --kind fact shows only facts
        c_kf, out_kf, _ = run_cli(["--root", str(self.root), "--json", "tree", "--kind", "fact"])
        self.assertEqual(c_kf, 0)
        j_kf = json.loads(out_kf)
        self.assertEqual([r["id"] for r in j_kf["roots"]], ["F_CLEAN", "F_LEAF"])

    def test_human_gated_validation_and_quote_verification(self) -> None:
        # Setup baseline nodes authored by human
        setup = [
            make_event("node.created", "D1", {"kind": "decision", "statement": "dec"}, ts_offset_ms=1),
            make_event("node.created", "C1", {"kind": "conjecture", "statement": "conj", "falsifier": "f"}, ts_offset_ms=2),
            make_event(
                "evidence.added",
                "C1",
                {"evidence_id": "e1", "kind": "experiment", "method": "m", "result": "supports", "observed_at": "2026-11-25", "reproducible": True},
                ts_offset_ms=3,
            ),
            make_event("search.recorded", "C1", {"search_kind": "defeater_search", "outcome": "none_found", "note": "ok"}, ts_offset_ms=4),
        ]
        self.assertEqual(append_events_cli(self.root, setup)[0], 0)

        ai_actor = {"type": "ai", "id": "assistant"}
        bad_source = {"kind": "derivation", "ref": "auto"}
        bad_empty_quote = {"kind": "human_utterance", "quote": "   "}

        # Test all 7 human-gated cases rejected when actor=ai and lacking quote/summary
        gated_events = [
            ("edge.resolved", "D1->depends->C1", {"edge": {"src": "D1", "dst": "C1", "type": "depends"}, "state": "confirmed", "note": "n"}),
            ("option.defined", "D1", {"key": "k1", "summary": "s", "state": "chosen"}),
            ("node.deprecated", "D1", {"reason": "r"}),
            ("node.reaffirmed", "D1", {"note": "n"}),
            ("node.revised", "C1", {"kind": "fact", "reason": "promote"}),
            ("evidence.added", "C1", {"evidence_id": "et", "kind": "testimony", "method": "m", "result": "supports", "observed_at": "2026-11-25", "reproducible": False}),
        ]
        for idx, (etype, subj, pay) in enumerate(gated_events, start=10):
            for src in (bad_source, bad_empty_quote):
                ev = make_event(etype, subj, pay, ts_offset_ms=idx, actor=ai_actor, source=src)
                c, res = append_events_cli(self.root, [ev])
                self.assertEqual(c, 1, msg=f"Should reject {etype} with {src}")
                self.assertEqual(res["code"], "HUMAN_GATE_VIOLATION")

        # Also option.state_set when option exists
        opt_def_ok = make_event(
            "option.defined",
            "D1",
            {"key": "k1", "summary": "s", "state": "chosen"},
            ts_offset_ms=20,
            actor=ai_actor,
            source={"kind": "human_utterance", "quote": "choose k1", "confirmation": {"same_as_quote": True}},
        )
        self.assertEqual(append_events_cli(self.root, [opt_def_ok])[0], 0)
        bad_opt_set = make_event(
            "option.state_set",
            "D1",
            {"key": "k1", "state": "reserved", "reason": "hold"},
            ts_offset_ms=21,
            actor=ai_actor,
            source=bad_source,
        )
        c, res = append_events_cli(self.root, [bad_opt_set])
        self.assertEqual(c, 1)
        self.assertEqual(res["code"], "HUMAN_GATE_VIOLATION")

        # conversation_summary allowed by append and aggregated as WARN in check
        summary_ev = make_event(
            "node.reaffirmed",
            "D1",
            {"note": "summary ack"},
            ts_offset_ms=22,
            actor=ai_actor,
            source={"kind": "conversation_summary", "ref": "session-1"},
        )
        self.assertEqual(append_events_cli(self.root, [summary_ev])[0], 0)

        # Quote verification against repo-relative source.ref
        notes_file = self.root / "notes" / "session.md"
        notes_file.parent.mkdir(parents=True, exist_ok=True)
        notes_file.write_text(
            "Human said:\n  Keep   this   exact   phrase.\nRepeated quote.\nRepeated quote.\n",
            encoding="utf-8",
            newline="\n",
        )
        quote_ok = make_event(
            "node.reaffirmed",
            "D1",
            {"note": "unique quote"},
            ts_offset_ms=23,
            actor=ai_actor,
            source={
                "kind": "human_utterance",
                "quote": "Keep this exact phrase.",
                "ref": "notes/session.md",
                "confirmation": {"same_as_quote": True},
            },
        )
        quote_missing = make_event(
            "node.reaffirmed",
            "D1",
            {"note": "missing quote"},
            ts_offset_ms=24,
            actor=ai_actor,
            source={
                "kind": "human_utterance",
                "quote": "Never said this",
                "ref": "notes/session.md",
                "confirmation": {"same_as_quote": True},
            },
        )
        quote_dup = make_event(
            "node.reaffirmed",
            "D1",
            {"note": "dup quote"},
            ts_offset_ms=25,
            actor=ai_actor,
            source={
                "kind": "human_utterance",
                "quote": "Repeated quote.",
                "ref": "notes/session.md",
                "confirmation": {"same_as_quote": True},
            },
        )
        self.assertEqual(append_events_cli(self.root, [quote_ok, quote_missing, quote_dup])[0], 0)

        chk_c, chk_out, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(chk_c, 0)
        chk = json.loads(chk_out)
        self.assertEqual(chk["counts"]["warnings"].get("CONVERSATION_SUMMARY_SOURCE"), 1)
        self.assertEqual(chk["counts"]["warnings"].get("QUOTE_NOT_FOUND"), 2)


if __name__ == "__main__":
    unittest.main()
