"""T6 unit tests: QUOTE_REUSED heuristic check, told_by speaker certainty, and examples hygiene."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, append_events_cli, make_event, run_cli


class TestT6RulesAndParity(unittest.TestCase):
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
        actor_id: str = "t6-bot",
        commit: bool = True,
        lang: str = "en",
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
        c_p, out_p, err_p = run_cli(args, stdin_text=doc)
        if c_p != 0 or not commit:
            return c_p, json.loads(out_p) if out_p.strip() else {"raw_err": err_p}
        digest = json.loads(out_p)["digest"]
        c_c, out_c, err_c = run_cli(
            [*args, "--commit", "--expect-digest", digest],
            stdin_text=doc,
        )
        return c_c, json.loads(out_c) if out_c.strip() else {"raw_err": err_c}

    def test_t6_1_dialogue_examples_zero_quote_reused(self) -> None:
        examples_dir = REPO_ROOT / "docs" / "examples"
        ex_files = sorted(examples_dir.glob("*.json"))
        self.assertEqual(len(ex_files), 18)

        for ex_path in ex_files:
            with self.subTest(example=ex_path.name):
                root = self._init_store()
                c_prev, out_prev, err_prev = run_cli(
                    [
                        "--root",
                        str(root),
                        "--json",
                        "apply",
                        "--file",
                        str(ex_path),
                        "--actor-type",
                        "ai",
                        "--actor-id",
                        "quine-agent",
                    ]
                )
                self.assertEqual(c_prev, 0, msg=f"{ex_path.name}: {out_prev} {err_prev}")
                digest = json.loads(out_prev)["digest"]
                c_com, out_com, err_com = run_cli(
                    [
                        "--root",
                        str(root),
                        "--json",
                        "apply",
                        "--file",
                        str(ex_path),
                        "--actor-type",
                        "ai",
                        "--actor-id",
                        "quine-agent",
                        "--commit",
                        "--expect-digest",
                        digest,
                    ]
                )
                self.assertEqual(c_com, 0, msg=f"{ex_path.name}: {out_com} {err_com}")

                c_chk, out_chk, err_chk = run_cli(["--root", str(root), "--json", "check"])
                chk = json.loads(out_chk)
                if ex_path.name.startswith("03-catch-contradiction."):
                    self.assertEqual(c_chk, 1, msg=f"{ex_path.name}: {out_chk} {err_chk}")
                    self.assertEqual([e["code"] for e in chk["errors"]], ["ACTIVE_CONFLICT"])
                else:
                    self.assertEqual(c_chk, 0, msg=f"{ex_path.name}: {out_chk} {err_chk}")
                    self.assertEqual(chk["error_count"], 0, msg=f"{ex_path.name}: {chk['errors']}")
                self.assertEqual(
                    chk["counts"]["warnings"].get("QUOTE_REUSED", 0),
                    0,
                    msg=f"{ex_path.name} triggered QUOTE_REUSED: {chk['warnings']}",
                )

    def test_t6_2_quote_reused_trigger_non_trigger_no_echo_and_both_write_paths(self) -> None:
        # 1. Non-trigger: 3+ gated events on the SAME subject (D1) must NOT trigger QUOTE_REUSED
        root_same_subj = self._init_store()
        same_quote = "UNIQUE_SAME_SUBJ_CONFIRM_XYZ"
        c_same, res_same = self._apply(
            root_same_subj,
            [
                {
                    "op": "add_node",
                    "kind": "decision",
                    "statement": "Pick option",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Pick option",
                        "confirmation": {"quote": "Confirmed decision", "readback": "Create D1"},
                    },
                },
                *[
                    {
                        "op": "define_option",
                        "decision": "D1",
                        "key": f"opt{i}",
                        "summary": f"Option {i}",
                        "state": "reserved",
                        "source": {
                            "kind": "human_utterance",
                            "quote": f"Define opt{i}",
                            "confirmation": {"quote": same_quote, "readback": f"Option opt{i}"},
                        },
                    }
                    for i in range(1, 4)
                ],
            ],
        )
        self.assertEqual(c_same, 0, msg=res_same)
        chk_same = json.loads(run_cli(["--root", str(root_same_subj), "--json", "check"])[1])
        self.assertEqual(chk_same["counts"]["warnings"].get("QUOTE_REUSED", 0), 0)

        # 2. Trigger via quine apply: >=3 gated events (including whitespace variants & same_as_quote) across >=2 subjects
        secret_reused = "SECRET_REUSED_CONFIRMATION_TOKEN_777"
        root_apply = self._init_store()
        c_app, res_app = self._apply(
            root_apply,
            [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "G1",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Goal 1",
                        "confirmation": {"quote": "Confirmed G1", "readback": "G1"},
                    },
                },
                {
                    "op": "add_node",
                    "kind": "decision",
                    "statement": "D1",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Dec 1",
                        "confirmation": {"quote": "Confirmed D1", "readback": "D1"},
                    },
                },
                {
                    "op": "define_option",
                    "decision": "D1",
                    "key": "a",
                    "summary": "Opt A",
                    "state": "chosen",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Pick A",
                        "confirmation": {"quote": secret_reused, "readback": "Opt A"},
                    },
                },
                {
                    "op": "define_option",
                    "decision": "D1",
                    "key": "b",
                    "summary": "Opt B",
                    "state": "reserved",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Hold B",
                        "confirmation": {"quote": f"  {secret_reused}\n", "readback": "Opt B"},
                    },
                },
                {
                    "op": "link",
                    "src": "D1",
                    "dst": "G1",
                    "type": "supports",
                    "rationale": "D1 supports G1",
                },
                {
                    "op": "resolve_edge",
                    "src": "D1",
                    "dst": "G1",
                    "type": "supports",
                    "state": "confirmed",
                    "note": "Link D1->G1",
                    "source": {
                        "kind": "human_utterance",
                        "quote": secret_reused,
                        "confirmation": {"same_as_quote": True},
                    },
                },
                {
                    "op": "reaffirm",
                    "id": "G1",
                    "note": "Reaffirm G1",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Reaffirm G1",
                        "confirmation": {"quote": secret_reused, "readback": "Reaffirm G1"},
                    },
                },
            ],
        )
        self.assertEqual(c_app, 0, msg=res_app)
        expected_ids = res_app["event_ids"][2], res_app["event_ids"][3], res_app["event_ids"][5]

        # Verify JSON, human default, and human --verbose outputs NEVER echo quote text and show count=4 + first 3 event IDs
        c_chk_j, out_chk_j, _ = run_cli(["--root", str(root_apply), "--json", "check"])
        self.assertEqual(c_chk_j, 0)
        self.assertNotIn(secret_reused, out_chk_j)
        chk_j = json.loads(out_chk_j)
        qr_warns = [w for w in chk_j["warnings"] if w["code"] == "QUOTE_REUSED"]
        self.assertEqual(len(qr_warns), 1)
        self.assertEqual(qr_warns[0]["details"]["event_count"], 4)
        self.assertEqual(qr_warns[0]["details"]["subject_count"], 3)
        for eid in expected_ids:
            self.assertIn(eid, qr_warns[0]["details"]["event_ids"])
        self.assertNotIn(res_app["event_ids"][6], qr_warns[0]["details"]["event_ids"])

        for extra_flags in (["--lang", "en"], ["--lang", "zh"], ["--lang", "en", "--verbose"], ["--lang", "zh", "--verbose"]):
            c_h, out_h, _ = run_cli(["--root", str(root_apply), "check", *extra_flags])
            self.assertEqual(c_h, 0)
            self.assertIn("QUOTE_REUSED", out_h)
            self.assertIn("4", out_h)
            for eid in expected_ids:
                self.assertIn(eid, out_h)
            self.assertNotIn(secret_reused, out_h)

        # 3. Parity with quine append write path (same pattern via raw events)
        root_append = self._init_store()
        ai_actor = {"type": "ai", "id": "append-bot"}
        raw_evs = [
            make_event(
                "node.created",
                "G1",
                {"kind": "goal", "statement": "Goal 1"},
                actor=ai_actor,
                source={"kind": "human_utterance", "quote": "G1", "confirmation": {"quote": "Ok G1", "readback": "G1"}},
                ts_offset_ms=1,
            ),
            make_event(
                "node.created",
                "D1",
                {"kind": "decision", "statement": "Dec 1"},
                actor=ai_actor,
                source={"kind": "human_utterance", "quote": "D1", "confirmation": {"quote": "Ok D1", "readback": "D1"}},
                ts_offset_ms=2,
            ),
            make_event(
                "option.defined",
                "D1",
                {"key": "a", "summary": "A", "state": "chosen"},
                actor=ai_actor,
                source={"kind": "human_utterance", "quote": "Pick A", "confirmation": {"quote": secret_reused, "readback": "A"}},
                ts_offset_ms=3,
            ),
            make_event(
                "option.defined",
                "D1",
                {"key": "b", "summary": "B", "state": "reserved"},
                actor=ai_actor,
                source={"kind": "human_utterance", "quote": "Hold B", "confirmation": {"quote": f" {secret_reused} ", "readback": "B"}},
                ts_offset_ms=4,
            ),
            make_event(
                "edge.resolved",
                "D1->supports->G1",
                {"edge": {"src": "D1", "dst": "G1", "type": "supports"}, "state": "confirmed", "note": "c"},
                actor=ai_actor,
                source={"kind": "human_utterance", "quote": secret_reused, "confirmation": {"same_as_quote": True}},
                ts_offset_ms=5,
            ),
        ]
        c_ap_raw, res_ap_raw = append_events_cli(root_append, raw_evs)
        self.assertEqual(c_ap_raw, 0, msg=res_ap_raw)
        c_chk_raw, out_chk_raw, _ = run_cli(["--root", str(root_append), "--json", "check"])
        self.assertEqual(c_chk_raw, 0)
        self.assertNotIn(secret_reused, out_chk_raw)
        chk_raw = json.loads(out_chk_raw)
        self.assertEqual(chk_raw["counts"]["warnings"].get("QUOTE_REUSED", 0), 1)
        qr_raw = [w for w in chk_raw["warnings"] if w["code"] == "QUOTE_REUSED"][0]
        self.assertEqual(qr_raw["details"]["event_count"], 3)
        self.assertEqual(qr_raw["details"]["subject_count"], 2)

        # 4. Multiple QUOTE_REUSED clusters in aggregated output still never echo quote text
        second_reused = "SECOND_SECRET_QUOTE_999"
        c_app2, res_app2 = self._apply(
            root_apply,
            [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "G2",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Goal 2",
                        "confirmation": {"quote": "Ok G2", "readback": "G2"},
                    },
                },
                {
                    "op": "reaffirm",
                    "id": "G2",
                    "note": "r1",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "r1",
                        "confirmation": {"quote": second_reused, "readback": "rb1"},
                    },
                },
                {
                    "op": "reaffirm",
                    "id": "D1",
                    "note": "r2",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "r2",
                        "confirmation": {"quote": second_reused, "readback": "rb2"},
                    },
                },
                {
                    "op": "reaffirm",
                    "id": "G1",
                    "note": "r3",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "r3",
                        "confirmation": {"quote": second_reused, "readback": "rb3"},
                    },
                },
            ],
        )
        self.assertEqual(c_app2, 0, msg=res_app2)
        c_agg2, out_agg2, _ = run_cli(["--root", str(root_apply), "--lang", "en", "check"])
        self.assertEqual(c_agg2, 0)
        self.assertIn("WARN [QUOTE_REUSED] ×2", out_agg2)
        self.assertNotIn(secret_reused, out_agg2)
        self.assertNotIn(second_reused, out_agg2)

    def test_t6_3_told_by_certainty_attribution_and_observed_firsthand_unchanged(self) -> None:
        root = self._init_store()
        # Seed a base fact for add_evidence(testimony) tests
        c_seed, res_seed = self._apply(
            root,
            [
                {
                    "op": "assert_fact",
                    "id": "F1",
                    "statement": "Service runs on port 8080",
                    "scope": {"service": "api"},
                    "basis": "observed_firsthand",
                    "certainty": "sure",
                    "observed_at": "2026-11-29",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "I verified port 8080 directly",
                        "confirmation": {"quote": "Confirmed", "readback": "Port 8080 firsthand"},
                    },
                }
            ],
        )
        self.assertEqual(c_seed, 0, msg=res_seed)

        # 1. basis=told_by with certainty ONLY in source.quote -> rejected on BOTH assert_fact and add_evidence(testimony)
        for bad_op in (
            {
                "op": "assert_fact",
                "statement": "Cache uses Redis 7",
                "scope": {"env": "prod"},
                "basis": "told_by",
                "certainty": "sure",
                "told_by": "Ops lead Zhang",
                "observed_at": "2026-11-29",
                "source": {
                    "kind": "human_utterance",
                    "quote": "张工告诉我生产环境确定用的是 Redis 7",
                    "confirmation": {"quote": "好，按原话记下来", "readback": "事实：生产环境用 Redis 7"},
                },
            },
            {
                "op": "assert_fact",
                "statement": "Cache uses Redis 7",
                "scope": {"env": "prod"},
                "basis": "told_by",
                "certainty": "sure",
                "told_by": "Ops lead Zhang",
                "observed_at": "2026-11-29",
                "source": {
                    "kind": "human_utterance",
                    "quote": "听说张工说他确定用的是 Redis 7",
                    "confirmation": {"quote": "确认记录", "readback": "事实：生产环境用 Redis 7"},
                },
            },
            {
                "op": "assert_fact",
                "statement": "Cache uses Redis 7",
                "scope": {"env": "prod"},
                "basis": "told_by",
                "certainty": "sure",
                "told_by": "Ops lead Zhang",
                "observed_at": "2026-11-29",
                "source": {
                    "kind": "human_utterance",
                    "quote": "张工说确定用 Redis 7",
                    "confirmation": {"same_as_quote": True},
                },
            },
            {
                "op": "add_evidence",
                "node": "F1",
                "kind": "testimony",
                "method": "oral sync",
                "result": "supports",
                "observed_at": "2026-11-29",
                "reproducible": False,
                "basis": "told_by",
                "certainty": "sure",
                "told_by": "Alice",
                "source": {
                    "kind": "human_utterance",
                    "quote": "Alice told me she is definitely sure it runs on port 8080",
                    "confirmation": {"quote": "Ok, log that", "readback": "Add testimony from Alice"},
                },
            },
        ):
            c_rej, res_rej = self._apply(root, [bad_op], commit=False)
            self.assertEqual(c_rej, 1, msg=f"Should reject told_by source-only certainty: {bad_op} -> {res_rej}")
            self.assertEqual(res_rej["code"], "TOLD_BY_NEEDS_OWN_CERTAINTY", msg=res_rej)

        # Same check via quine append write path for evidence.added(testimony, basis=told_by)
        c_raw_rej, res_raw_rej = append_events_cli(
            root,
            [
                make_event(
                    "evidence.added",
                    "F1",
                    {
                        "evidence_id": "E_TOLD_BAD",
                        "kind": "testimony",
                        "method": "oral",
                        "result": "supports",
                        "observed_at": "2026-11-29",
                        "reproducible": False,
                        "basis": "told_by",
                        "certainty": "sure",
                        "told_by": "Alice",
                    },
                    actor={"type": "ai", "id": "raw-bot"},
                    source={
                        "kind": "human_utterance",
                        "quote": "Alice says she is certain port 8080 is used",
                        "confirmation": {"quote": "Confirmed", "readback": "Log Alice's claim"},
                    },
                    ts_offset_ms=900,
                )
            ],
        )
        self.assertEqual(c_raw_rej, 1, msg=res_raw_rej)
        self.assertEqual(res_raw_rej["code"], "TOLD_BY_NEEDS_OWN_CERTAINTY")

        # 2. Hedging marker in confirmation.quote is also rejected (HEDGED_FACT)
        c_hc, res_hc = self._apply(
            root,
            [
                {
                    "op": "assert_fact",
                    "statement": "Cache uses Redis 7",
                    "scope": {"env": "prod"},
                    "basis": "told_by",
                    "certainty": "likely",
                    "told_by": "Ops lead Zhang",
                    "observed_at": "2026-11-29",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "张工告诉我用 Redis 7",
                        "confirmation": {"quote": "好像是这样吧", "readback": "事实：生产环境用 Redis 7"},
                    },
                }
            ],
            commit=False,
        )
        self.assertEqual(c_hc, 1, msg=res_hc)
        self.assertEqual(res_hc["code"], "HEDGED_FACT")

        # 3. basis=told_by with certainty marker in confirmation.quote -> ALLOWED (both assert_fact & add_evidence)
        c_ok_af, res_ok_af = self._apply(
            root,
            [
                {
                    "op": "assert_fact",
                    "statement": "Cache uses Redis 7",
                    "scope": {"env": "prod"},
                    "basis": "told_by",
                    "certainty": "sure",
                    "told_by": "Ops lead Zhang",
                    "observed_at": "2026-11-29",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "听说张工说他确定用的是 Redis 7",
                        "confirmation": {"quote": "我确定，刚才复核了记录", "readback": "事实：生产环境用 Redis 7"},
                    },
                },
                {
                    "op": "add_evidence",
                    "node": "F1",
                    "kind": "testimony",
                    "method": "oral sync",
                    "result": "supports",
                    "observed_at": "2026-11-29",
                    "reproducible": False,
                    "basis": "told_by",
                    "certainty": "sure",
                    "told_by": "Alice",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Alice told me she is definitely sure it runs on port 8080",
                        "confirmation": {"quote": "I am sure, record this testimony", "readback": "Add testimony from Alice"},
                    },
                },
            ],
        )
        self.assertEqual(c_ok_af, 0, msg=res_ok_af)

        # 4. basis=observed_firsthand behavior unchanged: certainty in source.quote still overrides hedging
        c_obs_ok, res_obs_ok = self._apply(
            root,
            [
                {
                    "op": "assert_fact",
                    "statement": "Queue runs on port 5672",
                    "scope": {"env": "prod"},
                    "basis": "observed_firsthand",
                    "certainty": "sure",
                    "observed_at": "2026-11-29",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "一开始我感觉可能是 5672，其实我确定就是 5672",
                        "confirmation": {"quote": "就照我原话记下", "readback": "队列端口 5672"},
                    },
                }
            ],
        )
        self.assertEqual(c_obs_ok, 0, msg=res_obs_ok)

        c_obs_hedged, res_obs_hedged = self._apply(
            root,
            [
                {
                    "op": "add_evidence",
                    "node": "F1",
                    "kind": "testimony",
                    "method": "observation",
                    "result": "supports",
                    "observed_at": "2026-11-29",
                    "reproducible": False,
                    "basis": "observed_firsthand",
                    "certainty": "likely",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "好像是 8080 端口",
                        "confirmation": {"quote": "就照我原话记下", "readback": "端口 8080"},
                    },
                }
            ],
            commit=False,
        )
        self.assertEqual(c_obs_hedged, 1, msg=res_obs_hedged)
        self.assertEqual(res_obs_hedged["code"], "HEDGED_FACT")

    def test_t6_4_agents_snippet_constraints_and_adapter_parity(self) -> None:
        import subprocess
        import sys

        snippet_path = REPO_ROOT / "adapters" / "src" / "agents_snippet.md"
        snippet_bytes = snippet_path.read_bytes()
        self.assertNotIn(b"\r\n", snippet_bytes)
        snippet_text = snippet_bytes.decode("utf-8")
        lines = snippet_text.splitlines()
        self.assertLessEqual(len(lines), 12, msg=f"agents_snippet.md exceeds 12 lines: {len(lines)}")

        for required_cue in (
            "quine check",
            "ERROR",
            "改代码前先运行",
            "先汇报给人",
            "先复述后确认",
            "不确定记猜想",
            "不知道记问题",
            "human-gated",
            "不得绕过人写",
        ):
            self.assertIn(required_cue, snippet_text, msg=f"Missing required cue: {required_cue}")

        for target in (
            REPO_ROOT / "adapters" / "AGENTS.md",
            REPO_ROOT / "adapters" / "claude-code" / "CLAUDE.md",
            REPO_ROOT / "adapters" / "codex" / "AGENTS.md",
            REPO_ROOT / "adapters" / "deepseek-harness" / "AGENTS.md",
        ):
            self.assertEqual(target.read_bytes(), snippet_bytes, msg=f"Adapter out of sync: {target}")

        chk_proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "adapters" / "build.py"), "--check"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(chk_proc.returncode, 0, msg=chk_proc.stdout + chk_proc.stderr)

    def test_t6_5_readme_status_and_parity(self) -> None:
        import subprocess
        import sys

        en_text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        zh_text = (REPO_ROOT / "README.zh-CN.md").read_text(encoding="utf-8")

        self.assertIn("*(Early — see Status.)*", en_text)
        self.assertNotIn("*(Under construction — see Status.)*", en_text)
        self.assertIn("Early and experimental (v0.4).", en_text)
        self.assertIn("docs/en/evaluation-plan.md", en_text)
        self.assertIn("docs/en/install.md", en_text)

        self.assertIn('*(早期,见"状态"。)*', zh_text)
        self.assertNotIn('*(开发中,见"状态"。)*', zh_text)
        self.assertIn("早期、实验阶段(v0.4)。", zh_text)
        self.assertIn("docs/zh/evaluation-plan.md", zh_text)
        self.assertIn("docs/zh/install.md", zh_text)

        parity_proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "check_docs_parity.py")],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(parity_proc.returncode, 0, msg=parity_proc.stdout + parity_proc.stderr)
        self.assertIn("OK: README.zh-CN.md matches README.md", parity_proc.stdout)
