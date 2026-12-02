#!/usr/bin/env python3
"""Scan git commit metadata, annotated tags, historical blobs, and tracked files using local untracked patterns."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any


def _configure_utf8_stdio() -> None:
    """Force UTF-8 encoding on stdout and stderr regardless of Windows code page."""
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _git(repo: Path, args: list[str]) -> bytes:
    return subprocess.check_output(["git", *args], cwd=repo)


def _match_text(
    text: str,
    patterns: list[tuple[str, str, re.Pattern[str]]],
    email_allowlist: set[str],
    literal_allowlist: set[str],
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for pid, kind, rx in patterns:
        hits = 0
        for m in rx.finditer(text):
            val = m.group(0)
            if val in literal_allowlist:
                continue
            if kind == "email_regex" and val in email_allowlist:
                continue
            hits += 1
        if hits:
            counts[pid] = hits
    return counts


def scan_repository(repo_root: Path, patterns_path: Path) -> dict[str, Any]:
    """Scan commits, annotated tag objects, unique git blobs, and tracked files without echoing secrets."""
    raw_cfg = patterns_path.read_bytes()
    cfg = json.loads(raw_cfg.decode("utf-8"))
    email_allowlist = set(cfg.get("email_allowlist", []))
    literal_allowlist = set(cfg.get("literal_allowlist", []))
    patterns: list[tuple[str, str, re.Pattern[str]]] = [
        (str(p["id"]), str(p.get("kind", "regex")), re.compile(str(p["pattern"])))
        for p in cfg.get("patterns", [])
    ]

    head_sha = _git(repo_root, ["rev-parse", "HEAD"]).decode("utf-8").strip()
    commit_shas = _git(repo_root, ["rev-list", "--all"]).decode("utf-8").splitlines()

    results: dict[str, dict[str, Any]] = {
        pid: {
            "commit_meta_matches": 0,
            "tag_object_matches": 0,
            "tag_names": [],
            "blob_matches": 0,
            "blob_shas": [],
            "worktree_matches": 0,
            "worktree_locations": [],
        }
        for pid, _, _ in patterns
    }

    # 1. Commit metadata across all commits
    raw_meta = _git(repo_root, ["log", "--all", "--format=%H|%ae|%ce|%an|%cn|%B%x00"]).decode(
        "utf-8", errors="replace"
    )
    for rec in raw_meta.split("\x00"):
        if not rec.strip():
            continue
        for pid, cnt in _match_text(rec, patterns, email_allowlist, literal_allowlist).items():
            results[pid]["commit_meta_matches"] += cnt

    # 2. Annotated tag objects across refs/tags
    tag_lines = _git(
        repo_root, ["for-each-ref", "refs/tags", "--format=%(objecttype) %(objectname) %(refname)"]
    ).decode("utf-8").splitlines()
    tag_objects_scanned = 0
    for ln in tag_lines:
        parts = ln.split(" ", 2)
        if len(parts) != 3:
            continue
        obj_type, obj_sha, ref_name = parts
        if obj_type != "tag":
            continue
        tag_objects_scanned += 1
        tag_body = _git(repo_root, ["cat-file", "-p", obj_sha]).decode("utf-8", errors="replace")
        for pid, cnt in _match_text(tag_body, patterns, email_allowlist, literal_allowlist).items():
            results[pid]["tag_object_matches"] += cnt
            if ref_name not in results[pid]["tag_names"]:
                results[pid]["tag_names"].append(ref_name)

    # 3. All unique git blobs across all commits and tags
    obj_lines = _git(repo_root, ["rev-list", "--all", "--tags", "--objects"]).decode(
        "utf-8", errors="replace"
    ).splitlines()
    obj_ids = "\n".join(ln.split(" ", 1)[0] for ln in obj_lines if ln.strip()) + "\n"
    batch_proc = subprocess.run(
        ["git", "cat-file", "--batch-check=%(objecttype) %(objectname)"],
        input=obj_ids,
        cwd=repo_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    blobs = sorted(
        {ln.split()[1] for ln in batch_proc.stdout.splitlines() if ln.startswith("blob ")}
    )
    for sha in blobs:
        txt = _git(repo_root, ["cat-file", "-p", sha]).decode("utf-8", errors="replace")
        for pid, cnt in _match_text(txt, patterns, email_allowlist, literal_allowlist).items():
            results[pid]["blob_matches"] += cnt
            results[pid]["blob_shas"].append(sha[:7])

    # 4. Current tracked working tree files
    tracked = _git(repo_root, ["ls-files"]).decode("utf-8").splitlines()
    for rel in tracked:
        txt = (repo_root / rel).read_text(encoding="utf-8", errors="replace")
        for line_no, line in enumerate(txt.splitlines(), start=1):
            for pid, cnt in _match_text(line, patterns, email_allowlist, literal_allowlist).items():
                results[pid]["worktree_matches"] += cnt
                results[pid]["worktree_locations"].append([rel, line_no])

    for entry in results.values():
        entry["tag_names"].sort()
        entry["blob_shas"] = sorted(set(entry["blob_shas"]))

    return {
        "head": head_sha,
        "commits_scanned": len(commit_shas),
        "tag_objects_scanned": tag_objects_scanned,
        "blobs_scanned": len(blobs),
        "tracked_files_scanned": len(tracked),
        "pattern_count": len(patterns),
        "patterns_file_sha256": hashlib.sha256(raw_cfg).hexdigest(),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Privacy scan over git commits, annotated tags, historical blobs, and tracked files."
    )
    parser.add_argument("--patterns", required=True, help="Path to local untracked JSON patterns file")
    parser.add_argument("--repo", default=".", help="Git repository root (default: .)")
    parser.add_argument("--json", action="store_true", help="Emit compact single-line JSON")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo).resolve()
    patterns_path = Path(args.patterns).resolve()
    report = scan_repository(repo_root, patterns_path)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
