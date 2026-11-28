# Quine Platform Adapters

This document describes how Quine exposes its collaboration protocol and CLI across AI coding platforms without registering an MCP server (`mcp_config.json` is intentionally omitted anywhere under `adapters/`; CLI + JSON is the sole integration surface).

## Single-Source Generation Workflow

All platform adapters are generated from a single source of truth:

- `adapters/src/agents_snippet.md`: Compact `<= 12`-line bilingual instruction snippet (active only when `quine-data/` exists, enforcing restate-and-confirm first, hedged/uncertain claims -> conjectures, and open unknowns -> questions).
- `adapters/src/skill_body.md`: Shared Quine skill protocol instructions (`quine apply` paraphrase -> preview -> confirm -> commit, `ops-schema` for 20 ops, `quine questions` / `stats`, epistemic red lines; never teaches raw JSONL event envelopes).
- `adapters/build.py`: Standard-library generator writing `adapters/AGENTS.md` and `adapters/<platform>/...` files with LF line endings.

Run after any edit to `adapters/src/` or `adapters/build.py`:

```text
python adapters/build.py
python adapters/build.py --check
```

## Constraint Tiers

Quine enforces its collaboration guarantees across three complementary tiers:

1. **Tier 1 (Prompt constraints):** Project instruction files (`AGENTS.md` / `CLAUDE.md`) and skills (`SKILL.md`). Soft behavioral guidance active only when `quine-data/` exists; reminds agents to read first, paraphrase and confirm before committing, preview with `quine apply`, log uncertain claims as conjectures and unknowns as questions, and keep `delegated` strictly on decisions.
2. **Tier 2 (CLI hard gates):** `quine apply`, `quine append`, and `quine check`. Hard programmatic enforcement of envelope/payload schemas, human-gated provenance, `source.confirmation`, `HEDGED_FACT`, testimony `basis`/`certainty`, ambiguous confirmation rejection, `delegated` boundary (decisions only), canonical SHA-256 `--expect-digest` commit confirmation, sandboxed file hashes, and pre-write secret redaction.
3. **Tier 3 (Platform hooks & permissions — documented reference only):** Optional host-level guardrails documented per platform below and in each platform's `STATUS.md`. Quine **does not** auto-generate or install hook scripts, Cordis TS plugins, or permission files; teams wanting hard OS/host blocking on raw `quine-data/events/` edits can configure platform rules manually.

## Platform Matrix & Verification Status (2026-11-28)

Each platform directory includes a `STATUS.md` recording verified official documentation URLs, `<= 25`-word verbatim quotes, access date (`2026-11-28`), unused optional capabilities, and unverified areas:

- **Antigravity** (`adapters/antigravity/`): **Verified.**
  - Skill: `adapters/antigravity/skills/quine/SKILL.md` (copy to `.agents/skills/quine/SKILL.md`, legacy `.agent/skills/`). YAML frontmatter uses verified `name` (optional, defaults to folder name) and `description` (required, progressive disclosure). Also supports universal `adapters/AGENTS.md`, `GEMINI.md`, and `.agents/rules/*.md` (`trigger` frontmatter).
  - Tier 3 reference (docs only): `.agents/hooks.json` (`SessionStart`, `PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`) and permission precedence (`Deny > Ask > Allow`).
- **Claude Code** (`adapters/claude-code/`): **Verified.**
  - Instructions & Skill: `adapters/claude-code/CLAUDE.md` (`./CLAUDE.md` or `./.claude/CLAUDE.md`) and `adapters/claude-code/.claude/skills/quine/SKILL.md` (legacy `.claude/commands/` still works; `/quine` invokes directly). **Why `CLAUDE.md` is retained despite native `AGENTS.md` support:** official docs confirm direct `AGENTS.md` loading requires `v2.1.277+` and is skipped whenever a `CLAUDE.md` or `CLAUDE.local.md` exists in or above the working directory; repos wanting single-file sharing can import `@AGENTS.md`.
  - Tier 3 reference (docs only): `./.claude/settings.json` (`permissions` rule precedence `deny > ask > allow` and project `hooks`).
- **OpenAI Codex** (`adapters/codex/`): **Verified.** (Legacy `developers.openai.com/codex/*` URLs verified redirecting `308 -> learn.chatgpt.com/docs/*` `200` on `2026-11-28`.)
  - Instructions & Skill: `adapters/codex/AGENTS.md` (`AGENTS.md` / `AGENTS.override.md`, default `32 KiB` doc limit) and `adapters/codex/.agents/skills/quine/SKILL.md` (repository `.agents/skills/<name>/SKILL.md`, invoked via `$quine` or `/skills`).
  - Tier 3 reference (docs only): `.codex/hooks.json`, `.codex/rules/*.rules`, and `config.toml` (`approval_policy`, `sandbox_mode`).
- **DeepSeek Harness (`dsh`)** (`adapters/deepseek-harness/`): **Verified for plain-text `AGENTS.md` + `SKILL.md` (developer-preview caveats).**
  - Portal & architecture (`https://www.deepseek.com/harness/`, `https://github.com/deepseek-ai/deepseek-harness`, `https://deepseek-harness.github.io/deepseek-harness/guide/quickstart`, `https://github.com/topics/dsh-plugin`): labeled preview (`预览版`), open-source `MIT`, built on Cordis plugins (`arXiv:2608.25512`).
  - Generated files: Official packages `@deepseek-ai/dsh-agent-instructions` and `@deepseek-ai/dsh-skill-filesystem` confirm plain-text `AGENTS.md` (`adapters/deepseek-harness/AGENTS.md`) and `<projectRoot>/.dsh/skills/quine/SKILL.md` (`adapters/deepseek-harness/.dsh/skills/quine/SKILL.md`, priority rank `100`; `.agents/skills/` rank `200`). Because native plain-text instructions and skills are confirmed, Quine intentionally omits generating a TypeScript Cordis plugin (`apply(ctx)`), Tier 3 `tools/pre-execute` hooks, or `ctx.approval` plugins; closed desktop packaging internals remain unverified, so keep `adapters/AGENTS.md` as fallback.

## Adding a New Platform

1. Read and verify that platform's official documentation (instruction paths, skill frontmatter schema, hook/permission model) and record verbatim `<= 25`-word quotes, URLs, access date, and unused optional capabilities.
2. Add a status builder `_build_<platform>_status()` and output target entries in `compute_expected_files()` inside `adapters/build.py` reusing `adapters/src/agents_snippet.md` and `_render_skill_md()` (never duplicate protocol prose).
3. Run `python adapters/build.py`, verify `python adapters/build.py --check`, update `docs/{en,zh}/adapters.md`, and run `python tools/check_docs_parity.py` plus the full unit test suite.
