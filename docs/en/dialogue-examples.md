# Quine Annotated Dialogue Examples

These nine dialogues demonstrate the Quine collaboration workflow (`quine apply` paraphrase & confirm -> preview -> explicit human confirmation -> `--commit --expect-digest`), compact `<= 10`-line rolling ledgers per layer, fact-grounding gates (`source.confirmation`, `assert_fact`, hedging -> `conjecture`, `hearsay_only`, and open `question` nodes), and honest epistemic boundaries. Each section pairs a runnable operations file under `docs/examples/*.json` with its live `quine --lang en apply` preview output (no `--commit`).

## Example 1: New Project — Starting from the Root Goal (`01-new-project.json`)

> Annotation: Start from the root goal before picking implementation options, restate the graph in `<= 10` lines, record `source.confirmation` (`readback` or direct option reply with `same_as_quote=true`), preview first, and commit only after confirmation.

**Human:** I want a local-first Python CLI task tracker with zero third-party dependencies, storing tasks in a local JSON file. How should we parse CLI arguments?
**AI (paraphrases, proposes & previews):** I'll first restate `G1` and `D1` before proposing options. Stdlib `argparse` avoids external dependencies while handling subparsers cleanly:

```text
Rolling Ledger (layer recap):
G1 [goal] Local-first stdlib Python CLI tracker
└─ D1 [decision] CLI parsing strategy -> chosen: argparse; rejected: manual_argv
```

Command: `quine --lang en apply --file docs/examples/01-new-project.json --actor-type ai --actor-id quine-agent`

```text
Preview: 6 operation(s) -> 6 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 6 | new_nodes (2): G1(goal), D1(decision)
  human_gated_ops (3): #3 define_option->D1, #4 define_option->D1, #6 resolve_edge->D1->supports->G1
  sources:
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, that root goal is accurate.", "readback": "Root goal G1: build a local-first Python CLI task tracker using stdlib only and local JSON file storage.", "rounds": 1}, "kind": "human_utterance", "quote": "I want a local-first Python CLI task tracker with zero third-party dependencies, storing tasks in a local JSON file."}
    - #2 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, log D1.", "readback": "Open decision D1 on CLI argument parsing (single selection, revisit if subcommands exceed 15 or require shell completion plugins).", "rounds": 1}, "kind": "human_utterance", "quote": "How should we parse CLI arguments without third-party libraries?"}
    - #3 define_option (option.defined -> D1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "readback": "Option A (chosen): use Python stdlib argparse; Option B (rejected): manual sys.argv parsing.", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
    - #4 define_option (option.defined -> D1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
    - #5 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #6 resolve_edge (edge.resolved -> D1->supports->G1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
  digest: 89b9858ce4e8ebadf4779a6c6178b3c362bdcfb1cee0c79f2a53211c65bc8289
  To commit after human confirmation: quine apply ... --commit --expect-digest 89b9858ce4e8ebadf4779a6c6178b3c362bdcfb1cee0c79f2a53211c65bc8289
```

**Human:** Confirmed, use stdlib argparse.
**AI:** Passes `--commit --expect-digest` with the exact preview digest above.

## Example 2: Existing Project — Read-Only Inventory (`02-existing-inventory.json`)

> Annotation: Inspect an existing repo read-only first; mark unconfirmed code inferences as `conjecture` (`proposed` edge) rather than fabricated `fact`s, and record `source.confirmation` on the confirmed goal.

**Human:** Inventory what we already have in this repo before editing anything.
**AI (read-only audit + preview):** I inspected `pyproject.toml` read-only (`quine check` / `quine tree` if initialized) and have not touched source files. Let's confirm `G1` via read-back plus unverified conjecture `C1` (`proposed` link) as a baseline:

```text
Rolling Ledger (layer recap):
G1 [goal] Audit existing legacy service codebase before refactoring
└─ C1 [conjecture] Config implies max_workers <= 8 (needs verification)
   edge (proposed): C1 -[supports]-> G1
```

Command: `quine --lang en apply --file docs/examples/02-existing-inventory.json --actor-type ai --actor-id quine-agent`

```text
Preview: 3 operation(s) -> 3 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 3 | new_nodes (2): G1(goal), C1(conjecture)
  human_gated_ops (0): none
  sources:
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, record that goal first.", "readback": "Root goal G1: perform a read-only inventory of the existing codebase before proposing any edits.", "rounds": 1}, "kind": "human_utterance", "quote": "Inventory what we already have in this repo before editing anything."}
    - #2 add_node (node.created -> C1): {"kind": "derivation", "ref": "pyproject.toml"}
    - #3 link (edge.proposed -> C1->supports->G1): {"kind": "derivation"}
  digest: 3208940d57eb76ea5d8ee35b714eeab696fffaa15a5d84810494e54971550c94
  To commit after human confirmation: quine apply ... --commit --expect-digest 3208940d57eb76ea5d8ee35b714eeab696fffaa15a5d84810494e54971550c94
```

**Human:** Yes, record that goal first.
**AI:** Commits with `--expect-digest` after approval.

## Example 3: Catching a Contradiction (`03-catch-contradiction.json`)

> Annotation: When a new requirement conflicts with an existing `fact` (with confirmed `scope_universal=true` and `source.confirmation`), surface a `contradicts` edge explicitly and ask the human how to resolve it (`quine impact` / `quine check`).

**Human:** Constraint confirmed: the tool must run completely offline with zero outbound network calls. Earlier draft also mentioned an hourly HTTPS heartbeat.
**AI (flags conflict + previews):** An hourly HTTPS heartbeat directly contradicts the offline-only fact `F1`. Recording confirmed `contradicts` keeps conflict warnings visible until resolved:

```text
Rolling Ledger (layer recap):
F1 [fact, scope_universal] Offline-only execution, zero outbound network calls
C1 [conjecture] Hourly HTTPS telemetry heartbeat
!! edge (confirmed): C1 -[contradicts]-> F1 -> quine check surfaces conflict
```

Command: `quine --lang en apply --file docs/examples/03-catch-contradiction.json --actor-type ai --actor-id quine-agent`

```text
Preview: 4 operation(s) -> 4 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 4 | new_nodes (2): F1(fact), C1(conjecture)
  human_gated_ops (1): #4 resolve_edge->C1->contradicts->F1
  sources:
    - #1 add_node (node.created -> F1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, that universal offline rule is exact.", "readback": "Confirmed universal fact F1: the tool must run strictly offline with zero outbound network calls.", "rounds": 1}, "kind": "human_utterance", "quote": "Constraint confirmed: the tool must run completely offline with zero outbound network calls."}
    - #2 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, record that earlier heartbeat item as a conjecture.", "readback": "Open conjecture C1: the earlier draft proposed an hourly HTTPS heartbeat to a telemetry server.", "rounds": 1}, "kind": "human_utterance", "quote": "Earlier draft also mentioned an hourly HTTPS heartbeat."}
    - #3 link (edge.proposed -> C1->contradicts->F1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->contradicts->F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "readback": "Confirm contradicts edge C1 -> F1 so quine check keeps surfacing the conflict until C1 is resolved or deprecated.", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Yes, record that contradiction between offline-only and the telemetry heartbeat."}
  digest: d813ca83cab666a94f5db5b18853559b806dd61fa0145f69898166680e3404d7
  To commit after human confirmation: quine apply ... --commit --expect-digest d813ca83cab666a94f5db5b18853559b806dd61fa0145f69898166680e3404d7
```

**Human:** Yes, record that contradiction between offline-only and the telemetry heartbeat.
**AI:** Commits with `--expect-digest`, then asks whether to deprecate `C1` so the graph stays conflict-free.

## Example 4: "Needs Investigation" and Budget Exhausted (`04-investigate-budget-exhausted.json`)

> Annotation: Never fabricate proof or promote `conjecture` when investigation hits a search budget limit; record explicit `record_search` (`method` + `query`, self-attested), an open `defeater`, and a concrete next check (`Rule 23`).

**Human:** Check whether Windows CI needs special privileges for the symlink test, and stop after 2 searches.
**AI (honest budget report + preview):** Search budget (2 checks) exhausted offline without verified Windows-CI runner confirmation. I keep `C1` as `conjecture`, log `record_search`, and raise open defeater `DF1` with a clear next verification target:

```text
Rolling Ledger (layer recap):
C1 [conjecture] Windows user-mode symlink requires privilege or Dev Mode
├─ search: "WinError 1314 symlink unprivileged Windows" (none_found, self-attested)
└─ DF1 [open] Developer Mode / GitHub runner behavior untested -> investigate next
```

Command: `quine --lang en apply --file docs/examples/04-investigate-budget-exhausted.json --actor-type ai --actor-id quine-agent`

```text
Preview: 3 operation(s) -> 3 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 3 | new_nodes (1): C1(conjecture)
  human_gated_ops (0): none
  sources:
    - #1 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, log that conjecture and investigate within 2 searches.", "readback": "Open conjecture C1: unprivileged Windows symlinks require special privilege or Developer Mode (capped at 2 searches).", "rounds": 1}, "kind": "human_utterance", "quote": "Check whether Windows CI needs special privileges for the symlink test, and stop after 2 searches."}
    - #2 record_search (search.recorded -> C1): {"kind": "derivation"}
    - #3 raise_defeater (defeater.raised -> C1): {"kind": "derivation"}
  digest: cbf6c610530d325f4572cf569376ea0dd8e27897d5c46eb6a3f812ce3ad911a1
  To commit after human confirmation: quine apply ... --commit --expect-digest cbf6c610530d325f4572cf569376ea0dd8e27897d5c46eb6a3f812ce3ad911a1
```

**Human:** Yes, log that conjecture and investigate within 2 searches.
**AI:** Commits with `--expect-digest` without claiming verification.

## Example 5: Delegated Decision (`05-delegated-decision.json`)

> Annotation: When the human explicitly says "you decide" on a design choice (not `"whatever"` ambiguity on a fact), record `source.kind="delegated"` (`quote` + `rationale`) **only** on decision nodes/options/decision-sourced edges; `delegated` is shown in views without triggering `needs_review`.

**Human:** Help organize the CLI write safety design. You decide how the preview digest guarantees what I review is what gets committed.
**AI (delegated decision + preview):** After confirming `G1` via read-back, since you explicitly delegated this technical choice (decision only, no facts delegated), I recommend canonical JSON SHA-256 and preview it first:

```text
Rolling Ledger (layer recap):
G1 [goal] Organize belief store CLI write safety workflow
└─ D1 [decision, delegated] Preview-confirm digest algorithm
   └─ chosen: sha256_canonical_json (reaffirm later clears delegated badge)
```

Command: `quine --lang en apply --file docs/examples/05-delegated-decision.json --actor-type ai --actor-id quine-agent`

```text
Preview: 5 operation(s) -> 5 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 5 | new_nodes (2): G1(goal), D1(decision)
  human_gated_ops (2): #3 define_option->D1, #5 resolve_edge->D1->supports->G1
  sources:
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, that goal is right.", "readback": "Root goal G1: design and organize the belief store CLI write safety workflow.", "rounds": 1}, "kind": "human_utterance", "quote": "Help organize the CLI write safety design."}
    - #2 add_node (node.created -> D1) [delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "SHA-256 over canonicalized JSON (resolved ops + actor) using stdlib hashlib is deterministic and zero-dependency."}
    - #3 define_option (option.defined -> D1) [gated, delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "Matches Quine's existing SHA-256 digest conventions and avoids external crypto libraries."}
    - #4 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #5 resolve_edge (edge.resolved -> D1->supports->G1) [gated, delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "D1 directly implements the write safety requirement of G1."}
  digest: 42d2b4a6c663820bd486785c42a9450bf00512f90c08b99c39e3f7d025ed3870
  To commit after human confirmation: quine apply ... --commit --expect-digest 42d2b4a6c663820bd486785c42a9450bf00512f90c08b99c39e3f7d025ed3870
```

**Human:** Confirmed, commit the delegated decision.
**AI:** Commits with `--expect-digest`; later `quine apply` `reaffirm` with `human_utterance` clears the `delegated` marker whenever reviewed.

## Example 6: Listing Decision Prerequisites Upfront (`06-decision-prerequisites.json`)

> Annotation (Rule 22): Before picking options on a new `decision`, list and confirm its upstream `fact` (`assert_fact` with `scope`, `basis`, `certainty`, plus `first_reaction: "edited"` when read-back catches a scope nuance), unverified `conjecture`, and open `question` prerequisites explicitly.

**Human:** We want faster developer builds using a shared cache across Linux and Windows. Security policy forbids uploading artifacts outside the corporate LAN, confirmed firsthand. We haven't verified the per-repo storage quota yet—hold options until we list all prerequisites for the cache backend choice.
**AI (paraphrase catches scope nuance & lists prerequisites):** My initial paraphrase omitted the `scope` (`network=corporate-lan`); after your edit (`rounds=2`, `first_reaction="edited"`), let's confirm `F1` via `assert_fact`, log conjecture `C1`, track `Q1`, and link `D1` to all three prerequisites before choosing an option:

```text
Rolling Ledger (layer recap):
G1 [goal] Design cross-host build cache distribution
F1 [fact, supported] CI cache stays strictly inside corporate LAN (scope network=corporate-lan)
C1 [conjecture] Intranet S3-compatible store sustains 2 GB/s parallel reads
Q1 [question, open] Per-repository intranet cache quota?
D1 [decision, unchosen, blocked_by=Q1] Select intranet cache backend -> depends F1, C1, Q1
```

Command: `quine --lang en apply --file docs/examples/06-decision-prerequisites.json --actor-type ai --actor-id quine-agent`

```text
Preview: 11 operation(s) -> 12 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 11 | new_nodes (5): G1(goal), F1(fact), C1(conjecture), Q1(question), D1(decision)
  human_gated_ops (4): #2 assert_fact->F1, #7 resolve_edge->D1->depends->F1, #9 resolve_edge->D1->depends->C1, #11 resolve_edge->D1->depends->Q1
  sources:
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, record G1.", "readback": "Goal G1: accelerate cross-platform developer builds via a shared cache.", "rounds": 1}, "kind": "human_utterance", "quote": "We want faster developer builds using a shared cache across Linux and Windows."}
    - #2 assert_fact (node.created + evidence.added -> F1) [gated]: {"confirmation": {"first_reaction": "edited", "quote": "Edit: limit scope to CI build cache specifically; confirmed.", "readback": "Fact F1 (scope network=corporate-lan, firsthand sure): CI build caches must stay inside the corporate LAN with zero external SaaS uploads.", "rounds": 2}, "kind": "human_utterance", "quote": "Security policy forbids uploading artifacts outside the corporate LAN, confirmed firsthand."}
    - #3 add_node (node.created -> C1): {"kind": "derivation", "ref": "docs/en/data-model.md"}
    - #4 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, track Q1 explicitly before finalizing the decision.", "readback": "Open question Q1: determine per-repository intranet cache quota before locking in eviction/backend options.", "rounds": 1}, "kind": "human_utterance", "quote": "We haven't verified the per-repo storage quota yet."}
    - #5 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, list those three prerequisites explicitly on D1.", "readback": "Decision D1 remains unchosen while linked explicitly to prerequisite F1, unverified conjecture C1, and open question Q1.", "rounds": 1}, "kind": "human_utterance", "quote": "Hold options until we list all prerequisites for the cache backend choice."}
    - #6 link (edge.proposed -> D1->depends->F1): {"kind": "derivation"}
    - #7 resolve_edge (edge.resolved -> D1->depends->F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, list those three prerequisites explicitly on D1."}
    - #8 link (edge.proposed -> D1->depends->C1): {"kind": "derivation"}
    - #9 resolve_edge (edge.resolved -> D1->depends->C1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, list those three prerequisites explicitly on D1."}
    - #10 link (edge.proposed -> D1->depends->Q1): {"kind": "derivation"}
    - #11 resolve_edge (edge.resolved -> D1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, list those three prerequisites explicitly on D1."}
  digest: 7e9639c2e477a44a49f178082e187ec8f7b6865af99476b965fbc6a17b4533af
  To commit after human confirmation: quine apply ... --commit --expect-digest 7e9639c2e477a44a49f178082e187ec8f7b6865af99476b965fbc6a17b4533af
```

**Human:** Confirmed, list those three prerequisites explicitly on D1.
**AI:** Commits with `--expect-digest`; `D1` remains cleanly blocked and unchosen until benchmark `C1` and quota question `Q1` are resolved.

## Example 7: Hedged Wording Recorded as a Conjecture (`07-hedged-to-conjecture.json`)

> Annotation (Rules 18 & 23): Because `"I think ... should be ... remember"` is hedged/uncertain (`HEDGED_FACT` rejects logging it as a `fact`), the AI paraphrases why it belongs in `conjecture` (`C1`), writes an explicit `falsifier`, and opens an actionable follow-up question (`Q1`) to check `gateway.yaml`.

**Human:** I think the API gateway timeout should be 30 seconds, from what I remember.
**AI (hedging guard + conjecture + next check):** Words like `"I think"`, `"should be"`, and `"remember"` mark uncertainty, so I should not record a `fact`. Let's log `C1` as a `conjecture` linked to open question `Q1` so we inspect `gateway.yaml` next:

```text
Rolling Ledger (layer recap):
C1 [conjecture, blocked_by=Q1] Upstream API gateway timeout is 30 seconds in production
└─ Q1 [question, open] Exact request_timeout configured in production gateway.yaml?
```

Command: `quine --lang en apply --file docs/examples/07-hedged-to-conjecture.json --actor-type ai --actor-id quine-agent`

```text
Preview: 4 operation(s) -> 4 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 4 | new_nodes (2): C1(conjecture), Q1(question)
  human_gated_ops (1): #4 resolve_edge->C1->depends->Q1
  sources:
    - #1 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Good catch, keep it as a conjecture until we inspect gateway.yaml.", "readback": "Because you said 'I think ... should be ... remember', I recorded this as unverified conjecture C1 (falsifier: gateway config/probe != 30s) with follow-up Q1 to verify gateway.yaml.", "rounds": 1}, "kind": "human_utterance", "quote": "I think the API gateway timeout should be 30 seconds, from what I remember."}
    - #2 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "readback": "Question Q1 tracks checking production gateway.yaml for the exact request_timeout setting.", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Good catch, keep it as a conjecture until we inspect gateway.yaml."}
    - #3 link (edge.proposed -> C1->depends->Q1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Good catch, keep it as a conjecture until we inspect gateway.yaml."}
  digest: f59468cb06d93dcd39c277b803dc90a041eacad404cdc1fe30dbf94d7beb9173
  To commit after human confirmation: quine apply ... --commit --expect-digest f59468cb06d93dcd39c277b803dc90a041eacad404cdc1fe30dbf94d7beb9173
```

**Human:** Good catch, keep it as a conjecture until we inspect gateway.yaml.
**AI:** Commits `C1` and `Q1` safely without triggering `HEDGED_FACT` or fabricating certainty.

## Example 8: Hearsay-Supported Fact Prompting for Primary Documentation (`08-hearsay-ask-doc.json`)

> Annotation (Rules 20 & 23): Verbal secondhand testimony (`basis="told_by"`, `certainty="sure"`, `told_by=...`) is allowed on `assert_fact` with `scope`, derives `confidence="supported"` + `hearsay_only=true`, and emits `WARN [HEARSAY_ONLY]` prompting the AI to ask the human for a primary document or test (`Q1`).

**Human:** Our ops lead told me yesterday that staging containers definitely run Python 3.12.7.
**AI (testimony framing + hearsay prompt + preview):** Since you confirmed `"definitely"` (`certainty="sure"`) via secondhand word (`basis="told_by"`), `assert_fact` derives `F1` as `supported` with `hearsay_only=true` (`env=staging`). Let's commit `F1` alongside follow-up `Q1` requesting the staging `Dockerfile` or `python --version` check:

```text
Rolling Ledger (layer recap):
F1 [fact, supported, hearsay_only, blocked_by=Q1] Staging runs Python 3.12.7 (env=staging; told by ops lead)
└─ Q1 [question, open] Share staging Dockerfile or run `python --version` to upgrade F1 past hearsay
```

Command: `quine --lang en apply --file docs/examples/08-hearsay-ask-doc.json --actor-type ai --actor-id quine-agent`

```text
Preview: 3 operation(s) -> 4 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 3 | new_nodes (2): F1(fact), Q1(question)
  human_gated_ops (1): #1 assert_fact->F1
  sources:
    - #1 assert_fact (node.created + evidence.added -> F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, record it now and add a reminder to fetch the staging Dockerfile.", "readback": "Fact F1 (scope env=staging, basis=told_by ops lead, certainty=sure -> hearsay_only): staging runs Python 3.12.7; will surface HEARSAY_ONLY prompting for primary Dockerfile or version check.", "rounds": 1}, "kind": "human_utterance", "quote": "Our ops lead told me yesterday that staging containers definitely run Python 3.12.7."}
    - #2 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, record it now and add a reminder to fetch the staging Dockerfile."}
    - #3 link (edge.proposed -> F1->depends->Q1): {"kind": "derivation"}
  digest: d36695a5b0f970d5aa4843d5c6941086f82e6701d3bbb324e33afd86765937ce
  To commit after human confirmation: quine apply ... --commit --expect-digest d36695a5b0f970d5aa4843d5c6941086f82e6701d3bbb324e33afd86765937ce
```

**Human:** Confirmed, record it now and add a reminder to fetch the staging Dockerfile.
**AI:** Commits `F1` (`hearsay_only=true`) and `Q1`; `quine check` reminds reviewers to supply primary evidence.

## Example 9: Open Question Node Blocking a Decision Without Turning It `out` (`09-open-question-blocks.json`)

> Annotation (Rules 19 & 23): When the human answers `"I don't know / haven't tested"`, record a `kind=question` (`Q1`) linked via `confirmed depends` from `D1`. `D1` remains `validity="in"` (never falsely invalidated as `out`), surfaces `blocked_by_open_question=["Q1"]` and `WARN [OPEN_QUESTION_BLOCKS]`, and stays tracked until `answer_question` or `drop_question` runs.

**Human:** I don't know whether our self-hosted Windows runners enable Developer Mode; we haven't tested it. Link our Windows CI symlink test decision D1 as blocked by that question until we test it.
**AI (open question + blocked decision + next check):** Recording `Q1` (`open`) and `D1 -[confirmed depends]-> Q1` keeps `D1` valid (`validity="in"`) while surfacing `blocked_by_open_question: ["Q1"]` across `show`/`tree`/`check` until we test `os.symlink` on the Windows runner:

```text
Rolling Ledger (layer recap):
Q1 [question, open] Self-hosted Windows runners enable Developer Mode for symlinks?
D1 [decision, validity=in, blocked_by=Q1] Decide Windows CI symlink test requirement -> next: test os.symlink on runner
```

Command: `quine --lang en apply --file docs/examples/09-open-question-blocks.json --actor-type ai --actor-id quine-agent`

```text
Preview: 4 operation(s) -> 4 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 4 | new_nodes (2): Q1(question), D1(decision)
  human_gated_ops (1): #4 resolve_edge->D1->depends->Q1
  sources:
    - #1 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, record Q1 as an open question.", "readback": "Open question Q1: whether self-hosted Windows CI runners enable Developer Mode for unprivileged symlinks (unknown/untested).", "rounds": 1}, "kind": "human_utterance", "quote": "I don't know whether our self-hosted Windows runners enable Developer Mode; we haven't tested it."}
    - #2 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, commit D1 blocked by Q1 and next we run python os.symlink on the Windows runner.", "readback": "Decision D1 tracks the Windows CI symlink policy and depends on open question Q1 (stays valid/in while surfacing OPEN_QUESTION_BLOCKS).", "rounds": 1}, "kind": "human_utterance", "quote": "Link our Windows CI symlink test decision D1 as blocked by that question until we test it."}
    - #3 link (edge.proposed -> D1->depends->Q1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> D1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, commit D1 blocked by Q1 and next we run python os.symlink on the Windows runner."}
  digest: b6e66a9c88b170a14ad9cb47e2139af33e1b75fcb26db78ed4174eb5082dba6c
  To commit after human confirmation: quine apply ... --commit --expect-digest b6e66a9c88b170a14ad9cb47e2139af33e1b75fcb26db78ed4174eb5082dba6c
```

**Human:** Confirmed, commit D1 blocked by Q1 and next we run python os.symlink on the Windows runner.
**AI:** Commits `Q1` and `D1`; once the test runs and yields a `fact` `F#`, `answer_question` resolves `Q1` cleanly and triggers `needs_review` on `D1`.
