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
    "preview-confirm-commit workflow (CLI + JSON only; no MCP)."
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
- Local IDE reference: `agy-customizations` built-in docs (`rules.md`, `skills.md`, `hooks.md`)

## Verification Matrix

| Mechanism | Status | Verified Details / Generated Path |
| --- | --- | --- |
| Project instructions & rules | Verified | `AGENTS.md`, `GEMINI.md`, `.agents/rules/*.md` (YAML `trigger` frontmatter); universal entry uses `adapters/AGENTS.md`. |
| Project skill format & path | Verified | `adapters/antigravity/skills/quine/SKILL.md` (install to `.agents/skills/quine/SKILL.md`, legacy `.agent/skills/`); YAML frontmatter `name` (optional) and `description` (required). |
| Tier 3: Hooks & Permissions | Verified (docs only, not auto-installed) | `.agents/hooks.json` (`SessionStart`, `PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`) and permission precedence (`Deny > Ask > Allow`). Documented only; enforcement stays at Tier 1 (prompt) + Tier 2 (`quine` CLI). |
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
- https://code.claude.com/docs/en/settings.md (accessed {VERIFIED_DATE})
- https://code.claude.com/docs/en/permissions.md (accessed {VERIFIED_DATE})

## Verification Matrix

| Mechanism | Status | Verified Details / Generated Path |
| --- | --- | --- |
| Project instructions | Verified | `adapters/claude-code/CLAUDE.md` (install to `./CLAUDE.md` or `./.claude/CLAUDE.md`; `.claude/rules/*.md` and `AGENTS.md` also supported per docs). |
| Project skills & `/quine` command | Verified | `adapters/claude-code/.claude/skills/quine/SKILL.md` (per `skills.md`, legacy `.claude/commands/` has been merged into `.claude/skills/<name>/SKILL.md` and responds to `/quine`); YAML frontmatter `name` + `description`. |
| Tier 3: Settings Permissions & Hooks | Verified (docs only, not auto-installed) | `./.claude/settings.json` supports `permissions` (`allow`, `ask`, `deny`) and `hooks` (`PreToolUse`, `PostToolUse`, `SessionStart`, etc.). Documented only; not auto-installed by Quine adapters. |
"""
    ).replace("\r\n", "\n")


def _build_codex_status() -> str:
    return (
        f"""# OpenAI Codex Adapter Status

- **Verification Date:** {VERIFIED_DATE}
- **Status Summary:** Verified (`AGENTS.md` and `.agents/skills/<name>/SKILL.md`).
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked

- https://learn.chatgpt.com/docs/agent-configuration/agents-md.md (redirected from `https://developers.openai.com/codex/guides/agents-md`, accessed {VERIFIED_DATE})
- https://learn.chatgpt.com/docs/build-skills.md (accessed {VERIFIED_DATE})
- https://learn.chatgpt.com/docs/hooks.md (accessed {VERIFIED_DATE})
- https://learn.chatgpt.com/docs/agent-configuration/rules.md (accessed {VERIFIED_DATE})
- https://learn.chatgpt.com/docs/agent-approvals-security.md (accessed {VERIFIED_DATE})

## Verification Matrix

| Mechanism | Status | Verified Details / Generated Path |
| --- | --- | --- |
| Project instructions | Verified | `adapters/codex/AGENTS.md` (install at repo root or subdir `AGENTS.md` / `AGENTS.override.md`; default combined cap `32 KiB` controlled by `project_doc_max_bytes`). |
| Project skills | Verified | `adapters/codex/.agents/skills/quine/SKILL.md` (`REPO` scope `.agents/skills/<name>/SKILL.md`; required `name` + `description` frontmatter; invoked via `$quine` or `/skills`). |
| `agents/openai.yaml` metadata | Verified (optional, omitted) | Optional skill UI metadata noted in `build-skills.md`; omitted since no custom MCP dependency or icon is required. |
| Tier 3: Hooks, Starlark Rules & Approvals | Verified (docs only, not auto-installed) | `.codex/hooks.json` (`SessionStart`, `UserPromptSubmit`, `PreToolUse`, `PermissionRequest`, `PostToolUse`, `Stop`), `.codex/rules/*.rules` (`prefix_rule`), and `config.toml` (`approval_policy`, `sandbox_mode`). Documented only. |
"""
    ).replace("\r\n", "\n")


def _build_deepseek_status() -> str:
    return (
        f"""# DeepSeek Agent Desktop (`deepseek-harness` / `dsh`) Adapter Status

- **Verification Date:** {VERIFIED_DATE}
- **Status Summary:** Partially Verified against official public `deepseek-ai/deepseek-harness` repository (`master` branch) and documentation site; developer preview caveats noted below.
- **MCP Integration:** None (CLI + JSON only).

## Official Documentation Checked

- https://github.com/deepseek-ai/deepseek-harness (`README.md`, `packages/context/agent-instructions/README.md`, `packages/skill/skill-filesystem/README.md`, `docs/subsystems/skills.md`, `docs/user/guide/desktop-uninstall-cleanup.md`, `docs/tool-execution-pipeline.md`, `packages/interaction/commands/README.md`, `packages/interaction/user-approval/README.md`, `docs/subsystems/permission-presets.md`, accessed {VERIFIED_DATE})
- https://deepseek-harness.github.io/deepseek-harness/ (accessed {VERIFIED_DATE})

## Identity Clarification

- Author's shorthand `"dsh"` corresponds to **DeepSeek Harness (`dsh`) / DSH Desktop** (the DeepSeek AI agent CLI and developer-preview desktop workspace in `deepseek-ai/deepseek-harness`).

## Verification Matrix

| Mechanism | Status | Verified Details / Caveats |
| --- | --- | --- |
| Project instructions (`AGENTS.md` / `CLAUDE.md`) | Verified | `@deepseek-ai/dsh-agent-instructions` reads project `AGENTS.md` / `CLAUDE.md` -> generated `adapters/deepseek-agent-desktop/AGENTS.md` (compatible with universal `adapters/AGENTS.md`). |
| Project skills (`SKILL.md`) | Verified | `packages/skill/skill-filesystem/README.md` & `docs/subsystems/skills.md` specify `<projectRoot>/.dsh/skills/<name>/SKILL.md` (priority rank 100) and `<projectRoot>/.agents/skills/<name>/SKILL.md` (rank 200) with required kebab-case `name` and `description` frontmatter -> generated `adapters/deepseek-agent-desktop/.dsh/skills/quine/SKILL.md`. |
| Project-local static Hooks / Slash Commands / Permissions JSON | Unverified / Not Applicable statically | `docs/tool-execution-pipeline.md`, `packages/interaction/commands/README.md`, `user-approval/README.md`, and `permission-presets.md` document **Cordis TypeScript plugin APIs** (`tools/pre-execute`, `ctx.approval`), not a verified project-local JSON file schema. No static hook/command JSON files are generated. |
| Closed-source desktop packaging / post-preview drift | Unverified | Official docs mark the Electron desktop release as developer preview; desktop wrapper behavior beyond open-source `deepseek-harness` packages cannot be verified from public docs. Use `adapters/AGENTS.md` as safe fallback if path layouts change. |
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
        OUT_BASE / "deepseek-agent-desktop" / "AGENTS.md": agents_text,
        OUT_BASE / "deepseek-agent-desktop" / ".dsh" / "skills" / "quine" / "SKILL.md": skill_text,
        OUT_BASE / "deepseek-agent-desktop" / "STATUS.md": _build_deepseek_status(),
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
