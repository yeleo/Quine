# Antigravity Adapter Status

- **Verification Date:** 2026-11-28
- **Status Summary:** Verified (official project rules and skills specifications).
- **MCP Integration:** None (`mcp_config.json` intentionally omitted; CLI + JSON only).

## Official Documentation Checked

- https://antigravity.google/docs/rules.md (accessed 2026-11-28)
- https://antigravity.google/docs/skills.md (accessed 2026-11-28)
- https://antigravity.google/docs/hooks.md (accessed 2026-11-28)
- https://antigravity.google/docs/permissions.md (accessed 2026-11-28)
- Local IDE reference: `agy-customizations` built-in docs (`rules.md`, `skills.md`, `hooks.md`)

## Verification Matrix

| Mechanism | Status | Verified Details / Generated Path |
| --- | --- | --- |
| Project instructions & rules | Verified | `AGENTS.md`, `GEMINI.md`, `.agents/rules/*.md` (YAML `trigger` frontmatter); universal entry uses `adapters/AGENTS.md`. |
| Project skill format & path | Verified | `adapters/antigravity/skills/quine/SKILL.md` (install to `.agents/skills/quine/SKILL.md`, legacy `.agent/skills/`); YAML frontmatter `name` (optional) and `description` (required). |
| Tier 3: Hooks & Permissions | Verified (docs only, not auto-installed) | `.agents/hooks.json` (`SessionStart`, `PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`) and permission precedence (`Deny > Ask > Allow`). Documented only; enforcement stays at Tier 1 (prompt) + Tier 2 (`quine` CLI). |
