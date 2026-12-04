"""Path sandboxing, whitespace normalization, excerpt matching, and SHA-256 helpers."""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path, PurePosixPath, PureWindowsPath

from quine_belief.core.errors import BusinessError

_SEP_SPLIT_RE = re.compile(r"[\\/]+")
_REPO_REF_EXTENSIONS = frozenset(
    {
        "md",
        "txt",
        "json",
        "jsonl",
        "py",
        "toml",
        "yaml",
        "yml",
        "csv",
        "log",
        "sqlite3",
        "rst",
        "html",
        "pdf",
        "docx",
        "ini",
        "cfg",
    }
)
_PROSE_PUNCTUATION = frozenset(",;:!?()[]{}<>\"'`，。；：！？（）【】《》“”‘’、…")


def normalize_whitespace(text: str) -> str:
    """Collapse all whitespace runs into single spaces and strip ends."""
    return " ".join(text.split())


def count_normalized_matches(file_text: str, excerpt: str) -> int:
    """Count occurrences of whitespace-normalized excerpt inside normalized file_text."""
    norm_excerpt = normalize_whitespace(excerpt)
    if not norm_excerpt:
        return 0
    norm_file = normalize_whitespace(file_text)
    count = 0
    start = 0
    while True:
        pos = norm_file.find(norm_excerpt, start)
        if pos == -1:
            break
        count += 1
        start = pos + 1
    return count


def sha256_file(path: Path) -> str:
    """Compute lowercase SHA-256 hex digest of a file."""
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def validate_relative_sandbox_path(project_root: Path, rel_path: str) -> Path:
    """Validate rel_path is relative, has no '..' or escape, and resolves to a file inside project_root."""
    if not isinstance(rel_path, str) or not rel_path or "\x00" in rel_path:
        raise BusinessError(
            "SANDBOX_VIOLATION",
            "err.sandbox_violation",
            path=str(rel_path),
            detail="empty or invalid path string",
        )

    if (
        rel_path.startswith(("/", "\\"))
        or Path(rel_path).is_absolute()
        or PurePosixPath(rel_path).is_absolute()
        or PureWindowsPath(rel_path).is_absolute()
        or PureWindowsPath(rel_path).drive != ""
    ):
        raise BusinessError(
            "SANDBOX_VIOLATION",
            "err.sandbox_violation",
            path=rel_path,
            detail="absolute paths are forbidden",
        )

    parts = [p for p in _SEP_SPLIT_RE.split(rel_path) if p != ""]
    if not parts or any(part == ".." for part in parts):
        raise BusinessError(
            "SANDBOX_VIOLATION",
            "err.sandbox_violation",
            path=rel_path,
            detail="parent directory traversal ('..') is forbidden",
        )

    root_real = Path(os.path.realpath(project_root))
    candidate = root_real.joinpath(*parts)
    target_real = Path(os.path.realpath(candidate))

    if target_real == root_real or not target_real.is_relative_to(root_real):
        raise BusinessError(
            "SANDBOX_VIOLATION",
            "err.sandbox_violation",
            path=rel_path,
            detail="resolved path escapes project root",
        )

    if not target_real.exists():
        raise BusinessError(
            "EVIDENCE_FILE_MISSING",
            "err.evidence_file_unreadable",
            path=rel_path,
            detail="file does not exist",
        )

    if not target_real.is_file():
        raise BusinessError(
            "SANDBOX_VIOLATION",
            "err.sandbox_violation",
            path=rel_path,
            detail="target is not a regular file",
        )

    return target_real


def verify_evidence_for_append(
    project_root: Path, rel_path: str, excerpt: str | None, provided_sha256: str | None
) -> str:
    """Validate evidence path and unique excerpt match for append; return computed file SHA-256."""
    if not isinstance(excerpt, str) or not normalize_whitespace(excerpt):
        raise BusinessError(
            "EXCERPT_REQUIRED",
            "err.excerpt_required",
            path=rel_path,
        )

    target_real = validate_relative_sandbox_path(project_root, rel_path)
    try:
        content = target_real.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise BusinessError(
            "EVIDENCE_UNREADABLE",
            "err.evidence_file_unreadable",
            path=rel_path,
            detail=str(exc),
        ) from exc

    matches = count_normalized_matches(content, excerpt)
    if matches != 1:
        raise BusinessError(
            "EXCERPT_NOT_UNIQUE",
            "err.excerpt_not_unique",
            path=rel_path,
            count=matches,
        )

    actual_sha = sha256_file(target_real)
    if provided_sha256 is not None and provided_sha256 != actual_sha:
        raise BusinessError(
            "FILE_SHA256_MISMATCH",
            "err.file_sha256_mismatch",
            path=rel_path,
        )
    return actual_sha


def check_evidence_file_state(
    project_root: Path, rel_path: str, excerpt: str | None, recorded_sha256: str | None
) -> tuple[str, str | None, int]:
    """Check stored evidence file on disk.

    Returns (status, actual_sha256, match_count) where status is one of:
      - 'ok'
      - 'stale' (sha256 changed on disk)
      - 'excerpt_mismatch' (sha256 unchanged, but excerpt matches != 1)
      - 'sandbox_violation'
      - 'missing_or_unreadable'
    """
    try:
        target_real = validate_relative_sandbox_path(project_root, rel_path)
    except BusinessError as exc:
        if exc.code == "SANDBOX_VIOLATION":
            return ("sandbox_violation", None, 0)
        return ("missing_or_unreadable", None, 0)

    try:
        actual_sha = sha256_file(target_real)
        content = target_real.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ("missing_or_unreadable", None, 0)

    matches = count_normalized_matches(content, excerpt or "")
    if recorded_sha256 is not None and actual_sha != recorded_sha256:
        return ("stale", actual_sha, matches)
    if matches != 1:
        return ("excerpt_mismatch", actual_sha, matches)
    return ("ok", actual_sha, matches)


def is_repo_relative_ref(project_root: Path, ref: str) -> bool:
    """Return True if source.ref represents a repository-relative file reference rather than prose/URI."""
    if not isinstance(ref, str) or "\n" in ref or "\r" in ref or "\x00" in ref:
        return False
    candidate = ref.strip()
    if not candidate or "://" in candidate:
        return False

    try:
        validate_relative_sandbox_path(project_root, candidate)
        return True
    except BusinessError:
        pass

    if any(ch.isspace() or ch in _PROSE_PUNCTUATION for ch in candidate):
        return False

    last_seg = _SEP_SPLIT_RE.split(candidate)[-1]
    if "." in last_seg and not last_seg.startswith(".") and not last_seg.endswith("."):
        ext = last_seg.rsplit(".", 1)[1].lower()
        if ext in _REPO_REF_EXTENSIONS:
            return True

    if candidate.startswith(("./", "../", ".\\", "..\\")):
        return True

    if "/" in candidate or "\\" in candidate:
        if not candidate.startswith(("/", "\\")) and PureWindowsPath(candidate).drive == "":
            first_seg = _SEP_SPLIT_RE.split(candidate, maxsplit=1)[0]
            if first_seg and first_seg not in (".", ".."):
                try:
                    root_real = Path(os.path.realpath(project_root))
                    dir_real = Path(os.path.realpath(root_real / first_seg))
                    if dir_real != root_real and dir_real.is_relative_to(root_real) and dir_real.is_dir():
                        return True
                except OSError:
                    pass

    return False


def check_quote_in_repo_file(project_root: Path, rel_path: str, quote: str | None) -> tuple[bool, int]:
    """Verify quote matches uniquely (whitespace-normalized) inside rel_path under project_root."""
    if not isinstance(quote, str) or not normalize_whitespace(quote):
        return False, 0
    try:
        target_real = validate_relative_sandbox_path(project_root, rel_path)
        content = target_real.read_text(encoding="utf-8")
    except (BusinessError, OSError, UnicodeDecodeError):
        return False, 0
    matches = count_normalized_matches(content, quote)
    return matches == 1, matches
