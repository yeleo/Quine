"""Tests for Category 8 (evidence path sandbox, excerpt normalization, and STALE detection)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from tests.helpers import append_events_cli, make_event, run_cli


class TestEvidenceSandboxAndCheck(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        run_cli(["--root", str(self.root), "init"])
        n1 = make_event("node.created", "F1", {"kind": "fact", "statement": "file fact"}, ts_offset_ms=1)
        n2 = make_event("node.created", "F2", {"kind": "fact", "statement": "second fact", "review_after": "2026-11-20"}, ts_offset_ms=2)
        self.assertEqual(append_events_cli(self.root, [n1, n2])[0], 0)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _add_path_ev(self, ev_id: str, rel_path: str, excerpt: str, ts_off: int) -> tuple[int, dict]:
        ev = make_event(
            "evidence.added",
            "F1",
            {
                "evidence_id": ev_id,
                "kind": "document",
                "method": "file inspect",
                "result": "supports",
                "observed_at": "2026-11-25",
                "reproducible": True,
                "path": rel_path,
                "excerpt": excerpt,
            },
            ts_offset_ms=ts_off,
        )
        return append_events_cli(self.root, [ev])

    def test_cat8_reject_absolute_and_parent_traversal(self) -> None:
        outside_file = Path(self._tmp.name).parent / "outside.txt"
        abs_path = str((self.root / "docs" / "sample.txt").resolve())
        (self.root / "docs").mkdir(parents=True, exist_ok=True)
        (self.root / "docs" / "sample.txt").write_text("unique marker line", encoding="utf-8", newline="\n")

        for bad_path in (abs_path, "/etc/passwd", "C:\\Windows\\win.ini", "../outside.txt", "docs/../../outside.txt"):
            code, res = self._add_path_ev("ev_bad", bad_path, "unique", 10)
            self.assertEqual(code, 1, msg=f"Should reject {bad_path}: {res}")
            self.assertEqual(res["code"], "SANDBOX_VIOLATION")
        _ = outside_file

    def test_cat8_symlink_escape_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as outside_dir:
            secret = Path(outside_dir) / "secret.txt"
            secret.write_text("top secret target", encoding="utf-8", newline="\n")
            link_path = self.root / "escape.txt"
            try:
                os.symlink(secret, link_path)
            except (OSError, NotImplementedError) as exc:
                self.skipTest(f"Symlink creation requires elevated privilege on this OS: {exc}")

            code, res = self._add_path_ev("ev_sym", "escape.txt", "top secret target", 11)
            self.assertEqual(code, 1)
            self.assertEqual(res["code"], "SANDBOX_VIOLATION")

    def test_cat8_excerpt_unique_normalization_and_stale_detection(self) -> None:
        doc = self.root / "notes.txt"
        doc.write_text(
            "Header\r\n  Python   3.12\tminimum\n  version  requirement\r\nRepeated line\nRepeated line\n",
            encoding="utf-8",
            newline="\n",
        )

        # 0 matches -> rejected
        code0, res0 = self._add_path_ev("ev0", "notes.txt", "not present", 12)
        self.assertEqual(code0, 1)
        self.assertEqual(res0["code"], "EXCERPT_NOT_UNIQUE")

        # 2 matches -> rejected
        code2, res2 = self._add_path_ev("ev2", "notes.txt", "Repeated line", 13)
        self.assertEqual(code2, 1)
        self.assertEqual(res2["code"], "EXCERPT_NOT_UNIQUE")

        # Normalized whitespace matches uniquely -> accepted + file_sha256 auto-filled
        code1, res1 = self._add_path_ev("ev1", "notes.txt", "Python 3.12 minimum version requirement", 14)
        self.assertEqual(code1, 0, msg=res1)

        run_cli(["--root", str(self.root), "rebuild"])
        code_show, show_out, _ = run_cli(["--root", str(self.root), "--json", "show", "F1"])
        self.assertEqual(code_show, 0)
        ev_stored = json.loads(show_out)["evidence"][0]
        self.assertEqual(len(ev_stored["file_sha256"]), 64)

        # Check passes before edit (and review_due warning tested with --now)
        c_ok, chk_out, _ = run_cli(["--root", str(self.root), "--json", "check", "--now", "2026-11-25T00:00:00.000Z"])
        self.assertEqual(c_ok, 0)
        warn_codes = [w["code"] for w in json.loads(chk_out)["warnings"]]
        self.assertIn("REVIEW_DUE", warn_codes)
        self.assertNotIn("EVIDENCE_STALE", warn_codes)

        # Modify file keeping excerpt -> WARN EVIDENCE_STALE with excerpt_present=True
        doc.write_text(
            "Header updated\nPython 3.12 minimum version requirement\nFooter\n",
            encoding="utf-8",
            newline="\n",
        )
        c_stale, stale_out, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(c_stale, 0)
        stale_warns = [w for w in json.loads(stale_out)["warnings"] if w["code"] == "EVIDENCE_STALE"]
        self.assertEqual(len(stale_warns), 1)
        self.assertTrue(stale_warns[0]["details"]["excerpt_present"])

        # Modify file removing excerpt -> WARN EVIDENCE_STALE with excerpt_present=False
        doc.write_text("Completely different text\n", encoding="utf-8", newline="\n")
        c_stale2, stale_out2, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(c_stale2, 0)
        stale_warns2 = [w for w in json.loads(stale_out2)["warnings"] if w["code"] == "EVIDENCE_STALE"]
        self.assertEqual(len(stale_warns2), 1)
        self.assertFalse(stale_warns2[0]["details"]["excerpt_present"])

    def test_cat8_unchanged_sha_with_broken_excerpt_is_error(self) -> None:
        doc = self.root / "fixed.txt"
        doc.write_text("hello world", encoding="utf-8", newline="\n")
        self.assertEqual(self._add_path_ev("ev_ok", "fixed.txt", "hello world", 15)[0], 0)

        # Tamper log line excerpt while keeping file_sha256 unchanged
        log_path = self.root / "quine-data" / "events" / "2026-11.jsonl"
        text = log_path.read_text(encoding="utf-8").replace('"excerpt":"hello world"', '"excerpt":"missing"')
        log_path.write_text(text, encoding="utf-8", newline="\n")

        c_err, err_out, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(c_err, 1)
        self.assertIn("EXCERPT_NOT_UNIQUE", [e["code"] for e in json.loads(err_out)["errors"]])

    def test_reopen_rejected_edge_warning_and_unknown_replay_line(self) -> None:
        rej = make_event(
            "edge.resolved",
            "F1->supports->F2",
            {"edge": {"src": "F1", "dst": "F2", "type": "supports"}, "state": "rejected", "note": "no"},
            ts_offset_ms=20,
        )
        reopen_no_reason = make_event(
            "edge.proposed",
            "F1->supports->F2",
            {"edge": {"src": "F1", "dst": "F2", "type": "supports"}, "rationale": "retry"},
            ts_offset_ms=21,
        )
        self.assertEqual(append_events_cli(self.root, [rej, reopen_no_reason])[0], 0)
        c_warn, warn_out, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(c_warn, 0)
        warn_codes = [w["code"] for w in json.loads(warn_out)["warnings"]]
        self.assertIn("REOPEN_WITHOUT_REASON", warn_codes)
        self.assertIn("UNRESOLVED_EDGE", warn_codes)

        # Unknown event type manually appended to log -> rebuild skips without crash, check errors
        log_path = self.root / "quine-data" / "events" / "2026-11.jsonl"
        with log_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(
                json.dumps(
                    {
                        "id": "1795564800099-abcdef01",
                        "ts": "2026-11-25T00:00:00.099Z",
                        "actor": {"type": "ai", "id": "x"},
                        "type": "future.event",
                        "subject": "F1",
                        "payload": {},
                        "source": {"kind": "derivation"},
                        "causes": [],
                        "schema_v": 2,
                    }
                )
                + "\n"
            )
        reb_code, reb_out, _ = run_cli(["--root", str(self.root), "--json", "rebuild", "--full"])
        self.assertEqual(reb_code, 0)
        self.assertEqual(len(json.loads(reb_out)["errors"]), 1)

        chk_code, chk_out, _ = run_cli(["--root", str(self.root), "--json", "check"])
        self.assertEqual(chk_code, 1)
        self.assertIn("UNKNOWN_EVENT_TYPE", [e["code"] for e in json.loads(chk_out)["errors"]])

    def test_deprecated_node_does_not_emit_review_due(self) -> None:
        f3 = make_event(
            "node.created",
            "F3",
            {"kind": "fact", "statement": "obsolete fact", "review_after": "2026-11-20"},
            ts_offset_ms=25,
        )
        dep = make_event(
            "node.deprecated",
            "F3",
            {"reason": "superseded by newer fact"},
            ts_offset_ms=26,
            causes=[f3["id"]],
            source={
                "kind": "human_utterance",
                "quote": "Deprecate the obsolete bootstrap fact",
                "confirmation": {
                    "quote": "Confirmed deprecating obsolete fact",
                    "readback": "Mark obsolete bootstrap fact as deprecated.",
                },
            },
        )
        self.assertEqual(append_events_cli(self.root, [f3, dep])[0], 0)

        chk_code, chk_out, err_out = run_cli(
            ["--root", str(self.root), "--json", "check", "--now", "2026-11-25T00:00:00.000Z"]
        )
        self.assertEqual(chk_code, 0, msg=f"{chk_out} {err_out}")
        chk = json.loads(chk_out)
        self.assertEqual(chk["error_count"], 0)
        review_due_subjects = [w["subject"] for w in chk["warnings"] if w["code"] == "REVIEW_DUE"]
        self.assertEqual(review_due_subjects, ["F2"])
        self.assertEqual(chk["counts"]["warnings"].get("REVIEW_DUE", 0), 1)


if __name__ == "__main__":
    unittest.main()
