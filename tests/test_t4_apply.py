"""T4.3 tests: quine apply preview/commit/digest, atomicity, actor resolution, UTF-8 stdin, and aux commands."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from quine_belief.core.apply import OP_SPECS
from quine_belief.core.events import parse_utc_iso_ms
from tests.helpers import REPO_ROOT, run_cli, snapshot_tree_bytes

SRC_DIR = str(REPO_ROOT / "src")


class TestT4ApplyAndAuxCommands(unittest.TestCase):
    @staticmethod
    def _conf(quote: str = "Confirmed", readback: str = "Readback confirmed") -> dict[str, object]:
        return {
            "quote": quote,
            "readback": readback,
            "first_reaction": "accepted_as_is",
            "rounds": 1,
        }

    @staticmethod
    def _snap_no_telemetry(root: Path) -> dict[str, bytes]:
        return {
            k: v
            for k, v in snapshot_tree_bytes(root / "quine-data").items()
            if not k.startswith("telemetry/") and k != ".cache/write.lock"
        }

    def _init_workspace(self) -> Path:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        code, out, err = run_cli(["--root", str(root), "--json", "init"])
        self.assertEqual(code, 0, msg=f"{out} {err}")
        return root

    def _run_subprocess(self, args: list[str], *, input_bytes: bytes | None = None, env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess[bytes]:
        env = dict(os.environ)
        env.pop("PYTHONIOENCODING", None)
        env["PYTHONPATH"] = SRC_DIR + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        if env_extra:
            env.update(env_extra)
        return subprocess.run(
            [sys.executable, "-m", "quine_belief", *args],
            input=input_bytes,
            capture_output=True,
            env=env,
            cwd=str(REPO_ROOT),
            check=False,
        )

    def test_preview_no_writes_digest_mismatch_conflict_and_commit_ts(self) -> None:
        root = self._init_workspace()
        ops_doc = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Ship reliable CLI",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Goal: ship reliable CLI",
                        "confirmation": self._conf(),
                    },
                },
                {
                    "op": "add_node",
                    "kind": "decision",
                    "statement": "Pick storage format",
                    "selection": "single",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Choose storage format",
                        "confirmation": self._conf(),
                    },
                },
                {
                    "op": "define_option",
                    "decision": "D1",
                    "key": "jsonl",
                    "summary": "Append-only JSONL",
                    "state": "chosen",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Use JSONL",
                        "confirmation": {"same_as_quote": True},
                    },
                },
                {
                    "op": "link",
                    "src": "D1",
                    "dst": "G1",
                    "type": "supports",
                    "rationale": "Durable event history",
                    "source": {"kind": "derivation"},
                },
                {
                    "op": "resolve_edge",
                    "src": "D1",
                    "dst": "G1",
                    "type": "supports",
                    "state": "confirmed",
                    "note": "Confirmed link",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Confirm D1 supports G1",
                        "confirmation": {"same_as_quote": True},
                    },
                },
            ],
        }
        ops_file = root / "ops.json"
        ops_file.write_text(json.dumps(ops_doc, ensure_ascii=False, indent=2), encoding="utf-8")

        before_snap = self._snap_no_telemetry(root)

        # Default preview (human output + json output)
        c_h, out_h, err_h = run_cli(
            ["--root", str(root), "--lang", "en", "apply", "--file", str(ops_file), "--actor-type", "ai", "--actor-id", "tester"]
        )
        self.assertEqual(c_h, 0, msg=err_h)
        self.assertIn("ops: 5", out_h)
        self.assertIn("G1(goal)", out_h)
        self.assertIn("D1(decision)", out_h)
        self.assertIn("human_gated_ops (2)", out_h)
        self.assertIn("digest:", out_h)
        self.assertEqual(self._snap_no_telemetry(root), before_snap)

        c_j, out_j, _ = run_cli(
            ["--root", str(root), "--json", "apply", "--file", str(ops_file), "--actor-type", "ai", "--actor-id", "tester"]
        )
        self.assertEqual(c_j, 0)
        preview = json.loads(out_j)
        self.assertFalse(preview["committed"])
        self.assertEqual(preview["op_count"], 5)
        self.assertEqual([n["id"] for n in preview["new_nodes"]], ["G1", "D1"])
        self.assertEqual([g["index"] for g in preview["gated_ops"]], [3, 5])
        digest = preview["digest"]
        self.assertEqual(len(digest), 64)
        self.assertEqual(self._snap_no_telemetry(root), before_snap)

        # --commit without --expect-digest -> exit 2
        c_no_dig, _, _ = run_cli(["--root", str(root), "apply", "--file", str(ops_file), "--commit"])
        self.assertEqual(c_no_dig, 2)

        # --expect-digest without --commit -> exit 2
        c_no_com, _, _ = run_cli(["--root", str(root), "apply", "--file", str(ops_file), "--expect-digest", digest])
        self.assertEqual(c_no_com, 2)

        # Wrong digest -> exit 1, zero writes
        c_bad_dig, out_bad_dig, _ = run_cli(
            [
                "--root",
                str(root),
                "--json",
                "apply",
                "--file",
                str(ops_file),
                "--actor-type",
                "ai",
                "--actor-id",
                "tester",
                "--commit",
                "--expect-digest",
                "0" * 64,
            ]
        )
        self.assertEqual(c_bad_dig, 1)
        self.assertEqual(json.loads(out_bad_dig)["code"], "DIGEST_MISMATCH")
        self.assertEqual(self._snap_no_telemetry(root), before_snap)

        # Matching digest -> atomic commit with +1ms ts increments
        c_com, out_com, err_com = run_cli(
            [
                "--root",
                str(root),
                "--json",
                "apply",
                "--file",
                str(ops_file),
                "--actor-type",
                "ai",
                "--actor-id",
                "tester",
                "--commit",
                "--expect-digest",
                digest,
            ]
        )
        self.assertEqual(c_com, 0, msg=f"{out_com} {err_com}")
        com_res = json.loads(out_com)
        self.assertTrue(com_res["committed"])
        self.assertEqual(com_res["appended_count"], 5)

        ev_files = list((root / "quine-data" / "events").glob("*.jsonl"))
        self.assertEqual(len(ev_files), 1)
        written_events = [json.loads(line) for line in ev_files[0].read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(len(written_events), 5)
        ts_list = [parse_utc_iso_ms(ev["ts"]) for ev in written_events]
        for i in range(1, len(ts_list)):
            self.assertEqual(ts_list[i] - ts_list[i - 1], 1)
        # Re-running an auto-id single add_node with preview digest from empty state -> DIGEST_MISMATCH after G1 committed
        solo_file = root / "solo.json"
        solo_file.write_text(
            json.dumps(
                {
                    "schema": "quine-ops/1",
                    "ops": [
                        {
                            "op": "add_node",
                            "kind": "fact",
                            "statement": "Auto F",
                            "source": {
                                "kind": "human_utterance",
                                "quote": "Fact",
                                "confirmation": self._conf(),
                            },
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        c_sp, out_sp, _ = run_cli(["--root", str(root), "--json", "apply", "--file", str(solo_file), "--actor-type", "ai", "--actor-id", "tester"])
        self.assertEqual(c_sp, 0)
        solo_digest = json.loads(out_sp)["digest"]
        c_s_com, _, _ = run_cli(
            ["--root", str(root), "--json", "apply", "--file", str(solo_file), "--actor-type", "ai", "--actor-id", "tester", "--commit", "--expect-digest", solo_digest]
        )
        self.assertEqual(c_s_com, 0)
        c_stale, out_stale, _ = run_cli(
            [
                "--root",
                str(root),
                "--json",
                "apply",
                "--file",
                str(solo_file),
                "--actor-type",
                "ai",
                "--actor-id",
                "tester",
                "--commit",
                "--expect-digest",
                solo_digest,
            ]
        )
        self.assertEqual(c_stale, 1)
        self.assertEqual(json.loads(out_stale)["code"], "DIGEST_MISMATCH")

        c_chk, out_chk, _ = run_cli(["--root", str(root), "--json", "check"])
        self.assertEqual(c_chk, 0, msg=out_chk)

    def test_batch_atomicity_and_all_16_operations_end_to_end(self) -> None:
        root = self._init_workspace()
        (root / "evidence.txt").write_text("Line 1 baseline\nMeasured throughput 1200 ops/sec cleanly.\nLine 3\n", encoding="utf-8")

        # Failure at op 4 aborts entire batch without writing earlier ops
        failing_batch = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Root goal",
                    "source": {"kind": "human_utterance", "quote": "Goal", "confirmation": self._conf()},
                },
                {
                    "op": "add_node",
                    "kind": "conjecture",
                    "statement": "Fast enough",
                    "falsifier": "< 500 ops/sec",
                    "source": {"kind": "human_utterance", "quote": "Check speed", "confirmation": self._conf()},
                },
                {
                    "op": "record_search",
                    "node": "C1",
                    "method": "grep",
                    "query": "slow",
                    "outcome": "none_found",
                    "note": "No hits",
                },
                {
                    "op": "record_search",
                    "node": "C1",
                    "method": "   ",
                    "query": "bug",
                    "outcome": "none_found",
                    "note": "Missing method must fail op #4",
                },
            ],
        }
        before = self._snap_no_telemetry(root)
        c_fail, out_fail, _ = run_cli(
            ["--root", str(root), "--lang", "en", "--json", "apply", "--actor-type", "ai", "--actor-id", "bot"],
            stdin_text=json.dumps(failing_batch),
        )
        self.assertEqual(c_fail, 1)
        fail_res = json.loads(out_fail)
        self.assertIn("#4", fail_res["message"])
        self.assertIn("record_search", fail_res["message"])
        self.assertEqual(self._snap_no_telemetry(root), before)

        # Now commit a full exercise covering all remaining 16 operations
        batch1 = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Goal 1",
                    "source": {"kind": "human_utterance", "quote": "Goal 1", "confirmation": self._conf()},
                },
                {
                    "op": "add_node",
                    "kind": "decision",
                    "statement": "Dec 1",
                    "source": {"kind": "human_utterance", "quote": "Dec 1", "confirmation": self._conf()},
                },
                {
                    "op": "add_node",
                    "kind": "decision",
                    "statement": "Sub-dec",
                    "source": {"kind": "human_utterance", "quote": "Sub-dec", "confirmation": self._conf()},
                },
                {
                    "op": "add_node",
                    "kind": "conjecture",
                    "statement": "Fast enough",
                    "falsifier": "< 500 ops/sec",
                    "source": {"kind": "human_utterance", "quote": "Test C1", "confirmation": self._conf()},
                },
                {
                    "op": "revise_node",
                    "id": "C1",
                    "statement": "Sustains >= 1000 ops/sec",
                    "reason": "Refine claim threshold",
                    "source": {"kind": "derivation"},
                },
                {
                    "op": "add_evidence",
                    "node": "C1",
                    "kind": "experiment",
                    "method": "bench",
                    "result": "supports",
                    "observed_at": "2026-11-28T00:00:00Z",
                    "reproducible": True,
                    "path": "evidence.txt",
                    "excerpt": "Measured throughput 1200 ops/sec cleanly.",
                },
                {
                    "op": "raise_defeater",
                    "node": "C1",
                    "statement": "Cold start check missing",
                },
                {
                    "op": "resolve_defeater",
                    "id": "DF1",
                    "resolution": "mitigated",
                    "note": "Measured cold start explicitly",
                },
                {
                    "op": "record_search",
                    "node": "C1",
                    "method": "benchmark log scan",
                    "query": "regression timeout",
                    "outcome": "none_found",
                    "note": "Zero regressions seen",
                },
                {
                    "op": "promote",
                    "id": "C1",
                    "reason": "Verified by E1 with defeater mitigated",
                    "source": {"kind": "human_utterance", "quote": "Promote C1 to fact", "confirmation": {"same_as_quote": True}},
                },
                {
                    "op": "define_option",
                    "decision": "D1",
                    "key": "optA",
                    "summary": "Option A",
                    "state": "reserved",
                    "source": {"kind": "human_utterance", "quote": "Add optA", "confirmation": {"same_as_quote": True}},
                },
                {
                    "op": "set_option_state",
                    "decision": "D1",
                    "key": "optA",
                    "state": "chosen",
                    "reason": "Pick A",
                    "source": {"kind": "human_utterance", "quote": "Choose optA", "confirmation": {"same_as_quote": True}},
                },
                {
                    "op": "link",
                    "src": "D1",
                    "dst": "G1",
                    "type": "supports",
                    "rationale": "Fulfills goal",
                },
                {
                    "op": "resolve_edge",
                    "src": "D1",
                    "dst": "G1",
                    "type": "supports",
                    "state": "confirmed",
                    "note": "Confirmed edge",
                    "source": {"kind": "human_utterance", "quote": "Confirm D1 supports G1", "confirmation": {"same_as_quote": True}},
                },
                {
                    "op": "link_under",
                    "child": "D2",
                    "decision": "D1",
                    "option": "optA",
                    "rationale": "D2 applies when optA active",
                },
                {
                    "op": "resolve_under",
                    "child": "D2",
                    "decision": "D1",
                    "option": "optA",
                    "state": "confirmed",
                    "note": "Delegated structuring",
                    "source": {
                        "kind": "delegated",
                        "quote": "You organize D2",
                        "rationale": "D2 belongs under optA",
                    },
                },
                {
                    "op": "reaffirm",
                    "id": "D2",
                    "note": "Human confirms D2 placement",
                    "source": {"kind": "human_utterance", "quote": "Confirmed D2 placement", "confirmation": {"same_as_quote": True}},
                },
                {
                    "op": "retract_evidence",
                    "id": "E1",
                    "reason": "Fixture superseded",
                },
                {
                    "op": "deprecate_node",
                    "id": "D2",
                    "reason": "Merged into D1",
                    "source": {"kind": "human_utterance", "quote": "Deprecate D2", "confirmation": {"same_as_quote": True}},
                },
            ],
        }
        payload_s = json.dumps(batch1)
        c_p, out_p, err_p = run_cli(
            ["--root", str(root), "--json", "apply", "--actor-type", "ai", "--actor-id", "bot"],
            stdin_text=payload_s,
        )
        self.assertEqual(c_p, 0, msg=f"{out_p} {err_p}")
        digest = json.loads(out_p)["digest"]

        c_c, out_c, err_c = run_cli(
            [
                "--root",
                str(root),
                "--json",
                "apply",
                "--actor-type",
                "ai",
                "--actor-id",
                "bot",
                "--commit",
                "--expect-digest",
                digest,
            ],
            stdin_text=payload_s,
        )
        self.assertEqual(c_c, 0, msg=f"{out_c} {err_c}")

        # Verify file_sha256, promote->fact, search method/query, reaffirm clearing delegated, check OK
        c_show_c, out_show_c, _ = run_cli(["--root", str(root), "--json", "show", "C1"])
        self.assertEqual(c_show_c, 0)
        sc = json.loads(out_show_c)
        self.assertEqual(sc["kind"], "fact")
        self.assertTrue(sc["evidence"][0]["file_sha256"])
        self.assertEqual(sc["searches"][0]["method"], "benchmark log scan")
        self.assertEqual(sc["searches"][0]["query"], "regression timeout")

        c_show_d2, out_show_d2, _ = run_cli(["--root", str(root), "--json", "show", "D2"])
        self.assertEqual(c_show_d2, 0)
        sd2 = json.loads(out_show_d2)
        self.assertFalse(sd2["delegated"])
        self.assertTrue(sd2["deprecated"])

        c_chk, out_chk, _ = run_cli(["--root", str(root), "--json", "check"])
        self.assertEqual(c_chk, 0, msg=out_chk)
        self.assertTrue(json.loads(out_chk)["ok"])

    def test_actor_resolution_precedence_and_default_notice(self) -> None:
        root = self._init_workspace()
        ops_doc = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Actor test",
                    "source": {"kind": "human_utterance", "quote": "Actor test", "confirmation": self._conf()},
                }
            ],
        }
        stdin_bytes = json.dumps(ops_doc).encode("utf-8")

        # 1. All missing -> unspecified + 1-line notice
        p_def = self._run_subprocess(
            ["--root", str(root), "--lang", "en", "apply"],
            input_bytes=stdin_bytes,
            env_extra={"QUINE_ACTOR_TYPE": "", "QUINE_ACTOR_ID": "", "QUINE_ACTOR_MODEL": ""},
        )
        self.assertEqual(p_def.returncode, 0, msg=p_def.stderr.decode("utf-8"))
        out_def = p_def.stdout.decode("utf-8")
        self.assertIn('"id": "unspecified"', out_def)
        self.assertIn('"type": "ai"', out_def)
        self.assertIn("Notice:", out_def)

        # 2. Env vars picked up when CLI omitted
        p_env = self._run_subprocess(
            ["--root", str(root), "--json", "apply"],
            input_bytes=stdin_bytes,
            env_extra={"QUINE_ACTOR_TYPE": "human", "QUINE_ACTOR_ID": "alice", "QUINE_ACTOR_MODEL": "human-cli"},
        )
        self.assertEqual(p_env.returncode, 0)
        res_env = json.loads(p_env.stdout.decode("utf-8"))
        self.assertEqual(res_env["actor"], {"type": "human", "id": "alice", "model": "human-cli"})
        self.assertFalse(res_env["actor_defaulted"])

        # 3. CLI overrides env vars
        p_cli = self._run_subprocess(
            ["--root", str(root), "--json", "apply", "--actor-type", "ai", "--actor-id", "bot2", "--model", "gemini-4"],
            input_bytes=stdin_bytes,
            env_extra={"QUINE_ACTOR_TYPE": "human", "QUINE_ACTOR_ID": "alice", "QUINE_ACTOR_MODEL": "old"},
        )
        self.assertEqual(p_cli.returncode, 0)
        res_cli = json.loads(p_cli.stdout.decode("utf-8"))
        self.assertEqual(res_cli["actor"], {"type": "ai", "id": "bot2", "model": "gemini-4"})

    def test_windows_utf8_stdin_chinese_quotes_newlines_verbatim(self) -> None:
        root = self._init_workspace()
        statement_val = '支持中文 "双引号" 与\n多行换行\n第三行'
        quote_val = '用户原话："请保留引号"\n以及换行'
        ops_doc = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": statement_val,
                    "source": {
                        "kind": "human_utterance",
                        "quote": quote_val,
                        "confirmation": self._conf("确认保留引号\n以及换行", "目标复述"),
                    },
                }
            ],
        }
        raw_bytes = json.dumps(ops_doc, ensure_ascii=False, indent=2).encode("utf-8")

        # Preview via real subprocess stdin (without PYTHONIOENCODING)
        p_prev = self._run_subprocess(
            ["--root", str(root), "--json", "apply", "--actor-type", "ai", "--actor-id", "win-stdin"],
            input_bytes=raw_bytes,
        )
        self.assertEqual(p_prev.returncode, 0, msg=p_prev.stderr.decode("utf-8", "replace"))
        digest = json.loads(p_prev.stdout.decode("utf-8"))["digest"]

        # Commit via real subprocess stdin
        p_com = self._run_subprocess(
            [
                "--root",
                str(root),
                "--json",
                "apply",
                "--actor-type",
                "ai",
                "--actor-id",
                "win-stdin",
                "--commit",
                "--expect-digest",
                digest,
            ],
            input_bytes=raw_bytes,
        )
        self.assertEqual(p_com.returncode, 0, msg=p_com.stderr.decode("utf-8", "replace"))

        ev_file = list((root / "quine-data" / "events").glob("*.jsonl"))[0]
        file_bytes = ev_file.read_bytes()
        self.assertNotIn(b"\r\n", file_bytes)
        persisted = json.loads(file_bytes.decode("utf-8").splitlines()[0])
        self.assertEqual(persisted["payload"]["statement"], statement_val)
        self.assertEqual(persisted["source"]["quote"], quote_val)

    def test_aux_commands_ops_schema_example_and_next_id(self) -> None:
        root = self._init_workspace()

        # ops-schema bilingual & covers all 20 ops
        c_en, out_en, _ = run_cli(["--lang", "en", "--json", "ops-schema"])
        self.assertEqual(c_en, 0)
        s_en = json.loads(out_en)["ops_schema"]
        self.assertEqual(set(s_en["operations"].keys()), set(OP_SPECS.keys()))
        self.assertEqual(len(s_en["operations"]), 20)

        c_zh, out_zh, _ = run_cli(["--lang", "zh", "ops-schema"])
        self.assertEqual(c_zh, 0)
        self.assertIn("操作文件格式说明", out_zh)

        # ops-example full & single op directly accepted by quine apply preview
        c_ex, out_ex, _ = run_cli(["ops-example"])
        self.assertEqual(c_ex, 0)
        ex_doc = json.loads(out_ex)
        c_ap, _, err_ap = run_cli(["--root", str(root), "--json", "apply"], stdin_text=json.dumps(ex_doc))
        self.assertEqual(c_ap, 0, msg=err_ap)

        c_ex1, out_ex1, _ = run_cli(["ops-example", "promote"])
        self.assertEqual(c_ex1, 0)
        self.assertEqual(json.loads(out_ex1)["ops"][0]["op"], "promote")

        c_bad_ex, _, _ = run_cli(["ops-example", "nonexistent_op"])
        self.assertEqual(c_bad_ex, 2)

        # next-id empty store -> G1, F1, C1, D1, Q1
        for k, exp in (("goal", "G1"), ("fact", "F1"), ("conjecture", "C1"), ("decision", "D1"), ("question", "Q1")):
            c_n, out_n, _ = run_cli(["--root", str(root), "--json", "next-id", k])
            self.assertEqual(c_n, 0)
            self.assertEqual(json.loads(out_n)["next_id"], exp)

        # next-id on dogfood derives dynamically from existing decision node IDs
        from quine_belief.core.events import iter_events_sorted
        from quine_belief.core.store import get_data_dir

        dogfood_root = REPO_ROOT / "dogfood"
        issues_df: list = []
        decision_nums = [
            int(ev["subject"][1:])
            for _, _, ev in iter_events_sorted(get_data_dir(dogfood_root), issues_df)
            if ev.get("type") == "node.created"
            and isinstance(ev.get("subject"), str)
            and ev["subject"].startswith("D")
            and ev["subject"][1:].isdigit()
        ]
        self.assertEqual(issues_df, [])
        self.assertGreaterEqual(max(decision_nums), 31)
        c_dn, out_dn, _ = run_cli(["--root", str(dogfood_root), "--json", "next-id", "decision"])
        self.assertEqual(c_dn, 0)
        self.assertEqual(json.loads(out_dn)["next_id"], f"D{max(decision_nums) + 1}")
