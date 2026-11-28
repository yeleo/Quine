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
    _apply_event_impl,
    compute_blocked_by_open_question,
    compute_card_digest,
    compute_hearsay_only,
    compute_node_needs_review,
    replay_events_to_state,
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
    OptionState,
    ReplayIssue,
    SearchRecord,
)
from quine_belief.core.store import get_data_dir
from quine_belief.core.validate import validate_envelope_structure, validate_payload_structure

PROJECTION_SCHEMA_VERSION = "5"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS nodes (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    statement TEXT NOT NULL,
    scope_json TEXT NOT NULL,
    scope_universal INTEGER NOT NULL DEFAULT 0,
    review_after TEXT,
    falsifier TEXT,
    why_it_matters TEXT,
    question_status TEXT,
    answer_node TEXT,
    question_note TEXT,
    tags_json TEXT NOT NULL,
    note TEXT,
    selection TEXT,
    revisit_if TEXT,
    deprecated INTEGER NOT NULL DEFAULT 0,
    deprecated_reason TEXT,
    confidence TEXT,
    validity TEXT NOT NULL,
    conflict INTEGER NOT NULL DEFAULT 0,
    conflicts_with_json TEXT NOT NULL DEFAULT '[]',
    has_accepted_defeater INTEGER NOT NULL DEFAULT 0,
    hearsay_only INTEGER NOT NULL DEFAULT 0,
    blocked_by_open_question_json TEXT NOT NULL DEFAULT '[]',
    state_ts TEXT,
    ack_ts TEXT NOT NULL DEFAULT '',
    needs_review INTEGER NOT NULL DEFAULT 0,
    delegated INTEGER NOT NULL DEFAULT 0,
    last_event_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS options (
    node_id TEXT NOT NULL,
    opt_key TEXT NOT NULL,
    summary TEXT NOT NULL,
    state TEXT NOT NULL,
    reason_rejected TEXT,
    note TEXT,
    last_reason TEXT,
    reopen_reason TEXT,
    was_rejected INTEGER NOT NULL DEFAULT 0,
    last_event_id TEXT NOT NULL,
    PRIMARY KEY (node_id, opt_key)
);

CREATE INDEX IF NOT EXISTS idx_options_node_id ON options(node_id);

CREATE TABLE IF NOT EXISTS edges (
    src TEXT NOT NULL,
    type TEXT NOT NULL,
    dst TEXT NOT NULL,
    option_key TEXT NOT NULL DEFAULT '',
    state TEXT NOT NULL,
    rationale TEXT,
    reopen_reason TEXT,
    note TEXT,
    was_rejected INTEGER NOT NULL DEFAULT 0,
    reopened_without_reason INTEGER NOT NULL DEFAULT 0,
    last_event_id TEXT NOT NULL,
    PRIMARY KEY (src, type, dst, option_key)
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
    basis TEXT,
    certainty TEXT,
    told_by TEXT,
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
    note TEXT NOT NULL,
    method TEXT,
    query TEXT
);

CREATE INDEX IF NOT EXISTS idx_searches_node_id ON searches(node_id);

CREATE TABLE IF NOT EXISTS cards (
    node_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    statement TEXT NOT NULL,
    scope_json TEXT NOT NULL,
    scope_universal INTEGER NOT NULL DEFAULT 0,
    question_status TEXT,
    answer_node TEXT,
    confidence TEXT,
    validity TEXT NOT NULL,
    needs_review INTEGER NOT NULL DEFAULT 0,
    delegated INTEGER NOT NULL DEFAULT 0,
    hearsay_only INTEGER NOT NULL DEFAULT 0,
    blocked_by_open_question_json TEXT NOT NULL DEFAULT '[]',
    options_json TEXT NOT NULL DEFAULT '[]',
    under_json TEXT,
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


def _build_card_options_and_under(
    state: GraphState, nid: str
) -> tuple[list[dict[str, object]], dict[str, object] | None]:
    opts_map = state.options.get(nid, {})
    opts_list = [
        {
            "key": o.key,
            "summary": o.summary,
            "state": o.state,
            "reason_rejected": o.reason_rejected,
        }
        for _, o in sorted(opts_map.items())
    ]
    under_info: dict[str, object] | None = None
    under_ref = state.confirmed_under_by_src.get(nid)
    if under_ref is not None:
        parent_id, opt_key = under_ref
        parent_node = state.nodes.get(parent_id)
        opt_obj = state.options.get(parent_id, {}).get(opt_key)
        under_info = {
            "decision_id": parent_id,
            "option": opt_key,
            "decision_validity": parent_node.validity if parent_node else None,
            "option_state": opt_obj.state if opt_obj else None,
        }
    return opts_list, under_info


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
            1 if n.scope_universal else 0,
            n.review_after,
            n.falsifier,
            n.why_it_matters,
            n.question_status,
            n.answer_node,
            n.question_note,
            _json_canon(n.tags),
            n.note,
            n.selection,
            n.revisit_if,
            1 if n.deprecated else 0,
            n.deprecated_reason,
            n.confidence,
            n.validity,
            1 if n.conflict else 0,
            _json_canon(n.conflicts_with),
            1 if n.has_accepted_defeater else 0,
            1 if n.hearsay_only else 0,
            _json_canon(n.blocked_by_open_question),
            n.state_ts,
            n.ack_ts,
            1 if n.needs_review else 0,
            1 if n.delegated else 0,
            n.last_event_id,
            n.created_at,
            n.updated_at,
        )
        for n in state.nodes.values()
    ]
    conn.executemany(
        """INSERT INTO nodes (
            id, kind, statement, scope_json, scope_universal, review_after, falsifier,
            why_it_matters, question_status, answer_node, question_note,
            tags_json, note, selection, revisit_if, deprecated, deprecated_reason,
            confidence, validity, conflict, conflicts_with_json, has_accepted_defeater,
            hearsay_only, blocked_by_open_question_json,
            state_ts, ack_ts, needs_review, delegated, last_event_id, created_at, updated_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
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

    # Options
    option_rows = [
        (
            o.node_id,
            o.key,
            o.summary,
            o.state,
            o.reason_rejected,
            o.note,
            o.last_reason,
            o.reopen_reason,
            1 if o.was_rejected else 0,
            o.last_event_id,
        )
        for opts in state.options.values()
        for o in opts.values()
    ]
    if option_rows:
        conn.executemany(
            """INSERT INTO options (
                node_id, opt_key, summary, state, reason_rejected, note,
                last_reason, reopen_reason, was_rejected, last_event_id
            ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
            option_rows,
        )

    # Edges
    edge_rows = [
        (
            e.src,
            e.type,
            e.dst,
            e.option,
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
            src, type, dst, option_key, state, rationale, reopen_reason, note,
            was_rejected, reopened_without_reason, last_event_id
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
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
            ev.basis,
            ev.certainty,
            ev.told_by,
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
            reproducible, excerpt, path, uri, note, file_sha256,
            basis, certainty, told_by, retracted,
            retract_reason, scope_conflict, event_id
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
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
        (s.event_id, s.node_id, s.search_kind, s.outcome, s.note, s.method, s.query)
        for s_list in state.node_searches.values()
        for s in s_list
    ]
    conn.executemany(
        "INSERT INTO searches (event_id, node_id, search_kind, outcome, note, method, query) VALUES (?,?,?,?,?,?,?)",
        search_rows,
    )

    # Cards
    card_rows = []
    for nid, node in state.nodes.items():
        deps = [
            {"id": dst, "validity": state.nodes[dst].validity}
            for dst in sorted(state.confirmed_depends_adj.get(nid, ()))
            if dst in state.nodes
        ]
        ev_list = [state.evidence[eid] for eid in state.node_evidence.get(nid, [])]
        counts = _compute_evidence_counts(ev_list)
        opts_list, under_info = _build_card_options_and_under(state, nid)
        card_rows.append(
            (
                node.id,
                node.kind,
                node.statement,
                _json_canon(node.scope),
                1 if node.scope_universal else 0,
                node.question_status,
                node.answer_node,
                node.confidence,
                node.validity,
                1 if node.needs_review else 0,
                1 if node.delegated else 0,
                1 if node.hearsay_only else 0,
                _json_canon(node.blocked_by_open_question),
                _json_canon(opts_list),
                _json_canon(under_info) if under_info is not None else None,
                _json_canon(deps),
                _json_canon(counts),
                node.last_event_id,
                node.status_digest,
            )
        )
    conn.executemany(
        """INSERT INTO cards (
            node_id, kind, statement, scope_json, scope_universal, question_status, answer_node,
            confidence, validity, needs_review, delegated, hearsay_only, blocked_by_open_question_json,
            options_json, under_json, depends_json,
            evidence_counts_json, last_event_id, status_digest
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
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
        scope_universal=bool(row["scope_universal"]),
        review_after=row["review_after"],
        falsifier=row["falsifier"],
        why_it_matters=row["why_it_matters"],
        question_status=row["question_status"],
        answer_node=row["answer_node"],
        question_note=row["question_note"],
        tags=json.loads(row["tags_json"]),
        note=row["note"],
        selection=row["selection"],
        revisit_if=row["revisit_if"],
        deprecated=bool(row["deprecated"]),
        deprecated_reason=row["deprecated_reason"],
        confidence=row["confidence"],
        validity=row["validity"],
        conflict=bool(row["conflict"]),
        conflicts_with=json.loads(row["conflicts_with_json"]),
        has_accepted_defeater=bool(row["has_accepted_defeater"]),
        hearsay_only=bool(row["hearsay_only"]),
        blocked_by_open_question=json.loads(row["blocked_by_open_question_json"]),
        state_ts=row["state_ts"],
        ack_ts=row["ack_ts"],
        needs_review=bool(row["needs_review"]),
        delegated=bool(row["delegated"]),
        last_event_id=row["last_event_id"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_option(row: sqlite3.Row) -> OptionState:
    return OptionState(
        node_id=row["node_id"],
        key=row["opt_key"],
        summary=row["summary"],
        state=row["state"],
        reason_rejected=row["reason_rejected"],
        note=row["note"],
        last_reason=row["last_reason"],
        reopen_reason=row["reopen_reason"],
        was_rejected=bool(row["was_rejected"]),
        last_event_id=row["last_event_id"],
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
        basis=row["basis"],
        certainty=row["certainty"],
        told_by=row["told_by"],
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
        option=row["option_key"],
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

        if not set(saved_cursors.keys()).issubset(current_names):
            return None

        new_items: list[tuple[str, str, str, int, dict[str, Any]]] = []
        new_issues: list[ReplayIssue] = []
        updated_cursors: list[tuple[str, int, str]] = []
        empty_sha = hashlib.sha256(b"").hexdigest()

        for path in current_files:
            size = path.stat().st_size
            old_offset, old_sha = saved_cursors.get(path.name, (0, empty_sha))
            if size < old_offset:
                return None

            if size == old_offset:
                if old_offset > 0 and _hash_file_prefix(path, old_offset) != old_sha:
                    return None
                updated_cursors.append((path.name, size, old_sha))
                continue

            # Single sequential read: verify existing prefix [0..old_offset] and hash + decode tail
            h = hashlib.sha256()
            with path.open("rb") as fh:
                remaining = old_offset
                while remaining > 0:
                    chunk = fh.read(min(65536, remaining))
                    if not chunk:
                        return None
                    h.update(chunk)
                    remaining -= len(chunk)
                if old_offset > 0 and h.hexdigest() != old_sha:
                    return None
                tail_bytes = fh.read()
            h.update(tail_bytes)
            new_size = old_offset + len(tail_bytes)
            updated_cursors.append((path.name, new_size, h.hexdigest()))

            tail_text = tail_bytes.decode("utf-8")
            for idx, raw_line in enumerate(tail_text.splitlines(), start=1):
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

        if last_ts is not None and last_id is not None and new_items:
            first_ts, first_id = new_items[0][0], new_items[0][1]
            if (first_ts, first_id) <= (last_ts, last_id):
                return None

        candidate_ids: set[str] = {ev_id for _, ev_id, _, _, _ in new_items}
        for _, _, _, _, ev in new_items:
            raw_causes = ev.get("causes")
            if isinstance(raw_causes, list):
                for cid in raw_causes:
                    if isinstance(cid, str):
                        candidate_ids.add(cid)

        existing_seen_ids: set[str] = set()
        if candidate_ids:
            cand_list = list(candidate_ids)
            for start in range(0, len(cand_list), 500):
                chunk = cand_list[start : start + 500]
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(
                    f"SELECT event_id FROM seen_events WHERE event_id IN ({ph})",
                    tuple(chunk),
                ):
                    existing_seen_ids.add(row[0])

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

            if ev_id in batch_seen_ids or ev_id in existing_seen_ids:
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
                if cause_id not in batch_seen_ids and cause_id not in existing_seen_ids:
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

        # Determine seed nodes and expand transitive downstream closure along confirmed depends + under
        seed_nodes: set[str] = set()
        fts_dirty_nodes: set[str] = set()
        ev_id_probes: set[str] = set()
        def_id_probes: set[str] = set()
        answer_node_probes: set[str] = set()
        for _, _, ev in valid_events:
            et = ev["type"]
            if et in ("edge.proposed", "edge.resolved"):
                seed_nodes.add(ev["payload"]["edge"]["src"])
                seed_nodes.add(ev["payload"]["edge"]["dst"])
            else:
                seed_nodes.add(ev["subject"])
                if et in ("node.created", "node.revised"):
                    fts_dirty_nodes.add(ev["subject"])
                elif et == "evidence.added":
                    ev_id_probes.add(ev["payload"]["evidence_id"])
                elif et == "defeater.raised":
                    def_id_probes.add(ev["payload"]["defeater_id"])
                elif et == "question.answered":
                    ans_nid = ev["payload"].get("answer_node")
                    if isinstance(ans_nid, str):
                        answer_node_probes.add(ans_nid)

        dirty_closure: set[str] = set(seed_nodes)
        if seed_nodes:
            seed_list = list(seed_nodes)
            for start in range(0, len(seed_list), 500):
                chunk = seed_list[start : start + 500]
                ph = ",".join("?" for _ in chunk)
                cte_sql = f"""
                    WITH RECURSIVE closure(id) AS (
                        SELECT id FROM nodes WHERE id IN ({ph})
                        UNION
                        SELECT e.src
                        FROM edges e
                        JOIN closure c ON e.dst = c.id
                        WHERE e.type IN ('depends', 'under') AND e.state = 'confirmed'
                    )
                    SELECT id FROM closure
                """
                for row in conn.execute(cte_sql, tuple(chunk)).fetchall():
                    dirty_closure.add(row["id"])

            # Include confirmed contradicts partners so conflict flags stay exact
            base_list = list(dirty_closure)
            for start in range(0, len(base_list), 450):
                chunk = base_list[start : start + 450]
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(
                    f"""SELECT src, dst FROM edges
                        WHERE type = 'contradicts' AND state = 'confirmed'
                          AND (src IN ({ph}) OR dst IN ({ph}))""",
                    tuple(chunk) + tuple(chunk),
                ).fetchall():
                    dirty_closure.add(row["src"])
                    dirty_closure.add(row["dst"])

        # Populate an in-memory GraphState overlay covering dirty_closure + direct outside upstreams
        overlay = GraphState()
        overlay.last_event_id = last_id
        overlay.last_event_ts = last_ts
        overlay.applied_count = applied_count

        dirty_list = sorted(dirty_closure)
        for start in range(0, len(dirty_list), 500):
            chunk = dirty_list[start : start + 500]
            ph = ",".join("?" for _ in chunk)
            for row in conn.execute(f"SELECT * FROM nodes WHERE id IN ({ph})", tuple(chunk)).fetchall():
                n = _row_to_node(row)
                overlay.nodes[n.id] = n
                overlay.node_evidence.setdefault(n.id, [])
                overlay.node_defeaters.setdefault(n.id, [])
                overlay.node_searches.setdefault(n.id, [])
                if n.kind == "decision":
                    overlay.options.setdefault(n.id, {})

            for row in conn.execute(f"SELECT * FROM options WHERE node_id IN ({ph})", tuple(chunk)).fetchall():
                opt = _row_to_option(row)
                overlay.options.setdefault(opt.node_id, {})[opt.key] = opt

            for row in conn.execute(
                f"SELECT * FROM evidence WHERE node_id IN ({ph}) ORDER BY event_id", tuple(chunk)
            ).fetchall():
                ev_obj = _row_to_evidence(row)
                overlay.evidence[ev_obj.evidence_id] = ev_obj
                overlay.node_evidence.setdefault(ev_obj.node_id, []).append(ev_obj.evidence_id)

            for row in conn.execute(
                f"SELECT * FROM defeaters WHERE node_id IN ({ph}) ORDER BY raised_event_id", tuple(chunk)
            ).fetchall():
                d_obj = _row_to_defeater(row)
                overlay.defeaters[d_obj.defeater_id] = d_obj
                overlay.node_defeaters.setdefault(d_obj.node_id, []).append(d_obj.defeater_id)

            for row in conn.execute(
                f"SELECT * FROM searches WHERE node_id IN ({ph}) ORDER BY event_id", tuple(chunk)
            ).fetchall():
                s_obj = SearchRecord(
                    event_id=row["event_id"],
                    node_id=row["node_id"],
                    search_kind=row["search_kind"],
                    outcome=row["outcome"],
                    note=row["note"],
                    method=row["method"],
                    query=row["query"],
                )
                overlay.node_searches.setdefault(s_obj.node_id, []).append(s_obj)

        # Load all edges with src in dirty_closure OR dst in dirty_closure (for confirms/contradicts)
        outside_upstreams: set[str] = set()
        for start in range(0, len(dirty_list), 450):
            chunk = dirty_list[start : start + 450]
            ph = ",".join("?" for _ in chunk)
            for row in conn.execute(
                f"""SELECT * FROM edges
                    WHERE src IN ({ph}) OR dst IN ({ph})""",
                tuple(chunk) + tuple(chunk),
            ).fetchall():
                e = _row_to_edge(row)
                overlay.edges[e.key] = e
                if e.state == "confirmed":
                    if e.type == "depends":
                        overlay.confirmed_depends_adj.setdefault(e.src, set()).add(e.dst)
                        overlay.confirmed_depends_rev.setdefault(e.dst, set()).add(e.src)
                    elif e.type == "under":
                        overlay.confirmed_under_by_src[e.src] = (e.dst, e.option)
                        overlay.confirmed_under_by_dst.setdefault(e.dst, set()).add(e.src)
                        overlay.confirmed_under_children.setdefault((e.dst, e.option), set()).add(e.src)
                if e.src in dirty_closure and e.dst not in dirty_closure and e.state == "confirmed":
                    if e.type in ("depends", "under", "contradicts"):
                        outside_upstreams.add(e.dst)

        # Load outside_upstreams (read-only context: nodes, options, card status_digest)
        outside_digests: dict[str, str] = {}
        if outside_upstreams:
            out_list = sorted(outside_upstreams)
            for start in range(0, len(out_list), 500):
                chunk = out_list[start : start + 500]
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(f"SELECT * FROM nodes WHERE id IN ({ph})", tuple(chunk)).fetchall():
                    n = _row_to_node(row)
                    overlay.nodes[n.id] = n
                for row in conn.execute(f"SELECT * FROM options WHERE node_id IN ({ph})", tuple(chunk)).fetchall():
                    opt = _row_to_option(row)
                    overlay.options.setdefault(opt.node_id, {})[opt.key] = opt
                for row in conn.execute(
                    f"SELECT node_id, status_digest FROM cards WHERE node_id IN ({ph})", tuple(chunk)
                ).fetchall():
                    outside_digests[row["node_id"]] = row["status_digest"]

        if answer_node_probes:
            ans_probe_list = [nid for nid in sorted(answer_node_probes) if nid not in overlay.nodes]
            for start in range(0, len(ans_probe_list), 500):
                chunk = ans_probe_list[start : start + 500]
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(f"SELECT * FROM nodes WHERE id IN ({ph})", tuple(chunk)).fetchall():
                    n = _row_to_node(row)
                    overlay.nodes[n.id] = n

        # Check evidence/defeater ID collisions against nodes outside dirty_closure
        if ev_id_probes:
            probe_list = [eid for eid in ev_id_probes if eid not in overlay.evidence]
            for start in range(0, len(probe_list), 500):
                chunk = probe_list[start : start + 500]
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(
                    f"SELECT * FROM evidence WHERE evidence_id IN ({ph})", tuple(chunk)
                ).fetchall():
                    ev_obj = _row_to_evidence(row)
                    overlay.evidence[ev_obj.evidence_id] = ev_obj
        if def_id_probes:
            probe_list = [did for did in def_id_probes if did not in overlay.defeaters]
            for start in range(0, len(probe_list), 500):
                chunk = probe_list[start : start + 500]
                ph = ",".join("?" for _ in chunk)
                for row in conn.execute(
                    f"SELECT * FROM defeaters WHERE defeater_id IN ({ph})", tuple(chunk)
                ).fetchall():
                    d_obj = _row_to_defeater(row)
                    overlay.defeaters[d_obj.defeater_id] = d_obj

        # Check cycles if a new confirmed depends/under edge connects nodes via DB outside dirty_closure
        def db_has_confirmed_dependency_path(start: str, target: str) -> bool:
            if start == target:
                return True
            visited: set[str] = {start}
            q: deque[str] = deque([start])
            while q:
                cur = q.popleft()
                db_dsts = {
                    r["dst"]
                    for r in conn.execute(
                        "SELECT dst FROM edges WHERE src = ? AND type IN ('depends', 'under') AND state = 'confirmed'",
                        (cur,),
                    ).fetchall()
                }
                for e_obj in overlay.edges.values():
                    if e_obj.src == cur and e_obj.type in ("depends", "under"):
                        if e_obj.state == "confirmed":
                            db_dsts.add(e_obj.dst)
                        else:
                            db_dsts.discard(e_obj.dst)
                for nxt in db_dsts:
                    if nxt == target:
                        return True
                    if nxt not in visited:
                        visited.add(nxt)
                        q.append(nxt)
            return False

        # Apply valid events onto overlay using the exact replay semantics
        new_seen_ids: list[str] = []
        new_search_records: list[SearchRecord] = []
        before_search_counts = {nid: len(lst) for nid, lst in overlay.node_searches.items()}
        before_ev_ids = set(overlay.evidence.keys())
        before_def_ids = set(overlay.defeaters.keys())
        dirty_evidence_ids: set[str] = set()
        dirty_defeater_ids: set[str] = set()
        dirty_option_keys: set[tuple[str, str]] = set()
        dirty_edge_keys: set[tuple[str, str, str, str]] = set()

        for fname, line_no, event in valid_events:
            ev_id = event["id"]
            ev_type = event["type"]
            payload = event["payload"]

            if ev_type == "edge.resolved":
                e_ref = payload["edge"]
                if e_ref["type"] in ("depends", "under") and payload["state"] == "confirmed":
                    if e_ref["src"] == e_ref["dst"] or db_has_confirmed_dependency_path(
                        e_ref["dst"], e_ref["src"]
                    ):
                        return None  # Fallback to full rebuild when cycle exists

            issue_start = len(overlay.issues)
            _apply_event_impl(overlay, event, strict=False)
            new_seen_ids.append(ev_id)
            for iss in overlay.issues[issue_start:]:
                iss.file = fname
                iss.line_no = line_no
                new_issues.append(iss)

            if ev_type == "node.created":
                dirty_closure.add(event["subject"])
            elif ev_type == "node.revised" and "scope" in payload:
                for eid in overlay.node_evidence.get(event["subject"], ()):
                    dirty_evidence_ids.add(eid)
            elif ev_type in ("evidence.added", "evidence.retracted"):
                eid = payload["evidence_id"]
                if eid in overlay.evidence:
                    dirty_evidence_ids.add(eid)
            elif ev_type in ("defeater.raised", "defeater.resolved"):
                did = payload["defeater_id"]
                if did in overlay.defeaters:
                    dirty_defeater_ids.add(did)
            elif ev_type in ("option.defined", "option.state_set"):
                ok_key = (event["subject"], payload["key"])
                if ok_key[1] in overlay.options.get(ok_key[0], {}):
                    dirty_option_keys.add(ok_key)
            elif ev_type in ("edge.proposed", "edge.resolved"):
                e_ref = payload["edge"]
                ekey = (
                    e_ref["src"],
                    e_ref["type"],
                    e_ref["dst"],
                    e_ref.get("option", "") if e_ref["type"] == "under" else "",
                )
                if ekey in overlay.edges:
                    dirty_edge_keys.add(ekey)

        for nid, lst in overlay.node_searches.items():
            prev_len = before_search_counts.get(nid, 0)
            if len(lst) > prev_len:
                new_search_records.extend(lst[prev_len:])
        dirty_evidence_ids.update(set(overlay.evidence.keys()) - before_ev_ids)
        dirty_defeater_ids.update(set(overlay.defeaters.keys()) - before_def_ids)

        # Restrict final updates to nodes actually in dirty_closure (and newly created ones)
        active_dirty = {nid for nid in dirty_closure if nid in overlay.nodes}

        # Recompute needs_review, hearsay_only, question blocks, conflict flags, and topological status_digests on active_dirty
        for nid in active_dirty:
            node = overlay.nodes[nid]
            node.needs_review = compute_node_needs_review(overlay, node)
            ev_list = [
                overlay.evidence[eid]
                for eid in overlay.node_evidence.get(nid, [])
                if eid in overlay.evidence
            ]
            node.hearsay_only = compute_hearsay_only(node, ev_list)
            node.blocked_by_open_question = compute_blocked_by_open_question(overlay, node)
            node.conflict = False
            node.conflicts_with = []

        for e in overlay.edges.values():
            if e.type == "contradicts" and e.state == "confirmed":
                n_src = overlay.nodes.get(e.src)
                n_dst = overlay.nodes.get(e.dst)
                if (
                    n_src is not None
                    and n_dst is not None
                    and n_src.validity == "in"
                    and n_dst.validity == "in"
                    and not n_src.deprecated
                    and not n_dst.deprecated
                ):
                    if e.src in active_dirty:
                        n_src.conflict = True
                        if e.dst not in n_src.conflicts_with:
                            n_src.conflicts_with.append(e.dst)
                    if e.dst in active_dirty:
                        n_dst.conflict = True
                        if e.src not in n_dst.conflicts_with:
                            n_dst.conflicts_with.append(e.src)

        for nid in active_dirty:
            overlay.nodes[nid].conflicts_with.sort()

        fwd_parents: dict[str, list[str]] = {}
        rev_children: dict[str, list[str]] = {}
        for nid in active_dirty:
            parents: list[str] = []
            for dst in overlay.confirmed_depends_adj.get(nid, ()):
                if dst in overlay.nodes and dst in active_dirty:
                    parents.append(dst)
            under_ref = overlay.confirmed_under_by_src.get(nid)
            if under_ref is not None and under_ref[0] in active_dirty and under_ref[0] not in parents:
                parents.append(under_ref[0])
            if parents:
                fwd_parents[nid] = parents
                for p in parents:
                    rev_children.setdefault(p, []).append(nid)

        indegree: dict[str, int] = {nid: len(fwd_parents.get(nid, ())) for nid in active_dirty}
        topo_q: deque[str] = deque(sorted(nid for nid, deg in indegree.items() if deg == 0))
        processed: set[str] = set()

        def _compute_dirty_digest(nid: str, *, cycle_fallback: bool = False) -> None:
            node = overlay.nodes[nid]
            upstream: list[tuple[str, str]] = []
            for dst in overlay.confirmed_depends_adj.get(nid, ()):
                if dst in overlay.nodes:
                    dig = (
                        overlay.nodes[dst].status_digest
                        if dst in active_dirty
                        else outside_digests.get(dst, "")
                    )
                    if cycle_fallback and not dig:
                        dig = "CYCLE"
                    upstream.append((dst, dig))
            under_ref = overlay.confirmed_under_by_src.get(nid)
            if under_ref is not None and under_ref[0] in overlay.nodes:
                p_id = under_ref[0]
                if p_id not in overlay.confirmed_depends_adj.get(nid, ()):
                    dig = (
                        overlay.nodes[p_id].status_digest
                        if p_id in active_dirty
                        else outside_digests.get(p_id, "")
                    )
                    if cycle_fallback and not dig:
                        dig = "CYCLE"
                    upstream.append((p_id, dig))
            opts_map = overlay.options.get(nid)
            opts_summary = [(o.key, o.state) for o in opts_map.values()] if opts_map else None
            node.status_digest = compute_card_digest(
                node.validity,
                node.confidence,
                node.last_event_id,
                upstream,
                needs_review=node.needs_review,
                options_summary=opts_summary,
                under_ref=under_ref,
                delegated=node.delegated,
                hearsay_only=node.hearsay_only,
                blocked_by_open_question=node.blocked_by_open_question,
            )

        while topo_q:
            nid = topo_q.popleft()
            processed.add(nid)
            _compute_dirty_digest(nid)
            for dep_src in rev_children.get(nid, ()):
                indegree[dep_src] -= 1
                if indegree[dep_src] == 0:
                    topo_q.append(dep_src)

        for nid in sorted(active_dirty - processed):
            _compute_dirty_digest(nid, cycle_fallback=True)

        # Persist changes in SQLite transaction
        if dirty_edge_keys:
            conn.executemany(
                """INSERT INTO edges (
                    src, type, dst, option_key, state, rationale, reopen_reason, note,
                    was_rejected, reopened_without_reason, last_event_id
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(src, type, dst, option_key) DO UPDATE SET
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
                        e.option,
                        e.state,
                        e.rationale,
                        e.reopen_reason,
                        e.note,
                        1 if e.was_rejected else 0,
                        1 if e.reopened_without_reason else 0,
                        e.last_event_id,
                    )
                    for e in (overlay.edges[k] for k in dirty_edge_keys)
                ],
            )

        if dirty_option_keys:
            conn.executemany(
                """INSERT INTO options (
                    node_id, opt_key, summary, state, reason_rejected, note,
                    last_reason, reopen_reason, was_rejected, last_event_id
                ) VALUES (?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(node_id, opt_key) DO UPDATE SET
                    summary=excluded.summary,
                    state=excluded.state,
                    reason_rejected=excluded.reason_rejected,
                    note=excluded.note,
                    last_reason=excluded.last_reason,
                    reopen_reason=excluded.reopen_reason,
                    was_rejected=excluded.was_rejected,
                    last_event_id=excluded.last_event_id""",
                [
                    (
                        o.node_id,
                        o.key,
                        o.summary,
                        o.state,
                        o.reason_rejected,
                        o.note,
                        o.last_reason,
                        o.reopen_reason,
                        1 if o.was_rejected else 0,
                        o.last_event_id,
                    )
                    for o in (overlay.options[nid][k] for nid, k in dirty_option_keys)
                ],
            )

        if dirty_evidence_ids:
            conn.executemany(
                """INSERT INTO evidence (
                    evidence_id, node_id, kind, method, result, scope_json, observed_at,
                    reproducible, excerpt, path, uri, note, file_sha256,
                    basis, certainty, told_by, retracted,
                    retract_reason, scope_conflict, event_id
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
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
                        ev.basis,
                        ev.certainty,
                        ev.told_by,
                        1 if ev.retracted else 0,
                        ev.retract_reason,
                        1 if ev.scope_conflict else 0,
                        ev.event_id,
                    )
                    for ev in (overlay.evidence[eid] for eid in dirty_evidence_ids)
                ],
            )

        if dirty_defeater_ids:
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
                    for d in (overlay.defeaters[did] for did in dirty_defeater_ids)
                ],
            )

        if new_search_records:
            conn.executemany(
                "INSERT INTO searches (event_id, node_id, search_kind, outcome, note, method, query) VALUES (?,?,?,?,?,?,?)",
                [
                    (s.event_id, s.node_id, s.search_kind, s.outcome, s.note, s.method, s.query)
                    for s in new_search_records
                ],
            )

        if active_dirty:
            node_upserts = []
            card_upserts = []
            for nid in active_dirty:
                n = overlay.nodes[nid]
                scope_canon = _json_canon(n.scope)
                node_upserts.append(
                    (
                        n.id,
                        n.kind,
                        n.statement,
                        scope_canon,
                        1 if n.scope_universal else 0,
                        n.review_after,
                        n.falsifier,
                        n.why_it_matters,
                        n.question_status,
                        n.answer_node,
                        n.question_note,
                        _json_canon(n.tags),
                        n.note,
                        n.selection,
                        n.revisit_if,
                        1 if n.deprecated else 0,
                        n.deprecated_reason,
                        n.confidence,
                        n.validity,
                        1 if n.conflict else 0,
                        _json_canon(n.conflicts_with),
                        1 if n.has_accepted_defeater else 0,
                        1 if n.hearsay_only else 0,
                        _json_canon(n.blocked_by_open_question),
                        n.state_ts,
                        n.ack_ts,
                        1 if n.needs_review else 0,
                        1 if n.delegated else 0,
                        n.last_event_id,
                        n.created_at,
                        n.updated_at,
                    )
                )
                deps_card = [
                    {
                        "id": dst,
                        "validity": overlay.nodes[dst].validity if dst in overlay.nodes else "in",
                    }
                    for dst in sorted(overlay.confirmed_depends_adj.get(nid, ()))
                ]
                ev_list = [
                    overlay.evidence[eid]
                    for eid in overlay.node_evidence.get(nid, [])
                    if eid in overlay.evidence
                ]
                counts = _compute_evidence_counts(ev_list)
                opts_list, under_info = _build_card_options_and_under(overlay, nid)
                card_upserts.append(
                    (
                        n.id,
                        n.kind,
                        n.statement,
                        scope_canon,
                        1 if n.scope_universal else 0,
                        n.question_status,
                        n.answer_node,
                        n.confidence,
                        n.validity,
                        1 if n.needs_review else 0,
                        1 if n.delegated else 0,
                        1 if n.hearsay_only else 0,
                        _json_canon(n.blocked_by_open_question),
                        _json_canon(opts_list),
                        _json_canon(under_info) if under_info is not None else None,
                        _json_canon(deps_card),
                        _json_canon(counts),
                        n.last_event_id,
                        n.status_digest,
                    )
                )

            conn.executemany(
                """INSERT INTO nodes (
                    id, kind, statement, scope_json, scope_universal, review_after, falsifier,
                    why_it_matters, question_status, answer_node, question_note,
                    tags_json, note, selection, revisit_if, deprecated, deprecated_reason,
                    confidence, validity, conflict, conflicts_with_json, has_accepted_defeater,
                    hearsay_only, blocked_by_open_question_json, state_ts, ack_ts,
                    needs_review, delegated, last_event_id, created_at, updated_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(id) DO UPDATE SET
                    kind=excluded.kind,
                    statement=excluded.statement,
                    scope_json=excluded.scope_json,
                    scope_universal=excluded.scope_universal,
                    review_after=excluded.review_after,
                    falsifier=excluded.falsifier,
                    why_it_matters=excluded.why_it_matters,
                    question_status=excluded.question_status,
                    answer_node=excluded.answer_node,
                    question_note=excluded.question_note,
                    tags_json=excluded.tags_json,
                    note=excluded.note,
                    selection=excluded.selection,
                    revisit_if=excluded.revisit_if,
                    deprecated=excluded.deprecated,
                    deprecated_reason=excluded.deprecated_reason,
                    confidence=excluded.confidence,
                    validity=excluded.validity,
                    conflict=excluded.conflict,
                    conflicts_with_json=excluded.conflicts_with_json,
                    has_accepted_defeater=excluded.has_accepted_defeater,
                    hearsay_only=excluded.hearsay_only,
                    blocked_by_open_question_json=excluded.blocked_by_open_question_json,
                    state_ts=excluded.state_ts,
                    ack_ts=excluded.ack_ts,
                    needs_review=excluded.needs_review,
                    delegated=excluded.delegated,
                    last_event_id=excluded.last_event_id,
                    updated_at=excluded.updated_at""",
                node_upserts,
            )

            conn.executemany(
                """INSERT INTO cards (
                    node_id, kind, statement, scope_json, scope_universal, question_status, answer_node,
                    confidence, validity, needs_review, delegated, hearsay_only,
                    blocked_by_open_question_json, options_json, under_json, depends_json,
                    evidence_counts_json, last_event_id, status_digest
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(node_id) DO UPDATE SET
                    kind=excluded.kind,
                    statement=excluded.statement,
                    scope_json=excluded.scope_json,
                    scope_universal=excluded.scope_universal,
                    question_status=excluded.question_status,
                    answer_node=excluded.answer_node,
                    confidence=excluded.confidence,
                    validity=excluded.validity,
                    needs_review=excluded.needs_review,
                    delegated=excluded.delegated,
                    hearsay_only=excluded.hearsay_only,
                    blocked_by_open_question_json=excluded.blocked_by_open_question_json,
                    options_json=excluded.options_json,
                    under_json=excluded.under_json,
                    depends_json=excluded.depends_json,
                    evidence_counts_json=excluded.evidence_counts_json,
                    last_event_id=excluded.last_event_id,
                    status_digest=excluded.status_digest""",
                card_upserts,
            )

            if fts5_ok and fts_dirty_nodes:
                fts_list = [nid for nid in fts_dirty_nodes if nid in overlay.nodes]
                for start in range(0, len(fts_list), 500):
                    chunk = fts_list[start : start + 500]
                    f_ph = ",".join("?" for _ in chunk)
                    conn.execute(f"DELETE FROM nodes_fts WHERE node_id IN ({f_ph})", tuple(chunk))
                conn.executemany(
                    "INSERT INTO nodes_fts (node_id, statement, note, tags) VALUES (?,?,?,?)",
                    [
                        (
                            overlay.nodes[nid].id,
                            overlay.nodes[nid].statement,
                            overlay.nodes[nid].note or "",
                            " ".join(overlay.nodes[nid].tags),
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
            (
                overlay.last_event_id,
                overlay.last_event_ts,
                overlay.applied_count,
                format_utc_iso_ms(utc_now_ms()),
            ),
        )
        conn.commit()

        total_nodes = conn.execute("SELECT COUNT(*) FROM nodes").fetchone()[0]
        total_edges = conn.execute("SELECT COUNT(*) FROM edges").fetchone()[0]
        return {
            "mode": "incremental",
            "events": len(valid_events),
            "nodes": total_nodes,
            "edges": total_edges,
            "last_event_id": overlay.last_event_id,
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
