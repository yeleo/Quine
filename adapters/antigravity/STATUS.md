# Antigravity Adapter Status

- **Verification Date:** 2026-11-28
- **Status Summary:** Verified (official project rules and skills specifications).
- **MCP Integration:** None (`mcp_config.json` intentionally omitted; CLI + JSON only).

## Official Documentation Checked

- https://antigravity.google/docs/rules.md (accessed 2026-11-28)
- https://antigravity.google/docs/skills.md (accessed 2026-11-28)
- https://antigravity.google/docs/hooks.md (accessed 2026-11-28)
- https://antigravity.google/docs/permissions.md (accessed 2026-11-28)

## Verification Matrix

| Mechanism | Status | Verified Quote (`<= 25` words), Source & Target |
| --- | --- | --- |
| Project instructions & directory rules | Verified | Quote: "You can place an `AGENTS.md` or `GEMINI.md` file—or a `.agents/rules/` directory—in **any subdirectory** of your project." (https://antigravity.google/docs/rules.md, 2026-11-28). Target: universal `adapters/AGENTS.md`. |
| Project skill format & path | Verified | Quote: "Antigravity defaults to `.agents/skills`, but still maintains backward compatibility for `.agent/skills`." (https://antigravity.google/docs/skills.md, 2026-11-28). Target: `adapters/antigravity/skills/quine/SKILL.md`. |
| Tier 3: Hooks (reference only) | Verified (not installed) | Quote: "In the Antigravity App, hooks are configured in a `hooks.json` file located in your customization directory:" (https://antigravity.google/docs/hooks.md, 2026-11-28). Covers `.agents/hooks.json` (`SessionStart`, `PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`). |
| Tier 3: Permissions (reference only) | Verified (not installed) | Quote: "Conflicting rules are strictly evaluated in priority order: **Deny > Ask > Allow**." (https://antigravity.google/docs/permissions.md, 2026-11-28). Documented only; enforcement stays at Tier 1 + Tier 2 CLI. |

## Unused Optional Capabilities (未使用的可选能力)

- **`GEMINI.md`, `<dir>/.agents/AGENTS.md`, and `.agents/rules/*.md` (`trigger` frontmatter: `model_decision`, `always_on`, `glob`, `manual`, `globs`, `.agents/rules.json`, `@filename`):** Intentionally unused so Quine stays portable via universal plain `AGENTS.md` across hosts.
- **Skill bundle subtrees (`scripts/`, `examples/`, `resources/`) and `/<skill-name>` slash shortcuts:** Intentionally unused because the installed `quine` CLI handles all validation and templates directly.
- **Tier 3 `.agents/hooks.json` and Deny/Ask/Allow rules:** Intentionally omitted; teams requiring hard host blocking over `quine-data/events/` may configure hooks separately.
