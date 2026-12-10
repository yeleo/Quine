#!/usr/bin/env python3
"""Verify bilingual documentation SHA-256 parity between English sources and Chinese translations."""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

DOC_PAIRS: tuple[tuple[str, str], ...] = (
    ("README.md", "README.zh-CN.md"),
    ("CHANGELOG.md", "CHANGELOG.zh-CN.md"),
    ("docs/en/install.md", "docs/zh/install.md"),
    ("docs/en/data-model.md", "docs/zh/data-model.md"),
    ("docs/en/cli.md", "docs/zh/cli.md"),
    ("docs/en/dialogue-protocol.md", "docs/zh/dialogue-protocol.md"),
    ("docs/en/dialogue-examples.md", "docs/zh/dialogue-examples.md"),
    ("docs/en/related-work.md", "docs/zh/related-work.md"),
    ("docs/en/adapters.md", "docs/zh/adapters.md"),
    ("docs/en/evaluation-plan.md", "docs/zh/evaluation-plan.md"),
    ("docs/en/literature.md", "docs/zh/literature.md"),
    ("docs/en/trust-model-transcripts.md", "docs/zh/trust-model-transcripts.md"),
    ("docs/en/design-review-rule.md", "docs/zh/design-review-rule.md"),
)

HEADER_RE = re.compile(r"^<!--\s*source-sha256:\s*([0-9a-f]{64})\s*-->\s*$")


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_parity(repo_root: Path) -> tuple[bool, list[str]]:
    messages: list[str] = []
    ok = True

    for en_rel, zh_rel in DOC_PAIRS:
        en_path = repo_root / en_rel
        zh_path = repo_root / zh_rel
        if not en_path.is_file():
            ok = False
            messages.append(f"Missing English source: {en_rel}")
            continue
        if not zh_path.is_file():
            ok = False
            messages.append(f"译文缺失 ({zh_rel}): missing translation file")
            continue

        expected_sha = file_sha256(en_path)
        first_line = zh_path.read_text(encoding="utf-8").splitlines()[0] if zh_path.stat().st_size > 0 else ""
        match = HEADER_RE.match(first_line)
        if not match:
            ok = False
            messages.append(
                f"译文过期 ({zh_rel}): missing source-sha256 header (expected {expected_sha})"
            )
            continue

        recorded_sha = match.group(1)
        if recorded_sha != expected_sha:
            ok = False
            messages.append(
                f"译文过期 ({zh_rel}): source sha256 changed (recorded {recorded_sha}, actual {expected_sha})"
            )
        else:
            messages.append(f"OK: {zh_rel} matches {en_rel} ({expected_sha[:12]}...)")

    return ok, messages


def _configure_utf8_stdio() -> None:
    """Force UTF-8 encoding on stdout and stderr regardless of Windows code page."""
    for stream_name in ("stdout", "stderr"):
        stream = getattr(sys, stream_name, None)
        if stream is not None and hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def main() -> int:
    _configure_utf8_stdio()
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    ok, messages = check_parity(root)
    for msg in messages:
        print(msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
