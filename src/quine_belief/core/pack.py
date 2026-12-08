"""Read-only, deterministic session handoff context pack generator (quine pack)."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from quine_belief import CLI_SCHEMA_VERSION, __version__
from quine_belief.core.check import run_check
from quine_belief.core.errors import BusinessError, UsageError
from quine_belief.core.events import iter_event_files, iter_events_sorted, parse_date_or_iso_utc
from quine_belief.core.graph import _is_review_due
from quine_belief.core.models import GraphState, ReplayIssue
from quine_belief.core.store import get_data_dir, load_graph_state_from_log, require_initialized_data_dir
from quine_belief.i18n import t

_ID_SORT_RE = re.compile(r"^([A-Za-z_-]+)(\d+)(.*)$")
_HISTORICAL_PROVENANCE_WARN_CODES = frozenset(
    {"CONVERSATION_SUMMARY_SOURCE", "TESTIMONY_NO_BASIS", "NO_CONFIRMATION"}
)
_SECTION_KEYS = (
    "goals",
    "decisions",
    "open_questions",
    "todos",
    "conclusions",
    "active_conjectures",
    "refuted",
    "referenced_nodes",
)
_UNRESOLVED_EDGE_SHOWN_LIMIT = 10
MAX_QUOTE_DISPLAY_CHARS = 120
_EMPTY_EPOCH_SENTINEL = "1970-01-01T00:00:00.000Z"


def _natural_id_key(node_id: str) -> tuple[int, str, int, str]:
    m = _ID_SORT_RE.match(node_id)
    if m:
        return (0, m.group(1), int(m.group(2)), m.group(3))
    return (1, node_id, 0, "")


def _project_name(project_root: Path) -> str:
    resolved = project_root.resolve()
    return resolved.name or str(resolved)


def _compute_events_sha256(data_dir: Path) -> str:
    """Compute a deterministic SHA-256 over sorted event log filenames and raw bytes."""
    files = iter_event_files(data_dir)
    if not files:
        return hashlib.sha256(b"").hexdigest()
    hasher = hashlib.sha256()
    for path in files:
        raw = path.read_bytes()
        name_bytes = path.name.encode("utf-8")
        hasher.update(f"{len(name_bytes)}:".encode("ascii") + name_bytes + b"\x00")
        hasher.update(f"{len(raw)}:".encode("ascii") + raw + b"\x00")
    return hasher.hexdigest()


def _format_actor(actor: Any) -> str:
    if not isinstance(actor, dict):
        return "unknown"
    atype = str(actor.get("type") or "unknown")
    aid = str(actor.get("id") or "unspecified")
    model = actor.get("model")
    if isinstance(model, str) and model.strip():
        return f"{atype}:{aid} ({model.strip()})"
    return f"{atype}:{aid}"


def _truncate_quote(raw_quote: str, lang: str) -> tuple[str, bool]:
    single_line = " ".join(raw_quote.splitlines()).strip()
    if len(single_line) <= MAX_QUOTE_DISPLAY_CHARS:
        return single_line, False
    marker = "...[已截断]" if lang == "zh" else "...[truncated]"
    return single_line[:MAX_QUOTE_DISPLAY_CHARS] + marker, True


def _normalize_source_obj(raw_source: Any, lang: str) -> dict[str, Any]:
    if not isinstance(raw_source, dict):
        return {"kind": "unknown"}
    kind = str(raw_source.get("kind") or "unknown")
    out: dict[str, Any] = {"kind": kind}

    raw_quote = raw_source.get("quote")
    if isinstance(raw_quote, str) and raw_quote != "":
        q_text, q_trunc = _truncate_quote(raw_quote, lang)
        out["quote"] = q_text
        if q_trunc:
            out["quote_truncated"] = True

    conf = raw_source.get("confirmation")
    if isinstance(conf, dict):
        if conf.get("same_as_quote") is True:
            out["same_as_quote"] = True
        cq = conf.get("quote")
        if isinstance(cq, str) and cq != "":
            cq_text, cq_trunc = _truncate_quote(cq, lang)
            out["confirmation_quote"] = cq_text
            if cq_trunc:
                out["confirmation_quote_truncated"] = True

    ref = raw_source.get("ref")
    if isinstance(ref, str) and ref != "":
        out["ref"] = ref

    rationale = raw_source.get("rationale")
    if isinstance(rationale, str) and rationale != "":
        out["rationale"] = rationale

    return out


def _extract_provenance_maps(
    data_dir: Path, lang: str
) -> tuple[
    dict[str, dict[str, Any]],
    dict[tuple[str, str, str, str], dict[str, Any]],
    dict[str, dict[str, Any]],
]:
    """Read sorted event log once (read-only) to build deterministic node/edge/event provenance maps."""
    issues: list[ReplayIssue] = []
    node_sources: dict[str, dict[str, Any]] = {}
    edge_sources: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    event_meta: dict[str, dict[str, Any]] = {}

    for _, _, ev in iter_events_sorted(data_dir, issues):
        ev_id = str(ev.get("id") or "")
        ev_type = str(ev.get("type") or "")
        subj = str(ev.get("subject") or "")
        src_norm = _normalize_source_obj(ev.get("source"), lang)
        actor_str = _format_actor(ev.get("actor"))
        if ev_id:
            event_meta[ev_id] = {"actor": actor_str, "source": src_norm, "type": ev_type, "subject": subj}

        if ev_type in ("node.created", "node.revised") and subj:
            # node.revised overrides earlier node.created as latest statement source
            node_sources[subj] = src_norm
        elif ev_type in ("edge.proposed", "edge.resolved"):
            pl = ev.get("payload")
            if isinstance(pl, dict):
                edge = pl.get("edge")
                if isinstance(edge, dict):
                    ekey = (
                        str(edge.get("src") or ""),
                        str(edge.get("type") or ""),
                        str(edge.get("dst") or ""),
                        str(edge.get("option") or ""),
                    )
                    edge_sources[ekey] = src_norm

    return node_sources, edge_sources, event_meta


def _format_source_md(src: dict[str, Any], lang: str, *, label: str | None = None) -> str:
    kind = str(src.get("kind") or "unknown")
    parts: list[str] = [f"kind={kind}"]
    if isinstance(src.get("quote"), str):
        parts.append(f'quote="{src["quote"]}"')
    if src.get("same_as_quote") is True:
        parts.append("confirmation=same_as_quote")
    elif isinstance(src.get("confirmation_quote"), str):
        parts.append(f'confirmation="{src["confirmation_quote"]}"')
    if isinstance(src.get("ref"), str):
        parts.append(f'ref="{src["ref"]}"')
    if isinstance(src.get("rationale"), str):
        parts.append(f'rationale="{src["rationale"]}"')
    lbl = label if label is not None else ("来源" if lang == "zh" else "source")
    return f"[{lbl}: {' | '.join(parts)}]"


def _md_code_span(text: str) -> str:
    """Wrap text in a Markdown inline code span safely even if backticks appear."""
    fence = "``" if "`" in text else "`"
    pad = " " if text.startswith("`") or text.endswith("`") else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def _new_session_notice(lang: str) -> dict[str, Any]:
    if lang == "zh":
        return {
            "rules": [
                "人工闸门事件（确认/否决依赖或 under 边、定义或修改选项、废弃/重申节点、修订决策 statement/scope、testimony 证据、变更 kind、关闭或放弃问题）须先呈示可读摘要并经人在本轮明确确认后写入。",
                "所有写入须先执行 `quine apply` 只读预览并展示摘要与 `digest`，经人确认后再带 `--commit --expect-digest <digest>` 提交；不得手写或直接编辑事件日志。",
                "严禁编造、改写或复用人类 `source.quote` 与 `source.confirmation.quote`；转述、总结、派生与委托必须如实标注，绝不将转述写成作者直接说出。",
                "不确定语气记为猜想（`conjecture` 并写明 `falsifier`），不知道的缺口记为未决问题（`question` 并链接被阻塞决策）；AI 承担全部动手执行工作（规则 24）。",
            ],
            "instruction": "读完后先复述要点，再继续工作。",
        }
    return {
        "rules": [
            "Human-gated events (resolving depends/under edges, defining/setting options, deprecating/reaffirming nodes, revising decision statement/scope, testimony evidence, changing kind, answering/dropping questions) require presenting a readable summary and receiving explicit human confirmation in the current turn before writing.",
            "All writes must run read-only `quine apply` preview first, present the summary and `digest`, and commit only via `--commit --expect-digest <digest>` after confirmation; never hand-edit event logs.",
            "Never fabricate, alter, or reuse human `source.quote` or `source.confirmation.quote`; annotate relayed, summarized, derived, and delegated sources truthfully, never presenting a relay as direct speech.",
            "Record uncertain/hedged statements as `conjecture` (with a `falsifier`) and unknowns as `question` (linked to blocked decisions); AI executes all hands-on work (Rule 24).",
        ],
        "instruction": "After reading this pack, restate the key points first before continuing work.",
    }


def _collect_node_badges(
    node: Any,
    check_now_str: str,
    *,
    has_scope_conflict: bool = False,
) -> list[str]:
    badges: list[str] = []
    if node.conflict:
        badges.append("conflict")
    if node.needs_review:
        badges.append("needs_review")
    if node.blocked_by_open_question:
        badges.append(f"blocked:{','.join(node.blocked_by_open_question)}")
    if _is_review_due(node.review_after, check_now_str) and not node.deprecated:
        badges.append("review_due")
    if node.delegated:
        badges.append("delegated")
    if node.hearsay_only:
        badges.append("hearsay_only")
    if has_scope_conflict:
        badges.append("scope_conflict")
    return badges


def _render_badges_md(badges: list[str], lang: str) -> str:
    if not badges:
        return ""
    if lang != "zh":
        return " " + " ".join(f"[{b}]" for b in badges)
    mapped: list[str] = []
    for b in badges:
        if b == "conflict":
            mapped.append("冲突")
        elif b == "needs_review":
            mapped.append("需复核")
        elif b.startswith("blocked:"):
            mapped.append(f"被问题阻塞:{b.split(':', 1)[1]}")
        elif b == "review_due":
            mapped.append("到期复核")
        elif b == "delegated":
            mapped.append("已委托")
        elif b == "hearsay_only":
            mapped.append("仅转述")
        elif b == "scope_conflict":
            mapped.append("作用域冲突")
        else:
            mapped.append(b)
    return " " + " ".join(f"[{m}]" for m in mapped)


def _format_issue_text(iss: ReplayIssue, lang: str) -> str:
    return t(iss.msg_key, lang, **iss.params)


def _collect_all_sections(
    *,
    state: GraphState,
    check_res: dict[str, Any],
    check_now_str: str,
    node_sources: dict[str, dict[str, Any]],
    edge_sources: dict[tuple[str, str, str, str], dict[str, Any]],
    event_meta: dict[str, dict[str, Any]],
    lang: str,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    ordered_nodes = sorted(state.nodes.values(), key=lambda n: _natural_id_key(n.id))

    # 2. Goals
    goals: list[dict[str, Any]] = []
    for n in ordered_nodes:
        if n.kind == "goal" and n.validity == "in" and not n.deprecated:
            badges = _collect_node_badges(n, check_now_str)
            goals.append(
                {
                    "id": n.id,
                    "statement": n.statement,
                    "badges": badges,
                    "conflict": n.conflict,
                    "needs_review": n.needs_review,
                    "review_due": _is_review_due(n.review_after, check_now_str),
                    "source": node_sources.get(n.id, {"kind": "unknown"}),
                }
            )

    # 3. Active Decisions (strictly kind=='decision', validity=='in', not deprecated)
    decisions: list[dict[str, Any]] = []
    for n in ordered_nodes:
        if n.kind == "decision" and n.validity == "in" and not n.deprecated:
            badges = _collect_node_badges(n, check_now_str)
            opts_map = state.options.get(n.id, {})
            options_list = [
                {"key": opt.key, "state": opt.state}
                for opt in sorted(opts_map.values(), key=lambda o: o.key)
            ]
            decisions.append(
                {
                    "id": n.id,
                    "statement": n.statement,
                    "badges": badges,
                    "conflict": n.conflict,
                    "needs_review": n.needs_review,
                    "blocked_by_open_question": list(n.blocked_by_open_question),
                    "review_due": _is_review_due(n.review_after, check_now_str),
                    "delegated": n.delegated,
                    "options": options_list,
                    "source": node_sources.get(n.id, {"kind": "unknown"}),
                }
            )

    # 4. Open Questions
    open_questions: list[dict[str, Any]] = []
    for n in ordered_nodes:
        if n.kind == "question" and n.question_status == "open" and n.validity == "in" and not n.deprecated:
            blocked_decs = sorted(
                (
                    src
                    for src in state.confirmed_depends_rev.get(n.id, ())
                    if (sn := state.nodes.get(src)) is not None and sn.kind == "decision"
                ),
                key=_natural_id_key,
            )
            open_questions.append(
                {
                    "id": n.id,
                    "statement": n.statement,
                    "why_it_matters": n.why_it_matters,
                    "blocked_decisions": blocked_decs,
                    "badges": _collect_node_badges(n, check_now_str),
                    "source": node_sources.get(n.id, {"kind": "unknown"}),
                }
            )

    # 5. Derived Action Items (Todos), sorted strictly by severity tier 1 -> 5
    todos: list[dict[str, Any]] = []

    def _source_for_issue(iss: ReplayIssue) -> dict[str, Any]:
        if iss.event_id and iss.event_id in event_meta:
            return event_meta[iss.event_id]["source"]
        if iss.subject and iss.subject in node_sources:
            return node_sources[iss.subject]
        if iss.subject:
            # Canonical edge subject like A->type->B or A->under->B[opt]
            for ekey, esrc in edge_sources.items():
                s, etype, d, opt = ekey
                canon = f"{s}->under->{d}[{opt}]" if etype == "under" else f"{s}->{etype}->{d}"
                if canon == iss.subject:
                    return esrc
        return {"kind": "derivation", "ref": "derived from check"}

    # Tier 1: Blocking ERRORs from check_res
    for iss in check_res["errors"]:
        todos.append(
            {
                "priority": 1,
                "severity": "ERROR",
                "code": iss.code,
                "id": iss.subject or iss.event_id or iss.code,
                "message": _format_issue_text(iss, lang),
                "details": dict(iss.params),
                "source": _source_for_issue(iss),
            }
        )

    # Tier 2: Risks & Review WARNs (excluding historical provenance, OPEN_QUESTION_BLOCKS, UNRESOLVED_EDGE)
    excluded_warn_codes = _HISTORICAL_PROVENANCE_WARN_CODES | {"OPEN_QUESTION_BLOCKS", "UNRESOLVED_EDGE"}
    for iss in check_res["warnings"]:
        if iss.code in excluded_warn_codes:
            continue
        todos.append(
            {
                "priority": 2,
                "severity": "WARN",
                "code": iss.code,
                "id": iss.subject or iss.event_id or iss.code,
                "message": _format_issue_text(iss, lang),
                "details": dict(iss.params),
                "source": _source_for_issue(iss),
            }
        )

    # Tier 2 (also derived from state): Open defeaters on non-deprecated nodes
    for df in sorted(state.defeaters.values(), key=lambda x: (_natural_id_key(x.node_id), x.defeater_id)):
        parent_node = state.nodes.get(df.node_id)
        if df.status != "resolved" and parent_node is not None and not parent_node.deprecated:
            meta = event_meta.get(df.raised_event_id)
            df_src = meta["source"] if meta else node_sources.get(df.node_id, {"kind": "unknown"})
            msg = (
                f"节点 '{df.node_id}' 存在未关闭反驳项 '{df.defeater_id}'：{df.statement}"
                if lang == "zh"
                else f"Node '{df.node_id}' has open defeater '{df.defeater_id}': {df.statement}"
            )
            todos.append(
                {
                    "priority": 2,
                    "severity": "WARN",
                    "code": "OPEN_DEFEATER",
                    "id": df.node_id,
                    "message": msg,
                    "details": {"node_id": df.node_id, "defeater_id": df.defeater_id, "statement": df.statement},
                    "source": df_src,
                }
            )

    # Tier 3: Decisions blocked by open questions
    for iss in check_res["warnings"]:
        if iss.code == "OPEN_QUESTION_BLOCKS":
            todos.append(
                {
                    "priority": 3,
                    "severity": "WARN",
                    "code": "OPEN_QUESTION_BLOCKS",
                    "id": iss.subject or iss.code,
                    "message": _format_issue_text(iss, lang),
                    "details": dict(iss.params),
                    "source": _source_for_issue(iss),
                }
            )

    # Tier 4: Supported/verified conjectures that are candidates for promote -> fact
    for n in ordered_nodes:
        if (
            n.kind == "conjecture"
            and n.validity == "in"
            and not n.deprecated
            and n.confidence in ("supported", "verified")
        ):
            supp_kinds = sorted(
                {
                    state.evidence[eid].kind
                    for eid in state.node_evidence.get(n.id, [])
                    if not state.evidence[eid].retracted
                    and not state.evidence[eid].scope_conflict
                    and state.evidence[eid].result == "supports"
                }
            )
            ev_s = ", ".join(supp_kinds) if supp_kinds else "-"
            msg = (
                f"猜想 '{n.id}'（{n.confidence}，证据=[{ev_s}]）可核查是否升级（promote）为事实：{n.statement}"
                if lang == "zh"
                else f"Conjecture '{n.id}' ({n.confidence}, evidence=[{ev_s}]) may be promoted to fact: {n.statement}"
            )
            todos.append(
                {
                    "priority": 4,
                    "severity": "DERIVED",
                    "code": "PROMOTABLE_CONJECTURE",
                    "id": n.id,
                    "message": msg,
                    "details": {"confidence": n.confidence, "evidence_kinds": supp_kinds},
                    "source": node_sources.get(n.id, {"kind": "unknown"}),
                }
            )

    # Tier 5: Unresolved edges (proposed / investigating), top 10 shown individually + full summary
    unresolved_edges = sorted(
        (e for e in state.edges.values() if e.state in ("proposed", "investigating")),
        key=lambda e: (_natural_id_key(e.src), e.type, _natural_id_key(e.dst), e.option),
    )
    by_type = dict(sorted(Counter(e.type for e in unresolved_edges).items()))
    shown_edges = unresolved_edges[:_UNRESOLVED_EDGE_SHOWN_LIMIT]
    for e in shown_edges:
        arrow_lbl = (
            f"{e.src} -[{e.type}:{e.state}]-> {e.dst}[{e.option}]"
            if e.type == "under"
            else f"{e.src} -[{e.type}:{e.state}]-> {e.dst}"
        )
        rat_s = f"：{e.rationale}" if (lang == "zh" and e.rationale) else (f": {e.rationale}" if e.rationale else "")
        todos.append(
            {
                "priority": 5,
                "severity": "WARN",
                "code": "UNRESOLVED_EDGE",
                "id": e.canonical_id,
                "message": f"{arrow_lbl}{rat_s}",
                "details": {
                    "src": e.src,
                    "type": e.type,
                    "dst": e.dst,
                    "option": e.option,
                    "state": e.state,
                    "rationale": e.rationale,
                },
                "source": edge_sources.get(e.key, {"kind": "unknown"}),
            }
        )

    unresolved_edges_summary = {
        "total": len(unresolved_edges),
        "by_type": by_type,
        "shown": len(shown_edges),
        "remaining": max(0, len(unresolved_edges) - len(shown_edges)),
        "inspect_command": "quine check --verbose",
    }

    # 6. Conclusions (strictly kind=='fact', validity=='in', not deprecated, verified/supported)
    def _badges_and_evidence(node: Any) -> tuple[list[str], list[Any]]:
        ev_list = [
            state.evidence[eid]
            for eid in state.node_evidence.get(node.id, [])
            if not state.evidence[eid].retracted
        ]
        badges = _collect_node_badges(
            node,
            check_now_str,
            has_scope_conflict=any(e.scope_conflict for e in ev_list),
        )
        return badges, ev_list

    conclusions: list[dict[str, Any]] = []
    for n in ordered_nodes:
        if (
            n.kind == "fact"
            and n.validity == "in"
            and not n.deprecated
            and n.confidence in ("verified", "supported")
        ):
            badges, ev_list = _badges_and_evidence(n)
            supp_kinds = sorted(
                {e.kind for e in ev_list if not e.scope_conflict and e.result == "supports"}
            )
            conclusions.append(
                {
                    "id": n.id,
                    "confidence": n.confidence,
                    "evidence_kinds": supp_kinds,
                    "badges": badges,
                    "statement": n.statement,
                    "source": node_sources.get(n.id, {"kind": "unknown"}),
                }
            )

    # 7. Active Conjectures (kind == 'conjecture', validity == 'in', non-deprecated, non-refuted)
    active_conjectures: list[dict[str, Any]] = []
    for n in ordered_nodes:
        if (
            n.kind == "conjecture"
            and n.validity == "in"
            and not n.deprecated
            and n.confidence != "refuted"
        ):
            badges, _ = _badges_and_evidence(n)
            active_conjectures.append(
                {
                    "id": n.id,
                    "confidence": n.confidence,
                    "badges": badges,
                    "statement": n.statement,
                    "falsifier": n.falsifier,
                    "source": node_sources.get(n.id, {"kind": "unknown"}),
                }
            )

    # 8. Refuted Hypotheses (confidence == 'refuted')
    refuted: list[dict[str, Any]] = []
    for n in ordered_nodes:
        if n.confidence != "refuted":
            continue
        refuted_by: list[dict[str, Any]] = []
        for eid in state.node_evidence.get(n.id, []):
            ev = state.evidence[eid]
            if not ev.retracted and ev.result == "refutes":
                meta = event_meta.get(ev.event_id)
                refuted_by.append(
                    {
                        "kind": "evidence",
                        "evidence_id": ev.evidence_id,
                        "evidence_kind": ev.kind,
                        "method": ev.method,
                        "actor": meta["actor"] if meta else "unknown",
                        "source": meta["source"] if meta else {"kind": "evidence"},
                    }
                )
        for did in state.node_defeaters.get(n.id, []):
            df = state.defeaters[did]
            if df.resolution == "accepted":
                ev_lookup = df.resolved_event_id or df.raised_event_id
                meta = event_meta.get(ev_lookup)
                refuted_by.append(
                    {
                        "kind": "defeater",
                        "defeater_id": df.defeater_id,
                        "statement": df.statement,
                        "resolution_note": df.resolution_note,
                        "actor": meta["actor"] if meta else "unknown",
                        "source": meta["source"] if meta else {"kind": "unknown"},
                    }
                )
        refuted.append(
            {
                "id": n.id,
                "kind": n.kind,
                "deprecated": n.deprecated,
                "statement": n.statement,
                "refuted_by": refuted_by,
                "source": node_sources.get(n.id, {"kind": "unknown"}),
            }
        )

    sections = {
        "goals": goals,
        "decisions": decisions,
        "open_questions": open_questions,
        "todos": todos,
        "conclusions": conclusions,
        "active_conjectures": active_conjectures,
        "refuted": refuted,
    }
    listed_ids = _collect_listed_node_ids(sections)
    sections["referenced_nodes"] = _extract_unlisted_node_refs(state, sections, listed_ids)
    return sections, unresolved_edges_summary


def _collect_listed_node_ids(sections: dict[str, list[dict[str, Any]]]) -> set[str]:
    """Return node IDs already represented with statements in primary pack layers."""
    listed: set[str] = set()
    for sec in ("goals", "decisions", "open_questions", "conclusions", "active_conjectures", "refuted"):
        for item in sections[sec]:
            listed.add(item["id"])
    for item in sections["todos"]:
        if item.get("code") == "PROMOTABLE_CONJECTURE":
            listed.add(item["id"])
    return listed


def _extract_unlisted_node_refs(
    state: GraphState,
    sections: dict[str, list[dict[str, Any]]],
    listed_ids: set[str],
) -> list[dict[str, Any]]:
    """Collect unlisted nodes referenced across pack sections, sorted naturally."""
    candidate_ids = sorted(set(state.nodes.keys()) - listed_ids, key=len, reverse=True)
    if not candidate_ids:
        return []
    candidate_set = set(candidate_ids)
    id_pat = re.compile(
        r"(?<![A-Za-z0-9_])(" + "|".join(re.escape(nid) for nid in candidate_ids) + r")(?![A-Za-z0-9_])"
    )
    ref_ids: set[str] = set()

    def _scan_text(val: Any) -> None:
        if isinstance(val, str) and val:
            ref_ids.update(id_pat.findall(val))

    def _add_exact(val: Any) -> None:
        if isinstance(val, str) and val in candidate_set:
            ref_ids.add(val)

    for sec in ("goals", "conclusions"):
        for item in sections[sec]:
            _scan_text(item.get("statement"))

    for item in sections["active_conjectures"]:
        _scan_text(item.get("statement"))
        _scan_text(item.get("falsifier"))

    for item in sections["decisions"]:
        _scan_text(item.get("statement"))
        for bid in item.get("blocked_by_open_question", ()):
            _add_exact(bid)

    for item in sections["open_questions"]:
        _scan_text(item.get("statement"))
        _scan_text(item.get("why_it_matters"))
        for bid in item.get("blocked_decisions", ()):
            _add_exact(bid)

    for item in sections["todos"]:
        if item.get("code") != "PROMOTABLE_CONJECTURE":
            _add_exact(item.get("id"))
        _scan_text(item.get("message"))
        details = item.get("details")
        if isinstance(details, dict):
            for key in ("src", "dst", "node_id"):
                _add_exact(details.get(key))
            chain_val = details.get("chain")
            if isinstance(chain_val, str):
                _scan_text(chain_val)
            elif isinstance(chain_val, (list, tuple)):
                for part in chain_val:
                    _scan_text(part)
            for key in ("questions", "rationale", "statement"):
                _scan_text(details.get(key))

    for item in sections["refuted"]:
        _scan_text(item.get("statement"))
        for rb in item.get("refuted_by", ()):
            _scan_text(rb.get("statement"))
            _scan_text(rb.get("resolution_note"))

    return [
        {
            "id": state.nodes[nid].id,
            "kind": state.nodes[nid].kind,
            "validity": state.nodes[nid].validity,
            "deprecated": state.nodes[nid].deprecated,
            "statement": state.nodes[nid].statement,
        }
        for nid in sorted(ref_ids, key=_natural_id_key)
    ]


def _build_drop_sequence(sections: dict[str, list[dict[str, Any]]]) -> list[tuple[str, int]]:
    """Return exact (section, original_index) pairs from first-to-drop to last-to-drop."""
    drops: list[tuple[str, int]] = []

    # 0. referenced_nodes (tail backwards — dropped first)
    for idx in range(len(sections["referenced_nodes"]) - 1, -1, -1):
        drops.append(("referenced_nodes", idx))

    # 1. active_conjectures (tail backwards — unverified hypotheses dropped before settled conclusions)
    for idx in range(len(sections["active_conjectures"]) - 1, -1, -1):
        drops.append(("active_conjectures", idx))

    # 2. conclusions (tail backwards)
    for idx in range(len(sections["conclusions"]) - 1, -1, -1):
        drops.append(("conclusions", idx))

    # 3. refuted (tail backwards)
    for idx in range(len(sections["refuted"]) - 1, -1, -1):
        drops.append(("refuted", idx))

    # 4. todos non-blocking: first UNRESOLVED_EDGE, then WARN/DERIVED non-ERROR items (tail backwards)
    todos = sections["todos"]
    for idx in range(len(todos) - 1, -1, -1):
        if todos[idx]["code"] == "UNRESOLVED_EDGE":
            drops.append(("todos", idx))
    for idx in range(len(todos) - 1, -1, -1):
        if todos[idx]["code"] != "UNRESOLVED_EDGE" and todos[idx]["severity"] != "ERROR":
            drops.append(("todos", idx))

    # 5. todos blocking ERROR (tail backwards)
    for idx in range(len(todos) - 1, -1, -1):
        if todos[idx]["severity"] == "ERROR":
            drops.append(("todos", idx))

    # 6. decisions: normal first, then conflict/needs_review/blocked last (each tail backwards)
    decs = sections["decisions"]

    def _is_flagged_dec(d: dict[str, Any]) -> bool:
        return bool(d["conflict"] or d["needs_review"] or d["blocked_by_open_question"])

    for idx in range(len(decs) - 1, -1, -1):
        if not _is_flagged_dec(decs[idx]):
            drops.append(("decisions", idx))
    for idx in range(len(decs) - 1, -1, -1):
        if _is_flagged_dec(decs[idx]):
            drops.append(("decisions", idx))

    # 7. open_questions (tail backwards)
    for idx in range(len(sections["open_questions"]) - 1, -1, -1):
        drops.append(("open_questions", idx))

    # 8. goals (tail backwards)
    for idx in range(len(sections["goals"]) - 1, -1, -1):
        drops.append(("goals", idx))

    return drops


def _apply_drops(
    sections: dict[str, list[dict[str, Any]]],
    drop_seq: list[tuple[str, int]],
    k: int,
    base_unresolved_summary: dict[str, Any],
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int], dict[str, int], int, dict[str, Any]]:
    dropped_by_sec: dict[str, set[int]] = {s: set() for s in _SECTION_KEYS}
    for sec, idx in drop_seq[:k]:
        dropped_by_sec[sec].add(idx)

    kept: dict[str, list[dict[str, Any]]] = {}
    section_counts: dict[str, int] = {}
    truncated_by_section: dict[str, int] = {}
    for sec in _SECTION_KEYS:
        items = sections[sec]
        dropped_set = dropped_by_sec[sec]
        kept_items = [it for i, it in enumerate(items) if i not in dropped_set]
        kept[sec] = kept_items
        section_counts[sec] = len(kept_items)
        truncated_by_section[sec] = len(dropped_set)

    shown_edges = sum(1 for item in kept["todos"] if item["code"] == "UNRESOLVED_EDGE")
    total_edges = int(base_unresolved_summary["total"])
    unresolved_summary = {
        **base_unresolved_summary,
        "shown": shown_edges,
        "remaining": max(0, total_edges - shown_edges),
    }
    return kept, section_counts, truncated_by_section, k, unresolved_summary


def _format_counts_map(counts: dict[str, int], empty_label: str) -> str:
    if not counts:
        return empty_label
    return ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))


def _render_pack_markdown(
    *,
    lang: str,
    project: str,
    version: str,
    as_of: str | None,
    events_sha256: str,
    stats: dict[str, Any],
    hist_warn_count: int,
    notice: dict[str, Any],
    sections: dict[str, list[dict[str, Any]]],
    section_totals: dict[str, int],
    truncated_count: int,
    truncated_by_section: dict[str, int],
    unresolved_edges_summary: dict[str, Any],
) -> str:
    none_lbl = "无" if lang == "zh" else "none"
    as_of_lbl = as_of if as_of is not None else ("（无事件）" if lang == "zh" else "(none)")

    lines: list[str] = []
    if lang == "zh":
        lines.extend(
            [
                f"# Quine 上下文恢复包：{project}",
                "",
                "## 0. 新会话须知",
                "",
            ]
        )
    else:
        lines.extend(
            [
                f"# Quine Context Pack: {project}",
                "",
                "## 0. New-Session Notice",
                "",
            ]
        )
    for r in notice["rules"]:
        lines.append(f"- {r}")
    lines.append("")
    lines.append(f"**{notice['instruction']}**")
    lines.append("")

    # 1. Header
    bare_none_lbl = "无" if lang == "zh" else "none"
    err_map_s = _format_counts_map(stats["errors_by_code"], bare_none_lbl)
    warn_map_s = _format_counts_map(stats["warnings_by_code"], bare_none_lbl)
    if lang == "zh":
        lines.extend(
            [
                "## 1. 头部概览",
                "",
                f"- 项目名：`{project}` | Quine 版本：`{version}`",
                f"- 统计基准时间：`{as_of_lbl}`",
                f"- 事件日志摘要哈希：`{events_sha256}`",
                f"- 规模统计：节点 {stats['nodes']}、边 {stats['edges']}、事件 {stats['events']}",
                f"- 检查计数：错误 {stats['error_count']}（{err_map_s}）；警告 {stats['warning_count']}（{warn_map_s}）",
                "- 注：检查结果以统计基准时间为准，不是实时状态。",
                f"- 注：另有 {hist_warn_count} 条历史来源警告，用 `quine check --verbose` 查看。",
                "",
            ]
        )
    else:
        lines.extend(
            [
                "## 1. Header Summary",
                "",
                f"- Project: `{project}` | Quine version: `{version}`",
                f"- as_of (baseline time): `{as_of_lbl}`",
                f"- Event log SHA-256: `{events_sha256}`",
                f"- Counts: nodes={stats['nodes']}, edges={stats['edges']}, events={stats['events']}",
                f"- Check counts: errors={stats['error_count']} ({err_map_s}); warnings={stats['warning_count']} ({warn_map_s})",
                "- Note: Check results are evaluated as of `as_of` (baseline time), not live wall-clock time.",
                f"- Note: {hist_warn_count} additional historical provenance warning(s); run `quine check --verbose` to inspect.",
                "",
            ]
        )

    # 2. Goals
    title_2 = f"## 2. 目标（{len(sections['goals'])}/{section_totals['goals']}）" if lang == "zh" else f"## 2. Goals ({len(sections['goals'])}/{section_totals['goals']})"
    lines.extend([title_2, ""])
    if not sections["goals"]:
        lines.append(f"- {none_lbl}")
    else:
        for g in sections["goals"]:
            b_s = _render_badges_md(g["badges"], lang)
            src_s = _format_source_md(g["source"], lang)
            lines.append(f"- **{g['id']}**{b_s}: {g['statement']} {src_s}")
    lines.append("")

    # 3. Active Decisions
    title_3 = f"## 3. 有效决策（{len(sections['decisions'])}/{section_totals['decisions']}）" if lang == "zh" else f"## 3. Active Decisions ({len(sections['decisions'])}/{section_totals['decisions']})"
    lines.extend([title_3, ""])
    if not sections["decisions"]:
        lines.append(f"- {none_lbl}")
    else:
        for d in sections["decisions"]:
            b_s = _render_badges_md(d["badges"], lang)
            opt_s = ""
            if d["options"]:
                chosen_keys = [o["key"] for o in d["options"] if o["state"] == "chosen"]
                if chosen_keys:
                    opt_s = (
                        f" [选项: {', '.join(k + '=chosen' for k in chosen_keys)}]"
                        if lang == "zh"
                        else f" [options: {', '.join(k + '=chosen' for k in chosen_keys)}]"
                    )
                else:
                    opt_s = (
                        f" [选项: {', '.join(o['key'] + '=' + o['state'] for o in d['options'])}]"
                        if lang == "zh"
                        else f" [options: {', '.join(o['key'] + '=' + o['state'] for o in d['options'])}]"
                    )
            src_s = _format_source_md(d["source"], lang)
            lines.append(f"- **{d['id']}**{b_s}{opt_s}: {d['statement']} {src_s}")
    lines.append("")

    # 4. Open Questions
    title_4 = f"## 4. 未决问题（{len(sections['open_questions'])}/{section_totals['open_questions']}）" if lang == "zh" else f"## 4. Open Questions ({len(sections['open_questions'])}/{section_totals['open_questions']})"
    lines.extend([title_4, ""])
    if not sections["open_questions"]:
        lines.append(f"- {none_lbl}")
    else:
        for q in sections["open_questions"]:
            b_s = _render_badges_md(q["badges"], lang)
            blk_s = ""
            if q["blocked_decisions"]:
                blk_s = (
                    f"（阻塞决策：{', '.join(q['blocked_decisions'])}）"
                    if lang == "zh"
                    else f" (blocks decisions: {', '.join(q['blocked_decisions'])})"
                )
            why_s = f" | why_it_matters: {q['why_it_matters']}" if q.get("why_it_matters") else ""
            src_s = _format_source_md(q["source"], lang)
            lines.append(f"- **{q['id']}**{b_s}: {q['statement']}{why_s}{blk_s} {src_s}")
    lines.append("")

    # 5. Todos (derived)
    title_5 = f"## 5. 待办（{len(sections['todos'])}/{section_totals['todos']}）" if lang == "zh" else f"## 5. Todos ({len(sections['todos'])}/{section_totals['todos']})"
    lines.extend([title_5, ""])
    non_edge_todos = [it for it in sections["todos"] if it["code"] != "UNRESOLVED_EDGE"]
    edge_todos = [it for it in sections["todos"] if it["code"] == "UNRESOLVED_EDGE"]
    if not sections["todos"]:
        lines.append(f"- {none_lbl}")
    else:
        for it in non_edge_todos:
            src_s = _format_source_md(it["source"], lang)
            lines.append(f"- [{it['severity']}/{it['code']}] **{it['id']}**: {it['message']} {src_s}")
        if edge_todos:
            ue_tot = unresolved_edges_summary["total"]
            ue_by_type = _format_counts_map(unresolved_edges_summary["by_type"], none_lbl)
            ue_rem = unresolved_edges_summary["remaining"]
            cmd_hint = unresolved_edges_summary["inspect_command"]
            if lang == "zh":
                if ue_rem > 0:
                    lines.append(
                        f"- [WARN/UNRESOLVED_EDGE] 待确认边汇总：共 {ue_tot} 条（{ue_by_type}），以下列出 {len(edge_todos)} 条，其余 {ue_rem} 条用 `{cmd_hint}` 查看："
                    )
                else:
                    lines.append(
                        f"- [WARN/UNRESOLVED_EDGE] 待确认边汇总：共 {ue_tot} 条（{ue_by_type}）："
                    )
            else:
                if ue_rem > 0:
                    lines.append(
                        f"- [WARN/UNRESOLVED_EDGE] Unresolved edges summary: {ue_tot} total ({ue_by_type}), showing {len(edge_todos)}, remaining {ue_rem} via `{cmd_hint}`:"
                    )
                else:
                    lines.append(
                        f"- [WARN/UNRESOLVED_EDGE] Unresolved edges summary: {ue_tot} total ({ue_by_type}):"
                    )
            for it in edge_todos:
                src_s = _format_source_md(it["source"], lang)
                lines.append(f"  - **{it['id']}**: {it['message']} {src_s}")
    lines.append("")

    # 6. Conclusions (facts verified / supported)
    title_6 = f"## 6. 结论卡（{len(sections['conclusions'])}/{section_totals['conclusions']}）" if lang == "zh" else f"## 6. Conclusions ({len(sections['conclusions'])}/{section_totals['conclusions']})"
    lines.extend([title_6, ""])
    if not sections["conclusions"]:
        lines.append(f"- {none_lbl}")
    else:
        for c in sections["conclusions"]:
            ev_s = ", ".join(c["evidence_kinds"]) if c["evidence_kinds"] else "-"
            b_s = _render_badges_md(c["badges"], lang)
            src_s = _format_source_md(c["source"], lang)
            ev_lbl = "证据类型" if lang == "zh" else "evidence"
            lines.append(f"- **{c['id']}** [{c['confidence']} | {ev_lbl}: {ev_s}]{b_s}: {c['statement']} {src_s}")
    lines.append("")

    # 7. Active Conjectures
    title_7 = (
        f"## 7. 活跃猜想（{len(sections['active_conjectures'])}/{section_totals['active_conjectures']}）"
        if lang == "zh"
        else f"## 7. Active Conjectures ({len(sections['active_conjectures'])}/{section_totals['active_conjectures']})"
    )
    lines.extend([title_7, ""])
    if not sections["active_conjectures"]:
        lines.append(f"- {none_lbl}")
    else:
        fals_lbl = "证伪条件" if lang == "zh" else "falsifier"
        for cj in sections["active_conjectures"]:
            b_s = _render_badges_md(cj["badges"], lang)
            src_s = _format_source_md(cj["source"], lang)
            fals_val = cj["falsifier"] if cj.get("falsifier") else none_lbl
            lines.append(
                f"- **{cj['id']}** [{cj['confidence']}]{b_s}: {cj['statement']} | {fals_lbl}: {fals_val} {src_s}"
            )
    lines.append("")

    # 8. Refuted Hypotheses
    title_8 = f"## 8. 被推翻的假设（{len(sections['refuted'])}/{section_totals['refuted']}）" if lang == "zh" else f"## 8. Refuted Hypotheses ({len(sections['refuted'])}/{section_totals['refuted']})"
    lines.extend([title_8, ""])
    if not sections["refuted"]:
        lines.append(f"- {none_lbl}")
    else:
        ref_lbl = "推翻方" if lang == "zh" else "refuted_by"
        ref_src_lbl = "推翻方来源" if lang == "zh" else "refuter source"
        for rf in sections["refuted"]:
            dep_s = (" [已废弃]" if lang == "zh" else " [deprecated]") if rf["deprecated"] else ""
            src_s = _format_source_md(rf["source"], lang)
            refuter_parts: list[str] = []
            for rb in rf["refuted_by"]:
                rb_src_s = _format_source_md(rb["source"], lang, label=ref_src_lbl)
                if rb["kind"] == "evidence":
                    refuter_parts.append(
                        f"{rb['evidence_id']} [{rb['evidence_kind']} | actor={rb['actor']}] method={_md_code_span(str(rb['method']))} {rb_src_s}"
                    )
                else:
                    refuter_parts.append(
                        f"defeater {rb['defeater_id']} [actor={rb['actor']}]: {rb['statement']} {rb_src_s}"
                    )
            ref_joined = "; ".join(refuter_parts) if refuter_parts else none_lbl
            lines.append(f"- **{rf['id']}** ({rf['kind']}){dep_s}: {rf['statement']} {src_s} | {ref_lbl}: {ref_joined}")
    lines.append("")

    # 9. Referenced Nodes (mentioned in layers above but not listed in any layer)
    title_9 = (
        f"## 9. 引用节点（{len(sections['referenced_nodes'])}/{section_totals['referenced_nodes']}）"
        if lang == "zh"
        else f"## 9. Referenced Nodes ({len(sections['referenced_nodes'])}/{section_totals['referenced_nodes']})"
    )
    lines.extend([title_9, ""])
    if not sections["referenced_nodes"]:
        lines.append(f"- {none_lbl}")
    else:
        for ref in sections["referenced_nodes"]:
            stmt_line = re.sub(r"\s*\r?\n\s*", " ", str(ref["statement"])).strip()
            dep_s = (" [已废弃]" if lang == "zh" else " [deprecated]") if ref["deprecated"] else ""
            if lang == "zh":
                lines.append(
                    f"- 引用节点: **{ref['id']}** {stmt_line} ({ref['kind']}, {ref['validity']}){dep_s}"
                )
            else:
                lines.append(
                    f"- Referenced node: **{ref['id']}** {stmt_line} ({ref['kind']}, {ref['validity']}){dep_s}"
                )
    lines.append("")

    # 10. Truncation line ONLY when truncated_count > 0
    if truncated_count > 0:
        sec_names = (
            {
                "goals": "目标",
                "decisions": "有效决策",
                "open_questions": "未决问题",
                "todos": "待办",
                "conclusions": "结论卡",
                "active_conjectures": "活跃猜想",
                "refuted": "被推翻的假设",
                "referenced_nodes": "引用节点",
            }
            if lang == "zh"
            else {
                "goals": "goals",
                "decisions": "decisions",
                "open_questions": "open_questions",
                "todos": "todos",
                "conclusions": "conclusions",
                "active_conjectures": "active_conjectures",
                "refuted": "refuted",
                "referenced_nodes": "referenced_nodes",
            }
        )
        order_for_msg = (
            "referenced_nodes",
            "active_conjectures",
            "conclusions",
            "refuted",
            "todos",
            "decisions",
            "open_questions",
            "goals",
        )
        parts = [
            f"{sec_names[s]} {truncated_by_section[s]} {'条' if lang == 'zh' else ''}".strip()
            for s in order_for_msg
            if truncated_by_section.get(s, 0) > 0
        ]
        if lang == "zh":
            lines.append(f"已裁剪：{'、'.join(parts)}（共 {truncated_count} 条）")
        else:
            lines.append(f"Truncated: {', '.join(parts)} ({truncated_count} item(s) total)")

    return "\n".join(lines).rstrip() + "\n"


def build_pack(
    project_root: Path,
    *,
    lang: str = "en",
    fmt: str = "md",
    now_iso: str | None = None,
    max_chars: int | None = None,
) -> dict[str, Any]:
    """Build a deterministic, read-only session context pack in md or json form."""
    if fmt not in ("md", "json"):
        raise UsageError("INVALID_ARGS", "err.invalid_args", detail=f"unsupported format {fmt!r}")
    if max_chars is not None and (isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars <= 0):
        raise UsageError("INVALID_ARGS", "err.invalid_args", detail="--max-chars must be a positive integer")
    if now_iso is not None:
        try:
            parse_date_or_iso_utc(now_iso)
        except ValueError as exc:
            raise UsageError("INVALID_ARGS", "err.invalid_ts", value=now_iso) from exc

    data_dir = require_initialized_data_dir(project_root)
    state, _ = load_graph_state_from_log(data_dir, collect_sensitive=True)

    if now_iso is not None:
        as_of: str | None = now_iso
        check_now_str = now_iso
    elif state.last_event_ts is not None:
        as_of = state.last_event_ts
        check_now_str = state.last_event_ts
    else:
        as_of = None
        check_now_str = _EMPTY_EPOCH_SENTINEL

    check_res = run_check(project_root, now_iso=check_now_str)
    events_sha256 = _compute_events_sha256(data_dir)
    project = _project_name(project_root)

    errors_by_code: dict[str, int] = {}
    for iss in check_res["errors"]:
        errors_by_code[iss.code] = errors_by_code.get(iss.code, 0) + 1
    errors_by_code = dict(sorted(errors_by_code.items()))

    warnings_by_code: dict[str, int] = {}
    for iss in check_res["warnings"]:
        warnings_by_code[iss.code] = warnings_by_code.get(iss.code, 0) + 1
    warnings_by_code = dict(sorted(warnings_by_code.items()))

    hist_warn_count = sum(
        warnings_by_code.get(code, 0) for code in _HISTORICAL_PROVENANCE_WARN_CODES
    )

    stats: dict[str, Any] = {
        "nodes": check_res["nodes"],
        "edges": check_res["edges"],
        "events": check_res["events"],
        "error_count": len(check_res["errors"]),
        "warning_count": len(check_res["warnings"]),
        "errors_by_code": errors_by_code,
        "warnings_by_code": warnings_by_code,
    }

    notice = _new_session_notice(lang)
    node_sources, edge_sources, event_meta = _extract_provenance_maps(data_dir, lang)
    base_sections, base_unresolved_summary = _collect_all_sections(
        state=state,
        check_res=check_res,
        check_now_str=check_now_str,
        node_sources=node_sources,
        edge_sources=edge_sources,
        event_meta=event_meta,
        lang=lang,
    )
    section_totals = {s: len(base_sections[s]) for s in _SECTION_KEYS}
    drop_seq = _build_drop_sequence(base_sections)
    msg = t(
        "pack.done",
        lang,
        project=project,
        nodes=stats["nodes"],
        edges=stats["edges"],
        events=stats["events"],
    )

    def _assemble_payload(k: int, *, max_chars_val: int | None = max_chars) -> tuple[dict[str, Any], str]:
        kept, section_counts, truncated_by_section, truncated_count, ue_summary = _apply_drops(
            base_sections, drop_seq, k, base_unresolved_summary
        )
        payload: dict[str, Any] = {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "pack",
            "code": "OK",
            "message": msg,
            "lang": lang,
            "project": project,
            "version": __version__,
            "as_of": as_of,
            "events_sha256": events_sha256,
            "stats": stats,
            "historical_provenance_warning_count": hist_warn_count,
            "unresolved_edges_summary": ue_summary,
            "new_session_notice": notice,
            "max_chars": max_chars_val,
            "truncated_count": truncated_count,
            "truncated_by_section": truncated_by_section,
            "section_totals": section_totals,
            "section_counts": section_counts,
            "goals": kept["goals"],
            "decisions": kept["decisions"],
            "open_questions": kept["open_questions"],
            "todos": kept["todos"],
            "conclusions": kept["conclusions"],
            "active_conjectures": kept["active_conjectures"],
            "refuted": kept["refuted"],
            "referenced_nodes": kept["referenced_nodes"],
        }
        if fmt == "json":
            serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"
        else:
            serialized = _render_pack_markdown(
                lang=lang,
                project=project,
                version=__version__,
                as_of=as_of,
                events_sha256=events_sha256,
                stats=stats,
                hist_warn_count=hist_warn_count,
                notice=notice,
                sections=kept,
                section_totals=section_totals,
                truncated_count=truncated_count,
                truncated_by_section=truncated_by_section,
                unresolved_edges_summary=ue_summary,
            )
        return payload, serialized

    total_droppable = len(drop_seq)
    selected_payload, selected_serialized = _assemble_payload(0)

    if max_chars is not None and len(selected_serialized) > max_chars:
        min_payload, min_serialized = _assemble_payload(total_droppable)
        min_budget = len(min_serialized)
        while True:
            cand_min_len = len(_assemble_payload(total_droppable, max_chars_val=min_budget)[1])
            if cand_min_len <= min_budget:
                break
            min_budget = cand_min_len
        if max_chars < min_budget:
            raise BusinessError(
                "PACK_BUDGET_TOO_SMALL",
                "err.pack_budget_too_small",
                budget=max_chars,
                min_budget=min_budget,
            )
        found = False
        for k in range(1, total_droppable + 1):
            cand_payload, cand_serialized = _assemble_payload(k)
            if len(cand_serialized) <= max_chars:
                selected_payload, selected_serialized = cand_payload, cand_serialized
                found = True
                break
        if not found:  # pragma: no cover - guarded by min_budget check above
            selected_payload, selected_serialized = min_payload, min_serialized

    if fmt == "md":
        return {**selected_payload, "markdown": selected_serialized, "char_count": len(selected_serialized)}
    return selected_payload
