"""Pure replay derivation logic for confidence, validity, options, review status, conflicts, and digests."""

from __future__ import annotations

import hashlib
import json
from collections import deque
from typing import Any

from quine_belief.core.errors import BusinessError
from quine_belief.core.models import (
    ANSWER_NODE_KINDS,
    CONFIDENCE_RANK,
    EPISTEMIC_KINDS,
    VERIFIABLE_EVIDENCE_KINDS,
    DefeaterState,
    EdgeState,
    EvidenceState,
    GraphState,
    NodeState,
    OptionState,
    ReplayIssue,
    SearchRecord,
)
from quine_belief.core.redaction import scan_event_sensitive_fields
from quine_belief.core.sandbox import normalize_whitespace
from quine_belief.core.validate import (
    extract_confirmation_quote,
    validate_envelope_structure,
    validate_payload_structure,
)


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


def is_confidence_downgrade(old_conf: str | None, new_conf: str | None) -> bool:
    """Return True iff confidence strictly drops along refuted < conjecture < supported < verified."""
    if old_conf is None or new_conf is None:
        return False
    return CONFIDENCE_RANK[new_conf] < CONFIDENCE_RANK[old_conf]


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


def has_confirmed_dependency_path(state: GraphState, start: str, target: str) -> bool:
    """Return True if target is reachable from start along confirmed depends/under edges (src -> dst)."""
    if start == target:
        return True
    adj = state.confirmed_depends_adj
    under_by_src = state.confirmed_under_by_src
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
        under_ref = under_by_src.get(cur)
        if under_ref is not None:
            nxt = under_ref[0]
            if nxt == target:
                return True
            if nxt not in visited:
                visited.add(nxt)
                queue.append(nxt)
    return False


has_confirmed_depends_path = has_confirmed_dependency_path


def find_confirmed_dependency_cycles(state: GraphState) -> list[list[str]]:
    """Detect cycles in combined confirmed depends + confirmed under directed graph."""
    adj: dict[str, list[str]] = {}
    nodes: set[str] = set()
    for (_src, etype, _dst, _opt), edge in state.edges.items():
        if etype in ("depends", "under") and edge.state == "confirmed":
            adj.setdefault(edge.src, []).append(edge.dst)
            nodes.add(edge.src)
            nodes.add(edge.dst)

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


find_confirmed_depends_cycles = find_confirmed_dependency_cycles


def _node_local_or_parent_out(state: GraphState, node: NodeState) -> bool:
    """Return True if node must be validity='out' based on own state and direct confirmed parents."""
    if node.deprecated or node.confidence == "refuted":
        return True
    for dst in state.confirmed_depends_adj.get(node.id, ()):
        dst_node = state.nodes.get(dst)
        if dst_node is not None and dst_node.validity == "out":
            return True
    under_ref = state.confirmed_under_by_src.get(node.id)
    if under_ref is not None:
        parent_id, opt_key = under_ref
        parent = state.nodes.get(parent_id)
        if parent is None or parent.validity == "out":
            return True
        opt = state.options.get(parent_id, {}).get(opt_key)
        if opt is None or opt.state != "chosen":
            return True
    return False


def _propagate_validity_and_state_ts(
    state: GraphState, seed_ids: list[str], ts: str
) -> None:
    """Incrementally update validity and state_ts downstream of seed_ids at event timestamp ts."""
    to_out_q: deque[str] = deque()
    recover_seeds: list[str] = []

    for nid in seed_ids:
        node = state.nodes.get(nid)
        if node is None:
            continue
        want_out = _node_local_or_parent_out(state, node)
        if want_out and node.validity == "in":
            node.validity = "out"
            node.state_ts = ts
            to_out_q.append(nid)
        elif not want_out and node.validity == "out":
            recover_seeds.append(nid)

    while to_out_q:
        u = to_out_q.popleft()
        for child_id in state.confirmed_depends_rev.get(u, ()):
            child = state.nodes.get(child_id)
            if child is not None and child.validity == "in":
                child.validity = "out"
                child.state_ts = ts
                to_out_q.append(child_id)
        for child_id in state.confirmed_under_by_dst.get(u, ()):
            child = state.nodes.get(child_id)
            if child is not None and child.validity == "in":
                child.validity = "out"
                child.state_ts = ts
                to_out_q.append(child_id)

    if not recover_seeds:
        return

    # Collect downstream 'out' subgraph reachable from recover_seeds
    sub: set[str] = set(recover_seeds)
    bfs: deque[str] = deque(recover_seeds)
    while bfs:
        u = bfs.popleft()
        for child_id in state.confirmed_depends_rev.get(u, ()):
            child = state.nodes.get(child_id)
            if child is not None and child.validity == "out" and child_id not in sub:
                sub.add(child_id)
                bfs.append(child_id)
        for child_id in state.confirmed_under_by_dst.get(u, ()):
            child = state.nodes.get(child_id)
            if child is not None and child.validity == "out" and child_id not in sub:
                sub.add(child_id)
                bfs.append(child_id)

    # Topological evaluation within sub (parents before children)
    indeg: dict[str, int] = {nid: 0 for nid in sub}
    sub_children: dict[str, list[str]] = {nid: [] for nid in sub}
    for nid in sub:
        for dst in state.confirmed_depends_adj.get(nid, ()):
            if dst in sub:
                indeg[nid] += 1
                sub_children[dst].append(nid)
        under_ref = state.confirmed_under_by_src.get(nid)
        if under_ref is not None and under_ref[0] in sub:
            indeg[nid] += 1
            sub_children[under_ref[0]].append(nid)

    topo_q: deque[str] = deque(sorted(nid for nid, deg in indeg.items() if deg == 0))
    processed: set[str] = set()
    while topo_q:
        nid = topo_q.popleft()
        processed.add(nid)
        node = state.nodes[nid]
        new_val = "out" if _node_local_or_parent_out(state, node) else "in"
        if new_val != node.validity:
            node.validity = new_val
            node.state_ts = ts
        for ch in sub_children[nid]:
            indeg[ch] -= 1
            if indeg[ch] == 0:
                topo_q.append(ch)

    # Cycle fallback inside recovery subgraph (if manual cycle exists)
    leftover = sorted(sub - processed)
    if leftover:
        for _ in range(len(leftover) + 1):
            changed = False
            for nid in leftover:
                node = state.nodes[nid]
                new_val = "out" if _node_local_or_parent_out(state, node) else "in"
                if new_val != node.validity:
                    node.validity = new_val
                    node.state_ts = ts
                    changed = True
            if not changed:
                break


def compute_node_needs_review(state: GraphState, node: NodeState) -> bool:
    """Return True iff node is not deprecated and a direct confirmed upstream has state_ts > ack_ts."""
    if node.deprecated:
        return False
    for dst in state.confirmed_depends_adj.get(node.id, ()):
        u = state.nodes.get(dst)
        if u is not None and u.state_ts is not None and u.state_ts > node.ack_ts:
            return True
    under_ref = state.confirmed_under_by_src.get(node.id)
    if under_ref is not None:
        u = state.nodes.get(under_ref[0])
        if u is not None and u.state_ts is not None and u.state_ts > node.ack_ts:
            return True
    return False


def compute_hearsay_only(node: NodeState, evidence_list: list[EvidenceState]) -> bool:
    """Return True iff fact node has >=1 un-retracted supports evidence and all are told_by testimony."""
    if node.kind != "fact":
        return False
    sup = [e for e in evidence_list if not e.retracted and e.result == "supports"]
    return len(sup) > 0 and all(e.kind == "testimony" and e.basis == "told_by" for e in sup)


def compute_blocked_by_open_question(state: GraphState, node: NodeState) -> list[str]:
    """Return sorted open question IDs connected via confirmed depends edges from node."""
    blocked: list[str] = []
    for dst in sorted(state.confirmed_depends_adj.get(node.id, ())):
        u = state.nodes.get(dst)
        if u is not None and u.kind == "question" and u.question_status == "open":
            blocked.append(dst)
    return blocked


def compute_card_digest(
    validity: str,
    confidence: str | None,
    last_event_id: str,
    upstream_digests: list[tuple[str, str]],
    *,
    needs_review: bool = False,
    options_summary: list[tuple[str, str]] | None = None,
    under_ref: tuple[str, str] | None = None,
    delegated: bool = False,
    hearsay_only: bool = False,
    blocked_by_open_question: list[str] | None = None,
) -> str:
    """Compute SHA-256 status_digest for a node conclusion card."""
    payload: dict[str, object] = {
        "validity": validity,
        "confidence": confidence,
        "last_event": last_event_id,
        "needs_review": needs_review,
        "delegated": delegated,
        "upstream": [[uid, dig] for uid, dig in sorted(upstream_digests)],
    }
    if options_summary:
        payload["options"] = [[k, st] for k, st in sorted(options_summary)]
    if under_ref is not None:
        payload["under"] = [under_ref[0], under_ref[1]]
    if hearsay_only:
        payload["hearsay_only"] = True
    if blocked_by_open_question:
        payload["blocked_by_open_question"] = sorted(blocked_by_open_question)
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def derive_all(state: GraphState) -> None:
    """Recompute needs_review, hearsay_only, question blocks, conflicts, and card status_digests across GraphState."""
    # 1. needs_review, hearsay_only, and blocked_by_open_question per node
    for nid, node in state.nodes.items():
        node.needs_review = compute_node_needs_review(state, node)
        ev_list = [state.evidence[eid] for eid in state.node_evidence.get(nid, []) if eid in state.evidence]
        node.hearsay_only = compute_hearsay_only(node, ev_list)
        node.blocked_by_open_question = compute_blocked_by_open_question(state, node)

    # 2. Conflicts: confirmed contradicts between two validity=in and non-deprecated nodes
    for node in state.nodes.values():
        node.conflict = False
        node.conflicts_with = []

    for (_src, etype, _dst, _opt), edge in state.edges.items():
        if etype == "contradicts" and edge.state == "confirmed":
            n_src = state.nodes.get(edge.src)
            n_dst = state.nodes.get(edge.dst)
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
                if edge.dst not in n_src.conflicts_with:
                    n_src.conflicts_with.append(edge.dst)
                if edge.src not in n_dst.conflicts_with:
                    n_dst.conflicts_with.append(edge.src)

    for node in state.nodes.values():
        node.conflicts_with.sort()

    # 3. Topological status_digest computation (upstream dst before downstream src)
    fwd_parents: dict[str, list[str]] = {}
    rev_children: dict[str, list[str]] = {}
    for nid in state.nodes:
        parents: list[str] = []
        for dst in state.confirmed_depends_adj.get(nid, ()):
            if dst in state.nodes:
                parents.append(dst)
        under_ref = state.confirmed_under_by_src.get(nid)
        if under_ref is not None and under_ref[0] in state.nodes:
            if under_ref[0] not in parents:
                parents.append(under_ref[0])
        if parents:
            fwd_parents[nid] = parents
            for p in parents:
                rev_children.setdefault(p, []).append(nid)

    indegree: dict[str, int] = {
        nid: len(fwd_parents.get(nid, ())) for nid in state.nodes
    }
    topo_q: deque[str] = deque(sorted(nid for nid, deg in indegree.items() if deg == 0))
    processed: set[str] = set()

    def _compute_digest_for(nid: str, *, cycle_fallback: bool = False) -> None:
        node = state.nodes[nid]
        upstream: list[tuple[str, str]] = []
        for dst in state.confirmed_depends_adj.get(nid, ()):
            if dst in state.nodes:
                dig = state.nodes[dst].status_digest
                if cycle_fallback and not dig:
                    dig = "CYCLE"
                upstream.append((dst, dig))
        under_ref = state.confirmed_under_by_src.get(nid)
        if under_ref is not None and under_ref[0] in state.nodes:
            p_id = under_ref[0]
            dig = state.nodes[p_id].status_digest
            if cycle_fallback and not dig:
                dig = "CYCLE"
            if p_id not in state.confirmed_depends_adj.get(nid, ()):
                upstream.append((p_id, dig))
        opts_map = state.options.get(nid)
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
        _compute_digest_for(nid)
        for dep_src in rev_children.get(nid, ()):
            if dep_src in indegree:
                indegree[dep_src] -= 1
                if indegree[dep_src] == 0:
                    topo_q.append(dep_src)

    # Fallback for any nodes caught in an invalid manual cycle
    remaining = sorted(set(state.nodes.keys()) - processed)
    for nid in remaining:
        _compute_digest_for(nid, cycle_fallback=True)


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
    actor = event.get("actor", {})
    if actor.get("type") == "ai" and source.get("kind") == "human_utterance":
        if not isinstance(source.get("confirmation"), dict):
            state.no_confirmation_events.append(ev_id)
        raw_sq = source.get("quote")
        state.ai_human_utterance_events.append(
            (ev_id, raw_sq if isinstance(raw_sq, str) else None, extract_confirmation_quote(event))
        )
    raw_cq = extract_confirmation_quote(event)
    if raw_cq is not None:
        norm_cq = normalize_whitespace(raw_cq)
        if norm_cq:
            existing_uses = state.confirmation_quote_uses.get(norm_cq, ())
            causes_set = set(event.get("causes") or ())
            if not (
                ev_type == "evidence.added"
                and any(prev_subj == subject and prev_id in causes_set for prev_id, prev_subj in existing_uses)
            ):
                state.confirmation_quote_uses.setdefault(norm_cq, []).append((ev_id, subject))
    ref_val = source.get("ref")
    conf_obj = source.get("confirmation")
    conf_quote = conf_obj.get("quote") if isinstance(conf_obj, dict) else None
    if isinstance(ref_val, str) and ref_val.strip() != "" and "://" not in ref_val:
        state.quote_source_events.append(
            (ev_id, subject, source.get("kind"), source.get("quote"), conf_quote, ref_val)
        )

    if ev_type == "node.created":
        if subject in state.nodes:
            record_or_raise("NODE_EXISTS", "err.node_exists", node_id=subject)
            return
        kind = payload["kind"]
        init_conf = "conjecture" if kind in EPISTEMIC_KINDS else None
        selection = (payload.get("selection") or "single") if kind == "decision" else None
        state.nodes[subject] = NodeState(
            id=subject,
            kind=kind,
            statement=payload["statement"],
            scope=dict(payload.get("scope") or {}),
            scope_universal=bool(payload.get("scope_universal", False)) if kind == "fact" else False,
            review_after=payload.get("review_after"),
            falsifier=payload.get("falsifier"),
            why_it_matters=payload.get("why_it_matters") if kind == "question" else None,
            question_status="open" if kind == "question" else None,
            tags=list(payload.get("tags") or []),
            note=payload.get("note"),
            selection=selection,
            revisit_if=payload.get("revisit_if"),
            confidence=init_conf,
            validity="in",
            state_ts=None,
            ack_ts=ts,
            delegated=(source.get("kind") == "delegated"),
            last_event_id=ev_id,
            created_at=ts,
            updated_at=ts,
        )
        state.node_evidence.setdefault(subject, [])
        state.node_defeaters.setdefault(subject, [])
        state.node_searches.setdefault(subject, [])
        if kind == "decision":
            state.options.setdefault(subject, {})

    elif ev_type == "node.revised":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        old_stmt = node.statement
        old_scope = dict(node.scope)
        old_kind = node.kind
        old_conf = node.confidence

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
            _refresh_node_scope_conflicts(state, subject)
            node.confidence = compute_node_confidence(
                node,
                [state.evidence[eid] for eid in state.node_evidence.get(subject, [])],
                [state.defeaters[did] for did in state.node_defeaters.get(subject, [])],
                state.node_searches.get(subject, []),
            )
        if "review_after" in payload:
            node.review_after = payload["review_after"]
        if "falsifier" in payload:
            node.falsifier = payload["falsifier"]
        if "note" in payload:
            node.note = payload["note"]
        if "revisit_if" in payload:
            node.revisit_if = payload["revisit_if"]
        node.last_event_id = ev_id
        node.updated_at = ts

        if (
            node.statement != old_stmt
            or node.scope != old_scope
            or node.kind != old_kind
            or is_confidence_downgrade(old_conf, node.confidence)
        ):
            node.state_ts = ts
        if (old_conf == "refuted") != (node.confidence == "refuted"):
            _propagate_validity_and_state_ts(state, [subject], ts)

    elif ev_type == "node.deprecated":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        was_dep = node.deprecated
        node.deprecated = True
        node.deprecated_reason = payload["reason"]
        node.last_event_id = ev_id
        node.updated_at = ts
        if not was_dep:
            node.state_ts = ts
            _propagate_validity_and_state_ts(state, [subject], ts)

    elif ev_type == "node.reaffirmed":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        if ts > node.ack_ts:
            node.ack_ts = ts
        if source.get("kind") == "human_utterance":
            node.delegated = False
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "option.defined":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        if node.kind != "decision":
            record_or_raise(
                "OPTION_ON_NON_DECISION",
                "err.option_on_non_decision",
                node_id=subject,
                kind=node.kind,
            )
            return
        opts = state.options.setdefault(subject, {})
        opt_key = payload["key"]
        if opt_key in opts:
            record_or_raise("OPTION_EXISTS", "err.option_exists", node_id=subject, key=opt_key)
            return
        opt_state = payload["state"]
        if opt_state == "chosen" and node.selection == "single":
            if any(o.state == "chosen" for o in opts.values()):
                record_or_raise(
                    "OPTION_SINGLE_CONFLICT",
                    "err.option_single_conflict",
                    node_id=subject,
                    key=opt_key,
                )
                return
        opts[opt_key] = OptionState(
            node_id=subject,
            key=opt_key,
            summary=payload["summary"],
            state=opt_state,
            reason_rejected=payload.get("reason_rejected") if opt_state == "rejected" else None,
            note=payload.get("note"),
            was_rejected=(opt_state == "rejected"),
            last_event_id=ev_id,
        )
        node.state_ts = ts
        if source.get("kind") == "delegated":
            node.delegated = True
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "option.state_set":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        if node.kind != "decision":
            record_or_raise(
                "OPTION_ON_NON_DECISION",
                "err.option_on_non_decision",
                node_id=subject,
                kind=node.kind,
            )
            return
        opts = state.options.setdefault(subject, {})
        opt_key = payload["key"]
        opt = opts.get(opt_key)
        if opt is None:
            record_or_raise("OPTION_NOT_FOUND", "err.option_not_found", node_id=subject, key=opt_key)
            return
        old_opt_state = opt.state
        new_opt_state = payload["state"]
        reopen_reason = payload.get("reopen_reason")
        if old_opt_state == "rejected" and new_opt_state == "chosen":
            if not isinstance(reopen_reason, str) or reopen_reason.strip() == "":
                record_or_raise(
                    "REOPEN_REASON_REQUIRED",
                    "err.reopen_reason_required",
                    node_id=subject,
                    key=opt_key,
                )
                return
        if new_opt_state == "chosen" and node.selection == "single":
            if any(k != opt_key and o.state == "chosen" for k, o in opts.items()):
                record_or_raise(
                    "OPTION_SINGLE_CONFLICT",
                    "err.option_single_conflict",
                    node_id=subject,
                    key=opt_key,
                )
                return
        opt.state = new_opt_state
        opt.last_reason = payload["reason"]
        opt.last_event_id = ev_id
        if new_opt_state == "rejected":
            opt.reason_rejected = payload["reason"]
            opt.was_rejected = True
        else:
            opt.reason_rejected = None
        if reopen_reason is not None:
            opt.reopen_reason = reopen_reason
        if source.get("kind") == "delegated":
            node.delegated = True
        node.last_event_id = ev_id
        node.updated_at = ts
        if old_opt_state != new_opt_state:
            node.state_ts = ts
            if (old_opt_state == "chosen") != (new_opt_state == "chosen"):
                affected_children = sorted(
                    state.confirmed_under_children.get((subject, opt_key), ())
                )
                if affected_children:
                    _propagate_validity_and_state_ts(state, affected_children, ts)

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
            basis=payload.get("basis"),
            certainty=payload.get("certainty"),
            told_by=payload.get("told_by"),
            scope_conflict=scopes_conflict(node.scope, ev_scope),
            event_id=ev_id,
        )
        if payload["kind"] == "testimony" and (
            payload.get("basis") is None or payload.get("certainty") is None
        ):
            state.testimony_no_basis_events.append(ev_id)
        state.evidence[evidence_id] = ev_obj
        state.node_evidence.setdefault(subject, []).append(evidence_id)
        node.last_event_id = ev_id
        node.updated_at = ts

        old_conf = node.confidence
        node.confidence = compute_node_confidence(
            node,
            [state.evidence[eid] for eid in state.node_evidence.get(subject, [])],
            [state.defeaters[did] for did in state.node_defeaters.get(subject, [])],
            state.node_searches.get(subject, []),
        )
        if is_confidence_downgrade(old_conf, node.confidence):
            node.state_ts = ts
        if (old_conf == "refuted") != (node.confidence == "refuted"):
            _propagate_validity_and_state_ts(state, [subject], ts)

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

        old_conf = node.confidence
        node.confidence = compute_node_confidence(
            node,
            [state.evidence[eid] for eid in state.node_evidence.get(subject, [])],
            [state.defeaters[did] for did in state.node_defeaters.get(subject, [])],
            state.node_searches.get(subject, []),
        )
        if is_confidence_downgrade(old_conf, node.confidence):
            node.state_ts = ts
        if (old_conf == "refuted") != (node.confidence == "refuted"):
            _propagate_validity_and_state_ts(state, [subject], ts)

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

        old_conf = node.confidence
        node.confidence = compute_node_confidence(
            node,
            [state.evidence[eid] for eid in state.node_evidence.get(subject, [])],
            [state.defeaters[did] for did in state.node_defeaters.get(subject, [])],
            state.node_searches.get(subject, []),
        )
        if is_confidence_downgrade(old_conf, node.confidence):
            node.state_ts = ts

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

        old_conf = node.confidence
        node.confidence = compute_node_confidence(
            node,
            [state.evidence[eid] for eid in state.node_evidence.get(subject, [])],
            [state.defeaters[did] for did in state.node_defeaters.get(subject, [])],
            state.node_searches.get(subject, []),
        )
        if is_confidence_downgrade(old_conf, node.confidence):
            node.state_ts = ts
        if (old_conf == "refuted") != (node.confidence == "refuted"):
            _propagate_validity_and_state_ts(state, [subject], ts)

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
            method=payload.get("method"),
            query=payload.get("query"),
        )
        state.node_searches.setdefault(subject, []).append(rec)
        node.last_event_id = ev_id
        node.updated_at = ts

        old_conf = node.confidence
        node.confidence = compute_node_confidence(
            node,
            [state.evidence[eid] for eid in state.node_evidence.get(subject, [])],
            [state.defeaters[did] for did in state.node_defeaters.get(subject, [])],
            state.node_searches.get(subject, []),
        )
        if is_confidence_downgrade(old_conf, node.confidence):
            node.state_ts = ts

    elif ev_type == "question.answered":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        if node.kind != "question":
            record_or_raise(
                "NOT_A_QUESTION",
                "err.not_a_question",
                node_id=subject,
                kind=node.kind,
            )
            return
        if node.question_status != "open":
            record_or_raise(
                "QUESTION_ALREADY_CLOSED",
                "err.question_already_closed",
                node_id=subject,
                status=node.question_status,
            )
            return
        ans_id = payload["answer_node"]
        ans_node = state.nodes.get(ans_id)
        if ans_node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=ans_id)
            return
        if ans_node.kind not in ANSWER_NODE_KINDS:
            record_or_raise(
                "INVALID_ANSWER_NODE",
                "err.invalid_answer_node",
                node_id=subject,
                answer_node=ans_id,
                kind=ans_node.kind,
            )
            return
        node.question_status = "answered"
        node.answer_node = ans_id
        node.question_note = payload["note"]
        node.state_ts = ts
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type == "question.dropped":
        node = state.nodes.get(subject)
        if node is None:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=subject)
            return
        if node.kind != "question":
            record_or_raise(
                "NOT_A_QUESTION",
                "err.not_a_question",
                node_id=subject,
                kind=node.kind,
            )
            return
        if node.question_status != "open":
            record_or_raise(
                "QUESTION_ALREADY_CLOSED",
                "err.question_already_closed",
                node_id=subject,
                status=node.question_status,
            )
            return
        node.question_status = "dropped"
        node.question_note = payload["reason"]
        node.state_ts = ts
        node.last_event_id = ev_id
        node.updated_at = ts

    elif ev_type in ("edge.proposed", "edge.resolved"):
        e_ref = payload["edge"]
        src, etype, dst = e_ref["src"], e_ref["type"], e_ref["dst"]
        option_key = e_ref.get("option", "") if etype == "under" else ""
        if src not in state.nodes:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=src)
            return
        if dst not in state.nodes:
            record_or_raise("NODE_NOT_FOUND", "err.node_not_found", node_id=dst)
            return
        if etype == "under":
            dst_node = state.nodes[dst]
            if dst_node.kind != "decision":
                record_or_raise(
                    "UNDER_TARGET_NOT_DECISION",
                    "err.under_target_not_decision",
                    dst=dst,
                    kind=dst_node.kind,
                )
                return
            if option_key not in state.options.get(dst, {}):
                record_or_raise(
                    "OPTION_NOT_FOUND",
                    "err.option_not_found",
                    node_id=dst,
                    key=option_key,
                )
                return

        key = (src, etype, dst, option_key)
        existing = state.edges.get(key)

        if ev_type == "edge.proposed":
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
                option=option_key,
                rationale=payload["rationale"],
                reopen_reason=reopen_reason,
                note=existing.note if existing else None,
                was_rejected=was_rejected or (existing.was_rejected if existing else False),
                reopened_without_reason=reopened_without_reason,
                last_event_id=ev_id,
            )
            if etype == "depends":
                state.confirmed_depends_adj.get(src, set()).discard(dst)
                state.confirmed_depends_rev.get(dst, set()).discard(src)
                _propagate_validity_and_state_ts(state, [src], ts)
            elif etype == "under":
                if state.confirmed_under_by_src.get(src) == (dst, option_key):
                    del state.confirmed_under_by_src[src]
                    state.confirmed_under_by_dst.get(dst, set()).discard(src)
                    state.confirmed_under_children.get((dst, option_key), set()).discard(src)
                    _propagate_validity_and_state_ts(state, [src], ts)
        else:
            new_state = payload["state"]
            if etype == "under" and new_state == "confirmed":
                cur_under = state.confirmed_under_by_src.get(src)
                if cur_under is not None and cur_under != (dst, option_key):
                    record_or_raise(
                        "MULTIPLE_CONFIRMED_UNDER",
                        "err.multiple_confirmed_under",
                        src=src,
                        existing_dst=cur_under[0],
                        existing_option=cur_under[1],
                    )
                    return
            if etype in ("depends", "under") and new_state == "confirmed" and strict:
                if src == dst or has_confirmed_dependency_path(state, dst, src):
                    record_or_raise("CYCLE_DETECTED", "err.cycle_detected", src=src, dst=dst)
                    return

            state.edges[key] = EdgeState(
                src=src,
                type=etype,
                dst=dst,
                state=new_state,
                option=option_key,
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
                    state.confirmed_depends_rev.setdefault(dst, set()).add(src)
                else:
                    state.confirmed_depends_adj.get(src, set()).discard(dst)
                    state.confirmed_depends_rev.get(dst, set()).discard(src)
                _propagate_validity_and_state_ts(state, [src], ts)
            elif etype == "under":
                if new_state == "confirmed":
                    state.confirmed_under_by_src[src] = (dst, option_key)
                    state.confirmed_under_by_dst.setdefault(dst, set()).add(src)
                    state.confirmed_under_children.setdefault((dst, option_key), set()).add(src)
                else:
                    if state.confirmed_under_by_src.get(src) == (dst, option_key):
                        del state.confirmed_under_by_src[src]
                        state.confirmed_under_by_dst.get(dst, set()).discard(src)
                        state.confirmed_under_children.get((dst, option_key), set()).discard(src)
                _propagate_validity_and_state_ts(state, [src], ts)
                if source.get("kind") == "delegated":
                    state.nodes[src].delegated = True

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
    *,
    collect_sensitive: bool = False,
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

        if collect_sensitive:
            hits = scan_event_sensitive_fields(event)
            for pat_name in sorted({p for _, p in hits}):
                state.sensitive_pattern_hits.append((event["id"], pat_name))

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
