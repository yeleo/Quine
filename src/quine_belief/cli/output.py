"""UTF-8 console configuration and human/JSON output formatters for Quine CLI."""

from __future__ import annotations

import json
import sys
from typing import Any

from quine_belief import CLI_SCHEMA_VERSION
from quine_belief.core.models import ReplayIssue
from quine_belief.i18n import t


def configure_utf8_stdio() -> None:
    """Force UTF-8 encoding on stdout, stderr, and stdin where supported."""
    for stream_name in ("stdout", "stderr", "stdin"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                err_mode = "strict" if stream_name == "stdin" else "replace"
                stream.reconfigure(encoding="utf-8", errors=err_mode)
            except Exception:
                pass


def _write_utf8_lf(text: str) -> None:
    """Write exact UTF-8 LF text without platform CRLF expansion when buffer exists."""
    buf = getattr(sys.stdout, "buffer", None)
    if buf is not None:
        sys.stdout.flush()
        buf.write(text.encode("utf-8"))
        buf.flush()
    else:
        sys.stdout.write(text)
        sys.stdout.flush()


def emit_json(payload: dict[str, Any]) -> None:
    """Write a single-line canonical UTF-8 JSON object to stdout."""
    out = dict(payload)
    out.setdefault("schema_version", CLI_SCHEMA_VERSION)
    line = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
    if out.get("command") == "pack":
        _write_utf8_lf(line + "\n")
        return
    sys.stdout.write(line + "\n")
    sys.stdout.flush()


def format_issue(issue: ReplayIssue, lang: str) -> dict[str, Any]:
    """Convert a ReplayIssue into a JSON-serializable dict with localized message."""
    d: dict[str, Any] = {
        "severity": issue.severity,
        "code": issue.code,
        "message": t(issue.msg_key, lang, **issue.params),
    }
    if issue.subject is not None:
        d["subject"] = issue.subject
    if issue.event_id is not None:
        d["event_id"] = issue.event_id
    if issue.file is not None:
        d["file"] = issue.file
    if issue.line_no is not None:
        d["line_no"] = issue.line_no
    if issue.params:
        d["details"] = issue.params
    return d


def emit_error(
    *,
    code: str,
    message: str,
    command: str | None,
    json_mode: bool,
) -> None:
    """Emit a single-line error with zero traceback."""
    single_line = " ".join(str(message).splitlines()).strip()
    if json_mode:
        emit_json(
            {
                "schema_version": CLI_SCHEMA_VERSION,
                "ok": False,
                "command": command,
                "code": code,
                "message": single_line,
            }
        )
    else:
        sys.stderr.write(f"ERROR [{code}]: {single_line}\n")
        sys.stderr.flush()


def _format_example_label(item: dict[str, Any]) -> str:
    details = item.get("details")
    if item.get("code") == "QUOTE_REUSED" and isinstance(details, dict):
        return f"{details.get('event_count')} events [{details.get('event_ids')}]"
    if isinstance(details, dict) and isinstance(details.get("chain"), str):
        return str(details["chain"])
    if isinstance(details, dict) and isinstance(details.get("pattern"), str):
        ev = details.get("event_id") or item.get("event_id")
        if ev:
            return f"{ev} ({details['pattern']})"
    subj = item.get("subject")
    ev_id = item.get("event_id")
    if subj and ev_id:
        return f"{subj} ({ev_id})"
    if subj:
        return str(subj)
    if ev_id:
        return str(ev_id)
    return str(item.get("message", ""))


def _format_aggregated_check_lines(
    items: list[dict[str, Any]], severity: str, lang: str
) -> list[str]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        code = str(item["code"])
        grouped.setdefault(code, []).append(item)

    out_lines: list[str] = []
    for code, group in grouped.items():
        count = len(group)
        if count == 1:
            ex = str(group[0]["message"])
            if lang == "zh":
                out_lines.append(f"  {severity} [{code}] ×1（示例：{ex}）")
            else:
                out_lines.append(f"  {severity} [{code}] ×1 (example: {ex})")
            continue

        examples = [_format_example_label(it) for it in group[:3]]
        ex_str = ", ".join(examples)
        more = count - 3
        if lang == "zh":
            if more > 0:
                out_lines.append(
                    f"  {severity} [{code}] ×{count}（示例：{ex_str}，另有 {more} 条，使用 --verbose 查看全部）"
                )
            else:
                out_lines.append(f"  {severity} [{code}] ×{count}（示例：{ex_str}）")
        else:
            if more > 0:
                out_lines.append(
                    f"  {severity} [{code}] ×{count} (examples: {ex_str}; and {more} more, use --verbose to see all)"
                )
            else:
                out_lines.append(f"  {severity} [{code}] ×{count} (examples: {ex_str})")
    return out_lines


def emit_human_result(command: str, data: dict[str, Any], lang: str) -> None:
    """Print clean human-readable output for a command."""
    lines: list[str] = [str(data["message"])]

    if command == "show":
        lines.append(f"  statement: {data['statement']}")
        lines.append(f"  scope: {json.dumps(data['scope'], ensure_ascii=False, sort_keys=True)}")
        if data.get("selection"):
            lines.append(f"  selection: {data['selection']}")
        if data.get("revisit_if"):
            lines.append(f"  revisit_if: {data['revisit_if']}")
        if data.get("falsifier"):
            lines.append(f"  falsifier: {data['falsifier']}")
        if data.get("note"):
            lines.append(f"  note: {data['note']}")
        if data.get("why_it_matters"):
            lines.append(f"  why_it_matters: {data['why_it_matters']}")
        if data.get("question_status"):
            ans_s = f" -> {data['answer_node']}" if data.get("answer_node") else ""
            qnote_s = f" ({data['question_note']})" if data.get("question_note") else ""
            lines.append(f"  question_status: {data['question_status']}{ans_s}{qnote_s}")
        if data.get("scope_universal"):
            lines.append("  scope_universal: True")
        if data.get("review_after"):
            lines.append(f"  review_after: {data['review_after']} (due={data['review_due']})")
        lines.append(
            f"  deprecated: {data['deprecated']} | conflict: {data['conflict']} | needs_review: {data.get('needs_review', False)} | delegated: {data.get('delegated', False)} | hearsay_only: {data.get('hearsay_only', False)} | digest: {data['status_digest']}"
        )
        if data.get("blocked_by_open_question"):
            lines.append(f"  blocked_by_open_question: {', '.join(data['blocked_by_open_question'])}")
        if data.get("under"):
            u = data["under"]
            lines.append(
                f"  under: {u['decision_id']}[{u['option']}] (option_state={u['option_state']}, decision_validity={u['decision_validity']})"
            )
        if data.get("options"):
            lines.append(f"  options ({len(data['options'])}):")
            for opt in data["options"]:
                extra = f" (reason_rejected={opt['reason_rejected']})" if opt.get("reason_rejected") else ""
                lines.append(f"    - {opt['key']} [{opt['state']}]: {opt['summary']}{extra}")
        lines.append(f"  evidence ({len(data['evidence'])}):")
        for ev in data["evidence"]:
            flags = []
            if ev["retracted"]:
                flags.append("retracted")
            if ev["scope_conflict"]:
                flags.append("scope_conflict")
            flag_s = f" [{', '.join(flags)}]" if flags else ""
            basis_s = ""
            if ev.get("basis") or ev.get("certainty"):
                tb_s = f" told_by={ev['told_by']}" if ev.get("told_by") else ""
                basis_s = f" (basis={ev.get('basis')}, certainty={ev.get('certainty')}{tb_s})"
            lines.append(
                f"    - {ev['evidence_id']}: kind={ev['kind']} result={ev['result']} reproducible={ev['reproducible']}{basis_s}{flag_s}"
            )
        out_edges = data["edges"]["outgoing"]
        in_edges = data["edges"]["incoming"]
        if out_edges:
            lines.append(f"  outgoing_edges ({len(out_edges)}):")
            for e in out_edges:
                opt_s = f"[{e['option']}]" if e.get("type") == "under" else ""
                lines.append(f"    - {e['src']} -[{e['type']}{opt_s}:{e['state']}]-> {e['dst']}")
        if in_edges:
            lines.append(f"  incoming_edges ({len(in_edges)}):")
            for e in in_edges:
                opt_s = f"[{e['option']}]" if e.get("type") == "under" else ""
                lines.append(f"    - {e['src']} -[{e['type']}{opt_s}:{e['state']}]-> {e['dst']}")

    elif command == "card" and "status_digest" in data:
        lines.append(f"  id: {data['id']} ({data['kind']})")
        lines.append(f"  statement: {data['statement']}")
        lines.append(
            f"  confidence: {data['confidence']} | validity: {data['validity']} | needs_review: {data.get('needs_review', False)} | delegated: {data.get('delegated', False)} | hearsay_only: {data.get('hearsay_only', False)}"
        )
        lines.append(
            f"  scope: {json.dumps(data['scope'], ensure_ascii=False, sort_keys=True)} | scope_universal: {data.get('scope_universal', False)}"
        )
        if data.get("question_status"):
            ans_s = f" -> {data['answer_node']}" if data.get("answer_node") else ""
            lines.append(f"  question_status: {data['question_status']}{ans_s}")
        if data.get("blocked_by_open_question"):
            lines.append(f"  blocked_by_open_question: {', '.join(data['blocked_by_open_question'])}")
        if data.get("options"):
            opts = ", ".join(f"{o['key']}[{o['state']}]" for o in data["options"])
            lines.append(f"  options: {opts}")
        if data.get("under"):
            u = data["under"]
            lines.append(f"  under: {u['decision_id']}[{u['option']}] ({u['option_state']})")
        deps = ", ".join(f"{d['id']}({d['validity']})" for d in data["depends"]) or "-"
        lines.append(f"  depends: {deps}")
        lines.append(
            f"  evidence_counts: {json.dumps(data['evidence_counts'], ensure_ascii=False, sort_keys=True)}"
        )
        lines.append(f"  status_digest: {data['status_digest']}")

    elif command == "impact":
        lines.append(
            f"  target: {data['id']} (current={data['current_validity']}, simulated={data['simulated_validity']})"
        )
        if data.get("simulate_option"):
            so = data["simulate_option"]
            lines.append(
                f"  simulated_option: {so['decision_id']}[{so['key']}] ({so['from_state']} -> {so['to_state']})"
            )
        lines.append(f"  will_be_out ({len(data['will_be_out'])}):")
        for item in data["will_be_out"]:
            lines.append(
                f"    - {item['id']} ({item['kind']}, current={item['current_validity']}, evidence={item['evidence_count']}): {item['statement']}"
            )
        lines.append(f"  restored ({len(data.get('restored', []))}):")
        for item in data.get("restored", []):
            lines.append(
                f"    - {item['id']} ({item['kind']}, current={item['current_validity']}, evidence={item['evidence_count']}): {item['statement']}"
            )
        lines.append(f"  will_need_review ({len(data.get('will_need_review', []))}):")
        for item in data.get("will_need_review", []):
            lines.append(
                f"    - {item['id']} ({item['kind']}, current={item['current_validity']}, evidence={item['evidence_count']}): {item['statement']}"
            )
        lines.append(f"  possible ({len(data['possible'])}):")
        for item in data["possible"]:
            via = ", ".join(f"{e['src']}-[{e['type']}:{e['state']}]->{e['dst']}" for e in item["via_edges"])
            lines.append(
                f"    - {item['id']} ({item['kind']}, current={item['current_validity']}, evidence={item['evidence_count']}, via={via or 'downstream'})"
            )

    elif command == "why":
        def _format_why_node(node: dict[str, Any], indent: str, is_root: bool = False) -> None:
            conf_s = node["confidence"] if node["confidence"] is not None else "null"
            badges = list(node.get("badges", []))
            if node.get("question_status"):
                badges.append(f"status={node['question_status']}")
            if node.get("deprecated"):
                badges.append("deprecated")
            if node.get("delegated"):
                badges.append("delegated")
            badge_s = f" [{', '.join(badges)}]" if badges else ""
            out_s = f" [{node['out_marker']}]" if node.get("out_marker") else ""
            via = node.get("via")
            via_s = ""
            if not is_root and isinstance(via, dict):
                if via.get("type") == "under":
                    via_s = f"under[{via.get('option')}:{via.get('option_state')}] -> "
                else:
                    via_s = f"{via.get('type')} -> "
            dup_s = " (see above)" if node.get("see_above") else ""
            lines.append(
                f"{indent}{via_s}[{node['id']}] {node['kind']} {conf_s}/{node['validity']}{badge_s}{out_s} {node['statement_preview']}{dup_s}"
            )
            for p in node.get("premises", []):
                _format_why_node(p, indent + "  ", is_root=False)

        _format_why_node(data["root"], "  ", is_root=True)
        conclusion_lbl = "结论" if lang == "zh" else "Conclusion"
        lines.append(f"  {conclusion_lbl}: {data['conclusion']}")

    elif command == "tree" and data.get("view") == "layers":
        for layer in data.get("layers", []):
            nodes_in_layer = layer.get("nodes", [])
            if not nodes_in_layer:
                continue
            lines.append(f"  [{layer['kind']}] ({layer['count']})")
            for item in nodes_in_layer:
                conf_s = item["confidence"] if item["confidence"] is not None else "null"
                badges = list(item.get("badges", []))
                if item.get("question_status"):
                    badges.append(f"status={item['question_status']}")
                if item.get("deprecated"):
                    badges.append("deprecated")
                if item.get("delegated"):
                    badges.append("delegated")
                badge_s = f" [{', '.join(badges)}]" if badges else ""
                dep_parts: list[str] = []
                if item.get("under"):
                    u = item["under"]
                    dep_parts.append(f"{u['decision_id']}[{u['option']}]")
                dep_parts.extend(item.get("depends", []))
                deps_s = ", ".join(dep_parts) if dep_parts else "-"
                lines.append(
                    f"    [{item['id']}] {conf_s}/{item['validity']}{badge_s} {item['statement_preview']} | deps: {deps_s}"
                )

    elif command == "tree" and data.get("view") == "directed":
        direction = data.get("direction", "up")

        def _render_directed_node(node: dict[str, Any], indent: str, is_root: bool = False) -> None:
            conf_s = node["confidence"] if node["confidence"] is not None else "null"
            badges = list(node.get("badges", []))
            if node.get("question_status"):
                badges.append(f"status={node['question_status']}")
            if node.get("deprecated"):
                badges.append("deprecated")
            if node.get("delegated"):
                badges.append("delegated")
            badge_s = f" [{', '.join(badges)}]" if badges else ""
            edge = node.get("edge")
            edge_s = ""
            if not is_root and isinstance(edge, dict):
                if edge.get("type") == "under":
                    label = f"under[{edge.get('option')}:{edge.get('option_state')}]"
                else:
                    label = str(edge.get("type"))
                edge_s = f"{label} -> " if direction == "up" else f"<- {label} "
            dup_s = " (see above)" if node.get("see_above") else ""
            lines.append(
                f"{indent}{edge_s}[{node['id']}] {node['kind']} {conf_s}/{node['validity']}{badge_s} {node['statement_preview']}{dup_s}"
            )
            for ch in node.get("children", []):
                _render_directed_node(ch, indent + "  ", is_root=False)

        if data.get("root"):
            _render_directed_node(data["root"], "  ", is_root=True)

    elif command == "tree":
        def _render_tree_node(node: dict[str, Any], indent: str) -> None:
            conf_s = node["confidence"] if node["confidence"] is not None else "null"
            badges = list(node.get("badges", []))
            if node.get("question_status"):
                badges.append(f"status={node['question_status']}")
            if node.get("deprecated"):
                badges.append("deprecated")
            if node.get("delegated"):
                badges.append("delegated")
            badge_s = f" [{', '.join(badges)}]" if badges else ""
            lines.append(
                f"{indent}[{node['id']}] {node['kind']} {conf_s}/{node['validity']}{badge_s} {node['statement_preview']}"
            )
            if node.get("depends"):
                dep_s = ", ".join(f"{d['id']}({d['validity']})" for d in node["depends"])
                lines.append(f"{indent}  depends: {dep_s}")
            for opt in node.get("options", []):
                lines.append(f"{indent}  option {opt['key']} [{opt['state']}]: {opt['summary']}")
                for ch in opt.get("children", []):
                    _render_tree_node(ch, indent + "    ")

        for root_node in data.get("roots", []):
            _render_tree_node(root_node, "")

    elif command == "questions":
        for q in data.get("questions", []):
            blk_s = ", ".join(q["blocked_decisions"]) if q["blocked_decisions"] else "-"
            ans_s = f" -> {q['answer_node']}" if q.get("answer_node") else ""
            lines.append(
                f"  [{q['id']}] status={q['status']}{ans_s} | blocked_decisions={blk_s} | {q['statement']}"
            )
            if q.get("why_it_matters"):
                lines.append(f"    why_it_matters: {q['why_it_matters']}")

    elif command == "stats":
        rb = data["readback"]
        acc_pct = f"{rb['accepted_ratio'] * 100:.1f}%" if rb["accepted_ratio"] is not None else "N/A"
        ed_pct = f"{rb['edited_ratio'] * 100:.1f}%" if rb["edited_ratio"] is not None else "N/A"
        if lang == "zh":
            lines.append(
                f"  预览次数: {data['preview_count']}（成功 {data['preview_ok_count']}，被拒 {data['preview_rejected_count']}） | 提交次数: {data['commit_count']}（成功 {data['commit_ok_count']}，被拒 {data['commit_rejected_count']}）"
            )
            lines.append(f"  被拒总数: {data['rejected_count']} | 错误码分布: {json.dumps(data['rejected_by_code'], ensure_ascii=False, sort_keys=True)}")
            lines.append(
                f"  复述首次反应 (已提交带 first_reaction 分母={rb['total_with_reaction']}): accepted_as_is={rb['accepted_as_is']} ({acc_pct}), edited={rb['edited']} ({ed_pct})"
            )
        else:
            lines.append(
                f"  previews: {data['preview_count']} (ok={data['preview_ok_count']}, rejected={data['preview_rejected_count']}) | commits: {data['commit_count']} (ok={data['commit_ok_count']}, rejected={data['commit_rejected_count']})"
            )
            lines.append(f"  rejected_total: {data['rejected_count']} | by_code: {json.dumps(data['rejected_by_code'], ensure_ascii=False, sort_keys=True)}")
            lines.append(
                f"  readback_first_reaction (committed denom={rb['total_with_reaction']}): accepted_as_is={rb['accepted_as_is']} ({acc_pct}), edited={rb['edited']} ({ed_pct})"
            )

    elif command == "check":
        if data.get("verbose"):
            for err in data["errors"]:
                lines.append(f"  ERROR [{err['code']}]: {err['message']}")
            for warn in data["warnings"]:
                lines.append(f"  WARN [{warn['code']}]: {warn['message']}")
        else:
            lines.extend(_format_aggregated_check_lines(data["errors"], "ERROR", lang))
            lines.extend(_format_aggregated_check_lines(data["warnings"], "WARN", lang))

    elif command == "append":
        for rw in data.get("redaction_warnings", []):
            lines.append(
                f"  WARN [SENSITIVE_PATTERN]: "
                + t("warn.redaction_write", lang, field=rw["field"], pattern=rw["pattern"])
            )

    elif command == "apply":
        if data.get("actor_notice"):
            lines = [str(data["actor_notice"])] + lines
        actor_s = json.dumps(data["actor"], ensure_ascii=False, sort_keys=True)
        op_count = data["op_count"]
        new_nodes = data.get("new_nodes", [])
        gated_ops = data.get("gated_ops", [])
        if lang == "zh":
            lines.append(f"  执行者 (actor): {actor_s}")
            lines.append(f"  操作总数: {op_count} | 新建节点 ({len(new_nodes)}): {', '.join(n['id'] + '(' + n['kind'] + ')' for n in new_nodes) or '无'}")
            gated_desc = ", ".join(f"#{g['index']} {g['op']}->{g['subject']}" for g in gated_ops) or "无"
            lines.append(f"  人工闸门标记操作 ({len(gated_ops)}): {gated_desc}")
            lines.append("  各操作来源 (source):")
        else:
            lines.append(f"  actor: {actor_s}")
            lines.append(f"  ops: {op_count} | new_nodes ({len(new_nodes)}): {', '.join(n['id'] + '(' + n['kind'] + ')' for n in new_nodes) or 'none'}")
            gated_desc = ", ".join(f"#{g['index']} {g['op']}->{g['subject']}" for g in gated_ops) or "none"
            lines.append(f"  human_gated_ops ({len(gated_ops)}): {gated_desc}")
            lines.append("  sources:")
        for entry in data.get("ops_summary", []):
            flags: list[str] = []
            if entry.get("gated"):
                flags.append("gated")
            if entry.get("delegated"):
                flags.append("delegated")
            flag_s = f" [{', '.join(flags)}]" if flags else ""
            src_s = json.dumps(entry["source"], ensure_ascii=False, sort_keys=True)
            lines.append(
                f"    - #{entry['index']} {entry['op']} ({entry['event_type']} -> {entry['subject']}){flag_s}: {src_s}"
            )
        for rw in data.get("redaction_warnings", []):
            lines.append(
                "  WARN [SENSITIVE_PATTERN]: "
                + t("warn.redaction_write", lang, field=rw["field"], pattern=rw["pattern"])
            )
        lines.append(f"  digest: {data['digest']}")
        if not data.get("committed"):
            if lang == "zh":
                lines.append(f"  确认提交请运行: quine apply ... --commit --expect-digest {data['digest']}")
            else:
                lines.append(f"  To commit after human confirmation: quine apply ... --commit --expect-digest {data['digest']}")
        else:
            lines.append(f"  files: {', '.join(data.get('files', []))}")

    elif command == "ops-schema":
        schema = data["ops_schema"]
        lines.append(f"  schema: {schema['schema']}")
        conf_schema = schema["source_schema"].get("confirmation", {})
        if lang == "zh":
            lines.append("  信封字段: schema=\"quine-ops/1\", ops=[...]（每个操作含 op 与可选 source）")
            lines.append(f"  source.kind 枚举: {', '.join(schema['source_schema']['kind'])}")
            lines.append("  source.confirmation 结构:")
            for ck, cv in conf_schema.items():
                lines.append(f"    - {ck}: {cv}")
            lines.append("  支持的操作:")
        else:
            lines.append("  envelope: schema=\"quine-ops/1\", ops=[...] (each item has 'op' and optional 'source')")
            lines.append(f"  source.kind: {', '.join(schema['source_schema']['kind'])}")
            lines.append("  source.confirmation fields:")
            for ck, cv in conf_schema.items():
                lines.append(f"    - {ck}: {cv}")
            lines.append("  operations:")
        for op_name, spec in schema["operations"].items():
            req = ", ".join(spec["required"]) or "-"
            opt = ", ".join(spec["optional"]) or "-"
            lines.append(f"    - {op_name} ({spec['event_type']}): required=[{req}] optional=[{opt}]")
            lines.append(f"      {spec['summary']}")
            lines.append(f"      {spec['notes']}")

    elif command == "ops-example":
        # Emit ready-to-use JSON directly on stdout in human mode
        sys.stdout.write(json.dumps(data["example"], ensure_ascii=False, indent=2) + "\n")
        sys.stdout.flush()
        return

    elif command == "doctor":
        lines.append(f"  python: {data['python_version']} ({data['python_executable']})")
        lines.append(f"  sqlite: {data['sqlite_version']} | fts5_available: {data['fts5_available']} | backend: {data['search_backend']}")
        lines.append(
            f"  data_dir_exists: {data['data_dir_exists']} | events_files: {data['event_files_count']} | cache_db_exists: {data['cache_db_exists']} | in_sync: {data['projection_in_sync']} | gitignore_ok: {data['gitignore_ok']}"
        )

    elif command == "pack":
        # Emit Markdown pack verbatim as exact UTF-8 LF bytes without CRLF expansion
        _write_utf8_lf(str(data["markdown"]))
        return

    elif command == "rebuild":
        for err in data.get("errors", []):
            lines.append(f"  ERROR [{err['code']}]: {err['message']}")

    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()
