# Quine Platform Adapters

This document describes how Quine exposes its collaboration protocol and CLI across AI coding platforms without registering an MCP server (`mcp_config.json` is intentionally omitted anywhere under `adapters/`; CLI + JSON is the sole integration surface).

## Single-Source Generation Workflow

All platform adapters are generated from a single source of truth:

- `adapters/src/agents_snippet.md`: Compact `<= 12`-line bilingual instruction snippet (active only when `quine-data/` exists).
- `adapters/src/skill_body.md`: Shared Quine skill protocol instructions (`quine apply` preview -> confirm -> commit, `ops-schema`, epistemic red lines; never teaches raw JSONL event envelopes).
- `adapters/build.py`: Standard-library generator writing `adapters/AGENTS.md` and `adapters/<platform>/...` files with LF line endings.

Run after any edit to `adapters/src/` or `adapters/build.py`:

```text
python adapters/build.py
python adapters/build.py --check
```

## Constraint Tiers

Quine enforces its collaboration guarantees across three complementary tiers:

1. **Tier 1 (Prompt constraints):** Project instruction files (`AGENTS.md` / `CLAUDE.md`) and skills (`SKILL.md`). Soft behavioral guidance active only when `quine-data/` exists; reminds agents to read first, preview with `quine apply`, ask when uncertain, and separate facts from conjectures and delegated decisions.
2. **Tier 2 (CLI hard gates):** `quine apply`, `quine append`, and `quine check`. Hard programmatic enforcement of envelope/payload schemas, human-gated provenance, ambiguous confirmation rejection, `delegated` boundary (decisions only), canonical SHA-256 `--expect-digest` commit confirmation, sandboxed file hashes, and pre-write secret redaction.
3. **Tier 3 (Platform hooks & permissions — documented reference only):** Optional host-level guardrails documented per platform below and in each platform's `STATUS.md`. Quine **does not** auto-generate or install hook scripts or permission files today; teams wanting hard OS/host blocking on raw `quine-data/events/` edits can add platform rules manually.

## Platform Matrix & Verification Status (2026-11-28)

Each platform directory includes a `STATUS.md` recording verified official documentation URLs, access date (`2026-11-28`), and unverified areas:

- **Antigravity** (`adapters/antigravity/`): **Verified.**
  - Skill: `adapters/antigravity/skills/quine/SKILL.md` (copy to `.agents/skills/quine/SKILL.md`, legacy `.agent/skills/`). YAML frontmatter uses verified `name` (optional, defaults to folder name) and `description` (required, progressive disclosure). Also supports universal `adapters/AGENTS.md`, `GEMINI.md`, and `.agents/rules/*.md` (`trigger` frontmatter).
  - Tier 3 reference (docs only): `.agents/hooks.json` (`SessionStart`, `PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`) and permission precedence (`Deny > Ask > Allow`).
- **Claude Code** (`adapters/claude-code/`): **Verified.**
  - Instructions & Skill: `adapters/claude-code/CLAUDE.md` (`./CLAUDE.md` or `./.claude/CLAUDE.md`; `.claude/rules/*.md` and `AGENTS.md` also supported) and `adapters/claude-code/.claude/skills/quine/SKILL.md` (legacy `.claude/commands/` merged into skills; `/quine` invokes directly).
  - Tier 3 reference (docs only): `./.claude/settings.json` (`permissions` `allow`/`ask`/`deny` and `hooks` `PreToolUse`, `PostToolUse`, `SessionStart`, etc.).
- **OpenAI Codex** (`adapters/codex/`): **Verified.**
  - Instructions & Skill: `adapters/codex/AGENTS.md` (`AGENTS.md` / `AGENTS.override.md`, default `32 KiB` doc limit) and `adapters/codex/.agents/skills/quine/SKILL.md` (`REPO` scope `.agents/skills/<name>/SKILL.md`, invoked via `$quine` or `/skills`).
  - Tier 3 reference (docs only): `.codex/hooks.json` (`SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PermissionRequest`, `PostToolUse`, `Stop`), `.codex/rules/*.rules` (`prefix_rule`), and `config.toml` (`approval_policy`, `sandbox_mode`).
- **DeepSeek Agent Desktop (`deepseek-harness` / `dsh`)** (`adapters/deepseek-agent-desktop/`): **Partially verified.**
  - Verified against public `deepseek-ai/deepseek-harness` (`master`) & docs site: project instructions `AGENTS.md` / `CLAUDE.md` (`adapters/deepseek-agent-desktop/AGENTS.md`), and project skills `<projectRoot>/.dsh/skills/<name>/SKILL.md` (priority rank `100`) or `.agents/skills/<name>/SKILL.md` (rank `200`) with required kebab-case `name` and `description` (`adapters/deepseek-agent-desktop/.dsh/skills/quine/SKILL.md`).
  - Unverified / Not applicable statically: Hooks (`tools/pre-execute`), slash commands, and approval presets (`ctx.approval`) are Cordis TypeScript plugin APIs rather than static project JSON files; closed-source developer-preview desktop packaging cannot be verified from public docs. Keep `adapters/AGENTS.md` as universal fallback.

## Adding a New Platform

1. Read and verify that platform's official documentation (instruction paths, skill frontmatter schema, hook/permission model) and note the URLs and access date.
2. Add a status builder `_build_<platform>_status()` and output target entries in `compute_expected_files()` inside `adapters/build.py` reusing `adapters/src/agents_snippet.md` and `_render_skill_md()` (never duplicate protocol prose).
3. Run `python adapters/build.py`, verify `python adapters/build.py --check`, update `docs/{en,zh}/adapters.md`, and run `python tools/check_docs_parity.py` plus the full unit test suite.
