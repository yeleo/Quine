"""CLI entrypoint and command handlers for Quine."""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from pathlib import Path
from typing import Any, Sequence

from quine_belief import CLI_SCHEMA_VERSION, __version__
from quine_belief.cli.output import (
    configure_utf8_stdio,
    emit_error,
    emit_human_result,
    emit_json,
    format_issue,
)
from quine_belief.core.check import run_check
from quine_belief.core.doctor import run_doctor
from quine_belief.core.pack import build_pack
from quine_belief.core.errors import BusinessError, QuineError, UsageError
from quine_belief.core.events import parse_event_input
from quine_belief.core.graph import (
    analyze_impact,
    get_card,
    get_tree,
    get_tree_directed,
    get_tree_layers,
    list_questions,
    show_node,
    why_node,
)
from quine_belief.core.apply import (
    OP_SPECS,
    apply_operations,
    get_ops_example,
    get_ops_schema,
    next_node_id,
    resolve_actor,
)
from quine_belief.core.projection import rebuild_projection
from quine_belief.core.render import render_views
from quine_belief.core.store import (
    acquire_write_lock,
    append_prepared_events,
    init_data_dir,
    load_config,
    load_graph_state_from_log,
    require_initialized_data_dir,
)
from quine_belief.core.telemetry import compute_stats, record_apply_telemetry
from quine_belief.core.validate import prepare_and_validate_append_batch
from quine_belief.i18n import resolve_lang, t


class _QuineArgumentParser(argparse.ArgumentParser):
    """ArgumentParser raising UsageError (single-line, exit 2) instead of multi-line stderr usage."""

    def error(self, message: str) -> None:  # type: ignore[override]
        raise UsageError("INVALID_ARGS", "err.invalid_args", detail=message)


def _build_parser() -> argparse.ArgumentParser:
    common = _QuineArgumentParser(add_help=False)
    common.add_argument(
        "--lang",
        choices=("en", "zh"),
        default=argparse.SUPPRESS,
        help="Output language (en or zh)",
    )
    common.add_argument(
        "--json",
        dest="json_mode",
        action="store_true",
        default=argparse.SUPPRESS,
        help="Emit structured JSON output",
    )
    common.add_argument("--root", dest="sub_root", default=argparse.SUPPRESS, help="Project root directory")

    parser = _QuineArgumentParser(
        prog="quine",
        description="Fact-grounded collaborative belief revision and decision governance CLI",
    )
    parser.add_argument("--root", dest="global_root", default=None, help="Project root directory (default: .)")
    parser.add_argument("--lang", choices=("en", "zh"), default=None, help="Output language")
    parser.add_argument("--json", dest="json_mode", action="store_true", help="Emit JSON output")
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
        help="Show program version and exit",
    )

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", parents=[common], help="Initialize quine-data directory")

    p_append = sub.add_parser("append", parents=[common], help="Validate and append events")
    p_append.add_argument("--file", dest="file_path", default=None, help="Event JSON/JSONL file")
    p_append.add_argument(
        "--allow-sensitive",
        dest="allow_sensitive",
        default=None,
        help="Non-empty reason to allow persisting content matched by redaction rules",
    )

    p_apply = sub.add_parser("apply", parents=[common], help="Preview or commit high-level operations (quine-ops/1)")
    p_apply.add_argument("--file", dest="file_path", default=None, help="Operations JSON file (defaults to stdin)")
    p_apply.add_argument("--actor-type", dest="actor_type", choices=("ai", "human"), default=None, help="Override actor type")
    p_apply.add_argument("--actor-id", dest="actor_id", default=None, help="Override actor id")
    p_apply.add_argument("--model", dest="model", default=None, help="Override actor model")
    p_apply.add_argument("--commit", action="store_true", help="Commit operations (requires --expect-digest)")
    p_apply.add_argument("--expect-digest", dest="expect_digest", default=None, help="Preview SHA-256 digest required by --commit")
    p_apply.add_argument(
        "--allow-sensitive",
        dest="allow_sensitive",
        default=None,
        help="Non-empty reason to allow persisting content matched by redaction rules",
    )

    sub.add_parser("ops-schema", parents=[common], help="Show quine-ops/1 format specification")
    p_ops_ex = sub.add_parser("ops-example", parents=[common], help="Output ready-to-use quine-ops/1 example JSON")
    p_ops_ex.add_argument("op_name", nargs="?", default=None, help="Optional single operation name")

    p_next_id = sub.add_parser("next-id", parents=[common], help="Return next unused node ID for a kind")
    p_next_id.add_argument(
        "kind",
        choices=("goal", "fact", "conjecture", "decision", "question"),
        help="Node kind prefix (G, F, C, D, Q)",
    )

    p_rebuild = sub.add_parser("rebuild", parents=[common], help="Rebuild SQLite projection")
    p_rebuild.add_argument("--full", action="store_true", help="Force full rebuild from logs")

    p_show = sub.add_parser("show", parents=[common], help="Show full derived state of a node")
    p_show.add_argument("node_id", help="Node ID")
    p_show.add_argument("--now", default=None, help="Override current UTC ISO/date for review_due")

    p_why = sub.add_parser("why", parents=[common], help="Explain upward justification chain for a node")
    p_why.add_argument("node_id", help="Target node ID")
    p_why.add_argument("--now", default=None, help="Override current UTC ISO/date for review_due")

    p_card = sub.add_parser("card", parents=[common], help="Show or verify node conclusion card")
    p_card.add_argument("--verify", action="store_true", help="Verify expected digest against card")
    p_card.add_argument("target", nargs="+", help="<ID> or <ID> <digest> with --verify")

    p_impact = sub.add_parser("impact", parents=[common], help="Analyze downstream impact")
    p_impact.add_argument("node_id", nargs="?", default=None, help="Target node ID")
    p_impact.add_argument(
        "--simulate",
        choices=("refute", "deprecate"),
        default=None,
        help="Read-only counterfactual simulation",
    )
    p_impact.add_argument(
        "--simulate-option",
        nargs=2,
        metavar=("DECISION_ID", "KEY"),
        default=None,
        help="Read-only counterfactual option flip simulation",
    )

    p_tree = sub.add_parser("tree", parents=[common], help="Display decision and belief forest")
    p_tree.add_argument(
        "--from",
        dest="from_node",
        default=None,
        help="Target starting node ID (requires --direction)",
    )
    p_tree.add_argument(
        "--direction",
        choices=("up", "down"),
        default=None,
        help="Traversal direction when --from <ID> is specified",
    )
    p_tree.add_argument(
        "--view",
        choices=("forest", "layers"),
        default="forest",
        help="Tree view mode: forest (default) or layers (goal -> decision -> question -> conjecture -> fact)",
    )
    p_tree.add_argument("--depth", type=int, default=None, help="Maximum depth to display (0 = roots only)")
    p_tree.add_argument("--only-issues", action="store_true", help="Show only nodes with issue badges and their ancestors")
    p_tree.add_argument("--delegated", action="store_true", help="Show only delegated decision nodes")
    p_tree.add_argument(
        "--kind",
        choices=("conjecture", "fact", "goal", "decision", "question"),
        default=None,
        help="Filter nodes by kind",
    )
    p_tree.add_argument("--now", default=None, help="Override current UTC ISO/date for review_due badge")

    p_questions = sub.add_parser("questions", parents=[common], help="List question nodes and blocked decisions")
    p_questions.add_argument("--open", dest="open_only", action="store_true", help="Show only open questions")

    sub.add_parser("stats", parents=[common], help="Show quine apply telemetry statistics")

    p_check = sub.add_parser("check", parents=[common], help="Verify event log and invariants")
    p_check.add_argument("--now", default=None, help="Override current UTC ISO/date for review_due")
    p_check.add_argument(
        "--verbose",
        action="store_true",
        help="Print every individual check finding instead of aggregating by code",
    )
    p_check.add_argument(
        "--transcript",
        dest="transcript_files",
        action="append",
        default=None,
        help="Normalized JSONL conversation transcript file to verify AI human_utterance quotes (repeatable)",
    )

    sub.add_parser("render", parents=[common], help="Render Markdown views under quine-data/views/")
    sub.add_parser("doctor", parents=[common], help="Inspect Python, SQLite, FTS5, and data dir")

    p_pack = sub.add_parser("pack", parents=[common], help="Generate deterministic read-only session context pack")
    p_pack.add_argument(
        "--now",
        default=None,
        help="Override baseline UTC ISO/date (defaults to last event timestamp)",
    )
    p_pack.add_argument(
        "--format",
        choices=("md", "json"),
        default=None,
        help="Output format: md (default) or json",
    )
    p_pack.add_argument(
        "--max-chars",
        type=int,
        default=None,
        help="Maximum serialized output length in characters",
    )

    return parser


def _preparse_flags(argv: Sequence[str]) -> tuple[bool, str | None, str | None]:
    """Extract --json, --lang, and subcommand name before full parsing for error formatting."""
    json_mode = "--json" in argv
    explicit_lang: str | None = None
    command: str | None = None
    fmt_val: str | None = None
    known_cmds = {
        "init",
        "append",
        "apply",
        "ops-schema",
        "ops-example",
        "next-id",
        "rebuild",
        "show",
        "why",
        "card",
        "impact",
        "tree",
        "questions",
        "stats",
        "check",
        "render",
        "doctor",
        "pack",
    }

    i = 0
    while i < len(argv):
        tok = argv[i]
        if tok == "--lang" and i + 1 < len(argv):
            explicit_lang = argv[i + 1]
            i += 2
            continue
        if tok.startswith("--lang="):
            explicit_lang = tok.split("=", 1)[1]
        elif tok == "--format" and i + 1 < len(argv):
            fmt_val = argv[i + 1]
            i += 2
            continue
        elif tok.startswith("--format="):
            fmt_val = tok.split("=", 1)[1]
        elif command is None and tok in known_cmds:
            command = tok
        i += 1
    if command == "pack" and fmt_val == "json":
        json_mode = True
    return json_mode, explicit_lang, command


def _dispatch(args: argparse.Namespace, lang: str) -> tuple[int, dict[str, Any]]:
    cmd: str = args.command
    raw_root = getattr(args, "sub_root", None) or getattr(args, "global_root", None) or "."
    root = Path(raw_root).resolve()

    if cmd == "init":
        info = init_data_dir(root)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "init",
            "code": "OK",
            "message": t("init.done", lang, data_dir=info["data_dir"]),
            **info,
        }

    if cmd == "ops-schema":
        schema_doc = get_ops_schema(lang)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "ops-schema",
            "code": "OK",
            "message": t("ops_schema.done", lang, schema=schema_doc["schema"]),
            "ops_schema": schema_doc,
        }

    if cmd == "ops-example":
        example_doc = get_ops_example(args.op_name, lang=lang)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "ops-example",
            "code": "OK",
            "message": t("ops_example.done", lang, schema=example_doc["schema"]),
            "example": example_doc,
        }

    if cmd == "doctor":
        if raw_root != "." and not root.exists():
            raise UsageError("ROOT_MISSING", "err.root_missing", root=str(root))
        doc = run_doctor(root)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "doctor",
            "code": "OK",
            "message": t(
                "doctor.done",
                lang,
                python_version=doc["python_version"],
                sqlite_version=doc["sqlite_version"],
                fts5=doc["fts5_available"],
            ),
            **doc,
        }

    data_dir = require_initialized_data_dir(root)

    if cmd == "append":
        if args.file_path is not None:
            in_path = Path(args.file_path)
            if not in_path.is_file():
                raise UsageError("FILE_NOT_FOUND", "err.file_not_found", path=str(in_path))
            try:
                raw_text = in_path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError) as exc:
                raise UsageError("INVALID_ARGS", "err.invalid_args", detail=str(exc)) from exc
        else:
            raw_text = sys.stdin.read()

        if args.allow_sensitive is not None and (not isinstance(args.allow_sensitive, str) or args.allow_sensitive.strip() == ""):
            raise BusinessError("VALIDATION_ERROR", "err.allow_sensitive_empty")

        raw_events = parse_event_input(raw_text)
        cfg = load_config(data_dir)
        redaction_warnings: list[dict[str, str]] = []
        with acquire_write_lock(data_dir):
            state, _ = load_graph_state_from_log(data_dir)
            prepared = prepare_and_validate_append_batch(
                raw_events,
                state,
                root,
                redaction_mode=cfg["redaction"],
                allow_sensitive=args.allow_sensitive,
                redaction_warnings_out=redaction_warnings,
            )
            written_files = append_prepared_events(data_dir, prepared)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "append",
            "code": "OK",
            "message": t("append.done", lang, count=len(prepared)),
            "appended_count": len(prepared),
            "event_ids": [e["id"] for e in prepared],
            "files": written_files,
            "redaction_warnings": redaction_warnings,
        }

    if cmd == "next-id":
        state, _ = load_graph_state_from_log(data_dir)
        nid = next_node_id(state, args.kind)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "next-id",
            "code": "OK",
            "message": t("next_id.done", lang, kind=args.kind, next_id=nid),
            "kind": args.kind,
            "next_id": nid,
        }

    if cmd == "apply":
        try:
            if args.expect_digest is not None and not args.commit:
                raise UsageError(
                    "INVALID_ARGS",
                    "err.invalid_args",
                    detail="--expect-digest requires --commit",
                )
            if args.file_path is not None:
                in_path = Path(args.file_path)
                if not in_path.is_file():
                    raise UsageError("FILE_NOT_FOUND", "err.file_not_found", path=str(in_path))
                try:
                    raw_text = in_path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError) as exc:
                    raise UsageError("INVALID_ARGS", "err.invalid_args", detail=str(exc)) from exc
            else:
                try:
                    raw_text = sys.stdin.read()
                except (OSError, UnicodeDecodeError) as exc:
                    raise UsageError("INVALID_ARGS", "err.invalid_args", detail=str(exc)) from exc

            if raw_text.strip() == "":
                raise BusinessError("EMPTY_INPUT", "err.empty_input")
            try:
                ops_doc = json.loads(raw_text)
            except json.JSONDecodeError as exc:
                raise BusinessError("INVALID_JSON", "err.apply_invalid_json", detail=str(exc)) from exc

            actor, actor_defaulted = resolve_actor(
                cli_type=args.actor_type,
                cli_id=args.actor_id,
                cli_model=args.model,
            )
        except QuineError as exc:
            record_apply_telemetry(
                data_dir,
                mode="commit" if args.commit else "preview",
                result="rejected",
                code=exc.code,
                ops_doc=None,
                valid_op_names=OP_SPECS,
            )
            raise
        res = apply_operations(
            root,
            data_dir,
            ops_doc,
            actor,
            commit=bool(args.commit),
            expect_digest=args.expect_digest,
            allow_sensitive=args.allow_sensitive,
        )
        actor_notice = t("apply.actor_default_notice", lang) if actor_defaulted else None
        if res["committed"]:
            msg = t("apply.commit_done", lang, op_count=res["op_count"], event_count=res["event_count"])
        else:
            msg = t("apply.preview_done", lang, op_count=res["op_count"], event_count=res["event_count"])
        out_payload: dict[str, Any] = {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "apply",
            "code": "OK",
            "message": msg,
            "actor_defaulted": actor_defaulted,
            **res,
        }
        if actor_notice is not None:
            out_payload["actor_notice"] = actor_notice
        return 0, out_payload

    if cmd == "rebuild":
        res = rebuild_projection(root, full=bool(args.full))
        formatted_errors = [format_issue(iss, lang) for iss in res["issues"]]
        if formatted_errors and not args.json_mode:
            for ferr in formatted_errors:
                sys.stderr.write(f"ERROR [{ferr['code']}]: {ferr['message']}\n")
            sys.stderr.write(
                f"ERROR [REPLAY_SKIPPED]: {t('rebuild.skipped_errors', lang, count=len(formatted_errors))}\n"
            )
            sys.stderr.flush()
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "rebuild",
            "code": "OK",
            "message": t(
                "rebuild.done",
                lang,
                mode=res["mode"],
                events=res["events"],
                nodes=res["nodes"],
            ),
            "mode": res["mode"],
            "events": res["events"],
            "nodes": res["nodes"],
            "edges": res["edges"],
            "last_event_id": res["last_event_id"],
            "fts5_available": res["fts5_available"],
            "errors": formatted_errors,
        }

    if cmd == "show":
        if args.now is not None:
            # Validate --now early
            from quine_belief.core.events import parse_date_or_iso_utc

            try:
                parse_date_or_iso_utc(args.now)
            except ValueError as exc:
                raise UsageError("INVALID_ARGS", "err.invalid_ts", value=args.now) from exc
        data = show_node(root, args.node_id, now_iso=args.now)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "show",
            "code": "OK",
            "message": t(
                "show.done",
                lang,
                node_id=data["id"],
                kind=data["kind"],
                confidence=data["confidence"],
                validity=data["validity"],
            ),
            **data,
        }

    if cmd == "why":
        if args.now is not None:
            from quine_belief.core.events import parse_date_or_iso_utc

            try:
                parse_date_or_iso_utc(args.now)
            except ValueError as exc:
                raise UsageError("INVALID_ARGS", "err.invalid_ts", value=args.now) from exc
        why_data = why_node(root, args.node_id, now_iso=args.now, lang=lang)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "why",
            "code": "OK",
            "message": t(
                "why.done",
                lang,
                node_id=why_data["id"],
                kind=why_data["kind"],
                confidence=why_data["confidence"],
                validity=why_data["validity"],
            ),
            **why_data,
        }

    if cmd == "card":
        if args.verify:
            if len(args.target) != 2:
                raise UsageError(
                    "INVALID_ARGS",
                    "err.invalid_args",
                    detail="card --verify requires exactly <ID> <digest>",
                )
            node_id, expected_digest = args.target
            card_data = get_card(root, node_id)
            actual_digest = card_data["status_digest"]
            matched = actual_digest == expected_digest
            if matched:
                return 0, {
                    "schema_version": CLI_SCHEMA_VERSION,
                    "ok": True,
                    "command": "card",
                    "code": "OK",
                    "message": t("card.verify_match", lang, node_id=node_id),
                    "verified": True,
                    "id": node_id,
                    "expected_digest": expected_digest,
                    "actual_digest": actual_digest,
                }
            return 1, {
                "schema_version": CLI_SCHEMA_VERSION,
                "ok": False,
                "command": "card",
                "code": "DIGEST_MISMATCH",
                "message": t(
                    "card.verify_mismatch",
                    lang,
                    node_id=node_id,
                    expected=expected_digest,
                    actual=actual_digest,
                ),
                "verified": False,
                "id": node_id,
                "expected_digest": expected_digest,
                "actual_digest": actual_digest,
            }

        if len(args.target) != 1:
            raise UsageError(
                "INVALID_ARGS",
                "err.invalid_args",
                detail="card requires exactly one <ID> argument",
            )
        card_data = get_card(root, args.target[0])
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "card",
            "code": "OK",
            "message": t("card.done", lang, node_id=card_data["id"]),
            **card_data,
        }

    if cmd == "impact":
        if args.simulate is not None and args.simulate_option is not None:
            raise UsageError(
                "INVALID_ARGS",
                "err.invalid_args",
                detail="cannot combine --simulate and --simulate-option",
            )
        if args.simulate_option is not None:
            dec_id, opt_key = args.simulate_option
            if args.node_id is not None and args.node_id != dec_id:
                raise UsageError(
                    "INVALID_ARGS",
                    "err.invalid_args",
                    detail="positional node_id must match --simulate-option decision ID",
                )
            imp = analyze_impact(root, dec_id, simulate_option=(dec_id, opt_key))
        else:
            if args.node_id is None:
                raise UsageError(
                    "INVALID_ARGS",
                    "err.invalid_args",
                    detail="node_id is required unless --simulate-option is provided",
                )
            imp = analyze_impact(root, args.node_id, simulate=args.simulate)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "impact",
            "code": "OK",
            "message": t(
                "impact.done",
                lang,
                node_id=imp["id"],
                will_be_out_count=len(imp["will_be_out"]),
                restored_count=len(imp["restored"]),
                will_need_review_count=len(imp["will_need_review"]),
                possible_count=len(imp["possible"]),
            ),
            **imp,
        }

    if cmd == "tree":
        if args.depth is not None and args.depth < 0:
            raise UsageError("INVALID_ARGS", "err.invalid_args", detail="--depth must be >= 0")
        if args.now is not None:
            from quine_belief.core.events import parse_date_or_iso_utc

            try:
                parse_date_or_iso_utc(args.now)
            except ValueError as exc:
                raise UsageError("INVALID_ARGS", "err.invalid_ts", value=args.now) from exc
        tree_root_id: str | None = args.from_node
        if args.view == "layers":
            if tree_root_id is not None or args.direction is not None:
                raise UsageError(
                    "INVALID_ARGS",
                    "err.invalid_args",
                    detail="cannot combine --view layers with --from <ID> or --direction",
                )
            layers_data = get_tree_layers(
                root,
                only_issues=bool(args.only_issues),
                kind=args.kind,
                delegated_only=bool(args.delegated),
                now_iso=args.now,
            )
            return 0, {
                "schema_version": CLI_SCHEMA_VERSION,
                "ok": True,
                "command": "tree",
                "code": "OK",
                "message": t("tree.layers_done", lang, node_count=layers_data["node_count"]),
                **layers_data,
            }
        if args.direction is not None and tree_root_id is None:
            raise UsageError(
                "INVALID_ARGS",
                "err.invalid_args",
                detail="--direction requires --from <ID>",
            )
        if tree_root_id is not None:
            if args.delegated:
                raise UsageError(
                    "INVALID_ARGS",
                    "err.invalid_args",
                    detail="cannot combine --delegated with --from <ID>",
                )
            if args.direction is None:
                raise UsageError(
                    "INVALID_ARGS",
                    "err.invalid_args",
                    detail="--from <ID> requires --direction up|down",
                )
            dir_data = get_tree_directed(
                root,
                tree_root_id,
                direction=args.direction,
                depth=args.depth,
                now_iso=args.now,
            )
            return 0, {
                "schema_version": CLI_SCHEMA_VERSION,
                "ok": True,
                "command": "tree",
                "code": "OK",
                "message": t(
                    "tree.directed_done",
                    lang,
                    root_id=tree_root_id,
                    direction=args.direction,
                    node_count=dir_data["node_count"],
                ),
                **dir_data,
            }
        tree_data = get_tree(
            root,
            depth=args.depth,
            only_issues=bool(args.only_issues),
            kind=args.kind,
            delegated_only=bool(args.delegated),
            now_iso=args.now,
        )
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "tree",
            "code": "OK",
            "view": "forest",
            "message": t(
                "tree.done",
                lang,
                node_count=tree_data["node_count"],
                root_count=tree_data["root_count"],
            ),
            **tree_data,
        }

    if cmd == "questions":
        q_data = list_questions(root, open_only=bool(args.open_only))
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "questions",
            "code": "OK",
            "message": t("questions.done", lang, count=q_data["count"]),
            **q_data,
        }

    if cmd == "stats":
        st_data = compute_stats(root)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "stats",
            "code": "OK",
            "message": t("stats.done", lang, total_calls=st_data["total_calls"]),
            **st_data,
        }

    if cmd == "check":
        if args.now is not None:
            from quine_belief.core.events import parse_date_or_iso_utc

            try:
                parse_date_or_iso_utc(args.now)
            except ValueError as exc:
                raise UsageError("INVALID_ARGS", "err.invalid_ts", value=args.now) from exc
        transcript_paths = [Path(p) for p in args.transcript_files] if args.transcript_files else None
        res = run_check(root, now_iso=args.now, transcript_paths=transcript_paths)
        err_list = [format_issue(iss, lang) for iss in res["errors"]]
        warn_list = [format_issue(iss, lang) for iss in res["warnings"]]
        err_counts: dict[str, int] = {}
        for item in err_list:
            c = str(item["code"])
            err_counts[c] = err_counts.get(c, 0) + 1
        warn_counts: dict[str, int] = {}
        for item in warn_list:
            c = str(item["code"])
            warn_counts[c] = warn_counts.get(c, 0) + 1
        by_code: dict[str, int] = dict(err_counts)
        for c, n in warn_counts.items():
            by_code[c] = by_code.get(c, 0) + n
        findings = err_list + warn_list
        ok = len(err_list) == 0
        exit_code = 0 if ok else 1
        code = "OK" if ok else "CHECK_FAILED"
        msg = (
            t("check.passed", lang, warnings=len(warn_list))
            if ok
            else t("check.failed", lang, errors=len(err_list), warnings=len(warn_list))
        )
        return exit_code, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": ok,
            "command": "check",
            "code": code,
            "message": msg,
            "now": res["now"],
            "nodes": res["nodes"],
            "edges": res["edges"],
            "events": res["events"],
            "error_count": len(err_list),
            "warning_count": len(warn_list),
            "counts": {
                "total": len(findings),
                "error_total": len(err_list),
                "warning_total": len(warn_list),
                "errors": err_counts,
                "warnings": warn_counts,
                "by_code": by_code,
            },
            "errors": err_list,
            "warnings": warn_list,
            "findings": findings,
            "verbose": bool(args.verbose),
        }

    if cmd == "render":
        res = render_views(root, lang=lang)
        return 0, {
            "schema_version": CLI_SCHEMA_VERSION,
            "ok": True,
            "command": "render",
            "code": "OK",
            "message": t("render.done", lang, views_dir=res["views_dir"]),
            **res,
        }

    if cmd == "pack":
        raw_json_flag = bool(getattr(args, "json_mode", False))
        raw_fmt = getattr(args, "format", None)
        if raw_json_flag and raw_fmt == "md":
            raise UsageError(
                "INVALID_ARGS",
                "err.invalid_args",
                detail="cannot combine --json with --format md",
            )
        fmt = "json" if (raw_json_flag or raw_fmt == "json") else "md"
        res = build_pack(
            root,
            lang=lang,
            fmt=fmt,
            now_iso=getattr(args, "now", None),
            max_chars=getattr(args, "max_chars", None),
        )
        return 0, res

    raise UsageError("INVALID_ARGS", "err.invalid_args", detail=f"unknown command {cmd!r}")


def main(argv: Sequence[str] | None = None) -> int:
    """Execute Quine CLI with clean exit codes and zero uncaught tracebacks."""
    configure_utf8_stdio()
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    json_mode, explicit_lang, pre_cmd = _preparse_flags(raw_argv)

    try:
        lang = resolve_lang(explicit_lang if explicit_lang in ("en", "zh") else None)
    except QuineError:
        lang = "en"

    if sys.version_info < (3, 12):
        emit_error(
            code="PYTHON_VERSION_UNSUPPORTED",
            message=t("err.python_version", lang, version=platform.python_version()),
            command=pre_cmd,
            json_mode=json_mode,
        )
        return 2

    parser = _build_parser()
    try:
        args = parser.parse_args(raw_argv)
        lang = resolve_lang(getattr(args, "lang", None))
        pre_cmd = getattr(args, "command", pre_cmd)
        json_mode = bool(getattr(args, "json_mode", False)) or (
            pre_cmd == "pack" and getattr(args, "format", None) == "json"
        )
        exit_code, result = _dispatch(args, lang)
        if json_mode:
            emit_json(result)
        else:
            if exit_code == 0:
                emit_human_result(args.command, result, lang)
            elif args.command == "check":
                emit_human_result(args.command, result, lang)
                sys.stderr.write(f"ERROR [{result['code']}]: {result['message']}\n")
                sys.stderr.flush()
            else:
                emit_error(
                    code=str(result["code"]),
                    message=str(result["message"]),
                    command=args.command,
                    json_mode=False,
                )
        return exit_code
    except QuineError as exc:
        err_params = dict(exc.params)
        if "inner_key" in err_params and "inner_params" in err_params:
            inner_key = str(err_params.pop("inner_key"))
            inner_params = dict(err_params.pop("inner_params"))
            err_params["detail"] = t(inner_key, lang, **inner_params)
        msg = t(exc.msg_key, lang, **err_params)
        emit_error(code=exc.code, message=msg, command=pre_cmd, json_mode=json_mode)
        return exc.exit_code
    except SystemExit as exc:
        # Handle --help and --version clean exit 0
        code_val = exc.code if isinstance(exc.code, int) else 0
        return code_val
    except Exception as exc:
        msg = t("err.internal", lang, detail=f"{type(exc).__name__}: {exc}")
        emit_error(code="INTERNAL_ERROR", message=msg, command=pre_cmd, json_mode=json_mode)
        return 2


def entrypoint() -> int:
    return main()
