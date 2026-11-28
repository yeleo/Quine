"""Conservative heuristic sensitive-data pattern detection for Quine event text fields.

NOTE: Heuristic regex matching has both false positives and false negatives and is NOT
a security boundary. Its purpose is preventing accidental credential persistence into
git-tracked event logs, not preventing exposure to the LLM context.
"""

from __future__ import annotations

import re
from typing import Any

SENSITIVE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "PRIVATE_KEY",
        re.compile(r"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----"),
    ),
    (
        "AWS_ACCESS_KEY_ID",
        re.compile(r"(?<![A-Za-z0-9])(?:AKIA|ASIA)[0-9A-Z]{16}(?![A-Za-z0-9])"),
    ),
    (
        "GITHUB_TOKEN",
        re.compile(
            r"(?<![A-Za-z0-9_])(?:(?:ghp|gho|ghs|ghu)_[A-Za-z0-9_]{12,}|github_pat_[A-Za-z0-9_]{16,})(?![A-Za-z0-9_])"
        ),
    ),
    (
        "SLACK_TOKEN",
        re.compile(r"(?<![A-Za-z0-9-])xox[abprs]-[A-Za-z0-9-]{10,}(?![A-Za-z0-9-])"),
    ),
    (
        "BEARER_TOKEN",
        re.compile(r"(?i)(?<![A-Za-z0-9_])Authorization\s*:\s*Bearer\s+\S{20,}"),
    ),
    (
        "GENERIC_SECRET_ASSIGNMENT",
        re.compile(
            r"(?i)(?<![A-Za-z0-9_])(?:api_key|secret|token|password)(?![A-Za-z0-9_])\s*[:=]\s*[\"']?([^\s\"']{12,})"
        ),
    ),
    (
        "RFC1918_IPV4",
        re.compile(
            r"(?<![0-9.])(?:"
            r"10\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
            r"|172\.(?:1[6-9]|2\d|3[01])\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
            r"|192\.168\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
            r")(?![0-9.])"
        ),
    ),
)

_SKIP_SOURCE_KEYS = frozenset({"kind", "redaction_override"})
_SKIP_PAYLOAD_KEYS = frozenset({"file_sha256"})


def scan_text_patterns(text: str) -> list[str]:
    """Return matched sensitive pattern names (never returning matched secret substrings)."""
    hits: list[str] = []
    for name, pattern in SENSITIVE_PATTERNS:
        if pattern.search(text):
            hits.append(name)
    return hits


def _scan_value(val: object, field_path: str, out: list[tuple[str, str]], skip_keys: frozenset[str]) -> None:
    if isinstance(val, str):
        for pat_name in scan_text_patterns(val):
            out.append((field_path, pat_name))
    elif isinstance(val, list):
        for idx, item in enumerate(val):
            _scan_value(item, f"{field_path}[{idx}]", out, skip_keys)
    elif isinstance(val, dict):
        for k, v in sorted(val.items()):
            if k in skip_keys:
                continue
            _scan_value(v, f"{field_path}.{k}", out, frozenset())


def scan_event_sensitive_fields(event: dict[str, Any]) -> list[tuple[str, str]]:
    """Scan all human-readable text fields in payload and source; return (field_path, pattern_name) pairs."""
    findings: list[tuple[str, str]] = []
    payload = event.get("payload")
    if isinstance(payload, dict):
        _scan_value(payload, "payload", findings, _SKIP_PAYLOAD_KEYS)
    source = event.get("source")
    if isinstance(source, dict):
        _scan_value(source, "source", findings, _SKIP_SOURCE_KEYS)
    return findings
