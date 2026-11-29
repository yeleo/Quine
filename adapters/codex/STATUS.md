# OpenAI Codex Adapter Status

- **Verification Date:** 2026-11-28
- **Status Summary:** Verified (`AGENTS.md` and `.agents/skills/<name>/SKILL.md`).
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked (HTTP `308` Redirects Followed on 2026-11-28)

- https://developers.openai.com/codex/guides/agents-md -> `308` -> https://learn.chatgpt.com/docs/agent-configuration/agents-md (.md `200`, accessed 2026-11-28)
- https://developers.openai.com/codex/skills -> `308` -> https://learn.chatgpt.com/docs/build-skills (.md `200`, accessed 2026-11-28)
- https://developers.openai.com/codex/hooks -> `308` -> https://learn.chatgpt.com/docs/hooks (.md `200`, accessed 2026-11-28)
- https://developers.openai.com/codex/rules -> `308` -> https://learn.chatgpt.com/docs/agent-configuration/rules (.md `200`, accessed 2026-11-28)
- https://developers.openai.com/codex/security -> `308` -> https://learn.chatgpt.com/docs/security & https://learn.chatgpt.com/docs/agent-approvals-security.md (`200`, accessed 2026-11-28)

## Verification Matrix

| Mechanism | Status | Verified Quote (`<= 25` words), Source & Target |
| --- | --- | --- |
| Project instructions (`AGENTS.md`) | Verified | Quote: "Codex reads `AGENTS.md` files before doing any work." (https://learn.chatgpt.com/docs/agent-configuration/agents-md.md, 2026-11-28). Target: `adapters/codex/AGENTS.md`. |
| Project skills (`.agents/skills/quine/SKILL.md`) | Verified | Quote: "A skill is a directory with a `SKILL.md` file plus optional scripts and references." and "The `SKILL.md` file must include `name` and `description`." (https://learn.chatgpt.com/docs/build-skills.md, 2026-11-28). Target: `adapters/codex/.agents/skills/quine/SKILL.md`. |
| Tier 3: Project Hooks (reference only) | Verified (not installed) | Quote: "Trusted project | `.codex/hooks.json`" (https://learn.chatgpt.com/docs/hooks.md, 2026-11-28). |
| Tier 3: Starlark Command Rules (reference only) | Verified (not installed) | Quote: "Create a `.rules` file under a `rules/` folder next to an active config layer" (https://learn.chatgpt.com/docs/agent-configuration/rules.md, 2026-11-28). |
| Tier 3: Approval Policy & Sandbox (`config.toml`) | Verified (not installed) | Quote: `approval_policy = "on-request"` (https://learn.chatgpt.com/docs/agent-approvals-security.md, 2026-11-28). Documented only. |

## Unused Optional Capabilities (未使用的可选能力)

- **`AGENTS.override.md`, global `~/.codex/AGENTS.md`, and `project_doc_max_bytes` (`32 KiB` default cap):** Quine emits only project-level `AGENTS.md` (`12` lines, well under `32 KiB`).
- **Skill subdirectories & metadata (`scripts/`, `references/`, `assets/`, `agents/openai.yaml`, `skills.max_context_tokens`, `@skill-creator` / plugin packaging):** Intentionally omitted because `quine` runs cleanly as an installed Python CLI with no bundled scripts or custom UI dependencies.
- **Tier 3 `.codex/hooks.json`, Starlark `rules/*.rules` (`prefix_rule`), and `config.toml` (`approval_policy`, `sandbox_mode`):** Intentionally not generated automatically.
