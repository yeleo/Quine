"""UTF-8 console configuration and human/JSON output formatters for dtree CLI."""

from __future__ import annotations

import json
import sys
from typing import Any

from dtree import CLI_SCHEMA_VERSION
from dtree.core.models import ReplayIssue
from dtree.i18n import t


def configure_utf8_stdio() -> None:
    """Force UTF-8 encoding on stdout, stderr, and stdin where supported."""
    for stream_name in ("stdout", "stderr", "stdin"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def emit_json(payload: dict[str, Any]) -> None:
    """Write a single-line canonical UTF-8 JSON object to stdout."""
    out = dict(payload)
    out.setdefault("schema_version", CLI_SCHEMA_VERSION)
    line = json.dumps(out, ensure_ascii=False, separators=(",", ":"))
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


def emit_human_result(command: str, data: dict[str, Any], lang: str) -> None:
    """Print clean human-readable output for a command."""
    lines: list[str] = [str(data["message"])]

    if command == "show":
        lines.append(f"  statement: {data['statement']}")
        lines.append(f"  scope: {json.dumps(data['scope'], ensure_ascii=False, sort_keys=True)}")
        if data.get("falsifier"):
            lines.append(f"  falsifier: {data['falsifier']}")
        if data.get("note"):
            lines.append(f"  note: {data['note']}")
        if data.get("review_after"):
            lines.append(f"  review_after: {data['review_after']} (due={data['review_due']})")
        lines.append(
            f"  deprecated: {data['deprecated']} | conflict: {data['conflict']} | digest: {data['status_digest']}"
        )
        lines.append(f"  evidence ({len(data['evidence'])}):")
        for ev in data["evidence"]:
            flags = []
            if ev["retracted"]:
                flags.append("retracted")
            if ev["scope_conflict"]:
                flags.append("scope_conflict")
            flag_s = f" [{', '.join(flags)}]" if flags else ""
            lines.append(
                f"    - {ev['evidence_id']}: kind={ev['kind']} result={ev['result']} reproducible={ev['reproducible']}{flag_s}"
            )
        out_edges = data["edges"]["outgoing"]
        in_edges = data["edges"]["incoming"]
        if out_edges:
            lines.append(f"  outgoing_edges ({len(out_edges)}):")
            for e in out_edges:
                lines.append(f"    - {e['src']} -[{e['type']}:{e['state']}]-> {e['dst']}")
        if in_edges:
            lines.append(f"  incoming_edges ({len(in_edges)}):")
            for e in in_edges:
                lines.append(f"    - {e['src']} -[{e['type']}:{e['state']}]-> {e['dst']}")

    elif command == "card" and "status_digest" in data:
        lines.append(f"  id: {data['id']} ({data['kind']})")
        lines.append(f"  statement: {data['statement']}")
        lines.append(f"  confidence: {data['confidence']} | validity: {data['validity']}")
        lines.append(f"  scope: {json.dumps(data['scope'], ensure_ascii=False, sort_keys=True)}")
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
        lines.append(f"  will_be_out ({len(data['will_be_out'])}):")
        for item in data["will_be_out"]:
            lines.append(
                f"    - {item['id']} ({item['kind']}, current={item['current_validity']}, evidence={item['evidence_count']}): {item['statement']}"
            )
        lines.append(f"  possible ({len(data['possible'])}):")
        for item in data["possible"]:
            via = ", ".join(f"{e['src']}-[{e['type']}:{e['state']}]->{e['dst']}" for e in item["via_edges"])
            lines.append(
                f"    - {item['id']} ({item['kind']}, current={item['current_validity']}, evidence={item['evidence_count']}, via={via or 'downstream'})"
            )

    elif command == "check":
        for err in data["errors"]:
            lines.append(f"  ERROR [{err['code']}]: {err['message']}")
        for warn in data["warnings"]:
            lines.append(f"  WARN [{warn['code']}]: {warn['message']}")

    elif command == "doctor":
        lines.append(f"  python: {data['python_version']} ({data['python_executable']})")
        lines.append(f"  sqlite: {data['sqlite_version']} | fts5_available: {data['fts5_available']} | backend: {data['search_backend']}")
        lines.append(
            f"  data_dir_exists: {data['data_dir_exists']} | events_files: {data['event_files_count']} | cache_db_exists: {data['cache_db_exists']} | in_sync: {data['projection_in_sync']} | gitignore_ok: {data['gitignore_ok']}"
        )

    elif command == "rebuild":
        for err in data.get("errors", []):
            lines.append(f"  ERROR [{err['code']}]: {err['message']}")

    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()
