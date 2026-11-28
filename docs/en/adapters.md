# Quine Platform Adapters

This document describes how Quine exposes its collaboration protocol and CLI across AI coding platforms without registering an MCP server (`mcp_config.json` is intentionally omitted; CLI + JSON is the sole integration surface).

## Antigravity Adapter Notes

- Verified `SKILL.md` frontmatter fields from Antigravity's built-in documentation (`skills.md` / `plugin/SKILL.md`): `name` (optional, defaults to folder name) and `description` (required, used for progressive-disclosure triggering).
- No MCP server or `mcp_config.json` is registered by Quine adapters; all interactions use the `quine` CLI (`--json` / `--lang`).
