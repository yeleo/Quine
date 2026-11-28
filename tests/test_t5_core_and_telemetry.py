"""T5 core unit tests: confirmation gate, hedging, assert_fact/testimony/hearsay_only, questions, telemetry, schema v5, and T4 review fixes (§6.3)."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from quine_belief.core.models import HEDGING_MARKERS_EN, HEDGING_MARKERS_ZH
from quine_belief.core.projection import PROJECTION_SCHEMA_VERSION, get_db_path
from quine_belief.core.store import get_data_dir
from tests.helpers import REPO_ROOT, append_events_cli, make_event, run_cli


class TestT5CoreAndTelemetry(unittest.TestCase):
    def _init_store(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        c, out, err = run_cli(["--root", str(root), "--json", "init"])
        self.assertEqual(c, 0, msg=f"{out} {err}")
        return root

    @staticmethod
    def _apply(
        root: Path,
        ops: list[dict[str, object]],
        *,
        actor_type: str = "ai",
        actor_id: str = "t5-bot",
        commit: bool = True,
        lang: str = "en",
        extra_args: list[str] | None = None,
    ) -> tuple[int, dict[str, object]]:
        doc = json.dumps({"schema": "quine-ops/1", "ops": ops}, ensure_ascii=False)
        args = [
            "--root",
            str(root),
            "--lang",
            lang,
            "--json",
            "apply",
            "--actor-type",
            actor_type,
            "--actor-id",
            actor_id,
        ]
        if extra_args:
            args.extend(extra_args)
        c_p, out_p, err_p = run_cli(args, stdin_text=doc)
        if c_p != 0 or not commit:
            return c_p, json.loads(out_p) if out_p.strip() else {"raw_err": err_p}
        digest = json.loads(out_p)["digest"]
        c_c, out_c, err_c = run_cli(
            [*args, "--commit", "--expect-digest", digest],
            stdin_text=doc,
        )
        return c_c, json.loads(out_c) if out_c.strip() else {"raw_err": err_c}

    def test_t5_1_confirmation_gate_matrix(self) -> None:
        root = self._init_store()
        ai_actor = {"type": "ai", "id": "bot"}
        human_actor = {"type": "human", "id": "author"}

        # 1. AI + human_utterance without confirmation -> rejected on apply AND append
        c_app, res_app = self._apply(
            root,
            [{"op": "add_node", "kind": "goal", "statement": "Missing conf", "source": {"kind": "human_utterance", "quote": "Do X"}}],
        )
        self.assertEqual(c_app, 1)
        self.assertEqual(res_app["code"], "CONFIRMATION_REQUIRED")

        c_raw, res_raw = append_events_cli(
            root,
            [
                make_event(
                    "node.created",
                    "G1",
                    {"kind": "goal", "statement": "Missing conf"},
                    actor=ai_actor,
                    source={"kind": "human_utterance", "quote": "Do X"},
                    ts_offset_ms=10,
                )
            ],
        )
        self.assertEqual(c_raw, 1)
        self.assertEqual(res_raw["code"], "CONFIRMATION_REQUIRED")

        # 2. Validation of confirmation fields (missing readback when same_as_quote=False, invalid rounds/first_reaction)
        for bad_conf in (
            {"quote": "yes"},
            {"quote": "yes", "readback": "rb", "rounds": 0},
            {"quote": "yes", "readback": "rb", "rounds": True},
            {"quote": "yes", "readback": "rb", "first_reaction": "ignored"},
            {"same_as_quote": "yes"},
        ):
            c_b, res_b = append_events_cli(
                root,
                [
                    make_event(
                        "node.created",
                        "G_BAD",
                        {"kind": "goal", "statement": "Bad conf shape"},
                        actor=ai_actor,
                        source={"kind": "human_utterance", "quote": "Do Y", "confirmation": bad_conf},
                        ts_offset_ms=11,
                    )
                ],
            )
            self.assertEqual(c_b, 1, msg=f"bad_conf={bad_conf} -> {res_b}")

        # 3. Ambiguous reply inside confirmation.quote -> rejected on BOTH apply & append
        for amb in ("随便", "都行", "whatever", "you decide"):
            c_amb_app, res_amb_app = self._apply(
                root,
                [
                    {
                        "op": "add_node",
                        "kind": "goal",
                        "statement": "Amb conf",
                        "source": {
                            "kind": "human_utterance",
                            "quote": "Explicit initial ask",
                            "confirmation": {"quote": amb, "readback": "Paraphrased goal"},
                        },
                    }
                ],
            )
            self.assertEqual(c_amb_app, 1)
            self.assertEqual(res_amb_app["code"], "AMBIGUOUS_CONFIRMATION")

            c_amb_raw, res_amb_raw = append_events_cli(
                root,
                [
                    make_event(
                        "node.created",
                        "G_AMB",
                        {"kind": "goal", "statement": "Amb conf raw"},
                        actor=ai_actor,
                        source={
                            "kind": "human_utterance",
                            "quote": "Explicit initial ask",
                            "confirmation": {"quote": amb, "readback": "Paraphrased goal"},
                        },
                        ts_offset_ms=12,
                    )
                ],
            )
            self.assertEqual(c_amb_raw, 1)
            self.assertEqual(res_amb_raw["code"], "AMBIGUOUS_CONFIRMATION")

        # 4. same_as_quote=True passes without readback/quote in confirmation (both apply and append)
        c_saq, res_saq = self._apply(
            root,
            [
                {
                    "op": "add_node",
                    "kind": "decision",
                    "statement": "Pick option A",
                    "source": {"kind": "human_utterance", "quote": "A", "confirmation": {"same_as_quote": True}},
                }
            ],
        )
        self.assertEqual(c_saq, 0, msg=res_saq)

        # 5. Exempt paths: human actor, delegated decision, conversation_summary
        c_hu, res_hu = self._apply(
            root,
            [{"op": "add_node", "kind": "goal", "statement": "Human direct", "source": {"kind": "human_utterance", "quote": "Direct goal"}}],
            actor_type="human",
            actor_id="author",
        )
        self.assertEqual(c_hu, 0, msg=res_hu)

        c_ex, res_ex = self._apply(
            root,
            [
                {
                    "op": "add_node",
                    "kind": "decision",
                    "statement": "Delegated dec",
                    "source": {"kind": "delegated", "quote": "You decide runtime", "rationale": "Match CI"},
                },
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Summary goal",
                    "source": {"kind": "conversation_summary", "ref": "session-1"},
                },
            ],
        )
        self.assertEqual(c_ex, 0, msg=res_ex)

        c_hu_raw, res_hu_raw = append_events_cli(
            root,
            [
                make_event(
                    "node.created",
                    "G9",
                    {"kind": "goal", "statement": "Raw human actor"},
                    actor=human_actor,
                    source={"kind": "human_utterance", "quote": "My goal"},
                    ts_offset_ms=20,
                )
            ],
        )
        self.assertEqual(c_hu_raw, 0, msg=res_hu_raw)

        # 6. Legacy AI human_utterance events in log replay cleanly -> WARN NO_CONFIRMATION, plus confirmation.quote QUOTE_NOT_FOUND check
        doc_file = root / "notes" / "sess.md"
        doc_file.parent.mkdir(parents=True, exist_ok=True)
        doc_file.write_text("Initial statement here.\n", encoding="utf-8", newline="\n")

        c_qchk, res_qchk = self._apply(
            root,
            [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Quote file check",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Initial statement here.",
                        "ref": "notes/sess.md",
                        "confirmation": {"quote": "Confirmation line absent from file", "readback": "Goal readback"},
                    },
                }
            ],
        )
        self.assertEqual(c_qchk, 0, msg=res_qchk)

        log_path = sorted((root / "quine-data" / "events").glob("*.jsonl"))[0]
        legacy_ev = make_event(
            "node.created",
            "G_LEGACY",
            {"kind": "goal", "statement": "Legacy goal without confirmation"},
            actor=ai_actor,
            source={"kind": "human_utterance", "quote": "Legacy quote"},
            ts_offset_ms=100,
        )
        with log_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(legacy_ev, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")

        c_reb, out_reb, _ = run_cli(["--root", str(root), "--json", "rebuild", "--full"])
        self.assertEqual(c_reb, 0, msg=out_reb)
        c_chk, out_chk, _ = run_cli(["--root", str(root), "--json", "check"])
        self.assertEqual(c_chk, 0, msg=out_chk)
        chk = json.loads(out_chk)
        self.assertGreaterEqual(chk["counts"]["warnings"].get("NO_CONFIRMATION", 0), 1)
        self.assertGreaterEqual(chk["counts"]["warnings"].get("QUOTE_NOT_FOUND", 0), 1)

    def test_t5_2_hedging_detection_zh_and_en(self) -> None:
        root = self._init_store()
        ok_conf = {"quote": "就照我原话记下", "readback": "复述确认"}

        # Every ZH hedging marker triggers HEDGED_FACT
        for marker in HEDGING_MARKERS_ZH:
            c, res = self._apply(
                root,
                [
                    {
                        "op": "assert_fact",
                        "statement": "Test ZH hedging",
                        "scope_universal": True,
                        "basis": "remembered",
                        "certainty": "likely",
                        "observed_at": "2026-11-28",
                        "source": {
                            "kind": "human_utterance",
                            "quote": f"系统{marker}是这样运行的",
                            "confirmation": ok_conf,
                        },
                    }
                ],
                commit=False,
            )
            self.assertEqual(c, 1, msg=f"ZH marker {marker!r} failed to reject: {res}")
            self.assertEqual(res["code"], "HEDGED_FACT", msg=f"marker={marker!r}: {res}")

        # Every EN hedging marker triggers HEDGED_FACT (both assert_fact & add_node kind=fact)
        for marker in HEDGING_MARKERS_EN:
            c, res = self._apply(
                root,
                [
                    {
                        "op": "add_node",
                        "kind": "fact",
                        "statement": "Test EN hedging",
                        "source": {
                            "kind": "human_utterance",
                            "quote": f"{marker} the endpoint uses HTTP/2",
                            "confirmation": ok_conf,
                        },
                    }
                ],
                commit=False,
            )
            self.assertEqual(c, 1, msg=f"EN marker {marker!r} failed to reject: {res}")
            self.assertEqual(res["code"], "HEDGED_FACT", msg=f"marker={marker!r}: {res}")

        # Negation forms must NOT be treated as certainty markers and must themselves trigger HEDGED_FACT
        for neg in ("我不确定这是真的", "真不肯定这个值", "I am not sure about the port", "This is uncertain right now", "not certain if it passed", "I'm unsure whether it ran"):
            c_n, res_n = self._apply(
                root,
                [
                    {
                        "op": "assert_fact",
                        "statement": "Negation test",
                        "scope_universal": True,
                        "basis": "remembered",
                        "certainty": "likely",
                        "observed_at": "2026-11-28",
                        "source": {
                            "kind": "human_utterance",
                            "quote": neg,
                            "confirmation": {"quote": "是的我说了那句原话", "readback": "复述确认"},
                        },
                    }
                ],
                commit=False,
            )
            self.assertEqual(c_n, 1, msg=f"Negation {neg!r} wrongly allowed: {res_n}")
            self.assertEqual(res_n["code"], "HEDGED_FACT")

        # Certainty marker in source.quote OR confirmation.quote overrides hedging (zh + en)
        c_ok_zh, res_ok_zh = self._apply(
            root,
            [
                {
                    "op": "assert_fact",
                    "statement": "Confirmed after check zh",
                    "scope_universal": True,
                    "basis": "observed_firsthand",
                    "certainty": "sure",
                    "observed_at": "2026-11-28",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "一开始我感觉可能是这样",
                        "confirmation": {"quote": "我确定，刚才亲眼验证过", "readback": "复述确认"},
                    },
                },
                {
                    "op": "assert_fact",
                    "statement": "Confirmed after check en",
                    "scope": {"env": "prod"},
                    "basis": "observed_firsthand",
                    "certainty": "sure",
                    "observed_at": "2026-11-28",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Probably port 8443, actually I'm sure it is 8443",
                        "confirmation": ok_conf,
                    },
                },
            ],
        )
        self.assertEqual(c_ok_zh, 0, msg=res_ok_zh)

        # Conjecture is NOT blocked by hedging
        c_conj, res_conj = self._apply(
            root,
            [
                {
                    "op": "add_node",
                    "kind": "conjecture",
                    "statement": "Latency probably under 50ms",
                    "falsifier": "p99 > 50ms in bench",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Probably under 50ms, not certain yet",
                        "confirmation": ok_conf,
                    },
                }
            ],
        )
        self.assertEqual(c_conj, 0, msg=res_conj)

    def test_t5_3_assert_fact_testimony_and_hearsay_only(self) -> None:
        root = self._init_store()
        conf = {"quote": "Confirmed readback", "readback": "Readback of fact"}

        # 1. assert_fact scope XOR validation (neither, empty scope, or both rejected)
        for bad_scope_fields in (
            {},
            {"scope": {}},
            {"scope": {"os": "linux"}, "scope_universal": True},
        ):
            c_s, res_s = self._apply(
                root,
                [
                    {
                        "op": "assert_fact",
                        "statement": "Scope check",
                        "basis": "observed_firsthand",
                        "certainty": "sure",
                        "observed_at": "2026-11-28",
                        "source": {"kind": "human_utterance", "quote": "Exact fact", "confirmation": conf},
                        **bad_scope_fields,
                    }
                ],
                commit=False,
            )
            self.assertEqual(c_s, 1, msg=f"bad_scope_fields={bad_scope_fields} should fail: {res_s}")

        # 2. assert_fact rejects non human_utterance/conversation_summary source
        c_src, _ = self._apply(
            root,
            [
                {
                    "op": "assert_fact",
                    "statement": "Bad source",
                    "scope_universal": True,
                    "basis": "observed_firsthand",
                    "certainty": "sure",
                    "observed_at": "2026-11-28",
                    "source": {"kind": "derivation"},
                }
            ],
            commit=False,
        )
        self.assertEqual(c_src, 1)

        # 3. testimony validation: guess/assumed rejected everywhere, told_by requires told_by, AI requires basis+certainty
        c_f, res_f = self._apply(
            root,
            [
                {
                    "op": "assert_fact",
                    "id": "F1",
                    "statement": "Team B uses gRPC internally",
                    "scope": {"service": "auth"},
                    "basis": "told_by",
                    "certainty": "likely",
                    "told_by": "Backend tech lead Alice",
                    "observed_at": "2026-11-28",
                    "source": {"kind": "human_utterance", "quote": "Alice told me auth uses gRPC", "confirmation": conf},
                }
            ],
        )
        self.assertEqual(c_f, 0, msg=res_f)

        # Missing basis/certainty on AI add_evidence(testimony) rejected
        c_nb, _ = self._apply(
            root,
            [
                {
                    "op": "add_evidence",
                    "node": "F1",
                    "kind": "testimony",
                    "method": "oral",
                    "result": "supports",
                    "observed_at": "2026-11-28",
                    "reproducible": False,
                    "source": {"kind": "human_utterance", "quote": "Oral confirmation", "confirmation": conf},
                }
            ],
            commit=False,
        )
        self.assertEqual(c_nb, 1)

        # basis=assumed or certainty=guess rejected in zh with required prompt
        for bad_t in (
            {"basis": "assumed", "certainty": "likely"},
            {"basis": "remembered", "certainty": "guess"},
        ):
            c_g, res_g = self._apply(
                root,
                [
                    {
                        "op": "add_evidence",
                        "node": "F1",
                        "kind": "testimony",
                        "method": "oral",
                        "result": "supports",
                        "observed_at": "2026-11-28",
                        "reproducible": False,
                        "source": {"kind": "human_utterance", "quote": "Assumed/guessed", "confirmation": conf},
                        **bad_t,
                    }
                ],
                commit=False,
                lang="zh",
            )
            self.assertEqual(c_g, 1)
            self.assertEqual(res_g["code"], "TESTIMONY_REQUIRES_CONJECTURE")
            self.assertIn("请记为猜想并写出证伪条件", res_g["message"])

        # told_by missing when basis=told_by rejected
        c_tb, res_tb = self._apply(
            root,
            [
                {
                    "op": "add_evidence",
                    "node": "F1",
                    "kind": "testimony",
                    "method": "oral",
                    "result": "supports",
                    "observed_at": "2026-11-28",
                    "reproducible": False,
                    "basis": "told_by",
                    "certainty": "sure",
                    "source": {"kind": "human_utterance", "quote": "Someone told me", "confirmation": conf},
                }
            ],
            commit=False,
        )
        self.assertEqual(c_tb, 1)
        self.assertEqual(res_tb["code"], "TESTIMONY_TOLD_BY_REQUIRED")

        # 4. Verify hearsay_only shows on show, card, tree, why, digest, and check WARN HEARSAY_ONLY
        for cmd in ("show", "card", "why"):
            c_cmd, out_cmd, _ = run_cli(["--root", str(root), "--json", cmd, "F1"])
            self.assertEqual(c_cmd, 0)
            obj = json.loads(out_cmd)
            self.assertTrue(obj["hearsay_only"], msg=f"{cmd}: {obj}")
        c_tr, out_tr, _ = run_cli(["--root", str(root), "--json", "tree"])
        self.assertEqual(c_tr, 0)
        self.assertIn("hearsay_only", json.loads(out_tr)["roots"][0]["badges"])

        digest_hearsay = json.loads(run_cli(["--root", str(root), "--json", "card", "F1"])[1])["status_digest"]

        c_chk_zh, out_chk_zh, _ = run_cli(["--root", str(root), "--lang", "zh", "check"])
        self.assertEqual(c_chk_zh, 0)
        self.assertIn("HEARSAY_ONLY", out_chk_zh)
        self.assertIn("向人索取文档或设计验证", out_chk_zh)

        # Add supporting document -> hearsay_only clears and status_digest changes
        (root / "grpc.md").write_text("service Auth { rpc Check(); }\n", encoding="utf-8", newline="\n")
        c_doc, res_doc = self._apply(
            root,
            [
                {
                    "op": "add_evidence",
                    "id": "E2",
                    "node": "F1",
                    "kind": "document",
                    "method": "proto file inspection",
                    "result": "supports",
                    "observed_at": "2026-11-28",
                    "reproducible": True,
                    "path": "grpc.md",
                    "excerpt": "service Auth",
                }
            ],
        )
        self.assertEqual(c_doc, 0, msg=res_doc)
        card_after_doc = json.loads(run_cli(["--root", str(root), "--json", "card", "F1"])[1])
        self.assertFalse(card_after_doc["hearsay_only"])
        self.assertNotEqual(card_after_doc["status_digest"], digest_hearsay)

        # Retract document -> hearsay_only returns
        c_ret, res_ret = self._apply(root, [{"op": "retract_evidence", "id": "E2", "reason": "Wrong branch proto"}])
        self.assertEqual(c_ret, 0, msg=res_ret)
        self.assertTrue(json.loads(run_cli(["--root", str(root), "--json", "card", "F1"])[1])["hearsay_only"])

        # Legacy testimony missing basis/certainty replays cleanly -> WARN TESTIMONY_NO_BASIS
        log_path = sorted((root / "quine-data" / "events").glob("*.jsonl"))[0]
        leg_t = make_event(
            "evidence.added",
            "F1",
            {
                "evidence_id": "E_LEG",
                "kind": "testimony",
                "method": "legacy",
                "result": "supports",
                "observed_at": "2026-11-20",
                "reproducible": False,
            },
            ts="2027-01-01T00:00:00.000Z",
        )
        leg_t["id"] = "1798761600000-abcdef01"
        with log_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(leg_t, ensure_ascii=False) + "\n")
        chk_legacy = json.loads(run_cli(["--root", str(root), "--json", "check"])[1])
        self.assertEqual(chk_legacy["errors"], [], msg=chk_legacy)
        self.assertGreaterEqual(chk_legacy["counts"]["warnings"].get("TESTIMONY_NO_BASIS", 0), 1)

    def test_t5_4_question_lifecycle_blocking_and_layers(self) -> None:
        root = self._init_store()
        conf = {"same_as_quote": True, "first_reaction": "accepted_as_is", "rounds": 1}

        # Seed G1, D1, F1, C1
        c_s, res_s = self._apply(
            root,
            [
                {"op": "add_node", "kind": "goal", "statement": "Launch reliably", "source": {"kind": "human_utterance", "quote": "Launch reliably", "confirmation": conf}},
                {"op": "add_node", "kind": "decision", "statement": "Pick cloud region", "source": {"kind": "human_utterance", "quote": "Pick region", "confirmation": conf}},
                {
                    "op": "assert_fact",
                    "statement": "Seoul region approved",
                    "scope_universal": True,
                    "basis": "observed_firsthand",
                    "certainty": "sure",
                    "observed_at": "2026-11-28",
                    "source": {"kind": "human_utterance", "quote": "I verified ap-northeast-2 approval", "confirmation": conf},
                },
                {"op": "add_node", "kind": "conjecture", "statement": "RTT < 40ms", "falsifier": "RTT >= 40ms", "source": {"kind": "derivation"}},
            ],
        )
        self.assertEqual(c_s, 0, msg=res_s)

        # next-id question -> Q1; add_question with blocks creates proposed depends edges (not auto-confirmed)
        self.assertEqual(json.loads(run_cli(["--root", str(root), "--json", "next-id", "question"])[1])["next_id"], "Q1")
        c_q, res_q = self._apply(
            root,
            [
                {
                    "op": "add_question",
                    "statement": "Which compliance zone applies to customer PII?",
                    "why_it_matters": "Determines legal region set for D1",
                    "blocks": ["D1", "G1"],
                    "source": {"kind": "derivation"},
                },
                {
                    "op": "add_question",
                    "statement": "Should telemetry sample rate be 100%?",
                    "blocks": ["D1"],
                    "source": {"kind": "derivation"},
                },
            ],
        )
        self.assertEqual(c_q, 0, msg=res_q)

        # Before resolving edges, edge state is proposed so D1 is not yet blocked
        d1_pre = json.loads(run_cli(["--root", str(root), "--json", "show", "D1"])[1])
        self.assertEqual(d1_pre["blocked_by_open_question"], [])

        # Confirm D1->depends->Q1, D1->depends->Q2, G1->depends->Q1
        c_re, res_re = self._apply(
            root,
            [
                {"op": "resolve_edge", "src": "D1", "dst": "Q1", "type": "depends", "state": "confirmed", "note": "c1", "source": {"kind": "human_utterance", "quote": "Yes", "confirmation": conf}},
                {"op": "resolve_edge", "src": "D1", "dst": "Q2", "type": "depends", "state": "confirmed", "note": "c2", "source": {"kind": "human_utterance", "quote": "Yes", "confirmation": conf}},
                {"op": "resolve_edge", "src": "G1", "dst": "Q1", "type": "depends", "state": "confirmed", "note": "c3", "source": {"kind": "human_utterance", "quote": "Yes", "confirmation": conf}},
            ],
        )
        self.assertEqual(c_re, 0, msg=res_re)

        # Open questions are validity=in, confidence=None, and do NOT make D1 or G1 validity=out!
        q1_show = json.loads(run_cli(["--root", str(root), "--json", "show", "Q1"])[1])
        self.assertEqual(q1_show["question_status"], "open")
        self.assertIsNone(q1_show["confidence"])
        self.assertEqual(q1_show["validity"], "in")

        d1_blocked = json.loads(run_cli(["--root", str(root), "--json", "card", "D1"])[1])
        self.assertEqual(d1_blocked["validity"], "in")
        self.assertEqual(d1_blocked["blocked_by_open_question"], ["Q1", "Q2"])
        digest_blocked = d1_blocked["status_digest"]

        # Blocked badge present in why and tree and layers
        self.assertIn("blocked_by_open_question(Q1,Q2)", json.loads(run_cli(["--root", str(root), "--json", "why", "D1"])[1])["badges"])
        lay = json.loads(run_cli(["--root", str(root), "--json", "tree", "--view", "layers"])[1])
        self.assertEqual(lay["layer_order"], ["goal", "decision", "question", "conjecture", "fact"])

        # check emits OPEN_QUESTION_BLOCKS ONLY for decision (D1), NOT for goal (G1)
        chk = json.loads(run_cli(["--root", str(root), "--json", "check"])[1])
        oq_warns = [w for w in chk["warnings"] if w["code"] == "OPEN_QUESTION_BLOCKS"]
        self.assertEqual([w["subject"] for w in oq_warns], ["D1"])

        # quine questions --open
        qs_open = json.loads(run_cli(["--root", str(root), "--json", "questions", "--open"])[1])
        self.assertEqual(qs_open["count"], 2)
        self.assertEqual(qs_open["questions"][0]["blocked_decisions"], ["D1"])

        # answer_question rejects conjecture, question, or nonexistent answer_node
        for bad_ans, expected_code in (("C1", "INVALID_ANSWER_NODE"), ("Q2", "INVALID_ANSWER_NODE"), ("F999", "NODE_NOT_FOUND")):
            c_ba, res_ba = self._apply(
                root,
                [{"op": "answer_question", "id": "Q1", "answer_node": bad_ans, "note": "bad", "source": {"kind": "human_utterance", "quote": "ok", "confirmation": conf}}],
                commit=False,
            )
            self.assertEqual(c_ba, 1)
            self.assertEqual(res_ba["code"], expected_code)

        # Valid answer_question (fact F1) -> status answered, triggers D1 needs_review, updates blocked_by_open_question & digest
        c_aq, res_aq = self._apply(
            root,
            [
                {
                    "op": "answer_question",
                    "id": "Q1",
                    "answer_node": "F1",
                    "note": "Answered with Seoul region approval fact F1",
                    "source": {"kind": "human_utterance", "quote": "Confirmed F1 answers Q1", "confirmation": conf},
                }
            ],
        )
        self.assertEqual(c_aq, 0, msg=res_aq)
        d1_after_ans = json.loads(run_cli(["--root", str(root), "--json", "card", "D1"])[1])
        self.assertTrue(d1_after_ans["needs_review"])
        self.assertEqual(d1_after_ans["blocked_by_open_question"], ["Q2"])
        self.assertNotEqual(d1_after_ans["status_digest"], digest_blocked)

        # Reaffirm D1, then drop Q2 -> must re-trigger D1 needs_review & clear OPEN_QUESTION_BLOCKS
        self._apply(root, [{"op": "reaffirm", "id": "D1", "note": "Ack Q1", "source": {"kind": "human_utterance", "quote": "Ack", "confirmation": conf}}])
        self.assertFalse(json.loads(run_cli(["--root", str(root), "--json", "card", "D1"])[1])["needs_review"])

        c_dq, res_dq = self._apply(
            root,
            [{"op": "drop_question", "id": "Q2", "reason": "Out of scope for MVP", "source": {"kind": "human_utterance", "quote": "Drop Q2", "confirmation": conf}}],
        )
        self.assertEqual(c_dq, 0, msg=res_dq)
        d1_after_drop = json.loads(run_cli(["--root", str(root), "--json", "card", "D1"])[1])
        self.assertTrue(d1_after_drop["needs_review"])
        self.assertEqual(d1_after_drop["blocked_by_open_question"], [])

        chk2 = json.loads(run_cli(["--root", str(root), "--json", "check"])[1])
        self.assertEqual(chk2["counts"]["warnings"].get("OPEN_QUESTION_BLOCKS", 0), 0)
        self.assertEqual(json.loads(run_cli(["--root", str(root), "--json", "questions", "--open"])[1])["count"], 0)
        self.assertEqual(json.loads(run_cli(["--root", str(root), "--json", "questions"])[1])["count"], 2)

    def test_t5_5_telemetry_privacy_config_off_gitignore_and_stats(self) -> None:
        root = self._init_store()
        gi_text = (root / "quine-data" / ".gitignore").read_text(encoding="utf-8")
        self.assertIn(".cache/", gi_text)
        self.assertIn("telemetry/", gi_text)

        secret_stmt = "UNIQUE_STATEMENT_SECRET_98765"
        secret_quote = "UNIQUE_QUOTE_PHRASE_54321"
        secret_rb = "UNIQUE_READBACK_TEXT_11111"

        # Preview + Commit accepted_as_is
        self._apply(
            root,
            [
                {
                    "op": "assert_fact",
                    "statement": secret_stmt,
                    "scope_universal": True,
                    "basis": "observed_firsthand",
                    "certainty": "sure",
                    "observed_at": "2026-11-28",
                    "source": {
                        "kind": "human_utterance",
                        "quote": secret_quote,
                        "confirmation": {"quote": "Confirmed", "readback": secret_rb, "first_reaction": "accepted_as_is"},
                    },
                },
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Second secret goal text",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Goal raw quote",
                        "confirmation": {"quote": "Edited confirmed", "readback": "Goal readback", "first_reaction": "edited"},
                    },
                },
            ],
            commit=True,
        )

        # Rejected (HEDGED_FACT) + Rejected (unknown op bucketed as <invalid>)
        self._apply(
            root,
            [
                {
                    "op": "assert_fact",
                    "statement": "Another secret statement",
                    "scope_universal": True,
                    "basis": "remembered",
                    "certainty": "likely",
                    "observed_at": "2026-11-28",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Maybe port 80",
                        "confirmation": {"quote": "Ok", "readback": "Rb"},
                    },
                }
            ],
            commit=False,
        )
        self._apply(root, [{"op": "SENSITIVE_FAKE_OP_NAME_DO_NOT_LOG"}], commit=False)

        tel_file = root / "quine-data" / "telemetry" / "apply.jsonl"
        self.assertTrue(tel_file.is_file())
        raw_tel = tel_file.read_text(encoding="utf-8")
        for forbidden in (secret_stmt, secret_quote, secret_rb, "SENSITIVE_FAKE_OP_NAME_DO_NOT_LOG", "Another secret statement"):
            self.assertNotIn(forbidden, raw_tel)
        self.assertIn("<invalid>", raw_tel)

        c_st, out_st, _ = run_cli(["--root", str(root), "--json", "stats"])
        self.assertEqual(c_st, 0)
        st = json.loads(out_st)
        self.assertEqual(st["preview_count"], 3)  # 1 ok preview before commit + 2 rejected previews
        self.assertEqual(st["commit_count"], 1)
        self.assertEqual(st["rejected_count"], 2)
        self.assertEqual(st["rejected_by_code"]["HEDGED_FACT"], 1)
        self.assertEqual(st["rejected_by_code"]["UNKNOWN_EVENT_TYPE"], 1)
        self.assertEqual(st["readback"]["accepted_as_is"], 1)
        self.assertEqual(st["readback"]["edited"], 1)
        self.assertEqual(st["readback"]["total_with_reaction"], 2)
        self.assertAlmostEqual(st["readback"]["accepted_ratio"], 0.5)
        self.assertAlmostEqual(st["readback"]["edited_ratio"], 0.5)

        # telemetry=off writes nothing new
        cfg_path = root / "quine-data" / "config.json"
        cfg_path.write_text(json.dumps({"redaction": "on", "telemetry": "off"}), encoding="utf-8")
        before_len = len(raw_tel)
        self._apply(root, [{"op": "add_question", "statement": "Q while telemetry off", "source": {"kind": "derivation"}}], commit=False)
        self.assertEqual(len(tel_file.read_text(encoding="utf-8")), before_len)

    def test_t5_6_incremental_parity_and_v4_cache_upgrade(self) -> None:
        import shutil

        root_inc = self._init_store()
        root_full = self._init_store()
        conf = {"quote": "Confirmed", "readback": "Readback"}

        batch1 = [
            {"op": "add_node", "kind": "decision", "statement": "Choose DB", "source": {"kind": "human_utterance", "quote": "Choose DB", "confirmation": conf}},
            {"op": "add_question", "statement": "Need WAL mode?", "why_it_matters": "Concurrency", "blocks": ["D1"], "source": {"kind": "derivation"}},
            {"op": "resolve_edge", "src": "D1", "dst": "Q1", "type": "depends", "state": "confirmed", "note": "blk", "source": {"kind": "human_utterance", "quote": "ok", "confirmation": {"same_as_quote": True}}},
            {"op": "assert_fact", "statement": "WAL works locally", "scope": {"fs": "local"}, "basis": "told_by", "certainty": "likely", "told_by": "SQLite docs summary", "observed_at": "2026-11-28", "source": {"kind": "human_utterance", "quote": "Read WAL works locally", "confirmation": conf}},
        ]
        batch2 = [
            {"op": "answer_question", "id": "Q1", "answer_node": "F1", "note": "Resolved via F1", "source": {"kind": "human_utterance", "quote": "Answer Q1 with F1", "confirmation": conf}},
        ]

        self.assertEqual(self._apply(root_inc, batch1)[0], 0)
        run_cli(["--root", str(root_inc), "rebuild"])  # initial build at batch1

        self.assertEqual(self._apply(root_inc, batch2)[0], 0)
        shutil.copytree(root_inc / "quine-data" / "events", root_full / "quine-data" / "events", dirs_exist_ok=True)

        self.assertEqual(json.loads(run_cli(["--root", str(root_inc), "--json", "rebuild"])[1])["mode"], "incremental")
        self.assertEqual(json.loads(run_cli(["--root", str(root_full), "--json", "rebuild", "--full"])[1])["mode"], "full")

        for subcmd in (("card", "D1"), ("card", "F1"), ("card", "Q1"), ("show", "D1"), ("show", "Q1"), ("why", "D1"), ("questions",), ("tree", "--view", "layers")):
            a = json.loads(run_cli(["--root", str(root_inc), "--json", *subcmd])[1])
            b = json.loads(run_cli(["--root", str(root_full), "--json", *subcmd])[1])
            a.pop("now", None)
            b.pop("now", None)
            self.assertEqual(a, b, msg=f"Incremental vs full mismatch on {subcmd}")

        # Downgrade schema_version in projection.sqlite to '4' and verify auto-upgrade on rebuild/read
        db_path = get_db_path(get_data_dir(root_inc))
        conn = sqlite3.connect(str(db_path))
        conn.execute("UPDATE replay_cursor SET schema_version = '4' WHERE id = 1")
        conn.commit()
        conn.close()

        reb = json.loads(run_cli(["--root", str(root_inc), "--json", "rebuild"])[1])
        self.assertEqual(reb["mode"], "full")
        conn2 = sqlite3.connect(str(db_path))
        sv = conn2.execute("SELECT schema_version FROM replay_cursor WHERE id = 1").fetchone()[0]
        conn2.close()
        self.assertEqual(sv, PROJECTION_SCHEMA_VERSION)

    def test_t5_7_review_fixes_duplicate_id_redaction_and_config(self) -> None:
        root = self._init_store()
        conf = {"same_as_quote": True}

        # 6.3(a): explicit duplicate id rejected & names exact 1-based op index (#2)
        c_dup_node, res_dup_node = self._apply(
            root,
            [
                {"op": "add_node", "id": "D1", "kind": "decision", "statement": "First", "source": {"kind": "human_utterance", "quote": "First", "confirmation": conf}},
                {"op": "add_node", "id": "D1", "kind": "decision", "statement": "Dup D1", "source": {"kind": "human_utterance", "quote": "Dup", "confirmation": conf}},
            ],
            commit=False,
        )
        self.assertEqual(c_dup_node, 1)
        self.assertEqual(res_dup_node["code"], "NODE_EXISTS")
        self.assertIn("#2", res_dup_node["message"])

        # Same check after commit for duplicate evidence id on op #2
        self._apply(root, [{"op": "add_node", "id": "F1", "kind": "fact", "statement": "Base fact", "source": {"kind": "human_utterance", "quote": "Base", "confirmation": conf}}])
        c_dup_ev, res_dup_ev = self._apply(
            root,
            [
                {"op": "add_evidence", "id": "E10", "node": "F1", "kind": "testimony", "method": "m", "result": "supports", "observed_at": "2026-11-28", "reproducible": False, "basis": "observed_firsthand", "certainty": "sure", "source": {"kind": "human_utterance", "quote": "Yes", "confirmation": conf}},
                {"op": "add_evidence", "id": "E10", "node": "F1", "kind": "testimony", "method": "m", "result": "supports", "observed_at": "2026-11-28", "reproducible": False, "basis": "observed_firsthand", "certainty": "sure", "source": {"kind": "human_utterance", "quote": "Yes2", "confirmation": conf}},
            ],
            commit=False,
        )
        self.assertEqual(c_dup_ev, 1)
        self.assertEqual(res_dup_ev["code"], "EVIDENCE_EXISTS")
        self.assertIn("#2", res_dup_ev["message"])

        # 6.3(b): apply path sensitive block (including confirmation fields!), --allow-sensitive persist, check never echoes
        tok = "ghp_" + "AbCdEfGh1234567890"
        c_sec, res_sec = self._apply(
            root,
            [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Clean goal",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Clean quote",
                        "confirmation": {"quote": f"Confirm with {tok}", "readback": "Rb clean"},
                    },
                }
            ],
            commit=False,
        )
        self.assertEqual(c_sec, 1)
        self.assertEqual(res_sec["code"], "SENSITIVE_DATA_DETECTED")
        self.assertIn("source.confirmation.quote", res_sec["message"])
        self.assertNotIn(tok, json.dumps(res_sec))

        c_ovr, res_ovr = self._apply(
            root,
            [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Clean goal",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Clean quote",
                        "confirmation": {"quote": "Safe quote", "readback": f"Rb with {tok}"},
                    },
                }
            ],
            extra_args=["--allow-sensitive", "synthetic test token in readback"],
        )
        self.assertEqual(c_ovr, 0, msg=res_ovr)
        ev_file = sorted((root / "quine-data" / "events").glob("*.jsonl"))[0]
        last_ev = json.loads(ev_file.read_text(encoding="utf-8").splitlines()[-1])
        self.assertEqual(last_ev["source"]["redaction_override"], "synthetic test token in readback")

        c_chk, out_chk, _ = run_cli(["--root", str(root), "check"])
        self.assertEqual(c_chk, 0)
        self.assertIn("SENSITIVE_PATTERN", out_chk)
        self.assertNotIn(tok, out_chk)

        # 6.3(c): config.json unknown key and invalid values
        cfg_path = root / "quine-data" / "config.json"
        for bad_cfg, exp_code in (
            ({"redaction": "on", "extra_key": True}, "UNKNOWN_FIELD"),
            ({"redaction": "bogus"}, "VALIDATION_ERROR"),
            ({"telemetry": "sometimes"}, "VALIDATION_ERROR"),
        ):
            cfg_path.write_text(json.dumps(bad_cfg), encoding="utf-8")
            c_cfg, out_cfg, _ = run_cli(["--root", str(root), "--json", "check"])
            self.assertEqual(c_cfg, 1, msg=f"bad_cfg={bad_cfg}: {out_cfg}")
            self.assertEqual(json.loads(out_cfg)["code"], exp_code)
