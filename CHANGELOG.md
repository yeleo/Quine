# Changelog

All notable changes to this project will be documented in this file.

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
