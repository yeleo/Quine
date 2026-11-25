---
name: quine
description: >-
  Use Quine (`quine-belief` / `quine-data/`) for fact-grounded human-AI decision governance,
  belief revision, impact analysis, and dialogue-driven specification. Trigger when the user
  mentions `quine`, `quine-data`, beliefs, conjectures, falsifiers, decision options,
  needs_review, or asks to record/verify project decisions.
  使用 Quine（蒯因）管理基于事实的人机协同决策树与信念修订：当用户提及 quine、信念、猜想、证伪条件、决策选项、需复核或记录/校验项目决策时触发。
---

# Quine Collaboration Skill

Follow the IDE-agnostic dialogue protocol before writing any belief or decision events:
- English protocol: `docs/en/dialogue-protocol.md`
- Chinese protocol: `docs/zh/dialogue-protocol.md`

## CLI Invocation

Use the `quine` CLI (or `python -m quine_belief` with `PYTHONPATH=src` if uninstalled). Pass `--json` for structured output and `--lang en|zh` (or `QUINE_LANG`) for language selection.

### Read-Only Commands (Safe to Run Autonomously)
- `quine check [--now ISO] [--verbose]` — Verify event log invariants, evidence excerpts, `NODE_OUT_UNRESOLVED`, `NEEDS_REVIEW`, and `QUOTE_NOT_FOUND`.
- `quine tree [--depth N] [--only-issues] [--kind K]` — Inspect the decision forest and issue badges.
- `quine card <ID>` / `quine show <ID>` — Inspect derived confidence, validity, options, `under` parent, and `status_digest`.
- `quine impact [<ID>] [--simulate refute|deprecate | --simulate-option <DECISION_ID> <KEY>]` — Counterfactual impact analysis (`will_be_out`, `restored`, `will_need_review`, `possible`).
- `quine doctor` — Inspect Python, SQLite, FTS5, and `quine-data/` health.

### Mutating Commands (Require Human Confirmation for Human-Gated Events)
- `quine init` — Initialize `quine-data/{events,views,.cache}`.
- `quine append [--file F]` — Validate and atomically append JSON/JSONL events (`schema_v = 2`).
- `quine rebuild [--full]` — Rebuild `quine-data/.cache/projection.sqlite`.
- `quine render` — Render `quine-data/views/{tree,cards}.md`.

> **Note on Antigravity SKILL.md format:** Verified frontmatter fields from built-in Antigravity `skills.md` / `plugin/SKILL.md` are `name` and `description`. No MCP server or `mcp_config.json` is registered by this skill; CLI + JSON is the sole integration surface.
