# dtree CLI Reference (v2)

## Global Flags

All subcommands accept the following flags (either before or after the subcommand):

- `--root <DIR>`: Target project root directory containing `dtree-data/` (default: `.`).
- `--lang {en,zh}`: Output language (`--lang` > `DTREE_LANG` env var > system locale > `en`).
- `--json`: Emit single-line JSON output containing `"schema_version": "2.0"`, `"ok"`, `"command"`, `"code"`, and localized `"message"`. Keys and `"code"` remain stable English identifiers across locales.

## Exit Codes

- `0`: Success (including `check` with warnings only).
- `1`: Business rule or gate failure (validation rejection on `append`, `check` errors, `card --verify` mismatch, missing node ID, or invalid simulation kind).
- `2`: Invalid CLI arguments, missing environment preconditions (e.g., `dtree-data` not initialized), or unexpected runtime errors (always one clear line, never prints a traceback).

## Commands

- `dtree init`: Idempotently creates `dtree-data/{events,views,.cache}` and `.gitignore` (`.cache/`). Never overwrites existing files.
- `dtree append [--file F]`: Validates JSON/JSONL events from file or `stdin`, auto-fills `id`, `ts`, and `file_sha256`, and atomically appends to `dtree-data/events/YYYY-MM.jsonl`.
- `dtree rebuild [--full]`: Incrementally updates `projection.sqlite` from the replay cursor, or performs a `--full` rebuild (automatically falls back to full rebuild if logs diverged from cursor). Unknown event types or `schema_v` emit `ERROR` and are skipped without crashing.
- `dtree show <ID> [--now ISO]`: Shows complete derived state for node `<ID>`.
- `dtree card <ID>`: Returns conclusion card `{id, kind, statement, scope, confidence, validity, depends, evidence_counts, status_digest}` where `status_digest` is the SHA-256 of `(validity, confidence, last_event, upstream_digests)`.
- `dtree card --verify <ID> <digest>`: Exits `0` if digest matches, `1` otherwise.
- `dtree impact <ID> [--simulate refute|deprecate]`: Strictly read-only impact analysis separating `will_be_out` (via `confirmed depends`) and `possible` (via `proposed`/`investigating` edges), each with evidence counts.
- `dtree check [--now ISO]`: Validates directly against event logs and disk evidence files.
  - **ERROR** (exit `1`): Envelope/payload validation errors, dangling `causes`, `confirmed depends` cycles, active `conflict`, unchanged `file_sha256` with non-unique `excerpt`, missing/sandbox-violating active evidence file, unknown replay types/versions.
  - **WARN** (exit `0` if no errors): `review_due`, evidence `scope` conflict, re-proposed rejected edge missing `reopen_reason`, changed evidence `file_sha256` (`STALE`, reporting whether `excerpt` is still present), `source.kind=conversation_summary` events, and unresolved (`proposed`/`investigating`) edges.
- `dtree render`: Generates `dtree-data/views/tree.md` and `dtree-data/views/cards.md`.
- `dtree doctor`: Reports Python version, SQLite version, FTS5 availability, and `dtree-data` status.
