"""T4.2 tests: config.json, redaction checks, delegated source, and ambiguous confirmation gate."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, append_events_cli, make_event, run_cli


class TestT4GatesAndRedaction(unittest.TestCase):
    def _init_store(self) -> Path:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        code, out, err = run_cli(["--root", str(root), "--json", "init"])
        self.assertEqual(code, 0, msg=f"init failed: {out} {err}")
        cfg_path = root / "quine-data" / "config.json"
        self.assertTrue(cfg_path.is_file())
        raw = cfg_path.read_bytes()
        self.assertNotIn(b"\r\n", raw)
        self.assertEqual(json.loads(raw.decode("utf-8")), {"redaction": "on", "telemetry": "on"})
        return root

    def _seed_base(self, root: Path) -> None:
        events = [
            make_event(
                "node.created",
                "G1",
                {"kind": "goal", "statement": "Deliver verified T4"},
                ts_offset_ms=10,
            ),
            make_event(
                "node.created",
                "D1",
                {"kind": "decision", "statement": "Choose runtime", "selection": "single"},
                ts_offset_ms=20,
            ),
            make_event(
                "node.created",
                "F1",
                {"kind": "fact", "statement": "Stdlib only constraint holds"},
                ts_offset_ms=30,
            ),
            make_event(
                "node.created",
                "C1",
                {
                    "kind": "conjecture",
                    "statement": "Cache speeds up reads",
                    "falsifier": "Benchmark shows >10ms regression",
                },
                ts_offset_ms=40,
            ),
            make_event(
                "node.created",
                "F2",
                {"kind": "fact", "statement": "Fact child candidate"},
                ts_offset_ms=50,
            ),
            make_event(
                "node.created",
                "D3",
                {"kind": "decision", "statement": "Child decision candidate", "selection": "single"},
                ts_offset_ms=60,
            ),
            make_event(
                "node.created",
                "D4",
                {"kind": "decision", "statement": "Decision to deprecate later", "selection": "single"},
                ts_offset_ms=70,
            ),
            make_event(
                "option.defined",
                "D1",
                {"key": "opt1", "summary": "Option 1", "state": "reserved"},
                ts_offset_ms=80,
            ),
            make_event(
                "option.defined",
                "D1",
                {"key": "opt2", "summary": "Option 2", "state": "reserved"},
                ts_offset_ms=90,
            ),
            make_event(
                "edge.proposed",
                "F2->under->D1[opt1]",
                {
                    "edge": {"src": "F2", "type": "under", "dst": "D1", "option": "opt1"},
                    "rationale": "Test under fact",
                },
                ts_offset_ms=100,
            ),
            make_event(
                "edge.proposed",
                "D3->under->D1[opt1]",
                {
                    "edge": {"src": "D3", "type": "under", "dst": "D1", "option": "opt1"},
                    "rationale": "Test under decision",
                },
                ts_offset_ms=110,
            ),
            make_event(
                "edge.proposed",
                "D1->depends->F1",
                {
                    "edge": {"src": "D1", "type": "depends", "dst": "F1"},
                    "rationale": "Decision relies on constraint",
                },
                ts_offset_ms=120,
            ),
            make_event(
                "edge.proposed",
                "C1->depends->F1",
                {
                    "edge": {"src": "C1", "type": "depends", "dst": "F1"},
                    "rationale": "Conjecture relies on fact",
                },
                ts_offset_ms=130,
            ),
        ]
        code, res = append_events_cli(root, events)
        self.assertEqual(code, 0, msg=res)

    def test_delegated_allow_deny_derivation_views_and_reaffirm(self) -> None:
        root = self._init_store()
        self._seed_base(root)
        ai_actor = {"type": "ai", "id": "bot", "model": "test-model"}
        del_src = {
            "kind": "delegated",
            "quote": "Please choose the best engineering option",
            "rationale": "Stdlib benchmark favors this choice",
        }

        # Missing quote or rationale must fail
        for bad_src in (
            {"kind": "delegated", "rationale": "only rationale"},
            {"kind": "delegated", "quote": "   ", "rationale": "blank quote"},
            {"kind": "delegated", "quote": "go ahead"},
            {"kind": "delegated", "quote": "go ahead", "rationale": ""},
        ):
            code, res = append_events_cli(
                root,
                [
                    make_event(
                        "node.created",
                        "D99",
                        {"kind": "decision", "statement": "Bad delegated", "selection": "single"},
                        actor=ai_actor,
                        source=bad_src,
                        ts_offset_ms=200,
                    )
                ],
            )
            self.assertEqual(code, 1, msg=f"expected fail for {bad_src}: {res}")

        # Forbidden delegation targets must all fail with DELEGATION_NOT_ALLOWED
        forbidden_events = [
            make_event("node.created", "F99", {"kind": "fact", "statement": "No del fact"}, actor=ai_actor, source=del_src, ts_offset_ms=210),
            make_event("node.created", "G99", {"kind": "goal", "statement": "No del goal"}, actor=ai_actor, source=del_src, ts_offset_ms=211),
            make_event(
                "node.created",
                "C99",
                {"kind": "conjecture", "statement": "No del conj", "falsifier": "test"},
                actor=ai_actor,
                source=del_src,
                ts_offset_ms=212,
            ),
            make_event("node.revised", "F1", {"statement": "Revised fact", "reason": "nope"}, actor=ai_actor, source=del_src, ts_offset_ms=213),
            make_event("node.revised", "C1", {"kind": "fact", "reason": "promote cannot be delegated"}, actor=ai_actor, source=del_src, ts_offset_ms=214),
            make_event("node.deprecated", "F1", {"reason": "nope"}, actor=ai_actor, source=del_src, ts_offset_ms=215),
            make_event("node.reaffirmed", "F1", {"note": "nope"}, actor=ai_actor, source=del_src, ts_offset_ms=216),
            make_event(
                "evidence.added",
                "C1",
                {
                    "evidence_id": "E1",
                    "kind": "experiment",
                    "method": "unittest",
                    "result": "supports",
                    "observed_at": "2026-11-28T00:00:00.000Z",
                    "reproducible": True,
                },
                actor=ai_actor,
                source=del_src,
                ts_offset_ms=217,
            ),
            make_event("defeater.raised", "C1", {"defeater_id": "DF1", "statement": "Counterexample"}, actor=ai_actor, source=del_src, ts_offset_ms=218),
            make_event(
                "search.recorded",
                "C1",
                {"search_kind": "defeater_search", "outcome": "none_found", "note": "checked", "method": "grep", "query": "cache"},
                actor=ai_actor,
                source=del_src,
                ts_offset_ms=219,
            ),
            make_event(
                "edge.proposed",
                "D1->supports->G1",
                {"edge": {"src": "D1", "type": "supports", "dst": "G1"}, "rationale": "nope"},
                actor=ai_actor,
                source=del_src,
                ts_offset_ms=220,
            ),
            make_event(
                "edge.resolved",
                "F2->under->D1[opt1]",
                {"edge": {"src": "F2", "type": "under", "dst": "D1", "option": "opt1"}, "state": "confirmed", "note": "fact child under"},
                actor=ai_actor,
                source=del_src,
                ts_offset_ms=221,
            ),
            make_event(
                "edge.resolved",
                "C1->depends->F1",
                {"edge": {"src": "C1", "type": "depends", "dst": "F1"}, "state": "confirmed", "note": "non-decision src"},
                actor=ai_actor,
                source=del_src,
                ts_offset_ms=222,
            ),
        ]
        for idx, ev in enumerate(forbidden_events):
            code, res = append_events_cli(root, [ev])
            self.assertEqual(code, 1, msg=f"forbidden case {idx} ({ev['type']} {ev['subject']}) unexpectedly passed: {res}")
            self.assertEqual(res.get("code"), "DELEGATION_NOT_ALLOWED", msg=res)

        # Allowed delegated events
        code, res = append_events_cli(
            root,
            [
                make_event(
                    "node.created",
                    "D2",
                    {"kind": "decision", "statement": "Delegated decision node", "selection": "single"},
                    actor=ai_actor,
                    source=del_src,
                    ts_offset_ms=300,
                ),
                make_event(
                    "node.revised",
                    "D2",
                    {"statement": "Refined delegated decision node", "reason": "Clarify scope"},
                    actor=ai_actor,
                    source=del_src,
                    ts_offset_ms=310,
                ),
                make_event(
                    "option.defined",
                    "D1",
                    {"key": "opt3", "summary": "Delegated option 3", "state": "reserved"},
                    actor=ai_actor,
                    source=del_src,
                    ts_offset_ms=320,
                ),
                make_event(
                    "node.deprecated",
                    "D4",
                    {"reason": "Superseded"},
                    actor=ai_actor,
                    source=del_src,
                    ts_offset_ms=330,
                ),
                make_event(
                    "edge.resolved",
                    "D1->depends->F1",
                    {"edge": {"src": "D1", "type": "depends", "dst": "F1"}, "state": "confirmed", "note": "AI confirmed dependency"},
                    actor=ai_actor,
                    source=del_src,
                    ts_offset_ms=340,
                ),
            ],
        )
        self.assertEqual(code, 0, msg=res)

        # Verify delegated=True on D2 and D1, card digest includes delegated
        code, d1_card_out, _ = run_cli(["--root", str(root), "--json", "card", "D1"])
        self.assertEqual(code, 0)
        d1_card = json.loads(d1_card_out)
        self.assertTrue(d1_card["delegated"])
        old_digest = d1_card["status_digest"]

        # Reaffirm D1 by human_utterance -> clears delegated
        code, res = append_events_cli(
            root,
            [
                make_event(
                    "node.reaffirmed",
                    "D1",
                    {"note": "Human confirms D1"},
                    actor={"type": "human", "id": "author"},
                    source={"kind": "human_utterance", "quote": "Confirmed D1 after review"},
                    ts_offset_ms=350,
                )
            ],
        )
        self.assertEqual(code, 0, msg=res)
        code, d1_card_after_out, _ = run_cli(["--root", str(root), "--json", "card", "D1"])
        self.assertEqual(code, 0)
        d1_card_after = json.loads(d1_card_after_out)
        self.assertFalse(d1_card_after["delegated"])
        self.assertNotEqual(old_digest, d1_card_after["status_digest"])

        # Delegated option.state_set on D1 sets delegated=True again; create D5 after D1 change & attach under D1[opt1]
        code, res = append_events_cli(
            root,
            [
                make_event(
                    "option.state_set",
                    "D1",
                    {"key": "opt1", "state": "chosen", "reason": "Picked opt1"},
                    actor=ai_actor,
                    source=del_src,
                    ts_offset_ms=360,
                ),
                make_event(
                    "node.created",
                    "D5",
                    {"kind": "decision", "statement": "Decision created after D1 chosen", "selection": "single"},
                    actor={"type": "human", "id": "author"},
                    source={"kind": "human_utterance", "quote": "Create D5"},
                    ts_offset_ms=365,
                ),
                make_event(
                    "edge.resolved",
                    "D5->under->D1[opt1]",
                    {"edge": {"src": "D5", "type": "under", "dst": "D1", "option": "opt1"}, "state": "confirmed", "note": "Child under chosen"},
                    actor=ai_actor,
                    source=del_src,
                    ts_offset_ms=370,
                ),
            ],
        )
        self.assertEqual(code, 0, msg=res)

        for cmd_name in ("show", "card", "why"):
            code, out, err = run_cli(["--root", str(root), "--json", cmd_name, "D2"])
            self.assertEqual(code, 0, msg=f"{cmd_name} failed: {out} {err}")
            payload = json.loads(out)
            if cmd_name in ("show", "card"):
                self.assertTrue(payload["delegated"])
            else:
                self.assertTrue(payload["root"]["delegated"])

            # Human output mentions delegated
            code_h, out_h, _ = run_cli(["--root", str(root), cmd_name, "D2"])
            self.assertEqual(code_h, 0)
            self.assertIn("delegated", out_h.lower())

        # tree --delegated (defining events are node.created, option.defined/state_set, under edge.resolved; not node.deprecated)
        code, tout, _ = run_cli(["--root", str(root), "--json", "tree", "--delegated"])
        self.assertEqual(code, 0)
        tjson = json.loads(tout)
        shown_ids: set[str] = set()

        def _collect_ids(entry: dict) -> None:
            shown_ids.add(entry["id"])
            for opt in entry.get("options", []):
                for ch in opt.get("children", []):
                    _collect_ids(ch)

        for rnode in tjson["roots"]:
            _collect_ids(rnode)
        self.assertEqual(shown_ids, {"D1", "D2", "D5"})

        # tree --delegated --view layers
        code, lout, _ = run_cli(["--root", str(root), "--json", "tree", "--view", "layers", "--delegated"])
        self.assertEqual(code, 0)
        ljson = json.loads(lout)
        layer_ids = {n["id"] for layer in ljson["layers"] for n in layer["nodes"]}
        self.assertEqual(layer_ids, {"D1", "D2", "D5"})

        # tree --delegated --from rejected with exit 2
        code_bad, _, _ = run_cli(["--root", str(root), "tree", "--delegated", "--from", "D1", "--direction", "down"])
        self.assertEqual(code_bad, 2)

        # quine check: 0 errors, no needs_review on D1/D2/D3
        code_chk, chk_out, _ = run_cli(["--root", str(root), "--json", "check"])
        self.assertEqual(code_chk, 0)
        chk = json.loads(chk_out)
        self.assertTrue(chk["ok"])
        self.assertEqual(chk["error_count"], 0)
        needs_rev_warnings = [w for w in chk["warnings"] if w["code"] == "NEEDS_REVIEW"]
        self.assertEqual(needs_rev_warnings, [])

    def test_ambiguous_confirmation_rejection_and_valid_short_replies(self) -> None:
        root = self._init_store()
        self._seed_base(root)
        ai_actor = {"type": "ai", "id": "bot"}

        ambiguous_quotes = [
            "随便",
            "都行",
            "无所谓",
            "你看着办",
            "你定",
            "你决定",
            "whatever",
            "up to you",
            "you decide",
            "dealer's choice",
            "不知道",
            "不确定",
            "Whatever!",
            "随便。",
            "  You Decide... ",
            "都行，你定",
        ]
        for idx, q in enumerate(ambiguous_quotes):
            code, res = append_events_cli(
                root,
                [
                    make_event(
                        "node.created",
                        f"D_AMB_{idx}",
                        {"kind": "decision", "statement": "Ambiguous check", "selection": "single"},
                        actor=ai_actor,
                        source={"kind": "human_utterance", "quote": q},
                        ts_offset_ms=500 + idx,
                    )
                ],
            )
            self.assertEqual(code, 1, msg=f"quote {q!r} should be rejected: {res}")
            self.assertEqual(res.get("code"), "AMBIGUOUS_CONFIRMATION")
            self.assertIn("delegated", res.get("message", ""))

        # Valid concise affirmations must pass
        for idx, q in enumerate(["好", "确认", "ok", "A", "yes, choose python 3.12"]):
            code, res = append_events_cli(
                root,
                [
                    make_event(
                        "node.created",
                        f"D_OK_{idx}",
                        {"kind": "decision", "statement": f"Accepted confirmation {idx}", "selection": "single"},
                        actor=ai_actor,
                        source={
                            "kind": "human_utterance",
                            "quote": q,
                            "confirmation": {"same_as_quote": True},
                        },
                        ts_offset_ms=600 + idx,
                    )
                ],
            )
            self.assertEqual(code, 0, msg=f"valid quote {q!r} failed: {res}")

    def test_redaction_patterns_false_positives_modes_override_and_check(self) -> None:
        root = self._init_store()
        cfg_path = root / "quine-data" / "config.json"

        # Construct secrets without raw static literals
        pem_hdr = "-----BEGIN " + "RSA PRIVATE KEY-----"
        aws_key = "AKIA" + "IOSFODNN7EXAMPLE"
        gh_tok = "ghp_" + "A1b2C3d4E5f6G7h8I9j0"
        slack_tok = "xoxb-" + "123456789012-abcdef"
        bearer = "Authorization: Bearer " + ("tok_" * 6)
        assign = "api_key=" + "super_secret_val_123"
        rfc_ip = "Connect to 192.168." + "10.42 internally"

        samples = [
            ("PRIVATE_KEY", pem_hdr, pem_hdr),
            ("AWS_ACCESS_KEY_ID", f"Leak {aws_key}", aws_key),
            ("GITHUB_TOKEN", f"Use {gh_tok}", gh_tok),
            ("SLACK_TOKEN", f"Bot {slack_tok}", slack_tok),
            ("BEARER_TOKEN", bearer, "tok_" * 6),
            ("GENERIC_SECRET_ASSIGNMENT", assign, "super_secret_val_123"),
            ("RFC1918_IPV4", rfc_ip, "192.168.10.42"),
        ]
        for idx, (pat_name, text, secret_sub) in enumerate(samples):
            code, res = append_events_cli(
                root,
                [
                    make_event(
                        "node.created",
                        f"G_SEC_{idx}",
                        {"kind": "goal", "statement": text},
                        ts_offset_ms=700 + idx,
                    )
                ],
            )
            self.assertEqual(code, 1, msg=f"{pat_name} was not blocked: {res}")
            self.assertEqual(res.get("code"), "SENSITIVE_DATA_DETECTED")
            self.assertIn(pat_name, res.get("message", ""))
            self.assertIn("payload.statement", res.get("message", ""))
            serialized_err = json.dumps(res, ensure_ascii=False)
            self.assertNotIn(secret_sub, serialized_err)

        # False-positive resistance tests must ALL succeed
        clean_texts = [
            "sha256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 verified",
            "git commit 0123456789abcdef0123456789abcdef01234567 built cleanly",
            "Python versions 3.12.14 and 3.14.9 on Windows 10.0.26300",
            "URL https://example.com/api/v1/docs?ref=main&page=2",
            "UUID 550e8400-e29b-41d4-a716-446655440000 recorded",
        ]
        for idx, txt in enumerate(clean_texts):
            code, res = append_events_cli(
                root,
                [
                    make_event(
                        "node.created",
                        f"F_CLEAN_{idx}",
                        {"kind": "fact", "statement": txt},
                        ts_offset_ms=750 + idx,
                    )
                ],
            )
            self.assertEqual(code, 0, msg=f"false positive on {txt!r}: {res}")

        # Empty --allow-sensitive fails
        ev_override = make_event("node.created", "G_OVR", {"kind": "goal", "statement": f"Host {rfc_ip}"}, ts_offset_ms=800)
        payload = json.dumps(ev_override) + "\n"
        c_emp, out_emp, _ = run_cli(["--root", str(root), "--json", "append", "--allow-sensitive", "   "], stdin_text=payload)
        self.assertEqual(c_emp, 1, msg=out_emp)

        # Non-empty --allow-sensitive writes source.redaction_override
        c_ovr, out_ovr, _ = run_cli(
            ["--root", str(root), "--json", "append", "--allow-sensitive", "RFC1918 example IP"],
            stdin_text=payload,
        )
        self.assertEqual(c_ovr, 0, msg=out_ovr)
        ev_id_ovr = json.loads(out_ovr)["event_ids"][0]
        jsonl_text = (root / "quine-data" / "events" / "2026-11.jsonl").read_text(encoding="utf-8")
        written_ev = [json.loads(line) for line in jsonl_text.splitlines() if json.loads(line)["id"] == ev_id_ovr][0]
        self.assertEqual(written_ev["source"]["redaction_override"], "RFC1918 example IP")

        # Unknown key / invalid mode in config.json rejected
        cfg_path.write_text(json.dumps({"redaction": "on", "unknown_opt": 1}), encoding="utf-8")
        c_uk, out_uk, _ = run_cli(["--root", str(root), "--json", "append"], stdin_text=payload)
        self.assertEqual(c_uk, 1, msg=out_uk)
        self.assertEqual(json.loads(out_uk)["code"], "UNKNOWN_FIELD")

        cfg_path.write_text(json.dumps({"redaction": "strict"}), encoding="utf-8")
        c_iv, out_iv, _ = run_cli(["--root", str(root), "--json", "append"], stdin_text=payload)
        self.assertEqual(c_iv, 1, msg=out_iv)

        # warn mode permits write with warning and check emits aggregated WARN [SENSITIVE_PATTERN] without secret content
        cfg_path.write_text(json.dumps({"redaction": "warn"}), encoding="utf-8")
        ev_warn = make_event("node.created", "G_WARN", {"kind": "goal", "statement": f"Warn {gh_tok}"}, ts_offset_ms=810)
        c_w, out_w, _ = run_cli(["--root", str(root), "append"], stdin_text=json.dumps(ev_warn) + "\n")
        self.assertEqual(c_w, 0, msg=out_w)
        self.assertIn("SENSITIVE_PATTERN", out_w)
        self.assertNotIn(gh_tok, out_w)

        c_chk, out_chk, _ = run_cli(["--root", str(root), "check"])
        self.assertEqual(c_chk, 0, msg=out_chk)
        self.assertIn("WARN [SENSITIVE_PATTERN]", out_chk)
        self.assertIn("GITHUB_TOKEN", out_chk)
        self.assertNotIn(gh_tok, out_chk)
        self.assertNotIn("192.168.10.42", out_chk)

        # off mode skips check on write
        cfg_path.write_text(json.dumps({"redaction": "off"}), encoding="utf-8")
        ev_off = make_event("node.created", "G_OFF", {"kind": "goal", "statement": f"Off {aws_key}"}, ts_offset_ms=820)
        c_off, out_off, _ = run_cli(["--root", str(root), "--json", "append"], stdin_text=json.dumps(ev_off) + "\n")
        self.assertEqual(c_off, 0, msg=out_off)
        self.assertEqual(json.loads(out_off)["redaction_warnings"], [])

    def test_existing_dogfood_has_zero_sensitive_warnings(self) -> None:
        code, out, err = run_cli(["--root", str(REPO_ROOT / "dogfood"), "--json", "check"])
        self.assertEqual(code, 0, msg=err)
        data = json.loads(out)
        sens = [w for w in data["warnings"] if w["code"] == "SENSITIVE_PATTERN"]
        self.assertEqual(sens, [])
