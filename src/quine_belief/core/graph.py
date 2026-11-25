"""Read-only graph queries: show, card, verify, and impact (with pure counterfactual simulation)."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Any

from quine_belief.core.derive import compute_node_confidence, derive_all
from quine_belief.core.errors import BusinessError
from quine_belief.core.events import format_utc_iso_ms, parse_date_or_iso_utc, utc_now_ms
from quine_belief.core.models import EvidenceState, GraphState
from quine_belief.core.projection import (
    _compute_evidence_counts,
    get_db_path,
    is_projection_fresh,
    open_readonly_db,
)
from quine_belief.core.store import get_data_dir, load_graph_state_from_log


def _ev_dict(ev: EvidenceState) -> dict[str, object]:
    return {
        "evidence_id": ev.evidence_id,
        "kind": ev.kind,
        "method": ev.method,
        "result": ev.result,
        "scope": ev.scope,
        "observed_at": ev.observed_at,
        "reproducible": ev.reproducible,
        "excerpt": ev.excerpt,
        "path": ev.path,
        "uri": ev.uri,
        "note": ev.note,
        "file_sha256": ev.file_sha256,
        "retracted": ev.retracted,
        "retract_reason": ev.retract_reason,
        "scope_conflict": ev.scope_conflict,
        "event_id": ev.event_id,
    }


def _is_review_due(review_after: str | None, now_iso: str | None) -> bool:
    if not review_after:
        return False
    now_dt = (
        parse_date_or_iso_utc(now_iso)
        if now_iso is not None
        else parse_date_or_iso_utc(format_utc_iso_ms(utc_now_ms()))
    )
    return parse_date_or_iso_utc(review_after) < now_dt


def _card_from_state(state: GraphState, node_id: str) -> dict[str, Any]:
    node = state.nodes.get(node_id)
    if node is None:
        raise BusinessError("NODE_NOT_FOUND", "err.node_not_found", node_id=node_id)

    deps = []
    for (src, etype, dst), edge in state.edges.items():
        if src == node_id and etype == "depends" and edge.state == "confirmed":
            if dst in state.nodes:
                deps.append({"id": dst, "validity": state.nodes[dst].validity})
    deps.sort(key=lambda item: item["id"])

    ev_list = [state.evidence[eid] for eid in state.node_evidence.get(node_id, [])]
    counts = _compute_evidence_counts(ev_list)

    return {
        "id": node.id,
        "kind": node.kind,
        "statement": node.statement,
        "scope": node.scope,
        "confidence": node.confidence,
        "validity": node.validity,
        "depends": deps,
        "evidence_counts": counts,
        "last_event_id": node.last_event_id,
        "status_digest": node.status_digest,
    }


def get_card(project_root: Path, node_id: str) -> dict[str, Any]:
    """Retrieve conclusion card for node_id using fresh projection or log replay (read-only)."""
    data_dir = get_data_dir(project_root)
    if is_projection_fresh(project_root):
        conn = open_readonly_db(get_db_path(data_dir))
        try:
            row = conn.execute("SELECT * FROM cards WHERE node_id = ?", (node_id,)).fetchone()
            if row is None:
                raise BusinessError("NODE_NOT_FOUND", "err.node_not_found", node_id=node_id)
            return {
                "id": row["node_id"],
                "kind": row["kind"],
                "statement": row["statement"],
                "scope": json.loads(row["scope_json"]),
                "confidence": row["confidence"],
                "validity": row["validity"],
                "depends": json.loads(row["depends_json"]),
                "evidence_counts": json.loads(row["evidence_counts_json"]),
                "last_event_id": row["last_event_id"],
                "status_digest": row["status_digest"],
            }
        finally:
            conn.close()

    state, _ = load_graph_state_from_log(data_dir)
    return _card_from_state(state, node_id)


def show_node(
    project_root: Path, node_id: str, *, now_iso: str | None = None
) -> dict[str, Any]:
    """Retrieve full derived node state using fresh projection or log replay (read-only)."""
    data_dir = get_data_dir(project_root)
    if is_projection_fresh(project_root):
        conn = open_readonly_db(get_db_path(data_dir))
        try:
            n_row = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
            if n_row is None:
                raise BusinessError("NODE_NOT_FOUND", "err.node_not_found", node_id=node_id)
            card_row = conn.execute(
                "SELECT status_digest, evidence_counts_json FROM cards WHERE node_id = ?",
                (node_id,),
            ).fetchone()
            ev_rows = conn.execute(
                "SELECT * FROM evidence WHERE node_id = ? ORDER BY event_id", (node_id,)
            ).fetchall()
            def_rows = conn.execute(
                "SELECT * FROM defeaters WHERE node_id = ? ORDER BY raised_event_id", (node_id,)
            ).fetchall()
            search_rows = conn.execute(
                "SELECT * FROM searches WHERE node_id = ? ORDER BY event_id", (node_id,)
            ).fetchall()
            edge_rows = conn.execute(
                "SELECT * FROM edges WHERE src = ? OR dst = ? ORDER BY src, type, dst",
                (node_id, node_id),
            ).fetchall()

            return {
                "id": n_row["id"],
                "kind": n_row["kind"],
                "statement": n_row["statement"],
                "scope": json.loads(n_row["scope_json"]),
                "review_after": n_row["review_after"],
                "review_due": _is_review_due(n_row["review_after"], now_iso),
                "falsifier": n_row["falsifier"],
                "tags": json.loads(n_row["tags_json"]),
                "note": n_row["note"],
                "deprecated": bool(n_row["deprecated"]),
                "deprecated_reason": n_row["deprecated_reason"],
                "confidence": n_row["confidence"],
                "validity": n_row["validity"],
                "conflict": bool(n_row["conflict"]),
                "conflicts_with": json.loads(n_row["conflicts_with_json"]),
                "has_accepted_defeater": bool(n_row["has_accepted_defeater"]),
                "last_event_id": n_row["last_event_id"],
                "created_at": n_row["created_at"],
                "updated_at": n_row["updated_at"],
                "status_digest": card_row["status_digest"] if card_row else "",
                "evidence_counts": (
                    json.loads(card_row["evidence_counts_json"]) if card_row else {}
                ),
                "evidence": [
                    {
                        "evidence_id": r["evidence_id"],
                        "kind": r["kind"],
                        "method": r["method"],
                        "result": r["result"],
                        "scope": json.loads(r["scope_json"]),
                        "observed_at": r["observed_at"],
                        "reproducible": bool(r["reproducible"]),
                        "excerpt": r["excerpt"],
                        "path": r["path"],
                        "uri": r["uri"],
                        "note": r["note"],
                        "file_sha256": r["file_sha256"],
                        "retracted": bool(r["retracted"]),
                        "retract_reason": r["retract_reason"],
                        "scope_conflict": bool(r["scope_conflict"]),
                        "event_id": r["event_id"],
                    }
                    for r in ev_rows
                ],
                "defeaters": [
                    {
                        "defeater_id": r["defeater_id"],
                        "statement": r["statement"],
                        "status": r["status"],
                        "resolution": r["resolution"],
                        "resolution_note": r["resolution_note"],
                        "raised_event_id": r["raised_event_id"],
                        "resolved_event_id": r["resolved_event_id"],
                    }
                    for r in def_rows
                ],
                "searches": [
                    {
                        "event_id": r["event_id"],
                        "search_kind": r["search_kind"],
                        "outcome": r["outcome"],
                        "note": r["note"],
                    }
                    for r in search_rows
                ],
                "edges": {
                    "outgoing": [
                        {
                            "src": r["src"],
                            "type": r["type"],
                            "dst": r["dst"],
                            "state": r["state"],
                            "rationale": r["rationale"],
                            "reopen_reason": r["reopen_reason"],
                            "note": r["note"],
                        }
                        for r in edge_rows
                        if r["src"] == node_id
                    ],
                    "incoming": [
                        {
                            "src": r["src"],
                            "type": r["type"],
                            "dst": r["dst"],
                            "state": r["state"],
                            "rationale": r["rationale"],
                            "reopen_reason": r["reopen_reason"],
                            "note": r["note"],
                        }
                        for r in edge_rows
                        if r["dst"] == node_id
                    ],
                },
            }
        finally:
            conn.close()

    state, _ = load_graph_state_from_log(data_dir)
    node = state.nodes.get(node_id)
    if node is None:
        raise BusinessError("NODE_NOT_FOUND", "err.node_not_found", node_id=node_id)
    ev_list = [state.evidence[eid] for eid in state.node_evidence.get(node_id, [])]
    counts = _compute_evidence_counts(ev_list)
    defs = state.node_defeaters.get(node_id, [])
    searches = state.node_searches.get(node_id, [])
    outgoing = [
        {
            "src": e.src,
            "type": e.type,
            "dst": e.dst,
            "state": e.state,
            "rationale": e.rationale,
            "reopen_reason": e.reopen_reason,
            "note": e.note,
        }
        for (_, _, _), e in sorted(state.edges.items())
        if e.src == node_id
    ]
    incoming = [
        {
            "src": e.src,
            "type": e.type,
            "dst": e.dst,
            "state": e.state,
            "rationale": e.rationale,
            "reopen_reason": e.reopen_reason,
            "note": e.note,
        }
        for (_, _, _), e in sorted(state.edges.items())
        if e.dst == node_id
    ]

    return {
        "id": node.id,
        "kind": node.kind,
        "statement": node.statement,
        "scope": node.scope,
        "review_after": node.review_after,
        "review_due": _is_review_due(node.review_after, now_iso),
        "falsifier": node.falsifier,
        "tags": node.tags,
        "note": node.note,
        "deprecated": node.deprecated,
        "deprecated_reason": node.deprecated_reason,
        "confidence": node.confidence,
        "validity": node.validity,
        "conflict": node.conflict,
        "conflicts_with": node.conflicts_with,
        "has_accepted_defeater": node.has_accepted_defeater,
        "last_event_id": node.last_event_id,
        "created_at": node.created_at,
        "updated_at": node.updated_at,
        "status_digest": node.status_digest,
        "evidence_counts": counts,
        "evidence": [_ev_dict(ev) for ev in ev_list],
        "defeaters": [
            {
                "defeater_id": state.defeaters[did].defeater_id,
                "statement": state.defeaters[did].statement,
                "status": state.defeaters[did].status,
                "resolution": state.defeaters[did].resolution,
                "resolution_note": state.defeaters[did].resolution_note,
                "raised_event_id": state.defeaters[did].raised_event_id,
                "resolved_event_id": state.defeaters[did].resolved_event_id,
            }
            for did in defs
        ],
        "searches": [
            {
                "event_id": s.event_id,
                "search_kind": s.search_kind,
                "outcome": s.outcome,
                "note": s.note,
            }
            for s in searches
        ],
        "edges": {"outgoing": outgoing, "incoming": incoming},
    }


def analyze_impact(
    project_root: Path, node_id: str, *, simulate: str | None = None
) -> dict[str, Any]:
    """Analyze downstream impact (will_be_out and possible) purely read-only."""
    if simulate is not None and simulate not in ("refute", "deprecate"):
        raise ValueError(f"Unsupported simulate mode: {simulate!r}")

    data_dir = get_data_dir(project_root)
    if is_projection_fresh(project_root):
        return _impact_from_sqlite_ro(get_db_path(data_dir), node_id, simulate=simulate)

    state, _ = load_graph_state_from_log(data_dir)
    return _impact_from_state(state, node_id, simulate=simulate)


def _impact_from_sqlite_ro(
    db_path: Path, node_id: str, *, simulate: str | None
) -> dict[str, Any]:
    conn = open_readonly_db(db_path)
    try:
        target_row = conn.execute("SELECT * FROM nodes WHERE id = ?", (node_id,)).fetchone()
        if target_row is None:
            raise BusinessError("NODE_NOT_FOUND", "err.node_not_found", node_id=node_id)

        kind = target_row["kind"]
        if simulate == "refute" and kind not in ("conjecture", "fact"):
            raise BusinessError(
                "SIMULATE_REFUTE_NON_EPISTEMIC",
                "err.simulate_refute_non_epistemic",
                kind=kind,
                node_id=node_id,
            )

        # Cycle-safe UNION recursive CTE for will_be_out
        will_rows = conn.execute(
            """WITH RECURSIVE impacted(id) AS (
                   SELECT src
                   FROM edges
                   WHERE dst = ? AND type = 'depends' AND state = 'confirmed'
                   UNION
                   SELECT e.src
                   FROM edges e
                   JOIN impacted ON e.dst = impacted.id
                   WHERE e.type = 'depends' AND e.state = 'confirmed'
               )
               SELECT id FROM impacted ORDER BY id""",
            (node_id,),
        ).fetchall()
        will_ids = [r["id"] for r in will_rows if r["id"] != node_id]
        will_set = set(will_ids)
        base_set = {node_id} | will_set

        # Possible via proposed/investigating edges touching base_set, then downstream depends
        possible_seed_edges: dict[str, list[dict[str, str]]] = {}
        placeholders = ",".join("?" for _ in base_set)
        base_tuple = tuple(sorted(base_set))
        uncertain_rows = conn.execute(
            f"""SELECT src, type, dst, state FROM edges
                WHERE state IN ('proposed', 'investigating')
                  AND (dst IN ({placeholders}) OR src IN ({placeholders}))""",
            base_tuple + base_tuple,
        ).fetchall()

        for r in uncertain_rows:
            s, et, d, st = r["src"], r["type"], r["dst"], r["state"]
            edge_desc = {"src": s, "type": et, "dst": d, "state": st}
            if et == "depends" and d in base_set and s not in base_set:
                possible_seed_edges.setdefault(s, []).append(edge_desc)
            elif et == "supports" and s in base_set and d not in base_set:
                possible_seed_edges.setdefault(d, []).append(edge_desc)
            elif et == "contradicts":
                if s in base_set and d not in base_set:
                    possible_seed_edges.setdefault(d, []).append(edge_desc)
                if d in base_set and s not in base_set:
                    possible_seed_edges.setdefault(s, []).append(edge_desc)

        possible_set: set[str] = set(possible_seed_edges.keys())
        if possible_set:
            p_tuple = tuple(sorted(possible_set))
            p_ph = ",".join("?" for _ in p_tuple)
            p_down_rows = conn.execute(
                f"""WITH RECURSIVE p_imp(id) AS (
                        SELECT id FROM nodes WHERE id IN ({p_ph})
                        UNION
                        SELECT e.src
                        FROM edges e
                        JOIN p_imp ON e.dst = p_imp.id
                        WHERE e.type = 'depends' AND e.state IN ('confirmed', 'proposed', 'investigating')
                    )
                    SELECT id FROM p_imp""",
                p_tuple,
            ).fetchall()
            for r in p_down_rows:
                pid = r["id"]
                if pid not in base_set:
                    possible_set.add(pid)

        all_needed = sorted(will_set | possible_set)
        details_map: dict[str, dict[str, Any]] = {}
        if all_needed:
            a_ph = ",".join("?" for _ in all_needed)
            a_tuple = tuple(all_needed)
            card_rows = conn.execute(
                f"""SELECT node_id, kind, statement, confidence, validity, evidence_counts_json
                    FROM cards WHERE node_id IN ({a_ph})""",
                a_tuple,
            ).fetchall()
            for r in card_rows:
                counts = json.loads(r["evidence_counts_json"])
                details_map[r["node_id"]] = {
                    "id": r["node_id"],
                    "kind": r["kind"],
                    "statement": r["statement"],
                    "current_confidence": r["confidence"],
                    "current_validity": r["validity"],
                    "evidence_count": counts.get("active_total", 0),
                    "evidence_counts": counts,
                }

        will_be_out = []
        for nid in sorted(will_set):
            item = dict(details_map[nid])
            item["simulated_validity"] = "out"
            will_be_out.append(item)

        possible = []
        for nid in sorted(possible_set):
            item = dict(details_map[nid])
            item["via_edges"] = possible_seed_edges.get(nid, [])
            possible.append(item)

        sim_conf = target_row["confidence"]
        if simulate == "refute":
            sim_conf = "refuted"

        return {
            "id": node_id,
            "kind": kind,
            "simulate": simulate,
            "read_only": True,
            "current_confidence": target_row["confidence"],
            "current_validity": target_row["validity"],
            "simulated_confidence": sim_conf,
            "simulated_validity": "out" if simulate else target_row["validity"],
            "will_be_out": will_be_out,
            "possible": possible,
        }
    finally:
        conn.close()


def _impact_from_state(
    state: GraphState, node_id: str, *, simulate: str | None
) -> dict[str, Any]:
    target = state.nodes.get(node_id)
    if target is None:
        raise BusinessError("NODE_NOT_FOUND", "err.node_not_found", node_id=node_id)

    if simulate == "refute" and target.kind not in ("conjecture", "fact"):
        raise BusinessError(
            "SIMULATE_REFUTE_NON_EPISTEMIC",
            "err.simulate_refute_non_epistemic",
            kind=target.kind,
            node_id=node_id,
        )

    rev_confirmed: dict[str, list[str]] = {}
    rev_all_depends: dict[str, list[str]] = {}
    for (src, etype, dst), edge in state.edges.items():
        if etype == "depends":
            if edge.state == "confirmed":
                rev_confirmed.setdefault(dst, []).append(src)
            if edge.state in ("confirmed", "proposed", "investigating"):
                rev_all_depends.setdefault(dst, []).append(src)

    # BFS for will_be_out
    will_set: set[str] = set()
    q: deque[str] = deque([node_id])
    while q:
        cur = q.popleft()
        for dep_src in rev_confirmed.get(cur, []):
            if dep_src != node_id and dep_src not in will_set:
                will_set.add(dep_src)
                q.append(dep_src)

    base_set = {node_id} | will_set

    # Possible via proposed/investigating edges
    possible_seed_edges: dict[str, list[dict[str, str]]] = {}
    for (_, etype, _), edge in state.edges.items():
        if edge.state not in ("proposed", "investigating"):
            continue
        edge_desc = {"src": edge.src, "type": edge.type, "dst": edge.dst, "state": edge.state}
        if etype == "depends" and edge.dst in base_set and edge.src not in base_set:
            possible_seed_edges.setdefault(edge.src, []).append(edge_desc)
        elif etype == "supports" and edge.src in base_set and edge.dst not in base_set:
            possible_seed_edges.setdefault(edge.dst, []).append(edge_desc)
        elif etype == "contradicts":
            if edge.src in base_set and edge.dst not in base_set:
                possible_seed_edges.setdefault(edge.dst, []).append(edge_desc)
            if edge.dst in base_set and edge.src not in base_set:
                possible_seed_edges.setdefault(edge.src, []).append(edge_desc)

    possible_set: set[str] = set(possible_seed_edges.keys())
    pq: deque[str] = deque(possible_set)
    while pq:
        cur = pq.popleft()
        for dep_src in rev_all_depends.get(cur, []):
            if dep_src not in base_set and dep_src not in possible_set:
                possible_set.add(dep_src)
                pq.append(dep_src)

    def node_entry(nid: str) -> dict[str, Any]:
        n = state.nodes[nid]
        ev_list = [state.evidence[eid] for eid in state.node_evidence.get(nid, [])]
        counts = _compute_evidence_counts(ev_list)
        return {
            "id": n.id,
            "kind": n.kind,
            "statement": n.statement,
            "current_confidence": n.confidence,
            "current_validity": n.validity,
            "evidence_count": counts["active_total"],
            "evidence_counts": counts,
        }

    will_be_out = []
    for nid in sorted(will_set):
        entry = node_entry(nid)
        entry["simulated_validity"] = "out"
        will_be_out.append(entry)

    possible = []
    for nid in sorted(possible_set):
        entry = node_entry(nid)
        entry["via_edges"] = possible_seed_edges.get(nid, [])
        possible.append(entry)

    sim_conf = target.confidence
    if simulate == "refute":
        sim_conf = "refuted"

    return {
        "id": node_id,
        "kind": target.kind,
        "simulate": simulate,
        "read_only": True,
        "current_confidence": target.confidence,
        "current_validity": target.validity,
        "simulated_confidence": sim_conf,
        "simulated_validity": "out" if simulate else target.validity,
        "will_be_out": will_be_out,
        "possible": possible,
    }
