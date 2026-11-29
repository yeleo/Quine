#!/usr/bin/env python3
"""Deterministic single-source adapter generator for Quine AI coding platforms (stdlib only)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = Path(__file__).resolve().parent / "src"
OUT_BASE = Path(__file__).resolve().parent

VERIFIED_DATE = "2026-11-28"

SKILL_DESCRIPTION = (
    "Fact-grounded collaborative belief revision and decision governance via quine apply "
    "paraphrase-preview-confirm-commit workflow (CLI + JSON only; no MCP)."
)


def _read_template(name: str) -> str:
    return (SRC_DIR / name).read_text(encoding="utf-8").replace("\r\n", "\n")


def _render_skill_md(*, extra_frontmatter: list[str] | None = None) -> str:
    body = _read_template("skill_body.md").lstrip("\n")
    fm_lines = [
        "---",
        "name: quine",
        f"description: {SKILL_DESCRIPTION}",
    ]
    if extra_frontmatter:
        fm_lines.extend(extra_frontmatter)
    fm_lines.append("---")
    fm = "\n".join(fm_lines) + "\n\n"
    return (fm + body).replace("\r\n", "\n")


def _build_antigravity_status() -> str:
    return (
        f"""# Antigravity Adapter Status

- **Verification Date:** {VERIFIED_DATE}
- **Status Summary:** Verified (official project rules and skills specifications).
- **MCP Integration:** None (`mcp_config.json` intentionally omitted; CLI + JSON only).

## Official Documentation Checked

- https://antigravity.google/docs/rules.md (accessed {VERIFIED_DATE})
- https://antigravity.google/docs/skills.md (accessed {VERIFIED_DATE})
- https://antigravity.google/docs/hooks.md (accessed {VERIFIED_DATE})
- https://antigravity.google/docs/permissions.md (accessed {VERIFIED_DATE})

## Verification Matrix

| Mechanism | Status | Verified Quote (`<= 25` words), Source & Target |
| --- | --- | --- |
| Project instructions & directory rules | Verified | Quote: "You can place an `AGENTS.md` or `GEMINI.md` file—or a `.agents/rules/` directory—in **any subdirectory** of your project." (https://antigravity.google/docs/rules.md, {VERIFIED_DATE}). Target: universal `adapters/AGENTS.md`. |
| Project skill format & path | Verified | Quote: "Antigravity defaults to `.agents/skills`, but still maintains backward compatibility for `.agent/skills`." (https://antigravity.google/docs/skills.md, {VERIFIED_DATE}). Target: `adapters/antigravity/skills/quine/SKILL.md`. |
| Tier 3: Hooks (reference only) | Verified (not installed) | Quote: "In the Antigravity App, hooks are configured in a `hooks.json` file located in your customization directory:" (https://antigravity.google/docs/hooks.md, {VERIFIED_DATE}). Covers `.agents/hooks.json` (`SessionStart`, `PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`). |
| Tier 3: Permissions (reference only) | Verified (not installed) | Quote: "Conflicting rules are strictly evaluated in priority order: **Deny > Ask > Allow**." (https://antigravity.google/docs/permissions.md, {VERIFIED_DATE}). Documented only; enforcement stays at Tier 1 + Tier 2 CLI. |

## Unused Optional Capabilities (未使用的可选能力)

- **`GEMINI.md`, `<dir>/.agents/AGENTS.md`, and `.agents/rules/*.md` (`trigger` frontmatter: `model_decision`, `always_on`, `glob`, `manual`, `globs`, `.agents/rules.json`, `@filename`):** Intentionally unused so Quine stays portable via universal plain `AGENTS.md` across hosts.
- **Skill bundle subtrees (`scripts/`, `examples/`, `resources/`) and `/<skill-name>` slash shortcuts:** Intentionally unused because the installed `quine` CLI handles all validation and templates directly.
- **Tier 3 `.agents/hooks.json` and Deny/Ask/Allow rules:** Intentionally omitted; teams requiring hard host blocking over `quine-data/events/` may configure hooks separately.
"""
    ).replace("\r\n", "\n")


def _build_claude_code_status() -> str:
    return (
        f"""# Claude Code Adapter Status

- **Verification Date:** {VERIFIED_DATE}
- **Status Summary:** Verified (`CLAUDE.md` and `.claude/skills/<name>/SKILL.md`).
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked

- https://code.claude.com/docs/en/memory.md (accessed {VERIFIED_DATE})
- https://code.claude.com/docs/en/skills.md (accessed {VERIFIED_DATE})
- https://code.claude.com/docs/en/hooks.md (accessed {VERIFIED_DATE})
- https://code.claude.com/docs/en/permissions.md (accessed {VERIFIED_DATE})

## Why Quine Retains `CLAUDE.md` Alongside `AGENTS.md` Support

- Quote (`v2.1.277+` floor): "Reading `AGENTS.md` directly requires Claude Code v2.1.277 or later." (https://code.claude.com/docs/en/memory.md, {VERIFIED_DATE}).
- Quote (precedence caveat): "By default, Claude reads `AGENTS.md` only when you have no `CLAUDE.md` in your working directory or above it." (https://code.claude.com/docs/en/memory.md, {VERIFIED_DATE}).
- Therefore `adapters/claude-code/CLAUDE.md` intentionally emits `CLAUDE.md` directly (repos wishing to share `AGENTS.md` instead can import `@AGENTS.md` inside `CLAUDE.md` or set `claude-md-and-agents-md`), guaranteeing Quine instructions load even on pre-`v2.1.277` clients or projects that already contain a `CLAUDE.md` / `CLAUDE.local.md`.

## Verification Matrix

| Mechanism | Status | Verified Quote (`<= 25` words), Source & Target |
| --- | --- | --- |
| Project instructions (`CLAUDE.md` & `AGENTS.md` nuance) | Verified | Quote: "By default, Claude reads `AGENTS.md` only when you have no `CLAUDE.md` in your working directory or above it." (https://code.claude.com/docs/en/memory.md, {VERIFIED_DATE}). Target: `adapters/claude-code/CLAUDE.md` (`./CLAUDE.md` or `./.claude/CLAUDE.md`). |
| Modular rules directory (`.claude/rules/`) | Verified (optional) | Quote: "Place markdown files in your project's `.claude/rules/` directory." (https://code.claude.com/docs/en/memory.md, {VERIFIED_DATE}). |
| Project skills & `/quine` command | Verified | Quote: "Configure a skill with YAML [frontmatter](https://code.claude.com/docs/en/glossary.md#frontmatter) between `---` markers at the top of `SKILL.md`" and "Your existing `.claude/commands/` files keep working." (https://code.claude.com/docs/en/skills.md, {VERIFIED_DATE}). Target: `adapters/claude-code/.claude/skills/quine/SKILL.md`. |
| Tier 3: Settings Hooks (reference only) | Verified (not installed) | Quote: "`.claude/settings.json` | Single project | Yes, can be committed to the repo" (https://code.claude.com/docs/en/hooks.md, {VERIFIED_DATE}). |
| Tier 3: Permissions (reference only) | Verified (not installed) | Quote: "Rules are evaluated in order: deny, then ask, then allow." (https://code.claude.com/docs/en/permissions.md, {VERIFIED_DATE}). Documented only; not auto-installed. |

## Unused Optional Capabilities (未使用的可选能力)

- **Memory features (`@path/to/import`, `./CLAUDE.local.md`, `~/.claude/CLAUDE.md`, `.claude/rules/*.md` with `paths` globs, `claude-md-and-agents-md`):** Intentionally unused so Quine ships a single self-contained `CLAUDE.md` snippet compatible with older versions and repos that already hold a `CLAUDE.md`.
- **Extended `SKILL.md` frontmatter (`when_to_use`, `argument-hint`, `arguments`, `disable-model-invocation`, `user-invocable`, `allowed-tools`, `disallowed-tools`, `model`, `effort`, `context: fork`, `agent`, `background`, `hooks`, `paths`, `shell`) and legacy `.claude/commands/`:** Intentionally omitted so `SKILL.md` conforms strictly to minimal cross-platform `name` + `description`.
- **Tier 3 `.claude/settings.json` / `.claude/settings.local.json` `permissions` and `hooks`:** Left to repository maintainers rather than generated automatically.
"""
    ).replace("\r\n", "\n")


def _build_codex_status() -> str:
    return (
        f"""# OpenAI Codex Adapter Status

- **Verification Date:** {VERIFIED_DATE}
- **Status Summary:** Verified (`AGENTS.md` and `.agents/skills/<name>/SKILL.md`).
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked (HTTP `308` Redirects Followed on {VERIFIED_DATE})

- https://developers.openai.com/codex/guides/agents-md -> `308` -> https://learn.chatgpt.com/docs/agent-configuration/agents-md (.md `200`, accessed {VERIFIED_DATE})
- https://developers.openai.com/codex/skills -> `308` -> https://learn.chatgpt.com/docs/build-skills (.md `200`, accessed {VERIFIED_DATE})
- https://developers.openai.com/codex/hooks -> `308` -> https://learn.chatgpt.com/docs/hooks (.md `200`, accessed {VERIFIED_DATE})
- https://developers.openai.com/codex/rules -> `308` -> https://learn.chatgpt.com/docs/agent-configuration/rules (.md `200`, accessed {VERIFIED_DATE})
- https://developers.openai.com/codex/security -> `308` -> https://learn.chatgpt.com/docs/security & https://learn.chatgpt.com/docs/agent-approvals-security.md (`200`, accessed {VERIFIED_DATE})

## Verification Matrix

| Mechanism | Status | Verified Quote (`<= 25` words), Source & Target |
| --- | --- | --- |
| Project instructions (`AGENTS.md`) | Verified | Quote: "Codex reads `AGENTS.md` files before doing any work." (https://learn.chatgpt.com/docs/agent-configuration/agents-md.md, {VERIFIED_DATE}). Target: `adapters/codex/AGENTS.md`. |
| Project skills (`.agents/skills/quine/SKILL.md`) | Verified | Quote: "A skill is a directory with a `SKILL.md` file plus optional scripts and references." and "The `SKILL.md` file must include `name` and `description`." (https://learn.chatgpt.com/docs/build-skills.md, {VERIFIED_DATE}). Target: `adapters/codex/.agents/skills/quine/SKILL.md`. |
| Tier 3: Project Hooks (reference only) | Verified (not installed) | Quote: "Trusted project | `.codex/hooks.json`" (https://learn.chatgpt.com/docs/hooks.md, {VERIFIED_DATE}). |
| Tier 3: Starlark Command Rules (reference only) | Verified (not installed) | Quote: "Create a `.rules` file under a `rules/` folder next to an active config layer" (https://learn.chatgpt.com/docs/agent-configuration/rules.md, {VERIFIED_DATE}). |
| Tier 3: Approval Policy & Sandbox (`config.toml`) | Verified (not installed) | Quote: `approval_policy = "on-request"` (https://learn.chatgpt.com/docs/agent-approvals-security.md, {VERIFIED_DATE}). Documented only. |

## Unused Optional Capabilities (未使用的可选能力)

- **`AGENTS.override.md`, global `~/.codex/AGENTS.md`, and `project_doc_max_bytes` (`32 KiB` default cap):** Quine emits only project-level `AGENTS.md` (`12` lines, well under `32 KiB`).
- **Skill subdirectories & metadata (`scripts/`, `references/`, `assets/`, `agents/openai.yaml`, `skills.max_context_tokens`, `@skill-creator` / plugin packaging):** Intentionally omitted because `quine` runs cleanly as an installed Python CLI with no bundled scripts or custom UI dependencies.
- **Tier 3 `.codex/hooks.json`, Starlark `rules/*.rules` (`prefix_rule`), and `config.toml` (`approval_policy`, `sandbox_mode`):** Intentionally not generated automatically.
"""
    ).replace("\r\n", "\n")


def _build_deepseek_harness_status() -> str:
    return (
        f"""# DeepSeek Harness (`dsh`) Adapter Status

- **Verification Date:** {VERIFIED_DATE}
- **Status Summary:** Verified for plain-text `AGENTS.md` and `.dsh/skills/quine/SKILL.md`; preview caveats noted below.
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked

- https://www.deepseek.com/harness/ (`HTTP 200`, accessed {VERIFIED_DATE}) — preview portal (`预览版`), open-source MIT (`开源 · MIT`), built on Cordis, links GitHub repo, developer docs, `dsh-plugin` topic, and Cordis paper `arXiv:2608.25512`.
- https://github.com/deepseek-ai/deepseek-harness (`master` branch `README.md`, `packages/context/agent-instructions/README.md`, `packages/skill/skill-filesystem/README.md`, `docs/subsystems/skills.md`, `docs/user/develop/basic/index.md`, `docs/tool-execution-pipeline.md`, `packages/interaction/commands/README.md`, `packages/interaction/user-approval/README.md`, `docs/subsystems/permission-presets.md`, accessed {VERIFIED_DATE}).
- https://deepseek-harness.github.io/deepseek-harness/guide/quickstart (`HTTP 200`, accessed {VERIFIED_DATE}).
- https://github.com/topics/dsh-plugin (`HTTP 200`, accessed {VERIFIED_DATE}).

## Adapter Choice: Plain-Text `AGENTS.md` + `SKILL.md` (No Cordis TS Plugin)

- DeepSeek Harness natively discovers plain-text `AGENTS.md` via `@deepseek-ai/dsh-agent-instructions` and plain-text `<projectRoot>/.dsh/skills/quine/SKILL.md` via `@deepseek-ai/dsh-skill-filesystem`.
- Conversely, Cordis plugins require TypeScript/JavaScript packages exporting `apply(ctx)` (`docs/user/develop/basic/index.md`, quote: "In Harness, a plugin is a TypeScript module that exports an `apply` function."). Because native plain-text instructions and skills are confirmed in official docs, Quine generates **only** `AGENTS.md`, `.dsh/skills/quine/SKILL.md`, and `STATUS.md` — no TS/JS Cordis plugin bundle and no Tier 3 hooks/approval plugins.

## Verification Matrix

| Mechanism | Status | Verified Quote (`<= 25` words), Source & Details |
| --- | --- | --- |
| Portal status, MIT license & Cordis core | Verified (preview caveats) | Quotes: "DeepSeek Harness is in _developer preview_ and iterating rapidly." (https://github.com/deepseek-ai/deepseek-harness/blob/master/README.md, {VERIFIED_DATE}); "DeepSeek Harness 面向全球开放测试并同步开源，以可自由组合的插件，拓展 Agent 能力。" (https://www.deepseek.com/harness/, {VERIFIED_DATE}). |
| Project instructions (`AGENTS.md` / `CLAUDE.md`) | Verified | Quote: "`AGENTS.md` and `CLAUDE.md` are the base candidates, and `AGENTS.local.md` and `CLAUDE.local.md` are additive" (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/packages/context/agent-instructions/README.md, {VERIFIED_DATE}). Target: `adapters/deepseek-harness/AGENTS.md`. |
| Project skills (`.dsh/skills/quine/SKILL.md`) | Verified | Quotes: "A skill is either a directory bundle `<name>/SKILL.md` or a flat file `<name>.md` at the top level of a scanned root;" (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/packages/skill/skill-filesystem/README.md, {VERIFIED_DATE}) and "Kebab-case identifier used to address the skill." (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/docs/subsystems/skills.md, {VERIFIED_DATE}). Target: `adapters/deepseek-harness/.dsh/skills/quine/SKILL.md` (rank `100` under `<projectRoot>/.dsh/skills`). |
| Tier 3: Hooks & User Approval (`tools/pre-execute`, `ctx.approval`) | Verified as TS plugin API (not generated) | Quotes: "`tools/pre-execute` waterfall" (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/docs/tool-execution-pipeline.md, {VERIFIED_DATE}); "Use this package to require a one-shot decision before a sensitive tool action proceeds." (https://raw.githubusercontent.com/deepseek-ai/deepseek-harness/master/packages/interaction/user-approval/README.md, {VERIFIED_DATE}). Requires Cordis TS plugins rather than static project JSON; omitted per Tier 3 boundary. |
| Closed desktop wrapper / post-preview layout drift | Unverified | Closed Electron desktop wrapper internals outside open `deepseek-harness` packages cannot be verified from public docs, and upstream README warns of breaking changes during developer preview. Use `adapters/AGENTS.md` as fallback. |

## Unused Optional Capabilities (未使用的可选能力)

- **Cordis TypeScript plugin bundles (`apply(ctx: Context)`), `dsh-commands` slash commands, `tools/pre-execute` hooks, and `ctx.approval` / permission presets:** Intentionally unused because DSH natively loads plain-text `AGENTS.md` + `SKILL.md`, avoiding Node/TypeScript runtime dependencies and Tier 3 hooks.
- **Alternative instruction filenames (`CLAUDE.md`, `AGENTS.local.md`, `CLAUDE.local.md`, `~/.dsh/AGENTS.md`):** Intentionally unused; `AGENTS.md` serves as the single canonical entry.
- **Alternative skill forms and frontmatter flags (`.agents/skills/` rank `200`, flat `<name>.md`, `whenToUse`, `disable-model-invocation`, `user-invocable`, `references/`/`scripts/`/`assets/`):** Intentionally unused to preserve a minimal portable `SKILL.md` directory bundle under `.dsh/skills/quine/`.
"""
    ).replace("\r\n", "\n")


def compute_expected_files() -> dict[Path, bytes]:
    """Return mapping of target Path -> exact UTF-8 LF bytes for all generated adapter files."""
    agents_text = _read_template("agents_snippet.md")
    skill_text = _render_skill_md()

    outputs: dict[Path, str] = {
        OUT_BASE / "AGENTS.md": agents_text,
        OUT_BASE / "antigravity" / "skills" / "quine" / "SKILL.md": skill_text,
        OUT_BASE / "antigravity" / "STATUS.md": _build_antigravity_status(),
        OUT_BASE / "claude-code" / "CLAUDE.md": agents_text,
        OUT_BASE / "claude-code" / ".claude" / "skills" / "quine" / "SKILL.md": skill_text,
        OUT_BASE / "claude-code" / "STATUS.md": _build_claude_code_status(),
        OUT_BASE / "codex" / "AGENTS.md": agents_text,
        OUT_BASE / "codex" / ".agents" / "skills" / "quine" / "SKILL.md": skill_text,
        OUT_BASE / "codex" / "STATUS.md": _build_codex_status(),
        OUT_BASE / "deepseek-harness" / "AGENTS.md": agents_text,
        OUT_BASE / "deepseek-harness" / ".dsh" / "skills" / "quine" / "SKILL.md": skill_text,
        OUT_BASE / "deepseek-harness" / "STATUS.md": _build_deepseek_harness_status(),
    }
    return {p: txt.replace("\r\n", "\n").encode("utf-8") for p, txt in outputs.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build or check Quine multi-platform adapter files.")
    parser.add_argument("--check", action="store_true", help="Verify generated bytes match committed files without modifying disk.")
    args = parser.parse_args(argv)

    expected = compute_expected_files()
    if args.check:
        mismatches: list[str] = []
        for path, wanted_bytes in sorted(expected.items()):
            rel = path.relative_to(REPO_ROOT).as_posix()
            if not path.is_file():
                mismatches.append(f"MISSING: {rel}")
            elif path.read_bytes() != wanted_bytes:
                mismatches.append(f"OUT_OF_SYNC: {rel}")
        if mismatches:
            for m in mismatches:
                print(m, file=sys.stderr)
            print("Run: python adapters/build.py", file=sys.stderr)
            return 1
        print(f"OK: {len(expected)} adapter files match templates byte-for-byte.")
        return 0

    for path, content in sorted(expected.items()):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    print(f"Generated {len(expected)} adapter files from adapters/src/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
