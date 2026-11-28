# DeepSeek Agent Desktop (`deepseek-harness` / `dsh`) Adapter Status

- **Verification Date:** 2026-11-28
- **Status Summary:** Partially Verified against official public `deepseek-ai/deepseek-harness` repository (`master` branch) and documentation site; developer preview caveats noted below.
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked

- https://github.com/deepseek-ai/deepseek-harness (`README.md`, `packages/context/agent-instructions/README.md`, `packages/skill/skill-filesystem/README.md`, `docs/subsystems/skills.md`, `docs/user/guide/desktop-uninstall-cleanup.md`, `docs/tool-execution-pipeline.md`, `packages/interaction/commands/README.md`, `packages/interaction/user-approval/README.md`, `docs/subsystems/permission-presets.md`, accessed 2026-11-28)
- https://deepseek-harness.github.io/deepseek-harness/ (accessed 2026-11-28)

## Identity Clarification

- Author's shorthand `"dsh"` corresponds to **DeepSeek Harness (`dsh`) / DSH Desktop** (the DeepSeek AI agent CLI and developer-preview desktop workspace in `deepseek-ai/deepseek-harness`).

## Verification Matrix

| Mechanism | Status | Verified Details / Caveats |
| --- | --- | --- |
| Project instructions (`AGENTS.md` / `CLAUDE.md`) | Verified | `@deepseek-ai/dsh-agent-instructions` reads project `AGENTS.md` / `CLAUDE.md` -> generated `adapters/deepseek-agent-desktop/AGENTS.md` (compatible with universal `adapters/AGENTS.md`). |
| Project skills (`SKILL.md`) | Verified | `packages/skill/skill-filesystem/README.md` & `docs/subsystems/skills.md` specify `<projectRoot>/.dsh/skills/<name>/SKILL.md` (priority rank 100) and `<projectRoot>/.agents/skills/<name>/SKILL.md` (rank 200) with required kebab-case `name` and `description` frontmatter -> generated `adapters/deepseek-agent-desktop/.dsh/skills/quine/SKILL.md`. |
| Project-local static Hooks / Slash Commands / Permissions JSON | Unverified / Not Applicable statically | `docs/tool-execution-pipeline.md`, `packages/interaction/commands/README.md`, `user-approval/README.md`, and `permission-presets.md` document **Cordis TypeScript plugin APIs** (`tools/pre-execute`, `ctx.approval`), not a verified project-local JSON file schema. No static hook/command JSON files are generated. |
| Closed-source desktop packaging / post-preview drift | Unverified | Official docs mark the Electron desktop release as developer preview; desktop wrapper behavior beyond open-source `deepseek-harness` packages cannot be verified from public docs. Use `adapters/AGENTS.md` as safe fallback if path layouts change. |
