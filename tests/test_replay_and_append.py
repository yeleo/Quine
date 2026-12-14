"""Tests for Category 2 (replay determinism) and Category 3 (concurrent O_APPEND safety)."""

from __future__ import annotations

import json
import multiprocessing
import random
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import SRC_DIR, append_events_cli, make_event, run_cli

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from quine_belief.core.events import format_utc_iso_ms, generate_event_id  # noqa: E402
from quine_belief.core.store import append_prepared_events, get_data_dir  # noqa: E402


def _concurrent_append_worker(root_str: str, worker_idx: int, count: int) -> None:
    root = Path(root_str)
    data_dir = get_data_dir(root)
    base_ms = 1795564800000 + worker_idx * 100_000
    for i in range(count):
        ts_ms = base_ms + i
        ev = {
            "id": generate_event_id(ts_ms),
            "ts": format_utc_iso_ms(ts_ms),
            "actor": {"type": "ai", "id": f"worker-{worker_idx}", "model": "test"},
            "type": "node.created",
            "subject": f"W{worker_idx}-N{i}",
            "payload": {"kind": "goal", "statement": f"statement {worker_idx} {i} " + ("x" * 80)},
            "source": {"kind": "derivation", "ref": f"w{worker_idx}-{i}"},
            "causes": [],
            "schema_v": 2,
        }
        append_prepared_events(data_dir, [ev])


class TestReplayAndAppendSafety(unittest.TestCase):
    def test_cat2_replay_determinism_under_shuffled_lines_and_shards(self) -> None:
        ordered_events = [
            make_event(
                "node.created",
                "F1",
                {"kind": "fact", "statement": "base fact"},
                ts_offset_ms=10,
                ev_id="1795564800010-00000001",
            ),
            make_event(
                "node.created",
                "D1",
                {"kind": "decision", "statement": "dec 1"},
                ts_offset_ms=10,
                ev_id="1795564800010-00000002",  # same ts, tie-break by id!
            ),
            make_event(
                "evidence.added",
                "F1",
                {
                    "evidence_id": "e1",
                    "kind": "experiment",
                    "method": "m1",
                    "result": "supports",
                    "observed_at": "2026-11-25",
                    "reproducible": True,
                },
                ts_offset_ms=20,
                ev_id="1795564800020-00000003",
            ),
            make_event(
                "search.recorded",
                "F1",
                {"search_kind": "defeater_search", "outcome": "none_found", "note": "none"},
                ts_offset_ms=30,
                ev_id="1795564800030-00000004",
            ),
            make_event(
                "edge.resolved",
                "D1->depends->F1",
                {"edge": {"src": "D1", "dst": "F1", "type": "depends"}, "state": "confirmed", "note": "ok"},
                ts_offset_ms=40,
                ev_id="1795564800040-00000005",
            ),
            make_event(
                "node.revised",
                "D1",
                {"statement": "dec 1 revised", "reason": "clarify"},
                ts_offset_ms=50,
                ev_id="1795564800050-00000006",
            ),
        ]

        with tempfile.TemporaryDirectory() as dir_a, tempfile.TemporaryDirectory() as dir_b:
            root_a, root_b = Path(dir_a), Path(dir_b)
            run_cli(["--root", str(root_a), "init"])
            run_cli(["--root", str(root_b), "init"])

            code, _ = append_events_cli(root_a, ordered_events)
            self.assertEqual(code, 0)
            run_cli(["--root", str(root_a), "rebuild", "--full"])

            # Shuffle lines AND split across two separate shard files out of order in root_b
            shuffled = list(ordered_events)
            rng = random.Random(42)
            rng.shuffle(shuffled)
            shard1 = root_b / "quine-data" / "events" / "2026-10.jsonl"
            shard2 = root_b / "quine-data" / "events" / "2026-11.jsonl"
            shard1.write_text(
                "\n".join(json.dumps(e, ensure_ascii=False) for e in shuffled[:3]) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            shard2.write_text(
                "\n".join(json.dumps(e, ensure_ascii=False) for e in shuffled[3:]) + "\n",
                encoding="utf-8",
                newline="\n",
            )
            run_cli(["--root", str(root_b), "rebuild", "--full"])

            for nid in ("F1", "D1"):
                c_a, out_a, _ = run_cli(["--root", str(root_a), "--json", "card", nid])
                c_b, out_b, _ = run_cli(["--root", str(root_b), "--json", "card", nid])
                self.assertEqual(c_a, 0)
                self.assertEqual(c_b, 0)
                self.assertEqual(json.loads(out_a), json.loads(out_b))

    def test_cat3_multiprocess_concurrent_append_no_tearing(self) -> None:
        num_workers = 4
        per_worker = 1000
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            run_cli(["--root", str(root), "init"])

            ctx = multiprocessing.get_context("spawn")
            procs = [
                ctx.Process(target=_concurrent_append_worker, args=(str(root), w, per_worker))
                for w in range(num_workers)
            ]
            for p in procs:
                p.start()
            for idx, p in enumerate(procs):
                p.join(timeout=180)
                if p.exitcode is None:
                    for alive in procs:
                        if alive.is_alive():
                            alive.terminate()
                    for alive in procs:
                        alive.join(timeout=10)
                    self.fail(f"子进程 {idx} 在 180 秒内未结束")
                self.assertEqual(p.exitcode, 0)

            log_file = root / "quine-data" / "events" / "2026-11.jsonl"
            raw_bytes = log_file.read_bytes()
            self.assertNotIn(b"\r\n", raw_bytes)
            lines = raw_bytes.decode("utf-8").splitlines()
            self.assertEqual(len(lines), num_workers * per_worker)

            seen_subjects: set[str] = set()
            for line in lines:
                obj = json.loads(line)
                seen_subjects.add(obj["subject"])
            self.assertEqual(len(seen_subjects), num_workers * per_worker)


if __name__ == "__main__":
    unittest.main()
