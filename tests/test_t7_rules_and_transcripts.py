"""T7 tests: example quote ID rules, Rule 24 & adapters, README, and --transcript verification."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, run_cli


class TestT7RulesAndTranscripts(unittest.TestCase):
    def test_t7_1_dogfood_provenance_targets(self) -> None:
        from quine_belief.core.store import get_data_dir

        dogfood_root = REPO_ROOT / "dogfood"
        rc_chk, out_chk, err_chk = run_cli(["--root", str(dogfood_root), "--json", "check"])
        self.assertEqual(rc_chk, 0, msg=f"{out_chk} {err_chk}")
        chk = json.loads(out_chk)
        self.assertEqual(chk["error_count"], 0)
        self.assertEqual(chk["counts"]["warnings"].get("QUOTE_NOT_FOUND", 0), 0)

        events = [
            json.loads(line)
            for p in sorted((get_data_dir(dogfood_root) / "events").glob("*.jsonl"))
            for line in p.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        created = {ev["subject"]: ev for ev in events if ev["type"] == "node.created"}
        for nid in ("G5", "D21", "D23", "F10"):
            conf = created[nid]["source"]["confirmation"]
            self.assertNotIn("same_as_quote", conf, msg=nid)
            self.assertEqual(conf["quote"], "上面你提出的对我的话的复述都没有问题 确认通过", msg=nid)
        for nid in ("D25", "D26", "D27"):
            self.assertEqual(created[nid]["source"]["kind"], "human_utterance", msg=nid)
            self.assertTrue(created[nid]["source"]["confirmation"].get("same_as_quote"), msg=nid)
        self.assertEqual(created["D28"]["source"], {"kind": "derivation", "ref": "T5 task book relayed by author (2026-11-28)"})
        self.assertEqual(created["Q1"]["source"], {"kind": "derivation", "ref": "T5 task book relayed by author (2026-11-28)"})
        self.assertEqual(created["F11"]["source"], {"kind": "conversation_summary", "ref": "quine-bootstrap-2026-11-28"})
        self.assertNotIn("same_as_quote", created["G6"]["source"]["confirmation"])
        self.assertTrue(created["D29"]["source"]["confirmation"].get("same_as_quote"))

        # Derivation event with dot in ref and no quote does not trigger QUOTE_NOT_FOUND
        with tempfile.TemporaryDirectory() as tmp:
            troot = Path(tmp)
            self.assertEqual(run_cli(["--root", str(troot), "init"])[0], 0)
            ops = {
                "schema": "quine-ops/1",
                "ops": [
                    {
                        "op": "add_node",
                        "kind": "decision",
                        "statement": "Test dot ref",
                        "source": {"kind": "derivation", "ref": "authored in v0.4.2; unreviewed"},
                    }
                ],
            }
            f = troot / "ops.json"
            f.write_text(json.dumps(ops), encoding="utf-8", newline="\n")
            p_rc, p_out, _ = run_cli(["--root", str(troot), "--json", "apply", "--file", str(f)])
            self.assertEqual(p_rc, 0)
            dig = json.loads(p_out)["digest"]
            c_rc, _, _ = run_cli(["--root", str(troot), "--json", "apply", "--file", str(f), "--commit", "--expect-digest", dig])
            self.assertEqual(c_rc, 0)
            k_rc, k_out, _ = run_cli(["--root", str(troot), "--json", "check"])
            self.assertEqual(k_rc, 0)
            self.assertEqual(json.loads(k_out)["warning_count"], 0)

    def test_t7_2_examples_no_node_ids_in_human_quotes_and_real_data_allowed(self) -> None:
        id_pat = re.compile(r"(?<![A-Za-z0-9_])[GFCDQ]\d+(?![A-Za-z0-9_])")
        ex_dir = REPO_ROOT / "docs" / "examples"
        files = sorted(ex_dir.glob("*.json"))
        self.assertEqual(len(files), 18)

        for ex_path in files:
            data = json.loads(ex_path.read_text(encoding="utf-8"))
            for idx, op in enumerate(data["ops"], start=1):
                src = op.get("source", {})
                sq = src.get("quote")
                if isinstance(sq, str):
                    self.assertIsNone(
                        id_pat.search(sq),
                        msg=f"{ex_path.name} op#{idx} source.quote contains node ID: {sq!r}",
                    )
                conf = src.get("confirmation")
                if isinstance(conf, dict) and isinstance(conf.get("quote"), str):
                    self.assertIsNone(
                        id_pat.search(conf["quote"]),
                        msg=f"{ex_path.name} op#{idx} confirmation.quote contains node ID: {conf['quote']!r}",
                    )

        # Annotations in EN & ZH dialogue-examples.md explain the examples-only boundary
        en_doc = (REPO_ROOT / "docs" / "en" / "dialogue-examples.md").read_text(encoding="utf-8")
        zh_doc = (REPO_ROOT / "docs" / "zh" / "dialogue-examples.md").read_text(encoding="utf-8")
        self.assertIn("only to examples", en_doc)
        self.assertIn("仅适用于示例", zh_doc)

        # Real data: human quotes referencing AI-numbered node IDs remain valid with zero warnings/errors
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(run_cli(["--root", str(root), "init"])[0], 0)
            ops = {
                "schema": "quine-ops/1",
                "ops": [
                    {
                        "op": "add_node",
                        "kind": "decision",
                        "statement": "Use stdlib argparse",
                        "source": {
                            "kind": "human_utterance",
                            "quote": "For D1, pick argparse",
                            "confirmation": {
                                "quote": "Confirmed, log D1",
                                "readback": "Decision D1: use stdlib argparse",
                            },
                        },
                    }
                ],
            }
            ops_file = root / "ops.json"
            ops_file.write_text(json.dumps(ops, ensure_ascii=False), encoding="utf-8", newline="\n")
            rc_p, out_p, err_p = run_cli(
                ["--root", str(root), "--json", "apply", "--file", str(ops_file), "--actor-type", "ai", "--actor-id", "a"]
            )
            self.assertEqual(rc_p, 0, msg=f"{out_p} {err_p}")
            digest = json.loads(out_p)["digest"]
            rc_c, out_c, err_c = run_cli(
                [
                    "--root", str(root), "--json", "apply", "--file", str(ops_file),
                    "--actor-type", "ai", "--actor-id", "a", "--commit", "--expect-digest", digest,
                ]
            )
            self.assertEqual(rc_c, 0, msg=f"{out_c} {err_c}")
            rc_chk, out_chk, _ = run_cli(["--root", str(root), "--json", "check"])
            self.assertEqual(rc_chk, 0)
            self.assertEqual(json.loads(out_chk)["warning_count"], 0)

    def test_t7_3_rule24_agents_snippet_and_readme_update(self) -> None:
        import subprocess
        import sys

        en_proto = (REPO_ROOT / "docs" / "en" / "dialogue-protocol.md").read_text(encoding="utf-8")
        zh_proto = (REPO_ROOT / "docs" / "zh" / "dialogue-protocol.md").read_text(encoding="utf-8")
        self.assertIn("24. **AI handles all hands-on execution:**", en_proto)
        self.assertIn("never ask the human to share tokens or passwords", en_proto)
        self.assertIn("24. **AI 承担全部动手工作**：", zh_proto)
        self.assertIn("AI 严禁向人索取令牌或密码", zh_proto)

        snippet = (REPO_ROOT / "adapters" / "src" / "agents_snippet.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(snippet.splitlines()), 12)
        self.assertIn("AI 承担一切动手工作", snippet)
        self.assertIn("tokens/passwords", snippet)
        for required in ("先复述后确认", "不确定记猜想", "不知道记问题", "不得绕过人写", "human-gated", "改代码前先运行", "quine check"):
            self.assertIn(required, snippet)

        proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "adapters" / "build.py"), "--check"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)

        en_readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        zh_readme = (REPO_ROOT / "README.zh-CN.md").read_text(encoding="utf-8")
        self.assertIn(
            "Facts, goals, hunches, decisions and open questions are kept apart — and linked.** What is true, what you want, what you only suspect, what you chose, and what you don't know yet.",
            en_readme,
        )
        self.assertIn(
            "事实、目标、猜想、决策和未决问题分开存放,并彼此关联。** 什么是真的、你想要什么、你只是怀疑什么、你选了什么、你还不知道什么。",
            zh_readme,
        )

    def test_t7_4_check_transcript_verification(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(run_cli(["--root", str(root), "init"])[0], 0)

            def _commit_ops(ops: list[dict]) -> dict:
                f = root / "batch.json"
                f.write_text(json.dumps({"schema": "quine-ops/1", "ops": ops}, ensure_ascii=False), encoding="utf-8", newline="\n")
                rc_p, out_p, err_p = run_cli(
                    ["--root", str(root), "--json", "apply", "--file", str(f), "--actor-type", "ai", "--actor-id", "bot"]
                )
                self.assertEqual(rc_p, 0, msg=f"{out_p} {err_p}")
                digest = json.loads(out_p)["digest"]
                rc_c, out_c, err_c = run_cli(
                    [
                        "--root", str(root), "--json", "apply", "--file", str(f),
                        "--actor-type", "ai", "--actor-id", "bot", "--commit", "--expect-digest", digest,
                    ]
                )
                self.assertEqual(rc_c, 0, msg=f"{out_c} {err_c}")
                return json.loads(out_c)

            secret_quote = "SECRET_PHRASE_DO_NOT_ECHO_1"
            secret_conf = "SECRET_CONFIRM_DO_NOT_ECHO_2"
            seg_quote = "Split segment one and two"
            seg_conf = "Confirmed segment choice"

            _commit_ops(
                [
                    {
                        "op": "add_node",
                        "kind": "goal",
                        "statement": "Goal from string transcript",
                        "source": {
                            "kind": "human_utterance",
                            "quote": "Build stdlib CLI",
                            "confirmation": {
                                "quote": "Yes, goal looks good",
                                "readback": "Goal: Build stdlib CLI",
                            },
                        },
                    },
                    {
                        "op": "add_node",
                        "kind": "decision",
                        "statement": "Decision from segment-list transcript",
                        "source": {
                            "kind": "human_utterance",
                            "quote": seg_quote,
                            "confirmation": {
                                "quote": seg_conf,
                                "readback": "Decision: segment test",
                            },
                        },
                    },
                    {
                        "op": "add_node",
                        "kind": "decision",
                        "statement": "Decision missing from transcript",
                        "source": {
                            "kind": "human_utterance",
                            "quote": secret_quote,
                            "confirmation": {
                                "quote": secret_conf,
                                "readback": "Decision: missing quote",
                            },
                        },
                    },
                    {
                        "op": "add_node",
                        "kind": "decision",
                        "statement": "Decision with assistant-only quote",
                        "source": {
                            "kind": "human_utterance",
                            "quote": "ASSISTANT_ONLY_LINE",
                            "confirmation": {"same_as_quote": True},
                        },
                    },
                    {
                        "op": "add_node",
                        "kind": "decision",
                        "statement": "Derivation node should not require transcript",
                        "source": {"kind": "derivation", "ref": "internal"},
                    },
                ]
            )

            # 1. Without --transcript: behavior unchanged (0 QUOTE_NOT_IN_TRANSCRIPT warnings)
            rc_no, out_no, _ = run_cli(["--root", str(root), "--json", "check"])
            self.assertEqual(rc_no, 0)
            chk_no = json.loads(out_no)
            self.assertEqual(chk_no["warning_count"], 0)
            self.assertNotIn("QUOTE_NOT_IN_TRANSCRIPT", chk_no["counts"]["warnings"])

            # 2. Matching transcripts across repeatable --transcript files (string + segment list) -> 0 warnings
            t_ok1 = root / "t_ok1.jsonl"
            t_ok1.write_text(
                "\n".join(
                    [
                        json.dumps({"role": "user", "text": "Please   Build\nstdlib CLI today."}),
                        json.dumps({"role": "assistant", "content": "Got it, reading back."}),
                        json.dumps({"role": "user", "content": "Yes, goal looks good"}),
                    ]
                )
                + "\n",
                encoding="utf-8",
                newline="\n",
            )
            t_ok2 = root / "t_ok2.jsonl"
            t_ok2.write_text(
                "\n".join(
                    [
                        json.dumps(
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": "Split segment"},
                                    {"type": "text", "text": "one and two"},
                                ],
                            }
                        ),
                        json.dumps({"role": "user", "content": [{"text": seg_conf}]}),
                        json.dumps({"role": "assistant", "text": "ASSISTANT_ONLY_LINE"}),
                    ]
                )
                + "\n",
                encoding="utf-8",
                newline="\n",
            )

            # Matching only first 2 events if we exclude the 3rd & 4th? Here 3rd & 4th miss -> exactly 2 warnings
            rc_miss, out_miss, _ = run_cli(
                [
                    "--root", str(root), "--json", "check",
                    "--transcript", str(t_ok1), "--transcript", str(t_ok2),
                ]
            )
            self.assertEqual(rc_miss, 0, msg=out_miss)
            chk_miss = json.loads(out_miss)
            self.assertEqual(chk_miss["counts"]["warnings"].get("QUOTE_NOT_IN_TRANSCRIPT"), 2)
            # Must NOT echo secret quote or transcript content in JSON or human output
            self.assertNotIn(secret_quote, out_miss)
            self.assertNotIn(secret_conf, out_miss)
            self.assertNotIn("ASSISTANT_ONLY_LINE", out_miss)

            rc_miss_h, out_miss_h, _ = run_cli(
                [
                    "--root", str(root), "--lang", "zh", "check",
                    "--transcript", str(t_ok1), "--transcript", str(t_ok2),
                ]
            )
            self.assertEqual(rc_miss_h, 0)
            self.assertIn("WARN [QUOTE_NOT_IN_TRANSCRIPT] ×2", out_miss_h)
            self.assertNotIn(secret_quote, out_miss_h)
            self.assertNotIn(secret_conf, out_miss_h)
            self.assertNotIn("ASSISTANT_ONLY_LINE", out_miss_h)

            # 3. Full hit when all AI human_utterance quotes exist in role=user messages -> 0 warnings
            t_ok3 = root / "t_ok3.jsonl"
            t_ok3.write_text(
                "\n".join(
                    [
                        json.dumps({"role": "user", "text": f"{secret_quote} and {secret_conf}"}),
                        json.dumps({"role": "user", "content": [{"text": "ASSISTANT_ONLY_LINE"}]}),
                    ]
                )
                + "\n",
                encoding="utf-8",
                newline="\n",
            )
            rc_all, out_all, _ = run_cli(
                [
                    "--root", str(root), "--json", "check",
                    "--transcript", str(t_ok1),
                    "--transcript", str(t_ok2),
                    "--transcript", str(t_ok3),
                ]
            )
            self.assertEqual(rc_all, 0, msg=out_all)
            self.assertEqual(json.loads(out_all)["warning_count"], 0)

            # 4. Missing transcript file -> exit 2; invalid JSONL transcript -> exit 1
            rc_nf, out_nf, _ = run_cli(["--root", str(root), "--json", "check", "--transcript", str(root / "nope.jsonl")])
            self.assertEqual(rc_nf, 2)
            self.assertEqual(json.loads(out_nf)["code"], "FILE_NOT_FOUND")

            bad_t = root / "bad.jsonl"
            bad_t.write_text("{not valid json\n", encoding="utf-8", newline="\n")
            rc_bad, out_bad, _ = run_cli(["--root", str(root), "--json", "check", "--transcript", str(bad_t)])
            self.assertEqual(rc_bad, 1)
            self.assertEqual(json.loads(out_bad)["code"], "INVALID_JSON")

            # 5. Survey docs exist & mention dogfood limitation
            en_tm = (REPO_ROOT / "docs" / "en" / "trust-model-transcripts.md").read_text(encoding="utf-8")
            zh_tm = (REPO_ROOT / "docs" / "zh" / "trust-model-transcripts.md").read_text(encoding="utf-8")
            self.assertIn("dogfood", en_tm)
            self.assertIn("Unverified", en_tm)
            self.assertIn("dogfood", zh_tm)
            self.assertIn("未验证", zh_tm)

    def test_t7_5_docs_parity_utf8_stdio_under_cp1252(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copy2(REPO_ROOT / "README.md", tmp_root / "README.md")
            shutil.copy2(REPO_ROOT / "README.zh-CN.md", tmp_root / "README.zh-CN.md")
            shutil.copy2(REPO_ROOT / "CHANGELOG.md", tmp_root / "CHANGELOG.md")
            shutil.copy2(REPO_ROOT / "CHANGELOG.zh-CN.md", tmp_root / "CHANGELOG.zh-CN.md")
            shutil.copytree(REPO_ROOT / "docs", tmp_root / "docs")
            shutil.copytree(REPO_ROOT / "tools", tmp_root / "tools")

            en_target = tmp_root / "docs" / "en" / "dialogue-protocol.md"
            en_target.write_text(
                en_target.read_text(encoding="utf-8") + "\n<!-- cp1252 drift -->\n",
                encoding="utf-8",
                newline="\n",
            )

            env = os.environ.copy()
            env["PYTHONUTF8"] = "0"
            env["PYTHONIOENCODING"] = "cp1252"
            proc = subprocess.run(
                [sys.executable, "-X", "utf8=0", str(tmp_root / "tools" / "check_docs_parity.py")],
                cwd=str(tmp_root),
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            combined = proc.stdout + proc.stderr
            self.assertIn("译文过期", combined)
            self.assertNotIn("UnicodeEncodeError", combined)
            self.assertNotIn("UnicodeDecodeError", combined)
