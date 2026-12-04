"""T10 unit tests: human gate on decision node.revised and source.ref repo-relative detection."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from quine_belief.core.events import format_utc_iso_ms, utc_now_ms
from quine_belief.core.sandbox import check_quote_in_repo_file, is_repo_relative_ref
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


class TestT10SourceRefHeuristic(unittest.TestCase):
    def _init_store(self) -> tuple[Path, Path]:
        parent_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(parent_tmp.cleanup)
        parent = Path(parent_tmp.name)
        root = parent / "proj"
        root.mkdir()
        c_init, out_i, err_i = run_cli(["--root", str(root), "--json", "init"])
        self.assertEqual(c_init, 0, msg=f"{out_i} {err_i}")
        return root, parent

    def test_t10_3_prose_vs_missing_files_and_sandbox_isolation(self) -> None:
        root, parent = self._init_store()
        (root / "docs").mkdir()
        (root / "README").write_text("Exact unique line in README.\n", encoding="utf-8", newline="\n")

        # 1. Non-file prose / abbreviations / versions / slashes without existing dir -> False
        false_refs = [
            "v0.4.2",
            "T2.P0",
            "e.g",
            "i.e",
            "N/A",
            "and/or",
            "TCP/IP",
            "Mr.Smith",
            "1.",
            "This is a full sentence with spaces and v0.4.2 inside.",
            "authored in v0.4.2; unreviewed",
            "T2/T3 task book relayed by author, 2026-11-25",
            "",
            "   ",
            "line1\nmissing.md",
            "https://example.com/path.md",
        ]
        for idx, ref in enumerate(false_refs):
            with self.subTest(false_ref=ref):
                self.assertFalse(is_repo_relative_ref(root, ref))

        self.assertFalse(is_repo_relative_ref(root, None))  # type: ignore[arg-type]

        # 2. Missing file refs matching rule 3 & existing file without extension -> True
        true_refs = [
            "README",
            "missing.md",
            "notes/missing.md",
            "docs/missing",
            "./missing",
            "../outside.md",
        ]
        for ref in true_refs:
            with self.subTest(true_ref=ref):
                self.assertTrue(is_repo_relative_ref(root, ref))

        for ext in (
            "md", "txt", "json", "jsonl", "py", "toml", "yaml", "yml",
            "csv", "log", "sqlite3", "rst", "html", "pdf", "docx", "ini", "cfg",
        ):
            self.assertTrue(is_repo_relative_ref(root, f"missing.{ext}"), msg=ext)

        # 3. End-to-end quine check: human_utterance + quote with false_refs causes ZERO QUOTE_NOT_FOUND
        ai_actor = {"type": "ai", "id": "t10-bot"}
        base_now = utc_now_ms() + 1000
        prose_ops = [
            {
                "op": "add_node",
                "kind": "goal",
                "statement": f"Goal for prose ref {i}",
                "source": {
                    "kind": "human_utterance",
                    "quote": f"Unique human quote for prose ref {i}",
                    "ref": ref,
                    "confirmation": {
                        "quote": f"Confirmed prose ref {i}",
                        "readback": f"Goal for prose ref {i}",
                    },
                },
            }
            for i, ref in enumerate(
                [
                    "v0.4.2",
                    "T2.P0",
                    "e.g",
                    "i.e",
                    "N/A",
                    "and/or",
                    "TCP/IP",
                    "Mr.Smith",
                    "1.",
                    "Full sentence with spaces and a trailing period.",
                ],
                start=1,
            )
        ]
        # Include existing file without extension matching uniquely -> also 0 QUOTE_NOT_FOUND
        prose_ops.append(
            {
                "op": "add_node",
                "kind": "goal",
                "statement": "Goal anchored to README",
                "source": {
                    "kind": "human_utterance",
                    "quote": "Exact unique line in README.",
                    "ref": "README",
                    "confirmation": {"same_as_quote": True},
                },
            }
        )
        doc = json.dumps({"schema": "quine-ops/1", "ops": prose_ops}, ensure_ascii=False)
        c_p, out_p, err_p = run_cli(["--root", str(root), "--json", "apply", "--actor-type", "ai", "--actor-id", "t10-bot"], stdin_text=doc)
        self.assertEqual(c_p, 0, msg=f"{out_p} {err_p}")
        dig = json.loads(out_p)["digest"]
        c_c, out_c, err_c = run_cli(
            ["--root", str(root), "--json", "apply", "--actor-type", "ai", "--actor-id", "t10-bot", "--commit", "--expect-digest", dig],
            stdin_text=doc,
        )
        self.assertEqual(c_c, 0, msg=f"{out_c} {err_c}")

        c_k0, out_k0, err_k0 = run_cli(["--root", str(root), "--json", "check"])
        self.assertEqual(c_k0, 0, msg=f"{out_k0} {err_k0}")
        self.assertEqual(json.loads(out_k0)["counts"]["warnings"].get("QUOTE_NOT_FOUND", 0), 0)

        # 4. Missing file refs & sandbox escapes (../outside.md and absolute path)
        secret_outside = "OUTSIDE_SANDBOX_SECRET_TOKEN_991"
        outside_md = parent / "outside.md"
        outside_md.write_text(f"{secret_outside}\n", encoding="utf-8", newline="\n")
        abs_outside = parent / "abs_outside.md"
        abs_outside.write_text(f"{secret_outside}\n", encoding="utf-8", newline="\n")

        self.assertEqual(check_quote_in_repo_file(root, "../outside.md", secret_outside), (False, 0))
        self.assertEqual(check_quote_in_repo_file(root, str(abs_outside), secret_outside), (False, 0))
        self.assertEqual(check_quote_in_repo_file(root, abs_outside.as_posix(), secret_outside), (False, 0))

        # Symlink escape check (skip gracefully if OS denies symlink creation)
        sym_path = root / "escape.md"
        try:
            os.symlink(outside_md, sym_path)
            self.assertEqual(check_quote_in_repo_file(root, "escape.md", secret_outside), (False, 0))
        except OSError:
            pass

        missing_ops = []
        for idx, mref in enumerate(("missing.md", "notes/missing.md", "docs/missing", "../outside.md"), start=1):
            q = secret_outside if mref == "../outside.md" else f"Missing ref quote {idx}"
            missing_ops.append(
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": f"Goal missing ref {idx}",
                    "source": {
                        "kind": "human_utterance",
                        "quote": q,
                        "ref": mref,
                        "confirmation": {"same_as_quote": True},
                    },
                }
            )
        # Also test absolute path directly via raw event append
        ev_abs = make_event(
            "node.created",
            "G99",
            {"kind": "goal", "statement": "Goal abs outside ref"},
            actor=ai_actor,
            source={
                "kind": "human_utterance",
                "quote": secret_outside,
                "ref": str(abs_outside),
                "confirmation": {"same_as_quote": True},
            },
            ts=format_utc_iso_ms(base_now + 500),
        )
        doc_m = json.dumps({"schema": "quine-ops/1", "ops": missing_ops}, ensure_ascii=False)
        c_mp, out_mp, _ = run_cli(["--root", str(root), "--json", "apply", "--actor-type", "ai", "--actor-id", "t10-bot"], stdin_text=doc_m)
        self.assertEqual(c_mp, 0, msg=out_mp)
        dig_m = json.loads(out_mp)["digest"]
        c_mc, out_mc, _ = run_cli(
            ["--root", str(root), "--json", "apply", "--actor-type", "ai", "--actor-id", "t10-bot", "--commit", "--expect-digest", dig_m],
            stdin_text=doc_m,
        )
        self.assertEqual(c_mc, 0, msg=out_mc)
        c_ap, res_ap = append_events_cli(root, [ev_abs])
        self.assertEqual(c_ap, 0, msg=res_ap)

        c_k1, out_k1, _ = run_cli(["--root", str(root), "--json", "check"])
        self.assertEqual(c_k1, 0, msg=out_k1)
        chk1 = json.loads(out_k1)
        qnf_warns = [w for w in chk1["warnings"] if w["code"] == "QUOTE_NOT_FOUND"]
        # All 4 missing relative/parent refs warn with matches=0; outside content never matched or echoed
        self.assertGreaterEqual(len(qnf_warns), 4, msg=qnf_warns)
        for w in qnf_warns:
            self.assertEqual(w["details"]["matches"], 0, msg=w)
        self.assertNotIn(secret_outside, out_k1)

        _, out_v1, _ = run_cli(["--root", str(root), "check", "--verbose"])
        self.assertNotIn(secret_outside, out_v1)

