"""High-level batch operations compiler (`quine apply`), schema/examples, and ID allocation."""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from quine_belief import EVENT_SCHEMA_V
from quine_belief.core.derive import apply_event_strict
from quine_belief.core.errors import BusinessError, QuineError, UsageError
from quine_belief.core.events import format_utc_iso_ms, generate_event_id, utc_now_ms
from quine_belief.core.models import (
    ACTOR_TYPES,
    CONFIRMATION_FIRST_REACTIONS,
    DEFEATER_RESOLUTIONS,
    DECISION_SELECTIONS,
    EDGE_STATES,
    EVIDENCE_KINDS,
    EVIDENCE_RESULTS,
    NODE_KINDS,
    OPTION_STATES,
    QUESTION_STATUSES,
    SEARCH_KINDS,
    SEARCH_OUTCOMES,
    TESTIMONY_BASES,
    TESTIMONY_CERTAINTIES,
    GraphState,
)
from quine_belief.core.sandbox import verify_evidence_for_append
from quine_belief.core.store import (
    acquire_write_lock,
    append_prepared_events,
    load_config,
    load_graph_state_from_log,
)
from quine_belief.core.telemetry import record_apply_telemetry
from quine_belief.core.validate import (
    check_event_redaction,
    is_human_gated_event,
    validate_envelope_structure,
    validate_hedged_fact,
    validate_human_gate,
    validate_payload_structure,
)

OPS_SCHEMA_VERSION = "quine-ops/1"
KIND_ID_PREFIX: dict[str, str] = {
    "goal": "G",
    "fact": "F",
    "conjecture": "C",
    "decision": "D",
    "question": "Q",
}
LINK_EDGE_TYPES = frozenset({"depends", "supports", "contradicts"})

OP_SPECS: dict[str, dict[str, Any]] = {
    "add_node": {
        "required": ("kind", "statement"),
        "optional": (
            "id",
            "scope",
            "scope_universal",
            "falsifier",
            "review_after",
            "tags",
            "selection",
            "revisit_if",
            "note",
            "why_it_matters",
        ),
        "event_type": "node.created",
        "en_summary": "Create a goal, decision, question, conjecture, or fact node (auto-generates id if omitted).",
        "zh_summary": "创建 goal、decision、question、conjecture 或 fact 节点（缺省 id 时自动按前缀+1分配）。",
        "notes_en": "conjecture requires falsifier; decision defaults selection='single'; fact with human_utterance rejects hedged wording without explicit certainty.",
        "notes_zh": "conjecture 必填 falsifier；decision 默认 selection='single'；human_utterance 来源的 fact 含不确定语气时默认拒绝。",
    },
    "assert_fact": {
        "required": ("statement", "basis", "certainty", "observed_at"),
        "optional": ("id", "scope", "scope_universal", "told_by", "review_after", "note"),
        "event_type": "node.created + evidence.added",
        "en_summary": "Create a fact node alongside its initial grounded testimony evidence (requires scope OR scope_universal=true).",
        "zh_summary": "创建 fact 节点并同时附加带认知框架的初始 testimony 证据（non-empty scope 与 scope_universal=true 二选一必填）。",
        "notes_en": "source.kind must be human_utterance (with confirmation if actor=ai) or conversation_summary; rejects hedged quotes without certainty, told_by quotes lacking speaker certainty in confirmation.quote, and guess/assumed testimony.",
        "notes_zh": "source.kind 仅限 human_utterance（AI 写入须含 confirmation）或 conversation_summary；拒绝未确认的不确定语气、仅原话含确定词的 told_by 转述以及 guess/assumed。",
    },
    "add_question": {
        "required": ("statement",),
        "optional": ("id", "why_it_matters", "blocks", "tags", "review_after"),
        "event_type": "node.created (+ edge.proposed)",
        "en_summary": "Create an open question node (Q<n>) and optionally propose depends edges from blocked nodes.",
        "zh_summary": "创建未决问题节点（Q<n>），并可选通过 blocks 提议阻塞节点的 depends 边（仅提议，不自动确认）。",
        "notes_en": "Does not require falsifier or scope; open questions keep validity='in' and mark blocked decisions.",
        "notes_zh": "无需 falsifier 或 scope；open 问题有效性为 in，通过 confirmed depends 阻塞的决策会被标记。",
    },
    "answer_question": {
        "required": ("id", "answer_node", "note"),
        "optional": (),
        "event_type": "question.answered",
        "en_summary": "Resolve an open question by linking to an existing fact, decision, or goal answer node.",
        "zh_summary": "解答未决问题，并关联到已存在的 fact、decision 或 goal 节点。",
        "notes_en": "Human-gated (delegated not allowed); marks dependent nodes needs_review.",
        "notes_zh": "受人工闸门约束（禁止 delegated）；状态变化会触发依赖节点 needs_review。",
    },
    "drop_question": {
        "required": ("id", "reason"),
        "optional": (),
        "event_type": "question.dropped",
        "en_summary": "Close an open question as dropped with a rationale.",
        "zh_summary": "将未决问题关闭为 dropped 并记录原因。",
        "notes_en": "Human-gated (delegated not allowed); marks dependent nodes needs_review.",
        "notes_zh": "受人工闸门约束（禁止 delegated）；状态变化会触发依赖节点 needs_review。",
    },
    "revise_node": {
        "required": ("id", "reason"),
        "optional": ("statement", "scope", "review_after", "falsifier", "revisit_if", "note"),
        "event_type": "node.revised",
        "en_summary": "Update node statement, scope, review_after, falsifier, revisit_if, or note with a reason.",
        "zh_summary": "修订节点的陈述、作用域、复核时间、证伪条件、重审条件或备注（须说明 reason）。",
        "notes_en": "Use `promote` (not `revise_node`) to promote a conjecture to fact. Revising `statement` or `scope` on a decision is human-gated (revising only `revisit_if`/`review_after`/`note`/`reason` is not).",
        "notes_zh": "conjecture 晋升为 fact 请使用 `promote`，不要直接用 `revise_node`；修改 decision 节点的 `statement` 或 `scope` 属人工闸门操作（仅改 `revisit_if`/`review_after`/`note`/`reason` 不受限）。",
    },
    "promote": {
        "required": ("id", "reason"),
        "optional": (),
        "event_type": "node.revised",
        "en_summary": "Promote a verified conjecture to fact (requires confidence=verified and non-empty source.quote).",
        "zh_summary": "将已证实的 conjecture 晋升为 fact（要求派生置信度为 verified 且 source.quote 非空）。",
        "notes_en": "Human-gated; cannot use source.kind=delegated.",
        "notes_zh": "受人工闸门约束；禁止使用 source.kind=delegated。",
    },
    "deprecate_node": {
        "required": ("id", "reason"),
        "optional": (),
        "event_type": "node.deprecated",
        "en_summary": "Mark a node as deprecated without erasing history.",
        "zh_summary": "将节点标记为已废弃（保留历史）。",
        "notes_en": "Human-gated (delegated permitted only for decision nodes).",
        "notes_zh": "受人工闸门约束（仅 decision 节点允许 delegated）。",
    },
    "add_evidence": {
        "required": ("node", "kind", "method", "result", "observed_at", "reproducible"),
        "optional": ("id", "scope", "excerpt", "path", "uri", "note", "basis", "certainty", "told_by"),
        "event_type": "evidence.added",
        "en_summary": "Attach evidence to a node (auto-computes file_sha256 and checks unique excerpt match for path).",
        "zh_summary": "为节点附加证据（提供 path 时自动计算 file_sha256 并校验 excerpt 在文件中唯一命中）。",
        "notes_en": "testimony is human-gated and requires basis & certainty on AI apply writes (told_by when basis='told_by'; guess/assumed rejected); delegated never allowed.",
        "notes_zh": "testimony 受人工闸门约束且 AI 写入必填 basis 与 certainty（basis='told_by' 时必填 told_by；拒绝 guess/assumed）；任何证据禁止 delegated。",
    },
    "retract_evidence": {
        "required": ("id", "reason"),
        "optional": (),
        "event_type": "evidence.retracted",
        "en_summary": "Retract an existing evidence record by evidence id and trigger confidence recomputation.",
        "zh_summary": "按证据 ID 撤回已有证据并触发置信度重算。",
        "notes_en": "Parent node id is looked up automatically from existing state.",
        "notes_zh": "关联节点 ID 会根据当前状态自动查找。",
    },
    "raise_defeater": {
        "required": ("node", "statement"),
        "optional": ("id",),
        "event_type": "defeater.raised",
        "en_summary": "Raise an open defeater/counterexample against a node.",
        "zh_summary": "对节点提出一个待解决的反对理由/反例（defeater）。",
        "notes_en": "Auto-generates DF<n+1> id if omitted; delegated not allowed.",
        "notes_zh": "缺省 id 时自动生成 DF<n+1>；禁止 delegated。",
    },
    "resolve_defeater": {
        "required": ("id", "resolution", "note"),
        "optional": (),
        "event_type": "defeater.resolved",
        "en_summary": "Resolve an open defeater as refuted, accepted, or mitigated.",
        "zh_summary": "解决反对理由（refuted | accepted | mitigated）。",
        "notes_en": "Parent node id is looked up automatically from defeater id.",
        "notes_zh": "关联节点 ID 会根据 defeater ID 自动查找。",
    },
    "record_search": {
        "required": ("node", "method", "query", "outcome", "note"),
        "optional": ("search_kind",),
        "event_type": "search.recorded",
        "en_summary": "Record a defeater search on a node; both method and query must be non-empty (self-reported).",
        "zh_summary": "记录一次反例检索（method 与 query 均必须非空；注：此字段为执行者自述）。",
        "notes_en": "method and query are self-attested; verified only if accompanied by reproducible checks.",
        "notes_zh": "method/query 属于自述记录，如需高可信度需配合可复现证据。",
    },
    "link": {
        "required": ("src", "dst", "type", "rationale"),
        "optional": ("reopen_reason",),
        "event_type": "edge.proposed",
        "en_summary": "Propose a depends, supports, or contradicts edge between nodes.",
        "zh_summary": "提议节点间的 depends、supports 或 contradicts 边（初始状态为 proposed）。",
        "notes_en": "Use `link_under` for under edges; proposals are not human-gated.",
        "notes_zh": "under 边请用 `link_under`；提议边不需要人工闸门，但确认需 resolve_edge。",
    },
    "resolve_edge": {
        "required": ("src", "dst", "type", "state", "note"),
        "optional": (),
        "event_type": "edge.resolved",
        "en_summary": "Resolve a depends, supports, or contradicts edge to confirmed, rejected, or investigating.",
        "zh_summary": "将 depends、supports 或 contradicts 边裁决为 confirmed、rejected 或 investigating。",
        "notes_en": "Human-gated; delegated permitted only when src is a decision node.",
        "notes_zh": "受人工闸门约束；仅当 src 为 decision 节点时允许使用 delegated。",
    },
    "link_under": {
        "required": ("child", "decision", "option", "rationale"),
        "optional": ("reopen_reason",),
        "event_type": "edge.proposed",
        "en_summary": "Propose attaching a child node under a specific option of a decision node.",
        "zh_summary": "提议将子节点挂到某个决策节点的指定选项下（under 边，状态为 proposed）。",
        "notes_en": "Target option must already exist on the decision node.",
        "notes_zh": "目标选项必须已在对应 decision 节点上定义。",
    },
    "resolve_under": {
        "required": ("child", "decision", "option", "state", "note"),
        "optional": (),
        "event_type": "edge.resolved",
        "en_summary": "Resolve an under edge attaching child to decision[option].",
        "zh_summary": "裁决子节点挂在决策选项下的 under 边状态。",
        "notes_en": "Human-gated; delegated permitted only when child is a decision node.",
        "notes_zh": "受人工闸门约束；仅当 child 为 decision 节点时允许使用 delegated。",
    },
    "define_option": {
        "required": ("decision", "key", "summary", "state"),
        "optional": ("reason_rejected", "note"),
        "event_type": "option.defined",
        "en_summary": "Define an option (state: chosen, reserved, or rejected) on a decision node.",
        "zh_summary": "在 decision 节点上定义一个选项（状态为 chosen、reserved 或 rejected）。",
        "notes_en": "state='rejected' requires non-empty reason_rejected; human-gated (delegated allowed).",
        "notes_zh": "state='rejected' 时必填非空 reason_rejected；受人工闸门约束（decision 允许 delegated）。",
    },
    "set_option_state": {
        "required": ("decision", "key", "state", "reason"),
        "optional": ("reopen_reason",),
        "event_type": "option.state_set",
        "en_summary": "Transition an existing option on a decision node to chosen, reserved, or rejected.",
        "zh_summary": "变更 decision 节点上已有选项的状态（chosen、reserved 或 rejected）。",
        "notes_en": "Reopening rejected -> chosen requires reopen_reason; human-gated (delegated allowed).",
        "notes_zh": "将 rejected 选项改回 chosen 时必填非空 reopen_reason；受人工闸门约束（decision 允许 delegated）。",
    },
    "reaffirm": {
        "required": ("id", "note"),
        "optional": (),
        "event_type": "node.reaffirmed",
        "en_summary": "Reaffirm a node, updating ack_ts and clearing delegated if authored with human_utterance.",
        "zh_summary": "重新确认节点，更新 ack_ts；使用 human_utterance 重新确认会清除该节点的 delegated 标记。",
        "notes_en": "Human-gated (delegated allowed only on decision nodes; does not clear delegated).",
        "notes_zh": "受人工闸门约束（仅 decision 允许 delegated，但只有 human_utterance 会清除 delegated 标记）。",
    },
}


def next_node_id(state: GraphState, kind: str) -> str:
    """Return the next unused node ID `<PREFIX><max+1>` for the given kind."""
    if kind not in KIND_ID_PREFIX:
        raise UsageError("INVALID_ARGS", "err.invalid_args", detail=f"unsupported node kind {kind!r}")
    prefix = KIND_ID_PREFIX[kind]
    pat = re.compile(rf"^{re.escape(prefix)}(\d+)$")
    max_num = 0
    for nid in state.nodes:
        m = pat.match(nid)
        if m:
            val = int(m.group(1))
            if val > max_num:
                max_num = val
    return f"{prefix}{max_num + 1}"


def next_evidence_id(state: GraphState) -> str:
    """Return the next unused evidence ID `E<max+1>`."""
    pat = re.compile(r"^E(\d+)$")
    max_num = 0
    for eid in state.evidence:
        m = pat.match(eid)
        if m:
            val = int(m.group(1))
            if val > max_num:
                max_num = val
    return f"E{max_num + 1}"


def next_defeater_id(state: GraphState) -> str:
    """Return the next unused defeater ID `DF<max+1>`."""
    pat = re.compile(r"^DF(\d+)$")
    max_num = 0
    for did in state.defeaters:
        m = pat.match(did)
        if m:
            val = int(m.group(1))
            if val > max_num:
                max_num = val
    return f"DF{max_num + 1}"


def resolve_actor(
    *,
    cli_type: str | None = None,
    cli_id: str | None = None,
    cli_model: str | None = None,
) -> tuple[dict[str, Any], bool]:
    """Resolve actor from CLI flags > QUINE_ACTOR_* env vars > default unspecified AI."""
    env_type = os.environ.get("QUINE_ACTOR_TYPE", "").strip() or None
    env_id = os.environ.get("QUINE_ACTOR_ID", "").strip() or None
    env_model = os.environ.get("QUINE_ACTOR_MODEL", "").strip() or None

    raw_type = cli_type if cli_type is not None else env_type
    raw_id = cli_id if cli_id is not None else env_id
    raw_model = cli_model if cli_model is not None else env_model

    all_missing = raw_type is None and raw_id is None and raw_model is None
    actor_type = raw_type if raw_type is not None else "ai"
    actor_id = raw_id if raw_id is not None else "unspecified"

    if actor_type not in ACTOR_TYPES:
        raise UsageError("INVALID_ARGS", "err.invalid_args", detail=f"actor.type must be in {sorted(ACTOR_TYPES)}")
    if not isinstance(actor_id, str) or actor_id.strip() == "":
        raise UsageError("INVALID_ARGS", "err.invalid_args", detail="actor.id must be a non-empty string")
    actor: dict[str, Any] = {"type": actor_type, "id": actor_id}
    if raw_model is not None:
        if not isinstance(raw_model, str) or raw_model.strip() == "":
            raise UsageError("INVALID_ARGS", "err.invalid_args", detail="actor.model must be non-empty if specified")
        actor["model"] = raw_model
    return actor, all_missing


def _require_non_empty_str(op_obj: dict[str, Any], field: str) -> str:
    if field not in op_obj:
        raise BusinessError("PAYLOAD_MISSING_FIELD", "err.apply_missing_field", field=field)
    val = op_obj[field]
    if not isinstance(val, str) or val.strip() == "":
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.apply_field_invalid",
            field=field,
            detail="must be a non-empty string",
        )
    return val


def _validate_op_keys(op_obj: dict[str, Any], op_name: str) -> None:
    spec = OP_SPECS[op_name]
    allowed = {"op", "source"} | set(spec["required"]) | set(spec["optional"])
    unknown = sorted(set(op_obj.keys()) - allowed)
    if unknown:
        raise BusinessError(
            "UNKNOWN_FIELD",
            "err.apply_unknown_fields",
            op=op_name,
            fields=", ".join(unknown),
        )
    for req in spec["required"]:
        if req not in op_obj:
            raise BusinessError("PAYLOAD_MISSING_FIELD", "err.apply_missing_field", field=req)


def _dedup_causes(state: GraphState, candidates: list[str | None]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for cid in candidates:
        if cid and cid in state.seen_event_ids and cid not in seen:
            seen.add(cid)
            out.append(cid)
    return out


def _resolve_op_source(op_obj: dict[str, Any], op_name: str, actor: dict[str, Any], ref_hint: str | None = None) -> dict[str, Any]:
    if "source" in op_obj:
        raw_source = op_obj.get("source")
        if not isinstance(raw_source, dict):
            raise BusinessError("SOURCE_TYPE", "err.source_type", detail=f"got {type(raw_source).__name__}")
        return copy.deepcopy(raw_source)
    if actor["type"] == "human":
        return {"kind": "human_utterance"}
    if op_name == "add_evidence":
        src: dict[str, Any] = {"kind": "evidence"}
        if ref_hint is not None:
            src["ref"] = ref_hint
        return src
    return {"kind": "derivation"}


def _build_events_from_op(
    op_obj: dict[str, Any],
    state: GraphState,
    actor: dict[str, Any],
    *,
    next_id_fn: Any,
    project_root: Path,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any] | None, str]:
    """Translate a single operation into 1+ unredacted events, canonical normalized op, optional new node info, and primary subject."""
    if not isinstance(op_obj, dict):
        raise BusinessError("VALIDATION_ERROR", "err.apply_not_object")
    op_name = op_obj.get("op")
    if not isinstance(op_name, str) or op_name not in OP_SPECS:
        raise BusinessError("UNKNOWN_EVENT_TYPE", "err.apply_unknown_op", op=str(op_name))

    _validate_op_keys(op_obj, op_name)

    canon_op: dict[str, Any] = {"op": op_name}
    new_node_info: dict[str, Any] | None = None
    events: list[dict[str, Any]] = []
    primary_subject = ""

    def _make_ev(ev_type: str, subj: str, payload: dict[str, Any], src: dict[str, Any], causes: list[str]) -> dict[str, Any]:
        ts_str, ev_id = next_id_fn()
        return {
            "id": ev_id,
            "ts": ts_str,
            "actor": dict(actor),
            "type": ev_type,
            "subject": subj,
            "payload": payload,
            "source": src,
            "causes": causes,
            "schema_v": EVENT_SCHEMA_V,
        }

    if op_name == "add_node":
        kind = _require_non_empty_str(op_obj, "kind")
        if kind not in NODE_KINDS:
            raise BusinessError("VALIDATION_ERROR", "err.apply_field_invalid", field="kind", detail=f"got {kind!r}")
        statement = _require_non_empty_str(op_obj, "statement")
        if "id" in op_obj and op_obj["id"] is not None:
            nid = _require_non_empty_str(op_obj, "id")
        else:
            nid = next_node_id(state, kind)
        primary_subject = nid
        canon_op["id"] = nid
        canon_op["kind"] = kind
        canon_op["statement"] = statement
        payload: dict[str, Any] = {"kind": kind, "statement": statement}
        if kind == "decision":
            sel = op_obj.get("selection")
            if sel is None:
                sel = "single"
            elif sel not in DECISION_SELECTIONS:
                raise BusinessError("VALIDATION_ERROR", "err.apply_field_invalid", field="selection", detail=f"got {sel!r}")
            canon_op["selection"] = sel
            payload["selection"] = sel
        elif "selection" in op_obj and op_obj["selection"] is not None:
            payload["selection"] = op_obj["selection"]
            canon_op["selection"] = op_obj["selection"]
        for opt_k in ("scope", "scope_universal", "falsifier", "review_after", "tags", "revisit_if", "note", "why_it_matters"):
            if opt_k in op_obj and op_obj[opt_k] is not None:
                payload[opt_k] = copy.deepcopy(op_obj[opt_k])
                canon_op[opt_k] = copy.deepcopy(op_obj[opt_k])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev("node.created", nid, payload, resolved_source, []))
        new_node_info = {"id": nid, "kind": kind, "statement": statement}

    elif op_name == "assert_fact":
        statement = _require_non_empty_str(op_obj, "statement")
        basis = _require_non_empty_str(op_obj, "basis")
        certainty = _require_non_empty_str(op_obj, "certainty")
        observed_at = _require_non_empty_str(op_obj, "observed_at")
        has_scope = "scope" in op_obj and op_obj["scope"] is not None
        raw_su = op_obj.get("scope_universal")
        if "scope_universal" in op_obj and raw_su is not None and type(raw_su) is not bool:
            raise BusinessError("VALIDATION_ERROR", "err.apply_field_invalid", field="scope_universal", detail="must be a boolean")
        has_su_true = raw_su is True
        if has_scope:
            sc_val = op_obj["scope"]
            if not isinstance(sc_val, dict) or len(sc_val) == 0:
                raise BusinessError("VALIDATION_ERROR", "err.assert_fact_scope_required")
        if has_scope == has_su_true:
            raise BusinessError("VALIDATION_ERROR", "err.assert_fact_scope_required")
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        if resolved_source.get("kind") not in ("human_utterance", "conversation_summary"):
            raise BusinessError("VALIDATION_ERROR", "err.assert_fact_source_kind")

        if "id" in op_obj and op_obj["id"] is not None:
            nid = _require_non_empty_str(op_obj, "id")
        else:
            nid = next_node_id(state, "fact")
        eid = next_evidence_id(state)
        primary_subject = nid
        canon_op.update(
            {
                "id": nid,
                "evidence_id": eid,
                "statement": statement,
                "basis": basis,
                "certainty": certainty,
                "observed_at": observed_at,
            }
        )
        node_payload: dict[str, Any] = {"kind": "fact", "statement": statement}
        if has_scope:
            node_payload["scope"] = copy.deepcopy(op_obj["scope"])
            canon_op["scope"] = copy.deepcopy(op_obj["scope"])
        else:
            node_payload["scope_universal"] = True
            canon_op["scope_universal"] = True
        for opt_k in ("review_after", "note"):
            if opt_k in op_obj and op_obj[opt_k] is not None:
                node_payload[opt_k] = op_obj[opt_k]
                canon_op[opt_k] = op_obj[opt_k]

        ev_payload: dict[str, Any] = {
            "evidence_id": eid,
            "kind": "testimony",
            "method": f"assert_fact ({basis})",
            "result": "supports",
            "observed_at": observed_at,
            "reproducible": False,
            "basis": basis,
            "certainty": certainty,
        }
        if "told_by" in op_obj and op_obj["told_by"] is not None:
            ev_payload["told_by"] = op_obj["told_by"]
            canon_op["told_by"] = op_obj["told_by"]
        if "note" in op_obj and op_obj["note"] is not None:
            ev_payload["note"] = op_obj["note"]

        canon_op["source"] = copy.deepcopy(resolved_source)
        ev1 = _make_ev("node.created", nid, node_payload, resolved_source, [])
        ev2 = _make_ev(
            "evidence.added",
            nid,
            ev_payload,
            copy.deepcopy(resolved_source),
            [ev1["id"]],
        )
        events.extend([ev1, ev2])
        new_node_info = {"id": nid, "kind": "fact", "statement": statement}

    elif op_name == "add_question":
        statement = _require_non_empty_str(op_obj, "statement")
        if "id" in op_obj and op_obj["id"] is not None:
            qid = _require_non_empty_str(op_obj, "id")
        else:
            qid = next_node_id(state, "question")
        primary_subject = qid
        canon_op.update({"id": qid, "statement": statement})
        q_payload: dict[str, Any] = {"kind": "question", "statement": statement}
        for opt_k in ("why_it_matters", "tags", "review_after"):
            if opt_k in op_obj and op_obj[opt_k] is not None:
                q_payload[opt_k] = copy.deepcopy(op_obj[opt_k])
                canon_op[opt_k] = copy.deepcopy(op_obj[opt_k])

        blocks_raw = op_obj.get("blocks")
        blocks_clean: list[str] = []
        if "blocks" in op_obj and blocks_raw is not None:
            if not isinstance(blocks_raw, list) or not all(isinstance(x, str) and x.strip() != "" for x in blocks_raw):
                raise BusinessError(
                    "VALIDATION_ERROR",
                    "err.apply_field_invalid",
                    field="blocks",
                    detail="must be a list of non-empty node IDs",
                )
            seen_blk: set[str] = set()
            for blk_id in blocks_raw:
                if blk_id not in seen_blk:
                    seen_blk.add(blk_id)
                    blocks_clean.append(blk_id)
            canon_op["blocks"] = list(blocks_clean)

        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        ev1 = _make_ev("node.created", qid, q_payload, resolved_source, [])
        events.append(ev1)
        for blk_id in blocks_clean:
            bnode = state.nodes.get(blk_id)
            blk_causes = [ev1["id"]]
            if bnode is not None and bnode.last_event_id:
                blk_causes.append(bnode.last_event_id)
            events.append(
                _make_ev(
                    "edge.proposed",
                    f"{blk_id}->depends->{qid}",
                    {
                        "edge": {"src": blk_id, "type": "depends", "dst": qid},
                        "rationale": f"Blocked pending open question {qid}",
                    },
                    {"kind": "derivation", "ref": f"add_question:{qid}"},
                    blk_causes,
                )
            )
        new_node_info = {"id": qid, "kind": "question", "statement": statement}

    elif op_name == "answer_question":
        qid = _require_non_empty_str(op_obj, "id")
        answer_node = _require_non_empty_str(op_obj, "answer_node")
        note = _require_non_empty_str(op_obj, "note")
        primary_subject = qid
        canon_op.update({"id": qid, "answer_node": answer_node, "note": note})
        q_node = state.nodes.get(qid)
        a_node = state.nodes.get(answer_node)
        causes = _dedup_causes(
            state,
            [
                q_node.last_event_id if q_node else None,
                a_node.last_event_id if a_node else None,
            ],
        )
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(
            _make_ev(
                "question.answered",
                qid,
                {"answer_node": answer_node, "note": note},
                resolved_source,
                causes,
            )
        )

    elif op_name == "drop_question":
        qid = _require_non_empty_str(op_obj, "id")
        reason = _require_non_empty_str(op_obj, "reason")
        primary_subject = qid
        canon_op.update({"id": qid, "reason": reason})
        q_node = state.nodes.get(qid)
        causes = _dedup_causes(state, [q_node.last_event_id if q_node else None])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev("question.dropped", qid, {"reason": reason}, resolved_source, causes))

    elif op_name == "revise_node":
        nid = _require_non_empty_str(op_obj, "id")
        reason = _require_non_empty_str(op_obj, "reason")
        primary_subject = nid
        canon_op["id"] = nid
        canon_op["reason"] = reason
        payload = {"reason": reason}
        for opt_k in ("statement", "scope", "review_after", "falsifier", "revisit_if", "note"):
            if opt_k in op_obj and op_obj[opt_k] is not None:
                payload[opt_k] = copy.deepcopy(op_obj[opt_k])
                canon_op[opt_k] = copy.deepcopy(op_obj[opt_k])
        node = state.nodes.get(nid)
        causes = _dedup_causes(state, [node.last_event_id if node else None])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev("node.revised", nid, payload, resolved_source, causes))

    elif op_name == "promote":
        nid = _require_non_empty_str(op_obj, "id")
        reason = _require_non_empty_str(op_obj, "reason")
        primary_subject = nid
        canon_op["id"] = nid
        canon_op["reason"] = reason
        payload = {"kind": "fact", "reason": reason}
        node = state.nodes.get(nid)
        causes = _dedup_causes(state, [node.last_event_id if node else None])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev("node.revised", nid, payload, resolved_source, causes))

    elif op_name in ("deprecate_node", "reaffirm"):
        nid = _require_non_empty_str(op_obj, "id")
        text_k = "reason" if op_name == "deprecate_node" else "note"
        text_v = _require_non_empty_str(op_obj, text_k)
        primary_subject = nid
        canon_op["id"] = nid
        canon_op[text_k] = text_v
        payload = {text_k: text_v}
        node = state.nodes.get(nid)
        causes = _dedup_causes(state, [node.last_event_id if node else None])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev(OP_SPECS[op_name]["event_type"], nid, payload, resolved_source, causes))

    elif op_name == "add_evidence":
        nid = _require_non_empty_str(op_obj, "node")
        ev_kind = _require_non_empty_str(op_obj, "kind")
        method = _require_non_empty_str(op_obj, "method")
        result = _require_non_empty_str(op_obj, "result")
        observed_at = _require_non_empty_str(op_obj, "observed_at")
        reproducible = op_obj["reproducible"]
        if not isinstance(reproducible, bool):
            raise BusinessError("VALIDATION_ERROR", "err.apply_field_invalid", field="reproducible", detail="must be boolean")
        if "id" in op_obj and op_obj["id"] is not None:
            eid = _require_non_empty_str(op_obj, "id")
        else:
            eid = next_evidence_id(state)
        primary_subject = nid
        canon_op.update(
            {
                "id": eid,
                "node": nid,
                "kind": ev_kind,
                "method": method,
                "result": result,
                "observed_at": observed_at,
                "reproducible": reproducible,
            }
        )
        payload = {
            "evidence_id": eid,
            "kind": ev_kind,
            "method": method,
            "result": result,
            "observed_at": observed_at,
            "reproducible": reproducible,
        }
        for opt_k in ("scope", "excerpt", "path", "uri", "note", "basis", "certainty", "told_by"):
            if opt_k in op_obj and op_obj[opt_k] is not None:
                payload[opt_k] = copy.deepcopy(op_obj[opt_k])
                canon_op[opt_k] = copy.deepcopy(op_obj[opt_k])
        if ev_kind == "testimony" and actor.get("type") == "ai":
            if "basis" not in op_obj or op_obj["basis"] is None:
                raise BusinessError("PAYLOAD_MISSING_FIELD", "err.apply_missing_field", field="basis")
            if "certainty" not in op_obj or op_obj["certainty"] is None:
                raise BusinessError("PAYLOAD_MISSING_FIELD", "err.apply_missing_field", field="certainty")
        if "path" in payload and payload["path"] is not None:
            if not isinstance(payload["path"], str) or payload["path"].strip() == "":
                raise BusinessError("VALIDATION_ERROR", "err.apply_field_invalid", field="path", detail="must be non-empty string")
            sha = verify_evidence_for_append(
                project_root,
                payload["path"],
                payload.get("excerpt"),
                None,
            )
            payload["file_sha256"] = sha
            canon_op["file_sha256"] = sha
        node = state.nodes.get(nid)
        causes = _dedup_causes(state, [node.last_event_id if node else None])
        ref_hint = payload.get("path") or payload.get("uri")
        resolved_source = _resolve_op_source(op_obj, op_name, actor, ref_hint=ref_hint)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev("evidence.added", nid, payload, resolved_source, causes))

    elif op_name == "retract_evidence":
        eid = _require_non_empty_str(op_obj, "id")
        reason = _require_non_empty_str(op_obj, "reason")
        ev_obj = state.evidence.get(eid)
        if ev_obj is None:
            raise BusinessError("EVIDENCE_NOT_FOUND", "err.apply_evidence_not_found", evidence_id=eid)
        primary_subject = ev_obj.node_id
        canon_op.update({"id": eid, "reason": reason})
        payload = {"evidence_id": eid, "reason": reason}
        causes = _dedup_causes(state, [ev_obj.event_id])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev("evidence.retracted", ev_obj.node_id, payload, resolved_source, causes))

    elif op_name == "raise_defeater":
        nid = _require_non_empty_str(op_obj, "node")
        statement = _require_non_empty_str(op_obj, "statement")
        if "id" in op_obj and op_obj["id"] is not None:
            did = _require_non_empty_str(op_obj, "id")
        else:
            did = next_defeater_id(state)
        primary_subject = nid
        canon_op.update({"id": did, "node": nid, "statement": statement})
        payload = {"defeater_id": did, "statement": statement}
        node = state.nodes.get(nid)
        causes = _dedup_causes(state, [node.last_event_id if node else None])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev("defeater.raised", nid, payload, resolved_source, causes))

    elif op_name == "resolve_defeater":
        did = _require_non_empty_str(op_obj, "id")
        resolution = _require_non_empty_str(op_obj, "resolution")
        note = _require_non_empty_str(op_obj, "note")
        d_obj = state.defeaters.get(did)
        if d_obj is None:
            raise BusinessError("DEFEATER_NOT_FOUND", "err.apply_defeater_not_found", defeater_id=did)
        primary_subject = d_obj.node_id
        canon_op.update({"id": did, "resolution": resolution, "note": note})
        payload = {"defeater_id": did, "resolution": resolution, "note": note}
        causes = _dedup_causes(state, [d_obj.raised_event_id])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev("defeater.resolved", d_obj.node_id, payload, resolved_source, causes))

    elif op_name == "record_search":
        nid = _require_non_empty_str(op_obj, "node")
        method = _require_non_empty_str(op_obj, "method")
        query = _require_non_empty_str(op_obj, "query")
        outcome = _require_non_empty_str(op_obj, "outcome")
        note = _require_non_empty_str(op_obj, "note")
        skind = op_obj.get("search_kind", "defeater_search")
        if not isinstance(skind, str) or skind not in SEARCH_KINDS:
            raise BusinessError("VALIDATION_ERROR", "err.apply_field_invalid", field="search_kind", detail=f"got {skind!r}")
        primary_subject = nid
        canon_op.update(
            {
                "node": nid,
                "search_kind": skind,
                "method": method,
                "query": query,
                "outcome": outcome,
                "note": note,
            }
        )
        payload = {
            "search_kind": skind,
            "outcome": outcome,
            "note": note,
            "method": method,
            "query": query,
        }
        node = state.nodes.get(nid)
        causes = _dedup_causes(state, [node.last_event_id if node else None])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev("search.recorded", nid, payload, resolved_source, causes))

    elif op_name in ("link", "resolve_edge"):
        src = _require_non_empty_str(op_obj, "src")
        dst = _require_non_empty_str(op_obj, "dst")
        etype = _require_non_empty_str(op_obj, "type")
        if etype == "under":
            raise BusinessError(
                "VALIDATION_ERROR",
                "err.apply_field_invalid",
                field="type",
                detail="use link_under / resolve_under for under edges",
            )
        if etype not in LINK_EDGE_TYPES:
            raise BusinessError("VALIDATION_ERROR", "err.apply_field_invalid", field="type", detail=f"got {etype!r}")
        primary_subject = f"{src}->{etype}->{dst}"
        canon_op.update({"src": src, "dst": dst, "type": etype})
        edge_ref = {"src": src, "type": etype, "dst": dst}
        if op_name == "link":
            rationale = _require_non_empty_str(op_obj, "rationale")
            canon_op["rationale"] = rationale
            payload = {"edge": edge_ref, "rationale": rationale}
            if op_obj.get("reopen_reason") is not None:
                rr = _require_non_empty_str(op_obj, "reopen_reason")
                payload["reopen_reason"] = rr
                canon_op["reopen_reason"] = rr
        else:
            estate = _require_non_empty_str(op_obj, "state")
            note = _require_non_empty_str(op_obj, "note")
            canon_op.update({"state": estate, "note": note})
            payload = {"edge": edge_ref, "state": estate, "note": note}
        existing_edge = state.edges.get((src, etype, dst, ""))
        if op_name == "resolve_edge" and existing_edge is not None:
            causes = _dedup_causes(state, [existing_edge.last_event_id])
        else:
            sn = state.nodes.get(src)
            dn = state.nodes.get(dst)
            causes = _dedup_causes(state, [sn.last_event_id if sn else None, dn.last_event_id if dn else None])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev(OP_SPECS[op_name]["event_type"], primary_subject, payload, resolved_source, causes))

    elif op_name in ("link_under", "resolve_under"):
        child = _require_non_empty_str(op_obj, "child")
        decision = _require_non_empty_str(op_obj, "decision")
        option = _require_non_empty_str(op_obj, "option")
        primary_subject = f"{child}->under->{decision}[{option}]"
        canon_op.update({"child": child, "decision": decision, "option": option})
        edge_ref = {"src": child, "type": "under", "dst": decision, "option": option}
        if op_name == "link_under":
            rationale = _require_non_empty_str(op_obj, "rationale")
            canon_op["rationale"] = rationale
            payload = {"edge": edge_ref, "rationale": rationale}
            if op_obj.get("reopen_reason") is not None:
                rr = _require_non_empty_str(op_obj, "reopen_reason")
                payload["reopen_reason"] = rr
                canon_op["reopen_reason"] = rr
        else:
            estate = _require_non_empty_str(op_obj, "state")
            note = _require_non_empty_str(op_obj, "note")
            canon_op.update({"state": estate, "note": note})
            payload = {"edge": edge_ref, "state": estate, "note": note}
        existing_edge = state.edges.get((child, "under", decision, option))
        if op_name == "resolve_under" and existing_edge is not None:
            causes = _dedup_causes(state, [existing_edge.last_event_id])
        else:
            cn = state.nodes.get(child)
            dn = state.nodes.get(decision)
            causes = _dedup_causes(state, [cn.last_event_id if cn else None, dn.last_event_id if dn else None])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev(OP_SPECS[op_name]["event_type"], primary_subject, payload, resolved_source, causes))

    elif op_name in ("define_option", "set_option_state"):
        decision = _require_non_empty_str(op_obj, "decision")
        key = _require_non_empty_str(op_obj, "key")
        estate = _require_non_empty_str(op_obj, "state")
        primary_subject = decision
        canon_op.update({"decision": decision, "key": key, "state": estate})
        if op_name == "define_option":
            summary = _require_non_empty_str(op_obj, "summary")
            canon_op["summary"] = summary
            payload = {"key": key, "summary": summary, "state": estate}
            for opt_k in ("reason_rejected", "note"):
                if opt_k in op_obj and op_obj[opt_k] is not None:
                    val = op_obj[opt_k]
                    payload[opt_k] = val
                    canon_op[opt_k] = val
        else:
            reason = _require_non_empty_str(op_obj, "reason")
            canon_op["reason"] = reason
            payload = {"key": key, "state": estate, "reason": reason}
            if op_obj.get("reopen_reason") is not None:
                rr = _require_non_empty_str(op_obj, "reopen_reason")
                payload["reopen_reason"] = rr
                canon_op["reopen_reason"] = rr
        dn = state.nodes.get(decision)
        causes = _dedup_causes(state, [dn.last_event_id if dn else None])
        resolved_source = _resolve_op_source(op_obj, op_name, actor)
        canon_op["source"] = copy.deepcopy(resolved_source)
        events.append(_make_ev(OP_SPECS[op_name]["event_type"], primary_subject, payload, resolved_source, causes))

    return events, canon_op, new_node_info, primary_subject


def _compile_batch(
    ops_doc: Any,
    base_state: GraphState,
    actor: dict[str, Any],
    project_root: Path,
    *,
    redaction_mode: str,
    allow_sensitive: str | None,
) -> dict[str, Any]:
    if not isinstance(ops_doc, dict):
        raise BusinessError("VALIDATION_ERROR", "err.apply_doc_invalid", detail="root value must be a JSON object")
    unknown_top = sorted(set(ops_doc.keys()) - {"schema", "ops"})
    if unknown_top:
        raise BusinessError(
            "UNKNOWN_FIELD",
            "err.apply_doc_invalid",
            detail=f"unknown top-level fields: {', '.join(unknown_top)}",
        )
    if ops_doc.get("schema") != OPS_SCHEMA_VERSION:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.apply_doc_invalid",
            detail=f"schema must equal {OPS_SCHEMA_VERSION!r}",
        )
    ops_list = ops_doc.get("ops")
    if not isinstance(ops_list, list) or len(ops_list) == 0:
        raise BusinessError(
            "VALIDATION_ERROR",
            "err.apply_doc_invalid",
            detail="'ops' must be a non-empty list",
        )

    working_state = copy.deepcopy(base_state)
    prepared_events: list[dict[str, Any]] = []
    canonical_ops: list[dict[str, Any]] = []
    new_nodes: list[dict[str, Any]] = []
    op_summaries: list[dict[str, Any]] = []
    redaction_warnings: list[dict[str, str]] = []
    base_ms = utc_now_ms()
    event_seq = 0

    def _next_id_pair() -> tuple[str, str]:
        nonlocal event_seq
        ts_ms = base_ms + event_seq
        event_seq += 1
        return format_utc_iso_ms(ts_ms), generate_event_id(ts_ms)

    for idx, raw_op in enumerate(ops_list):
        op_no = idx + 1
        op_label = raw_op.get("op") if isinstance(raw_op, dict) and isinstance(raw_op.get("op"), str) else "<invalid>"

        try:
            op_events, canon_op, new_node, primary_subject = _build_events_from_op(
                raw_op,
                working_state,
                actor,
                next_id_fn=_next_id_pair,
                project_root=project_root,
            )
            op_gated = False
            for ev_idx, ev in enumerate(op_events):
                validate_envelope_structure(ev, require_id_ts=True)
                validate_payload_structure(ev)
                validate_human_gate(ev, working_state)
                if is_human_gated_event(ev, working_state):
                    op_gated = True
                if ev_idx == 0:
                    if op_label == "assert_fact":
                        basis_val = op_events[1]["payload"].get("basis") if len(op_events) > 1 else None
                        validate_hedged_fact(ev["source"], basis=basis_val)
                    elif (
                        op_label == "add_node"
                        and ev["payload"].get("kind") == "fact"
                        and ev["source"].get("kind") == "human_utterance"
                    ):
                        validate_hedged_fact(ev["source"])
                    elif (
                        op_label == "add_evidence"
                        and ev["payload"].get("kind") == "testimony"
                        and ev["source"].get("kind") == "human_utterance"
                    ):
                        validate_hedged_fact(ev["source"], basis=ev["payload"].get("basis"))
                check_event_redaction(
                    ev,
                    redaction_mode=redaction_mode,
                    allow_sensitive=allow_sensitive,
                    warnings_out=redaction_warnings,
                )
                if ev_idx == 0 and "redaction_override" in ev["source"]:
                    canon_op["source"] = copy.deepcopy(ev["source"])

                apply_event_strict(working_state, ev)
        except BusinessError as exc:
            raise BusinessError(
                exc.code,
                "err.apply_op_failed",
                index=op_no,
                op=op_label,
                inner_key=exc.msg_key,
                inner_params=exc.params,
            ) from exc

        prepared_events.extend(op_events)
        canonical_ops.append(canon_op)
        if new_node is not None:
            new_nodes.append(new_node)
        gated = op_gated
        first_src = op_events[0]["source"]
        op_summaries.append(
            {
                "index": op_no,
                "op": op_label,
                "event_type": OP_SPECS[op_label]["event_type"],
                "subject": primary_subject,
                "gated": gated,
                "delegated": first_src.get("kind") == "delegated",
                "source": first_src,
            }
        )

    canonical_bundle = {
        "schema": OPS_SCHEMA_VERSION,
        "actor": actor,
        "ops": canonical_ops,
    }
    digest = hashlib.sha256(
        json.dumps(canonical_bundle, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    gated_ops = [entry for entry in op_summaries if entry["gated"]]
    return {
        "digest": digest,
        "op_count": len(ops_list),
        "event_count": len(prepared_events),
        "actor": actor,
        "new_nodes": new_nodes,
        "gated_ops": gated_ops,
        "ops_summary": op_summaries,
        "redaction_warnings": redaction_warnings,
        "prepared_events": prepared_events,
    }


def apply_operations(
    project_root: Path,
    data_dir: Path,
    ops_doc: Any,
    actor: dict[str, Any],
    *,
    commit: bool = False,
    expect_digest: str | None = None,
    allow_sensitive: str | None = None,
) -> dict[str, Any]:
    """Validate an operations batch in preview mode or atomically commit when digest matches."""
    mode = "commit" if commit else "preview"
    try:
        if allow_sensitive is not None and (not isinstance(allow_sensitive, str) or allow_sensitive.strip() == ""):
            raise BusinessError("VALIDATION_ERROR", "err.allow_sensitive_empty")

        if not commit:
            cfg = load_config(data_dir)
            base_state, _ = load_graph_state_from_log(data_dir)
            compiled = _compile_batch(
                ops_doc,
                base_state,
                actor,
                project_root,
                redaction_mode=cfg["redaction"],
                allow_sensitive=allow_sensitive,
            )
            compiled.pop("prepared_events", None)
            compiled["committed"] = False
            record_apply_telemetry(
                data_dir,
                mode=mode,
                result="ok",
                code=None,
                ops_doc=ops_doc,
                valid_op_names=OP_SPECS,
            )
            return compiled

        if not expect_digest or not isinstance(expect_digest, str) or expect_digest.strip() == "":
            raise UsageError(
                "INVALID_ARGS",
                "err.invalid_args",
                detail="--commit requires --expect-digest <digest>",
            )
        expected = expect_digest.strip()

        # Fast-fail mismatched digest before even touching .cache/write.lock
        pre_cfg = load_config(data_dir)
        pre_state, _ = load_graph_state_from_log(data_dir)
        pre_compiled = _compile_batch(
            ops_doc,
            pre_state,
            actor,
            project_root,
            redaction_mode=pre_cfg["redaction"],
            allow_sensitive=allow_sensitive,
        )
        if pre_compiled["digest"] != expected:
            raise BusinessError(
                "DIGEST_MISMATCH",
                "err.apply_digest_mismatch",
                expected=expected,
                actual=pre_compiled["digest"],
            )

        with acquire_write_lock(data_dir):
            cfg = load_config(data_dir)
            base_state, _ = load_graph_state_from_log(data_dir)
            compiled = _compile_batch(
                ops_doc,
                base_state,
                actor,
                project_root,
                redaction_mode=cfg["redaction"],
                allow_sensitive=allow_sensitive,
            )
            if compiled["digest"] != expected:
                raise BusinessError(
                    "DIGEST_MISMATCH",
                    "err.apply_digest_mismatch",
                    expected=expected,
                    actual=compiled["digest"],
                )
            prepared = compiled.pop("prepared_events")
            written_files = append_prepared_events(data_dir, prepared)

        compiled["committed"] = True
        compiled["appended_count"] = len(prepared)
        compiled["event_ids"] = [e["id"] for e in prepared]
        compiled["files"] = written_files
        record_apply_telemetry(
            data_dir,
            mode=mode,
            result="ok",
            code=None,
            ops_doc=ops_doc,
            valid_op_names=OP_SPECS,
        )
        return compiled
    except QuineError as exc:
        record_apply_telemetry(
            data_dir,
            mode=mode,
            result="rejected",
            code=exc.code,
            ops_doc=ops_doc,
            valid_op_names=OP_SPECS,
        )
        raise


def get_ops_schema(lang: str) -> dict[str, Any]:
    """Return bilingual schema description for quine-ops/1 and all supported operations."""
    ops_out: dict[str, Any] = {}
    for name, spec in OP_SPECS.items():
        ops_out[name] = {
            "event_type": spec["event_type"],
            "summary": spec["zh_summary"] if lang == "zh" else spec["en_summary"],
            "required": list(spec["required"]),
            "optional": list(spec["optional"]),
            "source_optional": True,
            "notes": spec["notes_zh"] if lang == "zh" else spec["notes_en"],
        }
    zh_mode = lang == "zh"
    source_schema = (
        {
            "kind": sorted({"human_utterance", "conversation_summary", "evidence", "derivation", "delegated"}),
            "quote": "可选原话（当 actor.type='ai' 且 source.kind='human_utterance'，或人工闸门/promote/delegated 事件时必填非空原文）",
            "confirmation": {
                "quote": "人对 AI 复述文本的确认原话（actor.type='ai' 且 source.kind='human_utterance' 时必填；若 same_as_quote=true 且直接回复 AI 所列选项或复述，可省略）",
                "readback": "AI 呈现给人看的复述内容（与 confirmation.quote 配套；当 same_as_quote=true 时可省略）",
                "same_as_quote": "布尔值（默认 false）；仅当 source.quote 本身就是人对 AI 所列选项或复述的直接回答时才可设为 true",
                "first_reaction": f"人对首次复述的第一反应，可选值：{' | '.join(sorted(CONFIRMATION_FIRST_REACTIONS))}（accepted_as_is=一次认可，edited=经人修改后确认）",
                "rounds": "可选正整数（>= 1），记录该条确认共经过多少轮复述/确认对话",
            },
            "ref": "可选对话引用标识或仓库内相对文件路径",
            "rationale": "当 source.kind='delegated' 时必填，说明 AI 作出委托决策的理由",
        }
        if zh_mode
        else {
            "kind": sorted({"human_utterance", "conversation_summary", "evidence", "derivation", "delegated"}),
            "quote": "Optional verbatim quote (required for human_utterance authored by ai or on gated events, promote, and delegated)",
            "confirmation": {
                "quote": "Human reply confirming the AI read-back paraphrase (required when actor.type='ai' and source.kind='human_utterance'; optional if same_as_quote=true)",
                "readback": "Exact paraphrase text shown to the human (may be omitted when same_as_quote=true)",
                "same_as_quote": "Boolean (default false); true iff source.quote directly answers an AI option list or read-back",
                "first_reaction": f"Human's first reaction to the initial read-back: {' | '.join(sorted(CONFIRMATION_FIRST_REACTIONS))}",
                "rounds": "Optional integer >= 1 counting read-back/confirmation rounds",
            },
            "ref": "Optional dialogue ref or repo-relative file path",
            "rationale": "Required for source.kind='delegated'; explanation of AI recommendation",
        }
    )
    return {
        "schema": OPS_SCHEMA_VERSION,
        "envelope_fields": {
            "schema": f"Must be {OPS_SCHEMA_VERSION!r}",
            "ops": "Non-empty array of operation objects (each with 'op' and optional 'source')",
        },
        "source_schema": source_schema,
        "enums": {
            "node.kind": sorted(NODE_KINDS),
            "question.status": sorted(QUESTION_STATUSES),
            "decision.selection": sorted(DECISION_SELECTIONS),
            "option.state": sorted(OPTION_STATES),
            "confirmation.first_reaction": sorted(CONFIRMATION_FIRST_REACTIONS),
            "evidence.kind": sorted(EVIDENCE_KINDS),
            "evidence.result": sorted(EVIDENCE_RESULTS),
            "testimony.basis": sorted(TESTIMONY_BASES),
            "testimony.certainty": sorted(TESTIMONY_CERTAINTIES),
            "defeater.resolution": sorted(DEFEATER_RESOLUTIONS),
            "search.kind": sorted(SEARCH_KINDS),
            "search.outcome": sorted(SEARCH_OUTCOMES),
            "edge.type (link/resolve_edge)": sorted(LINK_EDGE_TYPES),
            "edge.state": sorted(EDGE_STATES),
        },
        "operations": ops_out,
    }


_SINGLE_OP_EXAMPLES: dict[str, dict[str, Any]] = {
    "add_node": {
        "op": "add_node",
        "kind": "conjecture",
        "statement": "Cache hits remain above 90% under burst traffic",
        "falsifier": "Benchmark hit rate drops below 90% in tests",
        "source": {
            "kind": "human_utterance",
            "quote": "Let's test whether cache hits stay above 90%",
            "confirmation": {
                "quote": "Confirmed, record as conjecture",
                "readback": "Goal to test whether cache hits exceed 90% under burst traffic (conjecture)",
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
    "assert_fact": {
        "op": "assert_fact",
        "statement": "Service requires Python >= 3.12 at runtime",
        "scope": {"runtime": "python>=3.12"},
        "basis": "observed_firsthand",
        "certainty": "sure",
        "observed_at": "2026-11-28T10:00:00Z",
        "source": {
            "kind": "human_utterance",
            "quote": "I verified on the host that Python 3.12+ is required",
            "confirmation": {
                "quote": "Yes, that read-back is accurate",
                "readback": "Fact (scope: runtime=python>=3.12): Python >= 3.12 is required, observed firsthand.",
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
    "add_question": {
        "op": "add_question",
        "statement": "Which cloud region will host the staging cluster?",
        "why_it_matters": "Blocks finalizing deployment latency SLOs",
        "blocks": ["D1"],
        "source": {"kind": "derivation"},
    },
    "answer_question": {
        "op": "answer_question",
        "id": "Q1",
        "answer_node": "F1",
        "note": "Human confirmed staging runs in ap-northeast-1",
        "source": {
            "kind": "human_utterance",
            "quote": "Use F1 as the confirmed answer for Q1",
            "confirmation": {
                "same_as_quote": True,
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
    "drop_question": {
        "op": "drop_question",
        "id": "Q1",
        "reason": "Staging environment deferred out of current release scope",
        "source": {
            "kind": "human_utterance",
            "quote": "Drop Q1 for this release",
            "confirmation": {
                "same_as_quote": True,
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
    "revise_node": {
        "op": "revise_node",
        "id": "C1",
        "statement": "Cache hits remain above 85% under burst traffic",
        "reason": "Adjusted threshold after baseline measurement",
        "source": {"kind": "derivation", "ref": "bench/results.txt"},
    },
    "promote": {
        "op": "promote",
        "id": "C1",
        "reason": "Verified by reproducible benchmark evidence E1 with no open defeaters",
        "source": {
            "kind": "human_utterance",
            "quote": "Confirm C1 as fact based on E1",
            "confirmation": {
                "same_as_quote": True,
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
    "deprecate_node": {
        "op": "deprecate_node",
        "id": "C1",
        "reason": "Superseded by stateless architecture decision",
        "source": {
            "kind": "human_utterance",
            "quote": "Drop C1, we chose stateless",
            "confirmation": {
                "same_as_quote": True,
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
    "add_evidence": {
        "op": "add_evidence",
        "node": "C1",
        "kind": "experiment",
        "method": "pytest tests/bench_cache.py",
        "result": "supports",
        "observed_at": "2026-11-28T10:00:00Z",
        "reproducible": True,
        "path": "README.md",
        "excerpt": "Quine",
        "source": {"kind": "evidence", "ref": "README.md"},
    },
    "retract_evidence": {
        "op": "retract_evidence",
        "id": "E1",
        "reason": "Measurement used warm-cache artifact",
        "source": {"kind": "derivation"},
    },
    "raise_defeater": {
        "op": "raise_defeater",
        "node": "C1",
        "statement": "Cold-start latency spikes after worker restart",
        "source": {"kind": "derivation"},
    },
    "resolve_defeater": {
        "op": "resolve_defeater",
        "id": "DF1",
        "resolution": "mitigated",
        "note": "Added pre-warm hook on startup",
        "source": {"kind": "derivation"},
    },
    "record_search": {
        "op": "record_search",
        "node": "C1",
        "method": "ripgrep code scan and issue history review",
        "query": "cache eviction starvation",
        "outcome": "none_found",
        "note": "No open starvation bugs found in issue tracker (self-attested search)",
        "source": {"kind": "derivation"},
    },
    "link": {
        "op": "link",
        "src": "D1",
        "dst": "G1",
        "type": "supports",
        "rationale": "Backend choice directly fulfills root objective",
        "source": {"kind": "derivation"},
    },
    "resolve_edge": {
        "op": "resolve_edge",
        "src": "D1",
        "dst": "G1",
        "type": "supports",
        "state": "confirmed",
        "note": "Confirmed with user",
        "source": {
            "kind": "human_utterance",
            "quote": "Yes, link D1 supporting G1",
            "confirmation": {
                "same_as_quote": True,
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
    "link_under": {
        "op": "link_under",
        "child": "D2",
        "decision": "D1",
        "option": "sqlite",
        "rationale": "Sub-decision only needed if SQLite option is chosen",
        "source": {"kind": "derivation"},
    },
    "resolve_under": {
        "op": "resolve_under",
        "child": "D2",
        "decision": "D1",
        "option": "sqlite",
        "state": "confirmed",
        "note": "Delegated structuring of D2 under D1[sqlite]",
        "source": {
            "kind": "delegated",
            "quote": "Organize sub-decisions as you see fit",
            "rationale": "Keeps schema choices scoped under SQLite backend",
        },
    },
    "define_option": {
        "op": "define_option",
        "decision": "D1",
        "key": "sqlite",
        "summary": "Use stdlib sqlite3 local projection",
        "state": "chosen",
        "source": {
            "kind": "human_utterance",
            "quote": "Go with sqlite",
            "confirmation": {
                "same_as_quote": True,
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
    "set_option_state": {
        "op": "set_option_state",
        "decision": "D1",
        "key": "sqlite",
        "state": "rejected",
        "reason": "Concurrent write throughput exceeded single-file budget",
        "source": {
            "kind": "human_utterance",
            "quote": "Reject sqlite and switch",
            "confirmation": {
                "same_as_quote": True,
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
    "reaffirm": {
        "op": "reaffirm",
        "id": "D1",
        "note": "Reviewed delegated decision and confirmed",
        "source": {
            "kind": "human_utterance",
            "quote": "Looks good, keep D1",
            "confirmation": {
                "same_as_quote": True,
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
    },
}


def get_ops_example(op_name: str | None = None, lang: str = "en") -> dict[str, Any]:
    """Return a ready-to-use quine-ops/1 JSON document for one op or a compact starter flow."""
    if op_name is not None:
        if op_name not in OP_SPECS:
            raise UsageError("INVALID_ARGS", "err.invalid_args", detail=f"unknown operation {op_name!r}")
        return {
            "schema": OPS_SCHEMA_VERSION,
            "ops": [copy.deepcopy(_SINGLE_OP_EXAMPLES[op_name])],
        }
    if lang == "zh":
        return {
            "schema": OPS_SCHEMA_VERSION,
            "ops": [
                {
                    "op": "add_node",
                    "kind": "goal",
                    "statement": "构建零外部运行时依赖的示例 CLI 工具",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "（示例）我们需要一个只依赖 Python 标准库的命令行演示工具",
                        "confirmation": {
                            "quote": "（示例确认）确认目标：只用标准库实现示例 CLI 工具",
                            "readback": "目标：构建零外部运行时依赖的示例 CLI 工具",
                            "first_reaction": "accepted_as_is",
                            "rounds": 1,
                        },
                    },
                },
                {
                    "op": "add_node",
                    "kind": "decision",
                    "statement": "选择示例项目的本地存储格式",
                    "selection": "single",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "（示例）这个示例项目的状态应该用什么格式保存？",
                        "confirmation": {
                            "quote": "（示例确认）确认将其记录为本地存储格式的选型决策",
                            "readback": "决策：为示例项目选择本地持久化存储格式",
                            "first_reaction": "accepted_as_is",
                            "rounds": 1,
                        },
                    },
                },
                {
                    "op": "define_option",
                    "decision": "D1",
                    "key": "jsonl",
                    "summary": "追加写 UTF-8 JSONL 事件日志",
                    "state": "chosen",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "（示例选定）采用追加写 UTF-8 JSONL 事件日志作为存储格式",
                        "confirmation": {"same_as_quote": True, "first_reaction": "accepted_as_is", "rounds": 1},
                    },
                },
                {
                    "op": "link",
                    "src": "D1",
                    "dst": "G1",
                    "type": "supports",
                    "rationale": "（示例派生）追加写 JSONL 日志无需第三方包，直接支撑标准库目标",
                    "source": {"kind": "derivation"},
                },
                {
                    "op": "resolve_edge",
                    "src": "D1",
                    "dst": "G1",
                    "type": "supports",
                    "state": "confirmed",
                    "note": "用户确认该存储选型支撑示例工具目标",
                    "source": {
                        "kind": "human_utterance",
                        "quote": "（示例）确认把这条存储选型关联为支撑标准库目标",
                        "confirmation": {
                            "quote": "（示例确认）确认建立存储决策支撑根目标的关联边",
                            "readback": "确认关联：选择追加写 JSONL 的存储决策支撑零外部依赖 CLI 工具目标",
                            "first_reaction": "accepted_as_is",
                            "rounds": 1,
                        },
                    },
                },
            ],
        }
    return {
        "schema": OPS_SCHEMA_VERSION,
        "ops": [
            {
                "op": "add_node",
                "kind": "goal",
                "statement": "Build CLI tool with zero external runtime dependencies",
                "source": {
                    "kind": "human_utterance",
                    "quote": "Build a stdlib-only CLI tool",
                    "confirmation": {
                        "quote": "Yes, stdlib only",
                        "readback": "Goal: CLI tool using only Python standard library",
                        "first_reaction": "accepted_as_is",
                        "rounds": 1,
                    },
                },
            },
            {
                "op": "add_node",
                "kind": "decision",
                "statement": "Choose storage format",
                "selection": "single",
                "source": {
                    "kind": "human_utterance",
                    "quote": "How should we store state?",
                    "confirmation": {
                        "quote": "Confirmed as decision point",
                        "readback": "Decision: choose local persistence storage format",
                        "first_reaction": "accepted_as_is",
                        "rounds": 1,
                    },
                },
            },
            {
                "op": "define_option",
                "decision": "D1",
                "key": "jsonl",
                "summary": "Append-only UTF-8 JSONL event log",
                "state": "chosen",
                "source": {
                    "kind": "human_utterance",
                    "quote": "Use append-only JSONL",
                    "confirmation": {"same_as_quote": True, "first_reaction": "accepted_as_is", "rounds": 1},
                },
            },
            {
                "op": "link",
                "src": "D1",
                "dst": "G1",
                "type": "supports",
                "rationale": "Append-only JSONL supports stdlib goal",
                "source": {"kind": "derivation"},
            },
            {
                "op": "resolve_edge",
                "src": "D1",
                "dst": "G1",
                "type": "supports",
                "state": "confirmed",
                "note": "User confirmed storage choice supports goal",
                "source": {
                    "kind": "human_utterance",
                    "quote": "Confirmed, link the storage choice as supporting the stdlib CLI goal",
                    "confirmation": {
                        "quote": "Confirmed, record the support link from the storage decision to the root goal",
                        "readback": "Confirm edge: storage choice supports the stdlib-only CLI tool goal",
                        "first_reaction": "accepted_as_is",
                        "rounds": 1,
                    },
                },
            },
        ],
    }
