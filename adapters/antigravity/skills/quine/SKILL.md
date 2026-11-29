---
name: quine
description: Fact-grounded collaborative belief revision and decision governance via quine apply paraphrase-preview-confirm-commit workflow (CLI + JSON only; no MCP).
---

# Quine Belief & Decision Governance Skill (`quine`)

Use Quine CLI (`quine`, JSON + CLI only; never register MCP or edit `quine-data/events/*.jsonl` manually) whenever a project tracks goals, architectural decisions, facts, conjectures, open questions, or evidence in `quine-data/`.

## Required Workflow: Read -> Paraphrase -> Preview -> Confirm -> Commit

1. **Inspect read-only first:**
   - `quine tree` (forest overview; add `--delegated` for delegated decisions, or `--from <ID> --direction up|down`)
   - `quine tree --view layers` (`goal -> decision -> question -> conjecture -> fact` summary)
   - `quine questions [--open]` (list open unknowns blocking decisions)
   - `quine show <ID>` / `quine card <ID>` / `quine why <ID>` / `quine impact <ID> --simulate ...`
   - `quine check` (surface active conflicts, `NODE_OUT_UNRESOLVED`, `HEARSAY_ONLY`, `OPEN_QUESTION_BLOCKS`, `QUOTE_REUSED`, stale evidence, unverified quotes, or sensitive patterns)
   - `quine next-id <goal|fact|conjecture|decision|question>` (check next unused ID before authoring ops)
2. **Author `quine-ops/1` operations via `quine apply` (never hand-write JSONL events):**
   - Run `quine ops-schema` for all 20 operations (`add_node`, `assert_fact`, `add_question`, `answer_question`, `drop_question`, `revise_node`, `promote`, `deprecate_node`, `add_evidence`, `retract_evidence`, `raise_defeater`, `resolve_defeater`, `record_search`, `link`, `resolve_edge`, `link_under`, `resolve_under`, `define_option`, `set_option_state`, `reaffirm`) and `quine ops-example [op]` for runnable JSON templates.
   - Pass long text / Chinese quotes / newlines via `--file <path>` or `stdin`, never cramming large JSON into CLI string flags.
3. **Preview first & record read-back confirmation (先复述后确认):**
   - Before writing any AI `human_utterance` op, present a crisp paraphrase (`readback`) and choices to the human, and record `source.confirmation` (`quote`, `readback`, optional `same_as_quote`, `first_reaction`, `rounds`). Use `same_as_quote=true` only when the human directly selects from AI-listed options (e.g., `"A"`), never for `resolve_edge` or unrelated operations; every gated op needs content-matched confirmation.
   - Run `quine apply --file ops.json` (no `--commit`): performs full atomic in-memory check and outputs new nodes, human-gated ops, each op's `source`, and `digest`.
   - Show a `<= 10`-line per-layer rolling ledger summary plus the preview summary and `digest` to the human.
4. **Commit only after explicit confirmation:**
   - Run `quine apply --file ops.json --commit --expect-digest <digest>` only after the human explicitly confirms (then optionally `quine rebuild` / `quine render`; `quine stats` summarizes local `apply` telemetry).

## Fact Grounding, Uncertainty & Open Questions

- **Restate & confirm before grounding (`先复述后确认`):** Use `assert_fact` (requires `basis`, `certainty`, `told_by` when `basis="told_by"`, and either non-empty `scope` or `scope_universal=true`) only after read-back confirmation. When `basis="told_by"`, certainty words in `source.quote` do not count as speaker certainty (`TOLD_BY_NEEDS_OWN_CERTAINTY`) — the human must confirm their own certainty in `confirmation.quote`. Only `told_by` testimony facts carry `hearsay_only` — prompt the human for docs or tests.
- **Record uncertainty as conjectures (`不确定记猜想`):** Hedged phrasing (`应该` / `可能` / `不确定` / `maybe` / `should be` / `not sure` in either `source.quote` or `confirmation.quote`) without explicit speaker certainty, or `basis="assumed"` / `certainty="guess"`, is rejected as a fact (`HEDGED_FACT`). Record such items via `add_node(kind="conjecture", falsifier=...)` instead. Never promote `conjecture` to `fact` without `verified` reproducible evidence and verbatim confirmation (`promote`).
- **Record unknowns as open questions (`不知道记问题`):** When key facts or answers are genuinely unknown, record them with `add_question` (`kind="question"`, prefix `Q`) and link affected decisions via `link` + `resolve_edge` (`depends -> Q#`). Open questions warn via `OPEN_QUESTION_BLOCKS` without turning dependent decisions `out`; close them later via `answer_question` (pointing to a `fact`/`decision`/`goal`) or `drop_question`.

## Epistemic Red Lines & Delegation Rules

- **Budget exhaustion:** When search budget runs out, leave as `conjecture`, log `record_search` (self-attested non-empty `method` & `query`), and report honestly.
- **Ambiguous replies vs. `delegated`:** Replies like `"whatever"`, `"you decide"`, `"随便"`, `"都行"` never count as `human_utterance` confirmation. Only when the human delegates a **decision** may you use `source.kind="delegated"` (`quote` + `rationale`), and **never** on facts, questions, `answer_question`/`drop_question`, evidence, conjecture promotions, defeaters, or `record_search`.
- **Ask again before acting when uncertain:** Ask explicitly before modifying goals/facts, unclear delegation boundaries, rejected-option conflicts, or hard-to-reverse external actions (publish, push, delete, send).
- **Redaction & telemetry config:** `quine-data/config.json` defaults to `{"redaction": "on", "telemetry": "on"}`; never leak matched secret text or bypass checks silently.
- **Full specification:** See `docs/en/dialogue-protocol.md` (`docs/zh/dialogue-protocol.md`), `docs/en/dialogue-examples.md` (`docs/zh/dialogue-examples.md`), and `docs/en/cli.md` (`docs/zh/cli.md`).
