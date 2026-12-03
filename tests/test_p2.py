from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from quine_belief.cli.main import main
from tests.helpers import REPO_ROOT


class TestP2(unittest.TestCase):
    def test_11_11_dogfood_store_check_and_c5_refuted(self) -> None:
        dogfood_root = REPO_ROOT / "dogfood"
        data_dir = dogfood_root / "quine-data"
        self.assertTrue((data_dir / ".gitignore").is_file())
        self.assertIn(".cache/", (data_dir / ".gitignore").read_text(encoding="utf-8"))
        self.assertTrue((data_dir / "views" / "tree.md").is_file())
        self.assertTrue((data_dir / "views" / "cards.md").is_file())

        # Check via CLI against dogfood/
        import io
        from contextlib import redirect_stdout

        f = io.StringIO()
        with redirect_stdout(f):
            rc = main(["--root", str(dogfood_root), "--json", "check"])
        self.assertEqual(rc, 0)
        chk = json.loads(f.getvalue())
        self.assertTrue(chk["ok"])
        error_codes = [item["code"] for item in chk["errors"]]
        self.assertNotIn("NODE_OUT_UNRESOLVED", error_codes)
        self.assertEqual(chk["errors"], [])

        # C5 should be derived refuted & out without causing NODE_OUT_UNRESOLVED
        fc5 = io.StringIO()
        with redirect_stdout(fc5):
            self.assertEqual(main(["--root", str(dogfood_root), "--json", "card", "C5"]), 0)
        c5 = json.loads(fc5.getvalue())
        self.assertEqual(c5["confidence"], "refuted")
        self.assertEqual(c5["validity"], "out")
        self.assertFalse(c5["needs_review"])

        # D5 options and D15 under D5[3.12]
        fd5 = io.StringIO()
        with redirect_stdout(fd5):
            self.assertEqual(main(["--root", str(dogfood_root), "--json", "card", "D5"]), 0)
        d5_opts = {o["key"]: o["state"] for o in json.loads(fd5.getvalue())["options"]}
        self.assertEqual(d5_opts, {"3.10": "rejected", "3.11": "rejected", "3.12": "chosen"})

        fd15 = io.StringIO()
        with redirect_stdout(fd15):
            self.assertEqual(main(["--root", str(dogfood_root), "--json", "card", "D15"]), 0)
        d15 = json.loads(fd15.getvalue())
        self.assertEqual(d15["validity"], "in")
        self.assertEqual(
            d15["under"],
            {"decision_id": "D5", "option": "3.12", "decision_validity": "in", "option_state": "chosen"},
        )

    def test_11_12_docs_parity_pass_and_stale_fail(self) -> None:
        script = REPO_ROOT / "tools" / "check_docs_parity.py"
        ok_proc = subprocess.run(
            [sys.executable, str(script)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(ok_proc.returncode, 0, ok_proc.stdout + ok_proc.stderr)
        self.assertIn("dialogue-protocol.md", ok_proc.stdout)
        self.assertIn("related-work.md", ok_proc.stdout)
        self.assertIn("OK: CHANGELOG.zh-CN.md matches CHANGELOG.md", ok_proc.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            shutil.copy2(REPO_ROOT / "README.md", tmp_root / "README.md")
            shutil.copy2(REPO_ROOT / "README.zh-CN.md", tmp_root / "README.zh-CN.md")
            shutil.copy2(REPO_ROOT / "CHANGELOG.md", tmp_root / "CHANGELOG.md")
            shutil.copy2(REPO_ROOT / "CHANGELOG.zh-CN.md", tmp_root / "CHANGELOG.zh-CN.md")
            shutil.copytree(REPO_ROOT / "docs", tmp_root / "docs")
            shutil.copytree(REPO_ROOT / "tools", tmp_root / "tools")

            en_target = tmp_root / "docs" / "en" / "dialogue-protocol.md"
            orig_doc = en_target.read_text(encoding="utf-8")
            en_target.write_text(orig_doc + "\n<!-- drift -->\n", encoding="utf-8", newline="\n")

            fail_proc = subprocess.run(
                [sys.executable, str(tmp_root / "tools" / "check_docs_parity.py")],
                cwd=str(tmp_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(fail_proc.returncode, 1)
            combined = fail_proc.stdout + fail_proc.stderr
            self.assertTrue("译文过期" in combined or "stale" in combined.lower(), combined)

            # Restore docs/en/dialogue-protocol.md and drift CHANGELOG.md independently
            en_target.write_text(orig_doc, encoding="utf-8", newline="\n")
            cl_target = tmp_root / "CHANGELOG.md"
            cl_target.write_text(cl_target.read_text(encoding="utf-8") + "\n<!-- changelog drift -->\n", encoding="utf-8", newline="\n")

            cl_fail = subprocess.run(
                [sys.executable, str(tmp_root / "tools" / "check_docs_parity.py")],
                cwd=str(tmp_root),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(cl_fail.returncode, 1)
            cl_combined = cl_fail.stdout + cl_fail.stderr
            self.assertIn("CHANGELOG.zh-CN.md", cl_combined)
            self.assertTrue("译文过期" in cl_combined or "stale" in cl_combined.lower(), cl_combined)

    def test_adapters_and_p2_zero_residual(self) -> None:
        agents = REPO_ROOT / "adapters" / "AGENTS.md"
        skill = REPO_ROOT / "adapters" / "antigravity" / "skills" / "quine" / "SKILL.md"
        self.assertTrue(agents.is_file())
        self.assertTrue(skill.is_file())
        agent_lines = agents.read_text(encoding="utf-8").splitlines()
        self.assertGreater(len(agent_lines), 0)
        self.assertLessEqual(len(agent_lines), 12)
        skill_text = skill.read_text(encoding="utf-8")
        self.assertTrue(skill_text.startswith("---\n"))
        self.assertIn("name: quine\n", skill_text)
        self.assertIn("description:", skill_text)

        legacy = "d" + "tree"
        for sub in ("adapters", "docs", "dogfood", ".github"):
            base = REPO_ROOT / sub
            for path in base.rglob("*"):
                if not path.is_file() or ".cache" in path.parts:
                    continue
                content = path.read_text(encoding="utf-8").lower()
                self.assertNotIn(legacy, content, f"Residual legacy name found in {path}")
