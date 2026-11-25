"""Pure replay derivation logic for confidence, validity, conflicts, and status digests."""

from __future__ import annotations

import hashlib
import json
from collections import deque
from typing import Any

from quine_belief.core.errors import BusinessError
from quine_belief.core.models import (
    EPISTEMIC_KINDS,
    VERIFIABLE_EVIDENCE_KINDS,
    DefeaterState,
    EdgeState,
    EvidenceState,
    GraphState,
    NodeState,
    ReplayIssue,
    SearchRecord,
)
from quine_belief.core.validate import validate_envelope_structure, validate_payload_structure


def scopes_conflict(node_scope: dict[str, object], ev_scope: dict[str, object]) -> bool:
    """Return True if node_scope and ev_scope share any key with different values/types."""
    if not node_scope or not ev_scope:
        return False
    for k, ev_val in ev_scope.items():
        if k in node_scope:
            n_val = node_scope[k]
            if type(n_val) is not type(ev_val) or n_val != ev_val:
                return True
    return False


def _refresh_node_scope_conflicts(state: GraphState, node_id: str) -> None:
    node = state.nodes[node_id]
    for ev_id in state.node_evidence.get(node_id, []):
        ev = state.evidence[ev_id]
        ev.scope_conflict = scopes_conflict(node.scope, ev.scope)


def compute_node_confidence(
    node: NodeState,
    evidence_list: list[EvidenceState],
    defeaters: list[DefeaterState],
    searches: list[SearchRecord],
) -> str | None:
    """Derive confidence level for a node from active evidence, defeaters, and searches."""
    if node.kind not in EPISTEMIC_KINDS:
        return None

    active_ev = [e for e in evidence_list if not e.retracted and not e.scope_conflict]

    # 1. refuted
    if node.has_accepted_defeater or any(d.resolution == "accepted" for d in defeaters):
        return "refuted"
    if any(e.result == "refutes" for e in active_ev):
        return "refuted"

    # 2. verified
    has_reproducible_support = any(
        e.result == "supports" and e.kind in VERIFIABLE_EVIDENCE_KINDS and e.reproducible is True
        for e in active_ev
    )
    has_open_defeater = any(d.status != "resolved" for d in defeaters)
    has_none_found_search = any(
        s.search_kind == "defeater_search" and s.outcome == "none_found" for s in searches
    )
    all_defeaters_resolved_ok = len(defeaters) > 0 and all(
        d.status == "resolved" and d.resolution in {"refuted", "mitigated"} for d in defeaters
    )
    if (
        has_reproducible_support
        and not has_open_defeater
        and (has_none_found_search or all_defeaters_resolved_ok)
    ):
        return "verified"

    # 3. supported
    if any(e.result == "supports" for e in active_ev):
        return "supported"

    # 4. conjecture
    return "conjecture"


def has_confirmed_depends_path(state: GraphState, start: str, target: str) -> bool:
    """Return True if target is reachable from start along confirmed depends edges (src -> dst)."""
    if start == target:
        return True
    adj = state.confirmed_depends_adj
    visited: set[str] = {start}
    queue: deque[str] = deque([start])
    while queue:
        cur = queue.popleft()
        for nxt in adj.get(cur, ()):
            if nxt == target:
                return True
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)
    return False


def find_confirmed_depends_cycles(state: GraphState) -> list[list[str]]:
    """Detect cycles in confirmed depends graph using Tarjan / DFS."""
    adj: dict[str, list[str]] = {}
    nodes: set[str] = set()
    for (src, etype, dst), edge in state.edges.items():
        if etype == "depends" and edge.state == "confirmed":
            adj.setdefault(src, []).append(dst)
            nodes.add(src)
            nodes.add(dst)

    color: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
    stack: list[str] = []
    cycles: list[list[str]] = []

    for start in sorted(nodes):
        if color.get(start, 0) != 0:
            continue
        dfs_stack: list[tuple[str, int]] = [(start, 0)]
        color[start] = 1
        stack.append(start)
        while dfs_stack:
            u, idx = dfs_stack[-1]
            neighbors = adj.get(u, [])
            if idx < len(neighbors):
                dfs_stack[-1] = (u, idx + 1)
                v = neighbors[idx]
                c = color.get(v, 0)
                if c == 1:
                    pos = stack.index(v)
                    cycles.append(stack[pos:] + [v])
                elif c == 0:
                    color[v] = 1
                    stack.append(v)
                    dfs_stack.append((v, 0))
            else:
                dfs_stack.pop()
                stack.pop()
                color[u] = 2
    return cycles


def compute_card_digest(
    validity: str,
    confidence: str | None,
    last_event_id: str,
    upstream_digests: list[tuple[str, str]],
) -> str:
    """Compute SHA-256 status_digest for a node conclusion card."""
    payload = {
        "validity": validity,
        "confidence": confidence,
        "last_event": last_event_id,
        "upstream": [[uid, dig] for uid, dig in sorted(upstream_digests)],
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def derive_all(state: GraphState) -> None:
    """Recompute confidence, validity propagation, conflicts, and card status_digests."""
    # 1. Scope conflicts & confidence per node
    for node_id, node in state.nodes.items():
        _refresh_node_scope_conflicts(state, node_id)
        evs = [state.evidence[eid] for eid in state.node_evidence.get(node_id, [])]
        defs = [state.defeaters[did] for did in state.node_defeaters.get(node_id, [])]
        searches = state.node_searches.get(node_id, [])
        node.confidence = compute_node_confidence(node, evs, defs, searches)

    # 2. Validity propagation: out if deprecated or refuted, then propagate dst -> src on confirmed depends
    rev_depends: dict[str, list[str]] = {}
    fwd_depends: dict[str, list[str]] = {}
    for (src, etype, dst), edge in state.edges.items():
        if etype == "depends" and edge.state == "confirmed":
            rev_depends.setdefault(dst, []).append(src)
            fwd_depends.setdefault(src, []).append(dst)

    queue: deque[str] = deque()
    for node_id, node in state.nodes.items():
        if node.deprecated or node.confidence == "refuted":
            node.validity = "out"
            queue.append(node_id)
        else:
            node.validity = "in"

    while queue:
        u = queue.popleft()
        for dep_src in rev_depends.get(u, []):
            dep_node = state.nodes.get(dep_src)
            if dep_node is not None and dep_node.validity != "out":
                dep_node.validity = "out"
                queue.append(dep_src)

    # 3. Conflicts: confirmed contradicts between two validity=in and non-deprecated nodes
    for node in state.nodes.values():
        node.conflict = False
        node.conflicts_with = []

    for (src, etype, dst), edge in state.edges.items():
        if etype == "contradicts" and edge.state == "confirmed":
            n_src = state.nodes.get(src)
            n_dst = state.nodes.get(dst)
            if (
                n_src is not None
                and n_dst is not None
                and n_src.validity == "in"
                and n_dst.validity == "in"
                and not n_src.deprecated
                and not n_dst.deprecated
            ):
                n_src.conflict = True
                n_dst.conflict = True
                if dst not in n_src.conflicts_with:
                    n_src.conflicts_with.append(dst)
                if src not in n_dst.conflicts_with:
                    n_dst.conflicts_with.append(src)

    for node in state.nodes.values():
        node.conflicts_with.sort()

    # 4. Topological status_digest computation (upstream dst before downstream src)
    indegree: dict[str, int] = {nid: 0 for nid in state.nodes}
    for src, deps in fwd_depends.items():
        if src in indegree:
            indegree[src] = sum(1 for d in deps if d in state.nodes)

    topo_q: deque[str] = deque(sorted(nid for nid, deg in indegree.items() if deg == 0))
    processed: set[str] = set()

    while topo_q:
        nid = topo_q.popleft()
        processed.add(nid)
        node = state.nodes[nid]
        upstream = [
            (dst, state.nodes[dst].status_digest)
            for dst in fwd_depends.get(nid, [])
            if dst in state.nodes
        ]
        node.status_digest = compute_card_digest(
            node.validity, node.confidence, node.last_event_id, upstream
        )
        for dep_src in rev_depends.get(nid, []):
            if dep_src in indegree:
                indegree[dep_src] -= 1
                if indegree[dep_src] == 0:
                    topo_q.append(dep_src)

    # Fallback for any nodes caught in an invalid manual cycle
    remaining = sorted(set(state.nodes.keys()) - processed)
    for nid in remaining:
        node = state.nodes[nid]
        upstream = [
            (dst, state.nodes[dst].status_digest or "CYCLE")
            for dst in fwd_depends.get(nid, [])
            if dst in state.nodes
        ]
        node.status_digest = compute_card_digest(
            node.validity, node.confidence, node.last_event_id, upstream
        )


def _apply_event_impl(
    state: GraphState, event: dict[str, Any], *, strict: bool
) -> None:
    """Mutate GraphState for one event; raises BusinessError on rule violations when strict=True."""
    ev_id: str = event["id"]
    ts: str = event["ts"]
    ev_type: str = event["type"]
    subject: str = event["subject"]
    payload: dict[str, Any] = event["payload"]
    source: dict[str, Any] = event["source"]

    def record_or_raise(code: str, msg_key: str, **params: object) -> None:
        if strict:
            raise BusinessError(code, msg_key, **params)
        state.issues.append(
            ReplayIssue(
                severity="ERROR",
                code=code,
                msg_key=msg_key,
                params=params,
                event_id=ev_id,
                subject=subject,
            )
        )

    if ev_id in state.seen_event_ids:
        record_or_raise("DUPLICATE_EVENT_ID", "err.duplicate_event_id", event_id=ev_id)
        return
    state.seen_event_ids.add(ev_id)
    state.last_event_id = ev_id
    state.last_event_ts = ts
    state.applied_count += 1

    if source.get("kind") == "conversation_summary":
        state.conversation_summary_events.append(ev_id)

    if ev_type == "node.created":
        if subject in state.nodes:
            record_or_raise("NODE_EXISTS", "err.node_exists", node_id=subject)
            return
        state.nodes[subject] = NodeState(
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
        state.node_evidence.setdefault(subject, [])
        state.node_defeaters.setdefault(subject, [])
        state.node_searches.setdefault(subject, [])

    elif ev_type == "node.revised":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        if "kind" in payload:
            new_kind = payload["kind"]
            if not (node.kind == "conjecture" and new_kind == "fact"):
                record_or_raise(
                    "KIND_TRANSITION_DENIED",
                    "err.kind_transition_denied",
                    node_id=subject,
                    detail=f"cannot change {node.kind} -> {new_kind}",
                )
                return
            current_conf = compute_node_confidence(
                node,
                [state.evidence[eid] for eid in state.node_evidence.get(subject, [])],
                [state.defeaters[did] for did in state.node_defeaters.get(subject, [])],
                state.node_searches.get(subject, []),
            )
            if current_conf != "verified":
                record_or_raise(
                    "KIND_TRANSITION_DENIED",
                    "err.kind_transition_denied",
                    node_id=subject,
                    detail=f"confidence must be verified (got {current_conf})",
                )
                return
            quote = source.get("quote")
            if not isinstance(quote, str) or quote.strip() == "":
                record_or_raise(
                    "KIND_TRANSITION_DENIED",
                    "err.kind_transition_denied",
                    node_id=subject,
                    detail="source.quote must be non-empty",
                )
                return
            node.kind = new_kind

        if "statement" in payload:
            node.statement = payload["statement"]
        if "scope" in payload:
            node.scope = dict(payload["scope"])
        if "review_after" in payload:
            node.review_after = payload["review_after"]
        if "falsifier" in payload:
            node.falsifier = payload["falsifier"]
        if "note" in payload:
            node.note = payload["note"]
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "node.deprecated":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        node.deprecated = True
        node.deprecated_reason = payload["reason"]
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "evidence.added":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        evidence_id = payload["evidence_id"]
        if evidence_id in state.evidence:
            record_or_raise("EVIDENCE_EXISTS", "err.evidence_exists", evidence_id=evidence_id)
            return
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
        state.evidence[evidence_id] = ev_obj
        state.node_evidence.setdefault(subject, []).append(evidence_id)
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "evidence.retracted":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        evidence_id = payload["evidence_id"]
        ev_obj = state.evidence.get(evidence_id)
        if ev_obj is None or ev_obj.node_id != subject:
            record_or_raise(
                "EVIDENCE_NOT_FOUND",
                "err.evidence_not_found",
                evidence_id=evidence_id,
                node_id=subject,
            )
            return
        if ev_obj.retracted:
            record_or_raise(
                "EVIDENCE_ALREADY_RETRACTED",
                "err.evidence_already_retracted",
                evidence_id=evidence_id,
            )
            return
        ev_obj.retracted = True
        ev_obj.retract_reason = payload["reason"]
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "defeater.raised":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        defeater_id = payload["defeater_id"]
        if defeater_id in state.defeaters:
            record_or_raise("DEFEATER_EXISTS", "err.defeater_exists", defeater_id=defeater_id)
            return
        d_obj = DefeaterState(
            defeater_id=defeater_id,
            node_id=subject,
            statement=payload["statement"],
            status="open",
            raised_event_id=ev_id,
        )
        state.defeaters[defeater_id] = d_obj
        state.node_defeaters.setdefault(subject, []).append(defeater_id)
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "defeater.resolved":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        defeater_id = payload["defeater_id"]
        d_obj = state.defeaters.get(defeater_id)
        if d_obj is None or d_obj.node_id != subject:
            record_or_raise(
                "DEFEATER_NOT_FOUND",
                "err.defeater_not_found",
                defeater_id=defeater_id,
                node_id=subject,
            )
            return
        if d_obj.resolution == "accepted":
            record_or_raise(
                "DEFEATER_ALREADY_ACCEPTED",
                "err.defeater_already_accepted",
                defeater_id=defeater_id,
            )
            return
        d_obj.status = "resolved"
        d_obj.resolution = payload["resolution"]
        d_obj.resolution_note = payload["note"]
        d_obj.resolved_event_id = ev_id
        if d_obj.resolution == "accepted":
            node.has_accepted_defeater = True
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "search.recorded":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        rec = SearchRecord(
            event_id=ev_id,
            node_id=subject,
            search_kind=payload["search_kind"],
            outcome=payload["outcome"],
            note=payload["note"],
        )
        state.node_searches.setdefault(subject, []).append(rec)
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "edge.proposed":
        e_ref = payload["edge"]
        src, etype, dst = e_ref["src"], e_ref["type"], e_ref["dst"]
        if src not in state.nodes:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=src)
            return
        if dst not in state.nodes:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=dst)
            return
        key = (src, etype, dst)
        existing = state.edges.get(key)
        reopen_reason = payload.get("reopen_reason")
        was_rejected = existing.state == "rejected" if existing else False
        reopened_without_reason = (
            existing.reopened_without_reason if existing else False
        ) or (was_rejected and not reopen_reason)

        state.edges[key] = EdgeState(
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
        if etype == "depends":
            state.confirmed_depends_adj.get(src, set()).discard(dst)
        state.nodes[src].last_event_id = ev_id
        state.nodes[src].updated_at = ts
        if etype == "contradicts":
            state.nodes[dst].last_event_id = ev_id
            state.nodes[dst].updated_at = ts

    elif ev_type == "edge.resolved":
        e_ref = payload["edge"]
        src, etype, dst = e_ref["src"], e_ref["type"], e_ref["dst"]
        if src not in state.nodes:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=src)
            return
        if dst not in state.nodes:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=dst)
            return
        new_state = payload["state"]
        if etype == "depends" and new_state == "confirmed" and strict:
            if src == dst or has_confirmed_depends_path(state, dst, src):
                record_or_raise("CYCLE_DETECTED", "err.cycle_detected", src=src, dst=dst)
                return
        key = (src, etype, dst)
        existing = state.edges.get(key)
        state.edges[key] = EdgeState(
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
        if etype == "depends":
            if new_state == "confirmed":
                state.confirmed_depends_adj.setdefault(src, set()).add(dst)
            else:
                state.confirmed_depends_adj.get(src, set()).discard(dst)
        state.nodes[src].last_event_id = ev_id
        state.nodes[src].updated_at = ts
        if etype == "contradicts":
            state.nodes[dst].last_event_id = ev_id
            state.nodes[dst].updated_at = ts


def apply_event_strict(state: GraphState, event: dict[str, Any]) -> None:
    """Apply a validated event strictly (raising BusinessError on any rule violation)."""
    _apply_event_impl(state, event, strict=True)


def replay_events_to_state(
    events_iter: Any,
    issues_out: list[ReplayIssue],
) -> GraphState:
    """Replay sorted events into a GraphState, recording validation/rule errors without crashing."""
    state = GraphState()
    state.issues = issues_out
    cause_edges: list[tuple[str, list[str], str, int]] = []

    for filename, line_no, event in events_iter:
        try:
            validate_envelope_structure(event, require_id_ts=True)
            validate_payload_structure(event)
        except BusinessError as exc:
            state.issues.append(
                ReplayIssue(
                    severity="ERROR",
                    code=exc.code,
                    msg_key=exc.msg_key,
                    params=exc.params,
                    event_id=event.get("id") if isinstance(event.get("id"), str) else None,
                    subject=event.get("subject") if isinstance(event.get("subject"), str) else None,
                    file=filename,
                    line_no=line_no,
                )
            )
            continue

        if event["causes"]:
            cause_edges.append((event["id"], list(event["causes"]), filename, line_no))
        _apply_event_impl(state, event, strict=False)

    for ev_id, causes, filename, line_no in cause_edges:
        for cause_id in causes:
            if cause_id not in state.seen_event_ids:
                state.issues.append(
                    ReplayIssue(
                        severity="ERROR",
                        code="DANGLING_CAUSE",
                        msg_key="err.dangling_cause",
                        params={"cause_id": cause_id, "event_id": ev_id},
                        event_id=ev_id,
                        file=filename,
                        line_no=line_no,
                    )
                )

    derive_all(state)
    return state
