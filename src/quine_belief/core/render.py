"""Markdown view renderer producing quine-data/views/{tree,cards}.md."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from quine_belief.core.graph import _card_from_state
from quine_belief.core.models import GraphState
from quine_belief.core.store import get_data_dir, load_graph_state_from_log

_LABELS: dict[str, dict[str, str]] = {
    "en": {
        "tree_title": "# Quine Overview",
        "cards_title": "# Quine Conclusion Cards",
        "summary": "## Summary",
        "nodes_total": "Nodes",
        "edges_total": "Edges",
        "conflicts": "Active conflicts",
        "unresolved_edges": "Proposed/Investigating edges",
        "nodes_by_kind": "## Nodes by Kind",
        "dependencies": "## Confirmed Dependencies",
        "all_edges": "## All Edges",
        "kind": "Kind",
        "confidence": "Confidence",
        "validity": "Validity",
        "scope": "Scope",
        "depends": "Depends on",
        "under": "Under option",
        "options": "Options",
        "needs_review": "NEEDS_REVIEW",
        "evidence": "Evidence counts",
        "digest": "Status digest",
        "none": "(none)",
        "deprecated": "DEPRECATED",
        "conflict_flag": "CONFLICT",
        "delegated": "DELEGATED",
        "hearsay_only": "HEARSAY_ONLY",
        "blocked": "BLOCKED",
    },
    "zh": {
        "tree_title": "# Quine 决策树总览",
        "cards_title": "# Quine 结论卡视图",
        "summary": "## 概览统计",
        "nodes_total": "节点数",
        "edges_total": "边数",
        "conflicts": "活跃冲突",
        "unresolved_edges": "待定/调查中边",
        "nodes_by_kind": "## 节点列表（按类型）",
        "dependencies": "## 已确认依赖关系",
        "all_edges": "## 全部关系边",
        "kind": "类型",
        "confidence": "置信度",
        "validity": "有效性",
        "scope": "适用范围",
        "depends": "依赖项",
        "under": "所属选项",
        "options": "选项",
        "needs_review": "需复核",
        "evidence": "证据计数",
        "digest": "状态摘要",
        "none": "（无）",
        "deprecated": "已废弃",
        "conflict_flag": "存在冲突",
        "delegated": "已委托",
        "hearsay_only": "仅转述",
        "blocked": "被问题阻塞",
    },
}


def _render_tree_md(state: GraphState, lang: str) -> str:
    lbl = _LABELS.get(lang, _LABELS["en"])
    lines: list[str] = [lbl["tree_title"], ""]

    active_conflicts = sum(1 for n in state.nodes.values() if n.conflict)
    unresolved = sum(
        1 for e in state.edges.values() if e.state in ("proposed", "investigating")
    )
    lines.extend(
        [
            lbl["summary"],
            "",
            f"- {lbl['nodes_total']}: {len(state.nodes)}",
            f"- {lbl['edges_total']}: {len(state.edges)}",
            f"- {lbl['conflicts']}: {active_conflicts}",
            f"- {lbl['unresolved_edges']}: {unresolved}",
            "",
            lbl["nodes_by_kind"],
            "",
        ]
    )

    for kind in ("goal", "decision", "question", "conjecture", "fact"):
        group = sorted((n for n in state.nodes.values() if n.kind == kind), key=lambda x: x.id)
        if not group:
            continue
        lines.append(f"### {kind}")
        lines.append("")
        for n in group:
            flags = []
            if n.deprecated:
                flags.append(lbl["deprecated"])
            if n.conflict:
                flags.append(lbl["conflict_flag"])
            if n.needs_review:
                flags.append(lbl["needs_review"])
            if n.delegated:
                flags.append(lbl["delegated"])
            if n.hearsay_only:
                flags.append(lbl["hearsay_only"])
            if n.blocked_by_open_question:
                flags.append(f"{lbl['blocked']}:{','.join(n.blocked_by_open_question)}")
            if n.kind == "question" and n.question_status:
                flags.append(f"status={n.question_status}")
            flag_str = f" [{' | '.join(flags)}]" if flags else ""
            conf_str = n.confidence if n.confidence is not None else "null"
            lines.append(
                f"- **{n.id}** (`{n.validity}`, conf=`{conf_str}`){flag_str}: {n.statement}"
            )
        lines.append("")

    lines.extend([lbl["dependencies"], ""])
    conf_deps = [
        e
        for (_, etype, _, _), e in sorted(state.edges.items())
        if etype == "depends" and e.state == "confirmed"
    ]
    if conf_deps:
        for e in conf_deps:
            lines.append(f"- `{e.src}` -> `depends` -> `{e.dst}`")
    else:
        lines.append(f"- {lbl['none']}")
    lines.append("")

    lines.extend([lbl["all_edges"], ""])
    if state.edges:
        for (_, _, _, _), e in sorted(state.edges.items()):
            opt_s = f"[{e.option}]" if e.type == "under" else ""
            lines.append(f"- `{e.src}` -[{e.type}{opt_s}, `{e.state}`]-> `{e.dst}`")
    else:
        lines.append(f"- {lbl['none']}")
    lines.append("")

    return "\n".join(lines)


def _render_cards_md(state: GraphState, lang: str) -> str:
    lbl = _LABELS.get(lang, _LABELS["en"])
    lines: list[str] = [lbl["cards_title"], ""]

    for nid in sorted(state.nodes.keys()):
        card = _card_from_state(state, nid)
        conf = card["confidence"] if card["confidence"] is not None else "null"
        scope_s = json.dumps(card["scope"], ensure_ascii=False, sort_keys=True)
        deps_s = (
            ", ".join(f"{d['id']}({d['validity']})" for d in card["depends"])
            if card["depends"]
            else lbl["none"]
        )
        opts_s = (
            ", ".join(f"{o['key']}[{o['state']}]" for o in card["options"])
            if card.get("options")
            else lbl["none"]
        )
        under_info = card.get("under")
        under_s = (
            f"{under_info['decision_id']}[{under_info['option']}:{under_info['option_state']}]"
            if under_info
            else lbl["none"]
        )
        ev_s = json.dumps(card["evidence_counts"], ensure_ascii=False, sort_keys=True)
        lines.extend(
            [
                f"## {card['id']}",
                "",
                f"- {lbl['kind']}: `{card['kind']}`",
                f"- Statement: {card['statement']}",
                f"- {lbl['confidence']}: `{conf}`",
                f"- {lbl['validity']}: `{card['validity']}`",
                f"- {lbl['needs_review']}: `{card['needs_review']}`",
                f"- {lbl['delegated']}: `{card['delegated']}`",
                f"- {lbl['scope']}: `{scope_s}`",
                f"- {lbl['options']}: {opts_s}",
                f"- {lbl['under']}: {under_s}",
                f"- {lbl['depends']}: {deps_s}",
                f"- {lbl['evidence']}: `{ev_s}`",
                *(
                    [f"- Question status: `{card['question_status']}`"]
                    if card.get("question_status")
                    else []
                ),
                *(
                    [f"- {lbl['hearsay_only']}: `true`"]
                    if card.get("hearsay_only")
                    else []
                ),
                *(
                    [f"- {lbl['blocked']}: `{', '.join(card['blocked_by_open_question'])}`"]
                    if card.get("blocked_by_open_question")
                    else []
                ),
                f"- {lbl['digest']}: `{card['status_digest']}`",
                "",
            ]
        )

    return "\n".join(lines)


def render_views(project_root: Path, *, lang: str = "en") -> dict[str, Any]:
    """Render tree.md and cards.md into quine-data/views/ with UTF-8 LF."""
    data_dir = get_data_dir(project_root)
    views_dir = data_dir / "views"
    views_dir.mkdir(parents=True, exist_ok=True)

    state, _ = load_graph_state_from_log(data_dir)
    tree_path = views_dir / "tree.md"
    cards_path = views_dir / "cards.md"

    with tree_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(_render_tree_md(state, lang))
    with cards_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(_render_cards_md(state, lang))

    return {
        "views_dir": str(views_dir),
        "files": [str(tree_path), str(cards_path)],
        "nodes": len(state.nodes),
    }
