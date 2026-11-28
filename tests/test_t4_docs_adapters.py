"""T4.4 & T4.5 tests: runnable dialogue example preview parity and deterministic adapter generation."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, run_cli


class TestT4DocsAndExamples(unittest.TestCase):
    def test_dialogue_examples_replay_preview_matches_en_and_zh_docs(self) -> None:
        examples_dir = REPO_ROOT / "docs" / "examples"
        ex_files = sorted(examples_dir.glob("*.json"))
        self.assertEqual(len(ex_files), 5, msg=f"unexpected examples: {ex_files}")

        en_doc = (REPO_ROOT / "docs" / "en" / "dialogue-examples.md").read_text(encoding="utf-8")
        zh_doc = (REPO_ROOT / "docs" / "zh" / "dialogue-examples.md").read_text(encoding="utf-8")

        for ex_path in ex_files:
            for lang, doc_text in (("en", en_doc), ("zh", zh_doc)):
                with self.subTest(example=ex_path.name, lang=lang):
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
