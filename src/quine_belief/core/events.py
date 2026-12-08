"""Event log parsing, timestamp/ID generation, serialization, and sorted streaming."""

from __future__ import annotations

import heapq
import json
import re
import secrets
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Iterator

from quine_belief import EVENT_SCHEMA_V
from quine_belief.core.errors import BusinessError
from quine_belief.core.models import EVENT_TYPES, ReplayIssue

EPOCH_UTC = datetime(1970, 1, 1, tzinfo=timezone.utc)
EVENT_ID_RE = re.compile(r"^[0-9]{13}-[0-9a-f]{8}$")
UTC_ISO_MS_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})\.(\d{3})Z$")
DATE_ONLY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ISO_DATETIME_RE = re.compile(
    r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$"
)


def utc_now_ms() -> int:
    """Return current UTC epoch time in milliseconds."""
    return time.time_ns() // 1_000_000


def format_utc_iso_ms(ts_ms: int) -> str:
    """Format epoch milliseconds as UTC ISO8601 string with millisecond precision and trailing Z."""
    sec, ms = divmod(ts_ms, 1000)
    dt = datetime.fromtimestamp(sec, tz=timezone.utc)
    return f"{dt.strftime('%Y-%m-%dT%H:%M:%S')}.{ms:03d}Z"


def parse_utc_iso_ms(ts_str: str) -> int:
    """Parse strict UTC ISO8601 millisecond timestamp ending in Z into epoch ms."""
    if not isinstance(ts_str, str):
        raise ValueError("timestamp must be a string")
    m = UTC_ISO_MS_RE.match(ts_str)
    if not m:
        raise ValueError(f"invalid UTC ISO8601 ms format: {ts_str!r}")
    year, month, day, hour, minute, second, ms = (int(x) for x in m.groups())
    dt = datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc)
    delta = dt - EPOCH_UTC
    return (delta.days * 86400 + delta.seconds) * 1000 + ms


def parse_date_or_iso_utc(value: str) -> datetime:
    """Parse YYYY-MM-DD or ISO8601 datetime with Z/offset into UTC datetime."""
    if not isinstance(value, str):
        raise ValueError("date value must be a string")
    if DATE_ONLY_RE.match(value):
        d = date.fromisoformat(value)
        return datetime(d.year, d.month, d.day, tzinfo=timezone.utc)
    if ISO_DATETIME_RE.match(value):
        normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
        dt = datetime.fromisoformat(normalized)
        return dt.astimezone(timezone.utc)
    raise ValueError(f"invalid date/ISO8601 format: {value!r}")


def generate_event_id(ts_ms: int) -> str:
    """Generate a lexicographically time-ordered event ID: '{ts_ms:013d}-{8_hex}'."""
    return f"{ts_ms:013d}-{secrets.token_hex(4)}"


def serialize_event(event: dict[str, object]) -> str:
    """Serialize an event to compact deterministic canonical JSON line ending with LF."""
    return json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def parse_event_input(text: str) -> list[dict[str, object]]:
    """Parse either a single JSON event object (including pretty-printed) or JSONL lines."""
    text = text.removeprefix("\ufeff")
    stripped = text.strip()
    if not stripped:
        raise BusinessError("EMPTY_INPUT", "err.empty_input")

    # Fast check: single JSON object (e.g. pretty-printed JSON)
    if stripped.startswith("{"):
        try:
            obj = json.loads(stripped)
        except json.JSONDecodeError:
            obj = None
        if obj is not None:
            if not isinstance(obj, dict):
                raise BusinessError("ENVELOPE_TYPE", "err.envelope_type")
            return [obj]

    events: list[dict[str, object]] = []
    for idx, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise BusinessError(
                "INVALID_JSON",
                "err.invalid_json",
                detail=f"line {idx}: {exc.msg}",
            ) from exc
        if not isinstance(obj, dict):
            raise BusinessError("ENVELOPE_TYPE", "err.envelope_type")
        events.append(obj)

    if not events:
        raise BusinessError("EMPTY_INPUT", "err.empty_input")
    return events


def iter_event_files(data_dir: Path) -> list[Path]:
    """Return sorted list of event log JSONL files in quine-data/events/."""
    events_dir = data_dir / "events"
    if not events_dir.is_dir():
        return []
    return sorted(p for p in events_dir.iterdir() if p.is_file() and p.suffix == ".jsonl")


def _extract_sort_key(
    obj: object, filename: str, line_no: int
) -> tuple[str, str] | ReplayIssue:
    """Validate minimal replayable envelope structure and return (ts, id) or a ReplayIssue."""
    if not isinstance(obj, dict):
        return ReplayIssue(
            severity="ERROR",
            code="ENVELOPE_TYPE",
            msg_key="err.replay_unknown_line",
            params={"file": filename, "line_no": line_no, "detail": "JSON value is not an object"},
            file=filename,
            line_no=line_no,
        )
    schema_v = obj.get("schema_v")
    if type(schema_v) is not int or schema_v != EVENT_SCHEMA_V:
        return ReplayIssue(
            severity="ERROR",
            code="UNKNOWN_SCHEMA_VERSION",
            msg_key="err.replay_unknown_line",
            params={
                "file": filename,
                "line_no": line_no,
                "detail": f"unsupported schema_v={schema_v!r}",
            },
            event_id=obj.get("id") if isinstance(obj.get("id"), str) else None,
            file=filename,
            line_no=line_no,
        )
    ev_type = obj.get("type")
    if not isinstance(ev_type, str) or ev_type not in EVENT_TYPES:
        return ReplayIssue(
            severity="ERROR",
            code="UNKNOWN_EVENT_TYPE",
            msg_key="err.replay_unknown_line",
            params={
                "file": filename,
                "line_no": line_no,
                "detail": f"unknown event type {ev_type!r}",
            },
            event_id=obj.get("id") if isinstance(obj.get("id"), str) else None,
            file=filename,
            line_no=line_no,
        )
    ts = obj.get("ts")
    ev_id = obj.get("id")
    if not isinstance(ts, str) or not isinstance(ev_id, str):
        return ReplayIssue(
            severity="ERROR",
            code="ENVELOPE_MISSING_FIELDS",
            msg_key="err.replay_unknown_line",
            params={"file": filename, "line_no": line_no, "detail": "missing string ts or id"},
            file=filename,
            line_no=line_no,
        )
    try:
        parse_utc_iso_ms(ts)
    except ValueError:
        return ReplayIssue(
            severity="ERROR",
            code="INVALID_TS",
            msg_key="err.replay_unknown_line",
            params={"file": filename, "line_no": line_no, "detail": f"invalid ts {ts!r}"},
            event_id=ev_id,
            file=filename,
            line_no=line_no,
        )
    if not EVENT_ID_RE.match(ev_id):
        return ReplayIssue(
            severity="ERROR",
            code="INVALID_EVENT_ID",
            msg_key="err.replay_unknown_line",
            params={"file": filename, "line_no": line_no, "detail": f"invalid id {ev_id!r}"},
            event_id=ev_id,
            file=filename,
            line_no=line_no,
        )
    return (ts, ev_id)


def _check_file_sorted(path: Path) -> bool:
    """Return True if all valid events in path are already sorted by (ts, id)."""
    prev: tuple[str, str] | None = None
    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            key_or_issue = _extract_sort_key(obj, path.name, line_no)
            if isinstance(key_or_issue, ReplayIssue):
                continue
            if prev is not None and key_or_issue < prev:
                return False
            prev = key_or_issue
    return True


def _iter_single_file(
    path: Path, issues_out: list[ReplayIssue]
) -> Iterator[tuple[str, str, str, int, dict[str, object]]]:
    """Stream valid events from a single sorted JSONL file, recording issues."""
    with path.open("r", encoding="utf-8") as fh:
        for line_no, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                issues_out.append(
                    ReplayIssue(
                        severity="ERROR",
                        code="INVALID_JSON",
                        msg_key="err.replay_unknown_line",
                        params={"file": path.name, "line_no": line_no, "detail": exc.msg},
                        file=path.name,
                        line_no=line_no,
                    )
                )
                continue
            key_or_issue = _extract_sort_key(obj, path.name, line_no)
            if isinstance(key_or_issue, ReplayIssue):
                issues_out.append(key_or_issue)
                continue
            ts, ev_id = key_or_issue
            yield (ts, ev_id, path.name, line_no, obj)


def iter_events_sorted(
    data_dir: Path, issues_out: list[ReplayIssue]
) -> Iterator[tuple[str, int, dict[str, object]]]:
    """Yield (filename, line_no, event) in exact deterministic (ts, id) order.

    Uses low-memory k-way heap merge when each JSONL file is monotonically ordered,
    falling back to in-memory sorting only for files that contain out-of-order lines.
    """
    files = iter_event_files(data_dir)
    if not files:
        return

    streams: list[Iterator[tuple[str, str, str, int, dict[str, object]]]] = []
    unsorted_items: list[tuple[str, str, str, int, dict[str, object]]] = []

    for path in files:
        if _check_file_sorted(path):
            streams.append(_iter_single_file(path, issues_out))
        else:
            unsorted_items.extend(_iter_single_file(path, issues_out))

    if unsorted_items:
        unsorted_items.sort(key=lambda item: (item[0], item[1]))
        streams.append(iter(unsorted_items))

    for _, _, filename, line_no, event in heapq.merge(*streams, key=lambda item: (item[0], item[1])):
        yield (filename, line_no, event)
