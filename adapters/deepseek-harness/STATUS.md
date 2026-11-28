# DeepSeek Harness (`dsh`) Adapter Status

- **Verification Date:** 2026-11-28
- **Status Summary:** Verified for plain-text `AGENTS.md` and `.dsh/skills/quine/SKILL.md`; preview caveats noted below.
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked

- https://www.deepseek.com/harness/ (`HTTP 200`, accessed 2026-11-28) — preview portal (`预览版`), open-source MIT (`开源 · MIT`), built on Cordis, links GitHub repo, developer docs, `dsh-plugin` topic, and Cordis paper `arXiv:2608.25512`.
- https://github.com/deepseek-ai/deepseek-harness (`master` branch `README.md`, `packages/context/agent-instructions/README.md`, `packages/skill/skill-filesystem/README.md`, `docs/subsystems/skills.md`, `docs/user/develop/basic/index.md`, `docs/tool-execution-pipeline.md`, `packages/interaction/commands/README.md`, `packages/interaction/user-approval/README.md`, `docs/subsystems/permission-presets.md`, accessed 2026-11-28).
- https://deepseek-harness.github.io/deepseek-harness/guide/quickstart (`HTTP 200`, accessed 2026-11-28).
- https://github.com/topics/dsh-plugin (`HTTP 200`, accessed 2026-11-28).

## Adapter Choice: Plain-Text `AGENTS.md` + `SKILL.md` (No Cordis TS Plugin)

- DeepSeek Harness natively discovers plain-text `AGENTS.md` via `@deepseek-ai/dsh-agent-instructions` and plain-text `<projectRoot>/.dsh/skills/quine/SKILL.md` via `@deepseek-ai/dsh-skill-filesystem`.
- Conversely, Cordis plugins require TypeScript/JavaScript packages exporting `apply(ctx)` (`docs/user/develop/basic/index.md`, quote: "In Harness, a plugin is a TypeScript module that exports an `apply` function."). Because native plain-text instructions and skills are confirmed in official docs, Quine generates **only** `AGENTS.md`, `.dsh/skills/quine/SKILL.md`, and `STATUS.md` — no TS/JS Cordis plugin bundle and no Tier 3 hooks/approval plugins.

## Verification Matrix

| Mechanism | Status | Verified Quote (`<= 25` words), Source & Details |
| --- | --- | --- |
| Portal status, MIT license & Cordis core | Verified (preview caveats) | Quotes: "DeepSeek Harness is in _developer preview_ and iterating rapidly." (https://github.com/deepseek-ai/deepseek-harness/blob/master/README.md, 2026-11-28); "DeepSeek Harness 面向全球开放测试并同步开源，以可自由组合的插件，拓展 Agent 能力。" (https://www.deepseek.com/harness/, 2026-11-28). |
| Project instructions (`AGENTS.md` / `CLAUDE.md`) | Verified | Quote: "`AGENTS.md` and `CLAUDE.md` are the base candidates, and `AGENTS.local.md` and `CLAUDE.local.md` are additive" (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/packages/context/agent-instructions/README.md, 2026-11-28). Target: `adapters/deepseek-harness/AGENTS.md`. |
| Project skills (`.dsh/skills/quine/SKILL.md`) | Verified | Quotes: "A skill is either a directory bundle `<name>/SKILL.md` or a flat file `<name>.md` at the top level of a scanned root;" (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/packages/skill/skill-filesystem/README.md, 2026-11-28) and "Kebab-case identifier used to address the skill." (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/docs/subsystems/skills.md, 2026-11-28). Target: `adapters/deepseek-harness/.dsh/skills/quine/SKILL.md` (rank `100` under `<projectRoot>/.dsh/skills`). |
| Tier 3: Hooks & User Approval (`tools/pre-execute`, `ctx.approval`) | Verified as TS plugin API (not generated) | Quotes: "`tools/pre-execute` waterfall" (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/docs/tool-execution-pipeline.md, 2026-11-28); "Use this package to require a one-shot decision before a sensitive tool action proceeds." (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/packages/interaction/user-approval/README.md, 2026-11-28). Requires Cordis TS plugins rather than static project JSON; omitted per Tier 3 boundary. |
| Closed desktop wrapper / post-preview layout drift | Unverified | Closed Electron desktop wrapper internals outside open `deepseek-harness` packages cannot be verified from public docs, and upstream README warns of breaking changes during developer preview. Use `adapters/AGENTS.md` as fallback. |

## Unused Optional Capabilities (未使用的可选能力)

- **Cordis TypeScript plugin bundles (`apply(ctx: Context)`), `dsh-commands` slash commands, `tools/pre-execute` hooks, and `ctx.approval` / permission presets:** Intentionally unused because DSH natively loads plain-text `AGENTS.md` + `SKILL.md`, avoiding Node/TypeScript runtime dependencies and Tier 3 hooks.
- **Alternative instruction filenames (`CLAUDE.md`, `AGENTS.local.md`, `CLAUDE.local.md`, `~/.dsh/AGENTS.md`):** Intentionally unused; `AGENTS.md` serves as the single canonical entry.
- **Alternative skill forms and frontmatter flags (`.agents/skills/` rank `200`, flat `<name>.md`, `whenToUse`, `disable-model-invocation`, `user-invocable`, `references/`/`scripts/`/`assets/`):** Intentionally unused to preserve a minimal portable `SKILL.md` directory bundle under `.dsh/skills/quine/`.
