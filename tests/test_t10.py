"""T10 unit tests: human gate on decision node.revised (statement/scope)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from quine_belief.core.events import format_utc_iso_ms, utc_now_ms
from tests.helpers import append_events_cli, make_event, run_cli


class TestT10ReviseNodeGate(unittest.TestCase):
    def _init_store_with_nodes(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        c_init, out_i, err_i = run_cli(["--root", str(root), "--json", "init"])
        self.assertEqual(c_init, 0, msg=f"{out_i} {err_i}")
        seed_ops = [
            {
                "op": "add_node",
                "kind": "decision",
                "statement": "Initial decision statement",
                "scope": {"env": "prod"},
                "source": {
                    "kind": "human_utterance",
                    "quote": "Create D1",
                    "confirmation": {"quote": "Confirmed D1", "readback": "Create D1"},
                },
            },
            {
                "op": "add_node",
                "kind": "fact",
                "statement": "Initial fact statement",
                "scope": {"env": "prod"},
                "source": {
                    "kind": "human_utterance",
                    "quote": "Create F1",
                    "confirmation": {"quote": "Confirmed F1", "readback": "Create F1"},
                },
            },
            {
                "op": "add_node",
                "kind": "conjecture",
                "statement": "Initial conjecture statement",
                "falsifier": "benchmark fails",
                "source": {"kind": "derivation", "ref": "bench"},
            },
        ]
        c_s, res_s = self._apply(root, seed_ops)
        self.assertEqual(c_s, 0, msg=res_s)
        return root

    @staticmethod
    def _apply(
        root: Path,
        ops: list[dict[str, object]],
        *,
        commit: bool = True,
        lang: str = "en",
    ) -> tuple[int, dict[str, object]]:
        doc = json.dumps({"schema": "quine-ops/1", "ops": ops}, ensure_ascii=False)
        base_args = [
            "--root",
            str(root),
            "--lang",
            lang,
            "--json",
            "apply",
            "--actor-type",
            "ai",
            "--actor-id",
            "t10-bot",
        ]
        c_p, out_p, err_p = run_cli(base_args, stdin_text=doc)
        if c_p != 0 or not commit:
            return c_p, json.loads(out_p) if out_p.strip() else {"raw_err": err_p}
        digest = json.loads(out_p)["digest"]
        c_c, out_c, err_c = run_cli([*base_args, "--commit", "--expect-digest", digest], stdin_text=doc)
        return c_c, json.loads(out_c) if out_c.strip() else {"raw_err": err_c}

    def test_t10_1_decision_revise_gate_via_apply_and_append(self) -> None:
        root = self._init_store_with_nodes()
        base_now = utc_now_ms() + 5000

        def _ts(offset: int) -> str:
            return format_utc_iso_ms(base_now + offset)

        # 1. Rejected without confirmation quote: derivation, evidence, empty quote, missing confirmation
        rejected_cases = [
            ("statement", {"kind": "derivation"}, "HUMAN_GATE_VIOLATION"),
            ("scope", {"kind": "evidence"}, "HUMAN_GATE_VIOLATION"),
            ("statement", {"kind": "human_utterance", "quote": "   "}, "HUMAN_GATE_VIOLATION"),
            ("statement", {"kind": "human_utterance", "quote": "Update D1 wording"}, "CONFIRMATION_REQUIRED"),
        ]
        ai_actor = {"type": "ai", "id": "t10-bot"}
        for idx, (field_name, src, expected_code) in enumerate(rejected_cases):
            patch = (
                {"statement": f"Revised decision {idx}"}
                if field_name == "statement"
                else {"scope": {"env": "staging"}}
            )
            for lang in ("en", "zh"):
                c_a, res_a = self._apply(
                    root,
                    [{"op": "revise_node", "id": "D1", "reason": "test reject", **patch, "source": src}],
                    commit=False,
                    lang=lang,
                )
                self.assertEqual(c_a, 1, msg=f"apply should reject {field_name}/{src}: {res_a}")
                self.assertEqual(res_a.get("code"), expected_code, msg=res_a)
                self.assertIn(field_name, res_a.get("message", ""), msg=res_a)
                self.assertIn("ops-example", res_a.get("message", ""), msg=res_a)

            ev = make_event(
                "node.revised",
                "D1",
                {"reason": "append reject", **patch},
                actor=ai_actor,
                source=src,
                ts=_ts(10 + idx),
            )
            c_ap, res_ap = append_events_cli(root, [ev])
            self.assertEqual(c_ap, 1, msg=f"append should reject {field_name}/{src}: {res_ap}")
            self.assertEqual(res_ap.get("code"), expected_code, msg=res_ap)
            self.assertIn(field_name, res_ap.get("message", ""), msg=res_ap)
            self.assertIn("ops-example", res_ap.get("message", ""), msg=res_ap)

        # Combined gated + ungated fields (statement + revisit_if) must still be rejected without confirmation
        c_mix, res_mix = self._apply(
            root,
            [
                {
                    "op": "revise_node",
                    "id": "D1",
                    "statement": "Mixed bypass attempt",
                    "revisit_if": "next quarter",
                    "reason": "mixed",
                    "source": {"kind": "derivation"},
                }
            ],
            commit=False,
        )
        self.assertEqual(c_mix, 1, msg=res_mix)
        self.assertEqual(res_mix.get("code"), "HUMAN_GATE_VIOLATION")
        self.assertIn("statement", res_mix.get("message", ""))

        # 2. Ungated metadata revision on decision (revisit_if only) succeeds on BOTH apply and append
        c_meta_a, res_meta_a = self._apply(
            root,
            [
                {
                    "op": "revise_node",
                    "id": "D1",
                    "revisit_if": "traffic doubles",
                    "reason": "structured trigger",
                    "source": {"kind": "derivation"},
                }
            ],
        )
        self.assertEqual(c_meta_a, 0, msg=res_meta_a)
        self.assertFalse(res_meta_a["ops_summary"][0]["gated"])

        ev_meta_ap = make_event(
            "node.revised",
            "D1",
            {"note": "metadata note", "reason": "clarify note"},
            actor=ai_actor,
            source={"kind": "derivation"},
            ts=_ts(30),
        )
        c_meta_ap, res_meta_ap = append_events_cli(root, [ev_meta_ap])
        self.assertEqual(c_meta_ap, 0, msg=res_meta_ap)

        # 3. human_utterance with confirmation quote succeeds (apply marks gated + append passes)
        hu_src_stmt = {
            "kind": "human_utterance",
            "quote": "Please change D1 statement to v2",
            "confirmation": {"quote": "Confirmed D1 v2", "readback": "Update D1 statement to v2"},
        }
        c_ok_a, res_ok_a = self._apply(
            root,
            [{"op": "revise_node", "id": "D1", "statement": "Decision v2", "reason": "human confirmed", "source": hu_src_stmt}],
        )
        self.assertEqual(c_ok_a, 0, msg=res_ok_a)
        self.assertTrue(res_ok_a["ops_summary"][0]["gated"])

        hu_src_scope = {
            "kind": "human_utterance",
            "quote": "Narrow D1 scope to eu-west",
            "confirmation": {"quote": "Confirmed scope eu-west", "readback": "Set D1 scope region=eu-west"},
        }
        ev_ok_ap = make_event(
            "node.revised",
            "D1",
            {"scope": {"region": "eu-west"}, "reason": "human confirmed scope"},
            actor=ai_actor,
            source=hu_src_scope,
            ts=_ts(40),
        )
        c_ok_ap, res_ok_ap = append_events_cli(root, [ev_ok_ap])
        self.assertEqual(c_ok_ap, 0, msg=res_ok_ap)

        # 4. delegated succeeds on BOTH apply and append
        del_src = {"kind": "delegated", "quote": "You decide wording", "rationale": "Keep concise"}
        c_del_a, res_del_a = self._apply(
            root,
            [{"op": "revise_node", "id": "D1", "statement": "Decision v3", "reason": "delegated wording", "source": del_src}],
        )
        self.assertEqual(c_del_a, 0, msg=res_del_a)
        self.assertTrue(res_del_a["ops_summary"][0]["gated"])

        ev_del_ap = make_event(
            "node.revised",
            "D1",
            {"scope": {"region": "global"}, "reason": "delegated scope"},
            actor=ai_actor,
            source=del_src,
            ts=_ts(50),
        )
        c_del_ap, res_del_ap = append_events_cli(root, [ev_del_ap])
        self.assertEqual(c_del_ap, 0, msg=res_del_ap)

        # conversation_summary passes human gate on both apply and append
        sum_src = {"kind": "conversation_summary", "ref": "session-summary-1"}
        c_sum_a, res_sum_a = self._apply(
            root,
            [{"op": "revise_node", "id": "D1", "statement": "Decision v4 summary", "reason": "summary", "source": sum_src}],
        )
        self.assertEqual(c_sum_a, 0, msg=res_sum_a)
        self.assertTrue(res_sum_a["ops_summary"][0]["gated"])
        ev_sum_ap = make_event(
            "node.revised",
            "D1",
            {"scope": {"region": "apac"}, "reason": "summary scope"},
            actor=ai_actor,
            source=sum_src,
            ts=_ts(55),
        )
        c_sum_ap, res_sum_ap = append_events_cli(root, [ev_sum_ap])
        self.assertEqual(c_sum_ap, 0, msg=res_sum_ap)

        # 5. Non-decision nodes (fact, conjecture) retain existing node.revised derivation behavior
        for nid in ("F1", "C1"):
            c_nd, res_nd = self._apply(
                root,
                [{"op": "revise_node", "id": nid, "statement": f"Updated {nid}", "reason": "non-decision", "source": {"kind": "derivation"}}],
            )
            self.assertEqual(c_nd, 0, msg=f"{nid}: {res_nd}")

        # 6. Historical unconfirmed decision node.revised in existing JSONL replays cleanly on rebuild/check
        log_path = sorted((root / "quine-data" / "events").glob("*.jsonl"))[0]
        legacy_rev = make_event(
            "node.revised",
            "D1",
            {"statement": "Legacy unconfirmed decision statement", "reason": "historical log"},
            actor=ai_actor,
            source={"kind": "derivation", "ref": "legacy"},
            ts=_ts(60),
        )
        with log_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(legacy_rev, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")

        c_reb, out_reb, err_reb = run_cli(["--root", str(root), "--json", "rebuild", "--full"])
        self.assertEqual(c_reb, 0, msg=f"{out_reb} {err_reb}")
        c_chk, out_chk, err_chk = run_cli(["--root", str(root), "--json", "check"])
        self.assertEqual(c_chk, 0, msg=f"{out_chk} {err_chk}")
        self.assertEqual(json.loads(out_chk)["error_count"], 0)
