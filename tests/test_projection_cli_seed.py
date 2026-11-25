"""Tests for Categories 10 (zero-dep isolated), 11 (i18n), 13 (incremental vs full), 14 (seed)."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import REPO_ROOT, append_events_cli, make_event, run_cli


def _dump_db_tables(db_path: Path) -> dict[str, list[tuple]]:
    conn = sqlite3.connect(str(db_path))
    try:
        tables = {}
        for tbl in ("nodes", "options", "edges", "evidence", "defeaters", "searches", "cards", "replay_cursor"):
            order = {
                "nodes": "id",
                "options": "node_id, opt_key",
                "edges": "src, type, dst, option_key",
                "evidence": "evidence_id",
                "defeaters": "defeater_id",
                "searches": "event_id",
                "cards": "node_id",
                "replay_cursor": "id",
            }[tbl]
            cols = "*" if tbl != "replay_cursor" else "id, schema_version, last_event_id, last_event_ts, applied_count, fts5_available"
            tables[tbl] = conn.execute(f"SELECT {cols} FROM {tbl} ORDER BY {order}").fetchall()
        return tables
    finally:
        conn.close()


class TestIsolationI18nRebuildAndSeed(unittest.TestCase):
    def test_cat10_isolated_zero_dependency_execution(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            script = (
                "import sys; "
                f"sys.path[:0] = [{str(REPO_ROOT / 'src')!r}]; "
                "from quine_belief.cli.main import main; "
                f"rc1 = main(['--root', {tmp!r}, '--json', 'init']); "
                f"rc2 = main(['--root', {tmp!r}, '--json', 'append', '--file', {str(REPO_ROOT / 'seed' / 'seed.jsonl')!r}]); "
                f"rc3 = main(['--root', {tmp!r}, '--json', 'rebuild']); "
                f"rc4 = main(['--root', {tmp!r}, '--json', 'check']); "
                "sys.exit(0 if (rc1 == 0 and rc2 == 0 and rc3 == 0 and rc4 == 0) else 1)"
            )
            proc = subprocess.run(
                [sys.executable, "-S", "-I", "-c", script],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr + proc.stdout)

    def test_cat11_i18n_human_differs_and_json_code_identical(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["--root", str(root), "init"])

            _, out_en, _ = run_cli(["--root", str(root), "--lang", "en", "doctor"])
            _, out_zh, _ = run_cli(["--root", str(root), "--lang", "zh", "doctor"])
            self.assertNotEqual(out_en, out_zh)

            c_en, j_en_raw, _ = run_cli(["--root", str(root), "--lang", "en", "--json", "show", "NOPE"])
            c_zh, j_zh_raw, _ = run_cli(["--root", str(root), "--lang", "zh", "--json", "show", "NOPE"])
            self.assertEqual(c_en, 1)
            self.assertEqual(c_zh, 1)
            j_en = json.loads(j_en_raw)
            j_zh = json.loads(j_zh_raw)
            self.assertEqual(j_en["code"], j_zh["code"])
            self.assertEqual(set(j_en.keys()), set(j_zh.keys()))
            self.assertNotEqual(j_en["message"], j_zh["message"])

            old_env = os.environ.get("QUINE_LANG")
            try:
                os.environ["QUINE_LANG"] = "zh"
                _, env_zh_raw, _ = run_cli(["--root", str(root), "--json", "doctor"])
                self.assertIn("环境诊断", json.loads(env_zh_raw)["message"])
            finally:
                if old_env is None:
                    os.environ.pop("QUINE_LANG", None)
                else:
                    os.environ["QUINE_LANG"] = old_env

    def test_cat13_incremental_equals_full_rebuild(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["--root", str(root), "init"])

            batch1 = [
                make_event("node.created", "F1", {"kind": "fact", "statement": "alpha"}, ts_offset_ms=1),
                make_event("node.created", "D1", {"kind": "decision", "statement": "beta"}, ts_offset_ms=2),
                make_event("edge.resolved", "D1->depends->F1", {"edge": {"src": "D1", "dst": "F1", "type": "depends"}, "state": "confirmed", "note": "n"}, ts_offset_ms=3),
            ]
            self.assertEqual(append_events_cli(root, batch1)[0], 0)
            c1, out1, _ = run_cli(["--root", str(root), "--json", "rebuild"])
            self.assertEqual(c1, 0)
            self.assertEqual(json.loads(out1)["mode"], "full")  # first build creates DB

            batch2 = [
                make_event("evidence.added", "F1", {"evidence_id": "e1", "kind": "experiment", "method": "m", "result": "supports", "observed_at": "2026-11-25", "reproducible": True}, ts_offset_ms=4),
                make_event("search.recorded", "F1", {"search_kind": "defeater_search", "outcome": "none_found", "note": "ok"}, ts_offset_ms=5),
                make_event("node.created", "D2", {"kind": "decision", "statement": "gamma"}, ts_offset_ms=6),
                make_event("edge.resolved", "D2->depends->D1", {"edge": {"src": "D2", "dst": "D1", "type": "depends"}, "state": "confirmed", "note": "n2"}, ts_offset_ms=7),
            ]
            self.assertEqual(append_events_cli(root, batch2)[0], 0)
            c2, out2, _ = run_cli(["--root", str(root), "--json", "rebuild"])
            self.assertEqual(c2, 0)
            self.assertEqual(json.loads(out2)["mode"], "incremental")

            db_path = root / "quine-data" / ".cache" / "projection.sqlite"
            inc_dump = _dump_db_tables(db_path)

            c3, out3, _ = run_cli(["--root", str(root), "--json", "rebuild", "--full"])
            self.assertEqual(c3, 0)
            self.assertEqual(json.loads(out3)["mode"], "full")
            full_dump = _dump_db_tables(db_path)

            self.assertEqual(inc_dump, full_dump)

            # Out-of-order earlier event triggers automatic fallback to full rebuild
            earlier = make_event("node.created", "F0", {"kind": "fact", "statement": "earlier"}, ts_offset_ms=0)
            self.assertEqual(append_events_cli(root, [earlier])[0], 0)
            c4, out4, _ = run_cli(["--root", str(root), "--json", "rebuild"])
            self.assertEqual(c4, 0)
            self.assertEqual(json.loads(out4)["mode"], "full")
            self.assertEqual(run_cli(["--root", str(root), "show", "F0"])[0], 0)

    def test_cat14_seed_check_render_and_f3_pyyaml_modes(self) -> None:
        # Mode 1: committed seed.jsonl (with PyYAML experiment evidence -> F3 verified)
        with tempfile.TemporaryDirectory() as tmp1:
            r1 = Path(tmp1)
            run_cli(["--root", str(r1), "init"])
            c_app, out_app, err_app = run_cli(
                ["--root", str(r1), "--json", "append", "--file", str(REPO_ROOT / "seed" / "seed.jsonl")]
            )
            self.assertEqual(c_app, 0, msg=out_app + err_app)
            self.assertEqual(run_cli(["--root", str(r1), "rebuild"])[0], 0)

            chk_c, chk_out, _ = run_cli(["--root", str(r1), "--json", "check", "--now", "2026-11-25T12:00:00.000Z"])
            self.assertEqual(chk_c, 0, msg=chk_out)
            self.assertEqual(json.loads(chk_out)["error_count"], 0)

            _, f2_out, _ = run_cli(["--root", str(r1), "--json", "card", "F2"])
            self.assertEqual(json.loads(f2_out)["confidence"], "supported")

            _, f3_out, _ = run_cli(["--root", str(r1), "--json", "card", "F3"])
            self.assertEqual(json.loads(f3_out)["confidence"], "supported")

            _, f1_out, _ = run_cli(["--root", str(r1), "--json", "card", "F1"])
            self.assertEqual(json.loads(f1_out)["confidence"], "supported")

            _, f5_out, _ = run_cli(["--root", str(r1), "--json", "card", "F5"])
            self.assertEqual(json.loads(f5_out)["confidence"], "supported")

            self.assertEqual(run_cli(["--root", str(r1), "--lang", "zh", "render"])[0], 0)
            self.assertTrue((r1 / "quine-data" / "views" / "tree.md").is_file())
            self.assertTrue((r1 / "quine-data" / "views" / "cards.md").is_file())

        # Mode 2: seed generated without PyYAML -> F3 testimony only -> supported
        with tempfile.TemporaryDirectory() as tmp2:
            r2 = Path(tmp2)
            no_yaml_seed = r2 / "seed_no_yaml.jsonl"
            proc = subprocess.run(
                [sys.executable, str(REPO_ROOT / "seed" / "build_seed.py"), "--no-pyyaml", "--out", str(no_yaml_seed)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stderr)
            run_cli(["--root", str(r2), "init"])
            self.assertEqual(run_cli(["--root", str(r2), "append", "--file", str(no_yaml_seed)])[0], 0)
            self.assertEqual(run_cli(["--root", str(r2), "rebuild"])[0], 0)
            self.assertEqual(run_cli(["--root", str(r2), "check", "--now", "2026-11-25T12:00:00.000Z"])[0], 0)

            _, f3_out2, _ = run_cli(["--root", str(r2), "--json", "card", "F3"])
            f3_card2 = json.loads(f3_out2)
            self.assertEqual(f3_card2["confidence"], "supported")

    def test_search_projection_and_docs_parity_tool(self) -> None:
        from quine_belief.core.projection import get_db_path, open_readonly_db, search_nodes_projection
        from quine_belief.core.store import get_data_dir

        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            run_cli(["--root", str(r), "init"])
            run_cli(["--root", str(r), "append", "--file", str(REPO_ROOT / "seed" / "seed.jsonl")])
            run_cli(["--root", str(r), "rebuild"])
            conn = open_readonly_db(get_db_path(get_data_dir(r)))
            try:
                fts_res = search_nodes_projection(conn, "PyYAML", force_like=False)
                like_res = search_nodes_projection(conn, "PyYAML", force_like=True)
                self.assertTrue(any(item["id"] == "F3" for item in fts_res))
                self.assertEqual(fts_res, like_res)
            finally:
                conn.close()

        proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "tools" / "check_docs_parity.py")],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
