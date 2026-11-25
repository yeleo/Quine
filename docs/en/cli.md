# Quine CLI Reference

## Global Flags

All subcommands accept the following flags (either before or after the subcommand):

- `--root <DIR>`: Target project root directory containing `quine-data/` (default: `.`).
- `--lang {en,zh}`: Output language (`--lang` > `QUINE_LANG` env var > system locale > `en`).
- `--json`: Emit single-line JSON output containing `"schema_version": "2.0"`, `"ok"`, `"command"`, `"code"`, and localized `"message"`. Keys and `"code"` remain stable English identifiers across locales.

## Exit Codes

- `0`: Success (including `check` with warnings only).
- `1`: Business rule or gate failure (validation rejection on `append`, `check` errors, `card --verify` mismatch, missing node ID, or invalid simulation kind).
- `2`: Invalid CLI arguments, missing environment preconditions (e.g., `quine-data` not initialized), or unexpected runtime errors (always one clear line, never prints a traceback).

## Commands

- `quine init`: Idempotently creates `quine-data/{events,views,.cache}` and `.gitignore` (`.cache/`). Never overwrites existing files.
- `quine append [--file F]`: Validates JSON/JSONL events from file or `stdin`, auto-fills `id`, `ts`, and `file_sha256`, and atomically appends to `quine-data/events/YYYY-MM.jsonl`.
- `quine rebuild [--full]`: Incrementally updates `projection.sqlite` from the replay cursor, or performs a `--full` rebuild (automatically falls back to full rebuild if logs diverged from cursor). Unknown event types or `schema_v` emit `ERROR` and are skipped without crashing.
- `quine show <ID> [--now ISO]`: Shows complete derived state for node `<ID>`.
- `quine card <ID>`: Returns conclusion card `{id, kind, statement, scope, confidence, validity, depends, evidence_counts, status_digest}` where `status_digest` is the SHA-256 of `(validity, confidence, last_event, upstream_digests)`.
- `quine card --verify <ID> <digest>`: Exits `0` if digest matches, `1` otherwise.
- `quine impact <ID> [--simulate refute|deprecate]`: Strictly read-only impact analysis separating `will_be_out` (via `confirmed depends`) and `possible` (via `proposed`/`investigating` edges), each with evidence counts.
- `quine check [--now ISO] [--verbose]`: Validates directly against event logs and disk evidence files. Human output aggregates findings by `code` (one line per code with up to 3 examples); `--verbose` prints every finding individually. JSON output preserves complete `errors`, `warnings`, and `findings` lists alongside `counts` summaries.
  - **ERROR** (exit `1`): Envelope/payload validation errors, dangling `causes`, `confirmed depends` cycles, active `conflict`, `NODE_OUT_UNRESOLVED` (non-deprecated, non-refuted node whose `validity=out` originates from an invalidated upstream premise, showing the invalidation chain), unchanged `file_sha256` with non-unique `excerpt`, missing/sandbox-violating active evidence file, unknown replay types/versions.
  - **WARN** (exit `0` if no errors): `review_due`, evidence `scope` conflict, re-proposed rejected edge missing `reopen_reason`, changed evidence `file_sha256` (`STALE`, reporting whether `excerpt` is still present), `source.kind=conversation_summary` events, and unresolved (`proposed`/`investigating`) edges.
- `quine render`: Generates `quine-data/views/tree.md` and `quine-data/views/cards.md`.
- `quine doctor`: Reports Python version, SQLite version, FTS5 availability, and `quine-data` status.
