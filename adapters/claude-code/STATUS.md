# Claude Code Adapter Status

- **Verification Date:** 2026-11-28
- **Status Summary:** Verified (`CLAUDE.md` and `.claude/skills/<name>/SKILL.md`).
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked

- https://code.claude.com/docs/en/memory.md (accessed 2026-11-28)
- https://code.claude.com/docs/en/skills.md (accessed 2026-11-28)
- https://code.claude.com/docs/en/hooks.md (accessed 2026-11-28)
- https://code.claude.com/docs/en/permissions.md (accessed 2026-11-28)

## Why Quine Retains `CLAUDE.md` Alongside `AGENTS.md` Support

- Quote (`v2.1.277+` floor): "Reading `AGENTS.md` directly requires Claude Code v2.1.277 or later." (https://code.claude.com/docs/en/memory.md, 2026-11-28).
- Quote (precedence caveat): "By default, Claude reads `AGENTS.md` only when you have no `CLAUDE.md` in your working directory or above it." (https://code.claude.com/docs/en/memory.md, 2026-11-28).
- Therefore `adapters/claude-code/CLAUDE.md` intentionally emits `CLAUDE.md` directly (repos wishing to share `AGENTS.md` instead can import `@AGENTS.md` inside `CLAUDE.md` or set `claude-md-and-agents-md`), guaranteeing Quine instructions load even on pre-`v2.1.277` clients or projects that already contain a `CLAUDE.md` / `CLAUDE.local.md`.

## Verification Matrix

| Mechanism | Status | Verified Quote (`<= 25` words), Source & Target |
| --- | --- | --- |
| Project instructions (`CLAUDE.md` & `AGENTS.md` nuance) | Verified | Quote: "By default, Claude reads `AGENTS.md` only when you have no `CLAUDE.md` in your working directory or above it." (https://code.claude.com/docs/en/memory.md, 2026-11-28). Target: `adapters/claude-code/CLAUDE.md` (`./CLAUDE.md` or `./.claude/CLAUDE.md`). |
| Modular rules directory (`.claude/rules/`) | Verified (optional) | Quote: "Place markdown files in your project's `.claude/rules/` directory." (https://code.claude.com/docs/en/memory.md, 2026-11-28). |
| Project skills & `/quine` command | Verified | Quote: "Configure a skill with YAML [frontmatter](https://code.claude.com/docs/en/glossary.md#frontmatter) between `---` markers at the top of `SKILL.md`" and "Your existing `.claude/commands/` files keep working." (https://code.claude.com/docs/en/skills.md, 2026-11-28). Target: `adapters/claude-code/.claude/skills/quine/SKILL.md`. |
| Tier 3: Settings Hooks (reference only) | Verified (not installed) | Quote: "`.claude/settings.json` | Single project | Yes, can be committed to the repo" (https://code.claude.com/docs/en/hooks.md, 2026-11-28). |
| Tier 3: Permissions (reference only) | Verified (not installed) | Quote: "Rules are evaluated in order: deny, then ask, then allow." (https://code.claude.com/docs/en/permissions.md, 2026-11-28). Documented only; not auto-installed. |

## Unused Optional Capabilities (未使用的可选能力)

- **Memory features (`@path/to/import`, `./CLAUDE.local.md`, `~/.claude/CLAUDE.md`, `.claude/rules/*.md` with `paths` globs, `claude-md-and-agents-md`):** Intentionally unused so Quine ships a single self-contained `CLAUDE.md` snippet compatible with older versions and repos that already hold a `CLAUDE.md`.
- **Extended `SKILL.md` frontmatter (`when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context: fork`, `agent`, `background`, `hooks`, `paths`, `shell`) and legacy `.claude/commands/`:** Intentionally omitted so `SKILL.md` conforms strictly to minimal cross-platform `name` + `description`.
- **Tier 3 `.claude/settings.json` / `.claude/settings.local.json` `permissions` and `hooks`:** Left to repository maintainers rather than generated automatically.
