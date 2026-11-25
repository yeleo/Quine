#!/usr/bin/env python3
"""Synthetic benchmark event generator for dtree."""

from __future__ import annotations

import argparse
import json
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE_TS_MS = 1795564800000  # 2026-11-25T00:00:00.000Z


def _format_ts(ts_ms: int) -> str:
    sec, ms = divmod(ts_ms, 1000)
    dt = datetime.fromtimestamp(sec, tz=timezone.utc)
    return f"{dt.strftime('%Y-%m-%dT%H:%M:%S')}.{ms:03d}Z"


def generate_dataset(
    out_dir: Path,
    *,
    num_nodes: int,
    num_events: int,
    seed: int = 42,
    avg_out_degree: float = 3.0,
    start_seq: int = 0,
    filename: str = "2026-11.jsonl",
) -> Path:
    """Generate a deterministic DAG dataset of schema_v=2 events."""
    if num_events < num_nodes:
        raise ValueError("num_events must be >= num_nodes")

    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / filename
    rng = random.Random(seed)
    actor = {"type": "ai", "id": "bench", "model": "synthetic"}
    source = {"kind": "derivation", "ref": f"bench-seed-{seed}"}

    seq = start_seq

    def make_line(ev_type: str, subject: str, payload: dict[str, object]) -> str:
        nonlocal seq
        ts_ms = BASE_TS_MS + seq
        ev_id = f"{ts_ms:013d}-{seq & 0xFFFFFFFF:08x}"
        seq += 1
        obj = {
            "actor": actor,
            "causes": [],
            "id": ev_id,
            "payload": payload,
            "schema_v": 2,
            "source": source,
            "subject": subject,
            "ts": _format_ts(ts_ms),
            "type": ev_type,
        }
        return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"

    kinds = ("fact", "decision", "conjecture", "goal")
    target_edges = min(int(round(num_nodes * avg_out_degree)), max(0, num_events - num_nodes))
    remaining_ev = num_events - num_nodes - target_edges

    with target.open("w", encoding="utf-8", newline="\n") as fh:
        # 1. Node creation events
        for i in range(num_nodes):
            kind = kinds[i % len(kinds)]
            payload: dict[str, object] = {
                "kind": kind,
                "statement": f"Benchmark node N{i} statement for synthetic evaluation",
            }
            if kind == "conjecture":
                payload["falsifier"] = f"Observation refuting N{i}"
            fh.write(make_line("node.created", f"N{i}", payload))

        # 2. Acyclic confirmed depends edges (src > dst guarantees DAG)
        if num_nodes > 1 and target_edges > 0:
            for edge_idx in range(target_edges):
                src_idx = 1 + (edge_idx % (num_nodes - 1))
                round_idx = edge_idx // (num_nodes - 1)
                span = min(src_idx, 256)
                if edge_idx % 5 == 0 and src_idx > 256:
                    dst_idx = rng.randint(0, src_idx - 1)
                else:
                    offset = 1 + ((round_idx * 17 + rng.randint(0, max(0, min(7, span - 1)))) % span)
                    dst_idx = max(0, src_idx - offset)
                fh.write(
                    make_line(
                        "edge.resolved",
                        f"N{src_idx}->depends->N{dst_idx}",
                        {
                            "edge": {"src": f"N{src_idx}", "dst": f"N{dst_idx}", "type": "depends"},
                            "note": "bench",
                            "state": "confirmed",
                        },
                    )
                )

        # 3. Evidence events for remaining budget
        for ev_idx in range(remaining_ev):
            nid = f"N{ev_idx % num_nodes}"
            fh.write(
                make_line(
                    "evidence.added",
                    nid,
                    {
                        "evidence_id": f"ev-{start_seq + ev_idx}",
                        "kind": "observation",
                        "method": "bench-probe",
                        "observed_at": "2026-11-25",
                        "reproducible": True,
                        "result": "supports",
                    },
                )
            )

    return target


def append_incremental_events(
    out_dir: Path,
    *,
    num_nodes: int,
    append_count: int = 1000,
    start_seq: int = 2_000_000,
    filename: str = "2026-11.jsonl",
) -> Path:
    """Append additional valid evidence/revision events to measure incremental rebuild."""
    target = out_dir / filename
    actor = {"type": "ai", "id": "bench", "model": "synthetic"}
    source = {"kind": "derivation", "ref": "bench-inc"}
    seq = start_seq

    with target.open("a", encoding="utf-8", newline="\n") as fh:
        for idx in range(append_count):
            ts_ms = BASE_TS_MS + seq
            ev_id = f"{ts_ms:013d}-{seq & 0xFFFFFFFF:08x}"
            seq += 1
            nid = f"N{(idx * 7) % num_nodes}"
            obj = {
                "actor": actor,
                "causes": [],
                "id": ev_id,
                "payload": {
                    "evidence_id": f"ev-inc-{start_seq + idx}",
                    "kind": "observation",
                    "method": "incremental-probe",
                    "observed_at": "2026-11-25",
                    "reproducible": True,
                    "result": "supports",
                },
                "schema_v": 2,
                "source": source,
                "subject": nid,
                "ts": _format_ts(ts_ms),
                "type": "evidence.added",
            }
            fh.write(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate synthetic dtree benchmark logs")
    parser.add_argument("--nodes", type=int, default=20000, help="Number of nodes")
    parser.add_argument("--events", type=int, default=100000, help="Total number of events")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--out", required=True, help="Target events directory")
    args = parser.parse_args()
    out = generate_dataset(Path(args.out), num_nodes=args.nodes, num_events=args.events, seed=args.seed)
    print(f"Generated {args.events} events ({args.nodes} nodes) at {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
