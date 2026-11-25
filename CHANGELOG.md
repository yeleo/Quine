# Changelog

All notable changes to this project will be documented in this file.

## [2.0.0a1] - 2026-11-25

### Added
- Complete from-scratch v2 repository skeleton and stdlib-only core engine.
- Append-only JSONL event log (`dtree-data/events/YYYY-MM.jsonl`) with `schema_v = 2`, atomic `O_APPEND` writes, and `(ts, id)` deterministic replay.
- Evidence path sandboxing, whitespace-normalized unique excerpt matching, and SHA-256 staleness tracking.
- Rebuildable SQLite projection (`dtree-data/.cache/projection.sqlite`) with incremental cursor rebuilds, FTS5 auto-detection with `LIKE` fallback, and cycle-safe recursive CTE reachability.
- CLI with `--root`, `--lang {en,zh}`, and `--json` (`schema_version: "2.0"`): `init`, `append`, `rebuild`, `show`, `card`, `impact`, `check`, `render`, `doctor`.
- Bilingual documentation (`en` / `zh`), SHA-256 parity verification tool, bootstrap seed data, benchmark suite, and `unittest` suite.
