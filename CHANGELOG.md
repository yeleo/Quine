# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Fixed
- **Installation docs (`docs/{en,zh}/install.md`):** Added virtual environment creation steps (including Debian/Ubuntu/WSL `python3-venv` install guidance) to Section 1 and rewrote Section 3's `-S -I` isolated verification command to inject `'src'` explicitly via `-c` rather than relying on `PYTHONPATH` (which `-I` ignores).
- **Actionable next-step guidance in error messages (`src/quine_belief/i18n/{en,zh}.py`):** Added bilingual next-step instructions without echoing quote text or changing `--json` error codes for `CONFIRMATION_REQUIRED` (naming `readback` + `quote`, or `same_as_quote: true` for option replies, pointing to `quine ops-example`), general `HUMAN_GATE_VIOLATION` (instructing to paraphrase, obtain human quote, and fill `quote` + `source.confirmation`), `DIGEST_MISMATCH` (instructing to re-run preview without `--commit` for the new digest and re-confirm), and `NODE_NOT_FOUND` (pointing to `quine tree`, `quine questions`, and `quine next-id <kind>`).
- **Documented `source.confirmation` structure in `quine ops-schema` (`src/quine_belief/core/apply.py`, `src/quine_belief/cli/output.py`):** Localized `source_schema` descriptions (explicitly documenting `quote`, `readback`, `same_as_quote`, `first_reaction`, and `rounds`) and rendered the `source.confirmation` field breakdown in human-readable `ops-schema` output for both English and Chinese.
- **README 5-minute quickstart (`README.md`, `README.zh-CN.md`):** Added a "Five-minute quickstart" / "五分钟上手" link checklist pointing to `install.md`, `cli.md`, and `dialogue-examples.md`, highlighting `quine ops-example` and `quine ops-schema` as the starting point for writing operations files.
- **Default actor notice formatting (`src/quine_belief/i18n/{en,zh}.py`):** Removed stray escaped double braces (`{{...}}`) from `apply.actor_default_notice` so both Chinese and English notices render `{"type":"ai","id":"unspecified"}` cleanly when no formatting kwargs are passed.
- **Starter `quine ops-example` localization & `--help` note (`src/quine_belief/core/apply.py`, `src/quine_belief/cli/main.py`, `docs/{en,zh}/cli.md`):** Added `lang` support to `get_ops_example` so the default 5-step starter workflow localizes to Chinese under `--lang zh` (using distinct illustrative quotes and replacing `same_as_quote: true` on step 5 `resolve_edge` with explicit `quote` + `readback` in both English and Chinese; all 20 single-op examples remain English), and documented in `docs/{en,zh}/cli.md` that `--help` output is currently provided in English only.
- **`HEARSAY_ONLY` resolution docs (`docs/{en,zh}/cli.md`):** Documented what `WARN [HEARSAY_ONLY]` indicates, confirmed it does not affect `quine check` exit code `0` when no `ERROR` exists, and explained how to clear it using `add_evidence` (`result="supports"`) with verifiable (`document`/`observation`/`experiment`) or non-`told_by` testimony (`observed_firsthand`) evidence.
- **Human gate on `decision` `node.revised` (`statement` / `scope`):** Extended write-time validation (`src/quine_belief/core/validate.py`, `src/quine_belief/core/apply.py`) so revising `statement` or `scope` on an existing `decision` node via `quine apply` or `quine append` is human-gated (requiring explicit human `quote` + `confirmation`, `delegated`, or `conversation_summary`, rejecting `derivation`/`evidence`/empty quotes with field-specific next-step guidance pointing to `quine ops-example`), while leaving metadata-only revisions (`reason`, `revisit_if`, `review_after`, `note`), other node kinds, and historical log replay unchanged. Synced Rule 10/17, `docs/{en,zh}/data-model.md`, `quine pack` New-Session Notice (`docs/{en,zh}/cli.md`), and regression tests (`tests/test_t10.py`).
- **Tightened `source.ref` file-path detection (`src/quine_belief/core/sandbox.py`, `src/quine_belief/core/derive.py`):** Replaced naive `"."`/`"/"`/`"\\"` checks in `is_repo_relative_ref` so non-file prose, version strings, and abbreviations (e.g., `v0.4.2`, `T2.P0`, `e.g`, `N/A`, `and/or`, `TCP/IP`, `Mr.Smith`, `1.`, and multi-word sentences) no longer trigger false `QUOTE_NOT_FOUND` warnings, while keeping detection for existing sandboxed files, whitelisted-extension paths (`missing.md`, `notes/missing.md`), `./`/`../`-prefixed refs, and paths whose leading segment is an existing root directory (`docs/missing`), with strict sandbox rejection of parent escapes and absolute paths.
- **Expanded `QUOTE_REUSED` coverage to `node.created` and non-gated confirmation events (`src/quine_belief/core/derive.py`, `src/quine_belief/i18n/{en,zh}.py`):** Recorded all events carrying `source.confirmation` into `confirmation_quote_uses` while structurally merging an `evidence.added` whose `causes` includes a recorded precursor on the same `subject` and normalized `confirmation.quote` (preventing double-counting of `assert_fact` without altering the `>= 3 events, >= 2 subjects` threshold). Updated `warn.quote_reused` wording neutrally to `"events"` / `"事件"`, exposing existing `dogfood` multi-node shared confirmations (`D25`–`D27` and `G5`/`D21`/`D23`/`F10`, raising `dogfood` `QUOTE_REUSED` from `1` to `3` and total warnings from `66` to `68`) without mutating historical logs; synced `docs/{en,zh}/{cli,data-model}.md` and regression tests (`tests/test_t4_dogfood.py`, `tests/test_t10.py`).

## [0.5.0] - 2026-12-03

### Added
- **`quine pack` (`--now`, `--format md|json`, `--max-chars N`):** Strictly read-only, deterministic session handoff context pack built directly from event logs without reading wall-clock time or writing `events/`, `.cache/`, `views/`, or `telemetry/`. Outputs project directory basename only (never full local paths), computes `events_sha256` over sorted event log files, includes `New-Session Notice`, `Header Summary` (with baseline-time caveat and historical provenance warning count via `quine check --verbose`), `Goals`, `Active Decisions`, `Open Questions`, `Todos` (tiered by severity, showing up to 10 `UNRESOLVED_EDGE` items + `unresolved_edges_summary`), `Conclusions` (`fact` nodes only), `Refuted Hypotheses` (without nested parentheses/source brackets), and `Referenced Nodes` (concise `ID <statement> (kind, validity)` entries from graph state for referenced nodes absent from any listed layer, e.g., `C8` referenced in `Q1.why_it_matters` and `Q2` referenced in `D30->depends->F13`). Under `--max-chars N`, keeps JSON valid and trims tail-backwards in priority order `referenced_nodes -> conclusions -> refuted -> todos (UNRESOLVED_EDGE, then non-blocking WARN/derived, then ERROR) -> decisions (normal, then flagged) -> open_questions -> goals`, never trimming notice/header (`PACK_BUDGET_TOO_SMALL` below minimum usable floor).
- **Generic repository privacy scanner (`tools/scan_privacy.py`) & regression tests (`tests/test_t8_privacy_regression.py`):** Scans git commits, annotated tag objects, historical blobs, and tracked worktree files against generic redaction patterns in `tools/privacy_patterns.generic.json` (plus optional untracked custom pattern files) with zero-echo reporting and tracked worktree privacy regression checks.
- **CLI `--version` flag:** Added top-level `--version` (`src/quine_belief/cli/main.py`) printing `quine <__version__>` and exiting `0` without requiring a subcommand, with unit tests (`tests/test_p0.py`) and updated `docs/{en,zh}/cli.md`.
- **Chinese changelog & parity verification (`CHANGELOG.zh-CN.md`):** Added `CHANGELOG.zh-CN.md` as a full Chinese translation of `CHANGELOG.md` and registered `("CHANGELOG.md", "CHANGELOG.zh-CN.md")` in `tools/check_docs_parity.py`.

### Changed & Operational Notes
- **Documentation local-path cleanup (`docs/{en,zh}/trust-model-transcripts.md`):** Replaced local user profile paths in documentation examples with `%USERPROFILE%` placeholders; historical annotated tag snapshots `v0.4.2` and `v0.4.3` still retain the earlier doc paths because git history was not rewritten (recorded as `dogfood` fact `F13`).
- **Dogfood edge triage & `QUOTE_REUSED` real-world feedback (`dogfood/ops/0005-t8-f13-q2-d30.json`, `dogfood/ops/0006-t9-edge-triage.json`):** Recorded privacy scan fact `F13`, answered `Q2` (`answer_node=F13`), revised `D30` via `quine apply`, and completed the first author-confirmed triage of all 17 previously `proposed` edges (`12 confirmed`, `4 rejected` with `4` newly proposed `link` relinks `C8->supports->G5`, `D26->depends->G2`, `D27->depends->G2`, `D30->depends->F13`, and `1 investigating` `D17->depends->F1`). Reusing a single verbatim author reply across all 17 gated events triggered `WARN [QUOTE_REUSED]` (`17 events / 17 distinct subjects`) as designed; kept verbatim in logs without splitting quotes or relaxing rules.
- **Cold-start trial observation & scope limitation:** In a single informal human-judged cold-start trial, an AI without prior conversation context accurately restated project state solely from `quine pack` output (single observation only, NOT claimed as validated effectiveness); known limitation: `quine pack` recovers project belief/decision state rather than the active current task.
- **Version bump & test de-hardcoding:** Bumped package version to `0.5.0` across `pyproject.toml`, `src/quine_belief/__init__.py`, and `tools/rebuild_dogfood.py`; removed hardcoded version check in `tests/test_p0.py` (comparing against `pyproject.toml`) and hardcoded `as_of`/`unresolved_edges_summary` assertions in `tests/test_t8_pack.py` (deriving from `dogfood` event logs).

## [0.4.3] - 2026-12-02

### Fixed & Changed
- **Windows CI UTF-8 stdio fix & post-`v0.4.2` consolidation:** Tag `v0.4.2` remains untouched on commit `f6534c1`, where GitHub Actions Windows jobs (`windows-latest` on Python `3.12`, `3.13`, and `3.14`, run `46592190476`) failed under non-UTF-8 Windows console locales. Subsequent commits on `main` fixed UTF-8 `stdout`/`stderr` reconfiguration in `tools/check_docs_parity.py` and `tools/rebuild_dogfood.py` (with regression test `test_t7_5_docs_parity_utf8_stdio_under_cp1252`), making `0.4.3` the first all-green release point across both Ubuntu and Windows (Python `3.12`–`3.15`), including the T7 fixes introduced in `0.4.2` (dogfood provenance restoration, removal of node IDs from human quotes in `docs/examples/`, Dialogue Protocol Rule 24, and `quine check --transcript`).
- **CI workflow & verification docs:** Upgraded GitHub Actions workflow steps in `.github/workflows/ci.yml` (`actions/checkout@v7`, `actions/setup-python@v7`), recorded post-push GitHub commit fact `F12` in `dogfood` (`dogfood/ops/0004-post-push-fact.json`), and documented verified fresh-clone and `pip install git+https://github.com/yeleo/Quine` runs in `docs/{en,zh}/install.md`.
- **Version bump:** Bumped package version to `0.4.3` in `pyproject.toml`, `src/quine_belief/__init__.py`, `tests/test_p0.py`, and `tools/rebuild_dogfood.py`.

## [0.4.2] - 2026-12-01

### Added
- **Dialogue Protocol Rule 24 & `AGENTS` boundary cue:** Added Rule 24 in `docs/{en,zh}/dialogue-protocol.md` (AI executes all hands-on work; never ask humans to run commands, edit files, or click UI settings; exhaust AI alternatives before requesting unavoidable human login/2FA/credentials; never ask for tokens/passwords) and synchronized `adapters/src/agents_snippet.md` (`12` lines <= 12-line cap) and all 12 generated files under `adapters/`.
- **Optional transcript verification (`quine check --transcript FILE`) & host storage survey (`docs/{en,zh}/trust-model-transcripts.md`):**
  - Surveyed local transcript storage behavior for Antigravity, Claude Code, OpenAI Codex, and DeepSeek Harness (`dsh`) strictly from official docs, upstream repositories, and read-only host observations (explicitly marking unverified local items).
  - Implemented repeatable `quine check --transcript FILE` for normalized JSONL (`role` in `user|assistant|system`, `text` or `content` string/segment list), checking whitespace-normalized `source.quote` and `confirmation.quote` on `actor.type="ai"` `human_utterance` events against `role="user"` messages and emitting aggregated `WARN [QUOTE_NOT_IN_TRANSCRIPT]` (event IDs and counts only, zero quote/content echoing; unchanged behavior when omitted), with documented `dogfood` scope limitation.
- **Dogfood goals/decisions (`G6`, `D29`) & retained T5.5 auditability (`D30`, `Q2`):** Added `dogfood/ops/0003-t7-nodes.json` recording author-confirmed `G6`, `D29`, and proposed edge `D29->depends->G6`, while retaining T5.5 AI-authored items renumbered as `D30` and `Q2` with `source={"kind":"derivation","ref":"authored by Hydrogen in T5.5; not reviewed by author"}`.
- **Tests (`tests/test_t4_dogfood.py`, `tests/test_t7_rules_and_transcripts.py`):** Added assertions for T7 dogfood provenance targets, zero node IDs in example human quotes (while permitting IDs in real logs), Rule 24/adapter/README checks, and `--transcript` hit/miss/segment-list/no-echo/default-parity checks.

### Changed
- **Dogfood provenance restoration (`dogfood/ops/0001-t4-nodes.json`, `dogfood/ops/0002-t5-nodes.json`, `tools/rebuild_dogfood.py`):** Replaced unauthorized `same_as_quote=true` on `G5`, `D21`, `D23`, `F10`, and `F10` legacy `testimony` (`ev-f10-legacy-t4`) with `AUTHOR_CONFIRMATION_A` and exact read-backs; restored `D25`–`D27` (`human_utterance` + `same_as_quote=true` + itemized 3-question `readback`), `D28` & `Q1` (`derivation`, `ref="T5 task book relayed by author (2026-11-28)"`), and `F11` (`conversation_summary`, `ref="quine-bootstrap-2026-11-28"`, corrected `note` and `review_after="2026-12-05"`, keeping live GitHub experiment evidence); updated `docs/{en,zh}/data-model.md` and Rule 17 to require itemized `readback` when one reply confirms multiple items; and skipped `QUOTE_NOT_FOUND` on `derivation`/`evidence` events lacking a quote (`check.py`).
- **Dialogue examples (`docs/examples/01..09.{en,zh}.json`, `docs/{en,zh}/dialogue-examples.md`):** Replaced system-assigned node IDs inside human `source.quote` and `confirmation.quote` across all 18 example files with natural-language references (keeping IDs in AI `readback`), added annotations explaining this examples-only rule, and regenerated live preview outputs and SHA-256 parity.
- **`README.md` / `README.zh-CN.md` & version:** Updated the first bullet under *What Quine does* / *Quine 做什么* to include open questions (`and what you don't know yet` / `你还不知道什么`), synchronized SHA-256 parity, and bumped package version to `0.4.2`.

## [0.4.1] - 2026-11-29

### Added
- **`WARN [QUOTE_REUSED]` heuristic check (`quine check`):** Flags when the same whitespace-normalized `confirmation.quote` (including resolved `same_as_quote=true`) is reused across `>= 3` human-gated events involving `>= 2` distinct `subject`s, displaying only the event count, subject count, and first 3 event IDs without echoing quote text, with documented heuristic false-positive/false-negative boundaries.
- **Speaker certainty attribution on `basis="told_by"` (`TOLD_BY_NEEDS_OWN_CERTAINTY`):** On `assert_fact` and `add_evidence(kind="testimony")` with `basis="told_by"`, certainty markers inside `source.quote` no longer count as explicit speaker certainty (nor can `same_as_quote=true` promote `source.quote`), requiring speaker certainty in `source.confirmation.quote`, while uncertainty/hedging markers (`HEDGED_FACT`) are checked across both `source.quote` and `source.confirmation.quote`. Documented in `docs/{en,zh}/data-model.md` (including the machine attribution limitation in reported speech) and `docs/{en,zh}/dialogue-protocol.md`.
- **Tests (`tests/test_t6_rules_and_parity.py`, `tests/test_t4_docs_adapters.py`):** Added language-split example replay parity (`en` + `zh`), automated `QUOTE_REUSED == 0` check across all 18 example files, `QUOTE_REUSED` trigger/non-trigger/no-echo/dual-write-path tests, `told_by` vs `observed_firsthand` certainty tests, `AGENTS` template constraint checks, and `README` status/parity checks.

### Changed
- **Language-separated & non-reused dialogue examples:** Split `docs/examples/01..09-*.json` into 9 English (`*.en.json`) and 9 Chinese (`*.zh.json`) operation files; aligned all `.zh.json` quotes, read-backs, and explanatory text with `docs/zh/dialogue-examples.md`; gave every gated operation content-matched confirmations (eliminating quote reuse in Examples 1, 6, 7, 8, 9); restricted `same_as_quote=true` strictly to direct human replies to AI-listed options; updated Example 8 to include speaker certainty in `confirmation.quote`; and regenerated live preview outputs in `docs/{en,zh}/dialogue-examples.md`.
- **`AGENTS` snippet & adapters:** Restored `"Before editing code, run quine check; if any ERROR, stop and report to human first"` (`改代码前先运行 quine check；有 ERROR 先汇报给人`) and explicit `human-gated` confirmation wording (`不得绕过人写 human-gated 事件`) in `adapters/src/agents_snippet.md` (`12` lines <= 12-line cap) and regenerated all 12 files under `adapters/`.
- **`README.md` / `README.zh-CN.md` & version:** Updated the `Status` / `状态` paragraph and `Early — see Status` / `早期,见"状态"` marker with synchronized SHA-256 parity, and bumped package version to `0.4.1`.

## [0.4.0] - 2026-11-28

### Added
- **Fact-grounding gates (`schema_v = 2` backward-compatible additions):**
  - Mandatory `source.confirmation` (`quote`, `readback`, optional `same_as_quote`, `first_reaction`, `rounds`) for AI `human_utterance` writes across both `quine apply` and `quine append`; aggregated `WARN [NO_CONFIRMATION]` for legacy logs and extended `QUOTE_NOT_FOUND` checks to distinct `confirmation.quote`.
  - Testimony epistemics (`basis` ∈ `{observed_firsthand, remembered, told_by, inferred}`, `certainty` ∈ `{sure, likely}`, mandatory `told_by` when `basis="told_by"`), strict rejection of `basis="assumed"` / `certainty="guess"`, aggregated `WARN [TESTIMONY_NO_BASIS]`, derived `hearsay_only` badge across `show`/`card`/`tree`/`why` and `status_digest`, and `WARN [HEARSAY_ONLY]`.
  - Composite operation `assert_fact` expanding to `node.created(kind=fact)` + `evidence.added(testimony)`, plus `scope_universal=true` boolean alternative to key-value `scope`.
  - Centralized hedging guard (`HEDGED_FACT` in `src/quine_belief/core/models.py`) rejecting hedged/uncertain phrasing unless an unmasked certainty marker is present.
- **Open Question node lifecycle (`kind=question`, prefix `Q`):**
  - New ops `add_question`, `answer_question` (`question.answered` -> `fact`/`decision`/`goal`), `drop_question` (`question.dropped`), `quine next-id question`, and `quine questions [--open]`.
  - Derived `question_status` (`open | answered | dropped`), `blocked_by_open_question` surfaced in `show`/`card`/`tree`/`why` and `status_digest`, and `WARN [OPEN_QUESTION_BLOCKS]` on dependent decisions without causing `validity=out`.
- **Privacy-safe local telemetry:** `quine-data/telemetry/apply.jsonl` (excluded via `telemetry/` in `quine-data/.gitignore`, toggled via `config.json` `telemetry: on | off`) logging only timestamps, mode, result, error code, op counts, and `first_reaction` / `rounds`, plus `quine stats [--json]` and `C1` proxy limitation note.
- **Packaging & docs:** `[project.urls]` (`Homepage`, `Issues`) in `pyproject.toml`, bilingual `docs/{en,zh}/install.md`, Dialogue Protocol Rules 17–23, runnable examples `06..09` (plus `source.confirmation` updates to `01..05`), `<= 25`-word verbatim quotes and unused optional capabilities in every platform `STATUS.md`, and formal literature entry `#26` (`Cordis`, `arXiv:2608.25512v1`).
- **Dogfood & history provenance:** Rewrote repository git author/committer/`Signed-off-by` history to verified GitHub noreply email (`7627720+yeleo@users.noreply.github.com`), updated `F10` with official DeepSeek Harness documentation evidence, added `D25`–`D28`, `F11` (live empty-repo API probe on `yeleo/Quine`), `Q1`, and documented CI dogfood parity policy.

### Changed
- Bumped package version to `0.4.0` (`pyproject.toml`, `quine_belief/__init__.py`) and SQLite projection schema version to `PROJECTION_SCHEMA_VERSION = "5"` (`schema_v` remains `2`; older `0.2.0`/`0.3.0` engines cannot read `kind=question` / `question.*`).
- Renamed `adapters/deepseek-agent-desktop/` to `adapters/deepseek-harness/` based on verified `deepseek-ai/deepseek-harness` (`dsh`) docs (`AGENTS.md` + `.dsh/skills/quine/SKILL.md`), adding Rules 17–23 cues (`先复述后确认`, `不确定记猜想`, `不知道记问题`) into `adapters/src/`.
- Audited all 26 entries in `docs/{en,zh}/literature.md` against live arXiv/Crossref/OpenAlex sources, updating `#6` (4 perspectives & Aug 2025 retraction), `#15` (removing unverified `AST` mention), `#24` (`38%–60%` removal + `D.2`), `#25` (exact conclusion alignment), and neutral phrasing throughout.

## [0.3.0] - 2026-11-28

### Added
- High-level batch command `quine apply` (`quine-ops/1`) supporting 16 operations (`add_node`, `revise_node`, `promote`, `deprecate_node`, `add_evidence`, `retract_evidence`, `raise_defeater`, `resolve_defeater`, `record_search`, `link`, `resolve_edge`, `link_under`, `resolve_under`, `define_option`, `set_option_state`, `reaffirm`), preview-by-default canonical SHA-256 `digest` confirmation (`--commit --expect-digest`), atomic sequential in-memory validation with 1-based error reporting, `+1ms` batch timestamp increments under file locking with `fsync`, actor resolution (`CLI > QUINE_ACTOR_* > default unspecified`), and clean Windows UTF-8 `stdin` preservation.
- Auxiliary CLI commands `quine ops-schema`, `quine ops-example [op]`, and `quine next-id <kind>`.
- Backward-compatible `source.kind="delegated"` (`schema_v = 2`) restricted strictly to decision targets (`quote` + `rationale` required), derived `delegated` node state shown across `show`/`card`/`tree`/`why` and `card` `status_digest`, `quine tree --delegated`, and clearing via `human_utterance` `node.reaffirmed`.
- Ambiguous confirmation filter rejecting non-committal phrases (`AMBIGUOUS_CONFIRMATION_PHRASES`) on both `apply` and `append` while allowing explicit concise confirmations (`好`, `确认`, `ok`, `A`).
- `quine-data/config.json` (created by `quine init` with `{"redaction": "on"}`, unknown keys rejected) and conservative pre-write sensitive-pattern scanning (`on | warn | off`, `--allow-sensitive` override -> `source.redaction_override`, `quine check` aggregated `WARN [SENSITIVE_PATTERN]` without echoing matched secrets).
- Dialogue Protocol Rules 14–16, five runnable annotated examples (`docs/examples/01..05-*.json`, `docs/{en,zh}/dialogue-examples.md`), single-source adapter templates (`adapters/src/`, `adapters/build.py`), and multi-platform adapters + verification reports (`antigravity`, `claude-code`, `codex`, `deepseek-agent-desktop`).
- `tools/rebuild_dogfood.py` using `seed/build_seed.py` + `dogfood/ops/0001-t4-nodes.json` via `quine apply --commit`, evaluation methodology plan (`docs/{en,zh}/evaluation-plan.md`), and verified literature survey (`docs/{en,zh}/literature.md`).

### Changed
- Bumped package version to `0.3.0` (`pyproject.toml`, `quine_belief/__init__.py`) and SQLite projection schema cache version (`PROJECTION_SCHEMA_VERSION = "4"`).
- Fixed T3 review findings: replaced `quine tree --root <ID>` with `--from <ID>` (global `--root` strictly means project directory); corrected `D5` options and `D15->under->D5[3.12]` sources to `conversation_summary` (`ref="T2/T3 task book relayed by author, 2026-11-25"`); moved Antigravity `SKILL.md` format notes into `docs/{en,zh}/adapters.md`; kept `D16`–`D19` `proposed` edges untouched.
- Rewrote `adapters/AGENTS.md` (`<= 12` lines bilingual, scoped to `quine-data/`) and regenerated `SKILL.md` files to use `quine apply` instead of teaching raw JSONL event formats.

## [0.2.0-T3] - 2026-11-25

### Added
- `quine why <ID> [--now ISO]` read-only upward justification command with `OUT` invalidation highlighting, duplicate node folding (`see_above`), and cycle-safe termination.
- `quine tree --from <ID> --direction up|down` (originally `--root <ID>` in T3, renamed to `--from` in `0.3.0`) and `quine tree --view layers` (`goal -> decision -> conjecture -> fact`).
- Restored author-confirmed dogfood nodes (`D10`–`D14`, `F6`, `F7`, `C6`, `D13->depends->{F7,C6}`) with real PyPI HTTP probe evidence (`ev-F7-2`, `ev-C6-1`).

### Changed
- Cleaned dogfood provenance by removing unauthorized `conversation_summary` usage from T2-derived nodes (`F8`, `F9`, `C5`, `C7`, `D15`–`D19`) and replacing it with `derivation` / `evidence` sources.
- Rewrote `README.md` and `README.zh-CN.md` from reader pain points while keeping technical details in `docs/`.

## [0.2.0] - 2026-11-25

### Changed
- Renamed project from `dtree` to **Quine** (蒯因); PyPI package `quine-belief`, import package `quine_belief`, CLI `quine`, data directory `quine-data/`, and language env var `QUINE_LANG`.
- Seed honesty fix: removed unexecuted `search.recorded` (`none_found`) bootstrap events from `F2`, `F3`, and `F5` (now derived as `supported`), and replaced `model="human+ai"` with `{"type":"ai","id":"seed-builder"}`.
- Aggregated `quine check` human output by code (up to 3 examples per code, full detail via `--verbose`); JSON output keeps full `errors`/`warnings`/`findings` and adds `counts` summary.
- Documented `schema_v = 2` backward-compatible additive evolution policy (`PROJECTION_SCHEMA_VERSION = "3"` for rebuildable SQLite cache).
- Optimized `_try_incremental_rebuild` (single-pass file prefix verify+tail read, batched `seen_events`/`causes` lookup, reused `scope_json` serialization) and documented 10k/100k bottleneck analysis while preserving exact full/incremental SQLite parity.

### Added
- `NODE_OUT_UNRESOLVED` check error rule with upstream invalidation chains (e.g., `D5 ← F5(refuted)`).
- Decision option model (`selection=single|multi`, `revisit_if`, `option.defined`, `option.state_set`), `under` parent-option edges with subtree invalidation/restoration, combined `depends` + `under` DAG acyclicity, and `quine impact --simulate-option <decision> <key>`.
- `node.reaffirmed` event, selective direct-upstream `needs_review` tracking (`state_ts(u) > ack_ts(n)`, ignoring confidence upgrades), `card` `status_digest` inclusion, and `NEEDS_REVIEW` check warning.
- `quine tree [--depth N] [--only-issues] [--kind K] [--json]` command and `views/tree.md` updates.
- Human-gated event validation on `append` (requiring `human_utterance` with non-empty `quote` or `conversation_summary` when `actor.type == "ai"`), `CONVERSATION_SUMMARY_SOURCE` / `QUOTE_NOT_FOUND` checks, and `Trust model and known limitations` documentation.
- IDE-agnostic bilingual dialogue protocol (`docs/{en,zh}/dialogue-protocol.md`), thin adapters (`adapters/AGENTS.md`, `adapters/antigravity/skills/quine/SKILL.md`), related-work + Cairn collision survey (`docs/{en,zh}/related-work.md`), and CI-checked self-dogfooding belief store (`dogfood/quine-data/`).

## [2.0.0a1] - 2026-11-25

### Added
- Complete from-scratch v2 repository skeleton and stdlib-only core engine.
- Append-only JSONL event log (`dtree-data/events/YYYY-MM.jsonl`) with `schema_v = 2`, atomic `O_APPEND` writes, and `(ts, id)` deterministic replay.
- Evidence path sandboxing, whitespace-normalized unique excerpt matching, and SHA-256 staleness tracking.
- Rebuildable SQLite projection (`dtree-data/.cache/projection.sqlite`) with incremental cursor rebuilds, FTS5 auto-detection with `LIKE` fallback, and cycle-safe recursive CTE reachability.
- CLI with `--root`, `--lang {en,zh}`, and `--json` (`schema_version: "2.0"`): `init`, `append`, `rebuild`, `show`, `card`, `impact`, `check`, `render`, `doctor`.
- Bilingual documentation (`en` / `zh`), SHA-256 parity verification tool, bootstrap seed data, benchmark suite, and `unittest` suite.
