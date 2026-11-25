"""Comprehensive validation and warning checks directly against the event log truth source."""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any

from quine_belief.core.derive import find_confirmed_depends_cycles
from quine_belief.core.errors import BusinessError
from quine_belief.core.events import format_utc_iso_ms, parse_date_or_iso_utc, utc_now_ms
from quine_belief.core.models import GraphState, ReplayIssue
from quine_belief.core.sandbox import check_evidence_file_state
from quine_belief.core.store import get_data_dir, load_graph_state_from_log


def _reconstruct_chain(
    parent_map: dict[str, str | None], leaf_id: str, leaf_label: str
) -> str:
    parts: list[str] = [leaf_label]
    cur = parent_map.get(leaf_id)
    while cur is not None:
        parts.append(cur)
        cur = parent_map.get(cur)
    parts.reverse()
    return " ← ".join(parts)


def find_out_invalidation_chain(state: GraphState, start_id: str) -> str:
    """Return shortest deterministic upstream invalidation chain (e.g., 'D5 ← F5(refuted)')."""
    parent_map: dict[str, str | None] = {start_id: None}
    queue: deque[str] = deque([start_id])
    while queue:
        cur_id = queue.popleft()
        cur_node = state.nodes.get(cur_id)
        if cur_node is None:
            continue
        if cur_id != start_id:
            if cur_node.deprecated:
                return _reconstruct_chain(parent_map, cur_id, f"{cur_id}(deprecated)")
            if cur_node.confidence == "refuted":
                return _reconstruct_chain(parent_map, cur_id, f"{cur_id}(refuted)")
        next_ids = sorted(
            dst
            for (src, etype, dst), edge in state.edges.items()
            if src == cur_id
            and etype == "depends"
            and edge.state == "confirmed"
            and dst in state.nodes
            and state.nodes[dst].validity == "out"
        )
        for nxt in next_ids:
            if nxt not in parent_map:
                parent_map[nxt] = cur_id
                queue.append(nxt)
    return f"{start_id}(out)"


def run_check(project_root: Path, *, now_iso: str | None = None) -> dict[str, Any]:
    """Run all ERROR and WARN gate checks directly from the event log (read-only)."""
    data_dir = get_data_dir(project_root)

    if now_iso is not None:
        try:
            now_dt = parse_date_or_iso_utc(now_iso)
            now_str = now_iso
        except ValueError as exc:
            raise BusinessError(
                "INVALID_TS",
                "err.invalid_ts",
                value=now_iso,
            ) from exc
    else:
        now_str = format_utc_iso_ms(utc_now_ms())
        now_dt = parse_date_or_iso_utc(now_str)

    state, replay_issues = load_graph_state_from_log(data_dir)
    issues: list[ReplayIssue] = list(replay_issues)

    # ERROR: confirmed depends cycles
    for cycle in find_confirmed_depends_cycles(state):
        issues.append(
            ReplayIssue(
                severity="ERROR",
                code="CYCLE_DETECTED",
                msg_key="err.cycle_detected",
                params={"src": cycle[0], "dst": cycle[1]},
                subject=cycle[0],
            )
        )

    # ERROR: active conflicts between validity=in and non-deprecated nodes
    for (src, etype, dst), edge in sorted(state.edges.items()):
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
                issues.append(
                    ReplayIssue(
                        severity="ERROR",
                        code="ACTIVE_CONFLICT",
                        msg_key="err.conflict",
                        params={"src": src, "dst": dst},
                        subject=f"{src}->{etype}->{dst}",
                    )
                )

    # ERROR / WARN: evidence with path & scope conflicts
    for ev_id, ev in sorted(state.evidence.items()):
        if ev.retracted:
            continue
        if ev.scope_conflict:
            issues.append(
                ReplayIssue(
                    severity="WARN",
                    code="SCOPE_CONFLICT",
                    msg_key="warn.scope_conflict",
                    params={"evidence_id": ev_id, "node_id": ev.node_id},
                    event_id=ev.event_id,
                    subject=ev.node_id,
                )
            )
        if ev.path is not None:
            status, _actual_sha, matches = check_evidence_file_state(
                project_root, ev.path, ev.excerpt, ev.file_sha256
            )
            if status == "sandbox_violation":
                issues.append(
                    ReplayIssue(
                        severity="ERROR",
                        code="SANDBOX_VIOLATION",
                        msg_key="err.sandbox_violation",
                        params={"path": ev.path, "detail": "resolved path escapes project root"},
                        event_id=ev.event_id,
                        subject=ev.node_id,
                    )
                )
            elif status == "missing_or_unreadable":
                issues.append(
                    ReplayIssue(
                        severity="ERROR",
                        code="EVIDENCE_UNREADABLE",
                        msg_key="err.evidence_file_unreadable",
                        params={"path": ev.path, "detail": "file missing or unreadable"},
                        event_id=ev.event_id,
                        subject=ev.node_id,
                    )
                )
            elif status == "excerpt_mismatch":
                issues.append(
                    ReplayIssue(
                        severity="ERROR",
                        code="EXCERPT_NOT_UNIQUE",
                        msg_key="err.excerpt_not_unique",
                        params={"path": ev.path, "count": matches},
                        event_id=ev.event_id,
                        subject=ev.node_id,
                    )
                )
            elif status == "stale":
                issues.append(
                    ReplayIssue(
                        severity="WARN",
                        code="EVIDENCE_STALE",
                        msg_key="warn.evidence_stale",
                        params={
                            "evidence_id": ev_id,
                            "path": ev.path,
                            "excerpt_present": matches > 0,
                            "matches": matches,
                        },
                        event_id=ev.event_id,
                        subject=ev.node_id,
                    )
                )

    # ERROR: unresolved out nodes (not deprecated, not refuted, validity=out from upstream)
    for nid, node in sorted(state.nodes.items()):
        if not node.deprecated and node.confidence != "refuted" and node.validity == "out":
            chain = find_out_invalidation_chain(state, nid)
            issues.append(
                ReplayIssue(
                    severity="ERROR",
                    code="NODE_OUT_UNRESOLVED",
                    msg_key="err.node_out_unresolved",
                    params={"node_id": nid, "chain": chain},
                    subject=nid,
                )
            )

    # WARN: review_due
    for nid, node in sorted(state.nodes.items()):
        if node.review_after is not None:
            ra_dt = parse_date_or_iso_utc(node.review_after)
            if ra_dt < now_dt:
                issues.append(
                    ReplayIssue(
                        severity="WARN",
                        code="REVIEW_DUE",
                        msg_key="warn.review_due",
                        params={
                            "node_id": nid,
                            "review_after": node.review_after,
                            "now": now_str,
                        },
                        subject=nid,
                    )
                )

    # WARN: edges proposed/investigating & reopened rejected edge without reopen_reason
    for (src, etype, dst), edge in sorted(state.edges.items()):
        if edge.reopened_without_reason:
            issues.append(
                ReplayIssue(
                    severity="WARN",
                    code="REOPEN_WITHOUT_REASON",
                    msg_key="warn.reopen_without_reason",
                    params={"src": src, "edge_type": etype, "dst": dst},
                    subject=edge.canonical_id,
                )
            )
        if edge.state in ("proposed", "investigating"):
            issues.append(
                ReplayIssue(
                    severity="WARN",
                    code="UNRESOLVED_EDGE",
                    msg_key="warn.unresolved_edge",
                    params={"src": src, "edge_type": etype, "dst": dst, "state": edge.state},
                    subject=edge.canonical_id,
                )
            )

    # WARN: conversation_summary source events
    for ev_id in state.conversation_summary_events:
        issues.append(
            ReplayIssue(
                severity="WARN",
                code="CONVERSATION_SUMMARY_SOURCE",
                msg_key="warn.conversation_summary",
                params={"event_id": ev_id},
                event_id=ev_id,
            )
        )

    errors = [iss for iss in issues if iss.severity == "ERROR"]
    warnings = [iss for iss in issues if iss.severity == "WARN"]
    return {
        "ok": len(errors) == 0,
        "now": now_str,
        "nodes": len(state.nodes),
        "edges": len(state.edges),
        "events": state.applied_count,
        "errors": errors,
        "warnings": warnings,
    }
