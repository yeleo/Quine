# Quine CLI Reference

## Global Flags

All subcommands accept the following flags (either before or after the subcommand):

- `--root <DIR>`: Target project root directory containing `quine-data/` (default: `.`).
- `--lang {en,zh}`: Output language (`--lang` > `QUINE_LANG` env var > system locale > `en`). CLI `--help` pages are currently provided in English only.
- `--json`: Emit single-line JSON output containing `"schema_version": "2.0"`, `"ok"`, `"command"`, `"code"`, and localized `"message"`. Keys and `"code"` remain stable English identifiers across locales.
- `--version`: Print `quine <version>` (from `__version__`) and exit `0` without requiring a subcommand.

## Exit Codes

- `0`: Success (including `check` with warnings only).
- `1`: Business rule or gate failure (validation rejection on `append`, `check` errors, `card --verify` mismatch, missing node ID, invalid simulation kind, or `pack --max-chars` budget smaller than the un-trimmable floor `PACK_BUDGET_TOO_SMALL`).
- `2`: Invalid CLI arguments, missing environment preconditions (e.g., `quine-data` not initialized), or unexpected runtime errors (always one clear line, never prints a traceback).

## Commands

- `quine init`: Idempotently creates `quine-data/{events,views,.cache}`, `quine-data/config.json` (default `{"redaction": "on", "telemetry": "on"}`), and `.gitignore` (`.cache/` and `telemetry/`). Never overwrites existing files.
- `quine apply [--file F] [--actor-type ai|human] [--actor-id ID] [--model M] [--commit --expect-digest D] [--allow-sensitive "reason"]`: Recommended high-level batch operations command (`schema: "quine-ops/1"`). Reads from `--file` or `stdin`, resolves `actor` from CLI flags > `QUINE_ACTOR_TYPE/ID/MODEL` > default `{"type":"ai","id":"unspecified"}` (emitting a 1-line notice), auto-fills `id`, `ts` (+1ms increments per event in batch), `causes`, and `file_sha256`, and records one privacy-safe invocation summary line to `quine-data/telemetry/apply.jsonl` whenever `telemetry="on"`.
  - Default mode is read-only preview: validates all operations sequentially in memory (later ops may reference nodes created earlier in the same batch; failures abort the whole batch at exit `1` naming the 1-based operation index), displays operation count, new nodes, human-gated operations, per-op resolved `source`, and a canonical SHA-256 `digest` over `(ops + actor)`.
  - Adding `--commit --expect-digest <D>` locks the store, re-validates against current disk state, verifies `<D>` matches the canonical digest (otherwise rejects at exit `1`), and writes all events atomically with `fsync`.
- `quine ops-schema`: Prints `quine-ops/1` format specification and required/optional fields for all 20 operations (`add_node`, `assert_fact`, `add_question`, `answer_question`, `drop_question`, `revise_node`, `promote`, `deprecate_node`, `add_evidence`, `retract_evidence`, `raise_defeater`, `resolve_defeater`, `record_search`, `link`, `resolve_edge`, `link_under`, `resolve_under`, `define_option`, `set_option_state`, `reaffirm`).
- `quine ops-example [op_name]`: Prints a ready-to-use `quine-ops/1` JSON example (the default 5-step starter workflow follows `--lang en|zh`; single-operation examples remain in English).
- `quine next-id <kind>`: Returns the next unused node ID (`<PREFIX><max+1>`) for `goal` (`G`), `fact` (`F`), `conjecture` (`C`), `decision` (`D`), or `question` (`Q`).
- `quine append [--file F] [--allow-sensitive "reason"]`: Validates low-level JSON/JSONL events from file or `stdin`, auto-fills `id`, `ts`, and `file_sha256`, enforces the same human gates, `source.confirmation` gate, ambiguity filter, and redaction rules as `quine apply`, and atomically appends to `quine-data/events/YYYY-MM.jsonl`.
- `quine rebuild [--full]`: Incrementally updates `projection.sqlite` from the replay cursor, or performs a `--full` rebuild (automatically falls back to full rebuild if logs diverged or `PROJECTION_SCHEMA_VERSION` changed from an older cache). Unknown event types or `schema_v` emit `ERROR` and are skipped without crashing.
- `quine show <ID> [--now ISO]`: Shows complete derived state for node `<ID>`, including `scope_universal`, `why_it_matters`, `question_status`, `answer_node`, `hearsay_only`, `blocked_by_open_question`, evidence `basis`/`certainty`/`told_by`, `selection`, `revisit_if`, `options`, `under`, `needs_review`, and `delegated`.
- `quine why <ID> [--now ISO]`: Strictly read-only upward explanation along `confirmed depends` and `confirmed under` edges, showing each layer's `id`, `kind`, `confidence`, `validity`, and badges (including `delegated`, `hearsay_only`, `blocked_by_open_question(...)`, `status=...`), highlighting `out` nodes, and stating the final invalidation conclusion at the end.
- `quine card <ID>`: Returns conclusion card `{id, kind, statement, scope, scope_universal, question_status, answer_node, confidence, validity, needs_review, delegated, hearsay_only, blocked_by_open_question, options, under, depends, evidence_counts, status_digest}` where `status_digest` incorporates `hearsay_only` and `blocked_by_open_question` when active alongside `(validity, confidence, last_event, needs_review, delegated, options, under, upstream_digests)`.
- `quine card --verify <ID> <digest>`: Exits `0` if digest matches, `1` otherwise.
- `quine impact [<ID>] [--simulate refute|deprecate | --simulate-option <DECISION_ID> <KEY>]`: Strictly read-only impact analysis separating `will_be_out`, `restored`, `will_need_review`, and `possible` (via `proposed`/`investigating` edges), each with evidence counts. `--simulate-option` flips an option in memory (`chosen -> rejected`, otherwise `-> chosen`), temporarily allowing two `chosen` options even under `selection=single`.
- `quine tree [--depth N] [--only-issues] [--delegated] [--kind K] [--now ISO]`: Renders the decision forest rooted at nodes without a `confirmed under` edge, listing decision options before their attached child nodes, badges (`needs_review`, `conflict`, `review_due`, `out-unresolved`, `delegated`, `hearsay_only`, `blocked_by_open_question(...)`), first 60 characters of statement, and indented `depends` notes.
  - `quine tree --from <ID> --direction up|down [--depth N] [--now ISO]`: Expands the upstream (`up`, what `<ID>` depends on) or downstream (`down`, what depends on `<ID>`) dependency tree starting from `<ID>`, expanding repeated nodes only once and labeling duplicates `(see above)`. Cannot combine with `--delegated`. Note: `--root <DIR>` always denotes the project directory containing `quine-data/`.
  - `quine tree --view layers [--only-issues] [--delegated] [--kind K] [--now ISO]`: Lists nodes in `goal -> decision -> question -> conjecture -> fact` layers, one node per line with its dependency IDs.
- `quine questions [--open] [--json]`: Lists `question` nodes, their derived status (`open | answered | dropped`), `why_it_matters`, `answer_node`, and currently blocked `decision` IDs (`--open` restricts to open questions).
- `quine stats [--json]`: Summarizes `quine apply` telemetry from `quine-data/telemetry/apply.jsonl`: preview counts, commit counts, rejected total and breakdown by error code, and `readback` `accepted_as_is` / `edited` counts and ratios (over confirmations reporting `first_reaction`).
- `quine check [--now ISO] [--verbose] [--transcript FILE ...]`: Validates directly against event logs and disk evidence files. Human output aggregates findings by `code` (one line per code with up to 3 examples); `--verbose` prints every finding individually. JSON output preserves complete `errors`, `warnings`, and `findings` lists alongside `counts` summaries. Optional repeatable `--transcript FILE` (normalized JSONL with `{role, text|content}`) verifies that `actor.type=ai` `source.kind=human_utterance` `source.quote` and `confirmation.quote` (whitespace-normalized) appear in `role=user` messages (see [`docs/en/trust-model-transcripts.md`](trust-model-transcripts.md)).
  - **ERROR** (exit `1`): Envelope/payload validation errors, dangling `causes`, combined `confirmed depends`/`under` cycles, active `conflict`, `NODE_OUT_UNRESOLVED` (non-deprecated, non-refuted node whose `validity=out` originates from an invalidated upstream premise or non-chosen option, showing the invalidation chain), unchanged `file_sha256` with non-unique `excerpt`, missing/sandbox-violating active evidence file, unknown replay types/versions.
  - **WARN** (exit `0` if no errors): `NEEDS_REVIEW`, `review_due` (non-deprecated nodes), evidence `scope` conflict, re-proposed rejected edge missing `reopen_reason`, changed evidence `file_sha256` (`STALE`, reporting whether `excerpt` is still present), `source.kind=conversation_summary` events, `NO_CONFIRMATION` (legacy AI `human_utterance` events missing `source.confirmation`), `TESTIMONY_NO_BASIS` (legacy testimony lacking `basis`/`certainty`), `HEARSAY_ONLY` (`fact` nodes backed solely by `told_by` testimony), `OPEN_QUESTION_BLOCKS` (`decision` nodes blocked by an `open` question via `confirmed depends`), `QUOTE_REUSED` (heuristic warning when the same whitespace-normalized `confirmation.quote` spans `>= 3` events — merging an `evidence.added` with its causal precursor on the same `subject` and confirmation quote — and `>= 2` distinct subjects, emitting only event count, subject count, and first 3 event IDs without echoing quote text), `QUOTE_NOT_FOUND` (when `source.ref` is a repo-relative path and `source.quote` or distinct `source.confirmation.quote` does not uniquely match), `QUOTE_NOT_IN_TRANSCRIPT` (when `--transcript` is supplied and an AI `human_utterance` quote/confirmation does not match any `role=user` message, emitting only event IDs and counts without echoing content), `SENSITIVE_PATTERN` hits in existing logs (emitting only `event_id` and pattern name, never secret content), and unresolved (`proposed`/`investigating`) edges.
  - **Handling `WARN [HEARSAY_ONLY]`:**
    - *Meaning:* Triggers on a `fact` node that has at least one un-retracted `result="supports"` evidence record when all active `supports` evidence items have `kind="testimony"` and `basis="told_by"`.
    - *Exit code:* `WARN` only — it does **not** affect the `quine check` exit code (`quine check` still exits `0` unless an `ERROR` is also present).
    - *How to clear:* Use `quine apply` with `add_evidence` (`result="supports"`) to attach non-hearsay supporting evidence—typically firsthand verifiable evidence (`kind="document"` with `path` + `excerpt`, `kind="observation"`, or `kind="experiment"`), or `kind="testimony"` with a non-`told_by` `basis` such as `observed_firsthand`.
- `quine render`: Generates `quine-data/views/tree.md` and `quine-data/views/cards.md`.
- `quine doctor`: Reports Python version, SQLite version, FTS5 availability, and `quine-data` status.
- `quine pack [--now ISO] [--format md|json] [--max-chars N]`: Strictly read-only, deterministic session context pack built directly from event logs without reading wall-clock time or writing `events/`, `.cache/`, `views/`, or `telemetry/`. Reports project directory basename only (never full paths) and computes SHA-256 over sorted event files.
  - `--now ISO`: Overrides baseline time `as_of` (defaults to the last event timestamp, or `null`/`(none)` on an empty store) and passes `as_of` to internal checks; invalid timestamps fail at exit `2`.
  - `--format md|json`: Selects Markdown (default) or single-line JSON (`--format json` is equivalent to global `--json`; combining `--json` with `--format md` exits `2`).
  - `--max-chars N`: Positive integer character budget (`<= 0` exits `2`) applied to serialized output (`md` or compact `json`, preserving JSON validity and adding `truncated_count`/`section_counts`). Never truncates `0. New-Session Notice` or `1. Header Summary` (including the baseline-time caveat and historical provenance warning count inspected via `quine check --verbose`); trims tail-backwards in priority order `referenced_nodes -> conclusions -> refuted -> todos (UNRESOLVED_EDGE, then non-blocking WARN/derived, then ERROR) -> decisions (normal, then conflict/needs_review/blocked) -> open_questions -> goals`. Budgets below the un-trimmable floor fail at exit `1` with `PACK_BUDGET_TOO_SMALL` and report the exact minimum usable budget.

### Example: `quine --root dogfood --lang en pack --max-chars 2500`

```markdown
# Quine Context Pack: dogfood

## 0. New-Session Notice

- Human-gated events (resolving depends/under edges, defining/setting options, deprecating/reaffirming nodes, revising decision statement/scope, testimony evidence, changing kind, answering/dropping questions) require presenting a readable summary and receiving explicit human confirmation in the current turn before writing.
- All writes must run read-only `quine apply` preview first, present the summary and `digest`, and commit only via `--commit --expect-digest <digest>` after confirmation; never hand-edit event logs.
- Never fabricate, alter, or reuse human `source.quote` or `source.confirmation.quote`; annotate relayed, summarized, derived, and delegated sources truthfully, never presenting a relay as direct speech.
- Record uncertain/hedged statements as `conjecture` (with a `falsifier`) and unknowns as `question` (linked to blocked decisions); AI executes all hands-on work (Rule 24).

**After reading this pack, restate the key points first before continuing work.**

## 1. Header Summary

- Project: `dogfood` | Quine version: `0.5.0`
- as_of (baseline time): `2026-12-03T04:03:27.612Z`
- Event log SHA-256: `5d1ec17987a73f2a556ae905a50ee86fa2c637ec61c488ea038c80bc3009456c`
- Counts: nodes=59, edges=29, events=137
- Check counts: errors=0 (none); warnings=68 (CONVERSATION_SUMMARY_SOURCE=56, QUOTE_REUSED=3, TESTIMONY_NO_BASIS=4, UNRESOLVED_EDGE=5)
- Note: Check results are evaluated as of `as_of` (baseline time), not live wall-clock time.
- Note: 60 additional historical provenance warning(s); run `quine check --verbose` to inspect.

## 2. Goals (4/6)

- **G1**: 减少人的注意力消耗:人只提供事实并做必要决定,其余由 AI 完成。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **G2**: 任何 LLM 加 Quine,能与人从事实出发共同推演方案,并随环境变化持续迭代。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **G3**: 完全开源,方法论优先。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **G4**: 中文将逐步成为核心沟通语言,与英文同等重要。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]

## 3. Active Decisions (0/30)

- none

## 4. Open Questions (0/1)

- none

## 5. Todos (0/11)

- none

## 6. Conclusions (0/13)

- none

## 7. Refuted Hypotheses (0/1)

- none

## 8. Referenced Nodes (0/2)

- none

Truncated: referenced_nodes 2, conclusions 13, refuted 1, todos 11, decisions 30, open_questions 1, goals 2 (60 item(s) total)
```

Excerpt from `quine --root dogfood --lang en pack` showing `## 7. Refuted Hypotheses (1/1)` and `## 8. Referenced Nodes (2/2)` without truncation:

```markdown
## 7. Refuted Hypotheses (1/1)

- **C5** (conjecture): 100 万事件（20 万节点）的全量重放耗时不超过 60 秒且峰值内存不超过 500 MB。 [source: kind=derivation | ref="T2 task book approved by author (2026-11-25)"] | refuted_by: ev-C5-1 [observation | actor=ai:seed-builder] method=`python bench/run.py --scales 1000000 --skip-impact (T1 90370e2 baseline & P1 b0b8308 on Windows-11)` [refuter source: kind=evidence | ref="T2 1M benchmark observation on Windows-11 (2026-11-25)"]

## 8. Referenced Nodes (2/2)

- Referenced node: **C8** 在同等人力与 token 预算下，于一个复杂项目、至少两个模型上，使用 Quine 优于强基线（AGENTS.md 加 ADR 笔记）。 (conjecture, in)
- Referenced node: **Q2** 首次推向 GitHub yeleo/Quine 之前，是否已核查并清理全部历史与工作树中的隐私或本机路径泄露?（本条目由 Hydrogen 于 T5.5 自行写入，未经作者复核） (question, in)
```
