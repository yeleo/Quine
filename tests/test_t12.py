"""T12 unit tests: error next-step guidance, ops-schema, README links, notice braces, and ops-example zh."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import run_cli


class TestT12ErrorNextSteps(unittest.TestCase):
    def _init_root(self) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        c_init, out_i, err_i = run_cli(["--root", str(root), "--json", "init"])
        self.assertEqual(c_init, 0, msg=f"{out_i} {err_i}")
        return root

    def test_t12_error_next_steps_bilingual_and_no_quote_echo(self) -> None:
        root = self._init_root()
        unique_quote = "UNIQUE_PROBE_QUOTE_DO_NOT_ECHO_12345"

        # 1. CONFIRMATION_REQUIRED (general node.created + decision revise)
        ops_missing_conf = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "Test confirmation required hint",
                    "source": {"kind": "human_utterance", "quote": unique_quote},
                }
            ],
        }
        for lang, req_tokens in (
            ("en", ("readback", "quote", "same_as_quote: true", "quine ops-example")),
            ("zh", ("readback", "quote", "same_as_quote: true", "quine ops-example")),
        ):
            code, out, _ = run_cli(
                ["--root", str(root), "--lang", lang, "--json", "apply", "--actor-type", "ai", "--actor-id", "t12-bot"],
                stdin_text=json.dumps(ops_missing_conf, ensure_ascii=False),
            )
            self.assertEqual(code, 1)
            res = json.loads(out)
            self.assertEqual(res["code"], "CONFIRMATION_REQUIRED")
            self.assertNotIn(unique_quote, res["message"])
            for tok in req_tokens:
                self.assertIn(tok, res["message"], msg=res)

        # 2. General HUMAN_GATE_VIOLATION (deprecate_node with derivation)
        seed_ops = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "id": "G1",
                    "kind": "goal",
                    "statement": "Seed goal",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Create seed goal",
                        "confirmation": {"quote": "Confirmed seed goal", "readback": "Create goal G1"},
                    },
                }
            ],
        }
        c_p, out_p, _ = run_cli(
            ["--root", str(root), "--json", "apply", "--actor-type", "ai", "--actor-id", "t12-bot"],
            stdin_text=json.dumps(seed_ops),
        )
        self.assertEqual(c_p, 0)
        digest = json.loads(out_p)["digest"]
        c_c, _, _ = run_cli(
            [
                "--root",
                str(root),
                "--json",
                "apply",
                "--actor-type",
                "ai",
                "--actor-id",
                "t12-bot",
                "--commit",
                "--expect-digest",
                digest,
            ],
            stdin_text=json.dumps(seed_ops),
        )
        self.assertEqual(c_c, 0)

        ops_gate_fail = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "deprecate_node",
                    "id": "G1",
                    "reason": "test general gate hint",
                    "source": {"kind": "derivation", "ref": unique_quote},
                }
            ],
        }
        for lang, req_tokens in (
            ("en", ("paraphrase", "quote", "source.confirmation", "quine ops-example")),
            ("zh", ("复述", "原话", "quote", "source.confirmation", "quine ops-example")),
        ):
            code, out, _ = run_cli(
                ["--root", str(root), "--lang", lang, "--json", "apply", "--actor-type", "ai", "--actor-id", "t12-bot"],
                stdin_text=json.dumps(ops_gate_fail),
            )
            self.assertEqual(code, 1)
            res = json.loads(out)
            self.assertEqual(res["code"], "HUMAN_GATE_VIOLATION")
            self.assertNotIn(unique_quote, res["message"])
            for tok in req_tokens:
                self.assertIn(tok, res["message"], msg=res)

        # 3. DIGEST_MISMATCH
        ops_changed = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "kind": "conjecture",
                    "statement": "Changed statement triggers digest mismatch",
                    "falsifier": "Benchmark fails",
                    "source": {"kind": "derivation"},
                }
            ],
        }
        for lang, req_tokens in (
            ("en", ("without '--commit'", "digest", "confirm again")),
            ("zh", ("不带 '--commit'", "重新预览", "新摘要", "重新确认")),
        ):
            code, out, _ = run_cli(
                [
                    "--root",
                    str(root),
                    "--lang",
                    lang,
                    "--json",
                    "apply",
                    "--actor-type",
                    "ai",
                    "--actor-id",
                    "t12-bot",
                    "--commit",
                    "--expect-digest",
                    "0" * 64,
                ],
                stdin_text=json.dumps(ops_changed),
            )
            self.assertEqual(code, 1)
            res = json.loads(out)
            self.assertEqual(res["code"], "DIGEST_MISMATCH")
            for tok in req_tokens:
                self.assertIn(tok, res["message"], msg=res)

        # 4. NODE_NOT_FOUND
        for lang, req_tokens in (
            ("en", ("quine tree", "quine questions", "quine next-id <kind>")),
            ("zh", ("quine tree", "quine questions", "quine next-id <kind>")),
        ):
            code, out, _ = run_cli(["--root", str(root), "--lang", lang, "--json", "show", "D999"])
            self.assertEqual(code, 1)
            res = json.loads(out)
            self.assertEqual(res["code"], "NODE_NOT_FOUND")
            for tok in req_tokens:
                self.assertIn(tok, res["message"], msg=res)

    def test_t12_ops_schema_documents_source_confirmation_fields(self) -> None:
        conf_keys = ("quote", "readback", "same_as_quote", "first_reaction", "rounds")
        for lang in ("en", "zh"):
            code_h, out_h, _ = run_cli(["--lang", lang, "ops-schema"])
            self.assertEqual(code_h, 0)
            self.assertIn("source.confirmation", out_h)
            for k in conf_keys:
                self.assertIn(k, out_h, msg=f"missing {k} in human {lang} ops-schema")

            code_j, out_j, _ = run_cli(["--lang", lang, "--json", "ops-schema"])
            self.assertEqual(code_j, 0)
            conf = json.loads(out_j)["ops_schema"]["source_schema"]["confirmation"]
            self.assertEqual(set(conf.keys()), set(conf_keys))
            for k in conf_keys:
                self.assertIsInstance(conf[k], str)
                self.assertTrue(conf[k].strip())
            self.assertIn("accepted_as_is", conf["first_reaction"])
            self.assertIn("edited", conf["first_reaction"])

    def test_t12_readme_five_minute_quickstart_links(self) -> None:
        en_text = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
        zh_text = (Path(__file__).resolve().parent.parent / "README.zh-CN.md").read_text(encoding="utf-8")
        for tok in (
            "Five-minute quickstart",
            "docs/en/install.md",
            "docs/en/cli.md",
            "docs/en/dialogue-examples.md",
            "quine ops-example",
            "quine ops-schema",
        ):
            self.assertIn(tok, en_text)
        for tok in (
            "五分钟上手",
            "docs/zh/install.md",
            "docs/zh/cli.md",
            "docs/zh/dialogue-examples.md",
            "quine ops-example",
            "quine ops-schema",
        ):
            self.assertIn(tok, zh_text)

    def test_t12_default_actor_notice_no_double_braces(self) -> None:
        root = self._init_root()
        ops = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "kind": "conjecture",
                    "statement": "Check default actor notice braces",
                    "falsifier": "Braces test fails",
                    "source": {"kind": "derivation"},
                }
            ],
        }
        for lang in ("en", "zh"):
            code_h, out_h, _ = run_cli(
                ["--root", str(root), "--lang", lang, "apply"],
                stdin_text=json.dumps(ops),
            )
            self.assertEqual(code_h, 0, msg=out_h)
            self.assertIn('{"type":"ai","id":"unspecified"}', out_h)
            self.assertNotIn("{{", out_h)
            self.assertNotIn("}}", out_h)

            code_j, out_j, _ = run_cli(
                ["--root", str(root), "--lang", lang, "--json", "apply"],
                stdin_text=json.dumps(ops),
            )
            self.assertEqual(code_j, 0, msg=out_j)
            notice = json.loads(out_j)["actor_notice"]
            self.assertEqual(notice.count('{"type":"ai","id":"unspecified"}'), 1)
            self.assertNotIn("{{", notice)
            self.assertNotIn("}}", notice)
