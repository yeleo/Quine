"""Strict envelope, payload, and business-rule validation for Quine events."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from quine_belief import EVENT_SCHEMA_V
from quine_belief.core.errors import BusinessError
from quine_belief.core.events import (
    EVENT_ID_RE,
    format_utc_iso_ms,
    generate_event_id,
    parse_date_or_iso_utc,
    parse_utc_iso_ms,
    utc_now_ms,
)
from quine_belief.core.models import (
    ACTOR_ALLOWED,
    ACTOR_REQUIRED,
    ACTOR_TYPES,
    AMBIGUOUS_CONFIRMATION_PHRASES,
    CERTAINTY_MARKERS_EN,
    CERTAINTY_MARKERS_ZH,
    CONFIRMATION_ALLOWED,
    CONFIRMATION_FIRST_REACTIONS,
    DECISION_SELECTIONS,
    DEFEATER_RESOLUTIONS,
    EDGE_REF_FIELDS,
    EDGE_STATES,
    EDGE_TYPES,
    ENVELOPE_ALLOWED,
    ENVELOPE_REQUIRED,
    EVIDENCE_KINDS,
    EVIDENCE_RESULTS,
    EVENT_TYPES,
    HEDGING_MARKERS_EN,
    HEDGING_MARKERS_ZH,
    HEDGING_NEGATIONS,
    HUMAN_GATED_ALWAYS,
    NODE_KINDS,
    OPTION_STATES,
    PAYLOAD_ALLOWED,
    REJECTED_TESTIMONY_BASES,
    REJECTED_TESTIMONY_CERTAINTIES,
    SEARCH_KINDS,
    SEARCH_OUTCOMES,
    SOURCE_ALLOWED,
    SOURCE_KINDS,
    SOURCE_REQUIRED,
    TESTIMONY_BASES,
    TESTIMONY_CERTAINTIES,
    UNDER_EDGE_REF_FIELDS,
    GraphState,
)
from quine_belief.core.redaction import scan_event_sensitive_fields
from quine_belief.core.sandbox import verify_evidence_for_append

SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
ENVELOPE_REQUIRED_OPTIONAL_ID_TS = ENVELOPE_REQUIRED - {"id", "ts"}
EDGE_RESOLVED_STATES = EDGE_STATES - {"proposed"}


def _compile_marker_pattern(markers_zh: tuple[str, ...], markers_en: tuple[str, ...]) -> re.Pattern[str]:
    parts: list[str] = []
    for phrase in sorted(markers_zh, key=len, reverse=True):
        parts.append(re.escape(phrase))
    for phrase in sorted(markers_en, key=len, reverse=True):
        tokens = phrase.split()
        joined = r"\s+".join(re.escape(t) for t in tokens)
        parts.append(rf"(?<![A-Za-z0-9_]){joined}(?![A-Za-z0-9_])")
    return re.compile("|".join(parts), re.IGNORECASE)


_HEDGING_NEG_RE = _compile_marker_pattern(
    tuple(m for m in HEDGING_NEGATIONS if not m.isascii()),
    tuple(m for m in HEDGING_NEGATIONS if m.isascii()),
)
_HEDGING_POS_RE = _compile_marker_pattern(HEDGING_MARKERS_ZH, HEDGING_MARKERS_EN)
_CERTAINTY_POS_RE = _compile_marker_pattern(CERTAINTY_MARKERS_ZH, CERTAINTY_MARKERS_EN)


def _normalize_hedging_text(text: str) -> str:
    return text.replace("’", "'").replace("‘", "'")


def contains_hedging(text: str) -> bool:
    """Return True if text contains heuristic hedging or uncertainty negation markers."""
    norm = _normalize_hedging_text(text)
    return bool(_HEDGING_NEG_RE.search(norm) or _HEDGING_POS_RE.search(norm))


def contains_certainty(text: str) -> bool:
    """Return True if text contains certainty markers after masking uncertainty negations."""
    norm = _normalize_hedging_text(text)
    masked = _HEDGING_NEG_RE.sub(" ", norm)
    return bool(_CERTAINTY_POS_RE.search(masked))


def validate_hedged_fact(source: dict[str, Any], *, basis: str | None = None) -> None:
    """Reject hedged fact/testimony phrasing unless explicit speaker certainty is present.

    When basis == 'told_by', certainty markers inside source.quote may belong to the quoted source
    rather than the speaker and do NOT count toward explicit certainty; only confirmation.quote
    counts (and same_as_quote=true cannot promote source.quote to speaker certainty).
    Uncertainty/hedging markers are still checked on both source.quote and confirmation.quote.
    """
    if source.get("kind") != "human_utterance":
        return

    quote = source.get("quote")
    quote_str = quote if isinstance(quote, str) and quote.strip() else ""
    confirmation = source.get("confirmation")
    conf_quote = confirmation.get("quote") if isinstance(confirmation, dict) else None
    conf_str = conf_quote if isinstance(conf_quote, str) and conf_quote.strip() else ""
    same_as_quote = isinstance(confirmation, dict) and confirmation.get("same_as_quote") is True

    if not quote_str and not conf_str:
        return

    has_hedging = (bool(quote_str) and contains_hedging(quote_str)) or (
        bool(conf_str) and contains_hedging(conf_str)
    )

    if basis == "told_by":
        conf_certain = (not same_as_quote) and bool(conf_str) and contains_certainty(conf_str)
        source_certain = bool(quote_str) and contains_certainty(quote_str)
        if conf_certain:
            return
        if source_certain:
            raise BusinessError("TOLD_BY_NEEDS_OWN_CERTAINTY", "err.told_by_needs_own_certainty")
        if has_hedging:
            raise BusinessError("HEDGED_FACT", "err.hedged_fact")
        return

    if not has_hedging:
        return
    if (bool(quote_str) and contains_certainty(quote_str)) or (
        bool(conf_str) and contains_certainty(conf_str)
    ):
        return
    raise BusinessError("HEDGED_FACT", "err.hedged_fact")


def extract_confirmation_quote(event: dict[str, Any]) -> str | None:
    """Return effective confirmation quote for a human_utterance event (resolving same_as_quote=true)."""
    source = event.get("source")
    if not isinstance(source, dict) or source.get("kind") != "human_utterance":
        return None
    conf = source.get("confirmation")
    if not isinstance(conf, dict):
        return None
    cq = conf.get("quote")
    if isinstance(cq, str) and cq.strip():
        return cq
    if conf.get("same_as_quote") is True:
        sq = source.get("quote")
        if isinstance(sq, str) and sq.strip():
            return sq
    return None


def _validate_source_confirmation(conf: object, source: dict[str, Any]) -> None:
    if not isinstance(conf, dict):
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.invalid_source",
            detail="source.confirmation must be an object",
        )
    keys = set(conf.keys())
    unknown = sorted(keys - CONFIRMATION_ALLOWED)
    if unknown:
        raise BusinessError(
            "UNKNOWN_FIELD",
            "err.invalid_source",
            detail=f"unknown confirmation field(s): {', '.join(unknown)}",
        )
    raw_saq = conf.get("same_as_quote")
    if "same_as_quote" in conf and raw_saq is not None and type(raw_saq) is not bool:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.invalid_source",
            detail="source.confirmation.same_as_quote must be a boolean",
        )
    same_as_quote = bool(raw_saq) if raw_saq is not None else False

    if same_as_quote:
        if "quote" in conf and conf["quote"] is not None and not _is_non_empty_str(conf["quote"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail="source.confirmation.quote must be a non-empty string",
            )
        if ("quote" not in conf or conf["quote"] is None) and not _is_non_empty_str(source.get("quote")):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail="source.confirmation.same_as_quote=true requires non-empty source.quote",
            )
        if "readback" in conf and conf["readback"] is not None and not _is_non_empty_str(conf["readback"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail="source.confirmation.readback must be a non-empty string",
            )
    else:
        if "quote" not in conf or conf["quote"] is None:
            raise BusinessError(
                "MISSING_FIELD",
                "err.invalid_source",
                detail="missing source.confirmation.quote",
            )
        if not _is_non_empty_str(conf["quote"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail="source.confirmation.quote must be a non-empty string",
            )
        if "readback" not in conf or conf["readback"] is None:
            raise BusinessError(
                "MISSING_FIELD",
                "err.invalid_source",
                detail="missing source.confirmation.readback",
            )
        if not _is_non_empty_str(conf["readback"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail="source.confirmation.readback must be a non-empty string",
            )

    if "first_reaction" in conf and conf["first_reaction"] is not None:
        fr = conf["first_reaction"]
        if not isinstance(fr, str) or fr not in CONFIRMATION_FIRST_REACTIONS:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail="source.confirmation.first_reaction must be 'accepted_as_is' or 'edited'",
            )
    if "rounds" in conf and conf["rounds"] is not None:
        rounds = conf["rounds"]
        if type(rounds) is not int or rounds < 1:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail="source.confirmation.rounds must be an integer >= 1",
            )


def _is_non_empty_str(val: object) -> bool:
    return isinstance(val, str) and val.strip() != ""


def _is_scalar(val: object) -> bool:
    return isinstance(val, (str, int, float, bool))


def _validate_scope_dict(scope: object, event_type: str, field: str = "scope") -> None:
    if not isinstance(scope, dict):
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.payload_field",
            event_type=event_type,
            field=field,
            detail="must be an object",
        )
    for k, v in scope.items():
        if not _is_non_empty_str(k) or not _is_scalar(v):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=event_type,
                field=field,
                detail="keys must be non-empty strings and values must be scalars",
            )


def _validate_edge_ref(edge: object, event_type: str) -> tuple[str, str, str, str]:
    if not isinstance(edge, dict):
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.payload_field",
            event_type=event_type,
            field="edge",
            detail="must be an object",
        )
    etype = edge.get("type")
    if not isinstance(etype, str) or etype not in EDGE_TYPES:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.payload_field",
            event_type=event_type,
            field="edge.type",
            detail=f"unsupported edge type {etype!r}",
        )
    keys = set(edge.keys())
    if etype == "under":
        if keys != UNDER_EDGE_REF_FIELDS:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=event_type,
                field="edge",
                detail="under edge must have exact keys src, dst, type, option",
            )
    else:
        if keys != EDGE_REF_FIELDS:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=event_type,
                field="edge",
                detail="must have exact keys src, dst, type",
            )
    src = edge["src"]
    dst = edge["dst"]
    if not _is_non_empty_str(src) or not _is_non_empty_str(dst):
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.payload_field",
            event_type=event_type,
            field="edge",
            detail="src and dst must be non-empty strings",
        )
    option = ""
    if etype == "under":
        raw_opt = edge["option"]
        if type(raw_opt) is not str or raw_opt.strip() == "":
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=event_type,
                field="edge.option",
                detail="must be a non-empty string",
            )
        option = raw_opt
    return (src, etype, dst, option)


def validate_envelope_structure(event: dict[str, Any], *, require_id_ts: bool = True) -> None:
    """Validate event envelope fields, types, and whitelists."""
    if not isinstance(event, dict):
        raise BusinessError("ENVELOPE_TYPE", "err.envelope_type")

    keys = set(event.keys())
    unknown = sorted(keys - ENVELOPE_ALLOWED)
    if unknown:
        raise BusinessError(
            "UNKNOWN_FIELD",
            "err.envelope_unknown_fields",
            fields=", ".join(unknown),
        )

    required = ENVELOPE_REQUIRED if require_id_ts else ENVELOPE_REQUIRED_OPTIONAL_ID_TS
    missing = sorted(required - keys)
    if missing:
        raise BusinessError(
            "MISSING_FIELD",
            "err.envelope_missing_fields",
            fields=", ".join(missing),
        )

    schema_v = event["schema_v"]
    if type(schema_v) is not int or schema_v != EVENT_SCHEMA_V:
        raise BusinessError("UNKNOWN_SCHEMA_VERSION", "err.invalid_schema_v", value=schema_v)

    if "ts" in event and event["ts"] is not None:
        ts_val = event["ts"]
        try:
            parse_utc_iso_ms(ts_val)
        except ValueError as exc:
            raise BusinessError("INVALID_TS", "err.invalid_ts", value=str(ts_val)) from exc
    elif require_id_ts:
        raise BusinessError("INVALID_TS", "err.invalid_ts", value=str(event.get("ts")))

    if "id" in event and event["id"] is not None:
        id_val = event["id"]
        if not isinstance(id_val, str) or not EVENT_ID_RE.match(id_val):
            raise BusinessError("INVALID_EVENT_ID", "err.invalid_event_id", value=str(id_val))
    elif require_id_ts:
        raise BusinessError("INVALID_EVENT_ID", "err.invalid_event_id", value=str(event.get("id")))

    actor = event["actor"]
    if not isinstance(actor, dict):
        raise BusinessError("VALIDATION_ERROR", "err.invalid_actor", detail="must be an object")
    actor_keys = set(actor.keys())
    if actor_keys - ACTOR_ALLOWED:
        raise BusinessError(
            "UNKNOWN_FIELD",
            "err.invalid_actor",
            detail=f"unknown field(s): {', '.join(sorted(actor_keys - ACTOR_ALLOWED))}",
        )
    if ACTOR_REQUIRED - actor_keys:
        raise BusinessError(
            "MISSING_FIELD",
            "err.invalid_actor",
            detail=f"missing field(s): {', '.join(sorted(ACTOR_REQUIRED - actor_keys))}",
        )
    if not isinstance(actor["type"], str) or actor["type"] not in ACTOR_TYPES:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.invalid_actor",
            detail=f"invalid actor.type {actor['type']!r}",
        )
    if not _is_non_empty_str(actor["id"]):
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.invalid_actor",
            detail="actor.id must be a non-empty string",
        )
    if "model" in actor and actor["model"] is not None and not _is_non_empty_str(actor["model"]):
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.invalid_actor",
            detail="actor.model must be a non-empty string",
        )

    ev_type = event["type"]
    if not isinstance(ev_type, str) or ev_type not in EVENT_TYPES:
        raise BusinessError("UNKNOWN_EVENT_TYPE", "err.unknown_event_type", event_type=str(ev_type))

    if not _is_non_empty_str(event["subject"]):
        raise BusinessError("VALIDATION_ERROR", "err.invalid_subject")

    source = event["source"]
    if not isinstance(source, dict):
        raise BusinessError("VALIDATION_ERROR", "err.invalid_source", detail="must be an object")
    source_keys = set(source.keys())
    if source_keys - SOURCE_ALLOWED:
        raise BusinessError(
            "UNKNOWN_FIELD",
            "err.invalid_source",
            detail=f"unknown field(s): {', '.join(sorted(source_keys - SOURCE_ALLOWED))}",
        )
    if SOURCE_REQUIRED - source_keys:
        raise BusinessError(
            "MISSING_FIELD",
            "err.invalid_source",
            detail="missing source.kind",
        )
    if not isinstance(source["kind"], str) or source["kind"] not in SOURCE_KINDS:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.invalid_source",
            detail=f"invalid source.kind {source['kind']!r}",
        )
    for opt_k in ("quote", "ref", "rationale", "redaction_override"):
        if opt_k in source and source[opt_k] is not None and not isinstance(source[opt_k], str):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail=f"source.{opt_k} must be a string",
            )
    if "redaction_override" in source and source["redaction_override"] is not None:
        if not _is_non_empty_str(source["redaction_override"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail="source.redaction_override must be a non-empty string",
            )
    if source["kind"] == "delegated":
        if not _is_non_empty_str(source.get("quote")) or not _is_non_empty_str(source.get("rationale")):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail="source.kind='delegated' requires non-empty quote and rationale",
            )
    if "confirmation" in source and source["confirmation"] is not None:
        _validate_source_confirmation(source["confirmation"], source)

    causes = event["causes"]
    if not isinstance(causes, list) or not all(_is_non_empty_str(c) for c in causes):
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.invalid_causes",
            detail="causes must be a list of non-empty strings",
        )

    payload = event["payload"]
    if not isinstance(payload, dict):
        raise BusinessError("VALIDATION_ERROR", "err.payload_type")


def validate_payload_structure(event: dict[str, Any]) -> None:
    """Validate event payload fields, whitelist, types, and static constraints."""
    ev_type: str = event["type"]
    subject: str = event["subject"]
    payload: dict[str, Any] = event["payload"]

    allowed = PAYLOAD_ALLOWED[ev_type]
    unknown = sorted(set(payload.keys()) - allowed)
    if unknown:
        raise BusinessError(
            "UNKNOWN_FIELD",
            "err.payload_unknown_fields",
            event_type=ev_type,
            fields=", ".join(unknown),
        )

    def require(fields: tuple[str, ...]) -> None:
        missing = [f for f in fields if f not in payload]
        if missing:
            raise BusinessError(
                "MISSING_FIELD",
                "err.payload_missing_fields",
                event_type=ev_type,
                fields=", ".join(missing),
            )

    if ev_type == "node.created":
        require(("kind", "statement"))
        kind = payload["kind"]
        if not isinstance(kind, str) or kind not in NODE_KINDS:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="kind",
                detail=f"unsupported kind {kind!r}",
            )
        if not _is_non_empty_str(payload["statement"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="statement",
                detail="must be a non-empty string",
            )
        if "scope" in payload and payload["scope"] is not None:
            _validate_scope_dict(payload["scope"], ev_type)
        if "review_after" in payload and payload["review_after"] is not None:
            try:
                parse_date_or_iso_utc(payload["review_after"])
            except ValueError as exc:
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="review_after",
                    detail=str(exc),
                ) from exc
        if "falsifier" in payload and payload["falsifier"] is not None:
            if not _is_non_empty_str(payload["falsifier"]):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="falsifier",
                    detail="must be a non-empty string",
                )
        if kind == "conjecture" and not _is_non_empty_str(payload.get("falsifier")):
            raise BusinessError(
                "CONJECTURE_NEEDS_FALSIFIER",
                "err.conjecture_needs_falsifier",
                subject=subject,
            )
        if "tags" in payload and payload["tags"] is not None:
            tags = payload["tags"]
            if not isinstance(tags, list) or not all(_is_non_empty_str(item) for item in tags):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="tags",
                    detail="must be a list of non-empty strings",
                )
        if "note" in payload and payload["note"] is not None and not isinstance(payload["note"], str):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="note",
                detail="must be a string",
            )
        if "selection" in payload and payload["selection"] is not None:
            if kind != "decision":
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="selection",
                    detail="only allowed when kind is 'decision'",
                )
            sel = payload["selection"]
            if not isinstance(sel, str) or sel not in DECISION_SELECTIONS:
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="selection",
                    detail=f"unsupported selection {sel!r} (expected single or multi)",
                )
        if "revisit_if" in payload and payload["revisit_if"] is not None:
            if kind != "decision":
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="revisit_if",
                    detail="only allowed when kind is 'decision'",
                )
            if not isinstance(payload["revisit_if"], str):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="revisit_if",
                    detail="must be a string",
                )
        if "scope_universal" in payload and payload["scope_universal"] is not None:
            if type(payload["scope_universal"]) is not bool:
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="scope_universal",
                    detail="must be a boolean",
                )
            if kind != "fact":
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="scope_universal",
                    detail="only allowed when kind is 'fact'",
                )
            if payload["scope_universal"] is True and isinstance(payload.get("scope"), dict) and len(payload["scope"]) > 0:
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="scope_universal",
                    detail="cannot set scope_universal=true together with non-empty scope",
                )
        if "why_it_matters" in payload and payload["why_it_matters"] is not None:
            if kind != "question":
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="why_it_matters",
                    detail="only allowed when kind is 'question'",
                )
            if not _is_non_empty_str(payload["why_it_matters"]):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="why_it_matters",
                    detail="must be a non-empty string",
                )

    elif ev_type == "node.revised":
        require(("reason",))
        if not _is_non_empty_str(payload["reason"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="reason",
                detail="must be a non-empty string",
            )
        if "statement" in payload and not _is_non_empty_str(payload["statement"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="statement",
                detail="must be a non-empty string",
            )
        if "scope" in payload:
            _validate_scope_dict(payload["scope"], ev_type)
        if "review_after" in payload and payload["review_after"] is not None:
            try:
                parse_date_or_iso_utc(payload["review_after"])
            except ValueError as exc:
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="review_after",
                    detail=str(exc),
                ) from exc
        if "falsifier" in payload and payload["falsifier"] is not None:
            if not _is_non_empty_str(payload["falsifier"]):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="falsifier",
                    detail="must be a non-empty string",
                )
        if "kind" in payload:
            new_kind = payload["kind"]
            if not isinstance(new_kind, str) or new_kind not in NODE_KINDS:
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="kind",
                    detail=f"unsupported kind {new_kind!r}",
                )
            if new_kind != "fact":
                raise BusinessError(
                    "KIND_TRANSITION_DENIED",
                    "err.kind_transition_denied",
                    node_id=subject,
                    detail="only conjecture -> fact is permitted",
                )
        if "note" in payload and payload["note"] is not None and not isinstance(payload["note"], str):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="note",
                detail="must be a string",
            )
        if "revisit_if" in payload and payload["revisit_if"] is not None and not isinstance(payload["revisit_if"], str):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="revisit_if",
                detail="must be a string",
            )

    elif ev_type == "node.deprecated":
        require(("reason",))
        if not _is_non_empty_str(payload["reason"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="reason",
                detail="must be a non-empty string",
            )

    elif ev_type == "node.reaffirmed":
        require(("note",))
        if not _is_non_empty_str(payload["note"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="note",
                detail="must be a non-empty string",
            )

    elif ev_type == "option.defined":
        require(("key", "summary", "state"))
        opt_key = payload["key"]
        if type(opt_key) is not str or opt_key.strip() == "":
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="key",
                detail="must be a non-empty string (booleans/numbers rejected)",
            )
        if not _is_non_empty_str(payload["summary"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="summary",
                detail="must be a non-empty string",
            )
        opt_state = payload["state"]
        if not isinstance(opt_state, str) or opt_state not in OPTION_STATES:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="state",
                detail=f"unsupported option state {opt_state!r}",
            )
        if "reason_rejected" in payload and payload["reason_rejected"] is not None:
            if not isinstance(payload["reason_rejected"], str):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="reason_rejected",
                    detail="must be a string",
                )
        if opt_state == "rejected" and not _is_non_empty_str(payload.get("reason_rejected")):
            raise BusinessError(
                "REASON_REJECTED_REQUIRED",
                "err.reason_rejected_required",
                node_id=subject,
                key=opt_key,
            )
        if "note" in payload and payload["note"] is not None and not isinstance(payload["note"], str):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="note",
                detail="must be a string",
            )

    elif ev_type == "option.state_set":
        require(("key", "state", "reason"))
        opt_key = payload["key"]
        if type(opt_key) is not str or opt_key.strip() == "":
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="key",
                detail="must be a non-empty string (booleans/numbers rejected)",
            )
        opt_state = payload["state"]
        if not isinstance(opt_state, str) or opt_state not in OPTION_STATES:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="state",
                detail=f"unsupported option state {opt_state!r}",
            )
        if not _is_non_empty_str(payload["reason"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="reason",
                detail="must be a non-empty string",
            )
        if "reopen_reason" in payload and payload["reopen_reason"] is not None:
            if not _is_non_empty_str(payload["reopen_reason"]):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="reopen_reason",
                    detail="must be a non-empty string",
                )

    elif ev_type == "evidence.added":
        require(("evidence_id", "kind", "method", "result", "observed_at", "reproducible"))
        if not _is_non_empty_str(payload["evidence_id"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="evidence_id",
                detail="must be a non-empty string",
            )
        if not isinstance(payload["kind"], str) or payload["kind"] not in EVIDENCE_KINDS:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="kind",
                detail=f"unsupported evidence kind {payload['kind']!r}",
            )
        if not _is_non_empty_str(payload["method"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="method",
                detail="must be a non-empty string",
            )
        if not isinstance(payload["result"], str) or payload["result"] not in EVIDENCE_RESULTS:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="result",
                detail=f"unsupported result {payload['result']!r}",
            )
        try:
            parse_date_or_iso_utc(payload["observed_at"])
        except ValueError as exc:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="observed_at",
                detail=str(exc),
            ) from exc
        if type(payload["reproducible"]) is not bool:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="reproducible",
                detail="must be a boolean",
            )
        if "scope" in payload and payload["scope"] is not None:
            _validate_scope_dict(payload["scope"], ev_type)
        for str_field in ("excerpt", "path", "uri", "note"):
            if str_field in payload and payload[str_field] is not None and not isinstance(payload[str_field], str):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field=str_field,
                    detail="must be a string",
                )
        if "file_sha256" in payload and payload["file_sha256"] is not None:
            sha = payload["file_sha256"]
            if not isinstance(sha, str) or not SHA256_HEX_RE.match(sha):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="file_sha256",
                    detail="must be a 64-character lowercase hex SHA-256",
                )
        if "path" in payload and payload["path"] is not None:
            excerpt = payload.get("excerpt")
            if not isinstance(excerpt, str) or excerpt.strip() == "":
                raise BusinessError(
                    "EXCERPT_REQUIRED",
                    "err.excerpt_required",
                    path=payload["path"],
                )
        ev_kind = payload["kind"]
        if ev_kind != "testimony":
            for tf in ("basis", "certainty", "told_by"):
                if tf in payload and payload[tf] is not None:
                    raise BusinessError(
                        "VALIDATION_ERROR",
                        "err.payload_field",
                        event_type=ev_type,
                        field=tf,
                        detail="only allowed when kind is 'testimony'",
                    )
        else:
            basis_val = payload.get("basis")
            if "basis" in payload and basis_val is not None:
                if not isinstance(basis_val, str):
                    raise BusinessError(
                        "VALIDATION_ERROR",
                        "err.payload_field",
                        event_type=ev_type,
                        field="basis",
                        detail="must be a string",
                    )
                if basis_val in REJECTED_TESTIMONY_BASES:
                    raise BusinessError(
                        "TESTIMONY_REQUIRES_CONJECTURE",
                        "err.testimony_guess_or_assumed",
                        field="basis",
                        value=basis_val,
                    )
                if basis_val not in TESTIMONY_BASES:
                    raise BusinessError(
                        "VALIDATION_ERROR",
                        "err.payload_field",
                        event_type=ev_type,
                        field="basis",
                        detail=f"unsupported testimony basis {basis_val!r}",
                    )
            cert_val = payload.get("certainty")
            if "certainty" in payload and cert_val is not None:
                if not isinstance(cert_val, str):
                    raise BusinessError(
                        "VALIDATION_ERROR",
                        "err.payload_field",
                        event_type=ev_type,
                        field="certainty",
                        detail="must be a string",
                    )
                if cert_val in REJECTED_TESTIMONY_CERTAINTIES:
                    raise BusinessError(
                        "TESTIMONY_REQUIRES_CONJECTURE",
                        "err.testimony_guess_or_assumed",
                        field="certainty",
                        value=cert_val,
                    )
                if cert_val not in TESTIMONY_CERTAINTIES:
                    raise BusinessError(
                        "VALIDATION_ERROR",
                        "err.payload_field",
                        event_type=ev_type,
                        field="certainty",
                        detail=f"unsupported testimony certainty {cert_val!r}",
                    )
            if basis_val == "told_by":
                if not _is_non_empty_str(payload.get("told_by")):
                    raise BusinessError(
                        "TESTIMONY_TOLD_BY_REQUIRED",
                        "err.testimony_told_by_required",
                    )
            elif "told_by" in payload and payload["told_by"] is not None:
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="told_by",
                    detail="only allowed when basis is 'told_by'",
                )

    elif ev_type == "evidence.retracted":
        require(("evidence_id", "reason"))
        if not _is_non_empty_str(payload["evidence_id"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="evidence_id",
                detail="must be a non-empty string",
            )
        if not _is_non_empty_str(payload["reason"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="reason",
                detail="must be a non-empty string",
            )

    elif ev_type == "defeater.raised":
        require(("defeater_id", "statement"))
        if not _is_non_empty_str(payload["defeater_id"]) or not _is_non_empty_str(payload["statement"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="defeater_id/statement",
                detail="must be non-empty strings",
            )

    elif ev_type == "defeater.resolved":
        require(("defeater_id", "resolution", "note"))
        if not _is_non_empty_str(payload["defeater_id"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="defeater_id",
                detail="must be a non-empty string",
            )
        if not isinstance(payload["resolution"], str) or payload["resolution"] not in DEFEATER_RESOLUTIONS:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="resolution",
                detail=f"unsupported resolution {payload['resolution']!r}",
            )
        if not _is_non_empty_str(payload["note"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="note",
                detail="must be a non-empty string",
            )

    elif ev_type == "search.recorded":
        require(("search_kind", "outcome", "note"))
        if not isinstance(payload["search_kind"], str) or payload["search_kind"] not in SEARCH_KINDS:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="search_kind",
                detail=f"unsupported search_kind {payload['search_kind']!r}",
            )
        if not isinstance(payload["outcome"], str) or payload["outcome"] not in SEARCH_OUTCOMES:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="outcome",
                detail=f"unsupported outcome {payload['outcome']!r}",
            )
        if not _is_non_empty_str(payload["note"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="note",
                detail="must be a non-empty string",
            )
        for opt_field in ("method", "query"):
            if opt_field in payload and payload[opt_field] is not None and not _is_non_empty_str(payload[opt_field]):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field=opt_field,
                    detail="must be a non-empty string",
                )

    elif ev_type == "edge.proposed":
        require(("edge", "rationale"))
        _validate_edge_ref(payload["edge"], ev_type)
        if not _is_non_empty_str(payload["rationale"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="rationale",
                detail="must be a non-empty string",
            )
        if "reopen_reason" in payload and payload["reopen_reason"] is not None:
            if not _is_non_empty_str(payload["reopen_reason"]):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.payload_field",
                    event_type=ev_type,
                    field="reopen_reason",
                    detail="must be a non-empty string",
                )

    elif ev_type == "edge.resolved":
        require(("edge", "state", "note"))
        _validate_edge_ref(payload["edge"], ev_type)
        if not isinstance(payload["state"], str) or payload["state"] not in EDGE_RESOLVED_STATES:
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="state",
                detail=f"unsupported resolution state {payload['state']!r}",
            )
        if not _is_non_empty_str(payload["note"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="note",
                detail="must be a non-empty string",
            )

    elif ev_type == "question.answered":
        require(("answer_node", "note"))
        if not _is_non_empty_str(payload["answer_node"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="answer_node",
                detail="must be a non-empty string",
            )
        if not _is_non_empty_str(payload["note"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="note",
                detail="must be a non-empty string",
            )

    elif ev_type == "question.dropped":
        require(("reason",))
        if not _is_non_empty_str(payload["reason"]):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.payload_field",
                event_type=ev_type,
                field="reason",
                detail="must be a non-empty string",
            )


def _decision_gated_revision_fields(event: dict[str, Any], state: GraphState | None = None) -> tuple[str, ...]:
    """Return gated revision field names ('statement', 'scope') when revising a decision node."""
    if event.get("type") != "node.revised" or state is None:
        return ()
    payload = event.get("payload")
    if not isinstance(payload, dict) or "kind" in payload:
        return ()
    node = state.nodes.get(event.get("subject"))
    if node is None or node.kind != "decision":
        return ()
    return tuple(field for field in ("statement", "scope") if field in payload)


def is_human_gated_event(event: dict[str, Any], state: GraphState | None = None) -> bool:
    """Return True if event requires human approval / quote verification when actor.type == 'ai'."""
    ev_type = event.get("type")
    if ev_type in HUMAN_GATED_ALWAYS:
        return True
    payload = event.get("payload")
    if not isinstance(payload, dict):
        return False
    if ev_type == "node.revised":
        if "kind" in payload:
            return True
        if _decision_gated_revision_fields(event, state):
            return True
    if ev_type == "evidence.added" and payload.get("kind") == "testimony":
        return True
    return False


_SEP_CHARS_RE = re.compile(r"[\s.,!?;:~`'\"()\[\]{}\-_—…，。！？；：、（）【】「」『』“”‘’/]+")
_SORTED_AMBIGUOUS = tuple(sorted(AMBIGUOUS_CONFIRMATION_PHRASES, key=len, reverse=True))


def is_ambiguous_confirmation(quote: str) -> bool:
    """Return True iff normalized human_utterance quote equals or consists solely of non-committal phrases."""
    norm = " ".join(quote.replace("’", "'").replace("‘", "'").split()).casefold()
    norm = _SEP_CHARS_RE.sub(lambda m: " " if " " in m.group(0) else m.group(0), norm).strip()
    if not norm:
        return False
    idx = 0
    matched_any = False
    n = len(norm)
    while idx < n:
        sep_m = _SEP_CHARS_RE.match(norm, idx)
        if sep_m:
            idx = sep_m.end()
            continue
        matched_phrase = None
        for phrase in _SORTED_AMBIGUOUS:
            if norm.startswith(phrase, idx):
                end_pos = idx + len(phrase)
                if phrase.isascii():
                    if end_pos == n or _SEP_CHARS_RE.match(norm, end_pos):
                        matched_phrase = phrase
                        break
                else:
                    matched_phrase = phrase
                    break
        if matched_phrase is None:
            return False
        matched_any = True
        idx += len(matched_phrase)
    return matched_any


def validate_delegated_target(event: dict[str, Any], state: GraphState | None = None) -> None:
    """Enforce that source.kind='delegated' applies only to decision nodes and decision-sourced edges."""
    source = event.get("source", {})
    if source.get("kind") != "delegated":
        return
    ev_type = str(event.get("type"))
    subject = str(event.get("subject"))
    payload = event.get("payload", {})

    if ev_type == "node.created":
        nkind = payload.get("kind")
        if nkind != "decision":
            raise BusinessError(
                "DELEGATION_NOT_ALLOWED",
                "err.delegation_not_allowed",
                event_type=ev_type,
                subject=subject,
                detail=f"node kind '{nkind}' cannot be delegated (decisions only)",
            )
        return

    if ev_type == "node.revised":
        if "kind" in payload:
            raise BusinessError(
                "DELEGATION_NOT_ALLOWED",
                "err.delegation_not_allowed",
                event_type=ev_type,
                subject=subject,
                detail="conjecture promotion / kind transitions cannot be delegated",
            )
        if state is not None:
            node = state.nodes.get(subject)
            if node is not None and node.kind != "decision":
                raise BusinessError(
                    "DELEGATION_NOT_ALLOWED",
                    "err.delegation_not_allowed",
                    event_type=ev_type,
                    subject=subject,
                    detail=f"target node '{subject}' is '{node.kind}', not 'decision'",
                )
        return

    if ev_type in ("node.deprecated", "node.reaffirmed", "option.defined", "option.state_set"):
        if state is not None:
            node = state.nodes.get(subject)
            if node is not None and node.kind != "decision":
                raise BusinessError(
                    "DELEGATION_NOT_ALLOWED",
                    "err.delegation_not_allowed",
                    event_type=ev_type,
                    subject=subject,
                    detail=f"target node '{subject}' is '{node.kind}', not 'decision'",
                )
        return

    if ev_type == "edge.resolved":
        edge = payload.get("edge", {})
        src_id = edge.get("src")
        if state is not None and isinstance(src_id, str):
            src_node = state.nodes.get(src_id)
            if src_node is not None and src_node.kind != "decision":
                raise BusinessError(
                    "DELEGATION_NOT_ALLOWED",
                    "err.delegation_not_allowed",
                    event_type=ev_type,
                    subject=subject,
                    detail=f"edge source '{src_id}' is '{src_node.kind}', not 'decision'",
                )
        return

    raise BusinessError(
        "DELEGATION_NOT_ALLOWED",
        "err.delegation_not_allowed",
        event_type=ev_type,
        subject=subject,
        detail=f"event type '{ev_type}' cannot be delegated",
    )


def validate_human_gate(event: dict[str, Any], state: GraphState | None = None) -> None:
    """Enforce human approval / quote verification, source.confirmation, ambiguous-reply rejection, and delegation."""
    source = event.get("source", {})
    skind = source.get("kind")
    quote = source.get("quote")
    actor = event.get("actor", {})

    if skind == "human_utterance" and isinstance(quote, str) and _is_non_empty_str(quote):
        if is_ambiguous_confirmation(quote):
            raise BusinessError("AMBIGUOUS_CONFIRMATION", "err.ambiguous_confirmation")

    if skind == "delegated":
        validate_delegated_target(event, state)

    decision_rev_fields = _decision_gated_revision_fields(event, state)
    is_gated = is_human_gated_event(event, state)
    if is_gated and actor.get("type") == "ai":
        if skind == "conversation_summary":
            return
        if skind == "delegated" and _is_non_empty_str(quote) and _is_non_empty_str(source.get("rationale")):
            return
        if skind != "human_utterance" or not _is_non_empty_str(quote):
            if decision_rev_fields:
                raise BusinessError(
                    "HUMAN_GATE_VIOLATION",
                    "err.human_gate_decision_revise",
                    subject=str(event.get("subject")),
                    fields=", ".join(decision_rev_fields),
                )
            raise BusinessError(
                "HUMAN_GATE_VIOLATION",
                "err.human_gate_violation",
                event_type=str(event.get("type")),
                subject=str(event.get("subject")),
            )

    if actor.get("type") == "ai" and skind == "human_utterance":
        if not _is_non_empty_str(quote):
            if decision_rev_fields:
                raise BusinessError(
                    "HUMAN_GATE_VIOLATION",
                    "err.human_gate_decision_revise",
                    subject=str(event.get("subject")),
                    fields=", ".join(decision_rev_fields),
                )
            raise BusinessError(
                "HUMAN_GATE_VIOLATION",
                "err.human_gate_violation",
                event_type=str(event.get("type")),
                subject=str(event.get("subject")),
            )
        confirmation = source.get("confirmation")
        if not isinstance(confirmation, dict):
            if decision_rev_fields:
                raise BusinessError(
                    "CONFIRMATION_REQUIRED",
                    "err.confirmation_required_decision_revise",
                    subject=str(event.get("subject")),
                    fields=", ".join(decision_rev_fields),
                )
            raise BusinessError(
                "CONFIRMATION_REQUIRED",
                "err.confirmation_required",
                event_type=str(event.get("type")),
                subject=str(event.get("subject")),
            )
        conf_quote = confirmation.get("quote")
        if isinstance(conf_quote, str) and _is_non_empty_str(conf_quote):
            if is_ambiguous_confirmation(conf_quote):
                raise BusinessError("AMBIGUOUS_CONFIRMATION", "err.ambiguous_confirmation")


def check_event_redaction(
    ev: dict[str, Any],
    *,
    redaction_mode: str = "on",
    allow_sensitive: str | None = None,
    warnings_out: list[dict[str, str]] | None = None,
) -> None:
    """Apply redaction check ('on' | 'warn' | 'off') without echoing matched secret content."""
    if redaction_mode == "off":
        return
    hits = scan_event_sensitive_fields(ev)
    if not hits:
        return
    if redaction_mode == "warn":
        if warnings_out is not None:
            for field_path, pat_name in hits:
                warnings_out.append({"field": field_path, "pattern": pat_name, "event_type": str(ev.get("type"))})
        return
    # redaction_mode == "on"
    if allow_sensitive is not None:
        if not isinstance(allow_sensitive, str) or allow_sensitive.strip() == "":
            raise BusinessError("VALIDATION_ERROR", "err.allow_sensitive_empty")
        ev["source"] = dict(ev["source"])
        ev["source"]["redaction_override"] = allow_sensitive
        return
    field_path, pat_name = hits[0]
    raise BusinessError(
        "SENSITIVE_DATA_DETECTED",
        "err.sensitive_data_detected",
        field=field_path,
        pattern=pat_name,
    )


def prepare_and_validate_append_batch(
    raw_events: list[dict[str, Any]],
    state: GraphState,
    project_root: Path,
    *,
    redaction_mode: str = "on",
    allow_sensitive: str | None = None,
    redaction_warnings_out: list[dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    """Validate a batch of raw events against GraphState, auto-filling id, ts, and file_sha256."""
    from quine_belief.core.derive import apply_event_strict

    prepared: list[dict[str, Any]] = []
    base_ms = utc_now_ms()

    for idx, raw in enumerate(raw_events):
        if not isinstance(raw, dict):
            raise BusinessError("ENVELOPE_TYPE", "err.envelope_type")
        ev: dict[str, Any] = dict(raw)
        if isinstance(raw.get("payload"), dict):
            ev["payload"] = dict(raw["payload"])
        if isinstance(raw.get("source"), dict):
            ev["source"] = dict(raw["source"])

        validate_envelope_structure(ev, require_id_ts=False)

        if "ts" not in ev or ev["ts"] is None:
            ts_ms = base_ms + idx
            ev["ts"] = format_utc_iso_ms(ts_ms)
        else:
            ts_ms = parse_utc_iso_ms(ev["ts"])

        if "id" not in ev or ev["id"] is None:
            ev["id"] = generate_event_id(ts_ms)

        validate_envelope_structure(ev, require_id_ts=True)
        validate_payload_structure(ev)
        validate_human_gate(ev, state)
        if ev["type"] == "node.created" and ev["payload"].get("kind") == "fact":
            validate_hedged_fact(ev["source"])
        elif ev["type"] == "evidence.added" and ev["payload"].get("kind") == "testimony":
            validate_hedged_fact(ev["source"], basis=ev["payload"].get("basis"))
        check_event_redaction(
            ev,
            redaction_mode=redaction_mode,
            allow_sensitive=allow_sensitive,
            warnings_out=redaction_warnings_out,
        )

        if ev["id"] in state.seen_event_ids:
            raise BusinessError("DUPLICATE_EVENT_ID", "err.duplicate_event_id", event_id=ev["id"])

        for cause_id in ev["causes"]:
            if cause_id not in state.seen_event_ids:
                raise BusinessError(
                    "DANGLING_CAUSE",
                    "err.dangling_cause",
                    cause_id=cause_id,
                    event_id=ev["id"],
                )

        if ev["type"] == "evidence.added":
            payload = ev["payload"]
            if "path" in payload and payload["path"] is not None:
                sha = verify_evidence_for_append(
                    project_root,
                    payload["path"],
                    payload.get("excerpt"),
                    payload.get("file_sha256"),
                )
                payload["file_sha256"] = sha

        apply_event_strict(state, ev)
        prepared.append(ev)

    return prepared
