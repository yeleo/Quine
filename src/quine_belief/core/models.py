"""Domain schemas, constants, and in-memory state dataclasses for Quine."""

from __future__ import annotations

from dataclasses import dataclass, field

ACTOR_TYPES = frozenset({"human", "ai", "system"})
SOURCE_KINDS = frozenset({"human_utterance", "conversation_summary", "evidence", "derivation", "delegated"})
NODE_KINDS = frozenset({"conjecture", "fact", "goal", "decision", "question"})
EPISTEMIC_KINDS = frozenset({"conjecture", "fact"})
QUESTION_STATUSES = frozenset({"open", "answered", "dropped"})
ANSWER_NODE_KINDS = frozenset({"fact", "decision", "goal"})
DECISION_SELECTIONS = frozenset({"single", "multi"})
OPTION_STATES = frozenset({"chosen", "reserved", "rejected"})
CONFIDENCE_LEVELS = ("refuted", "verified", "supported", "conjecture")
CONFIDENCE_RANK: dict[str, int] = {
    "refuted": 0,
    "conjecture": 1,
    "supported": 2,
    "verified": 3,
}
EVIDENCE_KINDS = frozenset({"testimony", "experiment", "observation", "document", "derivation"})
VERIFIABLE_EVIDENCE_KINDS = frozenset({"experiment", "observation", "document"})
EVIDENCE_RESULTS = frozenset({"supports", "refutes", "inconclusive"})
TESTIMONY_BASES = frozenset({"observed_firsthand", "remembered", "told_by", "inferred"})
TESTIMONY_CERTAINTIES = frozenset({"sure", "likely"})
REJECTED_TESTIMONY_BASES = frozenset({"assumed"})
REJECTED_TESTIMONY_CERTAINTIES = frozenset({"guess"})
DEFEATER_RESOLUTIONS = frozenset({"refuted", "accepted", "mitigated"})
SEARCH_KINDS = frozenset({"defeater_search"})
SEARCH_OUTCOMES = frozenset({"none_found", "found"})
EDGE_TYPES = frozenset({"depends", "supports", "contradicts", "under"})
EDGE_STATES = frozenset({"proposed", "confirmed", "rejected", "investigating"})

CONFIG_ALLOWED_KEYS = frozenset({"redaction", "telemetry"})
REDACTION_MODES = frozenset({"on", "warn", "off"})
TELEMETRY_MODES = frozenset({"on", "off"})

# Heuristic markers for hedged vs explicit certainty language in fact creation (may miss paraphrases).
HEDGING_NEGATIONS: tuple[str, ...] = (
    "不确定",
    "不肯定",
    "not certain",
    "not sure",
    "uncertain",
    "unsure",
)
HEDGING_MARKERS_ZH: tuple[str, ...] = (
    "应该",
    "大概",
    "可能",
    "也许",
    "或许",
    "好像",
    "似乎",
    "听说",
    "据说",
    "我记得",
    "记得",
    "估计",
    "差不多",
    "八成",
    "说不定",
    "貌似",
    "感觉",
)
HEDGING_MARKERS_EN: tuple[str, ...] = (
    "maybe",
    "probably",
    "perhaps",
    "I think",
    "I guess",
    "I believe",
    "I heard",
    "I remember",
    "seems",
    "apparently",
    "might",
    "should be",
)
CERTAINTY_MARKERS_ZH: tuple[str, ...] = (
    "我确定",
    "确定",
    "亲眼",
    "亲自",
    "肯定",
    "没错",
    "百分之百",
    "我验证过",
)
CERTAINTY_MARKERS_EN: tuple[str, ...] = (
    "I'm sure",
    "I am sure",
    "I saw",
    "I verified",
    "definitely",
    "certain",
)

# Configurable heuristic list of non-committal replies that do NOT count as human_utterance confirmation.
# Heuristic only: may miss variants or paraphrases.
AMBIGUOUS_CONFIRMATION_PHRASES: frozenset[str] = frozenset(
    {
        "随便",
        "都行",
        "无所谓",
        "你看着办",
        "你定",
        "你决定",
        "whatever",
        "up to you",
        "you decide",
        "dealer's choice",
        "不知道",
        "不确定",
    }
)

EVENT_TYPES = frozenset(
    {
        "node.created",
        "node.revised",
        "node.deprecated",
        "node.reaffirmed",
        "option.defined",
        "option.state_set",
        "evidence.added",
        "evidence.retracted",
        "defeater.raised",
        "defeater.resolved",
        "search.recorded",
        "edge.proposed",
        "edge.resolved",
        "question.answered",
        "question.dropped",
    }
)

HUMAN_GATED_ALWAYS = frozenset(
    {
        "edge.resolved",
        "option.defined",
        "option.state_set",
        "node.deprecated",
        "node.reaffirmed",
        "question.answered",
        "question.dropped",
    }
)

ENVELOPE_REQUIRED = frozenset(
    {"id", "ts", "actor", "type", "subject", "payload", "source", "causes", "schema_v"}
)
ENVELOPE_ALLOWED = ENVELOPE_REQUIRED
ACTOR_REQUIRED = frozenset({"type", "id"})
ACTOR_ALLOWED = frozenset({"type", "id", "model"})
SOURCE_REQUIRED = frozenset({"kind"})
SOURCE_ALLOWED = frozenset({"kind", "quote", "ref", "rationale", "redaction_override", "confirmation"})
CONFIRMATION_ALLOWED = frozenset({"quote", "readback", "same_as_quote", "first_reaction", "rounds"})
CONFIRMATION_FIRST_REACTIONS = frozenset({"accepted_as_is", "edited"})
EDGE_REF_FIELDS = frozenset({"src", "dst", "type"})
UNDER_EDGE_REF_FIELDS = frozenset({"src", "dst", "type", "option"})

PAYLOAD_ALLOWED: dict[str, frozenset[str]] = {
    "node.created": frozenset(
        {
            "kind",
            "statement",
            "scope",
            "scope_universal",
            "review_after",
            "falsifier",
            "tags",
            "note",
            "selection",
            "revisit_if",
            "why_it_matters",
        }
    ),
    "node.revised": frozenset(
        {"statement", "scope", "review_after", "falsifier", "kind", "reason", "note", "revisit_if"}
    ),
    "node.deprecated": frozenset({"reason"}),
    "node.reaffirmed": frozenset({"note"}),
    "option.defined": frozenset({"key", "summary", "state", "reason_rejected", "note"}),
    "option.state_set": frozenset({"key", "state", "reason", "reopen_reason"}),
    "evidence.added": frozenset(
        {
            "evidence_id",
            "kind",
            "method",
            "result",
            "scope",
            "observed_at",
            "reproducible",
            "excerpt",
            "path",
            "uri",
            "note",
            "file_sha256",
            "basis",
            "certainty",
            "told_by",
        }
    ),
    "evidence.retracted": frozenset({"evidence_id", "reason"}),
    "defeater.raised": frozenset({"defeater_id", "statement"}),
    "defeater.resolved": frozenset({"defeater_id", "resolution", "note"}),
    "search.recorded": frozenset({"search_kind", "outcome", "note", "method", "query"}),
    "edge.proposed": frozenset({"edge", "rationale", "reopen_reason"}),
    "edge.resolved": frozenset({"edge", "state", "note"}),
    "question.answered": frozenset({"answer_node", "note"}),
    "question.dropped": frozenset({"reason"}),
}


@dataclass(slots=True)
class OptionState:
    node_id: str
    key: str
    summary: str
    state: str  # chosen | reserved | rejected
    reason_rejected: str | None = None
    note: str | None = None
    last_reason: str | None = None
    reopen_reason: str | None = None
    was_rejected: bool = False
    last_event_id: str = ""


@dataclass(slots=True)
class NodeState:
    id: str
    kind: str
    statement: str
    scope: dict[str, object] = field(default_factory=dict)
    scope_universal: bool = False
    review_after: str | None = None
    falsifier: str | None = None
    why_it_matters: str | None = None
    question_status: str | None = None
    answer_node: str | None = None
    question_note: str | None = None
    tags: list[str] = field(default_factory=list)
    note: str | None = None
    selection: str | None = None
    revisit_if: str | None = None
    deprecated: bool = False
    deprecated_reason: str | None = None
    confidence: str | None = None
    validity: str = "in"
    conflict: bool = False
    conflicts_with: list[str] = field(default_factory=list)
    has_accepted_defeater: bool = False
    hearsay_only: bool = False
    blocked_by_open_question: list[str] = field(default_factory=list)
    state_ts: str | None = None
    ack_ts: str = ""
    needs_review: bool = False
    delegated: bool = False
    last_event_id: str = ""
    created_at: str = ""
    updated_at: str = ""
    status_digest: str = ""


@dataclass(slots=True)
class EvidenceState:
    evidence_id: str
    node_id: str
    kind: str
    method: str
    result: str
    scope: dict[str, object]
    observed_at: str
    reproducible: bool
    excerpt: str | None
    path: str | None
    uri: str | None
    note: str | None
    file_sha256: str | None
    basis: str | None = None
    certainty: str | None = None
    told_by: str | None = None
    retracted: bool = False
    retract_reason: str | None = None
    scope_conflict: bool = False
    event_id: str = ""


@dataclass(slots=True)
class DefeaterState:
    defeater_id: str
    node_id: str
    statement: str
    status: str = "open"
    resolution: str | None = None
    resolution_note: str | None = None
    raised_event_id: str = ""
    resolved_event_id: str | None = None


@dataclass(slots=True)
class SearchRecord:
    event_id: str
    node_id: str
    search_kind: str
    outcome: str
    note: str
    method: str | None = None
    query: str | None = None


@dataclass(slots=True)
class EdgeState:
    src: str
    type: str
    dst: str
    state: str
    option: str = ""
    rationale: str | None = None
    reopen_reason: str | None = None
    note: str | None = None
    was_rejected: bool = False
    reopened_without_reason: bool = False
    last_event_id: str = ""

    @property
    def key(self) -> tuple[str, str, str, str]:
        return (self.src, self.type, self.dst, self.option)

    @property
    def canonical_id(self) -> str:
        if self.type == "under":
            return f"{self.src}->under->{self.dst}[{self.option}]"
        return f"{self.src}->{self.type}->{self.dst}"


@dataclass(slots=True)
class ReplayIssue:
    severity: str  # "ERROR" | "WARN"
    code: str
    msg_key: str
    params: dict[str, object] = field(default_factory=dict)
    event_id: str | None = None
    subject: str | None = None
    file: str | None = None
    line_no: int | None = None


@dataclass(slots=True)
class GraphState:
    nodes: dict[str, NodeState] = field(default_factory=dict)
    options: dict[str, dict[str, OptionState]] = field(default_factory=dict)
    edges: dict[tuple[str, str, str, str], EdgeState] = field(default_factory=dict)
    evidence: dict[str, EvidenceState] = field(default_factory=dict)
    node_evidence: dict[str, list[str]] = field(default_factory=dict)
    defeaters: dict[str, DefeaterState] = field(default_factory=dict)
    node_defeaters: dict[str, list[str]] = field(default_factory=dict)
    node_searches: dict[str, list[SearchRecord]] = field(default_factory=dict)
    seen_event_ids: set[str] = field(default_factory=set)
    conversation_summary_events: list[str] = field(default_factory=list)
    quote_source_events: list[tuple[str, str | None, str | None, str | None, str | None, str]] = field(
        default_factory=list
    )
    confirmation_quote_uses: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    ai_human_utterance_events: list[tuple[str, str | None, str | None]] = field(default_factory=list)
    no_confirmation_events: list[str] = field(default_factory=list)
    testimony_no_basis_events: list[str] = field(default_factory=list)
    sensitive_pattern_hits: list[tuple[str, str]] = field(default_factory=list)
    issues: list[ReplayIssue] = field(default_factory=list)
    last_event_id: str | None = None
    last_event_ts: str | None = None
    applied_count: int = 0
    confirmed_depends_adj: dict[str, set[str]] = field(default_factory=dict)
    confirmed_depends_rev: dict[str, set[str]] = field(default_factory=dict)
    confirmed_under_by_src: dict[str, tuple[str, str]] = field(default_factory=dict)
    confirmed_under_by_dst: dict[str, set[str]] = field(default_factory=dict)
    confirmed_under_children: dict[tuple[str, str], set[str]] = field(default_factory=dict)
