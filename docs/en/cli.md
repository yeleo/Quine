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

- `quine init`: Idempotently creates `quine-data/{events,views,.cache}`, `quine-data/config.json` (default `{"redaction": "on"}`), and `.gitignore` (`.cache/`). Never overwrites existing files.
- `quine apply [--file F] [--actor-type ai|human] [--actor-id ID] [--model M] [--commit --expect-digest D] [--allow-sensitive "reason"]`: Recommended high-level batch operations command (`schema: "quine-ops/1"`). Reads from `--file` or `stdin`, resolves `actor` from CLI flags > `QUINE_ACTOR_TYPE/ID/MODEL` > default `{"type":"ai","id":"unspecified"}` (emitting a 1-line notice), and auto-fills `id`, `ts` (+1ms increments per event in batch), `causes`, and `file_sha256`.
  - Default mode is read-only preview: validates all operations sequentially in memory (later ops may reference nodes created earlier in the same batch; failures abort the whole batch at exit `1` naming the 1-based operation index), displays operation count, new nodes, human-gated operations, per-op resolved `source`, and a canonical SHA-256 `digest` over `(ops + actor)`.
  - Adding `--commit --expect-digest <D>` locks the store, re-validates against current disk state, verifies `<D>` matches the canonical digest (otherwise rejects at exit `1`), and writes all events atomically with `fsync`.
- `quine ops-schema`: Prints `quine-ops/1` format specification and required/optional fields for all 16 operations.
- `quine ops-example [op_name]`: Prints a ready-to-use `quine-ops/1` JSON example (either a starter workflow or a specific operation).
- `quine next-id <kind>`: Returns the next unused node ID (`<PREFIX><max+1>`) for `goal` (`G`), `fact` (`F`), `conjecture` (`C`), or `decision` (`D`).
- `quine append [--file F] [--allow-sensitive "reason"]`: Validates low-level JSON/JSONL events from file or `stdin`, auto-fills `id`, `ts`, and `file_sha256`, enforces the same human gates, ambiguity filter, and redaction rules as `quine apply`, and atomically appends to `quine-data/events/YYYY-MM.jsonl`.
- `quine rebuild [--full]`: Incrementally updates `projection.sqlite` from the replay cursor, or performs a `--full` rebuild (automatically falls back to full rebuild if logs diverged from cursor). Unknown event types or `schema_v` emit `ERROR` and are skipped without crashing.
- `quine show <ID> [--now ISO]`: Shows complete derived state for node `<ID>`, including `selection`, `revisit_if`, `options`, `under`, `needs_review`, and `delegated`.
- `quine why <ID> [--now ISO]`: Strictly read-only upward explanation along `confirmed depends` and `confirmed under` edges, showing each layer's `id`, `kind`, `confidence`, `validity`, and badges (including `delegated`), highlighting `out` nodes, and stating the final invalidation conclusion at the end.
- `quine card <ID>`: Returns conclusion card `{id, kind, statement, scope, confidence, validity, needs_review, delegated, options, under, depends, evidence_counts, status_digest}` where `status_digest` is the SHA-256 of `(validity, confidence, last_event, needs_review, delegated, options, under, upstream_digests)`.
- `quine card --verify <ID> <digest>`: Exits `0` if digest matches, `1` otherwise.
- `quine impact [<ID>] [--simulate refute|deprecate | --simulate-option <DECISION_ID> <KEY>]`: Strictly read-only impact analysis separating `will_be_out`, `restored`, `will_need_review`, and `possible` (via `proposed`/`investigating` edges), each with evidence counts. `--simulate-option` flips an option in memory (`chosen -> rejected`, otherwise `-> chosen`), temporarily allowing two `chosen` options even under `selection=single`.
- `quine tree [--depth N] [--only-issues] [--delegated] [--kind K] [--now ISO]`: Renders the decision forest rooted at nodes without a `confirmed under` edge, listing decision options before their attached child nodes, badges (`needs_review`, `conflict`, `review_due`, `out-unresolved`, `delegated`), first 60 characters of statement, and indented `depends` notes.
  - `quine tree --from <ID> --direction up|down [--depth N] [--now ISO]`: Expands the upstream (`up`, what `<ID>` depends on) or downstream (`down`, what depends on `<ID>`) dependency tree starting from `<ID>`, expanding repeated nodes only once and labeling duplicates `(see above)`. Cannot combine with `--delegated`. Note: `--root <DIR>` always denotes the project directory containing `quine-data/`.
  - `quine tree --view layers [--only-issues] [--delegated] [--kind K] [--now ISO]`: Lists nodes in `goal -> decision -> conjecture -> fact` layers, one node per line with its dependency IDs.
- `quine check [--now ISO] [--verbose]`: Validates directly against event logs and disk evidence files. Human output aggregates findings by `code` (one line per code with up to 3 examples); `--verbose` prints every finding individually. JSON output preserves complete `errors`, `warnings`, and `findings` lists alongside `counts` summaries.
  - **ERROR** (exit `1`): Envelope/payload validation errors, dangling `causes`, combined `confirmed depends`/`under` cycles, active `conflict`, `NODE_OUT_UNRESOLVED` (non-deprecated, non-refuted node whose `validity=out` originates from an invalidated upstream premise or non-chosen option, showing the invalidation chain), unchanged `file_sha256` with non-unique `excerpt`, missing/sandbox-violating active evidence file, unknown replay types/versions.
  - **WARN** (exit `0` if no errors): `NEEDS_REVIEW`, `review_due`, evidence `scope` conflict, re-proposed rejected edge missing `reopen_reason`, changed evidence `file_sha256` (`STALE`, reporting whether `excerpt` is still present), `source.kind=conversation_summary` events, `QUOTE_NOT_FOUND` (when `source.ref` is a repo-relative path and `source.quote` does not uniquely match), `SENSITIVE_PATTERN` hits in existing logs (emitting only `event_id` and pattern name, never secret content), and unresolved (`proposed`/`investigating`) edges.
- `quine render`: Generates `quine-data/views/tree.md` and `quine-data/views/cards.md`.
- `quine doctor`: Reports Python version, SQLite version, FTS5 availability, and `quine-data` status.
