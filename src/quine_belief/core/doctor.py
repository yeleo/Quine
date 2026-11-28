"""Environment diagnostics (Python, SQLite, FTS5, and data directory status)."""

from __future__ import annotations

import platform
import sqlite3
import sys
from pathlib import Path
from typing import Any

from quine_belief.core.events import iter_event_files
from quine_belief.core.projection import (
    get_db_path,
    is_projection_fresh,
    open_readonly_db,
    probe_fts5_runtime,
)
from quine_belief.core.store import GITIGNORE_CONTENT, get_data_dir


def run_doctor(project_root: Path) -> dict[str, Any]:
    """Inspect runtime capabilities and quine-data status without modifying disk."""
    data_dir = get_data_dir(project_root)
    events_dir = data_dir / "events"
    views_dir = data_dir / "views"
    db_path = get_db_path(data_dir)
    gitignore_path = data_dir / ".gitignore"

    fts5_ok = probe_fts5_runtime()
    event_files = iter_event_files(data_dir) if events_dir.is_dir() else []

    gitignore_ok = False
    if gitignore_path.is_file():
        try:
            gi_text = gitignore_path.read_text(encoding="utf-8")
            gitignore_ok = ".cache/" in gi_text and "telemetry/" in gi_text
        except OSError:
            gitignore_ok = False

    cursor_last_id: str | None = None
    applied_count: int | None = None
    if db_path.is_file():
        try:
            conn = open_readonly_db(db_path)
            try:
                row = conn.execute(
                    "SELECT last_event_id, applied_count FROM replay_cursor WHERE id = 1"
                ).fetchone()
                if row is not None:
                    cursor_last_id = row["last_event_id"]
                    applied_count = int(row["applied_count"])
            finally:
                conn.close()
        except sqlite3.Error:
            pass

    return {
        "python_version": platform.python_version(),
        "python_executable": sys.executable,
        "python_min_required": "3.12",
        "sqlite_version": sqlite3.sqlite_version,
        "fts5_available": fts5_ok,
        "search_backend": "fts5" if fts5_ok else "like",
        "root": str(project_root),
        "data_dir_exists": data_dir.is_dir(),
        "events_dir_exists": events_dir.is_dir(),
        "views_dir_exists": views_dir.is_dir(),
        "event_files_count": len(event_files),
        "event_files": [p.name for p in event_files],
        "cache_db_exists": db_path.is_file(),
        "projection_in_sync": is_projection_fresh(project_root) if data_dir.is_dir() else False,
        "cursor_last_event_id": cursor_last_id,
        "cursor_applied_count": applied_count,
        "gitignore_ok": gitignore_ok,
        "expected_gitignore": GITIGNORE_CONTENT.strip(),
    }
