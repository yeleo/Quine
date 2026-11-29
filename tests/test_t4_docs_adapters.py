"""T4.4 & T4.5 tests: runnable dialogue example preview parity and deterministic adapter generation."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, run_cli


class TestT4DocsAndExamples(unittest.TestCase):
    def test_dialogue_examples_replay_preview_matches_en_and_zh_docs(self) -> None:
        examples_dir = REPO_ROOT / "docs" / "examples"
        all_json = sorted(examples_dir.glob("*.json"))
        en_files = sorted(examples_dir.glob("*.en.json"))
        zh_files = sorted(examples_dir.glob("*.zh.json"))
        self.assertEqual(len(en_files), 9, msg=f"unexpected en examples: {en_files}")
        self.assertEqual(len(zh_files), 9, msg=f"unexpected zh examples: {zh_files}")
        self.assertEqual(len(all_json), 18, msg=f"unexpected unsplit examples: {all_json}")
        self.assertEqual(
            [p.name.removesuffix(".en.json") for p in en_files],
            [p.name.removesuffix(".zh.json") for p in zh_files],
        )

        en_doc = (REPO_ROOT / "docs" / "en" / "dialogue-examples.md").read_text(encoding="utf-8")
        zh_doc = (REPO_ROOT / "docs" / "zh" / "dialogue-examples.md").read_text(encoding="utf-8")

        def _extract_prose(doc_text: str) -> str:
            parts: list[str] = []
            in_fence = False
            for line in doc_text.splitlines():
                if line.startswith("```"):
                    in_fence = not in_fence
                    continue
                if not in_fence:
                    parts.append(line)
            return "\n".join(parts)

        for lang, ex_list, doc_text in (("en", en_files, en_doc), ("zh", zh_files, zh_doc)):
            prose = _extract_prose(doc_text)
            for ex_path in ex_list:
                with self.subTest(example=ex_path.name, lang=lang):
                    self.assertIn(ex_path.name, doc_text)
                    ops_obj = json.loads(ex_path.read_text(encoding="utf-8"))
                    for idx, op in enumerate(ops_obj["ops"], start=1):
                        src = op.get("source", {})
                        if isinstance(src.get("quote"), str) and src["quote"]:
                            self.assertIn(src["quote"], prose, msg=f"{ex_path.name} op#{idx} quote missing from prose")
                        conf = src.get("confirmation", {})
                        if isinstance(conf, dict) and isinstance(conf.get("quote"), str) and conf["quote"]:
                            self.assertIn(conf["quote"], prose, msg=f"{ex_path.name} op#{idx} confirmation.quote missing from prose")

                    with tempfile.TemporaryDirectory() as tmp:
                        troot = Path(tmp)
                        c_init, _, err_init = run_cli(["--root", str(troot), "init"])
                        self.assertEqual(c_init, 0, msg=err_init)
                        c_prev, out_prev, err_prev = run_cli(
                            [
                                "--root",
                                str(troot),
                                "--lang",
                                lang,
                                "apply",
                                "--file",
                                str(ex_path),
                                "--actor-type",
                                "ai",
                                "--actor-id",
                                "quine-agent",
                            ]
                        )
                        self.assertEqual(c_prev, 0, msg=err_prev)
                        block = out_prev.rstrip("\n")
                        self.assertIn(f"```text\n{block}\n```", doc_text)

    def test_adapters_build_byte_parity_and_dirty_template_failure(self) -> None:
        build_script = REPO_ROOT / "adapters" / "build.py"
        self.assertTrue(build_script.is_file())

        # 1. Regenerating into committed tree must match byte-for-byte
        ok_proc = subprocess.run(
            [sys.executable, str(build_script), "--check"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(ok_proc.returncode, 0, msg=ok_proc.stdout + ok_proc.stderr)

        # 2. Verify all 4 platforms + STATUS.md present, no mcp_config.json anywhere, no CRLF, AGENTS.md <= 12 lines
        adapters_dir = REPO_ROOT / "adapters"
        self.assertFalse((adapters_dir / "deepseek-agent-desktop").exists())
        for platform in ("antigravity", "claude-code", "codex", "deepseek-harness"):
            status_file = adapters_dir / platform / "STATUS.md"
            self.assertTrue(status_file.is_file(), msg=f"Missing {status_file}")
            status_txt = status_file.read_text(encoding="utf-8")
            self.assertIn("2026-11-28", status_txt)
            self.assertIn("Unused Optional Capabilities", status_txt)
        self.assertTrue((adapters_dir / "deepseek-harness" / ".dsh" / "skills" / "quine" / "SKILL.md").is_file())
        self.assertIn("v2.1.277", (adapters_dir / "claude-code" / "STATUS.md").read_text(encoding="utf-8"))
        for f in adapters_dir.rglob("*"):
            if f.is_file():
                self.assertNotEqual(f.name, "mcp_config.json")
                self.assertNotIn(b"\r\n", f.read_bytes(), msg=f"CRLF found in {f}")

        agents_lines = (adapters_dir / "AGENTS.md").read_text(encoding="utf-8").splitlines()
        self.assertLessEqual(len(agents_lines), 12)
        self.assertIn("quine-data/", agents_lines[0])

        # 3. Modifying a template in adapters/src/ without regenerating must fail --check
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copytree(adapters_dir, tmp_root / "adapters")
            tpl = tmp_root / "adapters" / "src" / "skill_body.md"
            tpl.write_text(tpl.read_text(encoding="utf-8") + "\n<!-- unbuilt edit -->\n", encoding="utf-8", newline="\n")

            fail_proc = subprocess.run(
                [sys.executable, str(tmp_root / "adapters" / "build.py"), "--check"],
                cwd=str(tmp_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertNotEqual(fail_proc.returncode, 0, msg=fail_proc.stdout + fail_proc.stderr)
            self.assertIn("OUT_OF_SYNC", fail_proc.stderr)

            # Rebuilding resolves mismatch
            regen_proc = subprocess.run(
                [sys.executable, str(tmp_root / "adapters" / "build.py")],
                cwd=str(tmp_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(regen_proc.returncode, 0, msg=regen_proc.stdout + regen_proc.stderr)
            pass_again = subprocess.run(
                [sys.executable, str(tmp_root / "adapters" / "build.py"), "--check"],
                cwd=str(tmp_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(pass_again.returncode, 0, msg=pass_again.stdout + pass_again.stderr)

    def test_tree_from_and_root_semantic_separation(self) -> None:
        # Global/subcommand --root always points to project directory; --from names the starting node ID
        code, out, err = run_cli(
            ["--root", str(REPO_ROOT / "dogfood"), "--json", "tree", "--from", "D15", "--direction", "up"]
        )
        self.assertEqual(code, 0, msg=f"{out} {err}")
        payload = json.loads(out)
        self.assertEqual(payload["root"]["id"], "D15")

        # Subcommand-position --root also refers to project directory alongside --from
        code2, out2, err2 = run_cli(
            ["tree", "--root", str(REPO_ROOT / "dogfood"), "--json", "--from", "D5", "--direction", "down"]
        )
        self.assertEqual(code2, 0, msg=f"{out2} {err2}")
        self.assertEqual(json.loads(out2)["root"]["id"], "D5")

        # Passing non-existent directory to --root fails cleanly with ROOT_MISSING / NOT_INITIALIZED, not node lookup
        with tempfile.TemporaryDirectory() as tmp:
            bad_root = Path(tmp) / "D15"
            c_bad, out_bad, _ = run_cli(["--json", "tree", "--root", str(bad_root), "--from", "D15", "--direction", "up"])
            self.assertEqual(c_bad, 2, msg=out_bad)
