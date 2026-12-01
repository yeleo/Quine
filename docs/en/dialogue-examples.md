# Quine Annotated Dialogue Examples

These nine dialogues demonstrate the Quine collaboration workflow (`quine apply` paraphrase & confirm -> preview -> explicit human confirmation -> `--commit --expect-digest`), compact `<= 10`-line rolling ledgers per layer, fact-grounding gates (`source.confirmation`, `assert_fact`, hedging -> `conjecture`, `hearsay_only`, `basis="told_by"` speaker certainty, and open `question` nodes), and honest epistemic boundaries. Each section pairs a runnable English operations file `docs/examples/<nn>-<name>.en.json` with its live `quine --lang en apply` preview output (no `--commit`).

> Rule on node IDs in human quotes (examples only): In these annotated examples, human utterances (`source.quote` and `confirmation.quote`) never contain system-assigned node IDs (`G1`, `F1`, `D1`, `C1`, `Q1`, etc.); the human refers to items in natural language (e.g., "the security policy", "that quota question"), while node IDs appear only in the AI's `readback` and rolling ledger. Why: in real dialogue, humans do not spontaneously speak internal node IDs—examples whose "human quotes" cite raw IDs usually indicate the AI drafted the human's lines for them. This rule applies **only to examples**; in real store logs, it is completely normal for a human replying to AI-numbered items to cite those IDs, and tools must not reject or warn on IDs in real human quotes.
>
> Rule on `same_as_quote`: `same_as_quote=true` is used **only** for a human's direct reply to options explicitly listed by the AI (for example, choosing `Option A` over `Option B` in Example 1). All other human-gated operations (`resolve_edge`, `assert_fact`, `question.answered`, etc.) carry dedicated `readback` and content-matched `confirmation.quote` fields; never reuse a confirmation quote across unrelated operations.

## Example 1: New Project — Starting from the Root Goal (`01-new-project.en.json`)

> Annotation: Start from the root goal before picking implementation options, restate the graph in `<= 10` lines, and record dedicated `source.confirmation` for every gated item. Here `same_as_quote=true` is used strictly on `define_option` (`#3`, `#4`) because the human directly answered the AI's `Option A` / `Option B` list, whereas `resolve_edge` (`#6` `D1->supports->G1`) has its own separate read-back and confirmation.

**Human:** I want a local-first Python CLI task tracker with zero third-party dependencies, storing tasks in a local JSON file. How should we parse CLI arguments without third-party libraries?
**AI (paraphrases & lists options):** Let's confirm root goal `G1` ("build a local-first Python CLI task tracker using stdlib only and local JSON file storage") and decision `D1` ("CLI argument parsing"). For `D1`, I list two options: **Option A (recommended):** Python stdlib `argparse` with subparsers; **Option B:** manual `sys.argv` parsing. Also confirm whether `D1` should be linked as supporting `G1`.
**Human:**
- For `G1`: Yes, that root goal is accurate.
- For `D1`: Confirmed, log the CLI argument parsing decision.
- For `D1` options: Option A: use stdlib argparse, and reject Option B (manual sys.argv).
- For `D1 -> supports -> G1`: Yes, link the CLI parsing decision as supporting the root goal. Confirmed, link the CLI parsing choice to the root goal.

**AI (rolling ledger + preview):**

```text
Rolling Ledger (layer recap):
G1 [goal] Local-first stdlib Python CLI tracker
└─ D1 [decision] CLI parsing strategy -> chosen: argparse; rejected: manual_argv
   edge (confirmed): D1 -[supports]-> G1
```

Command: `quine --lang en apply --file docs/examples/01-new-project.en.json --actor-type ai --actor-id quine-agent`

```text
Preview: 6 operation(s) -> 6 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 6 | new_nodes (2): G1(goal), D1(decision)
  human_gated_ops (3): #3 define_option->D1, #4 define_option->D1, #6 resolve_edge->D1->supports->G1
  sources:
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, that root goal is accurate.", "readback": "Root goal G1: build a local-first Python CLI task tracker using stdlib only and local JSON file storage.", "rounds": 1}, "kind": "human_utterance", "quote": "I want a local-first Python CLI task tracker with zero third-party dependencies, storing tasks in a local JSON file."}
    - #2 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, log the CLI argument parsing decision.", "readback": "Open decision D1 on CLI argument parsing (single selection, revisit if subcommands exceed 15 or require shell completion plugins).", "rounds": 1}, "kind": "human_utterance", "quote": "How should we parse CLI arguments without third-party libraries?"}
    - #3 define_option (option.defined -> D1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "readback": "Option A (chosen): Python stdlib argparse with subparsers; Option B (rejected): manual sys.argv parsing.", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Option A: use stdlib argparse, and reject Option B (manual sys.argv)."}
    - #4 define_option (option.defined -> D1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "readback": "Reject Option B (manual sys.argv parsing) because stdlib argparse handles help output, choices, and exit codes cleanly.", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Option A: use stdlib argparse, and reject Option B (manual sys.argv)."}
    - #5 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #6 resolve_edge (edge.resolved -> D1->supports->G1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, link the CLI parsing choice to the root goal.", "readback": "Confirm edge D1 -[supports]-> G1: CLI parsing decision D1 (stdlib argparse) directly supports root goal G1.", "rounds": 1}, "kind": "human_utterance", "quote": "Yes, link the CLI parsing decision as supporting the root goal."}
  digest: 8ff9cbfd5c038bc3c8ed861a669b8f30096cdc135a8ab550a7836313e71e8677
  To commit after human confirmation: quine apply ... --commit --expect-digest 8ff9cbfd5c038bc3c8ed861a669b8f30096cdc135a8ab550a7836313e71e8677
```

**Human:** Confirmed, commit this preview digest.
**AI:** Passes `--commit --expect-digest` with the exact preview digest above.

## Example 2: Existing Project — Read-Only Inventory (`02-existing-inventory.en.json`)

> Annotation: Inspect an existing repo read-only first; mark unconfirmed code inferences as `conjecture` (`proposed` edge) rather than fabricated `fact`s, and record `source.confirmation` on the confirmed goal.

**Human:** Inventory what we already have in this repo before editing anything.
**AI (read-only audit + paraphrase):** I inspected `pyproject.toml` read-only (`quine check` / `quine tree` if initialized) and have not touched source files. Read-back for `G1`: perform a read-only inventory of the existing codebase before proposing any edits (plus candidate conjecture `C1` with a `proposed` link).
**Human:** Yes, record that goal first.
**AI (rolling ledger + preview):**

```text
Rolling Ledger (layer recap):
G1 [goal] Audit existing legacy service codebase before refactoring
└─ C1 [conjecture] Config implies max_workers <= 8 (needs verification)
   edge (proposed): C1 -[supports]-> G1
```

Command: `quine --lang en apply --file docs/examples/02-existing-inventory.en.json --actor-type ai --actor-id quine-agent`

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

**AI:** Commits with `--expect-digest` after approval.

## Example 3: Catching a Contradiction (`03-catch-contradiction.en.json`)

> Annotation: When a new item conflicts with an existing universal `fact` (`scope_universal=true`), surface a `contradicts` edge with its own dedicated `readback` and `confirmation.quote` (never `same_as_quote`, as this is an edge resolution rather than an option list) so `quine check` / `quine impact` keep the conflict visible until resolved.

**Human:** Constraint confirmed: the tool must run completely offline with zero outbound network calls. Earlier draft also mentioned an hourly HTTPS heartbeat.
**AI (paraphrases nodes & conflict edge):** I read back `F1` (strictly offline, zero outbound calls), `C1` (earlier draft hourly HTTPS heartbeat), and the conflict link `C1 -[contradicts]-> F1` so `quine check` surfaces the contradiction until `C1` is deprecated or revised.
**Human:**
- For `F1`: Yes, that universal offline rule is exact.
- For `C1`: Yes, record that earlier heartbeat item as a conjecture.
- For `C1 -> contradicts -> F1`: Record the contradiction between the strictly offline rule and the telemetry heartbeat. Yes, confirm that the heartbeat item contradicts the offline rule.

**AI (rolling ledger + preview):**

```text
Rolling Ledger (layer recap):
F1 [fact, scope_universal] Offline-only execution, zero outbound network calls
C1 [conjecture] Hourly HTTPS telemetry heartbeat
!! edge (confirmed): C1 -[contradicts]-> F1 -> quine check surfaces conflict
```

Command: `quine --lang en apply --file docs/examples/03-catch-contradiction.en.json --actor-type ai --actor-id quine-agent`

```text
Preview: 4 operation(s) -> 4 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 4 | new_nodes (2): F1(fact), C1(conjecture)
  human_gated_ops (1): #4 resolve_edge->C1->contradicts->F1
  sources:
    - #1 add_node (node.created -> F1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, that universal offline rule is exact.", "readback": "Confirmed universal fact F1: the tool must run strictly offline with zero outbound network calls.", "rounds": 1}, "kind": "human_utterance", "quote": "Constraint confirmed: the tool must run completely offline with zero outbound network calls."}
    - #2 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, record that earlier heartbeat item as a conjecture.", "readback": "Open conjecture C1: the earlier draft proposed an hourly HTTPS heartbeat to a telemetry server.", "rounds": 1}, "kind": "human_utterance", "quote": "Earlier draft also mentioned an hourly HTTPS heartbeat."}
    - #3 link (edge.proposed -> C1->contradicts->F1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->contradicts->F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, confirm that the heartbeat item contradicts the offline rule.", "readback": "Confirm contradicts edge C1 -[contradicts]-> F1 so quine check keeps surfacing the conflict until C1 is resolved or deprecated.", "rounds": 1}, "kind": "human_utterance", "quote": "Record the contradiction between the strictly offline rule and the telemetry heartbeat."}
  digest: 17e71d6a11ddd9159b3aa939fdc62124a4c7f67bcdf4f076b008a017b1b956f1
  To commit after human confirmation: quine apply ... --commit --expect-digest 17e71d6a11ddd9159b3aa939fdc62124a4c7f67bcdf4f076b008a017b1b956f1
```

**AI:** Commits with `--expect-digest`, then asks whether to deprecate `C1` so the graph stays conflict-free.

## Example 4: "Needs Investigation" and Budget Exhausted (`04-investigate-budget-exhausted.en.json`)

> Annotation: Never fabricate proof or promote `conjecture` when investigation hits a search budget limit; record explicit `record_search` (`method` + `query`, self-attested), an open `defeater`, and a concrete next check (`Rule 23`).

**Human:** Check whether Windows CI needs special privileges for the symlink test, and stop after 2 searches.
**AI (honest budget report + paraphrase):** Search budget (2 checks) exhausted offline without verified Windows-CI runner confirmation. Read-back for `C1`: unprivileged Windows symlinks require special privilege or Developer Mode (capped at 2 searches), alongside `record_search` and open defeater `DF1`.
**Human:** Yes, log that conjecture and investigate within 2 searches.
**AI (rolling ledger + preview):**

```text
Rolling Ledger (layer recap):
C1 [conjecture] Windows user-mode symlink requires privilege or Dev Mode
├─ search: "WinError 1314 symlink unprivileged Windows" (none_found, self-attested)
└─ DF1 [open] Developer Mode / GitHub runner behavior untested -> investigate next
```

Command: `quine --lang en apply --file docs/examples/04-investigate-budget-exhausted.en.json --actor-type ai --actor-id quine-agent`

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

**AI:** Commits with `--expect-digest` without claiming verification.

## Example 5: Delegated Decision (`05-delegated-decision.en.json`)

> Annotation: When the human explicitly says "you decide" on a design choice (not `"whatever"` ambiguity on a fact), record `source.kind="delegated"` (`quote` + `rationale`) **only** on decision nodes/options/decision-sourced edges; `delegated` is shown in views without triggering `needs_review`.

**Human:** Help organize the CLI write safety design. You decide how the preview digest guarantees what I review is what gets committed.
**AI (paraphrases root goal & notes delegation):** Read-back for `G1`: design and organize the belief store CLI write safety workflow. Since you explicitly delegated the digest mechanism (`D1` only, no facts delegated), I propose canonical JSON SHA-256 under `source.kind="delegated"`.
**Human:** Yes, that goal is right. Proceed with the delegated decision preview.
**AI (rolling ledger + preview):**

```text
Rolling Ledger (layer recap):
G1 [goal] Organize belief store CLI write safety workflow
└─ D1 [decision, delegated] Preview-confirm digest algorithm
   └─ chosen: sha256_canonical_json (reaffirm later clears delegated badge)
```

Command: `quine --lang en apply --file docs/examples/05-delegated-decision.en.json --actor-type ai --actor-id quine-agent`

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

## Example 6: Listing Decision Prerequisites Upfront (`06-decision-prerequisites.en.json`)

> Annotation (Rule 22): Before picking options on a new `decision`, list and confirm its upstream `fact` (`assert_fact` with `scope`, `basis`, `certainty`, plus `first_reaction: "edited"` when read-back catches a scope nuance), unverified `conjecture`, and open `question` prerequisites explicitly. Every `resolve_edge` (`#7`, `#9`, `#11`) carries its own dedicated read-back and confirmation quote (never reusing `D1`'s creation quote or `same_as_quote`).

**Human:** We want faster developer builds using a shared cache across Linux and Windows. Security policy forbids uploading artifacts outside the corporate LAN, confirmed firsthand. We haven't verified the per-repo storage quota yet. Hold options until we list all prerequisites for the cache backend choice.
**AI (paraphrase catches scope nuance & confirms each prerequisite):** My initial paraphrase of `F1` omitted the `scope` (`network=corporate-lan`); after your edit (`rounds=2`, `first_reaction="edited"`), let's confirm `G1`, `F1`, `Q1`, `D1`, and each of the three prerequisite dependency links (`D1->depends->F1`, `D1->depends->C1`, `D1->depends->Q1`) individually:
**Human:**
- `G1`: Confirmed, record the shared build cache goal.
- `F1` (edited scope): Edit: limit scope to CI build cache specifically; confirmed.
- `Q1`: Yes, track that per-repo quota question explicitly before finalizing options.
- `D1`: Confirmed, record the cache backend decision without picking an option yet.
- `D1 -> F1`: Confirm the cache backend choice depends on the corporate-LAN security policy. Confirmed, the cache backend choice depends on that security policy.
- `D1 -> C1`: Confirm the cache backend choice depends on the 2 GB/s throughput conjecture. Confirmed, the cache backend choice depends on the throughput conjecture.
- `D1 -> Q1`: Confirm the cache backend choice depends on that open quota question. Confirmed, the cache backend choice depends on the open quota question.

**AI (rolling ledger + preview):**

```text
Rolling Ledger (layer recap):
G1 [goal] Design cross-host build cache distribution
F1 [fact, supported] CI cache stays strictly inside corporate LAN (scope network=corporate-lan)
C1 [conjecture] Intranet S3-compatible store sustains 2 GB/s parallel reads
Q1 [question, open] Per-repository intranet cache quota?
D1 [decision, unchosen, blocked_by=Q1] Select intranet cache backend -> depends F1, C1, Q1
```

Command: `quine --lang en apply --file docs/examples/06-decision-prerequisites.en.json --actor-type ai --actor-id quine-agent`

```text
Preview: 11 operation(s) -> 12 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 11 | new_nodes (5): G1(goal), F1(fact), C1(conjecture), Q1(question), D1(decision)
  human_gated_ops (4): #2 assert_fact->F1, #7 resolve_edge->D1->depends->F1, #9 resolve_edge->D1->depends->C1, #11 resolve_edge->D1->depends->Q1
  sources:
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, record the shared build cache goal.", "readback": "Goal G1: accelerate cross-platform developer builds via a shared cache.", "rounds": 1}, "kind": "human_utterance", "quote": "We want faster developer builds using a shared cache across Linux and Windows."}
    - #2 assert_fact (node.created + evidence.added -> F1) [gated]: {"confirmation": {"first_reaction": "edited", "quote": "Edit: limit scope to CI build cache specifically; confirmed.", "readback": "Fact F1 (scope network=corporate-lan, firsthand sure): CI build caches must stay inside the corporate LAN with zero external SaaS uploads.", "rounds": 2}, "kind": "human_utterance", "quote": "Security policy forbids uploading artifacts outside the corporate LAN, confirmed firsthand."}
    - #3 add_node (node.created -> C1): {"kind": "derivation", "ref": "docs/en/data-model.md"}
    - #4 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, track that per-repo quota question explicitly before finalizing options.", "readback": "Open question Q1: determine per-repository intranet cache quota before locking in eviction/backend options.", "rounds": 1}, "kind": "human_utterance", "quote": "We haven't verified the per-repo storage quota yet."}
    - #5 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, record the cache backend decision without picking an option yet.", "readback": "Decision D1 remains unchosen while we wire its three prerequisites: F1, C1, and Q1.", "rounds": 1}, "kind": "human_utterance", "quote": "Hold options until we list all prerequisites for the cache backend choice."}
    - #6 link (edge.proposed -> D1->depends->F1): {"kind": "derivation"}
    - #7 resolve_edge (edge.resolved -> D1->depends->F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, the cache backend choice depends on that security policy.", "readback": "Confirm edge D1 -[depends]-> F1: intranet cache choice D1 must satisfy LAN-only security fact F1.", "rounds": 1}, "kind": "human_utterance", "quote": "Confirm the cache backend choice depends on the corporate-LAN security policy."}
    - #8 link (edge.proposed -> D1->depends->C1): {"kind": "derivation"}
    - #9 resolve_edge (edge.resolved -> D1->depends->C1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, the cache backend choice depends on the throughput conjecture.", "readback": "Confirm edge D1 -[depends]-> C1: backend sizing in D1 depends on unverified 2 GB/s throughput conjecture C1.", "rounds": 1}, "kind": "human_utterance", "quote": "Confirm the cache backend choice depends on the 2 GB/s throughput conjecture."}
    - #10 link (edge.proposed -> D1->depends->Q1): {"kind": "derivation"}
    - #11 resolve_edge (edge.resolved -> D1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, the cache backend choice depends on the open quota question.", "readback": "Confirm edge D1 -[depends]-> Q1: finalizing D1 options is blocked by open per-repo quota question Q1.", "rounds": 1}, "kind": "human_utterance", "quote": "Confirm the cache backend choice depends on that open quota question."}
  digest: 48df5832060ff7018af48e1a431e5fdd1e2b9b8226748e96634444517b5dbe86
  To commit after human confirmation: quine apply ... --commit --expect-digest 48df5832060ff7018af48e1a431e5fdd1e2b9b8226748e96634444517b5dbe86
```

**AI:** Commits with `--expect-digest`; `D1` remains cleanly blocked and unchosen until benchmark `C1` and quota question `Q1` are resolved.

## Example 7: Hedged Wording Recorded as a Conjecture (`07-hedged-to-conjecture.en.json`)

> Annotation (Rules 18 & 23): Because `"I think ... should be ... remember"` is hedged/uncertain (`HEDGED_FACT` rejects logging it as a `fact`), the AI paraphrases why it belongs in `conjecture` (`C1`), opens follow-up `Q1` to inspect `gateway.yaml`, and obtains dedicated confirmations for `C1`, `Q1`, and `C1 -> depends -> Q1` (no quote reuse, no `same_as_quote`).

**Human:** I think the API gateway timeout should be 30 seconds, from what I remember.
**AI (hedging guard + read-back):** Words like `"I think"`, `"should be"`, and `"remember"` mark uncertainty, so I should not record a `fact`. Let's confirm recording `C1` as a `conjecture` (`falsifier`: gateway config/probe != 30s), adding open question `Q1` to inspect `gateway.yaml`, and linking `C1 -> depends -> Q1`.
**Human:**
- `C1`: Good catch, record the 30s timeout claim as a conjecture.
- `Q1`: Also log an open question to check the exact request_timeout in gateway.yaml. Confirmed, log that question to check gateway.yaml.
- `C1 -> Q1`: Link the timeout conjecture as depending on that config check until we inspect gateway.yaml. Confirmed, the timeout conjecture depends on checking gateway.yaml.

**AI (rolling ledger + preview):**

```text
Rolling Ledger (layer recap):
C1 [conjecture, blocked_by=Q1] Upstream API gateway timeout is 30 seconds in production
└─ Q1 [question, open] Exact request_timeout configured in production gateway.yaml?
```

Command: `quine --lang en apply --file docs/examples/07-hedged-to-conjecture.en.json --actor-type ai --actor-id quine-agent`

```text
Preview: 4 operation(s) -> 4 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 4 | new_nodes (2): C1(conjecture), Q1(question)
  human_gated_ops (1): #4 resolve_edge->C1->depends->Q1
  sources:
    - #1 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Good catch, record the 30s timeout claim as a conjecture.", "readback": "Because you said 'I think ... should be ... remember', I recorded this as unverified conjecture C1 (falsifier: gateway config/probe != 30s).", "rounds": 1}, "kind": "human_utterance", "quote": "I think the API gateway timeout should be 30 seconds, from what I remember."}
    - #2 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, log that question to check gateway.yaml.", "readback": "Open question Q1: inspect production gateway.yaml to find the exact request_timeout setting.", "rounds": 1}, "kind": "human_utterance", "quote": "Also log an open question to check the exact request_timeout in gateway.yaml."}
    - #3 link (edge.proposed -> C1->depends->Q1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, the timeout conjecture depends on checking gateway.yaml.", "readback": "Confirm edge C1 -[depends]-> Q1: conjecture C1 relies on resolving gateway.yaml timeout question Q1.", "rounds": 1}, "kind": "human_utterance", "quote": "Link the timeout conjecture as depending on that config check until we inspect gateway.yaml."}
  digest: 961d5a17d6d6a2187212d9a82b7364cd738a9e67fcf5b1bf57edab9ac647240e
  To commit after human confirmation: quine apply ... --commit --expect-digest 961d5a17d6d6a2187212d9a82b7364cd738a9e67fcf5b1bf57edab9ac647240e
```

**AI:** Commits `C1`, `Q1`, and `C1 -> depends -> Q1` safely without triggering `HEDGED_FACT` or fabricating certainty.

## Example 8: Hearsay-Supported Fact Requiring Speaker Certainty & Primary Documentation (`08-hearsay-ask-doc.en.json`)

> Annotation (Rules 20 & 23 + `told_by` certainty attribution): When `basis="told_by"`, certainty words inside `source.quote` (such as `"definitely"`) may belong to the quoted person rather than the speaker and are **not** counted by the core validator (`TOLD_BY_NEEDS_OWN_CERTAINTY`). The speaker must explicitly confirm their own certainty inside `source.confirmation.quote` after read-back, and `Q1` receives its own separate confirmation.

**Human:** Our ops lead told me yesterday that staging containers definitely run Python 3.12.7.
**AI (testimony framing + speaker-certainty check):** Because `"definitely"` appeared in your report of what the ops lead said (`basis="told_by"`), please confirm in your own reply whether *you* are sure before we record `certainty="sure"` on `F1` (`env=staging`, `hearsay_only=true`), and confirm adding `Q1` for the staging `Dockerfile` or `python --version` check.
**Human:**
- `F1`: Yes, I'm sure he confirmed 3.12.7 directly — record this staging Python version claim as hearsay_only.
- `Q1`: Also add a follow-up question to fetch the staging Dockerfile or run python --version. Confirmed, add that follow-up question for the staging Dockerfile check.

**AI (rolling ledger + preview):**

```text
Rolling Ledger (layer recap):
F1 [fact, supported, hearsay_only, blocked_by=Q1] Staging runs Python 3.12.7 (env=staging; told by ops lead)
└─ Q1 [question, open] Share staging Dockerfile or run `python --version` to upgrade F1 past hearsay
```

Command: `quine --lang en apply --file docs/examples/08-hearsay-ask-doc.en.json --actor-type ai --actor-id quine-agent`

```text
Preview: 3 operation(s) -> 4 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 3 | new_nodes (2): F1(fact), Q1(question)
  human_gated_ops (1): #1 assert_fact->F1
  sources:
    - #1 assert_fact (node.created + evidence.added -> F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, I'm sure he confirmed 3.12.7 directly — record this staging Python version claim as hearsay_only.", "readback": "Fact F1 (scope env=staging, basis=told_by ops lead -> hearsay_only): staging runs Python 3.12.7. Since 'definitely' was reported from the ops lead, please confirm whether you yourself are sure before we record certainty='sure'.", "rounds": 1}, "kind": "human_utterance", "quote": "Our ops lead told me yesterday that staging containers definitely run Python 3.12.7."}
    - #2 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, add that follow-up question for the staging Dockerfile check.", "readback": "Open question Q1: obtain the staging Dockerfile or run python --version in staging to upgrade F1 beyond hearsay_only.", "rounds": 1}, "kind": "human_utterance", "quote": "Also add a follow-up question to fetch the staging Dockerfile or run python --version."}
    - #3 link (edge.proposed -> F1->depends->Q1): {"kind": "derivation"}
  digest: 1c6c100b79e6903339194d955b455062630def76fe0543afcdae6dae213745e4
  To commit after human confirmation: quine apply ... --commit --expect-digest 1c6c100b79e6903339194d955b455062630def76fe0543afcdae6dae213745e4
```

**AI:** Commits `F1` (`hearsay_only=true`) and `Q1`; `quine check` reminds reviewers to supply primary evidence.

## Example 9: Open Question Node Blocking a Decision Without Turning It `out` (`09-open-question-blocks.en.json`)

> Annotation (Rules 19 & 23): When the human answers `"I don't know / haven't tested"`, record a `kind=question` (`Q1`) linked via `confirmed depends` from `D1`. `D1` remains `validity="in"` (never falsely invalidated as `out`), surfaces `blocked_by_open_question=["Q1"]` and `WARN [OPEN_QUESTION_BLOCKS]`, and carries dedicated read-backs and confirmations for `Q1`, `D1`, and `D1 -> depends -> Q1` separately.

**Human:** I don't know whether our self-hosted Windows runners enable Developer Mode; we haven't tested it.
**AI (paraphrases Q1, D1, and blocking edge):** Read-back: `Q1` tracks whether self-hosted Windows runners enable Developer Mode; `D1` tracks the Windows CI symlink permission policy; and `D1 -[depends]-> Q1` keeps `D1` `validity="in"` while blocked until we test `os.symlink` on the Windows runner.
**Human:**
- `Q1`: Yes, record that Developer Mode gap as an open question.
- `D1`: Create a decision for the Windows CI symlink test requirement. Confirmed, record the Windows CI symlink test decision.
- `D1 -> Q1`: Link our Windows CI symlink test decision as blocked by that Developer Mode question until we test os.symlink on the runner. Confirmed, the symlink test decision depends on that runner check until we run os.symlink on the Windows runner.

**AI (rolling ledger + preview):**

```text
Rolling Ledger (layer recap):
Q1 [question, open] Self-hosted Windows runners enable Developer Mode for symlinks?
D1 [decision, validity=in, blocked_by=Q1] Decide Windows CI symlink test requirement -> next: test os.symlink on runner
```

Command: `quine --lang en apply --file docs/examples/09-open-question-blocks.en.json --actor-type ai --actor-id quine-agent`

```text
Preview: 4 operation(s) -> 4 event(s), 0 files written
  actor: {"id": "quine-agent", "type": "ai"}
  ops: 4 | new_nodes (2): Q1(question), D1(decision)
  human_gated_ops (1): #4 resolve_edge->D1->depends->Q1
  sources:
    - #1 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, record that Developer Mode gap as an open question.", "readback": "Open question Q1: whether self-hosted Windows CI runners enable Developer Mode for unprivileged symlinks (unknown/untested).", "rounds": 1}, "kind": "human_utterance", "quote": "I don't know whether our self-hosted Windows runners enable Developer Mode; we haven't tested it."}
    - #2 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, record the Windows CI symlink test decision.", "readback": "Decision D1: decide the Windows CI symlink permission test requirement (remains valid/in while awaiting runner audit).", "rounds": 1}, "kind": "human_utterance", "quote": "Create a decision for the Windows CI symlink test requirement."}
    - #3 link (edge.proposed -> D1->depends->Q1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> D1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, the symlink test decision depends on that runner check until we run os.symlink on the Windows runner.", "readback": "Confirm edge D1 -[depends]-> Q1: decision D1 stays valid/in while blocked by open question Q1 until os.symlink is tested on the Windows runner.", "rounds": 1}, "kind": "human_utterance", "quote": "Link our Windows CI symlink test decision as blocked by that Developer Mode question until we test os.symlink on the runner."}
  digest: 4e0ed48d8d2c3079f576f12cbed69e6896db09565737b6ac15ffdcf66ab170f7
  To commit after human confirmation: quine apply ... --commit --expect-digest 4e0ed48d8d2c3079f576f12cbed69e6896db09565737b6ac15ffdcf66ab170f7
```

**AI:** Commits `Q1` and `D1`; once the test runs and yields a `fact` `F#`, `answer_question` resolves `Q1` cleanly and triggers `needs_review` on `D1`.
