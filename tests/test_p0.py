"""Tests for P0 requirements: rename check, seed honesty, check aggregation, NODE_OUT_UNRESOLVED."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, append_events_cli, make_event, run_cli


class TestP0RenameAndFixes(unittest.TestCase):
    def test_rename_zero_residual_and_package_entrypoint(self) -> None:
        import quine_belief
        from quine_belief.cli.main import entrypoint

        pyproject_data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        pyproject_version = pyproject_data["project"]["version"]
        self.assertEqual(quine_belief.__version__, pyproject_version)
        self.assertTrue(callable(entrypoint))

        ver_proc = subprocess.run(
            [sys.executable, "-m", "quine_belief", "--version"],
            cwd=str(REPO_ROOT),
            env={"PYTHONPATH": str(REPO_ROOT / "src")},
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(ver_proc.returncode, 0, msg=ver_proc.stderr)
        self.assertEqual(ver_proc.stdout.strip(), f"quine {quine_belief.__version__}")
        c_ver, out_ver, err_ver = run_cli(["--version"])
        self.assertEqual(c_ver, 0, msg=err_ver)
        self.assertEqual(out_ver.strip(), f"quine {quine_belief.__version__}")

        # Check CLI via python -m quine_belief
        proc = subprocess.run(
            [sys.executable, "-m", "quine_belief", "--json", "doctor"],
            cwd=str(REPO_ROOT),
            env={"PYTHONPATH": str(REPO_ROOT / "src")},
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr)
        self.assertTrue(json.loads(proc.stdout)["ok"])

        # Scan all tracked/source files excluding CHANGELOG.md so literal grep is zero everywhere.
        old_pkg = "d" + "tree"
        needles = (old_pkg, old_pkg.upper(), f"{old_pkg}-data")
        files_to_scan: list[Path] = []
        for pattern in ("src/**/*", "tests/**/*", "docs/**/*", "seed/**/*", "bench/**/*", "tools/**/*"):
            for p in REPO_ROOT.glob(pattern):
                if p.is_file() and "__pycache__" not in p.parts:
                    files_to_scan.append(p)
        for root_file in (
            "pyproject.toml",
            "CONTRIBUTING.md",
            "NOTICE",
            ".gitignore",
            "README.md",
            "README.zh-CN.md",
            ".github/workflows/ci.yml",
        ):
            p = REPO_ROOT / root_file
            if p.is_file():
                files_to_scan.append(p)

        hits: list[str] = []
        for path in sorted(set(files_to_scan)):
            text = path.read_text(encoding="utf-8")
            for idx, line in enumerate(text.splitlines(), start=1):
                low = line.lower()
                for needle in needles:
                    if needle.lower() in low:
                        hits.append(f"{path.relative_to(REPO_ROOT).as_posix()}:{idx}: {line}")
                        break
        self.assertEqual(hits, [], msg="Residual old names found:\n" + "\n".join(hits))

    def test_seed_honesty_supported_and_actor_format(self) -> None:
        seed_path = REPO_ROOT / "seed" / "seed.jsonl"
        lines = [json.loads(line) for line in seed_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        for ev in lines:
            self.assertEqual(ev["actor"], {"type": "ai", "id": "seed-builder"})
            self.assertNotIn("model", ev["actor"])
            if ev["type"] == "search.recorded" and ev["subject"] in ("F2", "F3", "F5"):
                self.fail(f"Unexpected bootstrap search.recorded on {ev['subject']}")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(run_cli(["--root", str(root), "init"])[0], 0)
            self.assertEqual(run_cli(["--root", str(root), "append", "--file", str(seed_path)])[0], 0)
            self.assertEqual(run_cli(["--root", str(root), "rebuild"])[0], 0)
            chk_code, chk_out, _ = run_cli(["--root", str(root), "--json", "check", "--now", "2026-11-25T12:00:00.000Z"])
            self.assertEqual(chk_code, 0, msg=chk_out)
            self.assertEqual(json.loads(chk_out)["error_count"], 0)
            for nid in ("F2", "F3", "F5"):
                c_code, card_out, _ = run_cli(["--root", str(root), "--json", "card", nid])
                self.assertEqual(c_code, 0)
                self.assertEqual(json.loads(card_out)["confidence"], "supported")

    def test_check_aggregation_verbose_and_json_counts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(run_cli(["--root", str(root), "init"])[0], 0)
            evs = [
                make_event(
                    "node.created",
                    f"F{i}",
                    {"kind": "fact", "statement": f"fact {i}", "review_after": "2026-11-20"},
                    ts_offset_ms=i,
                )
                for i in range(1, 6)
            ]
            self.assertEqual(append_events_cli(root, evs)[0], 0)

            # Aggregated zh output: 1 line for REVIEW_DUE with ×5, 3 examples, 另有 2 条
            c_zh, out_zh, _ = run_cli(["--root", str(root), "--lang", "zh", "check", "--now", "2026-11-25T12:00:00.000Z"])
            self.assertEqual(c_zh, 0)
            warn_lines_zh = [ln for ln in out_zh.splitlines() if "WARN [REVIEW_DUE]" in ln]
            self.assertEqual(len(warn_lines_zh), 1, msg=out_zh)
            self.assertIn("×5", warn_lines_zh[0])
            self.assertIn("另有 2 条", warn_lines_zh[0])
            self.assertIn("--verbose", warn_lines_zh[0])

            # Aggregated en output
            c_en, out_en, _ = run_cli(["--root", str(root), "--lang", "en", "check", "--now", "2026-11-25T12:00:00.000Z"])
            self.assertEqual(c_en, 0)
            warn_lines_en = [ln for ln in out_en.splitlines() if "WARN [REVIEW_DUE]" in ln]
            self.assertEqual(len(warn_lines_en), 1, msg=out_en)
            self.assertIn("×5", warn_lines_en[0])
            self.assertIn("2 more", warn_lines_en[0])

            # --verbose prints all 5 warnings
            c_verb, out_verb, _ = run_cli(
                ["--root", str(root), "--lang", "zh", "check", "--verbose", "--now", "2026-11-25T12:00:00.000Z"]
            )
            self.assertEqual(c_verb, 0)
            verb_lines = [ln for ln in out_verb.splitlines() if "WARN [REVIEW_DUE]" in ln]
            self.assertEqual(len(verb_lines), 5, msg=out_verb)

            # JSON preserves full warnings/findings and includes counts
            c_json, out_json, _ = run_cli(
                ["--root", str(root), "--json", "check", "--now", "2026-11-25T12:00:00.000Z"]
            )
            self.assertEqual(c_json, 0)
            parsed = json.loads(out_json)
            self.assertEqual(len(parsed["warnings"]), 5)
            self.assertEqual(len(parsed["findings"]), 5)
            self.assertEqual(parsed["counts"]["warnings"]["REVIEW_DUE"], 5)
            self.assertEqual(parsed["counts"]["warning_total"], 5)

    def test_node_out_unresolved_chain_and_resolutions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertEqual(run_cli(["--root", str(root), "init"])[0], 0)
            evs = [
                make_event("node.created", "F5", {"kind": "fact", "statement": "py310 eol"}, ts_offset_ms=1),
                make_event("node.created", "D5", {"kind": "decision", "statement": "use >=3.12"}, ts_offset_ms=2),
                make_event("node.created", "D6", {"kind": "decision", "statement": "another"}, ts_offset_ms=3),
                make_event(
                    "edge.resolved",
                    "D5->depends->F5",
                    {"edge": {"src": "D5", "dst": "F5", "type": "depends"}, "state": "confirmed", "note": "dep"},
                    ts_offset_ms=4,
                ),
                make_event(
                    "edge.resolved",
                    "D6->depends->F5",
                    {"edge": {"src": "D6", "dst": "F5", "type": "depends"}, "state": "confirmed", "note": "dep"},
                    ts_offset_ms=5,
                ),
                make_event(
                    "evidence.added",
                    "F5",
                    {
                        "evidence_id": "e_ref",
                        "kind": "observation",
                        "method": "test",
                        "result": "refutes",
                        "observed_at": "2026-11-25",
                        "reproducible": True,
                    },
                    ts_offset_ms=6,
                ),
            ]
            self.assertEqual(append_events_cli(root, evs)[0], 0)

            # check fails with NODE_OUT_UNRESOLVED for D5 and D6, NOT for F5 (refuted itself)
            chk_code, chk_out, _ = run_cli(["--root", str(root), "--json", "check"])
            self.assertEqual(chk_code, 1)
            errs = json.loads(chk_out)["errors"]
            unresolved = [e for e in errs if e["code"] == "NODE_OUT_UNRESOLVED"]
            self.assertEqual({e["subject"] for e in unresolved}, {"D5", "D6"})
            chains = {e["subject"]: e["details"]["chain"] for e in unresolved}
            self.assertEqual(chains["D5"], "D5 ← F5(refuted)")
            self.assertEqual(chains["D6"], "D6 ← F5(refuted)")

            # Resolve D5 by rejecting the edge, and resolve D6 by node.deprecated
            res_evs = [
                make_event(
                    "edge.resolved",
                    "D5->depends->F5",
                    {"edge": {"src": "D5", "dst": "F5", "type": "depends"}, "state": "rejected", "note": "drop"},
                    ts_offset_ms=7,
                ),
                make_event("node.deprecated", "D6", {"reason": "obsolete"}, ts_offset_ms=8),
            ]
            self.assertEqual(append_events_cli(root, res_evs)[0], 0)
            chk_code2, chk_out2, _ = run_cli(["--root", str(root), "--json", "check"])
            self.assertEqual(chk_code2, 0, msg=chk_out2)
            self.assertEqual(json.loads(chk_out2)["error_count"], 0)


if __name__ == "__main__":
    unittest.main()
