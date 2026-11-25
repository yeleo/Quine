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
    DEFEATER_RESOLUTIONS,
    EDGE_REF_FIELDS,
    EDGE_STATES,
    EDGE_TYPES,
    ENVELOPE_ALLOWED,
    ENVELOPE_REQUIRED,
    EVIDENCE_KINDS,
    EVIDENCE_RESULTS,
    EVENT_TYPES,
    NODE_KINDS,
    PAYLOAD_ALLOWED,
    SEARCH_KINDS,
    SEARCH_OUTCOMES,
    SOURCE_ALLOWED,
    SOURCE_KINDS,
    SOURCE_REQUIRED,
    GraphState,
)
from quine_belief.core.sandbox import verify_evidence_for_append

SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")
ENVELOPE_REQUIRED_OPTIONAL_ID_TS = ENVELOPE_REQUIRED - {"id", "ts"}
EDGE_RESOLVED_STATES = EDGE_STATES - {"proposed"}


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


def _validate_edge_ref(edge: object, event_type: str) -> tuple[str, str, str]:
    if not isinstance(edge, dict):
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.payload_field",
            event_type=event_type,
            field="edge",
            detail="must be an object",
        )
    keys = set(edge.keys())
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
    etype = edge["type"]
    if not _is_non_empty_str(src) or not _is_non_empty_str(dst):
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.payload_field",
            event_type=event_type,
            field="edge",
            detail="src and dst must be non-empty strings",
        )
    if not isinstance(etype, str) or etype not in EDGE_TYPES:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.payload_field",
            event_type=event_type,
            field="edge.type",
            detail=f"unsupported edge type {etype!r}",
        )
    return (src, etype, dst)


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
    for opt_k in ("quote", "ref"):
        if opt_k in source and source[opt_k] is not None and not isinstance(source[opt_k], str):
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.invalid_source",
                detail=f"source.{opt_k} must be a string",
            )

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


def prepare_and_validate_append_batch(
    raw_events: list[dict[str, Any]],
    state: GraphState,
    project_root: Path,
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
