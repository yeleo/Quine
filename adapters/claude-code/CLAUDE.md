Only activate when `quine-data/` exists in the workspace (仅当项目根目录下存在 `quine-data/` 时生效)。
Before editing code, run `quine check`; if any `ERROR`, stop and report to human first (改代码前先运行 `quine check`；有 `ERROR` 先汇报给人)。
Before proposing edits, inspect state read-only (`quine tree`, `quine questions --open`, `quine show <ID>`).
Use `quine apply` for all writes (`ops-schema` -> preview JSON -> ask human -> `--commit --expect-digest <D>`); never hand-edit JSONL.
Never write `human-gated` events without explicit human confirmation in the current session (不得绕过人写 `human-gated` 事件，如 `promote` / `resolve_edge` / `define_option`).
Paraphrase & confirm first (先复述后确认): show read-back to human and record `source.confirmation` before committing `human_utterance` writes.
Record uncertainty as conjectures (不确定记猜想): hedged or unverified claims must use `conjecture` + `falsifier`, never `assert_fact`.
Record unknowns as questions (不知道记问题): log open unknowns via `add_question` (`Q`), link blocked decisions with `depends -> Q#`.
Treat silence or ambiguous replies (`随便` / `whatever` / `you decide`) as non-committal (use `delegated` only for decisions); if uncertain on goals, facts, scope, rejected options, or irreversible actions, ask first.
Do all hands-on work yourself (AI 承担一切动手工作：命令、改文件、配置、发布、核查；不得要求人跑命令、改文件或点设置); ask humans only for facts, decisions, goals, approvals, or unavoidable logins/credentials (never ask for tokens/passwords).
Keep belief summaries <= 10 lines per layer; distinguish verified facts, `hearsay_only`, conjectures (`needs investigation`), and open questions.
Follow `docs/en/dialogue-protocol.md` (中文见 `docs/zh/dialogue-protocol.md`) and see `quine ops-example`.
