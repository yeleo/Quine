---
name: quine
description: Fact-grounded collaborative belief revision and decision governance via quine apply preview-confirm-commit workflow (CLI + JSON only; no MCP).
---

# Quine Belief & Decision Governance Skill (`quine`)

Use Quine CLI (`quine`, JSON + CLI only; never register MCP or edit `quine-data/events/*.jsonl` manually) whenever a project tracks goals, architectural decisions, facts, conjectures, or evidence in `quine-data/`.

## Required Workflow: Read -> Preview -> Confirm -> Commit

1. **Inspect read-only first:**
   - `quine tree` (forest overview; add `--delegated` for delegated decisions, or `--from <ID> --direction up|down`)
   - `quine tree --view layers` (goal -> decision -> conjecture -> fact summary)
   - `quine show <ID>` / `quine card <ID>` / `quine why <ID>` / `quine impact <ID> --simulate ...`
   - `quine check` (surface active conflicts, `NODE_OUT_UNRESOLVED`, stale evidence, unverified quotes, or sensitive patterns)
   - `quine next-id <goal|fact|conjecture|decision>` (check next unused ID before authoring ops)
2. **Author `quine-ops/1` operations via `quine apply` (never hand-write JSONL events):**
   - Run `quine ops-schema` for all 16 operations (`add_node`, `revise_node`, `promote`, `deprecate_node`, `add_evidence`, `retract_evidence`, `raise_defeater`, `resolve_defeater`, `record_search`, `link`, `resolve_edge`, `link_under`, `resolve_under`, `define_option`, `set_option_state`, `reaffirm`) and `quine ops-example [op]` for runnable JSON templates.
   - Pass long text / Chinese quotes / newlines via `--file <path>` or `stdin`, never cramming large JSON into CLI string flags.
3. **Preview first (mandatory):**
   - Run `quine apply --file ops.json` (no `--commit`): performs full atomic in-memory check and outputs new nodes, human-gated ops, each op's `source`, and `digest`.
   - Show a `<= 10`-line per-layer rolling ledger summary plus the preview summary and `digest` to the human.
4. **Commit only after explicit confirmation:**
   - Run `quine apply --file ops.json --commit --expect-digest <digest>` only after the human explicitly confirms (then optionally `quine rebuild` / `quine render`).

## Epistemic Red Lines & Delegation Rules

- **Facts vs. conjectures vs. decisions:** Never promote `conjecture` to `fact` without `verified` reproducible evidence and verbatim confirmation (`promote`). When search budget runs out, leave as `conjecture`, log `record_search` (self-attested non-empty `method` & `query`), and report honestly.
- **Ambiguous replies vs. `delegated`:** Replies like `"whatever"`, `"you decide"`, `"随便"`, `"都行"` never count as `human_utterance` confirmation. Only when the human delegates a **decision** may you use `source.kind="delegated"` (with both `quote` and `rationale`), and **never** on facts, evidence, conjecture promotions, defeaters, or `record_search`.
- **Ask again before acting when uncertain:** Ask explicitly before modifying goals/facts, unclear delegation boundaries, rejected-option conflicts, or hard-to-reverse external actions (publish, push, delete, send).
- **Redaction config:** `quine-data/config.json` defaults to `{"redaction": "on"}`; never leak matched secret text or bypass checks silently.
- **Full specification:** See `docs/en/dialogue-protocol.md` (`docs/zh/dialogue-protocol.md`), `docs/en/dialogue-examples.md` (`docs/zh/dialogue-examples.md`), and `docs/en/cli.md` (`docs/zh/cli.md`).
