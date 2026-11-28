# Quine Annotated Dialogue Examples

These five dialogues demonstrate the Quine collaboration workflow (`quine apply` preview -> explicit human confirmation -> `--commit --expect-digest`), compact `<= 10`-line rolling ledgers per layer, and honest epistemic boundaries. Each section pairs a runnable operations file under `docs/examples/*.json` with its real `quine --lang en apply` preview output (no `--commit`).

## Example 1: New Project — Starting from the Root Goal (`01-new-project.json`)

> Annotation: Start from the root goal before picking implementation options, restate the graph in `<= 10` lines, preview first, and commit only after confirmation.

**Human:** I want a local-first Python CLI task tracker with zero third-party dependencies, storing tasks in a local JSON file. How should we parse CLI arguments?
**AI (proposes & previews):** Stdlib `argparse` avoids external dependencies while handling subparsers cleanly. Here is the rolling ledger and preview:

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
    - #1 add_node (node.created -> G1): {"kind": "human_utterance", "quote": "I want a local-first Python CLI task tracker with zero third-party dependencies, storing tasks in a local JSON file."}
    - #2 add_node (node.created -> D1): {"kind": "human_utterance", "quote": "How should we parse CLI arguments without third-party libraries?"}
    - #3 define_option (option.defined -> D1) [gated]: {"kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
    - #4 define_option (option.defined -> D1) [gated]: {"kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
    - #5 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #6 resolve_edge (edge.resolved -> D1->supports->G1) [gated]: {"kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
  digest: 85e96f331c101d553034e688651e63f72625ad1e9750cae203d04f3aeef87bfe
  To commit after human confirmation: quine apply ... --commit --expect-digest 85e96f331c101d553034e688651e63f72625ad1e9750cae203d04f3aeef87bfe
```

**Human:** Confirmed, use stdlib argparse.
**AI:** Passes `--commit --expect-digest` with the exact preview digest above.

## Example 2: Existing Project — Read-Only Inventory (`02-existing-inventory.json`)

> Annotation: Inspect an existing repo read-only first; mark unconfirmed code inferences as `conjecture` (`proposed` edge) rather than fabricated `fact`s.

**Human:** Inventory what we already have in this repo before editing anything.
**AI (read-only audit + preview):** I inspected `pyproject.toml` read-only (`quine check` / `quine tree` if initialized) and have not touched source files. Let's record `G1` plus unverified conjecture `C1` (`proposed` link) as a baseline:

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
    - #1 add_node (node.created -> G1): {"kind": "human_utterance", "quote": "Inventory what we already have in this repo before editing anything."}
    - #2 add_node (node.created -> C1): {"kind": "derivation", "ref": "pyproject.toml"}
    - #3 link (edge.proposed -> C1->supports->G1): {"kind": "derivation"}
  digest: f2f964bb7db0ed7284d8468bf5966c965f0df4a1febffe7968acf9cd69c0e685
  To commit after human confirmation: quine apply ... --commit --expect-digest f2f964bb7db0ed7284d8468bf5966c965f0df4a1febffe7968acf9cd69c0e685
```

**Human:** Yes, save that baseline inventory and let's verify `max_workers` next.
**AI:** Commits with `--expect-digest` after approval.

## Example 3: Catching a Contradiction (`03-catch-contradiction.json`)

> Annotation: When a new requirement conflicts with an existing `fact`, surface a `contradicts` edge explicitly and ask the human how to resolve it (`quine impact` / `quine check`).

**Human:** Constraint confirmed: the tool must run completely offline with zero outbound network calls. Earlier draft also mentioned an hourly HTTPS heartbeat.
**AI (flags conflict + previews):** An hourly HTTPS heartbeat directly contradicts the offline-only fact `F1`. Recording confirmed `contradicts` keeps conflict warnings visible until resolved:

```text
Rolling Ledger (layer recap):
F1 [fact] Offline-only execution, zero outbound network calls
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
    - #1 add_node (node.created -> F1): {"kind": "human_utterance", "quote": "Constraint confirmed: the tool must run completely offline with zero outbound network calls."}
    - #2 add_node (node.created -> C1): {"kind": "human_utterance", "quote": "Earlier draft also mentioned an hourly HTTPS heartbeat."}
    - #3 link (edge.proposed -> C1->contradicts->F1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->contradicts->F1) [gated]: {"kind": "human_utterance", "quote": "Yes, record that contradiction between offline-only and the telemetry heartbeat."}
  digest: e4443d655cb883216a3d5781cda25fd8a2fad244836111737144a0fcf761f7f0
  To commit after human confirmation: quine apply ... --commit --expect-digest e4443d655cb883216a3d5781cda25fd8a2fad244836111737144a0fcf761f7f0
```

**Human:** Yes, record that contradiction between offline-only and the telemetry heartbeat.
**AI:** Commits with `--expect-digest`, then asks whether to deprecate `C1` so the graph stays conflict-free.

## Example 4: "Needs Investigation" and Budget Exhausted (`04-investigate-budget-exhausted.json`)

> Annotation: Never fabricate proof or promote `conjecture` when investigation hits a search budget limit; record explicit `record_search` (`method` + `query`, self-attested) and an open `defeater`.

**Human:** Check whether Windows CI needs special privileges for the symlink test, and stop after 2 searches.
**AI (honest budget report + preview):** Search budget (2 checks) exhausted offline without verified Windows-CI runner confirmation. I keep `C1` as `conjecture`, log `record_search`, and raise open defeater `DF1`:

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
    - #1 add_node (node.created -> C1): {"kind": "human_utterance", "quote": "Check whether Windows CI needs special privileges for the symlink test, and stop after 2 searches."}
    - #2 record_search (search.recorded -> C1): {"kind": "derivation"}
    - #3 raise_defeater (defeater.raised -> C1): {"kind": "derivation"}
  digest: f4a1227e44f678b68451d085960493cadaa61cbebe51f01596f50e3efbcf9143
  To commit after human confirmation: quine apply ... --commit --expect-digest f4a1227e44f678b68451d085960493cadaa61cbebe51f01596f50e3efbcf9143
```

**Human:** Understood, commit the open conjecture and search record as-is.
**AI:** Commits with `--expect-digest` without claiming verification.

## Example 5: Delegated Decision (`05-delegated-decision.json`)

> Annotation: When the human explicitly says "you decide" on a design choice (not `"whatever"` ambiguity on a fact), record `source.kind="delegated"` (`quote` + `rationale`) **only** on decision nodes/options/decision-sourced edges; `delegated` is shown in views without triggering `needs_review`.

**Human:** Help organize the CLI write safety design. You decide how the preview digest guarantees what I review is what gets committed.
**AI (delegated decision + preview):** Since you explicitly delegated this technical choice (decision only, no facts delegated), I recommend canonical JSON SHA-256 and preview it first:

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
    - #1 add_node (node.created -> G1): {"kind": "human_utterance", "quote": "Help organize the CLI write safety design."}
    - #2 add_node (node.created -> D1) [delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "SHA-256 over canonicalized JSON (resolved ops + actor) using stdlib hashlib is deterministic and zero-dependency."}
    - #3 define_option (option.defined -> D1) [gated, delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "Matches Quine's existing SHA-256 digest conventions and avoids external crypto libraries."}
    - #4 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #5 resolve_edge (edge.resolved -> D1->supports->G1) [gated, delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "D1 directly implements the write safety requirement of G1."}
  digest: f9b1cdebea9f09554cc7fe3c967b44e2a5922e43328395849ce7ec921af0efe3
  To commit after human confirmation: quine apply ... --commit --expect-digest f9b1cdebea9f09554cc7fe3c967b44e2a5922e43328395849ce7ec921af0efe3
```

**Human:** Confirmed, commit the delegated decision.
**AI:** Commits with `--expect-digest`; later `quine apply` `reaffirm` with `human_utterance` clears the `delegated` marker whenever reviewed.
