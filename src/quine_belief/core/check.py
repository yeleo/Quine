"""Comprehensive validation and warning checks directly against the event log truth source."""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path
from typing import Any, Sequence

from quine_belief.core.derive import find_confirmed_dependency_cycles
from quine_belief.core.errors import BusinessError, UsageError
from quine_belief.core.events import format_utc_iso_ms, parse_date_or_iso_utc, utc_now_ms
from quine_belief.core.models import GraphState, ReplayIssue
from quine_belief.core.sandbox import (
    check_evidence_file_state,
    check_quote_in_repo_file,
    is_repo_relative_ref,
    normalize_whitespace,
)
from quine_belief.core.store import get_data_dir, load_config, load_graph_state_from_log


def _reconstruct_chain(
    parent_map: dict[str, tuple[str | None, str]], leaf_id: str, leaf_label: str
) -> str:
    parts: list[str] = [leaf_label]
    cur = parent_map.get(leaf_id, (None, ""))[0]
    while cur is not None:
        parts.append(parent_map[cur][1])
        cur = parent_map[cur][0]
    parts.reverse()
    return " ← ".join(parts)


def find_out_invalidation_chain(state: GraphState, start_id: str) -> str:
    """Return shortest deterministic upstream invalidation chain (e.g., 'D5 ← F5(refuted)')."""
    parent_map: dict[str, tuple[str | None, str]] = {start_id: (None, start_id)}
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

        # 1. Check confirmed under parent first if present
        under_ref = state.confirmed_under_by_src.get(cur_id)
        if under_ref is not None:
            p_id, opt_key = under_ref
            p_node = state.nodes.get(p_id)
            opt = state.options.get(p_id, {}).get(opt_key)
            if p_node is None:
                return _reconstruct_chain(parent_map, cur_id, f"{parent_map[cur_id][1]} → missing:{p_id}")
            if opt is None or opt.state != "chosen":
                opt_st = opt.state if opt is not None else "missing"
                parts: list[str] = [f"{p_id}[{opt_key}:{opt_st}]", parent_map[cur_id][1]]
                anc = parent_map[cur_id][0]
                while anc is not None:
                    parts.append(parent_map[anc][1])
                    anc = parent_map[anc][0]
                parts.reverse()
                return " ← ".join(parts)
            if p_node.validity == "out" and p_id not in parent_map:
                parent_map[p_id] = (cur_id, f"{p_id}[{opt_key}]")
                queue.append(p_id)

        # 2. Check confirmed depends edges
        next_ids = sorted(
            dst
            for dst in state.confirmed_depends_adj.get(cur_id, ())
            if dst in state.nodes and state.nodes[dst].validity == "out"
        )
        for nxt in next_ids:
            if nxt not in parent_map:
                parent_map[nxt] = (cur_id, nxt)
                queue.append(nxt)
    return f"{start_id}(out)"


_TRANSCRIPT_ROLES = frozenset({"user", "assistant", "system"})


def _extract_transcript_text(obj: dict[str, Any], path_str: str, line_no: int) -> str:
    """Extract plain text from a normalized transcript line ('text' or 'content' string / segment list)."""
    has_text = "text" in obj
    has_content = "content" in obj
    if not has_text and not has_content:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.transcript_invalid",
            path=path_str,
            line_no=line_no,
            detail="missing 'text' or 'content'",
        )
    parts: list[str] = []
    if has_text and obj["text"] is not None:
        if not isinstance(obj["text"], str):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.transcript_invalid",
                path=path_str,
                line_no=line_no,
                detail="'text' must be a string",
            )
        parts.append(obj["text"])
    if has_content and obj["content"] is not None:
        content = obj["content"]
        if isinstance(content, str):
            parts.append(content)
        elif isinstance(content, list):
            for item in content:
                if not isinstance(item, dict):
                    raise BusinessError(
                        "VALIDATION_ERROR",
                        "err.transcript_invalid",
                        path=path_str,
                        line_no=line_no,
                        detail="'content' list entries must be JSON objects",
                    )
                if "text" in item and item["text"] is not None:
                    if not isinstance(item["text"], str):
                        raise BusinessError(
                            "VALIDATION_ERROR",
                            "err.transcript_invalid",
                            path=path_str,
                            line_no=line_no,
                            detail="segment 'text' must be a string",
                        )
                    parts.append(item["text"])
        else:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.transcript_invalid",
                path=path_str,
                line_no=line_no,
                detail="'content' must be a string or list of segment objects",
            )
    return normalize_whitespace(" ".join(parts))


def load_transcript_user_messages(transcript_paths: Sequence[Path]) -> list[str]:
    """Load whitespace-normalized role='user' message texts from normalized JSONL transcript files."""
    user_messages: list[str] = []
    for tpath in transcript_paths:
        if not tpath.is_file():
            raise UsageError("FILE_NOT_FOUND", "err.file_not_found", path=str(tpath))
        try:
            raw_text = tpath.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            raise UsageError("INVALID_ARGS", "err.invalid_args", detail=f"{tpath}: {exc}") from exc

        path_str = str(tpath)
        for line_no, raw_line in enumerate(raw_text.splitlines(), start=1):
            if not raw_line.strip():
                continue
            try:
                obj = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                raise BusinessError(
                    "INVALID_JSON",
                    "err.invalid_json",
                    detail=f"{path_str}:{line_no}: {exc}",
                ) from exc
            if not isinstance(obj, dict):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.transcript_invalid",
                    path=path_str,
                    line_no=line_no,
                    detail="line must be a JSON object",
                )
            role = obj.get("role")
            if not isinstance(role, str) or role not in _TRANSCRIPT_ROLES:
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.transcript_invalid",
                    path=path_str,
                    line_no=line_no,
                    detail="role must be one of user, assistant, system",
                )
            extracted = _extract_transcript_text(obj, path_str, line_no)
            if role == "user" and extracted:
                user_messages.append(extracted)
    return user_messages


def run_check(
    project_root: Path,
    *,
    now_iso: str | None = None,
    transcript_paths: Sequence[Path] | None = None,
) -> dict[str, Any]:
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

    load_config(data_dir)
    state, replay_issues = load_graph_state_from_log(data_dir, collect_sensitive=True)
    issues: list[ReplayIssue] = list(replay_issues)

    # ERROR: confirmed depends + confirmed under cycles
    for cycle in find_confirmed_dependency_cycles(state):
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
    for (_src, etype, _dst, _opt), edge in sorted(state.edges.items()):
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
                issues.append(
                    ReplayIssue(
                        severity="ERROR",
                        code="ACTIVE_CONFLICT",
                        msg_key="err.conflict",
                        params={"src": edge.src, "dst": edge.dst},
                        subject=edge.canonical_id,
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

    # WARN: needs_review
    for nid, node in sorted(state.nodes.items()):
        if node.needs_review:
            issues.append(
                ReplayIssue(
                    severity="WARN",
                    code="NEEDS_REVIEW",
                    msg_key="warn.needs_review",
                    params={"node_id": nid},
                    subject=nid,
                )
            )

    # WARN: review_due
    for nid, node in sorted(state.nodes.items()):
        if not node.deprecated and node.review_after is not None:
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
    for (_src, etype, _dst, _opt), edge in sorted(state.edges.items()):
        if edge.reopened_without_reason:
            issues.append(
                ReplayIssue(
                    severity="WARN",
                    code="REOPEN_WITHOUT_REASON",
                    msg_key="warn.reopen_without_reason",
                    params={"src": edge.src, "edge_type": etype, "dst": edge.dst},
                    subject=edge.canonical_id,
                )
            )
        if edge.state in ("proposed", "investigating"):
            issues.append(
                ReplayIssue(
                    severity="WARN",
                    code="UNRESOLVED_EDGE",
                    msg_key="warn.unresolved_edge",
                    params={
                        "src": edge.src,
                        "edge_type": etype,
                        "dst": edge.dst,
                        "state": edge.state,
                    },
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

    # WARN: QUOTE_NOT_FOUND when source.ref is a repo-relative file path
    for ev_id, subj, skind, quote, conf_quote, ref_path in state.quote_source_events:
        if is_repo_relative_ref(project_root, ref_path):
            if not (skind in ("conversation_summary", "derivation", "evidence") and quote is None):
                ok_quote, matches = check_quote_in_repo_file(project_root, ref_path, quote)
                if not ok_quote:
                    issues.append(
                        ReplayIssue(
                            severity="WARN",
                            code="QUOTE_NOT_FOUND",
                            msg_key="warn.quote_not_found",
                            params={"event_id": ev_id, "ref": ref_path, "matches": matches},
                            event_id=ev_id,
                            subject=subj,
                        )
                    )
            if conf_quote is not None and conf_quote != quote:
                ok_conf, conf_matches = check_quote_in_repo_file(project_root, ref_path, conf_quote)
                if not ok_conf:
                    issues.append(
                        ReplayIssue(
                            severity="WARN",
                            code="QUOTE_NOT_FOUND",
                            msg_key="warn.confirmation_quote_not_found",
                            params={"event_id": ev_id, "ref": ref_path, "matches": conf_matches},
                            event_id=ev_id,
                            subject=subj,
                        )
                    )

    # WARN: QUOTE_REUSED when same normalized confirmation.quote spans >=3 events and >=2 subjects
    reused_clusters = [
        (entries[0][0], norm_cq, entries)
        for norm_cq, entries in state.confirmation_quote_uses.items()
        if len(entries) >= 3 and len({subj for _, subj in entries}) >= 2
    ]
    for _first_ev_id, _norm_cq, entries in sorted(reused_clusters):
        ev_ids = [eid for eid, _ in entries]
        subjects = {subj for _, subj in entries}
        issues.append(
            ReplayIssue(
                severity="WARN",
                code="QUOTE_REUSED",
                msg_key="warn.quote_reused",
                params={
                    "event_count": len(ev_ids),
                    "subject_count": len(subjects),
                    "event_ids": ", ".join(ev_ids[:3]),
                },
            )
        )

    # WARN: AI human_utterance events missing source.confirmation (legacy events)
    for ev_id in state.no_confirmation_events:
        issues.append(
            ReplayIssue(
                severity="WARN",
                code="NO_CONFIRMATION",
                msg_key="warn.no_confirmation",
                params={"event_id": ev_id},
                event_id=ev_id,
            )
        )

    # WARN: testimony evidence missing basis or certainty (legacy events)
    for ev_id in state.testimony_no_basis_events:
        issues.append(
            ReplayIssue(
                severity="WARN",
                code="TESTIMONY_NO_BASIS",
                msg_key="warn.testimony_no_basis",
                params={"event_id": ev_id},
                event_id=ev_id,
            )
        )

    # WARN: hearsay_only facts (all active supports evidence is told_by testimony)
    for nid, node in sorted(state.nodes.items()):
        if node.hearsay_only:
            issues.append(
                ReplayIssue(
                    severity="WARN",
                    code="HEARSAY_ONLY",
                    msg_key="warn.hearsay_only",
                    params={"node_id": nid},
                    subject=nid,
                )
            )

    # WARN: decision nodes blocked by open question(s)
    for nid, node in sorted(state.nodes.items()):
        if node.kind == "decision" and node.blocked_by_open_question:
            issues.append(
                ReplayIssue(
                    severity="WARN",
                    code="OPEN_QUESTION_BLOCKS",
                    msg_key="warn.open_question_blocks",
                    params={
                        "node_id": nid,
                        "questions": ", ".join(node.blocked_by_open_question),
                    },
                    subject=nid,
                )
            )

    # WARN: QUOTE_NOT_IN_TRANSCRIPT when --transcript is provided
    if transcript_paths:
        user_messages = load_transcript_user_messages(transcript_paths)
        for ev_id, raw_sq, raw_cq in state.ai_human_utterance_events:
            norm_sq = normalize_whitespace(raw_sq) if isinstance(raw_sq, str) else ""
            norm_cq = normalize_whitespace(raw_cq) if isinstance(raw_cq, str) else ""
            sq_ok = bool(norm_sq) and any(norm_sq in umsg for umsg in user_messages)
            cq_ok = True if not norm_cq else any(norm_cq in umsg for umsg in user_messages)
            if not (sq_ok and cq_ok):
                issues.append(
                    ReplayIssue(
                        severity="WARN",
                        code="QUOTE_NOT_IN_TRANSCRIPT",
                        msg_key="warn.quote_not_in_transcript",
                        params={"event_id": ev_id},
                        event_id=ev_id,
                    )
                )

    # WARN: SENSITIVE_PATTERN in existing logs (only event_id and pattern name; never echo secret content)
    for ev_id, pat_name in state.sensitive_pattern_hits:
        issues.append(
            ReplayIssue(
                severity="WARN",
                code="SENSITIVE_PATTERN",
                msg_key="warn.sensitive_pattern",
                params={"event_id": ev_id, "pattern": pat_name},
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
