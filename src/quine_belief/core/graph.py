"""Read-only graph queries: show, card, tree, verify, and impact (with pure counterfactual simulation)."""

from __future__ import annotations

import json
import sqlite3
from collections import deque
from pathlib import Path
from typing import Any

from quine_belief.core.derive import (
    _propagate_validity_and_state_ts,
    compute_node_needs_review,
)
from quine_belief.core.errors import BusinessError
from quine_belief.core.events import format_utc_iso_ms, parse_date_or_iso_utc, utc_now_ms
from quine_belief.core.models import EvidenceState, GraphState
from quine_belief.core.projection import (
    _build_card_options_and_under,
    _compute_evidence_counts,
    _row_to_edge,
    _row_to_node,
    _row_to_option,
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
        "basis": ev.basis,
        "certainty": ev.certainty,
        "told_by": ev.told_by,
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

    deps = [
        {"id": dst, "validity": state.nodes[dst].validity}
        for dst in sorted(state.confirmed_depends_adj.get(node_id, ()))
        if dst in state.nodes
    ]
    ev_list = [state.evidence[eid] for eid in state.node_evidence.get(node_id, [])]
    counts = _compute_evidence_counts(ev_list)
    opts_list, under_info = _build_card_options_and_under(state, node_id)

    return {
        "id": node.id,
        "kind": node.kind,
        "statement": node.statement,
        "scope": node.scope,
        "scope_universal": node.scope_universal,
        "question_status": node.question_status,
        "answer_node": node.answer_node,
        "confidence": node.confidence,
        "validity": node.validity,
        "needs_review": node.needs_review,
        "delegated": node.delegated,
        "hearsay_only": node.hearsay_only,
        "blocked_by_open_question": list(node.blocked_by_open_question),
        "options": opts_list,
        "under": under_info,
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
            under_raw = row["under_json"]
            return {
                "id": row["node_id"],
                "kind": row["kind"],
                "statement": row["statement"],
                "scope": json.loads(row["scope_json"]),
                "scope_universal": bool(row["scope_universal"]),
                "question_status": row["question_status"],
                "answer_node": row["answer_node"],
                "confidence": row["confidence"],
                "validity": row["validity"],
                "needs_review": bool(row["needs_review"]),
                "delegated": bool(row["delegated"]),
                "hearsay_only": bool(row["hearsay_only"]),
                "blocked_by_open_question": json.loads(row["blocked_by_open_question_json"]),
                "options": json.loads(row["options_json"]),
                "under": json.loads(under_raw) if under_raw else None,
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
                "SELECT status_digest, evidence_counts_json, under_json FROM cards WHERE node_id = ?",
                (node_id,),
            ).fetchone()
            opt_rows = conn.execute(
                "SELECT * FROM options WHERE node_id = ? ORDER BY opt_key", (node_id,)
            ).fetchall()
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
                "SELECT * FROM edges WHERE src = ? OR dst = ? ORDER BY src, type, dst, option_key",
                (node_id, node_id),
            ).fetchall()

            def _edge_dict_row(r: sqlite3.Row) -> dict[str, object]:
                d: dict[str, object] = {
                    "src": r["src"],
                    "type": r["type"],
                    "dst": r["dst"],
                    "state": r["state"],
                    "rationale": r["rationale"],
                    "reopen_reason": r["reopen_reason"],
                    "note": r["note"],
                }
                if r["type"] == "under":
                    d["option"] = r["option_key"]
                return d

            under_raw = card_row["under_json"] if card_row else None
            return {
                "id": n_row["id"],
                "kind": n_row["kind"],
                "statement": n_row["statement"],
                "scope": json.loads(n_row["scope_json"]),
                "scope_universal": bool(n_row["scope_universal"]),
                "review_after": n_row["review_after"],
                "review_due": _is_review_due(n_row["review_after"], now_iso),
                "falsifier": n_row["falsifier"],
                "why_it_matters": n_row["why_it_matters"],
                "question_status": n_row["question_status"],
                "answer_node": n_row["answer_node"],
                "question_note": n_row["question_note"],
                "tags": json.loads(n_row["tags_json"]),
                "note": n_row["note"],
                "selection": n_row["selection"],
                "revisit_if": n_row["revisit_if"],
                "deprecated": bool(n_row["deprecated"]),
                "deprecated_reason": n_row["deprecated_reason"],
                "confidence": n_row["confidence"],
                "validity": n_row["validity"],
                "conflict": bool(n_row["conflict"]),
                "conflicts_with": json.loads(n_row["conflicts_with_json"]),
                "has_accepted_defeater": bool(n_row["has_accepted_defeater"]),
                "hearsay_only": bool(n_row["hearsay_only"]),
                "blocked_by_open_question": json.loads(n_row["blocked_by_open_question_json"]),
                "state_ts": n_row["state_ts"],
                "ack_ts": n_row["ack_ts"],
                "needs_review": bool(n_row["needs_review"]),
                "delegated": bool(n_row["delegated"]),
                "last_event_id": n_row["last_event_id"],
                "created_at": n_row["created_at"],
                "updated_at": n_row["updated_at"],
                "status_digest": card_row["status_digest"] if card_row else "",
                "options": [
                    {
                        "key": r["opt_key"],
                        "summary": r["summary"],
                        "state": r["state"],
                        "reason_rejected": r["reason_rejected"],
                        "note": r["note"],
                        "last_reason": r["last_reason"],
                        "reopen_reason": r["reopen_reason"],
                        "last_event_id": r["last_event_id"],
                    }
                    for r in opt_rows
                ],
                "under": json.loads(under_raw) if under_raw else None,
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
                        "basis": r["basis"],
                        "certainty": r["certainty"],
                        "told_by": r["told_by"],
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
                        "method": r["method"],
                        "query": r["query"],
                    }
                    for r in search_rows
                ],
                "edges": {
                    "outgoing": [_edge_dict_row(r) for r in edge_rows if r["src"] == node_id],
                    "incoming": [_edge_dict_row(r) for r in edge_rows if r["dst"] == node_id],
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
    _, under_info = _build_card_options_and_under(state, node_id)

    def _edge_dict_obj(e: Any) -> dict[str, object]:
        d: dict[str, object] = {
            "src": e.src,
            "type": e.type,
            "dst": e.dst,
            "state": e.state,
            "rationale": e.rationale,
            "reopen_reason": e.reopen_reason,
            "note": e.note,
        }
        if e.type == "under":
            d["option"] = e.option
        return d

    outgoing = [
        _edge_dict_obj(e)
        for (_, _, _, _), e in sorted(state.edges.items())
        if e.src == node_id
    ]
    incoming = [
        _edge_dict_obj(e)
        for (_, _, _, _), e in sorted(state.edges.items())
        if e.dst == node_id
    ]

    return {
        "id": node.id,
        "kind": node.kind,
        "statement": node.statement,
        "scope": node.scope,
        "scope_universal": node.scope_universal,
        "review_after": node.review_after,
        "review_due": _is_review_due(node.review_after, now_iso),
        "falsifier": node.falsifier,
        "why_it_matters": node.why_it_matters,
        "question_status": node.question_status,
        "answer_node": node.answer_node,
        "question_note": node.question_note,
        "tags": node.tags,
        "note": node.note,
        "selection": node.selection,
        "revisit_if": node.revisit_if,
        "deprecated": node.deprecated,
        "deprecated_reason": node.deprecated_reason,
        "confidence": node.confidence,
        "validity": node.validity,
        "conflict": node.conflict,
        "conflicts_with": node.conflicts_with,
        "has_accepted_defeater": node.has_accepted_defeater,
        "hearsay_only": node.hearsay_only,
        "blocked_by_open_question": list(node.blocked_by_open_question),
        "state_ts": node.state_ts,
        "ack_ts": node.ack_ts,
        "needs_review": node.needs_review,
        "delegated": node.delegated,
        "last_event_id": node.last_event_id,
        "created_at": node.created_at,
        "updated_at": node.updated_at,
        "status_digest": node.status_digest,
        "options": [
            {
                "key": o.key,
                "summary": o.summary,
                "state": o.state,
                "reason_rejected": o.reason_rejected,
                "note": o.note,
                "last_reason": o.last_reason,
                "reopen_reason": o.reopen_reason,
                "last_event_id": o.last_event_id,
            }
            for _, o in sorted(state.options.get(node_id, {}).items())
        ],
        "under": under_info,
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
                "method": s.method,
                "query": s.query,
            }
            for s in searches
        ],
        "edges": {"outgoing": outgoing, "incoming": incoming},
    }


def _load_graph_skeleton_from_sqlite_ro(
    db_path: Path,
) -> tuple[GraphState, dict[str, dict[str, int]]]:
    """Load nodes, options, edges, and evidence counts strictly read-only from projection.sqlite."""
    conn = open_readonly_db(db_path)
    try:
        state = GraphState()
        ev_counts_map: dict[str, dict[str, int]] = {}
        for row in conn.execute("SELECT * FROM nodes"):
            n = _row_to_node(row)
            state.nodes[n.id] = n
            if n.kind == "decision":
                state.options.setdefault(n.id, {})
        for row in conn.execute("SELECT * FROM options"):
            opt = _row_to_option(row)
            state.options.setdefault(opt.node_id, {})[opt.key] = opt
        for row in conn.execute("SELECT * FROM edges"):
            e = _row_to_edge(row)
            state.edges[e.key] = e
            if e.state == "confirmed":
                if e.type == "depends":
                    state.confirmed_depends_adj.setdefault(e.src, set()).add(e.dst)
                    state.confirmed_depends_rev.setdefault(e.dst, set()).add(e.src)
                elif e.type == "under":
                    state.confirmed_under_by_src[e.src] = (e.dst, e.option)
                    state.confirmed_under_by_dst.setdefault(e.dst, set()).add(e.src)
                    state.confirmed_under_children.setdefault((e.dst, e.option), set()).add(e.src)
        for row in conn.execute("SELECT node_id, evidence_counts_json FROM cards"):
            ev_counts_map[row["node_id"]] = json.loads(row["evidence_counts_json"])
        return state, ev_counts_map
    finally:
        conn.close()


def analyze_impact(
    project_root: Path,
    node_id: str | None = None,
    *,
    simulate: str | None = None,
    simulate_option: tuple[str, str] | None = None,
) -> dict[str, Any]:
    """Analyze downstream impact (will_be_out, restored, will_need_review, possible) purely read-only."""
    if simulate is not None and simulate_option is not None:
        raise ValueError("Cannot specify both simulate and simulate_option")
    if simulate is not None and simulate not in ("refute", "deprecate"):
        raise ValueError(f"Unsupported simulate mode: {simulate!r}")

    data_dir = get_data_dir(project_root)
    fresh = is_projection_fresh(project_root)

    if simulate_option is not None:
        dec_id, opt_key = simulate_option
        if fresh:
            state, ev_counts_map = _load_graph_skeleton_from_sqlite_ro(get_db_path(data_dir))
            return _impact_simulate_option(state, dec_id, opt_key, ev_counts_map=ev_counts_map)
        state, _ = load_graph_state_from_log(data_dir)
        return _impact_simulate_option(state, dec_id, opt_key, ev_counts_map=None)

    if node_id is None:
        raise ValueError("node_id is required when simulate_option is not provided")

    if fresh:
        return _impact_from_sqlite_ro(get_db_path(data_dir), node_id, simulate=simulate)

    state, _ = load_graph_state_from_log(data_dir)
    return _impact_from_state(state, node_id, simulate=simulate)


def _node_entry_from_state(
    state: GraphState,
    nid: str,
    ev_counts_map: dict[str, dict[str, int]] | None,
) -> dict[str, Any]:
    n = state.nodes[nid]
    if ev_counts_map is not None and nid in ev_counts_map:
        counts = ev_counts_map[nid]
    else:
        ev_list = [state.evidence[eid] for eid in state.node_evidence.get(nid, [])]
        counts = _compute_evidence_counts(ev_list)
    return {
        "id": n.id,
        "kind": n.kind,
        "statement": n.statement,
        "current_confidence": n.confidence,
        "current_validity": n.validity,
        "evidence_count": counts.get("active_total", 0),
        "evidence_counts": counts,
    }


def _collect_possible_from_state(
    state: GraphState,
    base_set: set[str],
) -> tuple[set[str], dict[str, list[dict[str, str]]]]:
    rev_all_deps: dict[str, list[str]] = {}
    for edge in state.edges.values():
        if edge.type in ("depends", "under") and edge.state in ("confirmed", "proposed", "investigating"):
            rev_all_deps.setdefault(edge.dst, []).append(edge.src)

    possible_seed_edges: dict[str, list[dict[str, str]]] = {}
    for edge in state.edges.values():
        if edge.state not in ("proposed", "investigating"):
            continue
        edge_desc: dict[str, str] = {
            "src": edge.src,
            "type": edge.type,
            "dst": edge.dst,
            "state": edge.state,
        }
        if edge.type == "under":
            edge_desc["option"] = edge.option
        if edge.type in ("depends", "under") and edge.dst in base_set and edge.src not in base_set:
            possible_seed_edges.setdefault(edge.src, []).append(edge_desc)
        elif edge.type == "supports" and edge.src in base_set and edge.dst not in base_set:
            possible_seed_edges.setdefault(edge.dst, []).append(edge_desc)
        elif edge.type == "contradicts":
            if edge.src in base_set and edge.dst not in base_set:
                possible_seed_edges.setdefault(edge.dst, []).append(edge_desc)
            if edge.dst in base_set and edge.src not in base_set:
                possible_seed_edges.setdefault(edge.src, []).append(edge_desc)

    possible_set: set[str] = set(possible_seed_edges.keys())
    pq: deque[str] = deque(possible_set)
    while pq:
        cur = pq.popleft()
        for dep_src in rev_all_deps.get(cur, []):
            if dep_src not in base_set and dep_src not in possible_set:
                possible_set.add(dep_src)
                pq.append(dep_src)
    return possible_set, possible_seed_edges


def _impact_simulate_option(
    state: GraphState,
    dec_id: str,
    opt_key: str,
    *,
    ev_counts_map: dict[str, dict[str, int]] | None,
) -> dict[str, Any]:
    target = state.nodes.get(dec_id)
    if target is None:
        raise BusinessError("NODE_NOT_FOUND", "err.node_not_found", node_id=dec_id)
    if target.kind != "decision":
        raise BusinessError(
            "SIMULATE_OPTION_INVALID",
            "err.simulate_option_invalid",
            node_id=dec_id,
            detail=f"node kind is '{target.kind}', expected 'decision'",
        )
    opts = state.options.get(dec_id, {})
    opt = opts.get(opt_key)
    if opt is None:
        raise BusinessError("OPTION_NOT_FOUND", "err.option_not_found", node_id=dec_id, key=opt_key)

    before_validity = {nid: n.validity for nid, n in state.nodes.items()}
    before_needs_review = {nid: n.needs_review for nid, n in state.nodes.items()}

    old_state = opt.state
    new_state = "rejected" if old_state == "chosen" else "chosen"
    opt.state = new_state

    sim_ts = "9999-12-31T23:59:59.999Z"
    target.state_ts = sim_ts
    children = sorted(state.confirmed_under_children.get((dec_id, opt_key), ()))
    if children:
        _propagate_validity_and_state_ts(state, children, sim_ts)

    for node in state.nodes.values():
        node.needs_review = compute_node_needs_review(state, node)

    will_out_ids = sorted(
        nid for nid, n in state.nodes.items() if before_validity[nid] == "in" and n.validity == "out"
    )
    restored_ids = sorted(
        nid for nid, n in state.nodes.items() if before_validity[nid] == "out" and n.validity == "in"
    )
    review_ids = sorted(
        nid for nid, n in state.nodes.items() if not before_needs_review[nid] and n.needs_review
    )

    base_set = {dec_id} | set(will_out_ids) | set(restored_ids)
    possible_set, possible_seed_edges = _collect_possible_from_state(state, base_set)

    will_be_out = []
    for nid in will_out_ids:
        entry = _node_entry_from_state(state, nid, ev_counts_map)
        entry["current_validity"] = before_validity[nid]
        entry["simulated_validity"] = "out"
        will_be_out.append(entry)

    restored = []
    for nid in restored_ids:
        entry = _node_entry_from_state(state, nid, ev_counts_map)
        entry["current_validity"] = before_validity[nid]
        entry["simulated_validity"] = "in"
        restored.append(entry)

    will_need_review = []
    for nid in review_ids:
        entry = _node_entry_from_state(state, nid, ev_counts_map)
        entry["current_validity"] = before_validity[nid]
        entry["simulated_validity"] = state.nodes[nid].validity
        will_need_review.append(entry)

    possible = []
    for nid in sorted(possible_set):
        entry = _node_entry_from_state(state, nid, ev_counts_map)
        entry["current_validity"] = before_validity[nid]
        entry["via_edges"] = possible_seed_edges.get(nid, [])
        possible.append(entry)

    return {
        "id": dec_id,
        "kind": target.kind,
        "simulate": f"option:{opt_key}",
        "simulate_option": {
            "decision_id": dec_id,
            "key": opt_key,
            "from_state": old_state,
            "to_state": new_state,
        },
        "read_only": True,
        "current_confidence": target.confidence,
        "current_validity": before_validity[dec_id],
        "simulated_confidence": target.confidence,
        "simulated_validity": target.validity,
        "will_be_out": will_be_out,
        "restored": restored,
        "will_need_review": will_need_review,
        "possible": possible,
    }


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

        # Cycle-safe UNION recursive CTE for will_be_out across confirmed depends & under
        will_rows = conn.execute(
            """WITH RECURSIVE impacted(id) AS (
                   SELECT src
                   FROM edges
                   WHERE dst = ? AND type IN ('depends', 'under') AND state = 'confirmed'
                   UNION
                   SELECT e.src
                   FROM edges e
                   JOIN impacted ON e.dst = impacted.id
                   WHERE e.type IN ('depends', 'under') AND e.state = 'confirmed'
               )
               SELECT id FROM impacted ORDER BY id""",
            (node_id,),
        ).fetchall()
        will_ids = [r["id"] for r in will_rows if r["id"] != node_id]
        will_set = set(will_ids)
        base_set = {node_id} | will_set

        # Nodes directly downstream of base_set (via confirmed depends/under) that would need review
        base_tuple = tuple(sorted(base_set))
        placeholders = ",".join("?" for _ in base_set)
        rev_rows = conn.execute(
            f"""SELECT DISTINCT n.id
                FROM edges e
                JOIN nodes n ON n.id = e.src
                WHERE e.dst IN ({placeholders})
                  AND e.type IN ('depends', 'under')
                  AND e.state = 'confirmed'
                  AND n.deprecated = 0
                  AND n.needs_review = 0
                  AND n.id != ?""",
            base_tuple + (node_id,),
        ).fetchall()
        review_set = {r["id"] for r in rev_rows}

        # Possible via proposed/investigating edges touching base_set, then downstream depends/under
        possible_seed_edges: dict[str, list[dict[str, str]]] = {}
        uncertain_rows = conn.execute(
            f"""SELECT src, type, dst, option_key, state FROM edges
                WHERE state IN ('proposed', 'investigating')
                  AND (dst IN ({placeholders}) OR src IN ({placeholders}))""",
            base_tuple + base_tuple,
        ).fetchall()

        for r in uncertain_rows:
            s, et, d, ok, st = r["src"], r["type"], r["dst"], r["option_key"], r["state"]
            edge_desc: dict[str, str] = {"src": s, "type": et, "dst": d, "state": st}
            if et == "under":
                edge_desc["option"] = ok
            if et in ("depends", "under") and d in base_set and s not in base_set:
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
                        WHERE e.type IN ('depends', 'under') AND e.state IN ('confirmed', 'proposed', 'investigating')
                    )
                    SELECT id FROM p_imp""",
                p_tuple,
            ).fetchall()
            for r in p_down_rows:
                pid = r["id"]
                if pid not in base_set:
                    possible_set.add(pid)

        all_needed = sorted(will_set | review_set | possible_set)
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

        will_need_review = []
        for nid in sorted(review_set):
            item = dict(details_map[nid])
            item["simulated_validity"] = "out" if nid in will_set else item["current_validity"]
            will_need_review.append(item)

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
            "restored": [],
            "will_need_review": will_need_review,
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
    for edge in state.edges.values():
        if edge.type in ("depends", "under") and edge.state == "confirmed":
            rev_confirmed.setdefault(edge.dst, []).append(edge.src)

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
    review_set: set[str] = set()
    for base_nid in base_set:
        for child_id in rev_confirmed.get(base_nid, []):
            if child_id != node_id:
                ch = state.nodes.get(child_id)
                if ch is not None and not ch.deprecated and not ch.needs_review:
                    review_set.add(child_id)

    possible_set, possible_seed_edges = _collect_possible_from_state(state, base_set)

    will_be_out = []
    for nid in sorted(will_set):
        entry = _node_entry_from_state(state, nid, None)
        entry["simulated_validity"] = "out"
        will_be_out.append(entry)

    will_need_review = []
    for nid in sorted(review_set):
        entry = _node_entry_from_state(state, nid, None)
        entry["simulated_validity"] = "out" if nid in will_set else entry["current_validity"]
        will_need_review.append(entry)

    possible = []
    for nid in sorted(possible_set):
        entry = _node_entry_from_state(state, nid, None)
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
        "restored": [],
        "will_need_review": will_need_review,
        "possible": possible,
    }


def _badges_for_node(node: Any, now_iso: str | None) -> list[str]:
    badges: list[str] = []
    if node.needs_review:
        badges.append("needs_review")
    if node.conflict:
        badges.append("conflict")
    if _is_review_due(node.review_after, now_iso):
        badges.append("review_due")
    if not node.deprecated and node.confidence != "refuted" and node.validity == "out":
        badges.append("out-unresolved")
    if getattr(node, "hearsay_only", False):
        badges.append("hearsay_only")
    blocked = getattr(node, "blocked_by_open_question", ())
    if blocked:
        badges.append(f"blocked_by_open_question({','.join(blocked)})")
    return badges


def _load_readonly_graph_state(project_root: Path) -> GraphState:
    """Load GraphState read-only from fresh SQLite projection or fallback log replay."""
    data_dir = get_data_dir(project_root)
    if is_projection_fresh(project_root):
        state, _ = _load_graph_skeleton_from_sqlite_ro(get_db_path(data_dir))
        return state
    state, _ = load_graph_state_from_log(data_dir)
    return state


def _statement_preview(statement: str, limit: int = 60) -> str:
    return statement[:limit] + ("..." if len(statement) > limit else "")


def _collect_all_out_causes(state: GraphState, start_id: str) -> list[dict[str, str]]:
    """Collect deterministic upstream invalidation causes and chains for an out node."""
    start_node = state.nodes.get(start_id)
    if start_node is None or start_node.validity != "out":
        return []
    if start_node.deprecated:
        return [{"node_id": start_id, "reason": "deprecated", "chain": f"{start_id}(deprecated)"}]
    if start_node.confidence == "refuted":
        return [{"node_id": start_id, "reason": "refuted", "chain": f"{start_id}(refuted)"}]

    causes: list[dict[str, str]] = []
    seen_causes: set[tuple[str, str, str]] = set()
    parent_map: dict[str, tuple[str | None, str]] = {start_id: (None, start_id)}
    queue: deque[str] = deque([start_id])

    def _trace(leaf_id: str, leaf_label: str | None = None) -> str:
        parts: list[str] = [leaf_label] if leaf_label is not None else []
        cur: str | None = leaf_id if leaf_label is None else parent_map[leaf_id][0]
        while cur is not None:
            parts.append(parent_map[cur][1])
            cur = parent_map[cur][0]
        parts.reverse()
        return " ← ".join(parts)

    while queue:
        cur_id = queue.popleft()
        cur_node = state.nodes.get(cur_id)
        if cur_node is None:
            continue
        if cur_id != start_id:
            if cur_node.deprecated:
                ch = _trace(cur_id, f"{cur_id}(deprecated)")
                key = (cur_id, "deprecated", ch)
                if key not in seen_causes:
                    seen_causes.add(key)
                    causes.append({"node_id": cur_id, "reason": "deprecated", "chain": ch})
                continue
            if cur_node.confidence == "refuted":
                ch = _trace(cur_id, f"{cur_id}(refuted)")
                key = (cur_id, "refuted", ch)
                if key not in seen_causes:
                    seen_causes.add(key)
                    causes.append({"node_id": cur_id, "reason": "refuted", "chain": ch})
                continue

        under_ref = state.confirmed_under_by_src.get(cur_id)
        if under_ref is not None:
            p_id, opt_key = under_ref
            p_node = state.nodes.get(p_id)
            opt = state.options.get(p_id, {}).get(opt_key)
            if p_node is None:
                ch = f"{_trace(cur_id)} ← missing:{p_id}"
                key = (p_id, "missing", ch)
                if key not in seen_causes:
                    seen_causes.add(key)
                    causes.append({"node_id": p_id, "reason": "missing", "chain": ch})
            elif opt is None or opt.state != "chosen":
                opt_st = opt.state if opt is not None else "missing"
                parts = [f"{p_id}[{opt_key}:{opt_st}]", parent_map[cur_id][1]]
                anc = parent_map[cur_id][0]
                while anc is not None:
                    parts.append(parent_map[anc][1])
                    anc = parent_map[anc][0]
                parts.reverse()
                ch = " ← ".join(parts)
                reason = f"{p_id}[{opt_key}:{opt_st}]"
                key = (p_id, reason, ch)
                if key not in seen_causes:
                    seen_causes.add(key)
                    causes.append(
                        {
                            "node_id": p_id,
                            "option": opt_key,
                            "option_state": opt_st,
                            "reason": reason,
                            "chain": ch,
                        }
                    )
            elif p_node.validity == "out" and p_id not in parent_map:
                parent_map[p_id] = (cur_id, f"{p_id}[{opt_key}]")
                queue.append(p_id)

        for nxt in sorted(state.confirmed_depends_adj.get(cur_id, ())):
            nxt_node = state.nodes.get(nxt)
            if nxt_node is not None and nxt_node.validity == "out" and nxt not in parent_map:
                parent_map[nxt] = (cur_id, nxt)
                queue.append(nxt)

    return causes


def _format_why_conclusion(
    node_id: str,
    validity: str,
    has_premises: bool,
    out_causes: list[dict[str, str]],
    lang: str,
) -> str:
    if validity != "out":
        if lang == "zh":
            return (
                f"{node_id} 现为 in（所有已确认前提均有效）"
                if has_premises
                else f"{node_id} 现为 in（无已确认上游前提）"
            )
        return (
            f"{node_id} is currently in (all confirmed premises are valid)"
            if has_premises
            else f"{node_id} is currently in (no confirmed upstream premises)"
        )

    if not out_causes:
        return f"{node_id} 现为 out" if lang == "zh" else f"{node_id} is currently out"

    primary = out_causes[0]
    reason = primary["reason"]
    target_id = primary["node_id"]
    chain = primary["chain"]
    is_direct_or_self = target_id == node_id or chain.count("←") <= 1

    if reason in ("refuted", "deprecated"):
        if lang == "zh":
            base = f"{node_id} 现为 out，因为 {target_id} {reason}"
            if not is_direct_or_self:
                base += f"（经 {chain}）"
        else:
            base = f"{node_id} is currently out because {target_id} is {reason}"
            if not is_direct_or_self:
                base += f" (via {chain})"
    else:
        if lang == "zh":
            base = f"{node_id} 现为 out，因为 {reason}"
            if chain.count("←") > 1:
                base += f"（经 {chain}）"
        else:
            opt_state = primary.get("option_state", reason)
            opt_name = primary.get("option", "")
            base = (
                f"{node_id} is currently out because {target_id}[{opt_name}] is {opt_state}"
                if opt_name
                else f"{node_id} is currently out because {reason}"
            )
            if chain.count("←") > 1:
                base += f" (via {chain})"

    extra = len(out_causes) - 1
    if extra > 0:
        base += f"；另有 {extra} 条失效原因" if lang == "zh" else f"; +{extra} more cause(s)"
    return base


def _upstream_edges_for_node(state: GraphState, nid: str) -> list[dict[str, str]]:
    edges: list[dict[str, str]] = []
    under_ref = state.confirmed_under_by_src.get(nid)
    if under_ref is not None and under_ref[0] in state.nodes:
        p_id, opt_key = under_ref
        opt = state.options.get(p_id, {}).get(opt_key)
        edges.append(
            {
                "type": "under",
                "target": p_id,
                "option": opt_key,
                "option_state": opt.state if opt is not None else "missing",
            }
        )
    for dst in sorted(state.confirmed_depends_adj.get(nid, ())):
        if dst in state.nodes:
            edges.append({"type": "depends", "target": dst})
    return edges


def _downstream_edges_for_node(state: GraphState, nid: str) -> list[dict[str, str]]:
    edges: list[dict[str, str]] = []
    under_pairs: list[tuple[str, str, str]] = []
    for cid in state.confirmed_under_by_dst.get(nid, ()):
        if cid in state.nodes and cid in state.confirmed_under_by_src:
            _p_id, opt_key = state.confirmed_under_by_src[cid]
            opt = state.options.get(nid, {}).get(opt_key)
            under_pairs.append((opt_key, cid, opt.state if opt is not None else "missing"))
    for opt_key, cid, opt_st in sorted(under_pairs):
        edges.append(
            {
                "type": "under",
                "target": cid,
                "option": opt_key,
                "option_state": opt_st,
            }
        )
    for src in sorted(state.confirmed_depends_rev.get(nid, ())):
        if src in state.nodes:
            edges.append({"type": "depends", "target": src})
    return edges


def why_node(
    project_root: Path,
    node_id: str,
    *,
    now_iso: str | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """Trace upward confirmed depends/under justification tree and explain out causes (read-only)."""
    state = _load_readonly_graph_state(project_root)
    target = state.nodes.get(node_id)
    if target is None:
        raise BusinessError("NODE_NOT_FOUND", "err.node_not_found", node_id=node_id)

    effective_now = now_iso if now_iso is not None else format_utc_iso_ms(utc_now_ms())
    badges_map: dict[str, list[str]] = {
        nid: _badges_for_node(node, effective_now) for nid, node in state.nodes.items()
    }

    shown_nodes: set[str] = set()
    expanded_nodes: set[str] = set()
    max_depth = 0

    def _out_marker(nid: str, via_edge: dict[str, str] | None) -> str | None:
        n = state.nodes[nid]
        if via_edge and via_edge["type"] == "under" and via_edge.get("option_state") != "chosen":
            return f"OUT (option {via_edge.get('option')}:{via_edge.get('option_state')})"
        if n.validity != "out":
            return None
        if n.deprecated:
            return "OUT (deprecated)"
        if n.confidence == "refuted":
            return "OUT (refuted)"
        return "OUT"

    def _build(
        nid: str,
        cur_depth: int,
        via_edge: dict[str, str] | None,
        path_seen: set[str],
        is_cycle: bool = False,
    ) -> dict[str, Any]:
        nonlocal max_depth
        if cur_depth > max_depth:
            max_depth = cur_depth
        shown_nodes.add(nid)
        node = state.nodes[nid]
        already_expanded = nid in expanded_nodes
        see_above = is_cycle or already_expanded

        premises: list[dict[str, Any]] = []
        if not see_above:
            expanded_nodes.add(nid)
            for edge_info in _upstream_edges_for_node(state, nid):
                nxt = edge_info["target"]
                via: dict[str, str] = {"type": edge_info["type"]}
                if edge_info["type"] == "under":
                    via["option"] = edge_info["option"]
                    via["option_state"] = edge_info["option_state"]
                premises.append(
                    _build(
                        nxt,
                        cur_depth + 1,
                        via,
                        path_seen | {nxt},
                        is_cycle=(nxt in path_seen),
                    )
                )

        return {
            "id": node.id,
            "kind": node.kind,
            "confidence": node.confidence,
            "validity": node.validity,
            "deprecated": node.deprecated,
            "delegated": node.delegated,
            "question_status": node.question_status,
            "answer_node": node.answer_node,
            "hearsay_only": node.hearsay_only,
            "blocked_by_open_question": list(node.blocked_by_open_question),
            "badges": list(badges_map[nid]),
            "is_out": node.validity == "out",
            "out_marker": _out_marker(nid, via_edge),
            "statement": node.statement,
            "statement_preview": _statement_preview(node.statement),
            "via": via_edge,
            "see_above": see_above,
            "cycle": is_cycle,
            "premises": premises,
        }

    root_entry = _build(node_id, 0, None, {node_id})
    out_causes = _collect_all_out_causes(state, node_id)
    has_premises = len(root_entry["premises"]) > 0
    conclusion = _format_why_conclusion(node_id, target.validity, has_premises, out_causes, lang)

    return {
        "now": effective_now,
        "read_only": True,
        "id": target.id,
        "kind": target.kind,
        "confidence": target.confidence,
        "validity": target.validity,
        "deprecated": target.deprecated,
        "delegated": target.delegated,
        "question_status": target.question_status,
        "answer_node": target.answer_node,
        "hearsay_only": target.hearsay_only,
        "blocked_by_open_question": list(target.blocked_by_open_question),
        "badges": list(badges_map[target.id]),
        "node_count": len(shown_nodes),
        "max_depth": max_depth,
        "root": root_entry,
        "out_causes": out_causes,
        "conclusion": conclusion,
    }


def get_tree_directed(
    project_root: Path,
    root_id: str,
    *,
    direction: str,
    depth: int | None = None,
    now_iso: str | None = None,
) -> dict[str, Any]:
    """Build directed dependency tree rooted at root_id (up or down), collapsing repeated nodes."""
    if direction not in ("up", "down"):
        raise ValueError(f"Unsupported tree direction: {direction!r}")

    state = _load_readonly_graph_state(project_root)
    target = state.nodes.get(root_id)
    if target is None:
        raise BusinessError("NODE_NOT_FOUND", "err.node_not_found", node_id=root_id)

    effective_now = now_iso if now_iso is not None else format_utc_iso_ms(utc_now_ms())
    badges_map: dict[str, list[str]] = {
        nid: _badges_for_node(node, effective_now) for nid, node in state.nodes.items()
    }

    shown_nodes: set[str] = set()
    expanded_nodes: set[str] = set()

    def _build(
        nid: str,
        cur_depth: int,
        via_edge: dict[str, str] | None,
        path_seen: set[str],
        is_cycle: bool = False,
    ) -> dict[str, Any]:
        shown_nodes.add(nid)
        node = state.nodes[nid]
        already_expanded = nid in expanded_nodes
        see_above = is_cycle or already_expanded

        children: list[dict[str, Any]] = []
        if not see_above:
            expanded_nodes.add(nid)
            if depth is None or cur_depth < depth:
                neighbors = (
                    _upstream_edges_for_node(state, nid)
                    if direction == "up"
                    else _downstream_edges_for_node(state, nid)
                )
                for edge_info in neighbors:
                    nxt = edge_info["target"]
                    via: dict[str, str] = {"type": edge_info["type"]}
                    if edge_info["type"] == "under":
                        via["option"] = edge_info["option"]
                        via["option_state"] = edge_info["option_state"]
                    children.append(
                        _build(
                            nxt,
                            cur_depth + 1,
                            via,
                            path_seen | {nxt},
                            is_cycle=(nxt in path_seen),
                        )
                    )

        return {
            "id": node.id,
            "kind": node.kind,
            "statement": node.statement,
            "statement_preview": _statement_preview(node.statement),
            "confidence": node.confidence,
            "validity": node.validity,
            "deprecated": node.deprecated,
            "delegated": node.delegated,
            "question_status": node.question_status,
            "answer_node": node.answer_node,
            "hearsay_only": node.hearsay_only,
            "blocked_by_open_question": list(node.blocked_by_open_question),
            "badges": list(badges_map[nid]),
            "edge": via_edge,
            "see_above": see_above,
            "cycle": is_cycle,
            "children": children,
        }

    root_entry = _build(root_id, 0, None, {root_id})
    return {
        "view": "directed",
        "read_only": True,
        "now": effective_now,
        "root_id": root_id,
        "direction": direction,
        "node_count": len(shown_nodes),
        "root_count": 1,
        "root": root_entry,
    }


def get_tree_layers(
    project_root: Path,
    *,
    only_issues: bool = False,
    kind: str | None = None,
    delegated_only: bool = False,
    now_iso: str | None = None,
) -> dict[str, Any]:
    """Build layered overview grouped by goal -> decision -> question -> conjecture -> fact (read-only)."""
    state = _load_readonly_graph_state(project_root)
    effective_now = now_iso if now_iso is not None else format_utc_iso_ms(utc_now_ms())
    badges_map: dict[str, list[str]] = {
        nid: _badges_for_node(node, effective_now) for nid, node in state.nodes.items()
    }

    layer_order = ("goal", "decision", "question", "conjecture", "fact")
    layers: list[dict[str, Any]] = []
    total_nodes = 0

    for layer_kind in layer_order:
        nodes_list: list[dict[str, Any]] = []
        if kind is None or kind == layer_kind:
            for nid in sorted(state.nodes):
                node = state.nodes[nid]
                if node.kind != layer_kind:
                    continue
                if delegated_only and not node.delegated:
                    continue
                badges = badges_map[nid]
                if only_issues and not badges:
                    continue
                deps = sorted(
                    dst for dst in state.confirmed_depends_adj.get(nid, ()) if dst in state.nodes
                )
                _, under_info = _build_card_options_and_under(state, nid)
                dep_ids = set(deps)
                if under_info is not None:
                    dep_ids.add(str(under_info["decision_id"]))
                nodes_list.append(
                    {
                        "id": node.id,
                        "kind": node.kind,
                        "confidence": node.confidence,
                        "validity": node.validity,
                        "deprecated": node.deprecated,
                        "delegated": node.delegated,
                        "question_status": node.question_status,
                        "answer_node": node.answer_node,
                        "hearsay_only": node.hearsay_only,
                        "blocked_by_open_question": list(node.blocked_by_open_question),
                        "badges": list(badges),
                        "statement": node.statement,
                        "statement_preview": _statement_preview(node.statement),
                        "depends": deps,
                        "under": under_info,
                        "dependencies": sorted(dep_ids),
                    }
                )
        total_nodes += len(nodes_list)
        layers.append(
            {
                "kind": layer_kind,
                "count": len(nodes_list),
                "nodes": nodes_list,
            }
        )

    return {
        "view": "layers",
        "read_only": True,
        "now": effective_now,
        "node_count": total_nodes,
        "root_count": total_nodes,
        "layer_order": list(layer_order),
        "layers": layers,
    }


def get_tree(
    project_root: Path,
    *,
    depth: int | None = None,
    only_issues: bool = False,
    kind: str | None = None,
    delegated_only: bool = False,
    now_iso: str | None = None,
) -> dict[str, Any]:
    """Build decision/belief forest view purely read-only."""
    state = _load_readonly_graph_state(project_root)

    effective_now = now_iso if now_iso is not None else format_utc_iso_ms(utc_now_ms())
    badges_map: dict[str, list[str]] = {
        nid: _badges_for_node(node, effective_now) for nid, node in state.nodes.items()
    }

    # Build full forest adjacency (decision -> option -> children)
    roots_all = sorted(
        nid
        for nid in state.nodes
        if nid not in state.confirmed_under_by_src
        or state.confirmed_under_by_src[nid][0] not in state.nodes
    )

    def _children_under_decision(dec_id: str) -> list[str]:
        return sorted(state.confirmed_under_by_dst.get(dec_id, ()))

    # Determine keep_set for --only-issues (nodes with badges and their ancestor chains)
    if only_issues:
        keep_issues: set[str] = set()
        visited_up: set[str] = set()
        for nid, b in badges_map.items():
            if not b:
                continue
            cur: str | None = nid
            while cur is not None and cur in state.nodes and cur not in visited_up:
                keep_issues.add(cur)
                visited_up.add(cur)
                under_ref = state.confirmed_under_by_src.get(cur)
                cur = under_ref[0] if under_ref is not None else None
    else:
        keep_issues = set(state.nodes.keys())

    def _matches_filter(nid: str) -> bool:
        if nid not in keep_issues:
            return False
        node = state.nodes[nid]
        if kind is not None and node.kind != kind:
            return False
        if delegated_only and not node.delegated:
            return False
        return True

    # If --kind or --delegated is given, collect matching nodes (preserving relative hierarchy via promotion)
    def _collect_promoted_roots() -> list[str]:
        if kind is None and not delegated_only:
            return [nid for nid in roots_all if nid in keep_issues]
        promoted: list[str] = []
        for nid in sorted(state.nodes):
            if not _matches_filter(nid):
                continue
            cur_ref = state.confirmed_under_by_src.get(nid)
            has_kept_anc = False
            seen_anc: set[str] = {nid}
            while cur_ref is not None:
                p_id = cur_ref[0]
                if p_id in seen_anc or p_id not in state.nodes:
                    break
                seen_anc.add(p_id)
                if _matches_filter(p_id):
                    has_kept_anc = True
                    break
                cur_ref = state.confirmed_under_by_src.get(p_id)
            if not has_kept_anc:
                promoted.append(nid)
        return promoted

    def _find_kept_descendants_under(dec_id: str, opt_key: str) -> list[str]:
        direct = sorted(state.confirmed_under_children.get((dec_id, opt_key), ()))
        if kind is None and not delegated_only:
            return [cid for cid in direct if cid in keep_issues]
        out: list[str] = []
        q: deque[str] = deque(direct)
        seen: set[str] = set()
        while q:
            cid = q.popleft()
            if cid in seen or cid not in state.nodes:
                continue
            seen.add(cid)
            if _matches_filter(cid):
                out.append(cid)
            else:
                for gcid in _children_under_decision(cid):
                    q.append(gcid)
        return sorted(out)

    shown_nodes: set[str] = set()

    def _build_node_entry(nid: str, cur_depth: int, path_seen: set[str]) -> dict[str, Any]:
        shown_nodes.add(nid)
        node = state.nodes[nid]
        deps = [
            {"id": dst, "validity": state.nodes[dst].validity}
            for dst in sorted(state.confirmed_depends_adj.get(nid, ()))
            if dst in state.nodes
        ]
        _, under_info = _build_card_options_and_under(state, nid)
        preview = node.statement[:60] + ("..." if len(node.statement) > 60 else "")

        options_tree: list[dict[str, Any]] = []
        if node.kind == "decision":
            opts_map = state.options.get(nid, {})
            for opt_key, opt in sorted(opts_map.items()):
                child_entries: list[dict[str, Any]] = []
                if depth is None or cur_depth < depth:
                    for cid in _find_kept_descendants_under(nid, opt_key):
                        if cid not in path_seen:
                            child_entries.append(
                                _build_node_entry(cid, cur_depth + 1, path_seen | {cid})
                            )
                options_tree.append(
                    {
                        "key": opt.key,
                        "summary": opt.summary,
                        "state": opt.state,
                        "reason_rejected": opt.reason_rejected,
                        "children": child_entries,
                    }
                )

        return {
            "id": node.id,
            "kind": node.kind,
            "statement": node.statement,
            "statement_preview": preview,
            "confidence": node.confidence,
            "validity": node.validity,
            "deprecated": node.deprecated,
            "delegated": node.delegated,
            "question_status": node.question_status,
            "answer_node": node.answer_node,
            "hearsay_only": node.hearsay_only,
            "blocked_by_open_question": list(node.blocked_by_open_question),
            "badges": badges_map[nid],
            "depends": deps,
            "under": under_info,
            "options": options_tree,
        }

    root_ids = _collect_promoted_roots()
    forest: list[dict[str, Any]] = []
    if depth is None or depth >= 0:
        for rid in root_ids:
            forest.append(_build_node_entry(rid, 0, {rid}))

    return {
        "now": effective_now,
        "node_count": len(shown_nodes),
        "root_count": len(forest),
        "roots": forest,
    }


def list_questions(project_root: Path, *, open_only: bool = False) -> dict[str, Any]:
    """List question nodes, their derived status, and blocked decision IDs (read-only)."""
    state = _load_readonly_graph_state(project_root)
    questions: list[dict[str, Any]] = []
    for nid in sorted(state.nodes):
        node = state.nodes[nid]
        if node.kind != "question":
            continue
        if open_only and node.question_status != "open":
            continue
        dep_decisions = sorted(
            src
            for src in state.confirmed_depends_rev.get(nid, ())
            if (sn := state.nodes.get(src)) is not None and sn.kind == "decision"
        )
        dep_nodes = sorted(
            src for src in state.confirmed_depends_rev.get(nid, ()) if src in state.nodes
        )
        is_open = node.question_status == "open" and not node.deprecated
        questions.append(
            {
                "id": node.id,
                "statement": node.statement,
                "status": node.question_status,
                "why_it_matters": node.why_it_matters,
                "answer_node": node.answer_node,
                "question_note": node.question_note,
                "deprecated": node.deprecated,
                "validity": node.validity,
                "blocked_decisions": dep_decisions if is_open else [],
                "blocked_nodes": dep_nodes if is_open else [],
                "dependent_decisions": dep_decisions,
                "created_at": node.created_at,
                "updated_at": node.updated_at,
            }
        )
    return {
        "read_only": True,
        "open_only": open_only,
        "count": len(questions),
        "questions": questions,
    }
