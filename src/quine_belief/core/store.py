"""Event log storage: initialization and atomic O_APPEND writes."""

from __future__ import annotations

import contextlib
import os
import time
from pathlib import Path
from typing import Any, Iterator

from quine_belief.core.errors import UsageError
from quine_belief.core.events import iter_events_sorted, serialize_event
from quine_belief.core.models import GraphState, ReplayIssue

DATA_DIR_NAME = "quine-data"
GITIGNORE_CONTENT = ".cache/\n"


def get_data_dir(project_root: Path) -> Path:
    return project_root / DATA_DIR_NAME


def require_initialized_data_dir(project_root: Path) -> Path:
    """Verify project_root and quine-data exist; raise UsageError (exit 2) otherwise."""
    if not project_root.is_dir():
        raise UsageError("ROOT_MISSING", "err.root_missing", root=str(project_root))
    data_dir = get_data_dir(project_root)
    if not data_dir.is_dir() or not (data_dir / "events").is_dir():
        raise UsageError("NOT_INITIALIZED", "err.not_initialized", root=str(project_root))
    return data_dir


def init_data_dir(project_root: Path) -> dict[str, object]:
    """Idempotently initialize quine-data/{events,views,.cache} and .gitignore without overwriting."""
    if not project_root.exists():
        project_root.mkdir(parents=True, exist_ok=True)
    elif not project_root.is_dir():
        raise UsageError("ROOT_MISSING", "err.root_missing", root=str(project_root))

    data_dir = get_data_dir(project_root)
    events_dir = data_dir / "events"
    views_dir = data_dir / "views"
    cache_dir = data_dir / ".cache"
    gitignore_path = data_dir / ".gitignore"

    events_dir.mkdir(parents=True, exist_ok=True)
    views_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    gitignore_created = False
    if not gitignore_path.exists():
        with gitignore_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(GITIGNORE_CONTENT)
        gitignore_created = True

    return {
        "data_dir": str(data_dir),
        "events_dir": str(events_dir),
        "views_dir": str(views_dir),
        "cache_dir": str(cache_dir),
        "gitignore_path": str(gitignore_path),
        "gitignore_created": gitignore_created,
    }


def load_graph_state_from_log(data_dir: Path) -> tuple[GraphState, list[ReplayIssue]]:
    """Replay all events from quine-data/events/*.jsonl into a GraphState."""
    from quine_belief.core.derive import replay_events_to_state

    issues: list[ReplayIssue] = []
    events_iter = iter_events_sorted(data_dir, issues)
    state = replay_events_to_state(events_iter, issues)
    return state, issues


@contextlib.contextmanager
def _windows_append_lock(lock_path: Path) -> Iterator[None]:
    """Serialize O_APPEND writes across Windows processes (CRT O_APPEND seek+write is non-atomic)."""
    if os.name != "nt":
        yield
        return

    import msvcrt

    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(os.fspath(lock_path), os.O_RDWR | os.O_CREAT | os.O_BINARY, 0o644)
    try:
        while True:
            try:
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                time.sleep(0.002)
        try:
            yield
        finally:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally:
        os.close(fd)


def append_prepared_events(data_dir: Path, events: list[dict[str, Any]]) -> list[str]:
    """Append serialized events atomically via O_APPEND + single os.write + fsync per line."""
    events_dir = data_dir / "events"
    events_dir.mkdir(parents=True, exist_ok=True)
    cache_dir = data_dir / ".cache"

    written_files: set[str] = set()
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY  # Ensure Windows writes raw LF bytes without CRLF translation

    for event in events:
        month_key = str(event["ts"])[:7]  # YYYY-MM
        target_path = events_dir / f"{month_key}.jsonl"
        lock_path = cache_dir / f"{month_key}.append.lock"
        line_bytes = serialize_event(event).encode("utf-8")

        with _windows_append_lock(lock_path):
            fd = os.open(os.fspath(target_path), flags, 0o644)
            try:
                written = os.write(fd, line_bytes)
                if written != len(line_bytes):
                    raise OSError(f"Partial os.write ({written} != {len(line_bytes)})")
                os.fsync(fd)
            finally:
                os.close(fd)
        written_files.add(target_path.name)

    return sorted(written_files)
