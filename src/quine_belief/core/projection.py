"""Rebuildable SQLite projection engine with incremental cursor and FTS5/LIKE search."""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from collections import deque
from pathlib import Path
from typing import Any

from quine_belief.core.derive import (
    compute_card_digest,
    compute_node_confidence,
    has_confirmed_depends_path,
    replay_events_to_state,
    scopes_conflict,
)
from quine_belief.core.errors import BusinessError
from quine_belief.core.events import (
    _extract_sort_key,
    format_utc_iso_ms,
    iter_event_files,
    iter_events_sorted,
    utc_now_ms,
)
from quine_belief.core.models import (
    DefeaterState,
    EdgeState,
    EvidenceState,
    GraphState,
    NodeState,
    ReplayIssue,
    SearchRecord,
)
from quine_belief.core.store import get_data_dir
from quine_belief.core.validate import validate_envelope_structure, validate_payload_structure

PROJECTION_SCHEMA_VERSION = "2"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS nodes (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    statement TEXT NOT NULL,
    scope_json TEXT NOT NULL,
    review_after TEXT,
    falsifier TEXT,
    tags_json TEXT NOT NULL,
    note TEXT,
    deprecated INTEGER NOT NULL DEFAULT 0,
    deprecated_reason TEXT,
    confidence TEXT,
    validity TEXT NOT NULL,
    conflict INTEGER NOT NULL DEFAULT 0,
    conflicts_with_json TEXT NOT NULL DEFAULT '[]',
    has_accepted_defeater INTEGER NOT NULL DEFAULT 0,
    last_event_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS edges (
    src TEXT NOT NULL,
    type TEXT NOT NULL,
    dst TEXT NOT NULL,
    state TEXT NOT NULL,
    rationale TEXT,
    reopen_reason TEXT,
    note TEXT,
    was_rejected INTEGER NOT NULL DEFAULT 0,
    reopened_without_reason INTEGER NOT NULL DEFAULT 0,
    last_event_id TEXT NOT NULL,
    PRIMARY KEY (src, type, dst)
);

CREATE INDEX IF NOT EXISTS idx_edges_dst_type_state ON edges(dst, type, state);
CREATE INDEX IF NOT EXISTS idx_edges_src_type_state ON edges(src, type, state);

CREATE TABLE IF NOT EXISTS evidence (
    evidence_id TEXT PRIMARY KEY,
    node_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    method TEXT NOT NULL,
    result TEXT NOT NULL,
    scope_json TEXT NOT NULL,
    observed_at TEXT NOT NULL,
    reproducible INTEGER NOT NULL,
    excerpt TEXT,
    path TEXT,
    uri TEXT,
    note TEXT,
    file_sha256 TEXT,
    retracted INTEGER NOT NULL DEFAULT 0,
    retract_reason TEXT,
    scope_conflict INTEGER NOT NULL DEFAULT 0,
    event_id TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_evidence_node_id ON evidence(node_id);

CREATE TABLE IF NOT EXISTS defeaters (
    defeater_id TEXT PRIMARY KEY,
    node_id TEXT NOT NULL,
    statement TEXT NOT NULL,
    status TEXT NOT NULL,
    resolution TEXT,
    resolution_note TEXT,
    raised_event_id TEXT NOT NULL,
    resolved_event_id TEXT
);

CREATE INDEX IF NOT EXISTS idx_defeaters_node_id ON defeaters(node_id);

CREATE TABLE IF NOT EXISTS searches (
    event_id TEXT PRIMARY KEY,
    node_id TEXT NOT NULL,
    search_kind TEXT NOT NULL,
    outcome TEXT NOT NULL,
    note TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_searches_node_id ON searches(node_id);

CREATE TABLE IF NOT EXISTS cards (
    node_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    statement TEXT NOT NULL,
    scope_json TEXT NOT NULL,
    confidence TEXT,
    validity TEXT NOT NULL,
    depends_json TEXT NOT NULL,
    evidence_counts_json TEXT NOT NULL,
    last_event_id TEXT NOT NULL,
    status_digest TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS replay_cursor (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    schema_version TEXT NOT NULL,
    last_event_id TEXT,
    last_event_ts TEXT,
    applied_count INTEGER NOT NULL DEFAULT 0,
    fts5_available INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS file_cursors (
    filename TEXT PRIMARY KEY,
    byte_offset INTEGER NOT NULL,
    prefix_sha256 TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS seen_events (
    event_id TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS replay_errors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file TEXT NOT NULL,
    line_no INTEGER NOT NULL,
    code TEXT NOT NULL,
    msg_key TEXT NOT NULL,
    params_json TEXT NOT NULL,
    event_id TEXT,
    subject TEXT
);
"""


def get_db_path(data_dir: Path) -> Path:
    return data_dir / ".cache" / "projection.sqlite"


def probe_fts5_connection(conn: sqlite3.Connection) -> bool:
    """Probe whether FTS5 is available on the given SQLite connection."""
    try:
        conn.execute("CREATE VIRTUAL TABLE IF NOT EXISTS _quine_fts_probe USING fts5(x)")
        conn.execute("DROP TABLE IF EXISTS _quine_fts_probe")
        return True
    except sqlite3.OperationalError:
        return False


def probe_fts5_runtime() -> bool:
    """Probe FTS5 in an isolated in-memory SQLite connection (zero disk writes)."""
    conn = sqlite3.connect(":memory:")
    try:
        return probe_fts5_connection(conn)
    finally:
        conn.close()


def open_readonly_db(db_path: Path) -> sqlite3.Connection:
    """Open projection SQLite database strictly read-only via URI mode=ro."""
    uri = db_path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _hash_file_prefix(path: Path, length: int) -> str:
    hasher = hashlib.sha256()
    remaining = length
    with path.open("rb") as fh:
        while remaining > 0:
            chunk = fh.read(min(65536, remaining))
            if not chunk:
                break
            hasher.update(chunk)
            remaining -= len(chunk)
    return hasher.hexdigest()


def _compute_file_cursors(data_dir: Path) -> list[tuple[str, int, str]]:
    cursors: list[tuple[str, int, str]] = []
    for path in iter_event_files(data_dir):
        size = path.stat().st_size
        cursors.append((path.name, size, _hash_file_prefix(path, size)))
    return cursors


def is_projection_fresh(project_root: Path) -> bool:
    """Return True if projection.sqlite exists and matches current event files."""
    data_dir = get_data_dir(project_root)
    db_path = get_db_path(data_dir)
    if not db_path.is_file():
        return False
    try:
        conn = open_readonly_db(db_path)
    except sqlite3.Error:
        return False
    try:
        cur_row = conn.execute(
            "SELECT schema_version FROM replay_cursor WHERE id = 1"
        ).fetchone()
        if cur_row is None or cur_row["schema_version"] != PROJECTION_SCHEMA_VERSION:
            return False
        saved = {
            row["filename"]: (row["byte_offset"], row["prefix_sha256"])
            for row in conn.execute("SELECT filename, byte_offset, prefix_sha256 FROM file_cursors")
        }
    except sqlite3.Error:
        return False
    finally:
        conn.close()

    current_files = iter_event_files(data_dir)
    if set(saved.keys()) != {p.name for p in current_files}:
        return False
    for path in current_files:
        offset, saved_sha = saved[path.name]
        if path.stat().st_size != offset:
            return False
        if _hash_file_prefix(path, offset) != saved_sha:
            return False
    return True


def _json_canon(obj: object) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _compute_evidence_counts(ev_rows: list[EvidenceState]) -> dict[str, int]:
    counts = {
        "supports": 0,
        "refutes": 0,
        "inconclusive": 0,
        "retracted": 0,
        "scope_conflict": 0,
        "active_total": 0,
    }
    for ev in ev_rows:
        if ev.retracted:
            counts["retracted"] += 1
            continue
        counts["active_total"] += 1
        if ev.scope_conflict:
            counts["scope_conflict"] += 1
        elif ev.result in ("supports", "refutes", "inconclusive"):
            counts[ev.result] += 1
    return counts


def _populate_full_db(
    conn: sqlite3.Connection,
    state: GraphState,
    file_cursors: list[tuple[str, int, str]],
    issues: list[ReplayIssue],
) -> bool:
    conn.executescript(SCHEMA_SQL)
    fts5_ok = probe_fts5_connection(conn)
    if fts5_ok:
        conn.execute(
            "CREATE VIRTUAL TABLE IF NOT EXISTS nodes_fts "
            "USING fts5(node_id UNINDEXED, statement, note, tags)"
        )

    # Nodes
    node_rows = [
        (
            n.id,
            n.kind,
            n.statement,
            _json_canon(n.scope),
            n.review_after,
            n.falsifier,
            _json_canon(n.tags),
            n.note,
            1 if n.deprecated else 0,
            n.deprecated_reason,
            n.confidence,
            n.validity,
            1 if n.conflict else 0,
            _json_canon(n.conflicts_with),
            1 if n.has_accepted_defeater else 0,
            n.last_event_id,
            n.created_at,
            n.updated_at,
        )
        for n in state.nodes.values()
    ]
    conn.executemany(
        """INSERT INTO nodes (
            id, kind, statement, scope_json, review_after, falsifier, tags_json, note,
            deprecated, deprecated_reason, confidence, validity, conflict, conflicts_with_json,
            has_accepted_defeater, last_event_id, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        node_rows,
    )

    if fts5_ok:
        fts_rows = [
            (n.id, n.statement, n.note or "", " ".join(n.tags))
            for n in state.nodes.values()
        ]
        conn.executemany(
            "INSERT INTO nodes_fts (node_id, statement, note, tags) VALUES (?,?,?,?)",
            fts_rows,
        )

    # Edges
    edge_rows = [
        (
            e.src,
            e.type,
            e.dst,
            e.state,
            e.rationale,
            e.reopen_reason,
            e.note,
            1 if e.was_rejected else 0,
            1 if e.reopened_without_reason else 0,
            e.last_event_id,
        )
        for e in state.edges.values()
    ]
    conn.executemany(
        """INSERT INTO edges (
            src, type, dst, state, rationale, reopen_reason, note,
            was_rejected, reopened_without_reason, last_event_id
        ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
        edge_rows,
    )

    # Evidence
    ev_rows = [
        (
            ev.evidence_id,
            ev.node_id,
            ev.kind,
            ev.method,
            ev.result,
            _json_canon(ev.scope),
            ev.observed_at,
            1 if ev.reproducible else 0,
            ev.excerpt,
            ev.path,
            ev.uri,
            ev.note,
            ev.file_sha256,
            1 if ev.retracted else 0,
            ev.retract_reason,
            1 if ev.scope_conflict else 0,
            ev.event_id,
        )
        for ev in state.evidence.values()
    ]
    conn.executemany(
        """INSERT INTO evidence (
            evidence_id, node_id, kind, method, result, scope_json, observed_at,
            reproducible, excerpt, path, uri, note, file_sha256, retracted,
            retract_reason, scope_conflict, event_id
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        ev_rows,
    )

    # Defeaters
    def_rows = [
        (
            d.defeater_id,
            d.node_id,
            d.statement,
            d.status,
            d.resolution,
            d.resolution_note,
            d.raised_event_id,
            d.resolved_event_id,
        )
        for d in state.defeaters.values()
    ]
    conn.executemany(
        """INSERT INTO defeaters (
            defeater_id, node_id, statement, status, resolution,
            resolution_note, raised_event_id, resolved_event_id
        ) VALUES (?,?,?,?,?,?,?,?)""",
        def_rows,
    )

    # Searches
    search_rows = [
        (s.event_id, s.node_id, s.search_kind, s.outcome, s.note)
        for s_list in state.node_searches.values()
        for s in s_list
    ]
    conn.executemany(
        "INSERT INTO searches (event_id, node_id, search_kind, outcome, note) VALUES (?,?,?,?,?)",
        search_rows,
    )

    # Cards
    confirmed_deps: dict[str, list[str]] = {}
    for (src, etype, dst), edge in state.edges.items():
        if etype == "depends" and edge.state == "confirmed":
            confirmed_deps.setdefault(src, []).append(dst)

    card_rows = []
    for nid, node in state.nodes.items():
        deps = [
            {"id": dst, "validity": state.nodes[dst].validity}
            for dst in sorted(confirmed_deps.get(nid, []))
            if dst in state.nodes
        ]
        ev_list = [state.evidence[eid] for eid in state.node_evidence.get(nid, [])]
        counts = _compute_evidence_counts(ev_list)
        card_rows.append(
            (
                node.id,
                node.kind,
                node.statement,
                _json_canon(node.scope),
                node.confidence,
                node.validity,
                _json_canon(deps),
                _json_canon(counts),
                node.last_event_id,
                node.status_digest,
            )
        )
    conn.executemany(
        """INSERT INTO cards (
            node_id, kind, statement, scope_json, confidence, validity,
            depends_json, evidence_counts_json, last_event_id, status_digest
        ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
        card_rows,
    )

    # Seen event IDs
    conn.executemany(
        "INSERT INTO seen_events (event_id) VALUES (?)",
        [(eid,) for eid in state.seen_event_ids],
    )

    # Cursors & replay errors
    conn.executemany(
        "INSERT INTO file_cursors (filename, byte_offset, prefix_sha256) VALUES (?,?,?)",
        file_cursors,
    )
    conn.executemany(
        """INSERT INTO replay_errors (
            file, line_no, code, msg_key, params_json, event_id, subject
        ) VALUES (?,?,?,?,?,?,?)""",
        [
            (
                iss.file or "",
                iss.line_no or 0,
                iss.code,
                iss.msg_key,
                _json_canon(iss.params),
                iss.event_id,
                iss.subject,
            )
            for iss in issues
        ],
    )

    now_iso = format_utc_iso_ms(utc_now_ms())
    conn.execute(
        """INSERT INTO replay_cursor (
            id, schema_version, last_event_id, last_event_ts,
            applied_count, fts5_available, updated_at
        ) VALUES (1, ?, ?, ?, ?, ?, ?)""",
        (
            PROJECTION_SCHEMA_VERSION,
            state.last_event_id,
            state.last_event_ts,
            state.applied_count,
            1 if fts5_ok else 0,
            now_iso,
        ),
    )
    conn.commit()
    return fts5_ok


def _full_rebuild(data_dir: Path, db_path: Path) -> dict[str, object]:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = db_path.with_suffix(".sqlite.tmp")
    if tmp_path.exists():
        tmp_path.unlink()

    issues: list[ReplayIssue] = []
    state = replay_events_to_state(iter_events_sorted(data_dir, issues), issues)
    file_cursors = _compute_file_cursors(data_dir)

    conn = sqlite3.connect(os.fspath(tmp_path))
    try:
        fts5_ok = _populate_full_db(conn, state, file_cursors, issues)
    finally:
        conn.close()

    os.replace(os.fspath(tmp_path), os.fspath(db_path))
    return {
        "mode": "full",
        "events": state.applied_count,
        "nodes": len(state.nodes),
        "edges": len(state.edges),
        "last_event_id": state.last_event_id,
        "fts5_available": fts5_ok,
        "issues": issues,
    }


def _row_to_node(row: sqlite3.Row) -> NodeState:
    return NodeState(
        id=row["id"],
        kind=row["kind"],
        statement=row["statement"],
        scope=json.loads(row["scope_json"]),
        review_after=row["review_after"],
        falsifier=row["falsifier"],
        tags=json.loads(row["tags_json"]),
        note=row["note"],
        deprecated=bool(row["deprecated"]),
        deprecated_reason=row["deprecated_reason"],
        confidence=row["confidence"],
        validity=row["validity"],
        conflict=bool(row["conflict"]),
        conflicts_with=json.loads(row["conflicts_with_json"]),
        has_accepted_defeater=bool(row["has_accepted_defeater"]),
        last_event_id=row["last_event_id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_evidence(row: sqlite3.Row) -> EvidenceState:
    return EvidenceState(
        evidence_id=row["evidence_id"],
        node_id=row["node_id"],
        kind=row["kind"],
        method=row["method"],
        result=row["result"],
        scope=json.loads(row["scope_json"]),
        observed_at=row["observed_at"],
        reproducible=bool(row["reproducible"]),
        excerpt=row["excerpt"],
        path=row["path"],
        uri=row["uri"],
        note=row["note"],
        file_sha256=row["file_sha256"],
        retracted=bool(row["retracted"]),
        retract_reason=row["retract_reason"],
        scope_conflict=bool(row["scope_conflict"]),
        event_id=row["event_id"],
    )


def _row_to_defeater(row: sqlite3.Row) -> DefeaterState:
    return DefeaterState(
        defeater_id=row["defeater_id"],
        node_id=row["node_id"],
        statement=row["statement"],
        status=row["status"],
        resolution=row["resolution"],
        resolution_note=row["resolution_note"],
        raised_event_id=row["raised_event_id"],
        resolved_event_id=row["resolved_event_id"],
    )


def _row_to_edge(row: sqlite3.Row) -> EdgeState:
    return EdgeState(
        src=row["src"],
        type=row["type"],
        dst=row["dst"],
        state=row["state"],
        rationale=row["rationale"],
        reopen_reason=row["reopen_reason"],
        note=row["note"],
        was_rejected=bool(row["was_rejected"]),
        reopened_without_reason=bool(row["reopened_without_reason"]),
        last_event_id=row["last_event_id"],
    )


def _try_incremental_rebuild(data_dir: Path, db_path: Path) -> dict[str, object] | None:
    """Attempt incremental update from file_cursors; return None if full rebuild is needed."""
    if not db_path.is_file():
        return None

    try:
        conn = sqlite3.connect(os.fspath(db_path))
        conn.row_factory = sqlite3.Row
    except sqlite3.Error:
        return None

    try:
        cursor_row = conn.execute("SELECT * FROM replay_cursor WHERE id = 1").fetchone()
        if cursor_row is None or cursor_row["schema_version"] != PROJECTION_SCHEMA_VERSION:
            return None

        saved_cursors = {
            r["filename"]: (int(r["byte_offset"]), str(r["prefix_sha256"]))
            for r in conn.execute("SELECT filename, byte_offset, prefix_sha256 FROM file_cursors")
        }
        current_files = iter_event_files(data_dir)
        current_names = {p.name for p in current_files}

        # Any tracked file removed -> full rebuild
        if not set(saved_cursors.keys()).issubset(current_names):
            return None

        new_items: list[tuple[str, str, str, int, dict[str, Any]]] = []
        new_issues: list[ReplayIssue] = []
        updated_cursors: list[tuple[str, int, str]] = []

        for path in current_files:
            size = path.stat().st_size
            old_offset, old_sha = saved_cursors.get(path.name, (0, _hash_file_prefix(path, 0)))
            if size < old_offset:
                return None
            if old_offset > 0 and _hash_file_prefix(path, old_offset) != old_sha:
                return None

            full_sha = _hash_file_prefix(path, size) if size != old_offset else old_sha
            updated_cursors.append((path.name, size, full_sha))

            if size == old_offset:
                continue

            with path.open("rb") as fh:
                fh.seek(old_offset)
                tail_bytes = fh.read()
            base_line = 0  # Computed lazily only if needed

            tail_text = tail_bytes.decode("utf-8")
            for idx, raw_line in enumerate(tail_text.splitlines(), start=base_line + 1):
                line = raw_line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError as exc:
                    new_issues.append(
                        ReplayIssue(
                            severity="ERROR",
                            code="INVALID_JSON",
                            msg_key="err.replay_unknown_line",
                            params={"file": path.name, "line_no": idx, "detail": exc.msg},
                            file=path.name,
                            line_no=idx,
                        )
                    )
                    continue
                key_or_issue = _extract_sort_key(obj, path.name, idx)
                if isinstance(key_or_issue, ReplayIssue):
                    new_issues.append(key_or_issue)
                    continue
                ts, ev_id = key_or_issue
                new_items.append((ts, ev_id, path.name, idx, obj))

        last_ts = cursor_row["last_event_ts"]
        last_id = cursor_row["last_event_id"]
        fts5_ok = bool(cursor_row["fts5_available"])
        applied_count = int(cursor_row["applied_count"])

        if not new_items and not new_issues:
            node_cnt = conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
            edge_cnt = conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
            return {
                "mode": "incremental",
                "events": 0,
                "nodes": node_cnt,
                "edges": edge_cnt,
                "last_event_id": last_id,
                "fts5_available": fts5_ok,
                "issues": [],
            }

        new_items.sort(key=lambda item: (item[0], item[1]))

        # If any newly discovered valid event is out-of-order relative to cursor, full rebuild!
        if last_ts is not None and last_id is not None and new_items:
            first_ts, first_id = new_items[0][0], new_items[0][1]
            if (first_ts, first_id) <= (last_ts, last_id):
                return None

        # Validate structure and check causes/duplicates incrementally
        valid_events: list[tuple[str, int, dict[str, Any]]] = []
        batch_seen_ids: set[str] = set()
        for ts, ev_id, fname, line_no, ev in new_items:
            try:
                validate_envelope_structure(ev, require_id_ts=True)
                validate_payload_structure(ev)
            except BusinessError as exc:
                new_issues.append(
                    ReplayIssue(
                        severity="ERROR",
                        code=exc.code,
                        msg_key=exc.msg_key,
                        params=exc.params,
                        event_id=ev_id,
                        subject=ev.get("subject") if isinstance(ev.get("subject"), str) else None,
                        file=fname,
                        line_no=line_no,
                    )
                )
                continue

            if ev_id in batch_seen_ids or conn.execute(
                "SELECT 1 FROM seen_events WHERE event_id = ?", (ev_id,)
            ).fetchone():
                new_issues.append(
                    ReplayIssue(
                        severity="ERROR",
                        code="DUPLICATE_EVENT_ID",
                        msg_key="err.duplicate_event_id",
                        params={"event_id": ev_id},
                        event_id=ev_id,
                        subject=ev.get("subject"),
                        file=fname,
                        line_no=line_no,
                    )
                )
                continue

            for cause_id in ev["causes"]:
                if cause_id not in batch_seen_ids and not conn.execute(
                    "SELECT 1 FROM seen_events WHERE event_id = ?", (cause_id,)
                ).fetchone():
                    # Could still be a dangling cause; fall back to full rebuild or record issue
                    new_issues.append(
                        ReplayIssue(
                            severity="ERROR",
                            code="DANGLING_CAUSE",
                            msg_key="err.dangling_cause",
                            params={"cause_id": cause_id, "event_id": ev_id},
                            event_id=ev_id,
                            file=fname,
                            line_no=line_no,
                        )
                    )
            batch_seen_ids.add(ev_id)
            valid_events.append((fname, line_no, ev))

        # Apply valid events onto an incremental working overlay backed by SQLite
        nodes_cache: dict[str, NodeState] = {}
        ev_by_node: dict[str, list[EvidenceState]] = {}
        def_by_node: dict[str, list[DefeaterState]] = {}
        searches_by_node: dict[str, list[SearchRecord]] = {}
        edges_cache: dict[tuple[str, str, str], EdgeState] = {}
        evidence_by_id: dict[str, EvidenceState] = {}
        defeater_by_id: dict[str, DefeaterState] = {}

        def _batch_prefetch_nodes(nids: set[str]) -> None:
            missing = [nid for nid in nids if nid not in nodes_cache]
            for start in range(0, len(missing), 500):
                chunk = missing[start : start + 500]
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(f"SELECT * FROM nodes WHERE id IN ({ph})", tuple(chunk)).fetchall():
                    nodes_cache[row["id"]] = _row_to_node(row)

        def _batch_prefetch_node_details(nids: set[str]) -> None:
            missing_ev = [nid for nid in nids if nid not in ev_by_node]
            for start in range(0, len(missing_ev), 500):
                chunk = missing_ev[start : start + 500]
                for nid in chunk:
                    ev_by_node[nid] = []
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(
                    f"SELECT * FROM evidence WHERE node_id IN ({ph}) ORDER BY event_id", tuple(chunk)
                ).fetchall():
                    ev = _row_to_evidence(row)
                    ev_by_node[ev.node_id].append(ev)
                    evidence_by_id[ev.evidence_id] = ev

            missing_def = [nid for nid in nids if nid not in def_by_node]
            for start in range(0, len(missing_def), 500):
                chunk = missing_def[start : start + 500]
                for nid in chunk:
                    def_by_node[nid] = []
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(
                    f"SELECT * FROM defeaters WHERE node_id IN ({ph}) ORDER BY raised_event_id", tuple(chunk)
                ).fetchall():
                    d = _row_to_defeater(row)
                    def_by_node[d.node_id].append(d)
                    defeater_by_id[d.defeater_id] = d

            missing_s = [nid for nid in nids if nid not in searches_by_node]
            for start in range(0, len(missing_s), 500):
                chunk = missing_s[start : start + 500]
                for nid in chunk:
                    searches_by_node[nid] = []
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(
                    f"SELECT * FROM searches WHERE node_id IN ({ph}) ORDER BY event_id", tuple(chunk)
                ).fetchall():
                    s = SearchRecord(
                        event_id=row["event_id"],
                        node_id=row["node_id"],
                        search_kind=row["search_kind"],
                        outcome=row["outcome"],
                        note=row["note"],
                    )
                    searches_by_node[s.node_id].append(s)

        def get_node(nid: str) -> NodeState | None:
            if nid in nodes_cache:
                return nodes_cache[nid]
            row = conn.execute("SELECT * FROM nodes WHERE id = ?", (nid,)).fetchone()
            if row is None:
                return None
            n = _row_to_node(row)
            nodes_cache[nid] = n
            return n

        def get_node_evidence(nid: str) -> list[EvidenceState]:
            if nid not in ev_by_node:
                rows = conn.execute(
                    "SELECT * FROM evidence WHERE node_id = ? ORDER BY event_id", (nid,)
                ).fetchall()
                lst = [_row_to_evidence(r) for r in rows]
                ev_by_node[nid] = lst
                for item in lst:
                    evidence_by_id[item.evidence_id] = item
            return ev_by_node[nid]

        def get_node_defeaters(nid: str) -> list[DefeaterState]:
            if nid not in def_by_node:
                rows = conn.execute(
                    "SELECT * FROM defeaters WHERE node_id = ? ORDER BY raised_event_id", (nid,)
                ).fetchall()
                lst = [_row_to_defeater(r) for r in rows]
                def_by_node[nid] = lst
                for item in lst:
                    defeater_by_id[item.defeater_id] = item
            return def_by_node[nid]

        def get_node_searches(nid: str) -> list[SearchRecord]:
            if nid not in searches_by_node:
                rows = conn.execute(
                    "SELECT * FROM searches WHERE node_id = ? ORDER BY event_id", (nid,)
                ).fetchall()
                searches_by_node[nid] = [
                    SearchRecord(
                        event_id=r["event_id"],
                        node_id=r["node_id"],
                        search_kind=r["search_kind"],
                        outcome=r["outcome"],
                        note=r["note"],
                    )
                    for r in rows
                ]
            return searches_by_node[nid]

        def get_edge(key: tuple[str, str, str]) -> EdgeState | None:
            if key in edges_cache:
                return edges_cache[key]
            row = conn.execute(
                "SELECT * FROM edges WHERE src = ? AND type = ? AND dst = ?", key
            ).fetchone()
            if row is None:
                return None
            e = _row_to_edge(row)
            edges_cache[key] = e
            return e

        def db_has_confirmed_depends_path(start: str, target: str) -> bool:
            if start == target:
                return True
            visited: set[str] = {start}
            q: deque[str] = deque([start])
            while q:
                cur = q.popleft()
                db_dsts = {
                    r["dst"]
                    for r in conn.execute(
                        "SELECT dst FROM edges WHERE src = ? AND type = 'depends' AND state = 'confirmed'",
                        (cur,),
                    ).fetchall()
                }
                for (s, et, d), e_obj in edges_cache.items():
                    if s == cur and et == "depends":
                        if e_obj.state == "confirmed":
                            db_dsts.add(d)
                        else:
                            db_dsts.discard(d)
                for nxt in db_dsts:
                    if nxt == target:
                        return True
                    if nxt not in visited:
                        visited.add(nxt)
                        q.append(nxt)
            return False

        # Prefetch target nodes of valid_events in batch
        prefetch_targets: set[str] = set()
        for _, _, ev in valid_events:
            if ev["type"] in ("edge.proposed", "edge.resolved"):
                prefetch_targets.add(ev["payload"]["edge"]["src"])
                prefetch_targets.add(ev["payload"]["edge"]["dst"])
            else:
                prefetch_targets.add(ev["subject"])
        _batch_prefetch_nodes(prefetch_targets)

        seed_dirty_nodes: set[str] = set()
        fts_dirty_nodes: set[str] = set()
        new_seen_ids: list[str] = []
        new_searches_rows: list[tuple[str, str, str, str, str]] = []

        for fname, line_no, event in valid_events:
            ev_id = event["id"]
            ts = event["ts"]
            ev_type = event["type"]
            subject = event["subject"]
            payload = event["payload"]
            source = event["source"]

            new_seen_ids.append(ev_id)
            last_id = ev_id
            last_ts = ts
            applied_count += 1

            def add_err(code: str, msg_key: str, **params: object) -> None:
                new_issues.append(
                    ReplayIssue(
                        severity="ERROR",
                        code=code,
                        msg_key=msg_key,
                        params=params,
                        event_id=ev_id,
                        subject=subject,
                        file=fname,
                        line_no=line_no,
                    )
                )

            if ev_type == "node.created":
                if get_node(subject) is not None:
                    add_err("NODE_EXISTS", "err.node_exists", node_id=subject)
                    continue
                nodes_cache[subject] = NodeState(
                    id=subject,
                    kind=payload["kind"],
                    statement=payload["statement"],
                    scope=dict(payload.get("scope") or {}),
                    review_after=payload.get("review_after"),
                    falsifier=payload.get("falsifier"),
                    tags=list(payload.get("tags") or []),
                    note=payload.get("note"),
                    last_event_id=ev_id,
                    created_at=ts,
                    updated_at=ts,
                )
                ev_by_node.setdefault(subject, [])
                def_by_node.setdefault(subject, [])
                searches_by_node.setdefault(subject, [])
                seed_dirty_nodes.add(subject)
                fts_dirty_nodes.add(subject)

            elif ev_type == "node.revised":
                node = get_node(subject)
                if node is None:
                    add_err("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
                    continue
                if "kind" in payload:
                    new_kind = payload["kind"]
                    if not (node.kind == "conjecture" and new_kind == "fact"):
                        add_err(
                            "KIND_TRANSITION_DENIED",
                            "err.kind_transition_denied",
                            node_id=subject,
                            detail=f"cannot change {node.kind} -> {new_kind}",
                        )
                        continue
                    cur_conf = compute_node_confidence(
                        node,
                        get_node_evidence(subject),
                        get_node_defeaters(subject),
                        get_node_searches(subject),
                    )
                    if cur_conf != "verified":
                        add_err(
                            "KIND_TRANSITION_DENIED",
                            "err.kind_transition_denied",
                            node_id=subject,
                            detail=f"confidence must be verified (got {cur_conf})",
                        )
                        continue
                    quote = source.get("quote")
                    if not isinstance(quote, str) or quote.strip() == "":
                        add_err(
                            "KIND_TRANSITION_DENIED",
                            "err.kind_transition_denied",
                            node_id=subject,
                            detail="source.quote must be non-empty",
                        )
                        continue
                    node.kind = new_kind
                if "statement" in payload:
                    node.statement = payload["statement"]
                if "scope" in payload:
                    node.scope = dict(payload["scope"])
                    for ev_obj in get_node_evidence(subject):
                        ev_obj.scope_conflict = scopes_conflict(node.scope, ev_obj.scope)
                if "review_after" in payload:
                    node.review_after = payload["review_after"]
                if "falsifier" in payload:
                    node.falsifier = payload["falsifier"]
                if "note" in payload:
                    node.note = payload["note"]
                node.last_event_id = ev_id
                node.updated_at = ts
                seed_dirty_nodes.add(subject)
                fts_dirty_nodes.add(subject)

            elif ev_type == "node.deprecated":
                node = get_node(subject)
                if node is None:
                    add_err("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
                    continue
                node.deprecated = True
                node.deprecated_reason = payload["reason"]
                node.last_event_id = ev_id
                node.updated_at = ts
                seed_dirty_nodes.add(subject)
                fts_dirty_nodes.add(subject)

            elif ev_type == "evidence.added":
                node = get_node(subject)
                if node is None:
                    add_err("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
                    continue
                evidence_id = payload["evidence_id"]
                if evidence_id in evidence_by_id or conn.execute(
                    "SELECT 1 FROM evidence WHERE evidence_id = ?", (evidence_id,)
                ).fetchone():
                    add_err("EVIDENCE_EXISTS", "err.evidence_exists", evidence_id=evidence_id)
                    continue
                ev_scope = dict(payload.get("scope") or {})
                ev_obj = EvidenceState(
                    evidence_id=evidence_id,
                    node_id=subject,
                    kind=payload["kind"],
                    method=payload["method"],
                    result=payload["result"],
                    scope=ev_scope,
                    observed_at=payload["observed_at"],
                    reproducible=payload["reproducible"],
                    excerpt=payload.get("excerpt"),
                    path=payload.get("path"),
                    uri=payload.get("uri"),
                    note=payload.get("note"),
                    file_sha256=payload.get("file_sha256"),
                    scope_conflict=scopes_conflict(node.scope, ev_scope),
                    event_id=ev_id,
                )
                get_node_evidence(subject).append(ev_obj)
                evidence_by_id[evidence_id] = ev_obj
                node.last_event_id = ev_id
                node.updated_at = ts
                seed_dirty_nodes.add(subject)
                fts_dirty_nodes.add(subject)

            elif ev_type == "evidence.retracted":
                node = get_node(subject)
                if node is None:
                    add_err("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
                    continue
                evidence_id = payload["evidence_id"]
                get_node_evidence(subject)
                ev_obj = evidence_by_id.get(evidence_id)
                if ev_obj is None or ev_obj.node_id != subject:
                    add_err(
                        "EVIDENCE_NOT_FOUND",
                        "err.evidence_not_found",
                        evidence_id=evidence_id,
                        node_id=subject,
                    )
                    continue
                if ev_obj.retracted:
                    add_err(
                        "EVIDENCE_ALREADY_RETRACTED",
                        "err.evidence_already_retracted",
                        evidence_id=evidence_id,
                    )
                    continue
                ev_obj.retracted = True
                ev_obj.retract_reason = payload["reason"]
                node.last_event_id = ev_id
                node.updated_at = ts
                seed_dirty_nodes.add(subject)
                fts_dirty_nodes.add(subject)

            elif ev_type == "defeater.raised":
                node = get_node(subject)
                if node is None:
                    add_err("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
                    continue
                defeater_id = payload["defeater_id"]
                if defeater_id in defeater_by_id or conn.execute(
                    "SELECT 1 FROM defeaters WHERE defeater_id = ?", (defeater_id,)
                ).fetchone():
                    add_err("DEFEATER_EXISTS", "err.defeater_exists", defeater_id=defeater_id)
                    continue
                d_obj = DefeaterState(
                    defeater_id=defeater_id,
                    node_id=subject,
                    statement=payload["statement"],
                    status="open",
                    raised_event_id=ev_id,
                )
                get_node_defeaters(subject).append(d_obj)
                defeater_by_id[defeater_id] = d_obj
                node.last_event_id = ev_id
                node.updated_at = ts
                seed_dirty_nodes.add(subject)
                fts_dirty_nodes.add(subject)

            elif ev_type == "defeater.resolved":
                node = get_node(subject)
                if node is None:
                    add_err("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
                    continue
                defeater_id = payload["defeater_id"]
                get_node_defeaters(subject)
                d_obj = defeater_by_id.get(defeater_id)
                if d_obj is None or d_obj.node_id != subject:
                    add_err(
                        "DEFEATER_NOT_FOUND",
                        "err.defeater_not_found",
                        defeater_id=defeater_id,
                        node_id=subject,
                    )
                    continue
                if d_obj.resolution == "accepted":
                    add_err(
                        "DEFEATER_ALREADY_ACCEPTED",
                        "err.defeater_already_accepted",
                        defeater_id=defeater_id,
                    )
                    continue
                d_obj.status = "resolved"
                d_obj.resolution = payload["resolution"]
                d_obj.resolution_note = payload["note"]
                d_obj.resolved_event_id = ev_id
                if d_obj.resolution == "accepted":
                    node.has_accepted_defeater = True
                node.last_event_id = ev_id
                node.updated_at = ts
                seed_dirty_nodes.add(subject)
                fts_dirty_nodes.add(subject)

            elif ev_type == "search.recorded":
                node = get_node(subject)
                if node is None:
                    add_err("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
                    continue
                rec = SearchRecord(
                    event_id=ev_id,
                    node_id=subject,
                    search_kind=payload["search_kind"],
                    outcome=payload["outcome"],
                    note=payload["note"],
                )
                get_node_searches(subject).append(rec)
                new_searches_rows.append((rec.event_id, rec.node_id, rec.search_kind, rec.outcome, rec.note))
                node.last_event_id = ev_id
                node.updated_at = ts
                seed_dirty_nodes.add(subject)
                fts_dirty_nodes.add(subject)

            elif ev_type in ("edge.proposed", "edge.resolved"):
                e_ref = payload["edge"]
                src, etype, dst = e_ref["src"], e_ref["type"], e_ref["dst"]
                n_src = get_node(src)
                n_dst = get_node(dst)
                if n_src is None:
                    add_err("NODE_NOT_FOUND", "err.node_not_found", node_id=src)
                    continue
                if n_dst is None:
                    add_err("NODE_NOT_FOUND", "err.node_not_found", node_id=dst)
                    continue
                key = (src, etype, dst)
                existing = get_edge(key)
                if ev_type == "edge.proposed":
                    reopen_reason = payload.get("reopen_reason")
                    was_rejected = existing.state == "rejected" if existing else False
                    reopened_without_reason = (
                        existing.reopened_without_reason if existing else False
                    ) or (was_rejected and not reopen_reason)
                    edges_cache[key] = EdgeState(
                        src=src,
                        type=etype,
                        dst=dst,
                        state="proposed",
                        rationale=payload["rationale"],
                        reopen_reason=reopen_reason,
                        note=existing.note if existing else None,
                        was_rejected=was_rejected or (existing.was_rejected if existing else False),
                        reopened_without_reason=reopened_without_reason,
                        last_event_id=ev_id,
                    )
                else:
                    new_state = payload["state"]
                    if etype == "depends" and new_state == "confirmed":
                        if db_has_confirmed_depends_path(dst, src):
                            add_err("CYCLE_DETECTED", "err.cycle_detected", src=src, dst=dst)
                            return None  # Fallback to full rebuild if cycle introduced
                    edges_cache[key] = EdgeState(
                        src=src,
                        type=etype,
                        dst=dst,
                        state=new_state,
                        rationale=existing.rationale if existing else None,
                        reopen_reason=existing.reopen_reason if existing else None,
                        note=payload["note"],
                        was_rejected=(existing.was_rejected if existing else False) or (new_state == "rejected"),
                        reopened_without_reason=False,
                        last_event_id=ev_id,
                    )
                n_src.last_event_id = ev_id
                n_src.updated_at = ts
                seed_dirty_nodes.add(src)
                if etype == "contradicts":
                    n_dst.last_event_id = ev_id
                    n_dst.updated_at = ts
                    seed_dirty_nodes.add(dst)

        # Persist raw edge/evidence/defeater/search mutations in batches inside the transaction
        if edges_cache:
            conn.executemany(
                """INSERT INTO edges (
                    src, type, dst, state, rationale, reopen_reason, note,
                    was_rejected, reopened_without_reason, last_event_id
                ) VALUES (?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(src, type, dst) DO UPDATE SET
                    state=excluded.state,
                    rationale=excluded.rationale,
                    reopen_reason=excluded.reopen_reason,
                    note=excluded.note,
                    was_rejected=excluded.was_rejected,
                    reopened_without_reason=excluded.reopened_without_reason,
                    last_event_id=excluded.last_event_id""",
                [
                    (
                        e.src,
                        e.type,
                        e.dst,
                        e.state,
                        e.rationale,
                        e.reopen_reason,
                        e.note,
                        1 if e.was_rejected else 0,
                        1 if e.reopened_without_reason else 0,
                        e.last_event_id,
                    )
                    for e in edges_cache.values()
                ],
            )

        if evidence_by_id:
            conn.executemany(
                """INSERT INTO evidence (
                    evidence_id, node_id, kind, method, result, scope_json, observed_at,
                    reproducible, excerpt, path, uri, note, file_sha256, retracted,
                    retract_reason, scope_conflict, event_id
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(evidence_id) DO UPDATE SET
                    retracted=excluded.retracted,
                    retract_reason=excluded.retract_reason,
                    scope_conflict=excluded.scope_conflict""",
                [
                    (
                        ev.evidence_id,
                        ev.node_id,
                        ev.kind,
                        ev.method,
                        ev.result,
                        _json_canon(ev.scope),
                        ev.observed_at,
                        1 if ev.reproducible else 0,
                        ev.excerpt,
                        ev.path,
                        ev.uri,
                        ev.note,
                        ev.file_sha256,
                        1 if ev.retracted else 0,
                        ev.retract_reason,
                        1 if ev.scope_conflict else 0,
                        ev.event_id,
                    )
                    for ev in evidence_by_id.values()
                ],
            )

        if defeater_by_id:
            conn.executemany(
                """INSERT INTO defeaters (
                    defeater_id, node_id, statement, status, resolution,
                    resolution_note, raised_event_id, resolved_event_id
                ) VALUES (?,?,?,?,?,?,?,?)
                ON CONFLICT(defeater_id) DO UPDATE SET
                    status=excluded.status,
                    resolution=excluded.resolution,
                    resolution_note=excluded.resolution_note,
                    resolved_event_id=excluded.resolved_event_id""",
                [
                    (
                        d.defeater_id,
                        d.node_id,
                        d.statement,
                        d.status,
                        d.resolution,
                        d.resolution_note,
                        d.raised_event_id,
                        d.resolved_event_id,
                    )
                    for d in defeater_by_id.values()
                ],
            )

        if new_searches_rows:
            conn.executemany(
                "INSERT INTO searches (event_id, node_id, search_kind, outcome, note) VALUES (?,?,?,?,?)",
                new_searches_rows,
            )

        # Compute downstream transitive closure of seed_dirty_nodes along confirmed depends
        dirty_closure: set[str] = set(seed_dirty_nodes)
        if seed_dirty_nodes:
            seed_list = list(seed_dirty_nodes)
            for start in range(0, len(seed_list), 500):
                chunk = seed_list[start : start + 500]
                placeholders = ",".join("?" for _ in chunk)
                cte_sql = f"""
                    WITH RECURSIVE closure(id) AS (
                        SELECT id FROM nodes WHERE id IN ({placeholders})
                        UNION
                        SELECT e.src
                        FROM edges e
                        JOIN closure c ON e.dst = c.id
                        WHERE e.type = 'depends' AND e.state = 'confirmed'
                    )
                    SELECT id FROM closure
                """
                for row in conn.execute(cte_sql, tuple(chunk)).fetchall():
                    dirty_closure.add(row["id"])

            dirty_list = list(dirty_closure)
            for start in range(0, len(dirty_list), 450):
                chunk = dirty_list[start : start + 450]
                c_placeholders = ",".join("?" for _ in chunk)
                for row in conn.execute(
                    f"""SELECT src, dst FROM edges
                        WHERE type = 'contradicts' AND state = 'confirmed'
                          AND (src IN ({c_placeholders}) OR dst IN ({c_placeholders}))""",
                    tuple(chunk) + tuple(chunk),
                ).fetchall():
                    dirty_closure.add(row["src"])
                    dirty_closure.add(row["dst"])

        # Batch prefetch all nodes and details in dirty_closure
        _batch_prefetch_nodes(dirty_closure)
        _batch_prefetch_node_details(dirty_closure)

        for nid in dirty_closure:
            node = nodes_cache.get(nid)
            if node is not None:
                node.confidence = compute_node_confidence(
                    node,
                    ev_by_node.get(nid, []),
                    def_by_node.get(nid, []),
                    searches_by_node.get(nid, []),
                )

        # Load confirmed depends edges touching dirty_closure in chunks
        fwd_deps: dict[str, list[str]] = {}
        rev_deps: dict[str, list[str]] = {}
        upstream_validities: dict[str, str] = {}
        upstream_digests: dict[str, str] = {}

        if dirty_closure:
            dirty_list = list(dirty_closure)
            outside_upstreams: set[str] = set()
            for start in range(0, len(dirty_list), 500):
                chunk = dirty_list[start : start + 500]
                d_placeholders = ",".join("?" for _ in chunk)
                for r in conn.execute(
                    f"""SELECT src, dst FROM edges
                        WHERE type = 'depends' AND state = 'confirmed'
                          AND src IN ({d_placeholders})""",
                    tuple(chunk),
                ).fetchall():
                    s, d = r["src"], r["dst"]
                    fwd_deps.setdefault(s, []).append(d)
                    if d in dirty_closure:
                        rev_deps.setdefault(d, []).append(s)
                    else:
                        outside_upstreams.add(d)

            if outside_upstreams:
                out_list = list(outside_upstreams)
                for start in range(0, len(out_list), 500):
                    chunk = out_list[start : start + 500]
                    o_placeholders = ",".join("?" for _ in chunk)
                    for r in conn.execute(
                        f"SELECT node_id, validity, status_digest FROM cards WHERE node_id IN ({o_placeholders})",
                        tuple(chunk),
                    ).fetchall():
                        upstream_validities[r["node_id"]] = r["validity"]
                        upstream_digests[r["node_id"]] = r["status_digest"]

            # Recompute validity in dirty_closure
            val_q: deque[str] = deque()
            for nid in dirty_closure:
                node = nodes_cache[nid]
                is_out = node.deprecated or node.confidence == "refuted"
                if not is_out:
                    for dst in fwd_deps.get(nid, []):
                        if dst not in dirty_closure and upstream_validities.get(dst) == "out":
                            is_out = True
                            break
                node.validity = "out" if is_out else "in"
                if is_out:
                    val_q.append(nid)

            while val_q:
                u = val_q.popleft()
                for dep_src in rev_deps.get(u, []):
                    dep_node = nodes_cache[dep_src]
                    if dep_node.validity != "out":
                        dep_node.validity = "out"
                        val_q.append(dep_src)

            # Recompute conflict flags in dirty_closure
            for nid in dirty_closure:
                nodes_cache[nid].conflict = False
                nodes_cache[nid].conflicts_with = []

            contra_pairs: list[tuple[str, str]] = []
            for start in range(0, len(dirty_list), 450):
                chunk = dirty_list[start : start + 450]
                d_placeholders = ",".join("?" for _ in chunk)
                for r in conn.execute(
                    f"""SELECT src, dst FROM edges
                        WHERE type = 'contradicts' AND state = 'confirmed'
                          AND (src IN ({d_placeholders}) OR dst IN ({d_placeholders}))""",
                    tuple(chunk) + tuple(chunk),
                ).fetchall():
                    contra_pairs.append((r["src"], r["dst"]))

            if contra_pairs:
                def _is_active_in(nid: str) -> bool:
                    if nid in nodes_cache:
                        n = nodes_cache[nid]
                        return n.validity == "in" and not n.deprecated
                    row = conn.execute(
                        "SELECT validity, deprecated FROM nodes WHERE id = ?", (nid,)
                    ).fetchone()
                    return row is not None and row["validity"] == "in" and not bool(row["deprecated"])

                for s, d in contra_pairs:
                    if _is_active_in(s) and _is_active_in(d):
                        if s in nodes_cache:
                            nodes_cache[s].conflict = True
                            if d not in nodes_cache[s].conflicts_with:
                                nodes_cache[s].conflicts_with.append(d)
                        if d in nodes_cache:
                            nodes_cache[d].conflict = True
                            if s not in nodes_cache[d].conflicts_with:
                                nodes_cache[d].conflicts_with.append(s)

            # Topological digest computation within dirty_closure
            indegree: dict[str, int] = {
                nid: sum(1 for d in fwd_deps.get(nid, []) if d in dirty_closure)
                for nid in dirty_closure
            }
            topo_q: deque[str] = deque(sorted(nid for nid, deg in indegree.items() if deg == 0))
            while topo_q:
                nid = topo_q.popleft()
                node = nodes_cache[nid]
                up_digs: list[tuple[str, str]] = []
                for dst in fwd_deps.get(nid, []):
                    dig = (
                        nodes_cache[dst].status_digest
                        if dst in dirty_closure
                        else upstream_digests.get(dst, "")
                    )
                    up_digs.append((dst, dig))
                node.status_digest = compute_card_digest(
                    node.validity, node.confidence, node.last_event_id, up_digs
                )
                for dep_src in rev_deps.get(nid, []):
                    indegree[dep_src] -= 1
                    if indegree[dep_src] == 0:
                        topo_q.append(dep_src)

            # Batch upsert nodes and cards
            node_upserts = []
            card_upserts = []
            for nid in dirty_closure:
                n = nodes_cache[nid]
                n.conflicts_with.sort()
                node_upserts.append(
                    (
                        n.id,
                        n.kind,
                        n.statement,
                        _json_canon(n.scope),
                        n.review_after,
                        n.falsifier,
                        _json_canon(n.tags),
                        n.note,
                        1 if n.deprecated else 0,
                        n.deprecated_reason,
                        n.confidence,
                        n.validity,
                        1 if n.conflict else 0,
                        _json_canon(n.conflicts_with),
                        1 if n.has_accepted_defeater else 0,
                        n.last_event_id,
                        n.created_at,
                        n.updated_at,
                    )
                )
                deps_card = [
                    {
                        "id": dst,
                        "validity": (
                            nodes_cache[dst].validity
                            if dst in dirty_closure
                            else upstream_validities.get(dst, "in")
                        ),
                    }
                    for dst in sorted(fwd_deps.get(nid, []))
                ]
                counts = _compute_evidence_counts(ev_by_node.get(nid, []))
                card_upserts.append(
                    (
                        n.id,
                        n.kind,
                        n.statement,
                        _json_canon(n.scope),
                        n.confidence,
                        n.validity,
                        _json_canon(deps_card),
                        _json_canon(counts),
                        n.last_event_id,
                        n.status_digest,
                    )
                )

            conn.executemany(
                """INSERT INTO nodes (
                    id, kind, statement, scope_json, review_after, falsifier, tags_json, note,
                    deprecated, deprecated_reason, confidence, validity, conflict, conflicts_with_json,
                    has_accepted_defeater, last_event_id, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET
                    kind=excluded.kind,
                    statement=excluded.statement,
                    scope_json=excluded.scope_json,
                    review_after=excluded.review_after,
                    falsifier=excluded.falsifier,
                    tags_json=excluded.tags_json,
                    note=excluded.note,
                    deprecated=excluded.deprecated,
                    deprecated_reason=excluded.deprecated_reason,
                    confidence=excluded.confidence,
                    validity=excluded.validity,
                    conflict=excluded.conflict,
                    conflicts_with_json=excluded.conflicts_with_json,
                    has_accepted_defeater=excluded.has_accepted_defeater,
                    last_event_id=excluded.last_event_id,
                    updated_at=excluded.updated_at""",
                node_upserts,
            )

            conn.executemany(
                """INSERT INTO cards (
                    node_id, kind, statement, scope_json, confidence, validity,
                    depends_json, evidence_counts_json, last_event_id, status_digest
                ) VALUES (?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(node_id) DO UPDATE SET
                    kind=excluded.kind,
                    statement=excluded.statement,
                    scope_json=excluded.scope_json,
                    confidence=excluded.confidence,
                    validity=excluded.validity,
                    depends_json=excluded.depends_json,
                    evidence_counts_json=excluded.evidence_counts_json,
                    last_event_id=excluded.last_event_id,
                    status_digest=excluded.status_digest""",
                card_upserts,
            )

            if fts5_ok and fts_dirty_nodes:
                fts_list = [nid for nid in fts_dirty_nodes if nid in nodes_cache]
                for start in range(0, len(fts_list), 500):
                    chunk = fts_list[start : start + 500]
                    f_ph = ",".join("?" for _ in chunk)
                    conn.execute(f"DELETE FROM nodes_fts WHERE node_id IN ({f_ph})", tuple(chunk))
                conn.executemany(
                    "INSERT INTO nodes_fts (node_id, statement, note, tags) VALUES (?,?,?,?)",
                    [
                        (
                            nodes_cache[nid].id,
                            nodes_cache[nid].statement,
                            nodes_cache[nid].note or "",
                            " ".join(nodes_cache[nid].tags),
                        )
                        for nid in fts_list
                    ],
                )

        if new_seen_ids:
            conn.executemany(
                "INSERT INTO seen_events (event_id) VALUES (?)",
                [(eid,) for eid in new_seen_ids],
            )

        for fname, offset, psha in updated_cursors:
            conn.execute(
                """INSERT INTO file_cursors (filename, byte_offset, prefix_sha256)
                VALUES (?,?,?)
                ON CONFLICT(filename) DO UPDATE SET
                    byte_offset=excluded.byte_offset,
                    prefix_sha256=excluded.prefix_sha256""",
                (fname, offset, psha),
            )

        if new_issues:
            conn.executemany(
                """INSERT INTO replay_errors (
                    file, line_no, code, msg_key, params_json, event_id, subject
                ) VALUES (?,?,?,?,?,?,?)""",
                [
                    (
                        iss.file or "",
                        iss.line_no or 0,
                        iss.code,
                        iss.msg_key,
                        _json_canon(iss.params),
                        iss.event_id,
                        iss.subject,
                    )
                    for iss in new_issues
                ],
            )

        conn.execute(
            """UPDATE replay_cursor
               SET last_event_id = ?, last_event_ts = ?, applied_count = ?, updated_at = ?
               WHERE id = 1""",
            (last_id, last_ts, applied_count, format_utc_iso_ms(utc_now_ms())),
        )
        conn.commit()

        total_nodes = conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
        total_edges = conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
        return {
            "mode": "incremental",
            "events": len(valid_events),
            "nodes": total_nodes,
            "edges": total_edges,
            "last_event_id": last_id,
            "fts5_available": fts5_ok,
            "issues": new_issues,
        }
    except sqlite3.Error:
        return None
    finally:
        conn.close()


def rebuild_projection(project_root: Path, *, full: bool = False) -> dict[str, object]:
    """Rebuild SQLite projection incrementally or fully from event logs."""
    data_dir = get_data_dir(project_root)
    db_path = get_db_path(data_dir)
    if not full:
        inc_result = _try_incremental_rebuild(data_dir, db_path)
        if inc_result is not None:
            return inc_result
    return _full_rebuild(data_dir, db_path)


def search_nodes_projection(
    conn: sqlite3.Connection, query: str, *, force_like: bool = False
) -> list[dict[str, object]]:
    """Search nodes via FTS5 when available, falling back cleanly to LIKE."""
    row = conn.execute("SELECT fts5_available FROM replay_cursor WHERE id = 1").fetchone()
    use_fts = bool(row["fts5_available"]) if row is not None else False
    if force_like:
        use_fts = False

    if use_fts:
        try:
            rows = conn.execute(
                """SELECT n.id, n.kind, n.statement, n.confidence, n.validity
                   FROM nodes_fts f
                   JOIN nodes n ON n.id = f.node_id
                   WHERE nodes_fts MATCH ?
                   ORDER BY n.id""",
                (query,),
            ).fetchall()
            return [dict(r) for r in rows]
        except sqlite3.OperationalError:
            pass

    pattern = f"%{query}%"
    rows = conn.execute(
        """SELECT id, kind, statement, confidence, validity
           FROM nodes
           WHERE statement LIKE ? OR COALESCE(note, '') LIKE ? OR tags_json LIKE ?
           ORDER BY id""",
        (pattern, pattern, pattern),
    ).fetchall()
    return [dict(r) for r in rows]
