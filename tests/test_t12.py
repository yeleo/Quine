"""T12 unit tests: error next-step guidance, ops-schema, README links, notice braces, and ops-example zh."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests.helpers import make_event, run_cli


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

    def test_t12_ops_example_zh_starter_and_cli_help_note(self) -> None:
        root = self._init_root()
        c_en, out_en, _ = run_cli(["--lang", "en", "ops-example"])
        c_zh, out_zh, _ = run_cli(["--lang", "zh", "ops-example"])
        self.assertEqual(c_en, 0)
        self.assertEqual(c_zh, 0)
        doc_en = json.loads(out_en)
        doc_zh = json.loads(out_zh)

        # 1. Exact schema key parity between EN and ZH starter examples; step 5 avoids same_as_quote
        self.assertEqual(set(doc_en.keys()), set(doc_zh.keys()))
        self.assertEqual(len(doc_en["ops"]), 5)
        self.assertEqual(len(doc_zh["ops"]), 5)
        for idx, (op_en, op_zh) in enumerate(zip(doc_en["ops"], doc_zh["ops"], strict=True), 1):
            self.assertEqual(set(op_en.keys()), set(op_zh.keys()), msg=f"op #{idx} keys differ")
            self.assertEqual(set(op_en["source"].keys()), set(op_zh["source"].keys()), msg=f"op #{idx} source keys differ")
            if "confirmation" in op_en["source"]:
                self.assertEqual(
                    set(op_en["source"]["confirmation"].keys()),
                    set(op_zh["source"]["confirmation"].keys()),
                    msg=f"op #{idx} confirmation keys differ",
                )
        for label, doc in (("en", doc_en), ("zh", doc_zh)):
            step5_conf = doc["ops"][4]["source"]["confirmation"]
            self.assertNotIn("same_as_quote", step5_conf, msg=label)
            self.assertTrue(doc["ops"][4]["source"]["quote"].strip())
            self.assertTrue(step5_conf["quote"].strip())
            self.assertTrue(step5_conf["readback"].strip())

        # 2. Chinese starter workflow passes quine apply preview as a batch and step-by-step
        self.assertIn("示例", out_zh)
        c_full, out_full, err_full = run_cli(
            ["--root", str(root), "--lang", "zh", "--json", "apply", "--actor-type", "ai", "--actor-id", "t12-bot"],
            stdin_text=json.dumps(doc_zh, ensure_ascii=False),
        )
        self.assertEqual(c_full, 0, msg=f"{out_full} {err_full}")

        step_root = self._init_root()
        for step_idx, op_item in enumerate(doc_zh["ops"], 1):
            step_doc = json.dumps({"schema": doc_zh["schema"], "ops": [op_item]}, ensure_ascii=False)
            c_p, out_p, err_p = run_cli(
                ["--root", str(step_root), "--lang", "zh", "--json", "apply", "--actor-type", "ai", "--actor-id", "t12-bot"],
                stdin_text=step_doc,
            )
            self.assertEqual(c_p, 0, msg=f"step #{step_idx} preview failed: {out_p} {err_p}")
            dig = json.loads(out_p)["digest"]
            c_c, out_c, err_c = run_cli(
                [
                    "--root",
                    str(step_root),
                    "--lang",
                    "zh",
                    "--json",
                    "apply",
                    "--actor-type",
                    "ai",
                    "--actor-id",
                    "t12-bot",
                    "--commit",
                    "--expect-digest",
                    dig,
                ],
                stdin_text=step_doc,
            )
            self.assertEqual(c_c, 0, msg=f"step #{step_idx} commit failed: {out_c} {err_c}")

        # 3. Single-op example stays English even with --lang zh; --json ops-example still works
        c_single, out_single, _ = run_cli(["--lang", "zh", "ops-example", "promote"])
        self.assertEqual(c_single, 0)
        self.assertIn("Confirm C1 as fact based on E1", out_single)
        c_json_zh, out_json_zh, _ = run_cli(["--lang", "zh", "--json", "ops-example"])
        self.assertEqual(c_json_zh, 0)
        self.assertEqual(json.loads(out_json_zh)["example"], doc_zh)

        # 4. Chinese starter human quotes do not appear anywhere in dogfood or docs/examples
        repo_root = Path(__file__).resolve().parent.parent
        existing_quotes: set[str] = set()
        for base in (repo_root / "dogfood" / "quine-data" / "events", repo_root / "docs" / "examples"):
            for p in base.rglob("*.json*"):
                raw = p.read_text(encoding="utf-8")
                items = [json.loads(ln) for ln in raw.splitlines() if ln.strip()] if p.suffix == ".jsonl" else json.loads(raw).get("ops", [])
                for item in items:
                    src = item.get("source") or {}
                    if src.get("quote"):
                        existing_quotes.add(src["quote"])
                    if (src.get("confirmation") or {}).get("quote"):
                        existing_quotes.add(src["confirmation"]["quote"])

        for op_item in doc_zh["ops"]:
            src = op_item["source"]
            if src.get("quote"):
                self.assertNotIn(src["quote"], existing_quotes)
            if (src.get("confirmation") or {}).get("quote"):
                self.assertNotIn(src["confirmation"]["quote"], existing_quotes)

        # 5. cli.md documents English-only --help
        cli_en = (repo_root / "docs" / "en" / "cli.md").read_text(encoding="utf-8")
        cli_zh = (repo_root / "docs" / "zh" / "cli.md").read_text(encoding="utf-8")
        self.assertIn("English only", cli_en)
        self.assertIn("仅提供英文", cli_zh)

    def test_t12_hearsay_only_guidance_in_cli_docs(self) -> None:
        repo_root = Path(__file__).resolve().parent.parent
        cli_en = (repo_root / "docs" / "en" / "cli.md").read_text(encoding="utf-8")
        cli_zh = (repo_root / "docs" / "zh" / "cli.md").read_text(encoding="utf-8")
        for tok in ("Handling `WARN [HEARSAY_ONLY]`", "add_evidence", "exits `0`", "document", "observed_firsthand"):
            self.assertIn(tok, cli_en)
        for tok in ("处置 `WARN [HEARSAY_ONLY]`", "add_evidence", "退出码", "document", "observed_firsthand"):
            self.assertIn(tok, cli_zh)

    def test_utf8_bom_accepted_across_user_json_inputs_and_ledger_preserved(self) -> None:
        from quine_belief.core.events import iter_event_files
        from quine_belief.core.store import get_data_dir, load_config, load_graph_state_from_log

        root = self._init_root()
        ops_doc = {
            "schema": "quine-ops/1",
            "ops": [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "BOM input acceptance goal",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "Please accept UTF-8 BOM operations files",
                        "confirmation": {
                            "quote": "Confirm adding BOM goal",
                            "readback": "Add goal to accept UTF-8 BOM operations files.",
                        },
                    },
                }
            ],
        }
        ops_text = json.dumps(ops_doc, ensure_ascii=False, indent=2)
        ops_nobom = root.parent / "ops_nobom.json"
        ops_bom = root.parent / "ops_bom.json"
        ops_nobom.write_text(ops_text, encoding="utf-8", newline="\n")
        ops_bom.write_bytes(b"\xef\xbb\xbf" + ops_text.encode("utf-8"))

        # 1. quine apply --file with UTF-8 BOM matches non-BOM digest and commits cleanly
        c_nb, out_nb, err_nb = run_cli(
            ["--root", str(root), "--json", "apply", "--file", str(ops_nobom), "--actor-type", "ai", "--actor-id", "bom-test"]
        )
        self.assertEqual(c_nb, 0, msg=f"{out_nb} {err_nb}")
        dig_nb = json.loads(out_nb)["digest"]

        c_prev, out_prev, err_prev = run_cli(
            ["--root", str(root), "--json", "apply", "--file", str(ops_bom), "--actor-type", "ai", "--actor-id", "bom-test"]
        )
        self.assertEqual(c_prev, 0, msg=f"{out_prev} {err_prev}")
        self.assertEqual(json.loads(out_prev)["digest"], dig_nb)

        # BOM-only file still produces EMPTY_INPUT rather than INVALID_JSON
        bom_empty = root.parent / "ops_bom_empty.json"
        bom_empty.write_bytes(b"\xef\xbb\xbf   \n")
        c_emp, out_emp, _ = run_cli(["--root", str(root), "--json", "apply", "--file", str(bom_empty)])
        self.assertNotEqual(c_emp, 0)
        self.assertEqual(json.loads(out_emp)["code"], "EMPTY_INPUT")

        # 2. quine apply stdin with leading UTF-8 BOM matches digest and --commit via BOM file works
        c_stdin, out_stdin, err_stdin = run_cli(
            ["--root", str(root), "--json", "apply", "--actor-type", "ai", "--actor-id", "bom-test"],
            stdin_text="\ufeff" + ops_text,
        )
        self.assertEqual(c_stdin, 0, msg=f"{out_stdin} {err_stdin}")
        self.assertEqual(json.loads(out_stdin)["digest"], dig_nb)

        c_com, out_com, err_com = run_cli(
            [
                "--root",
                str(root),
                "--json",
                "apply",
                "--file",
                str(ops_bom),
                "--actor-type",
                "ai",
                "--actor-id",
                "bom-test",
                "--commit",
                "--expect-digest",
                dig_nb,
            ]
        )
        self.assertEqual(c_com, 0, msg=f"{out_com} {err_com}")

        # 3. quine append --file (single JSON with BOM) and stdin (JSONL with BOM)
        ev_file_item = make_event(
            "node.created",
            "F1",
            {"kind": "fact", "statement": "Fact via BOM append file"},
            ts_offset_ms=100,
            source={
                "kind": "human_utterance",
                "quote": "fact quote from file",
                "confirmation": {"quote": "confirm file fact", "readback": "Fact from BOM file"},
            },
        )
        ev_bom_file = root.parent / "event_bom.json"
        ev_bom_file.write_bytes(b"\xef\xbb\xbf" + json.dumps(ev_file_item, ensure_ascii=False, indent=2).encode("utf-8"))
        c_ap_f, out_ap_f, err_ap_f = run_cli(["--root", str(root), "--json", "append", "--file", str(ev_bom_file)])
        self.assertEqual(c_ap_f, 0, msg=f"{out_ap_f} {err_ap_f}")

        ev_stdin_item = make_event(
            "node.created",
            "F2",
            {"kind": "fact", "statement": "Fact via BOM append stdin"},
            ts_offset_ms=200,
            source={
                "kind": "human_utterance",
                "quote": "fact quote from stdin",
                "confirmation": {"quote": "confirm stdin fact", "readback": "Fact from BOM stdin"},
            },
        )
        c_ap_s, out_ap_s, err_ap_s = run_cli(
            ["--root", str(root), "--json", "append"],
            stdin_text="\ufeff" + json.dumps(ev_stdin_item, ensure_ascii=False) + "\n",
        )
        self.assertEqual(c_ap_s, 0, msg=f"{out_ap_s} {err_ap_s}")

        # Ledger format under quine-data/events/*.jsonl must NOT emit UTF-8 BOM
        data_dir = get_data_dir(root)
        ev_files = iter_event_files(data_dir)
        self.assertTrue(ev_files)
        for ef in ev_files:
            raw = ef.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), msg=f"Event log unexpectedly wrote BOM: {ef}")

        # 4. quine check --transcript FILE with UTF-8 BOM
        tr_bom = root.parent / "transcript_bom.jsonl"
        tr_lines = [
            json.dumps({"role": "user", "text": "Please accept UTF-8 BOM operations files"}, ensure_ascii=False),
            json.dumps({"role": "user", "text": "Confirm adding BOM goal"}, ensure_ascii=False),
            json.dumps({"role": "user", "text": "fact quote from file"}, ensure_ascii=False),
            json.dumps({"role": "user", "text": "confirm file fact"}, ensure_ascii=False),
            json.dumps({"role": "user", "text": "fact quote from stdin"}, ensure_ascii=False),
            json.dumps({"role": "user", "text": "confirm stdin fact"}, ensure_ascii=False),
        ]
        tr_bom.write_bytes(b"\xef\xbb\xbf" + ("\n".join(tr_lines) + "\n").encode("utf-8"))
        c_tr, out_tr, err_tr = run_cli(
            ["--root", str(root), "--json", "check", "--now", "2026-12-04T00:00:00Z", "--transcript", str(tr_bom)]
        )
        self.assertEqual(c_tr, 0, msg=f"{out_tr} {err_tr}")

        # 5. quine-data/config.json with UTF-8 BOM loads cleanly via load_config & CLI commands
        cfg_path = data_dir / "config.json"
        cfg_path.write_bytes(b"\xef\xbb\xbf" + b'{"redaction": "warn", "telemetry": "off"}')
        loaded_cfg = load_config(data_dir)
        self.assertEqual(loaded_cfg, {"redaction": "warn", "telemetry": "off"})

        # 6. Event-log ledger reader keeps strict plain UTF-8 format (BOM in events/*.jsonl still surfaces issues)
        bom_ledger_root = self._init_root()
        bad_ledger = get_data_dir(bom_ledger_root) / "events" / "2026-11.jsonl"
        bad_ledger.write_bytes(b"\xef\xbb\xbf" + json.dumps(ev_file_item, ensure_ascii=False).encode("utf-8") + b"\n")
        _, ledger_issues = load_graph_state_from_log(get_data_dir(bom_ledger_root))
        self.assertTrue(ledger_issues, msg="quine-data/events/*.jsonl should keep strict non-BOM event-log format")
