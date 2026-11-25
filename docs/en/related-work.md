# Related Work and Project Comparison

This document surveys the related repositories, tools, and naming-collision projects referenced in [README.md](../../README.md), based on direct inspection of repository metadata, package registries, and public README/documentation fetched on `2026-11-25`.

> **Verification scope and honesty boundary:** Comparisons below are grounded strictly in GitHub API metadata, PyPI / crates.io registry responses, HTML documentation (`REQ.html`), and repository `README.md` texts inspected on `2026-11-25`. Internal source files that were not read are explicitly marked **Unverified** rather than inferred.

---

## 1. Projects Listed in README

### 1.1 `foghorn` (`https://github.com/sandeep-alluru/foghorn`)

- **What it is:** Listed in `README.md` Acknowledgments; however, as of `2026-11-25`, both `HEAD` and `GET` on `https://github.com/sandeep-alluru/foghorn` returned HTTP `404`. The user's public repository list (`sandeep-alluru`, including profile README) contained 7 repositories (`cyberguard`, `deepseek-harness-rc`, `ER-CLI`, `grokrc`, `keel-h3-turbo`, `prompt-packs`, `sandeep-alluru`) and no `foghorn` repository. PyPI package `foghorn` (`0.7.1`) is an unrelated DNS server.
- **Belief / dependency / confidence / provenance model:** **Unverified** (repository unavailable / HTTP 404).
- **Human role:** **Unverified**.
- **Storage:** **Unverified**.
- **License & activity (`2026-11-25`):** **Unverified** (`404`; author profile `sandeep-alluru/sandeep-alluru` last pushed `2026-10-26T04:41:38Z`, `0` stars, no license on profile repo).
- **Overlap & essential difference vs Quine:** Cannot be verified while upstream URL returns `404`.
- **Designs worth borrowing:** None verified.
- **Designs not borrowed & why:** **Unverified**; omitted from design decisions until a live source repository exists.

---

### 1.2 `Crux` (`https://github.com/ardey26/crux`)

- **What it is:** "Agentic knowledge versioning. `git` for what an AI agent believes about the world." Tracks tool-observed world snapshots (`file`, `http_endpoint`, `env_var`, `shell_output`) across agent steps and flags downstream staleness. Explicitly marked `## Status: shelved` in its README.
- **Belief / dependency / confidence / provenance model:**
  - Beliefs hold versioned state snapshots keyed by observation identity (`path`, `url`, `key`, `command`) and tracked fields (`exists`, `hash`, `size`, `status_code`, `stdout_hash`, `exit_code`).
  - Dependency graph connects artifacts (e.g., `utils.py` depends on `config.json`) with edge weights and field-level cascade filters.
  - Continuous confidence decay on invalidation: `weight * 0.7` per hop, dropping below `0.6` ("uncertain") and `0.3` ("invalidated"). Its README explicitly notes these decay constants were arbitrarily picked and hook auto-edges (`weight 0.9 -> 0.63`) failed to cross the `0.6` threshold on one hop.
  - Supports temporal snapshots (`query_at`) and speculative branching.
  - Internal daemon implementation details beyond the README: **Unverified**.
- **Human role:** Minimal/automated; primarily driven by Python SDK / Claude Code hooks (`SessionStart`, `PreToolUse`, `PostToolUse`) intercepting agent reads and shell runs.
- **Storage:** Long-lived Rust daemon (`daemon/`) communicating over `/tmp/crux.sock` using MessagePack RPC, maintaining an event log and belief graph (exact on-disk format: **Unverified**).
- **License & activity (`2026-11-25`):** GitHub API `license: null` (no SPDX license detected; exact license files in repo: **Unverified**); `3` stars; primary language `Python` (plus Rust daemon); `pushed_at: 2026-10-28T04:34:37Z` (archived/shelved per README).
- **Overlap & essential difference vs Quine:** Both maintain an event log + dependency graph + temporal auditability. Crux tracks ephemeral runtime environment state (`file` hashes, HTTP responses) with floating-point decay, whereas Quine tracks durable human/agent architectural beliefs, discrete epistemic labels, and human-gated decisions.
- **Concrete designs worth borrowing:**
  - **Field-level invalidation filters:** Only propagate dependency dirtiness when relevant fields of an upstream node change (Quine applies a focused version of this in `needs_review`: ignoring confidence upgrades while triggering on statement, scope, kind, options, validity changes, and confidence downgrades).
  - **Negative benchmark honesty (`MCI` scenarios):** Measuring false cascades (`a3`), belief thrashing (`a4`), and semantic equivalence (`b1`) rather than only happy paths.
- **Designs not borrowed & why:**
  - **Arbitrary numeric confidence decay (`0.7` per hop):** Crux's own README documents why magic thresholds fail; Quine uses discrete epistemic statuses (`conjecture`/`supported`/`verified`/`refuted`) and boolean `in`/`out` validity propagation.
  - **Daemon/Unix-socket architecture (`/tmp/crux.sock`):** Breaks Windows/serverless portability and zero-dependency stdlib CLI execution.
  - **Per-tool-call file-read freshness hooks:** Modern coding agents already guard single-session stale-file edits natively (the reason Crux was shelved).

---

### 1.3 `Hypotree` (`https://github.com/tygryso/hypotree`)

- **What it is:** A persistent, self-revising hypothesis DAG for autonomous agentic R&D ("Memory That Forgets"), exposed as an MCP server (20 tools, plus `preset="essential"`) and typed Python API with a live web dashboard (`networkx` + `d3-zoom`).
- **Belief / dependency / confidence / provenance model:**
  - Models a hypothesis DAG (ATMS-inspired, de Kleer 1986) where experiment failures trigger write-back upstream invalidation and cascading `PRUNED` transitions down dependent subtrees.
  - Supports mutually exclusive hypothesis groups (`exclusion_group`, `exclusion_closed`): disproving all-but-one retires exhausted branches and proves the survivor by elimination without spending an extra probe; `exclusion_closed=False` blocks false elimination on open sets.
  - Bi-temporal `status_history` allows time-travel queries (`at=`), counterfactual weakness ranking (`what_would_change_my_mind`), and derivation trails separating paid probes from free deductions (`generate_learning_path`).
  - Specific Python/SQLite table schemas beyond README route/tool descriptions: **Unverified**.
- **Human role:** Observability & soft steering: humans inspect the live dashboard (`hypotree://dashboard`) and issue `pin` / `suspend` / `clear` directives (`POST /api/directive`) that steer candidate selection without faking evidence; humans are *not* required to gate branch commitments.
- **Storage:** SQLite in WAL mode under platform app data directories (`$XDG_DATA_HOME/mcp_hypotree/...` or `%LOCALAPPDATA%\mcp_hypotree\...`). Requires local disk for WAL shared memory.
- **License & activity (`2026-11-25`):** `MIT`; `13` stars; `Python`; `pushed_at: 2026-08-20T18:38:25Z`; version `0.6.0` (942 tests badge in README).
- **Overlap & essential difference vs Quine:** Hypotree and Quine share ATMS-style truth maintenance, subtree pruning when a premise fails, and closed-option semantics. However, Hypotree is an autonomous exploration optimizer (Thompson sampling + leases for multi-probe R&D loops) backed directly by mutable SQLite-WAL tables, whereas Quine targets git-versioned human-AI architectural governance backed by append-only JSONL.
- **Concrete designs worth borrowing:**
  - **Closed-set vs open-set distinction (`exclusion_closed`):** Parallels Quine's `selection=single|multi` options vs arbitrary open conjectures and prevents unverified "proof by elimination".
  - **Separation of paid evidence vs deduced state:** Clearly showing why a node is `verified` vs `supported` vs `out`, plus counterfactual "what would overturn this" (`impact --simulate` / `--simulate-option` in Quine).
  - **Explicit mutating tool list (`mutating_tool_names`):** Clear documentation boundary separating read-only queries (`tree`, `card`, `check`, `impact`) from state-mutating commands (`append`, `init`).
- **Designs not borrowed & why:**
  - **Autonomous Thompson sampling / lease scheduling:** Designed for high-throughput autonomous experiment loops rather than deliberate architectural dialogue.
  - **Opaque binary SQLite-WAL as source of truth:** Hard to review in git diffs and breaks across network mounts; Quine keeps SQLite strictly as a rebuildable cache over JSONL.
  - **UI `networkx` + web server runtime dependencies:** Violates Quine's zero-dependency stdlib core.

---

### 1.4 `MnemeBrain Lite` (`https://github.com/mnemebrain/mnemebrain-lite`)

- **What it is:** An open-source belief-state engine for AI agents exposing Python API (`BeliefMemory`) and FastAPI HTTP server (`0.0.0.0:8000`), focusing on Belnap four-valued logic and contradiction retention.
- **Belief / dependency / confidence / provenance model:**
  - `Belief` nodes hold `TruthState` in Belnap four-valued logic (`TRUE`, `FALSE`, `BOTH`, `NEITHER`).
  - `Evidence` carries `Polarity` (`SUPPORTS` or `ATTACKS`) and weight; confidence uses log-odds fusion mapped via sigmoid to `[0, 1]`.
  - AGM-inspired `revise()` and `retract()` update truth states and recompute affected beliefs; `explain()` returns supporting, attacking, and expired evidence chains.
  - `believe()` deduplicates semantically similar claims using vector embeddings.
  - Kuzu graph schema and FastAPI endpoint internals beyond the README: **Unverified**.
- **Human role:** Primarily an automated agent backend / benchmark engine (`mnemebrain-benchmark`); no human confirmation gate is documented in README.
- **Storage:** Embedded graph database (Kuzu) plus vector embeddings (PyTorch / OpenAI embeddings optional) stored under `./mnemebrain_data`.
- **License & activity (`2026-11-25`):** `MIT`; `4` stars; `Python`; `pushed_at: 2026-06-17T17:29:31Z`.
- **Overlap & essential difference vs Quine:** Both treat contradictions (`BOTH` / `contradicts`) as first-class explicit states rather than silently overwriting old claims, and both support justification `explain`/`trace` and evidence retraction. Differently, MnemeBrain relies on embeddings + continuous log-odds weights + Kuzu DB for runtime memory consolidation, while Quine relies on deterministic SHA/quote-verified text logs, discrete human-gated state transitions, and decision option trees.
- **Concrete designs worth borrowing:**
  - **Belnap four-valued intuition (`BOTH` vs `NEITHER`):** Keeping contradictory evidence (`ACTIVE_CONFLICT` / `BOTH`) explicit instead of forcing premature resolution or silent last-write-wins.
  - **Polarity-typed justification traces (`SUPPORTS` / `ATTACKS` / expired):** Mirrors how Quine's `card`/`show` display supporting, falsifying (`refutes`), and expired evidence.
- **Designs not borrowed & why:**
  - **Embedding-based silent claim merging (`believe()`):** Embeddings blur exact wording, break determinism/reproducibility, and pull heavy ML dependencies (`torch`, Kuzu).
  - **Continuous log-odds weight scoring:** Weights invite tuning heuristics that obscure whether a fact was actually reproduced or merely repeated.

---

### 1.5 `aelfrice` (`https://github.com/robotrocketscience/aelfrice`)

- **What it is:** Local hook-driven memory for coding agents that passively captures prompt sentences and commit messages into SQLite and injects locked + BM25-ranked beliefs before each prompt.
- **Belief / dependency / confidence / provenance model:**
  - Five belief types (`factual`, `requirement`, `correction`, `preference`, `speculative`), stored with source, Bayesian confidence score, and prompt/session provenance.
  - Eleven typed edges (`TEMPORAL_NEXT`, `DERIVED_FROM`, `RELATES_TO`, `SUPPORTS`, `CITES`, `IMPLEMENTS`, `TESTS`, `CONTRADICTS`, `SUPERSEDES`, `POTENTIALLY_STALE`, `RESOLVES`) extracted via commit-hook phrase patterns (e.g., `"X supersedes Y"`), prompt ingestion, or `/aelf:wonder`.
  - Users can `/aelf:lock` beliefs as ground truth, `/aelf:confirm` or `/aelf:promote`, or update scores via positive/negative sentiment feedback. Also audits Claude `MEMORY.md`.
  - Exact Bayesian formula and SQLite schema internals beyond the README: **Unverified**.
- **Human role:** Passive-ingest + explicit curation: the user's normal prompts and praise/corrections update beliefs automatically, with slash commands (`/aelf:lock`, `/aelf:review`, `/aelf:promote`) to formalize ground truth or clean up noise.
- **Storage:** Local SQLite database with entity index + BM25 search (background calls `claude` CLI for optional labeling and checks PyPI unless configured otherwise).
- **License & activity (`2026-11-25`):** `MIT`; `8` stars; `Python`; `pushed_at: 2026-11-24T21:49:18Z` (actively updated).
- **Overlap & essential difference vs Quine:** Both prioritize zero-cloud local storage, explicit typing of epistemic status (`speculative` vs locked), `CONTRADICTS`/`SUPERSEDES`/`RESOLVES` semantics, and retrieval auditing (`/aelf:tail` / `/aelf:doctor` vs `quine check`). Essential difference: `aelfrice` passively scrapes free-form chat sentences and commit phrasing using heuristics and Bayesian updates, whereas Quine forbids silent prompt scraping and requires explicit typed events with human-gated provenance (`quote`/`ref`).
- **Concrete designs worth borrowing:**
  - **Secret/credential scrubbing patterns for prompt/quote text:** Guarding ingested text against accidental token leaks before persisting to git-tracked files.
  - **Explicit distinction between unconfirmed hypotheses (`speculative`) and locked ground truth:** Mirrors Quine's `conjecture` vs human-gated `confirmed` decisions.
  - **`/aelf:doctor` diagnostics culture:** Treating store and hook health as first-class CLI checks (`quine check`, `quine doctor`).
- **Designs not borrowed & why:**
  - **Passive sentence scraping and sentiment-based confidence updates:** Saying "perfect!" does not verify an architectural invariant, and chat scraping pollutes the log with noise.
  - **Automatic background LLM CLI calls & update pings:** Breaks Quine's deterministic, offline, stdlib-only core contract.

---

### 1.6 `ftl-beliefs` (`https://github.com/benthomasson/ftl-beliefs`)

- **What it is:** Zero-dependency Python CLI tool ("practical approximation of classical truth maintenance (ATMS, AGM) adapted for markdown-based agent workflows") tracking claims, sources, assumptions, dependencies, and contradictions.
- **Belief / dependency / confidence / provenance model:**
  - Plaintext `beliefs.md` and append-only `nogoods.md` recording claims, cited file sources, assumption sets (`assumes`), dependencies, and entrenchment scores.
  - Six classical operations: `add` (ATMS), `resolve` (AGM entrenchment), `nogoods` (ATMS contradiction DB), `check-stale` (keyword/negation contradiction check), `check-refs` (verify cited files exist & hashes match), `compact` (token-budget summary).
  - Explicit design philosophy: flag `STALE` for human/agent review instead of silent auto-retraction (leaves cascading retraction to sister repo `ftl-reasons`).
  - Specific markdown parser/entrenchment code details beyond README: **Unverified**.
- **Human role:** Reviewer / resolution authority via `STALE` flags and Skill workflows (`/beliefs init`).
- **Storage:** Plain Markdown files (`beliefs.md`, append-only `nogoods.md`) readable directly by humans and LLMs; zero dependencies (Python 3.10+ stdlib only).
- **License & activity (`2026-11-25`):** PyPI `0.2.0` (`license_expression: MIT`, `requires_python: >=3.10`); GitHub `benthomasson/ftl-beliefs` `license: null` in API (`2` stars, `Python`, `pushed_at: 2026-03-25T11:25:36Z`, `updated_at: 2026-09-08T20:09:34Z`).
- **Overlap & essential difference vs Quine:** Strongest conceptual sibling in Python stdlib: shared Doyle (1979) / de Kleer (1986) / AGM (1985) roots, append-only contradiction history (`nogoods.md` / `contradicts`), source-file verification (`check-refs` vs `QUOTE_NOT_FOUND`), and `STALE`/`needs_review` instead of silent auto-deletion. Essential difference: `ftl-beliefs` stores mutable Markdown files (`beliefs.md`) and numeric entrenchment, whereas Quine uses an immutable append-only JSONL event log with derived SQLite index, human-gated authorization checks, and branching decision-option subtrees (`under` edges).
- **Concrete designs worth borrowing:**
  - **`check-refs` source-existence verification:** Directly aligns with Quine's `source.ref` + `quote` verification (`QUOTE_NOT_FOUND` in `quine check`).
  - **`STALE` flagging over silent auto-retraction:** Matches Quine's P1 `needs_review` + `node.reaffirmed` design (`NODE_OUT_UNRESOLVED` requires explicit human resolution rather than silently dropping nodes).
  - **Zero-dependency Python stdlib discipline + thin Skill delivery:** Clean installability without runtime fragility.
- **Designs not borrowed & why:**
  - **Keyword-overlap heuristic for `check-stale`:** Brittle false positives/negatives across paraphrased requirements or multilingual text.
  - **Mutable Markdown primary store:** Hard to parse strictly without accidental formatting drift across concurrent sessions; Quine uses strict JSONL + generated Markdown views (`views/*.md`).

---

### 1.7 `dent8` (`https://github.com/xyzzylabs/dent8`)

- **What it is:** "A memory firewall for coding agents" written in Rust (`dent8-core` on crates.io, `dent8` CLI) that arbitrates memory writes against provenance, authority hierarchy (`human > CI > agent`), and hash-chained logs.
- **Belief / dependency / confidence / provenance model:**
  - Append-only format v2 log of fact events (`assert`, `supersede`, `derive`, `retract`) with authority ranking (`high`/`medium`/`low`), issuer-signed grants, and a SHA-256 hash chain (plus optional off-host witness).
  - Authority-weighted arbitration blocks low-authority overrides and detects authority laundering (checks *actual* signer authority behind a revision, not only claimed authority).
  - Derived facts become tainted when their basis is retracted (`verify` flags tainted derivatives); contradictions are kept paraconsistently as contested pairs; TTL/valid-time windows track freshness; earned entrenchment via independent sources.
  - Deployment-configured agent authority (`source` and `authority` set outside tool arguments so agents cannot self-escalate).
  - Rust crate internals beyond README / crates.io metadata: **Unverified**.
- **Human role:** Root trust authority (`human > CI > agent`), cryptographic key issuer, and auditor via `dent8 explain`, `dent8 verify`, and read-only `dent8 ui`.
- **Storage:** Three interchangeable backends behind one contract: local dev file log (default), embedded SQLite, and Postgres; SHA-256 hash chain over log events; `0600` local key files.
- **License & activity (`2026-11-25`):** GitHub `Apache-2.0` (README states dual `Apache-2.0 OR MIT`, crates.io `dent8-core` `0.8.0` lists `Apache-2.0 OR MIT`, `954` downloads); `4` stars; `Rust`; `pushed_at: 2026-07-30T18:43:05Z`.
- **Overlap & essential difference vs Quine:** Closest sibling on security/trust framing: append-only event log, taint propagation (`derive`/`retract` vs `depends`/`out`/`NODE_OUT_UNRESOLVED`), paraconsistent contradiction retention, replayable `explain`, and explicit adversarial awareness. Essential difference: `dent8` builds a cryptographic/firewall boundary with deployment-enforced signed keys and three runtime backends for runtime agent memory, whereas Quine is a pure stdlib git-native CLI relying on repository/PR review (`Trust model and known limitations`) and modeling structured multi-option decision trees (`option.*` + `under`).
- **Concrete designs worth borrowing:**
  - **Self-attestation threat clarity & separation of deployment trust:** Directly informs Quine's `Trust model and known limitations` section (acknowledging self-reported `actor` is a guardrail, not a hard cryptographic boundary unless paired with code review / git signatures).
  - **Adversarial test corpus framing (`core.tally`):** Explicitly cataloging blocked vs detect-only vs out-of-model attack classes (e.g., authority laundering, poisoned-source retraction).
  - **Self-dogfooding in CI (`scripts/dogfood-facts.jsonl`):** Keeping the repo's own invariants, MSRV, and CI gates inside its own store and checking them in CI — directly practiced in Quine's `dogfood/quine-data/`.
- **Designs not borrowed & why:**
  - **Local keypair management (`0600` key store) & off-host witnesses in core:** Over-heavy UX for git-workflow users when git commits, GPG/SSH commit signing, and PR branch protection already solve cryptographic identity in teams.
  - **Postgres/daemon backend & compiled Rust binary requirement:** Conflicts with Quine's zero-build pure Python stdlib constraint.

---

### 1.8 `Doorstop` (`https://github.com/doorstop-dev/doorstop`)

- **What it is:** Mature version-controlled requirements management tool linking hierarchical documents (`REQ` -> `LLT`/`TUT`) stored as per-item YAML files alongside code.
- **Belief / dependency / confidence / provenance model:**
  - Trees of discrete text items stored as YAML files in directories (`REQ001`, `REQ002`...).
  - Parent-child traceability links checked by validation; stores content fingerprints on links so editing a parent requirement automatically flags downstream child items as **suspect / unreviewed** (`review` / `clear`) until reviewed (`REQ.html` shows Section 3/4 traceability & change management; exact YAML schema/fingerprint algorithm internals in codebase: **Unverified**).
  - Does *not* model epistemic confidence (`conjecture`/`supported`/`verified`), falsification evidence, or multi-option decision exploration.
- **Human role:** Primary author, reviewer, and approver (ties requirement changes to VCS/developer identity).
- **Storage:** One YAML file per item inside document directories tracked directly in VCS (Git/Hg/etc.); publishes HTML/Markdown reports (including MathJax rendering in `REQ.html`).
- **License & activity (`2026-11-25`):** README & repo state `LGPLv3` (GitHub API reports `NOASSERTION`); `701` stars; `Python`; `pushed_at: 2026-11-07T13:03:54Z`.
- **Overlap & essential difference vs Quine:** Doorstop pioneered git-native hierarchical traceability and suspect-link review (`review` / `clear`) that closely inspires Quine's `needs_review` + `node.reaffirmed`. Essential difference: Doorstop manages static specifications ("System shall...") using mutable YAML files without epistemic doubt, contradictory claims, or event logs, whereas Quine manages evolving beliefs, explicit refutations, evidence provenance, and AI-human dialogue.
- **Concrete designs worth borrowing:**
  - **Content-fingerprint suspect flags (`needs_review` + `reaffirm`):** Only flagging direct downstream links when meaningful upstream state changes, and clearing only via explicit human acknowledgement (`node.reaffirmed`).
  - **Document/tree publishing:** Generating clean static reports (`views/tree.md`, `views/cards.md`) committed beside the repo for zero-tool reading.
- **Designs not borrowed & why:**
  - **Per-item mutable YAML files + PyYAML core dependency:** Mutating individual YAML files hides causal ordering across multiple simultaneous node/edge updates and introduces external YAML dependencies into core.
  - **Binary active/inactive requirement model:** Lacks `conjecture`/`supported`/`verified`/`refuted` gradations and `under`-scoped decision alternatives.

---

### 1.9 `Archgate` (`https://github.com/archgate/cli`)

- **What it is:** Architecture Decision Records (ADRs) turned into executable repository lint rules (`.archgate/adrs/*.md` paired with `.rules.ts`), integrated with CI, git pre-commit hooks, and AI coding editors.
- **Belief / dependency / confidence / provenance model:**
  - ADRs as Markdown files with YAML frontmatter documenting what was decided, why, and dos/don'ts.
  - Executable compliance checks written in TypeScript (`.rules.ts`) validated by `archgate check` (exit code `1` on violation).
  - Does not model belief dependency graphs, hypothesis testing, confidence evolution, or upstream invalidation chains.
  - Editor plugin and TypeScript rule-runner internals beyond README: **Unverified**.
- **Human role:** Authors and approves ADRs and `.rules.ts` policies; enforces them via pre-commit hooks and CI merge gates.
- **Storage:** Plain Markdown + TypeScript rule files inside `.archgate/adrs/`.
- **License & activity (`2026-11-25`):** `Apache-2.0`; `75` stars; `TypeScript` (multi-ecosystem installers: npm, pip `0.61.0`, Go, dotnet, etc.); `pushed_at: 2026-11-25T07:29:05Z`.
- **Overlap & essential difference vs Quine:** Both elevate architectural decisions out of chat history into versioned repo files enforced in CI with non-zero exit codes, and both expose decisions to AI agents before edits. Essential difference: Archgate converts settled conventions into AST/file lint checks (enforcement layer), whereas Quine tracks *why* beliefs hold, *what options were rejected*, what evidence/facts support them, and what invalidates if an assumption fails (epistemic/decision layer).
- **Concrete designs worth borrowing:**
  - **CI gate + deterministic exit codes:** Running `quine check` in CI (`quine --root dogfood check`) to fail builds on unresolved `out` decisions or active conflicts.
  - **Thin editor/AI agent integration ("read ADRs before coding"):** Reflected in Quine's `adapters/AGENTS.md` and skill prompt telling agents to inspect `quine tree`/`quine check` before modifying code.
- **Designs not borrowed & why:**
  - **Bundled `.rules.ts` TypeScript execution runtime:** Mixing Node/TypeScript rule evaluation into core would break Quine's stdlib-only footprint and scope.

---

## 2. "Cairn" Naming Collision Survey (`2026-11-25`)

Before adopting the name **Quine**, earlier naming exploration checked **Cairn** (`cairn`) across PyPI and GitHub and found multiple active collisions:

| Project / Package | Kind / Language | License | Activity (`2026-11-25`) | Core Model & Storage | Overlap / Difference vs Quine |
|---|---|---|---|---|---|
| [`PyPI: cairn`](https://pypi.org/project/cairn/) | PyPI package (`0.2.3`) | Unknown (metadata snippet) | Active/taken on PyPI | Versioning utilities (unrelated to beliefs) | PyPI namespace conflict preventing `pip install cairn`. |
| [`MSUHydrogeology/cairn`](https://github.com/MSUHydrogeology/cairn) | Agent engineering method (Python `3.12+`) | `MIT` (code) + `CC BY 4.0` (prose) + `CC BY-ND 4.0` (logo) | `39` stars, `pushed_at: 2026-11-23T20:25:59Z`, Zenodo DOI | `AGENTS.md`, written proposals, independent review, decision records in git | Very high cultural alignment (human review, keeping uncertainty explicit, thin workflow in git), but methodology/templates rather than an ATMS belief-graph engine. |
| [`Arshdeep-Yadav/Cairn`](https://github.com/Arshdeep-Yadav/Cairn) | MCP server + web UI (`TypeScript`) | `MIT` | `2` stars, `pushed_at: 2026-11-24T18:50:39Z` | Obsidian Markdown + YAML frontmatter + in-memory graph index + SSE UI + secret redaction + auth | Shares Markdown graph & secret redaction ideas; differs via MCP server/UI auth complexity rather than ATMS justification/validity propagation. |
| [`YUNGC0DE/git-cairn`](https://github.com/YUNGC0DE/git-cairn) | Git commit trailer memory (`Go`) | `MIT` | `2` stars, `pushed_at: 2026-08-08T22:21:02Z` | Per-commit LLM distillation into git commit trailers (`rejected`, `invariant`, `Cairn-Confidence: verified/supported/contradicted/unverifiable`) | Great insight on independent diff-verifier pass vs session writer (`Cairn-Confidence`), plus storing rejected options & invariants; differs by writing trailers via `claude`/`cursor-agent` hooks rather than deterministic event logs. |
| [`ZalOZKAN/Cairn`](https://github.com/ZalOZKAN/Cairn) | Decision memory CLI (`Python 3.10+`) | `MIT` | `0` stars, `pushed_at: 2026-11-12T13:11:36Z` | `.cairn/` folder + SQLite with temporal validity, decay ranking, rejected alternatives & supersedes links | Shares local SQLite + preserving superseded/invalidated decisions; differs via time-decay ranking instead of hard dependency graph invalidation. |

**Key takeaway from the Cairn collision check:** Aside from avoiding four active GitHub projects sharing the exact "Cairn for AI agent decision memory" positioning and an occupied `cairn` PyPI package, `MSUHydrogeology/cairn` and `YUNGC0DE/git-cairn` highlight two important patterns: separating generator vs verifier context, and recording rejected alternatives right beside invariants. (Internals beyond each project's README and GitHub API metadata remain **Unverified**.)

---

## 3. Prioritized Design Adoption Backlog for Quine

Ranked by impact on Quine's epistemic rigor, human-AI trust, and zero-dependency maintainability:

1. **[P0 — Already Adopted in v0.2] Explicit `STALE`/`needs_review` Fingerprinting & Reaffirmation (`Doorstop`, `ftl-beliefs`)**
   - Selective upstream change propagation (`state_ts` vs `ack_ts`) without silent auto-retraction; requires human `node.reaffirmed` or revision.
2. **[P0 — Already Adopted in v0.2] Self-Dogfooding + CI Gate (`dent8`, `Archgate`)**
   - Project invariants, benchmarks, and platform assumptions live inside `dogfood/quine-data/` and are validated by `quine --root dogfood check` in CI.
3. **[P0 — Already Adopted in v0.2] Honest Threat-Model Boundaries + Quoted Provenance Checks (`dent8`, `ftl-beliefs`)**
   - Documenting self-reported `actor` limits (`Trust model and known limitations`) alongside `check-refs`-style `QUOTE_NOT_FOUND` verification on repo-relative paths.
4. **[P1 — Already Adopted in v0.2] Closed Alternative Sets & Eliminative Reasoning (`Hypotree`)**
   - Option states (`chosen` / `reserved` / `rejected`) with `selection=single|multi`, `reopen_reason` memory, and subtree `under` pruning.
5. **[P1 — Recommended Next] Independent Diff-Verifier Pass for Agent Claims (`git-cairn`)**
   - Having a fresh verifier check evidence/quotes against repository artifacts rather than trusting the generating session blindly.
6. **[P2 — Recommended Next] Secret/Credential Scrubbing on Quoted Provenance (`aelfrice`, `Arshdeep-Yadav/Cairn`)**
   - Warn or reject `append` when `source.quote` or `note` matches high-confidence secret patterns before committing JSONL to git.
7. **[P2 — Future Consideration] Adversarial False-Cascade & Thrashing Benchmark Cases (`Crux`, `dent8`)**
   - Extend `bench/` and `tests/` with synthetic "semantic equivalence / no-op revision" and "authority laundering" scenarios to verify zero false cascades and clear gate diagnostics.
8. **[P3 — Future Consideration] Optional Companion Executables / ADR Hooks (`Archgate`)**
   - Allow linking a verified Quine decision node ID cleanly to an existing CI script or pre-commit check reference without bundling a JS/TS runtime into core.
