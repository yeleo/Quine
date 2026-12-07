"""Regression tests for T8 tracked generic privacy scanner and pattern rules."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SCAN_SCRIPT = REPO_ROOT / "tools" / "scan_privacy.py"
GENERIC_PATTERNS = REPO_ROOT / "tools" / "privacy_patterns.generic.json"


def _load_scanner_module() -> Any:
    spec = importlib.util.spec_from_file_location("quine_scan_privacy", SCAN_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _format_redacted_findings(findings: list[dict[str, Any]]) -> str:
    return ", ".join(f"{f['path']}:{f['line']}[{f['pattern_id']}]" for f in findings)


class TestT8PrivacyRegression(unittest.TestCase):
    def test_generic_pattern_config_and_allowlist_rationale(self) -> None:
        cfg = json.loads(GENERIC_PATTERNS.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(cfg.get("patterns", [])), 5)
        self.assertIn("@users.noreply.github.com", cfg.get("email_suffix_allowlist", []))

        allowlist = cfg.get("literal_allowlist", [])
        self.assertGreaterEqual(len(allowlist), 1)
        for entry in allowlist:
            self.assertIsInstance(entry, dict)
            self.assertIsInstance(entry.get("path"), str)
            self.assertTrue(entry["path"].strip())
            self.assertIsInstance(entry.get("substring"), str)
            self.assertTrue(entry["substring"])
            self.assertIsInstance(entry.get("reason"), str)
            self.assertTrue(entry["reason"].strip())

    def test_tracked_worktree_and_self_scan_clean(self) -> None:
        scanner = _load_scanner_module()
        files, mode = scanner.iter_worktree_files(REPO_ROOT)
        self.assertIn(mode, {"git_ls_files", "filesystem_walk"})
        for expected_rel in (
            "tools/scan_privacy.py",
            "tools/privacy_patterns.generic.json",
            "tests/test_t8_privacy_regression.py",
        ):
            self.assertIn(expected_rel, files)

        report = scanner.scan_worktree(REPO_ROOT, GENERIC_PATTERNS)
        self.assertEqual(
            report["total_matches"],
            0,
            f"Privacy scan findings (matched text intentionally omitted): "
            f"{_format_redacted_findings(report['findings'])}",
        )

    def test_positive_self_check_synthetic_and_no_echo(self) -> None:
        scanner = _load_scanner_module()
        synth_user = "alice" + "_demo"
        synth_email_user = "alice" + ".tester"
        synth_domain = "acme-" + "corp.invalid"
        synth_email = synth_email_user + "@" + synth_domain
        synth_win_user = "X" + ":\\" + "Us" + "ers\\" + synth_user + "\\docs\\note.md"
        synth_win_appdata = "X" + ":\\" + "App" + "Data\\Local\\Tool"
        synth_posix_home = "/ho" + "me/" + synth_user + "/workspace"
        synth_posix_users = "/Us" + "ers/" + synth_user + "/Desktop"
        synth_wsl_mnt = "/mn" + "t/" + "d/" + "work/repo"

        lines = [
            f"contact={synth_email}",
            f"win={synth_win_user}",
            f"cfg={synth_win_appdata}",
            f"posix1={synth_posix_home}",
            f"posix2={synth_posix_users}",
            f"wsl={synth_wsl_mnt}",
        ]

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "sample.txt"
            target.write_text("\n".join(lines) + "\n", encoding="utf-8")

            report = scanner.scan_worktree(root, GENERIC_PATTERNS)
            self.assertEqual(report["discovery_mode"], "filesystem_walk")
            counts = report["counts_by_pattern"]
            self.assertEqual(counts["GEN01_non_noreply_email"], 1)
            self.assertEqual(counts["GEN02_win_users_path"], 1)
            self.assertEqual(counts["GEN03_win_programdata_appdata"], 1)
            self.assertEqual(counts["GEN04_posix_home_users"], 2)
            self.assertEqual(counts["GEN05_wsl_mnt_path"], 1)

            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCAN_SCRIPT),
                    "--worktree-only",
                    "--fail-on-worktree",
                    "--patterns",
                    str(GENERIC_PATTERNS),
                    "--repo",
                    str(root),
                ],
                capture_output=True,
                check=False,
            )
            self.assertEqual(proc.returncode, 1)
            combined_out = (
                proc.stdout.decode("utf-8", errors="replace")
                + "\n"
                + proc.stderr.decode("utf-8", errors="replace")
            )
            # CLI output must only report metadata (path, line, pattern_id, count), never matched text.
            for secret_piece in (
                synth_user,
                synth_email_user,
                synth_domain,
                "App" + "Data\\Local\\Tool",
                "work/repo",
            ):
                self.assertNotIn(secret_piece, combined_out)

            parsed = json.loads(proc.stdout.decode("utf-8"))
            self.assertEqual(len(parsed["findings"]), 6)
            for item in parsed["findings"]:
                self.assertEqual(set(item.keys()), {"path", "line", "pattern_id", "count"})

    def test_allowlists_and_placeholders_permitted(self) -> None:
        scanner = _load_scanner_module()
        safe_lines = [
            "ci_home=" + "/ho" + "me/runner/work/Quine/Quine",
            "doc_home=" + "/ho" + "me/user/project",
            "mac_placeholder=" + "/Us" + "ers/<name>/Documents",
            "var_home=" + "/ho" + "me/${USER}/project",
            "win_placeholder=" + "X" + ":\\" + "Us" + "ers\\<user>\\docs",
            "env_placeholder=%USERPROFILE%\\.gemini\\tmp\\<id>",
            "noreply=7627720+demo@users.noreply.github.com",
            "doc_email=author@example.com",
            "win_system=C:\\Windows\\win.ini",
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            # Put win_system inside the specifically allowlisted relative path.
            scoped = root / "tests" / "test_sandbox_and_check.py"
            scoped.parent.mkdir(parents=True, exist_ok=True)
            scoped.write_text('PATH = "C:\\Windows\\win.ini"\n', encoding="utf-8")

            notes = root / "docs" / "guide.md"
            notes.parent.mkdir(parents=True, exist_ok=True)
            notes.write_text("\n".join(safe_lines[:-1]) + "\n", encoding="utf-8")

            report = scanner.scan_worktree(root, GENERIC_PATTERNS)
            self.assertEqual(
                report["total_matches"],
                0,
                f"Unexpected findings in allowlisted/placeholder text: "
                f"{_format_redacted_findings(report['findings'])}",
            )

    def test_no_git_dir_fallback_scans_without_skipping(self) -> None:
        scanner = _load_scanner_module()
        synth_posix = "/ho" + "me/" + "bob_example/notes.txt"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertFalse((root / ".git").exists())
            (root / "README.md").write_text("# Source archive\n", encoding="utf-8")
            nested = root / "sub" / "leak.txt"
            nested.parent.mkdir(parents=True, exist_ok=True)
            nested.write_text(f"ok\n{synth_posix}\n", encoding="utf-8")
            # Binary and ignored cache dirs should not abort text traversal.
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "mod.pyc").write_bytes(b"\x00\x01\x02")
            (root / "img.bin").write_bytes(b"\x00\xff\x00")

            report = scanner.scan_worktree(root, GENERIC_PATTERNS)
            self.assertEqual(report["discovery_mode"], "filesystem_walk")
            self.assertEqual(report["files_scanned"], 2)
            self.assertEqual(report["total_matches"], 1)
            self.assertEqual(
                report["findings"],
                [{"path": "sub/leak.txt", "line": 2, "pattern_id": "GEN04_posix_home_users", "count": 1}],
            )

    def test_cp1252_console_non_crash_with_non_ascii(self) -> None:
        synth_posix = "/ho" + "me/" + "charlie_test/data"
        env = dict(os.environ)
        env["PYTHONUTF8"] = "0"
        env["PYTHONIOENCODING"] = "cp1252"

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cn_file = root / "文档_隐私检查.md"
            cn_file.write_text("# 测试中文内容\n无敏感路径。\n", encoding="utf-8")

            clean_proc = subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8=0",
                    str(SCAN_SCRIPT),
                    "--worktree-only",
                    "--fail-on-worktree",
                    "--patterns",
                    str(GENERIC_PATTERNS),
                    "--repo",
                    str(root),
                ],
                env=env,
                capture_output=True,
                check=False,
            )
            self.assertEqual(
                clean_proc.returncode,
                0,
                clean_proc.stderr.decode("utf-8", errors="replace"),
            )
            clean_json = json.loads(clean_proc.stdout.decode("utf-8"))
            self.assertEqual(clean_json["total_matches"], 0)

            cn_hit = root / "中文命中.txt"
            cn_hit.write_text(f"path={synth_posix}\n", encoding="utf-8")
            hit_proc = subprocess.run(
                [
                    sys.executable,
                    "-X",
                    "utf8=0",
                    str(SCAN_SCRIPT),
                    "--worktree-only",
                    "--fail-on-worktree",
                    "--patterns",
                    str(GENERIC_PATTERNS),
                    "--repo",
                    str(root),
                ],
                env=env,
                capture_output=True,
                check=False,
            )
            self.assertEqual(hit_proc.returncode, 1)
            hit_stderr = hit_proc.stderr.decode("utf-8", errors="replace")
            self.assertNotIn("UnicodeEncodeError", hit_stderr)
            self.assertNotIn("UnicodeDecodeError", hit_stderr)
            hit_json = json.loads(hit_proc.stdout.decode("utf-8"))
            self.assertEqual(hit_json["total_matches"], 1)
            self.assertEqual(hit_json["findings"][0]["path"], "中文命中.txt")

    def test_github_web_merge_committer_email_allowlist_exact(self) -> None:
        cfg = json.loads(GENERIC_PATTERNS.read_text(encoding="utf-8"))
        self.assertEqual(cfg.get("email_suffix_allowlist"), ["@users.noreply.github.com", "@example.com"])
        allowlist = cfg.get("email_allowlist", [])
        self.assertEqual(len(allowlist), 1)
        allow_email = str(allowlist[0])
        local_part, domain = allow_email.split("@", 1)
        self.assertEqual(local_part, "noreply")
        self.assertFalse(allow_email.lower().endswith("@users.noreply.github.com"))

        if (REPO_ROOT / ".git").exists():
            chk = subprocess.run(
                ["git", "rev-parse", "--verify", "efa3066^{commit}"],
                cwd=REPO_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )
            if chk.returncode == 0:
                ce = subprocess.check_output(
                    ["git", "log", "-1", "efa3066", "--format=%ce"],
                    cwd=REPO_ROOT,
                    text=True,
                ).strip()
                self.assertEqual(allow_email, ce)

        scanner = _load_scanner_module()
        expected_sha256 = hashlib.sha256(GENERIC_PATTERNS.read_bytes()).hexdigest()

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)

            def _commit(file_name: str, content: str, msg: str, *, ae: str, ce: str, an: str = "Demo", cn: str = "GitHub") -> None:
                (repo / file_name).write_text(content, encoding="utf-8")
                subprocess.run(["git", "add", file_name], cwd=repo, check=True, capture_output=True)
                env = dict(os.environ)
                env["GIT_AUTHOR_NAME"] = an
                env["GIT_AUTHOR_EMAIL"] = ae
                env["GIT_COMMITTER_NAME"] = cn
                env["GIT_COMMITTER_EMAIL"] = ce
                subprocess.run(
                    ["git", "-c", f"user.name={cn}", "-c", f"user.email={ce}", "commit", "-m", msg],
                    cwd=repo,
                    env=env,
                    check=True,
                    capture_output=True,
                )

            users_noreply = "7627720+demo" + "@users.noreply.github.com"
            _commit("README.md", "# Demo\n", "Merge test PR", ae=users_noreply, ce=allow_email)

            rep_clean = scanner.scan_repository(repo, GENERIC_PATTERNS)
            self.assertEqual(rep_clean["patterns_file_sha256"], expected_sha256)
            self.assertEqual(rep_clean["results"]["GEN01_non_noreply_email"]["commit_meta_matches"], 0)
            self.assertEqual(rep_clean["results"]["GEN01_non_noreply_email"]["worktree_matches"], 0)

            # Same domain non-allowlisted noreply, non-noreply on same domain, and arbitrary domain must still match GEN01.
            same_domain_other_noreply = "other-noreply" + "@" + domain
            other_domain_noreply = "noreply" + "@acme-" + "other.invalid"
            personal_email = "alice.tester" + "@acme-" + "corp.invalid"

            _commit("f1.txt", "1\n", "c1", ae=users_noreply, ce=same_domain_other_noreply, cn="Bot")
            self.assertEqual(
                scanner.scan_repository(repo, GENERIC_PATTERNS)["results"]["GEN01_non_noreply_email"]["commit_meta_matches"],
                1,
            )
            _commit("f2.txt", "2\n", "c2", ae=users_noreply, ce=other_domain_noreply, cn="Bot")
            self.assertEqual(
                scanner.scan_repository(repo, GENERIC_PATTERNS)["results"]["GEN01_non_noreply_email"]["commit_meta_matches"],
                2,
            )
            _commit("f3.txt", "3\n", "c3", ae=users_noreply, ce=personal_email, cn="Alice")
            self.assertEqual(
                scanner.scan_repository(repo, GENERIC_PATTERNS)["results"]["GEN01_non_noreply_email"]["commit_meta_matches"],
                3,
            )


if __name__ == "__main__":
    unittest.main()
