# Claude Code Adapter Status

- **Verification Date:** 2026-11-28
- **Status Summary:** Verified (`CLAUDE.md` and `.claude/skills/<name>/SKILL.md`).
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked

- https://code.claude.com/docs/en/memory.md (accessed 2026-11-28)
- https://code.claude.com/docs/en/skills.md (accessed 2026-11-28)
- https://code.claude.com/docs/en/hooks.md (accessed 2026-11-28)
- https://code.claude.com/docs/en/settings.md (accessed 2026-11-28)
- https://code.claude.com/docs/en/permissions.md (accessed 2026-11-28)

## Verification Matrix

| Mechanism | Status | Verified Details / Generated Path |
| --- | --- | --- |
| Project instructions | Verified | `adapters/claude-code/CLAUDE.md` (install to `./CLAUDE.md` or `./.claude/CLAUDE.md`; `.claude/rules/*.md` and `AGENTS.md` also supported per docs). |
| Project skills & `/quine` command | Verified | `adapters/claude-code/.claude/skills/quine/SKILL.md` (per `skills.md`, legacy `.claude/commands/` has been merged into `.claude/skills/<name>/SKILL.md` and responds to `/quine`); YAML frontmatter `name` + `description`. |
| Tier 3: Settings Permissions & Hooks | Verified (docs only, not auto-installed) | `./.claude/settings.json` supports `permissions` (`allow`, `ask`, `deny`) and `hooks` (`PreToolUse`, `PostToolUse`, `SessionStart`, etc.). Documented only; not auto-installed by Quine adapters. |
