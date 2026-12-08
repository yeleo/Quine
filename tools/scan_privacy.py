#!/usr/bin/env python3
"""Scan git commit metadata, annotated tags, historical blobs, and worktree files without echoing secrets."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

_SKIP_FALLBACK_DIRS = frozenset({".git", "__pycache__", ".cache", ".pytest_cache", ".venv", "venv"})
_SKIP_FALLBACK_SUFFIXES = frozenset({".pyc", ".pyo", ".sqlite", ".sqlite3", ".db", ".png", ".jpg", ".zst"})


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


def _load_patterns_config(
    patterns_path: Path,
) -> tuple[
    list[tuple[str, str, re.Pattern[str]]],
    set[str],
    tuple[str, ...],
    dict[str | None, list[str]],
    str,
]:
    raw_cfg = patterns_path.read_bytes()
    cfg = json.loads(raw_cfg.decode("utf-8-sig"))
    cfg_sha256 = hashlib.sha256(raw_cfg).hexdigest()

    email_allowlist = {str(x) for x in cfg.get("email_allowlist", [])}
    email_suffix_allowlist = tuple(str(x).lower() for x in cfg.get("email_suffix_allowlist", []))

    literal_allowlist: dict[str | None, list[str]] = {}
    for entry in cfg.get("literal_allowlist", []):
        if isinstance(entry, str):
            literal_allowlist.setdefault(None, []).append(entry)
        elif isinstance(entry, dict) and isinstance(entry.get("substring"), str):
            rel = entry.get("path")
            key = str(rel).replace("\\", "/") if isinstance(rel, str) else None
            literal_allowlist.setdefault(key, []).append(entry["substring"])

    patterns: list[tuple[str, str, re.Pattern[str]]] = [
        (str(p["id"]), str(p.get("kind", "regex")), re.compile(str(p["pattern"])))
        for p in cfg.get("patterns", [])
    ]
    return patterns, email_allowlist, email_suffix_allowlist, literal_allowlist, cfg_sha256


def _strip_whitelisted_substrings(
    text: str, rel_path: str | None, literal_allowlist: dict[str | None, list[str]]
) -> str:
    cleaned = text
    for sub in literal_allowlist.get(None, ()):
        if sub in cleaned:
            cleaned = cleaned.replace(sub, " ")
    if rel_path is not None:
        norm_rel = rel_path.replace("\\", "/")
        for sub in literal_allowlist.get(norm_rel, ()):
            if sub in cleaned:
                cleaned = cleaned.replace(sub, " ")
    return cleaned


def _match_text(
    text: str,
    patterns: list[tuple[str, str, re.Pattern[str]]],
    email_allowlist: set[str],
    email_suffix_allowlist: tuple[str, ...],
    literal_allowlist: dict[str | None, list[str]],
    *,
    rel_path: str | None = None,
) -> dict[str, int]:
    cleaned = _strip_whitelisted_substrings(text, rel_path, literal_allowlist)
    counts: dict[str, int] = {}
    for pid, kind, rx in patterns:
        hits = 0
        for m in rx.finditer(cleaned):
            val = m.group(0)
            if kind == "email_regex":
                low = val.lower()
                if val in email_allowlist or any(low.endswith(sfx) for sfx in email_suffix_allowlist):
                    continue
            hits += 1
        if hits:
            counts[pid] = hits
    return counts


def iter_worktree_files(root: Path) -> tuple[list[str], str]:
    """Return sorted relative POSIX file paths via git ls-files, falling back to text-file traversal without .git."""
    if (root / ".git").exists():
        try:
            raw = _git(root, ["ls-files", "-z"])
            rels = sorted(
                p.decode("utf-8", errors="replace").replace("\\", "/")
                for p in raw.split(b"\x00")
                if p
            )
            return rels, "git_ls_files"
        except (OSError, subprocess.SubprocessError):
            pass

    rels_fb: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in _SKIP_FALLBACK_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.suffix.lower() in _SKIP_FALLBACK_SUFFIXES:
                continue
            try:
                raw_bytes = fpath.read_bytes()
            except OSError:
                continue
            if b"\x00" in raw_bytes:
                continue
            rels_fb.append(fpath.relative_to(root).as_posix())
    return sorted(rels_fb), "filesystem_walk"


def scan_worktree(root: Path, patterns_path: Path) -> dict[str, Any]:
    """Scan current worktree files without git history; never echoes matched text."""
    (
        patterns,
        email_allowlist,
        email_suffix_allowlist,
        literal_allowlist,
        cfg_sha256,
    ) = _load_patterns_config(patterns_path)
    files, discovery_mode = iter_worktree_files(root)

    findings: list[dict[str, Any]] = []
    counts_by_pattern: dict[str, int] = {pid: 0 for pid, _, _ in patterns}
    for rel in files:
        fpath = root / rel
        if not fpath.is_file():
            continue
        try:
            raw_bytes = fpath.read_bytes()
        except OSError:
            continue
        if b"\x00" in raw_bytes:
            continue
        txt = raw_bytes.decode("utf-8", errors="replace")
        for line_no, line in enumerate(txt.splitlines(), start=1):
            line_hits = _match_text(
                line,
                patterns,
                email_allowlist,
                email_suffix_allowlist,
                literal_allowlist,
                rel_path=rel,
            )
            for pid, cnt in line_hits.items():
                counts_by_pattern[pid] += cnt
                findings.append({"path": rel, "line": line_no, "pattern_id": pid, "count": cnt})

    return {
        "root": root.name,
        "discovery_mode": discovery_mode,
        "files_scanned": len(files),
        "pattern_count": len(patterns),
        "patterns_file_sha256": cfg_sha256,
        "total_matches": sum(counts_by_pattern.values()),
        "counts_by_pattern": counts_by_pattern,
        "findings": findings,
    }


def scan_repository(repo_root: Path, patterns_path: Path) -> dict[str, Any]:
    """Scan commits, annotated tag objects, unique git blobs, and tracked files without echoing matched text."""
    (
        patterns,
        email_allowlist,
        email_suffix_allowlist,
        literal_allowlist,
        cfg_sha256,
    ) = _load_patterns_config(patterns_path)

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
        for pid, cnt in _match_text(
            rec, patterns, email_allowlist, email_suffix_allowlist, literal_allowlist
        ).items():
            results[pid]["commit_meta_matches"] += cnt

    # 2. Annotated tag objects across refs/tags
    tag_lines = (
        _git(repo_root, ["for-each-ref", "refs/tags", "--format=%(objecttype) %(objectname) %(refname)"])
        .decode("utf-8")
        .splitlines()
    )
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
        for pid, cnt in _match_text(
            tag_body, patterns, email_allowlist, email_suffix_allowlist, literal_allowlist
        ).items():
            results[pid]["tag_object_matches"] += cnt
            if ref_name not in results[pid]["tag_names"]:
                results[pid]["tag_names"].append(ref_name)

    # 3. All unique git blobs across all commits and tags
    obj_lines = (
        _git(repo_root, ["rev-list", "--all", "--tags", "--objects"])
        .decode("utf-8", errors="replace")
        .splitlines()
    )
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
    blobs = sorted({ln.split()[1] for ln in batch_proc.stdout.splitlines() if ln.startswith("blob ")})
    for sha in blobs:
        txt = _git(repo_root, ["cat-file", "-p", sha]).decode("utf-8", errors="replace")
        for pid, cnt in _match_text(
            txt, patterns, email_allowlist, email_suffix_allowlist, literal_allowlist
        ).items():
            results[pid]["blob_matches"] += cnt
            results[pid]["blob_shas"].append(sha[:7])

    # 4. Current tracked working tree files (via scan_worktree)
    wt_report = scan_worktree(repo_root, patterns_path)
    for finding in wt_report["findings"]:
        pid = str(finding["pattern_id"])
        results[pid]["worktree_matches"] += int(finding["count"])
        results[pid]["worktree_locations"].append([finding["path"], finding["line"]])

    for entry in results.values():
        entry["tag_names"].sort()
        entry["blob_shas"] = sorted(set(entry["blob_shas"]))

    return {
        "head": head_sha,
        "commits_scanned": len(commit_shas),
        "tag_objects_scanned": tag_objects_scanned,
        "blobs_scanned": len(blobs),
        "tracked_files_scanned": wt_report["files_scanned"],
        "pattern_count": len(patterns),
        "patterns_file_sha256": cfg_sha256,
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(
        description="Privacy scan over git commits, annotated tags, historical blobs, and worktree files."
    )
    parser.add_argument("--patterns", required=True, help="Path to JSON patterns file")
    parser.add_argument("--repo", default=".", help="Repository or extracted directory root (default: .)")
    parser.add_argument("--worktree-only", action="store_true", help="Scan worktree files only (works without .git)")
    parser.add_argument("--fail-on-worktree", action="store_true", help="Exit 1 if any worktree match is found")
    parser.add_argument("--json", action="store_true", help="Emit compact single-line JSON")
    args = parser.parse_args(argv)

    repo_root = Path(args.repo).resolve()
    patterns_path = Path(args.patterns).resolve()
    if args.worktree_only:
        report = scan_worktree(repo_root, patterns_path)
        worktree_hits = int(report["total_matches"])
    else:
        report = scan_repository(repo_root, patterns_path)
        worktree_hits = sum(int(v["worktree_matches"]) for v in report["results"].values())

    if args.json:
        print(json.dumps(report, ensure_ascii=False, separators=(",", ":")))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.fail_on_worktree and worktree_hits > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
