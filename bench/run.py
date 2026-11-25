#!/usr/bin/env python3
"""Run Quine benchmarks and report measured performance numbers."""

from __future__ import annotations

import argparse
import json
import os
import platform
import sqlite3
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
BENCH_DIR = REPO_ROOT / "bench"
for p in (str(SRC_DIR), str(BENCH_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from gen_events import append_incremental_events, generate_dataset  # noqa: E402
from quine_belief.core.graph import analyze_impact  # noqa: E402
from quine_belief.core.projection import probe_fts5_runtime, rebuild_projection  # noqa: E402
from quine_belief.core.store import init_data_dir  # noqa: E402


def _bench_scale(events_count: int, nodes_count: int) -> dict[str, object]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        init_data_dir(root)
        events_dir = root / "quine-data" / "events"
        log_path = generate_dataset(events_dir, num_nodes=nodes_count, num_events=events_count, seed=42)
        log_bytes = log_path.stat().st_size

        tracemalloc.start()
        t0 = time.perf_counter()
        full_res = rebuild_projection(root, full=True)
        full_sec = time.perf_counter() - t0
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        append_incremental_events(events_dir, num_nodes=nodes_count, append_count=1000, start_seq=events_count + 100)
        t1 = time.perf_counter()
        inc_res = rebuild_projection(root, full=False)
        inc_sec = time.perf_counter() - t1

        return {
            "events": events_count,
            "nodes": nodes_count,
            "log_bytes": log_bytes,
            "log_mib": round(log_bytes / (1024 * 1024), 3),
            "full_rebuild_sec": round(full_sec, 4),
            "peak_memory_tracemalloc_mib": round(peak_bytes / (1024 * 1024), 3),
            "incremental_1000_mode": inc_res["mode"],
            "incremental_1000_sec": round(inc_sec, 4),
            "rebuilt_nodes": full_res["nodes"],
        }


def _bench_impact_100k() -> dict[str, object]:
    nodes = 100_000
    events = 450_000  # 100k nodes + 300k edges (avg out-degree 3) + 50k evidence
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        init_data_dir(root)
        events_dir = root / "quine-data" / "events"
        generate_dataset(events_dir, num_nodes=nodes, num_events=events, seed=99, avg_out_degree=3.0)
        rebuild_projection(root, full=True)

        # Measure impact on a root node (N0, wide transitive cone) and mid-graph node (N50000)
        t0 = time.perf_counter()
        res_n0 = analyze_impact(root, "N0")
        sec_n0 = time.perf_counter() - t0

        t1 = time.perf_counter()
        res_mid = analyze_impact(root, "N50000")
        sec_mid = time.perf_counter() - t1

        return {
            "nodes": nodes,
            "avg_out_degree": 3.0,
            "events": events,
            "impact_N0_sec": round(sec_n0, 4),
            "impact_N0_will_be_out": len(res_n0["will_be_out"]),
            "impact_N50000_sec": round(sec_mid, 4),
            "impact_N50000_will_be_out": len(res_mid["will_be_out"]),
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Quine benchmarks")
    parser.add_argument(
        "--scales",
        default="10000,100000,1000000",
        help="Comma-separated event counts (default: 10000,100000,1000000)",
    )
    parser.add_argument("--skip-impact", action="store_true", help="Skip 100k impact benchmark")
    args = parser.parse_args()

    scales = [int(s.strip()) for s in args.scales.split(",") if s.strip()]
    fts5_ok = probe_fts5_runtime()

    report: dict[str, object] = {
        "platform": platform.platform(),
        "os_name": os.name,
        "python_version": platform.python_version(),
        "sqlite_version": sqlite3.sqlite_version,
        "fts5_available": fts5_ok,
        "memory_metric": "tracemalloc.get_traced_memory()[1] (Python allocations only)",
        "c3_observation_evidence": {
            "subject": "C3",
            "kind": "observation",
            "method": "sqlite3 FTS5 virtual table probe",
            "result": "supports" if fts5_ok else "refutes",
            "observed_at": "2026-11-25",
            "reproducible": True,
            "excerpt": f"sqlite={sqlite3.sqlite_version}, fts5_available={fts5_ok}",
        },
        "scales": [],
    }

    scale_results = []
    for ev_cnt in scales:
        nodes_cnt = max(100, ev_cnt // 5)
        res = _bench_scale(ev_cnt, nodes_cnt)
        scale_results.append(res)
        print(json.dumps({"scale": res}, ensure_ascii=False), flush=True)
    report["scales"] = scale_results

    if not args.skip_impact:
        imp_res = _bench_impact_100k()
        report["impact_100k_deg3"] = imp_res
        print(json.dumps({"impact_100k_deg3": imp_res}, ensure_ascii=False), flush=True)

    print("=== FULL BENCHMARK REPORT ===", flush=True)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
