"""Invocation-level privacy-safe telemetry logging and stats aggregation for Quine."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from quine_belief.core.errors import BusinessError
from quine_belief.core.events import format_utc_iso_ms, utc_now_ms
from quine_belief.core.store import acquire_write_lock, get_data_dir, load_config

TELEMETRY_DIR_NAME = "telemetry"
APPLY_LOG_FILENAME = "apply.jsonl"


def get_apply_telemetry_path(data_dir: Path) -> Path:
    return data_dir / TELEMETRY_DIR_NAME / APPLY_LOG_FILENAME


def _extract_safe_counts(ops_doc: Any, valid_op_names: frozenset[str] | set[str]) -> tuple[dict[str, int], dict[str, int]]:
    ops_counts: dict[str, int] = {}
    readback_counts: dict[str, int] = {"accepted_as_is": 0, "edited": 0}
    if not isinstance(ops_doc, dict):
        return ops_counts, readback_counts
    ops_list = ops_doc.get("ops")
    if not isinstance(ops_list, list):
        return ops_counts, readback_counts

    for item in ops_list:
        if isinstance(item, dict):
            raw_op = item.get("op")
            op_key = raw_op if isinstance(raw_op, str) and raw_op in valid_op_names else "<invalid>"
            ops_counts[op_key] = ops_counts.get(op_key, 0) + 1
            src = item.get("source")
            if isinstance(src, dict):
                conf = src.get("confirmation")
                if isinstance(conf, dict):
                    fr = conf.get("first_reaction")
                    if fr == "accepted_as_is":
                        readback_counts["accepted_as_is"] += 1
                    elif fr == "edited":
                        readback_counts["edited"] += 1
        else:
            ops_counts["<invalid>"] = ops_counts.get("<invalid>", 0) + 1

    return ops_counts, readback_counts


def record_apply_telemetry(
    data_dir: Path,
    *,
    mode: str,
    result: str,
    code: str | None,
    ops_doc: Any,
    valid_op_names: frozenset[str] | set[str],
    ts_str: str | None = None,
) -> None:
    """Append one privacy-safe counts/code record to quine-data/telemetry/apply.jsonl when telemetry=on."""
    try:
        cfg = load_config(data_dir)
    except BusinessError:
        return
    if cfg.get("telemetry", "on") != "on":
        return

    ops_counts, readback_counts = _extract_safe_counts(ops_doc, valid_op_names)
    entry: dict[str, Any] = {
        "ts": ts_str or format_utc_iso_ms(utc_now_ms()),
        "mode": mode,
        "result": result,
        "ops": ops_counts,
        "readback": readback_counts,
    }
    if result == "rejected" and code:
        entry["code"] = str(code)

    line_bytes = (json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")
    tel_path = get_apply_telemetry_path(data_dir)
    tel_path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY

    with acquire_write_lock(data_dir):
        fd = os.open(os.fspath(tel_path), flags, 0o644)
        try:
            written = os.write(fd, line_bytes)
            if written != len(line_bytes):
                raise OSError(f"Partial telemetry write ({written} != {len(line_bytes)})")
            os.fsync(fd)
        finally:
            os.close(fd)


def _finalize_readback(accepted: int, edited: int) -> dict[str, Any]:
    total = accepted + edited
    if total == 0:
        return {
            "accepted_as_is": 0,
            "edited": 0,
            "total_with_reaction": 0,
            "accepted_ratio": None,
            "edited_ratio": None,
        }
    return {
        "accepted_as_is": accepted,
        "edited": edited,
        "total_with_reaction": total,
        "accepted_ratio": round(accepted / total, 4),
        "edited_ratio": round(edited / total, 4),
    }


def compute_stats(project_root: Path) -> dict[str, Any]:
    """Summarize apply telemetry (preview/commit counts, rejections by code, and readback ratios)."""
    data_dir = get_data_dir(project_root)
    tel_path = get_apply_telemetry_path(data_dir)

    total_calls = 0
    preview_count = 0
    preview_ok_count = 0
    preview_rejected_count = 0
    commit_count = 0
    commit_ok_count = 0
    commit_rejected_count = 0
    rejected_count = 0
    rejected_by_code: dict[str, int] = {}
    committed_ops: dict[str, int] = {}
    committed_accepted = 0
    committed_edited = 0
    all_accepted = 0
    all_edited = 0

    if tel_path.is_file():
        raw_text = tel_path.read_text(encoding="utf-8")
        for raw_line in raw_text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue

            total_calls += 1
            mode = rec.get("mode")
            result = rec.get("result")

            if mode == "preview":
                preview_count += 1
                if result == "ok":
                    preview_ok_count += 1
                elif result == "rejected":
                    preview_rejected_count += 1
            elif mode == "commit":
                commit_count += 1
                if result == "ok":
                    commit_ok_count += 1
                elif result == "rejected":
                    commit_rejected_count += 1

            if result == "rejected":
                rejected_count += 1
                err_code = str(rec.get("code") or "UNKNOWN")
                rejected_by_code[err_code] = rejected_by_code.get(err_code, 0) + 1

            rb = rec.get("readback")
            if isinstance(rb, dict):
                acc = int(rb.get("accepted_as_is", 0) or 0)
                ed = int(rb.get("edited", 0) or 0)
                all_accepted += acc
                all_edited += ed
                if mode == "commit" and result == "ok":
                    committed_accepted += acc
                    committed_edited += ed

            if mode == "commit" and result == "ok":
                ops_map = rec.get("ops")
                if isinstance(ops_map, dict):
                    for k, v in ops_map.items():
                        committed_ops[str(k)] = committed_ops.get(str(k), 0) + int(v)

    return {
        "read_only": True,
        "telemetry_path": str(tel_path),
        "total_calls": total_calls,
        "preview_count": preview_count,
        "preview_ok_count": preview_ok_count,
        "preview_rejected_count": preview_rejected_count,
        "commit_count": commit_count,
        "commit_ok_count": commit_ok_count,
        "commit_rejected_count": commit_rejected_count,
        "rejected_count": rejected_count,
        "rejected_by_code": {k: rejected_by_code[k] for k in sorted(rejected_by_code)},
        "committed_ops": {k: committed_ops[k] for k in sorted(committed_ops)},
        "readback": _finalize_readback(committed_accepted, committed_edited),
        "readback_all_invocations": _finalize_readback(all_accepted, all_edited),
    }
