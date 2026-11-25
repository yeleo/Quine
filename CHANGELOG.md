# Changelog

All notable changes to this project will be documented in this file.

## [0.2.0] - 2026-11-25

### Changed
- Renamed project from `dtree` to **Quine** (蒯因); PyPI package `quine-belief`, import package `quine_belief`, CLI `quine`, data directory `quine-data/`, and language env var `QUINE_LANG`.
- Seed honesty fix: removed unexecuted `search.recorded` (`none_found`) bootstrap events from `F2`, `F3`, and `F5` (now derived as `supported`), and replaced `model="human+ai"` with `{"type":"ai","id":"seed-builder"}`.
- Aggregated `quine check` human output by code (up to 3 examples per code, full detail via `--verbose`); JSON output keeps full `errors`/`warnings`/`findings` and adds `counts` summary.

### Added
- `NODE_OUT_UNRESOLVED` check error rule with upstream invalidation chains (e.g., `D5 ← F5(refuted)`).

## [2.0.0a1] - 2026-11-25

### Added
- Complete from-scratch v2 repository skeleton and stdlib-only core engine.
- Append-only JSONL event log (`dtree-data/events/YYYY-MM.jsonl`) with `schema_v = 2`, atomic `O_APPEND` writes, and `(ts, id)` deterministic replay.
- Evidence path sandboxing, whitespace-normalized unique excerpt matching, and SHA-256 staleness tracking.
- Rebuildable SQLite projection (`dtree-data/.cache/projection.sqlite`) with incremental cursor rebuilds, FTS5 auto-detection with `LIKE` fallback, and cycle-safe recursive CTE reachability.
- CLI with `--root`, `--lang {en,zh}`, and `--json` (`schema_version: "2.0"`): `init`, `append`, `rebuild`, `show`, `card`, `impact`, `check`, `render`, `doctor`.
- Bilingual documentation (`en` / `zh`), SHA-256 parity verification tool, bootstrap seed data, benchmark suite, and `unittest` suite.
