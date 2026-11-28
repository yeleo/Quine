# OpenAI Codex Adapter Status

- **Verification Date:** 2026-11-28
- **Status Summary:** Verified (`AGENTS.md` and `.agents/skills/<name>/SKILL.md`).
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked

- https://learn.chatgpt.com/docs/agent-configuration/agents-md.md (redirected from `https://developers.openai.com/codex/guides/agents-md`, accessed 2026-11-28)
- https://learn.chatgpt.com/docs/build-skills.md (accessed 2026-11-28)
- https://learn.chatgpt.com/docs/hooks.md (accessed 2026-11-28)
- https://learn.chatgpt.com/docs/agent-configuration/rules.md (accessed 2026-11-28)
- https://learn.chatgpt.com/docs/agent-approvals-security.md (accessed 2026-11-28)

## Verification Matrix

| Mechanism | Status | Verified Details / Generated Path |
| --- | --- | --- |
| Project instructions | Verified | `adapters/codex/AGENTS.md` (install at repo root or subdir `AGENTS.md` / `AGENTS.override.md`; default combined cap `32 KiB` controlled by `project_doc_max_bytes`). |
| Project skills | Verified | `adapters/codex/.agents/skills/quine/SKILL.md` (`REPO` scope `.agents/skills/<name>/SKILL.md`; required `name` + `description` frontmatter; invoked via `$quine` or `/skills`). |
| `agents/openai.yaml` metadata | Verified (optional, omitted) | Optional skill UI metadata noted in `build-skills.md`; omitted since no custom MCP dependency or icon is required. |
| Tier 3: Hooks, Starlark Rules & Approvals | Verified (docs only, not auto-installed) | `.codex/hooks.json` (`SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PermissionRequest`, `PostToolUse`, `Stop`), `.codex/rules/*.rules` (`prefix_rule`), and `config.toml` (`approval_policy`, `sandbox_mode`). Documented only. |
