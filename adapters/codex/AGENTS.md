Only activate when `quine-data/` exists in the workspace (仅当项目根目录下存在 `quine-data/` 时生效)。
Before proposing edits, read state read-only (`quine tree`, `quine check`, `quine show <ID>`).
Use `quine apply` for all writes: `ops-schema` -> draft `quine-ops/1` JSON -> preview -> ask human -> `--commit --expect-digest <D>`.
Never hand-craft raw JSONL event envelopes or rewrite `quine-data/events/*.jsonl`.
Treat silence or ambiguous replies (`随便` / `whatever` / `you decide`) as non-committal; use `delegated` only for decisions.
If uncertain on goals, facts, delegation scope, rejected options, or hard-to-reverse actions, ask first.
Keep belief summaries under 10 lines per layer; distinguish verified facts, conjectures (`needs investigation`), and open defeaters.
Follow `docs/en/dialogue-protocol.md` (中文见 `docs/zh/dialogue-protocol.md`) and see `quine ops-example`.
