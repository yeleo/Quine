"""Shared helpers for Quine unittest suite (stdlib only)."""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from quine_belief.cli.main import main as cli_main  # noqa: E402
from quine_belief.core.events import format_utc_iso_ms, generate_event_id  # noqa: E402

BASE_TS_MS = 1795564800000  # 2026-11-25T00:00:00.000Z


def make_event(
    ev_type: str,
    subject: str,
    payload: dict[str, Any],
    *,
    ts_offset_ms: int = 0,
    ev_id: str | None = None,
    ts: str | None = None,
    actor: dict[str, Any] | None = None,
    source: dict[str, Any] | None = None,
    causes: list[str] | None = None,
    schema_v: Any = 2,
) -> dict[str, Any]:
    ts_ms = BASE_TS_MS + ts_offset_ms
    return {
        "id": ev_id if ev_id is not None else generate_event_id(ts_ms),
        "ts": ts if ts is not None else format_utc_iso_ms(ts_ms),
        "actor": actor if actor is not None else {"type": "human", "id": "tester"},
        "type": ev_type,
        "subject": subject,
        "payload": payload,
        "source": source if source is not None else {"kind": "human_utterance", "quote": "test fact"},
        "causes": list(causes) if causes is not None else [],
        "schema_v": schema_v,
    }


def run_cli(args: list[str], *, stdin_text: str | None = None) -> tuple[int, str, str]:
    out_buf = io.StringIO()
    err_buf = io.StringIO()
    old_stdin = sys.stdin
    try:
        if stdin_text is not None:
            sys.stdin = io.StringIO(stdin_text)
        with redirect_stdout(out_buf), redirect_stderr(err_buf):
            code = cli_main(args)
    finally:
        sys.stdin = old_stdin
    return code, out_buf.getvalue(), err_buf.getvalue()


def append_events_cli(root: Path, events: list[dict[str, Any]]) -> tuple[int, dict[str, Any]]:
    payload = "\n".join(json.dumps(e, ensure_ascii=False) for e in events) + "\n"
    code, out, err = run_cli(["--root", str(root), "--json", "append"], stdin_text=payload)
    parsed = json.loads(out) if out.strip() else {"raw_err": err}
    return code, parsed


def snapshot_tree_bytes(directory: Path) -> dict[str, bytes]:
    snap: dict[str, bytes] = {}
    for p in sorted(directory.rglob("*")):
        if p.is_file():
            snap[p.relative_to(directory).as_posix()] = p.read_bytes()
    return snap


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
