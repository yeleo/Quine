# Design Document: Expanded Review Rule (`D31`) — Not Yet Implemented

> **Status:** Design proposal only (target post-`0.6.0`). **No runtime code, event schema, or CLI behavior is modified by this document.**
> Implements design planning for `dogfood` decision **`D31`**: *"On any upstream change (including becoming more reliable), all directly and indirectly affected items must be reviewed; AI inspects them item-by-item first, escalating to the human only when a conclusion may need to change or when the AI is uncertain."*

## Background: Current Rule (`D17`) vs. Target Rule (`D31`)

Under Quine's current derivation rules (`D17`, in `src/quine_belief/core/derive.py`):

- **Direct links only:** `compute_node_needs_review(state, node)` checks only 1-hop confirmed upstream nodes (`confirmed_depends_adj` and `confirmed_under_by_src`) where `u.state_ts > node.ack_ts`.
- **Selective triggers only:** `u.state_ts` is updated on changes to `statement`, `scope`, `kind`, `options`, `question_status` (`open -> answered | dropped`), `validity` (`in <-> out`), `deprecated`, or **confidence downgrades** (`refuted < conjecture < supported < verified`).
- **Omitted changes:** Confidence upgrades (e.g., `conjecture -> supported -> verified`), additional supporting evidence on an already supported/verified node, `defeater.resolved` (`refuted`/`mitigated`) without `refuted` flips, `search.recorded`, metadata edits (`falsifier`, `note`, `revisit_if`, `review_after`), and `2+`-hop indirect upstream changes do **not** currently flag downstream nodes.

Under **`D31`**, *any* upstream change—including becoming more reliable—must schedule review across *all* direct and indirect downstream dependents, using a two-stage workflow so AI absorbs routine verification overhead while preserving human gates whenever a conclusion might change or uncertainty remains.

---

## (a) Recording "AI Reviewed", Anti-Spoofing, and Coexistence with Human Gates

### 1. Chosen Mechanism: Distinct `node.ai_reviewed` Event + Separate `ai_ack_ts`

Introduce a dedicated non-human-gated event type `node.ai_reviewed` (and corresponding `quine-ops/1` op `ai_review`) paired with distinct tracking fields on `NodeState`:

- **Event envelope (`schema_v = 2` backward-compatible additive type):**
  - `type`: `"node.ai_reviewed"`
  - `subject`: target node ID (e.g., `"D15"`)
  - `actor`: `{ "type": "ai", "id": "<agent-id>", "model": "<model-id>" }` (may also be run by human operators if explicitly needed, though `reaffirm` is preferred for humans)
  - `source`: restricted to `{"kind": "derivation", "ref": "<review-context>"}` or `{"kind": "evidence", "ref": "<evidence-ref>"}` (**must reject** `source.kind = "human_utterance"` and `source.kind = "delegated"` so AI cannot attach human quotes or masquerade as human delegation)
  - `payload`:
    ```json
    {
      "outcome": "no_change_needed",
      "reviewed_upstream_ts": "2026-12-10T04:00:00.000Z",
      "upstream_frontier": ["F7", "C6"],
      "rationale": "F7 and C6 gained reproducible supporting evidence; D15 conclusion and chosen option remain unchanged.",
      "uncertain_points": []
    }
    ```
    where:
    - `outcome` in `{"no_change_needed", "escalate_to_human"}`
    - `reviewed_upstream_ts`: the maximum upstream effective change timestamp observed and verified by the AI during review
    - `upstream_frontier`: non-empty list of direct/indirect upstream node IDs whose changes were checked
    - `rationale`: non-empty explanation of why downstream semantics/conclusion either still hold or may need revision
    - `uncertain_points` (optional list of strings; mandatory non-empty when `outcome == "escalate_to_human"`)

- **Separate derived fields on `NodeState` (`src/quine_belief/core/models.py`):**
  - `ack_ts`: **Human** acknowledgment timestamp (`max` over `node.created` `ts` and all human `node.reaffirmed` `ts`). Never touched by `node.ai_reviewed`.
  - `ai_ack_ts`: Effective AI acknowledgment timestamp (`max(ack_ts, node.ai_reviewed ts where outcome == "no_change_needed")`, taking `min(ev.ts, reviewed_upstream_ts)` or strictly `reviewed_upstream_ts` capped at `ev.ts` — recommended: track `ai_reviewed_through_ts = min(ev.ts, payload.reviewed_upstream_ts)` so a stale batch cannot accidentally pre-ack future concurrent edits!).
  - `escalation_state`: `None | {"escalated_ts": str, "reason": str, "uncertain_points": list[str], "event_id": str}` populated whenever `outcome == "escalate_to_human"`, and cleared only when a **subsequent human-gated resolution** (`node.reaffirmed`, substantive `node.revised`, `option.state_set`, `edge.resolved`, or `node.deprecated`) completes on `subject` at `ts > escalated_ts`.
  - Derived enum `review_state`: `"clean" | "needs_ai_review" | "needs_human_review"` (computed deterministically alongside backward-compatible boolean `needs_review = (review_state != "clean")`).

### 2. Strict Anti-Spoofing Invariants (Never Impersonate Human Confirmation)

1. **`ack_ts` isolation:** Replaying `node.ai_reviewed` **must never** modify `node.ack_ts`.
2. **`delegated` preservation:** Only `node.reaffirmed` authored with `source.kind == "human_utterance"` clears `delegated = True`. `node.ai_reviewed` **must never** clear `delegated`.
3. **Human gate preservation:** `node.ai_reviewed` cannot substitute for any human-gated operation (`edge.resolved`, `option.defined`, `option.state_set`, `node.deprecated`, `node.reaffirmed`, `decision` `node.revised` changing `statement`/`scope`, `node.revised` changing `kind`, `evidence.added` with `kind="testimony"`, `question.answered`, `question.dropped`). Any attempt by AI to revise a decision conclusion, switch an option, or promote a conjecture found during review still triggers existing `quine apply` human gates (`source.quote` + `source.confirmation.readback` + `source.confirmation.quote`, or valid `delegated`).
4. **Escalation lock (`outcome = "escalate_to_human"`):** Calling `node.ai_reviewed` with `"escalate_to_human"` transitions `review_state` to `needs_human_review` and **cannot** be cleared by a second `node.ai_reviewed(outcome="no_change_needed")` without an intervening human event (`ts > escalated_ts`), preventing an AI loop from silently downgrading its own escalation.
5. **No fake `human_utterance` on `ai_review`:** Write-time validation rejects `node.ai_reviewed` when `source.kind == "human_utterance"` (redirecting callers to `reaffirm`).

### 3. Coexistence with Existing Human Gates (`node.reaffirmed`)

| Scenario after Upstream Change | Who Acts First | Recorded Event(s) | Resulting `review_state` |
| --- | --- | --- | --- |
| Upstream change leaves downstream node clearly valid with identical conclusion | AI (read-only audit + rationale) | `node.ai_reviewed` (`outcome="no_change_needed"`) | `needs_ai_review` -> `clean` |
| Upstream improvement enables conjecture promotion (`conjecture -> verified`) | AI prepares `promote` preview, asks human | `promote` (`human_utterance` + confirmation) | Human-confirmed `node.revised` |
| Upstream change makes AI uncertain or indicates conclusion/option might change | AI flags uncertainty | `node.ai_reviewed` (`outcome="escalate_to_human"`) | `needs_ai_review` -> `needs_human_review` |
| Human reviews escalated item and decides conclusion still holds | Human via `apply` confirmation | `node.reaffirmed` (`human_utterance` + confirmation) | `needs_human_review` -> `clean` (updates both `ack_ts` and effective review floor) |
| Human directly confirms change or updates node without waiting for AI | Human directly | `node.reaffirmed` / `node.revised` / `node.deprecated` | Immediately satisfies pending AI or human review (`ack_ts` supersedes prior `upstream_ts`) |

---

## (b) Indirect Impact Propagation Rules and Cycle Handling

### 1. Which Upstream Events Trigger `change_ts(u)` under `D31`

Under `D31`, separate two distinct timestamps or define `effective_change_ts(u)` cleanly:

- **Included upstream change events on non-deprecated node `u`** (updated even if `confidence` stays equal or improves):
  - `node.revised`: any change to `statement`, `scope`, `scope_universal`, `kind`, `falsifier`, `revisit_if`, or `note` (excluding `review_after`-only schedule nudges? Design recommendation: exclude `review_after`-only edits from resetting downstream review, while keeping every semantic/epistemic edit included; document that rule explicitly in `ops-schema`).
  - `node.deprecated`: marking `u` deprecated.
  - `option.defined`, `option.state_set`: option creation or state change on decision `u` (not only `chosen` flips).
  - `evidence.added`, `evidence.retracted`: **all** evidence changes (supports, refutes, inconclusive; upgrades `conjecture -> supported -> verified` as well as downgrades).
  - `defeater.raised`, `defeater.resolved`: raising or resolving (`refuted`, `accepted`, `mitigated`) any defeater.
  - `search.recorded`: recording `defeater_search` outcome (since `none_found` can promote confidence to `verified`).
  - `question.answered`, `question.dropped`: closing an upstream question.
  - Structural upstream edge changes on `u` itself: when a confirmed `depends` or `under` edge is newly confirmed (`edge.resolved state=confirmed`) OR invalidated (`edge.resolved state=rejected|investigating` / `edge.proposed`), that updates `edge_change_ts` on `src` (the node whose dependency set changed), so dependents of `src` also notice `src`'s basis changed.

- **Events that do NOT trigger downstream review:**
  - Read-only commands (`check`, `pack`, `tree`, `show`, `why`, `card`, `impact`, `questions`, `stats`).
  - `node.ai_reviewed` on `u` (merely recording that AI inspected `u`; if AI *changes* `u`, that emits `node.revised`/`option.*` which *does* trigger downstream!).
  - `node.reaffirmed` on `u` (reaffirming `u` without altering `u`'s statement, evidence, or validity does not invalidate downstream; note: clearing `delegated` on `u` via `human_utterance` reaffirm optionally triggers or stays informational—recommended: keep pure `node.reaffirmed` non-propagating unless `u` changes content).

### 2. Transitive Propagation Semantics (`depends` + `under`, Including Edge Confirmation Floor)

Follow **confirmed `depends`** (`confirmed_depends_rev`: `u -> src`) and **confirmed `under`** (`confirmed_under_by_dst`: `u -> child`). Do **not** propagate mandatory review across `proposed`, `investigating`, `rejected`, `supports`, or `contradicts` edges (`quine impact` continues listing `proposed`/`investigating` hits as `possible`).

For each directed confirmed edge `e = (child -> upstream)` confirmed at timestamp `edge_ts(e)`:
- Events on `upstream` **prior to** `edge_ts(e)` were already visible when `e` was confirmed. Counting pre-edge timestamps causes false-positive `needs_ai_review` warnings on nodes created before an upstream fact existed and linked afterwards (confirmed in live `dogfood` analysis below).
- Therefore, define transitive propagated frontier `upstream_dirty_ts(n)` over all confirmed `depends`/`under` paths of length `k >= 1` (`v_0 -> v_1`, continuing transitively to `v_k`) starting from `v_0 = n`:
  - Let `self_change_ts(v_i)` be the latest `D31` change timestamp on node `v_i` (excluding `node.created` prior to the outgoing edge confirmation).
  - Along each confirmed edge `e_1 = (v_0 -> v_1)`, only changes occurring **strictly after** `edge_ts(e_1)` (or strictly after any intermediate edge confirmation along the path, i.e., `path_effective_ts = max over downstream prefix`) count as post-linkage upstream changes for `v_0`!
  - Equivalently, run **forward event propagation during replay** (or topological bottom-up pass): whenever event `ev` at timestamp `ts` changes node `u`:
    - Propagate along confirmed reverse edges `(u -> child)` into `child.latest_upstream_change_ts = max(child.latest_upstream_change_ts, ts)` using BFS from `u`!
    - Also, when a confirmed edge `(child -> u)` is newly added at `ts`, only future events (`> ts`) on `u` or `u`'s upstream will forward-propagate through that edge (or if `u` is currently `validity="out"` / `refuted` / `open question`, validity & `NODE_OUT_UNRESOLVED` / `OPEN_QUESTION_BLOCKS` already catch it!).
  - Forward BFS during replay has a decisive semantic advantage: **exact causality with respect to when edges existed**, and naturally handles multi-hop indirect propagation (`u -> mid -> leaf` sets `latest_upstream_change_ts` on both `mid` and `leaf`!).

### 3. Cycle Handling

- **Write-time prevention:** Strict `apply` / `append` already rejects any `confirmed` `depends`/`under` edge creating a cycle with `CYCLE_DETECTED`.
- **Replay / corrupted-log defense:** Manual JSONL edits can introduce cycles (flagged by `check` as `ERROR [CYCLE_DETECTED]`). Every traversal—whether forward BFS per event or fixed-point topological computation—**must** maintain a per-traversal `visited: set[str]` so each node is enqueued at most once per event (`O(V + E)` worst-case bound), guaranteeing termination without recursion-depth overflow on arbitrary cycles.
- **Repeated diamond paths (`A -> B -> D`, `A -> C -> D`):** Using `visited` per forward propagation stops redundant re-visiting of `D` while updating `D.latest_upstream_change_ts = max(D.latest_upstream_change_ts, ts)` once.

---

## (c) Migration Plan from `D17` and Exact Impact on `dogfood`

### 1. Observed `dogfood` Baseline (`60` nodes, `29` edges, `143` events on `main` `ee642c4`)

Inspecting the actual `dogfood` store yields exact migration numbers:

- **Current `D17` state:** **`0` nodes** currently have `needs_review = true`. (`NEEDS_REVIEW` count in `quine check` = `0`).
- **Max confirmed dependency depth:** `2` hops (`D15`, `D17`, `D18`).
- **Two migration cases observed in historical `dogfood` timestamps:**
  1. **Forward post-edge model (recommended):** Zero existing `dogfood` edges experienced an un-acknowledged `node.revised`, `evidence.added`, `option.*`, or `defeater.*` strictly *after* the confirmed edge existed without a later `ack_ts` (checking every node in `dogfood`: `D15`'s `ack_ts` already postdates `D5`'s option/validity change at `.065Z`; `F11` has `0` downstream dependents; `D30` & `Q2` have `0` downstream dependents). Therefore, under post-edge propagation, **existing `dogfood` produces `0` false-positive backlog items** at migration time!
  2. **Naive `max(node.state_ts) > ack_ts` without edge timestamps:** Only **3 bootstrap nodes** (`D3`, `D5`, `D13`) have `ack_ts` earlier than upstream `node.created` / `evidence.added` events (`D9` `.027Z` vs `D3` `.021Z` / `D5` `.023Z`; `F7`/`C6` `.046Z–.050Z` vs `D13` `.036Z`), because their `depends` edges were resolved slightly *after* (`D5->D9` `.030Z`, `D3->D9` `.031Z`, `D13->F7` `.051Z`, `D13->C6` `.052Z`). Using forward post-edge propagation avoids spurious historical warnings on all three.

### 2. Phased Migration Procedure

1. **Non-breaking storage migration:** Keep `schema_v = 2` for JSONL event logs; add `ai_ack_ts`, `escalated_ts`, `escalation_note`, and `review_state` columns to SQLite projection and bump `PROJECTION_SCHEMA_VERSION` from `"5"` to `"6"`. Existing `.cache/projection.sqlite` files automatically trigger a transparent `--full` rebuild (`store.py` / `projection.py`).
2. **Legacy event compatibility:** Historical events before `node.ai_reviewed` exist replay deterministically; nodes with `needs_review` under `D17` become `review_state = "needs_ai_review"` (unless already escalated) so AI inspects them first without bypassing existing human gates.
3. **Resolving `D17` vs `D31` in `dogfood`:** Only *after* the code ships, revise or deprecate `D17` (superseded by `D31`) via a human-confirmed `quine apply --commit` batch (never in this design-only PR), run one verification pass on `dogfood`, and archive the ops file under `dogfood/ops/`.
4. **No silent backfill:** Never inject unconfirmed `node.reaffirmed` events or modify historical JSONL timestamps during migration.

---

## (d) Changes to `pack`, `check`, and `tree` Outputs

### 1. `quine check`

- **Diagnostic codes:**
  - Replace single `WARN [NEEDS_REVIEW]` with two explicit warning codes:
    - `WARN [NEEDS_AI_REVIEW]`: node `n` has unreviewed upstream changes (`latest_upstream_change_ts > max(ack_ts, ai_ack_ts)`); actionable guidance points to AI inspection + `quine apply` `ai_review` (or `escalate_to_human` / human `reaffirm` if conclusion changes).
    - `WARN [NEEDS_HUMAN_REVIEW]`: node `n` was escalated by AI (`outcome = "escalate_to_human"`) and awaits human decision (`reaffirm`, `revise_node`, `set_option_state`, `resolve_edge`, or `deprecate_node`).
  - Both remain `WARN` (exit code `0` if no `ERROR`); aggregated output keeps one line per code with up to 3 example node IDs unless `--verbose` is passed.
  - `--json check`: `counts.warnings` reports `NEEDS_AI_REVIEW` and `NEEDS_HUMAN_REVIEW` separately; each finding carries `params` with `upstream_ids` (changed ancestors) and `latest_upstream_ts` without leaking quote content.

### 2. `quine pack`

- **`New-Session Notice` update:** Add one bullet telling the next session AI to triage `NEEDS_AI_REVIEW` items item-by-item (`ai_review` with `no_change_needed` when conclusions hold, or `escalate_to_human` when conclusions may change or AI is uncertain).
- **`Todos` tiering (`section 5`):**
  - Place `NEEDS_HUMAN_REVIEW` in **Tier 2** alongside `CONFLICT` / `REVIEW_DUE` / `OPEN_DEFEATER` (human attention required).
  - Place `NEEDS_AI_REVIEW` in **Tier 3/4** (AI-actionable queue, below human-escalated items and above passive `UNRESOLVED_EDGE`, or explicit Tier 3b below `OPEN_QUESTION_BLOCKS`), so under `--max-chars N` tail-backwards truncation drops lower-priority AI review items before dropping human-blocking `NEEDS_HUMAN_REVIEW`, `OPEN_DEFEATER`, or `ERROR` items (explicitly counted in `truncated_count` with zero silent loss).
- **Badges & JSON parity:**
  - Markdown badges localize as `[needs_ai_review]` / `[待AI复查]` and `[needs_human_review]` / `[需人工复核]`.
  - JSON node entries (`decisions`, `goals`, `conclusions`, `active_conjectures`) expose `"review_state": "clean" | "needs_ai_review" | "needs_human_review"` while retaining boolean `"needs_review": review_state != "clean"` for backwards compatibility.

### 3. `quine tree` (plus `show` / `card` / `render`)

- **`quine tree`:** Replace `[needs_review]` badge with `[needs_ai_review]` and `[needs_human_review]`; `--only-issues` matches either non-clean `review_state`.
- **`quine show` & `quine card`:** Surface `review_state`, `ai_ack_ts`, `latest_upstream_change_ts`, `escalation` note/uncertain points (if escalated), and include `review_state` in `card.status_digest` alongside `needs_review` (updating `PROJECTION_SCHEMA_VERSION`).
- **`quine render`:** `views/tree.md` displays distinct `NEEDS_AI_REVIEW` / `NEEDS_HUMAN_REVIEW` (`待AI复查` / `需人工复核`) flags and `views/cards.md` includes `review_state`.

---

## (e) Alternatives Considered and Trade-offs

| Option | Description | Pros | Cons / Risks | Verdict |
| --- | --- | --- | --- | --- |
| **Option 1: Separate `node.ai_reviewed` event + dual-tier `review_state`** | Distinct event type (`ai_review` op), separate `ai_ack_ts` vs human `ack_ts`, explicit `escalate_to_human` outcome locking `needs_human_review`. | Hard type boundary prevents impersonating human confirmation; full audit trail of AI rationale; clean separation in `pack`/`check`/`tree` queues. | Adds 1 event type, 1 CLI op, and SQLite projection schema bump (`5 -> 6`). | **Selected** |
| **Option 2: Reuse `node.reaffirmed` with `source.kind="ai_review"`** | Overloads existing `node.reaffirmed` by adding an AI source or payload flag. | Zero new event types or CLI ops. | High regression hazard: any older script, test, or code path checking `ev_type == "node.reaffirmed"` would advance human `ack_ts` or clear `delegated`, directly violating `D31`'s non-impersonation requirement. | **Rejected** |
| **Option 3: Eager write-time `review.flagged` events on all downstream nodes** | When `u` changes, `quine apply` appends flag events onto every direct/indirect downstream node in JSONL. | Every historical review trigger exists explicitly in JSONL without replay derivation. | Massive write amplification ($O(N)$ events on one `add_evidence`), frequent git merge conflicts on logs, breaks read-only `pack`/`impact`, and fails to flag pre-existing manually edited logs. | **Rejected** |
| **Option 4: Depth-capped or downgrade-only heuristic (`depth <= 2`)** | Limit propagation depth or keep skipping confidence upgrades to avoid noisy AI queues. | Smaller review queue in huge graphs. | Directly contradicts author-confirmed `D31` ("any upstream change including becoming more reliable" across "all direct and indirect" dependents). Filtering belongs in optional view flags, never by silently dropping coverage. | **Rejected** |

---

## (f) Implementation Task Breakdown and Acceptance Criteria

1. **Task 1 — Data Model, Event Validation, and `ai_review` Operation**
   - *Scope:* `src/quine_belief/core/models.py`, `validate.py`, `apply.py`, `i18n/{en,zh}.py`, `tests/`.
   - *Acceptance Criteria:* `node.ai_reviewed` validates strictly (`outcome`, `reviewed_upstream_ts`, `upstream_frontier`, `rationale`); `source.kind in {"human_utterance", "delegated"}` is rejected on `node.ai_reviewed`; `node.ai_reviewed` never updates human `ack_ts`, never clears `delegated`, and cannot resolve `needs_human_review` after escalation.
2. **Task 2 — Transitive Propagation Engine & SQLite Projection (`PROJECTION_SCHEMA_VERSION = "6"`)**
   - *Scope:* `src/quine_belief/core/derive.py`, `projection.py`, `graph.py`, `tests/`.
   - *Acceptance Criteria:* Any semantic/epistemic upstream change (`evidence.added`, `defeater.*`, `search.recorded`, `node.revised`, `option.*`, `question.*`, `node.deprecated`) forward-propagates across confirmed `depends` and `under` edges with post-edge confirmation timestamps and `visited`-bounded cycle termination; confidence upgrades trigger `needs_ai_review` on both direct (`1`-hop) and indirect (`>= 2`-hop) descendants; SQLite incremental and `--full` rebuilds match 100% row-for-row.
3. **Task 3 — Read Commands (`check`, `pack`, `tree`, `show`, `card`, `impact`, `render`)**
   - *Scope:* `src/quine_belief/core/{check,pack,graph,render}.py`, `cli/`, `i18n/{en,zh}.py`, `tests/`.
   - *Acceptance Criteria:* `NEEDS_AI_REVIEW` vs `NEEDS_HUMAN_REVIEW` separated across `check` (`--json` & human), `pack` (Notice, tiered `todos`, truncation priority, EN/ZH/JSON parity), `tree` (badges & `--only-issues`), `card` (`status_digest`), `impact --simulate` (`will_need_review` includes transitive indirect nodes), and `render`; zero regression on existing `pack` budget tests.
4. **Task 4 — Dogfood Migration & `D17` Update**
   - *Scope:* `dogfood/` (author-confirmed `quine apply --commit`), `tools/rebuild_dogfood.py`, `tests/test_t4_dogfood.py`.
   - *Acceptance Criteria:* Rebuilding `dogfood` via `rebuild_dogfood.py --check-temp --no-pyyaml --no-pypi --no-github` succeeds with `0` errors; `D17` cleanly revised or deprecated as superseded by `D31` via human confirmation; `dogfood` views and regression tests pass across Windows and WSL.
5. **Task 5 — Normative Documentation & Adapters Sync**
   - *Scope:* `docs/{en,zh}/{data-model,cli,dialogue-protocol}.md`, `adapters/src/`, generated `adapters/`, `tools/check_docs_parity.py`, `CHANGELOG*.md`.
   - *Acceptance Criteria:* `python tools/check_docs_parity.py` passes, `python adapters/build.py --check` passes (staying within the `<= 12`-line `AGENTS.md` limit), and `tools/scan_privacy.py` stays clean.
