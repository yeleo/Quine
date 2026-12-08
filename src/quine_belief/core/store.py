"""Event log storage: initialization, config.json, and atomic O_APPEND writes."""

from __future__ import annotations

import contextlib
import json
import os
import threading
import time
from pathlib import Path
from typing import Any, Iterator

from quine_belief.core.errors import BusinessError, UsageError
from quine_belief.core.events import iter_events_sorted, serialize_event
from quine_belief.core.models import (
    CONFIG_ALLOWED_KEYS,
    REDACTION_MODES,
    TELEMETRY_MODES,
    GraphState,
    ReplayIssue,
)

DATA_DIR_NAME = "quine-data"
GITIGNORE_CONTENT = ".cache/\ntelemetry/\n"
CONFIG_FILENAME = "config.json"
DEFAULT_CONFIG: dict[str, str] = {"redaction": "on", "telemetry": "on"}
_ACTIVE_LOCKS: set[str] = set()
_ACTIVE_LOCKS_GUARD = threading.Lock()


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
    config_path = data_dir / CONFIG_FILENAME

    events_dir.mkdir(parents=True, exist_ok=True)
    views_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    gitignore_created = False
    if not gitignore_path.exists():
        with gitignore_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(GITIGNORE_CONTENT)
        gitignore_created = True

    config_created = False
    if not config_path.exists():
        with config_path.open("w", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2) + "\n")
        config_created = True

    return {
        "data_dir": str(data_dir),
        "events_dir": str(events_dir),
        "views_dir": str(views_dir),
        "cache_dir": str(cache_dir),
        "gitignore_path": str(gitignore_path),
        "gitignore_created": gitignore_created,
        "config_path": str(config_path),
        "config_created": config_created,
    }


def load_config(data_dir: Path) -> dict[str, Any]:
    """Load and validate quine-data/config.json; defaults to {'redaction': 'on'} if absent."""
    config_path = data_dir / CONFIG_FILENAME
    if not config_path.exists():
        return dict(DEFAULT_CONFIG)
    try:
        raw_text = config_path.read_text(encoding="utf-8-sig")
        obj = json.loads(raw_text)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BusinessError("CONFIG_ERROR", "err.config_invalid", detail=str(exc)) from exc
    if not isinstance(obj, dict):
        raise BusinessError("CONFIG_ERROR", "err.config_invalid", detail="config.json must be a JSON object")

    unknown = sorted(set(obj.keys()) - CONFIG_ALLOWED_KEYS)
    if unknown:
        raise BusinessError("UNKNOWN_FIELD", "err.config_unknown_fields", fields=", ".join(unknown))

    redaction = obj.get("redaction", DEFAULT_CONFIG["redaction"])
    if not isinstance(redaction, str) or redaction not in REDACTION_MODES:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.config_field",
            field="redaction",
            detail="must be 'on', 'warn', or 'off'",
        )
    telemetry = obj.get("telemetry", DEFAULT_CONFIG["telemetry"])
    if not isinstance(telemetry, str) or telemetry not in TELEMETRY_MODES:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.config_field",
            field="telemetry",
            detail="must be 'on' or 'off'",
        )
    return {"redaction": redaction, "telemetry": telemetry}


def load_graph_state_from_log(
    data_dir: Path, *, collect_sensitive: bool = False
) -> tuple[GraphState, list[ReplayIssue]]:
    """Replay all events from quine-data/events/*.jsonl into a GraphState."""
    from quine_belief.core.derive import replay_events_to_state

    issues: list[ReplayIssue] = []
    events_iter = iter_events_sorted(data_dir, issues)
    state = replay_events_to_state(events_iter, issues, collect_sensitive=collect_sensitive)
    return state, issues


@contextlib.contextmanager
def acquire_write_lock(data_dir: Path) -> Iterator[None]:
    """Cross-platform exclusive file lock across processes (re-entrant within the same process)."""
    lock_path = data_dir / ".cache" / "write.lock"
    lock_key = os.path.realpath(lock_path)
    with _ACTIVE_LOCKS_GUARD:
        if lock_key in _ACTIVE_LOCKS:
            already_locked = True
        else:
            _ACTIVE_LOCKS.add(lock_key)
            already_locked = False
    if already_locked:
        yield
        return

    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(os.fspath(lock_path), os.O_RDWR | os.O_CREAT | (os.O_BINARY if hasattr(os, "O_BINARY") else 0), 0o644)
    try:
        if os.name == "nt":
            import msvcrt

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
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)
        with _ACTIVE_LOCKS_GUARD:
            _ACTIVE_LOCKS.discard(lock_key)


def append_prepared_events(data_dir: Path, events: list[dict[str, Any]]) -> list[str]:
    """Append serialized events atomically under an exclusive store lock with fsync."""
    events_dir = data_dir / "events"
    events_dir.mkdir(parents=True, exist_ok=True)

    grouped: dict[str, list[bytes]] = {}
    for event in events:
        month_key = str(event["ts"])[:7]  # YYYY-MM
        grouped.setdefault(month_key, []).append(serialize_event(event).encode("utf-8"))

    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY  # Ensure Windows writes raw LF bytes without CRLF translation

    written_files: set[str] = set()
    with acquire_write_lock(data_dir):
        for month_key, chunks in grouped.items():
            target_path = events_dir / f"{month_key}.jsonl"
            payload_bytes = b"".join(chunks)
            fd = os.open(os.fspath(target_path), flags, 0o644)
            try:
                written = os.write(fd, payload_bytes)
                if written != len(payload_bytes):
                    raise OSError(f"Partial os.write ({written} != {len(payload_bytes)})")
                os.fsync(fd)
            finally:
                os.close(fd)
            written_files.add(target_path.name)

    return sorted(written_files)
