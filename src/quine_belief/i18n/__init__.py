"""Internationalization (i18n) lookup and language resolution for Quine."""

from __future__ import annotations

import locale
import os

from quine_belief.core.errors import UsageError
from quine_belief.i18n import en, zh

SUPPORTED_LANGS = ("en", "zh")
_CATALOGS: dict[str, dict[str, str]] = {
    "en": en.MESSAGES,
    "zh": zh.MESSAGES,
}


def resolve_lang(explicit_lang: str | None = None) -> str:
    """Resolve output language from CLI flag, QUINE_LANG env var, or system locale."""
    if explicit_lang is not None:
        if explicit_lang not in SUPPORTED_LANGS:
            raise UsageError("INVALID_ARGS", "err.invalid_lang", lang=explicit_lang)
        return explicit_lang

    env_lang = os.environ.get("QUINE_LANG", "").strip()
    if env_lang:
        normalized = env_lang.lower().split(".")[0].split("_")[0].split("-")[0]
        if env_lang in SUPPORTED_LANGS:
            return env_lang
        if normalized in SUPPORTED_LANGS:
            return normalized
        raise UsageError("INVALID_ARGS", "err.invalid_lang", lang=env_lang)

    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        val = os.environ.get(var, "").strip().lower()
        if val.startswith("zh"):
            return "zh"
        if val.startswith("en"):
            return "en"

    try:
        loc_lang, _ = locale.getlocale()
        if loc_lang:
            low = loc_lang.lower()
            if low.startswith("zh") or "chinese" in low:
                return "zh"
    except Exception:
        pass

    return "en"


def t(_msg_key: str, _lang: str = "en", /, **kwargs: object) -> str:
    """Format a localized message by key, falling back to English if missing."""
    catalog = _CATALOGS.get(_lang, en.MESSAGES)
    template = catalog.get(_msg_key) or en.MESSAGES.get(_msg_key) or _msg_key
    if kwargs:
        try:
            return template.format(**kwargs)
        except Exception:
            return template
    return template
