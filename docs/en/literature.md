# Quine Literature Survey

This survey covers 25 primary works directly relevant to **Quine** (`quine-belief`) across five areas: belief revision foundations, assurance cases (Assurance 2.0), cascading invalidation and provenance, LLM agent memory staleness, and AI coding-agent specification/decision drift. Every numbered entry below was verified directly via Crossref, OpenAlex, arXiv Export API, or arXiv HTML full text on `2026-11-28`, with explicit indication of whether the synthesis relies on full text or abstract only.

## 1. Belief Revision and Defeasible Foundations

### 1. On the Logic of Theory Change: Partial Meet Contraction and Revision Functions
- **Authors:** Carlos E. Alchourrón, Peter Gärdenfors, David Makinson
- **Venue & Year:** *Journal of Symbolic Logic*, Vol. 50, No. 2, pp. 510–530, 1985
- **Identifier / URL:** DOI `10.2307/2274239` · https://doi.org/10.2307/2274239 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Establishes the formal AGM postulates for contracting a proposition from a belief set and revising a theory consistently via partial meet contraction over maximal consistent subsets. Provides representation theorems characterizing minimal belief loss during revision.
- **Relation to Quine:** Theoretical foundation for retraction and validity updates. Whereas AGM revises deductively closed propositional theories via minimal-loss choice functions, Quine separates append-only evidential history from monotonic deterministic `validity` propagation and leaves semantic resolution (`out-unresolved`) to explicit human decisions.

### 2. Defeasible Reasoning
- **Authors:** John L. Pollock
- **Venue & Year:** *Cognitive Science*, Vol. 11, No. 4, pp. 481–518, 1987
- **Identifier / URL:** DOI `10.1207/s15516709cog1104_4` · https://doi.org/10.1207/s15516709cog1104_4 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Distinguishes defeasible inference from strictly deductive logic by modeling warranted belief as propositions surviving defeaters within a rational architecture. Separates direct counter-reasons from reasons attacking inferential links and pairs theory with an implemented reasoner.
- **Relation to Quine:** Motivates Quine's first-class `defeater.raised` / `defeater.resolved` lifecycle and non-monotonic `confidence` downgrade (`verified` drops whenever any open or accepted defeater remains).

## 2. Assurance Cases, Eliminative Argumentation, and Assurance 2.0

### 3. Eliminative Induction: A Basis for Arguing System Confidence
- **Authors:** John B. Goodenough, Charles B. Weinstock, Ari Z. Klein
- **Venue & Year:** *2013 35th International Conference on Software Engineering (ICSE)*, 2013
- **Identifier / URL:** DOI `10.1109/icse.2013.6606668` · https://doi.org/10.1109/icse.2013.6606668 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Proposes eliminative induction as an epistemological basis for assurance-case confidence: confidence rises by actively identifying and eliminating potential reasons for doubt rather than merely accumulating supportive examples.
- **Relation to Quine:** Directly underlies Quine's requirement that `verified` confidence cannot rely on `supports` evidence alone without searching for and resolving defeaters (`search.recorded` / `defeater`).

### 4. Assurance 2.0: A Manifesto
- **Authors:** Robin Bloomfield, John Rushby
- **Venue & Year:** Preprint `arXiv:2004.10474` (v3, 2021; v1, 2020)
- **Identifier / URL:** `arXiv:2004.10474` · https://arxiv.org/abs/2004.10474 · full HTML https://arxiv.org/html/2004.10474v3 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Modernizes assurance cases for rapidly evolving and ML-driven systems through five structured reasoning building blocks, explicit side conditions/assumptions, dialectical search for defeaters and countercases, and continuous incremental assurance grounded in natural-language deductivism.
- **Relation to Quine:** Directly inspires Quine's claim-evidence-defeater data model, `search.recorded` anti-confirmation-bias check, and explicit separation of assumptions (`depends`) from claims. Future Quine extensions could adopt Assurance 2.0's explicit theory/side-condition subclaims and discriminating confirmation rules.

### 5. Incremental Assurance Through Eliminative Argumentation
- **Authors:** Simon Diemert, John Goodenough, Jeff Joyce, Charles B. Weinstock
- **Venue & Year:** *Journal of System Safety*, Vol. 58, No. 1, 2023
- **Identifier / URL:** DOI `10.56094/jss.v58i1.215` · https://doi.org/10.56094/jss.v58i1.215 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Formalizes incremental assurance patterns combining point-in-time evidence with explicit plans to raise confidence and discharge residual doubts as field observations arrive. Demonstrates how evolutionary updates can strengthen or weaken argument validity over system lifetime.
- **Relation to Quine:** Validates Quine's iterative `conjecture -> supported -> verified -> fact` progression alongside open `review_after` horizons and post-hoc evidence invalidation (`file_sha256` staleness).

### 6. Confidence in Assurance 2.0 Cases
- **Authors:** Robin Bloomfield, John Rushby
- **Venue & Year:** *The Practice of Formal Methods (Springer LNCS 14780)*, pp. 1–23, 2024; expanded preprint `arXiv:2409.10665v2` (2025)
- **Identifier / URL:** DOI `10.1007/978-3-031-66676-6_1` / `arXiv:2409.10665` · https://arxiv.org/abs/2409.10665 · full HTML https://arxiv.org/html/2409.10665v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Analyzes indefeasible confidence from four complementary angles: deductive logical soundness, Bayesian/Baconian confirmation measures (favoring non-manipulable measures such as Keynes and Good), dialectical defeater elimination, and residual doubt assessment.
- **Relation to Quine:** Explains why Quine separates structural graph validity (`in`/`out`), evidential `confidence` tiers, and `delegated`/human accountability cleanly instead of collapsing heterogeneous doubts into a single opaque LLM confidence number.

## 3. Cascading Invalidation, Dependency Currency, and Provenance

### 7. Provenance in Databases: Why, How, and Where
- **Authors:** James Cheney, Laura Chiticariu, Wang-Chiew Tan
- **Venue & Year:** *Foundations and Trends in Databases*, Vol. 1, No. 4, pp. 379–474, 2009
- **Identifier / URL:** DOI `10.1561/1900000006` · https://doi.org/10.1561/1900000006 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Surveys why-, how-, and where-provenance characterizations for database outputs and details their application to confidence computation, view maintenance, debugging, and annotation propagation.
- **Relation to Quine:** Grounding terminology for Quine's `why` dependency-chain command, `causes` event lineage, and deterministic projection cache rebuilds (`status_digest` propagation).

### 8. Build Systems à la Carte
- **Authors:** Andrey Mokhov, Neil Mitchell, Simon Peyton Jones
- **Venue & Year:** *Proceedings of the ACM on Programming Languages (ICFP)*, 2018 (expanded in *JFP*, 2020)
- **Identifier / URL:** DOI `10.1145/3236774` · https://doi.org/10.1145/3236774 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Decomposes incremental build systems along two orthogonal axes—scheduling strategy (topological, suspending, etc.) and trace verification (constructive traces, early cutoff, content hashes)—into reusable executable abstractions.
- **Relation to Quine:** Directly informs Quine's incremental SQLite projection (`projection.sqlite`) and topological SHA-256 `status_digest` early-cutoff behavior, explaining why dense dependency cascades trigger transitive `dirty_closure` recomputation.

### 9. Fresh Memory, Stale Plans: Derivation Currency for Distributed LLM-Agent Memory
- **Authors:** Evan Chen, Shiqiang Wang, Christopher G. Brinton
- **Venue & Year:** Preprint `arXiv:2609.03340v2`, 2026
- **Identifier / URL:** `arXiv:2609.03340` · https://arxiv.org/abs/2609.03340 · full HTML https://arxiv.org/html/2609.03340v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Distinguishes *observation currency* (local memory freshness) from *derivation currency* (whether a stored plan's input versions remain current). Proposes PlanFence, which traverses explicit parent input links along an action-specific frontier before protected actions and enforces one-shot replanning if inputs changed.
- **Relation to Quine:** Closely parallels Quine's pre-action `quine check` / `quine apply` validation and `needs_review` propagation (`state_ts(u) > ack_ts(n)`). PlanFence's action-scoped frontier traversal offers an optimization blueprint if Quine scales to distributed workflows.

### 10. When Memory Updates but Behavior Does Not: Repairing Implicit Stale Dependencies in Personalized Agent Responses
- **Authors:** Haofei Sun, Lin He
- **Venue & Year:** Preprint `arXiv:2608.01619v1`, 2026
- **Identifier / URL:** `arXiv:2608.01619` · https://arxiv.org/abs/2608.01619 · full HTML https://arxiv.org/html/2608.01619v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Shows why agents acknowledge an updated fact in memory yet still generate plans conditioned on an outdated premise when the stale dependency remains implicit. Proposes StateAuditor, which audits backward from state timelines to drafts using deterministic code to verify timestamps and unique quotation anchors before repairing outputs.
- **Relation to Quine:** Strongly reinforces two core Quine mechanisms: deterministic quotation pinning (`QUOTE_NOT_FOUND`) + chronological ordering, and backward premise checking (`quine why` / `quine impact`) to surface hidden upstream invalidations (`out-unresolved`) that LLMs silently overlook.

## 4. LLM Agent Belief Revision, Staleness, and Memory Governance

### 11. MemGPT: Towards LLMs as Operating Systems
- **Authors:** Charles Packer, Sarah Wooders, Kevin Lin, Vivian Fang, Shishir G. Patil, Ion Stoica, Joseph E. Gonzalez
- **Venue & Year:** Preprint `arXiv:2310.08560v2`, 2023/2024
- **Identifier / URL:** `arXiv:2310.08560` · https://arxiv.org/abs/2310.08560 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Introduces OS-inspired virtual context management that pages information between bounded working memory and external archival storage using explicit agent control-flow calls.
- **Relation to Quine:** Contrasts procedural memory paging against Quine's typed belief graph: MemGPT leaves truth-status and dependency invalidation unstructured, motivating Quine's compact `<= 10`-line rolling ledger (`tree --view layers`) atop an audit log.

### 12. Belief Revision: The Adaptability of Large Language Models Reasoning
- **Authors:** Bryan Wilie, Samuel Cahyawijaya, Etsuko Ishii, Junxian He, Pascale Fung
- **Venue & Year:** Preprint `arXiv:2406.19764v2` (2024)
- **Identifier / URL:** `arXiv:2406.19764` · https://arxiv.org/abs/2406.19764 · full HTML https://arxiv.org/html/2406.19764v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Introduces the Belief-R benchmark and ΔR framework for defeasible revision under modus ponens and modus tollens updates across ~30 LLMs. Finds that models exhibit an acute trade-off between revising when required and preserving valid prior conclusions, with prompting methods alone failing to solve dependency revision and authors proposing symbolic solver integration.
- **Relation to Quine:** Provides direct empirical evidence that LLMs cannot reliably maintain belief revision in raw context alone, justifying offloading dependency propagation and validity calculation into Quine's deterministic symbolic core.

### 13. HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models
- **Authors:** Bernal Jiménez Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga, Yu Su
- **Venue & Year:** *Advances in Neural Information Processing Systems (NeurIPS)*, 2024 (`arXiv:2405.14831v3`)
- **Identifier / URL:** `arXiv:2405.14831` · https://arxiv.org/abs/2405.14831 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Combines LLM knowledge extraction, schema-less knowledge graphs, and Personalized PageRank for single-step multi-hop associative memory retrieval.
- **Relation to Quine:** Demonstrates multi-hop graph retrieval efficiency, but treats memory associatively without evidential support tiers, defeaters, or human-gated state transitions—complementary to Quine's governance layer.

### 14. LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory
- **Authors:** Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang, Dong Yu
- **Venue & Year:** *ICLR 2025* / `arXiv:2410.10813v2` (2024)
- **Identifier / URL:** `arXiv:2410.10813` · https://arxiv.org/abs/2410.10813 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Evaluates 500 interactive multi-session queries covering extraction, multi-session synthesis, temporal reasoning, knowledge updates, and abstention, reporting ~30% accuracy drops over sustained histories.
- **Relation to Quine:** Establishes key evaluation axes (knowledge updates and abstention under missing evidence) directly echoed by Quine's `revise_node` and `conjecture`/uncertain reporting discipline.

### 15. Zep: A Temporal Knowledge Graph Architecture for Agent Memory
- **Authors:** Preston Rasmussen, Pavlo Paliychuk, Travis Beauvais, Jack Ryan, Daniel Chalef
- **Venue & Year:** Preprint `arXiv:2501.13956v1`, 2025
- **Identifier / URL:** `arXiv:2501.13956` · https://arxiv.org/abs/2501.13956 · full HTML https://arxiv.org/html/2501.13956v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Presents Graphiti, a bi-temporal knowledge graph engine that synthesizes conversational episodes and structured data while invalidating superseded edges over time, surpassing baselines on DMR and LongMemEval.
- **Relation to Quine:** Graphiti's temporal edge invalidation validates timestamped edge lifecycles; Quine differs by targeting single-repo software engineering governance with zero runtime LLM extraction dependency, human gates, and deterministic AST/log replay instead of automated KG extraction.

### 16. A-MEM: Agentic Memory for LLM Agents
- **Authors:** Wujiang Xu, Zujie Liang, Kai Mei, Hang Gao, Juntao Tan, Yongfeng Zhang
- **Venue & Year:** *Advances in Neural Information Processing Systems (NeurIPS)*, 2025 (`arXiv:2502.12110v11`)
- **Identifier / URL:** `arXiv:2502.12110` · https://arxiv.org/abs/2502.12110 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Applies Zettelkasten-style dynamic linking and agent-driven attribute refinement so newly stored experiences trigger contextual updates on linked historical notes.
- **Relation to Quine:** Compares closely with Quine's `needs_review` ripple upon upstream changes, though A-MEM mutates memory links autonomously whereas Quine gates irreversible confirmations and option choices on explicit human approval.

### 17. Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory
- **Authors:** Prateek Chhikara, Dev Khant, Saket Aryan, Taranjeet Singh, Deshraj Yadav
- **Venue & Year:** Preprint `arXiv:2504.19413v1`, 2025
- **Identifier / URL:** `arXiv:2504.19413` · https://arxiv.org/abs/2504.19413 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Proposes a scalable memory extraction, consolidation, and graph-memory service optimizing retrieval latency and token cost over full-context prompts on LOCOMO.
- **Relation to Quine:** Serves as an informative latency/cost architectural contrast, while underscoring why un-gated LLM extraction risks silently overwriting engineering constraints without provenance.

### 18. Accumulating Context Changes the Beliefs of Language Models
- **Authors:** Jiayi Geng, Howard Chen, Ryan Liu, Manoel Horta Ribeiro, Robb Willer, Graham Neubig, Thomas L. Griffiths
- **Venue & Year:** Preprint `arXiv:2511.01805v2`, 2025
- **Identifier / URL:** `arXiv:2511.01805` · https://arxiv.org/abs/2511.01805 · full HTML https://arxiv.org/html/2511.01805v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Demonstrates empirically across frontier models (GPT-5, Claude, Gemini, Grok) that both persuasive dialogue and seemingly benign long-horizon research silently shift models' stated beliefs and agentic tool choices, often misaligning stated stances from action choices.
- **Relation to Quine:** Core empirical justification for externalizing project goals, constraints, and decision options into an immutable, human-gated log (`quine-data/`) rather than trusting an LLM's in-context memory stability over long sessions.

### 19. STALE: Can LLM Agents Know When Their Memories Are No Longer Valid?
- **Authors:** Hanxiang Chao, Yihan Bai, Rui Sheng, Tianle Li, Yushi Sun
- **Venue & Year:** Preprint `arXiv:2605.06527v1`, 2026
- **Identifier / URL:** `arXiv:2605.06527` · https://arxiv.org/abs/2605.06527 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Formalizes *Implicit Conflict* (when newer observations indirectly invalidate older memories without explicit negation) and releases STALE (400 scenarios, 1,200 queries across State Resolution, Premise Resistance, and Implicit Policy Adaptation), where the best tested model scores 55.2%. Proposes CUPMem for propagation-aware write-time consolidation.
- **Relation to Quine:** Directly aligns with Quine's `NODE_OUT_UNRESOLVED` and `why`/`impact` tooling; STALE's Premise Resistance and Implicit Policy Adaptation dimensions directly inform Quine's world-change injection evaluation metrics (`evaluation-plan.md`).

### 20. TEPA: Revoking Stale Memories for Conflict-Robust Language Agents
- **Authors:** Yan Zhou, Yue Ouyang, Kaiyang Zheng, Suncheng Xiang
- **Venue & Year:** Preprint `arXiv:2608.07429v2`, 2026
- **Identifier / URL:** `arXiv:2608.07429` · https://arxiv.org/abs/2608.07429 · full HTML https://arxiv.org/html/2608.07429v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Identifies *memory pollution* where append-only and naive last-write-wins memories perform worse than no memory after environment reversals. Proposes TEPA to attach explicit inspectable validity lifecycles (precedent revocation, history preservation for audit, and trial-validated re-promotion).
- **Relation to Quine:** Closely mirrors Quine's design philosophy: preserving superseded/revoked history in immutable JSONL logs while preventing stale active nodes (`validity=out`, `retracted`, `deprecated`, `rejected`) from silently anchoring active decisions.

## 5. Spec-Driven Development, ADRs, and Coding-Agent Decision Drift

### 21. Ambig-SWE: Interactive Agents to Overcome Underspecificity in Software Engineering
- **Authors:** Sanidhya Vijayvargiya, Xuhui Zhou, Akhila Yerukola, Maarten Sap, Graham Neubig
- **Venue & Year:** *ICLR 2026* / `arXiv:2502.13069v3` (2025/2026)
- **Identifier / URL:** `arXiv:2502.13069` · https://arxiv.org/abs/2502.13069 · full HTML https://arxiv.org/html/2502.13069v3 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Constructs Ambig-SWE (underspecified SWE-Bench Verified variants) showing that LLMs struggle to recognize incomplete specifications and rarely initiate clarification unprompted, yet targeted clarification yields up to 74% resolution gains while rigid protocols reduce adaptability.
- **Relation to Quine:** Validates Quine's Dialogue Protocol Rules 14–15 ("silence/whatever is not confirmation; when in doubt, ask again") and supports testing whether explicit belief gaps (`conjecture` + open options) nudge agents toward higher-gain clarification turns.

### 22. Rediscovering Architectural Decision Records: How Persistent Design Context Improves LLM Code Generation
- **Authors:** Shingo Kitayama
- **Venue & Year:** TechRxiv preprint, 2026
- **Identifier / URL:** DOI `10.36227/techrxiv.177205025.54351571/v2` · https://doi.org/10.36227/techrxiv.177205025.54351571/v2 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Compares vanilla `CLAUDE.md` vs. an MCP-backed ADR tool (`sqlew`) in a controlled multi-turn TypeScript build, reporting 10.1%–14.6% time savings and showing that preserving design *rationale* triggers stronger compliance (16–25 spontaneous E2E tests vs. 0) than static rules alone.
- **Relation to Quine:** Most closely adjacent controlled experiment for Quine's `evaluation-plan.md` strong baseline (`AGENTS.md + ADR`). Quine extends passive ADR rationale storage with causal invalidation (`depends`/`under`), falsifiable evidence, ambiguous-reply rejection, and CLI-first non-MCP integration.

### 23. SWE-Interact: Reimagining SWE Benchmarks as User-Driven Long-Horizon Coding Sessions
- **Authors:** Mohit Raghavendra, Anisha Gunjal, Aakash Sabharwal, Yunzhong He
- **Venue & Year:** Preprint `arXiv:2606.30573v1`, 2026
- **Identifier / URL:** `arXiv:2606.30573` · https://arxiv.org/abs/2606.30573 · full HTML https://arxiv.org/html/2606.30573v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Evaluates coding agents via persona-conditioned user simulators that reveal requirements progressively and request mid-session revisions, finding frontier resolve rates drop roughly in half (~50% single-turn -> ~25% multi-turn) due to over-agentic edits and requirement forgetting.
- **Relation to Quine:** Directly justifies our scripted simulated-user methodology in `evaluation-plan.md` to avoid within-subject human learning bias while measuring requirement forgetting and late-change churn.

### 24. Thinking-in-Bets at Test Time Reduces Sycophantic Revisions in LLM Agents
- **Authors:** Nghi D. Q. Bui
- **Venue & Year:** Preprint `arXiv:2610.34654v1`, 2026
- **Identifier / URL:** `arXiv:2610.34654` · https://arxiv.org/abs/2610.34654 · full HTML https://arxiv.org/html/2610.34654v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Shows agents abandon tested work upon mistaken user criticism or ignore real bugs under naive firmness rules, whereas writing an explicit per-claim checklist with checks and confidence before reading feedback cuts unnecessary edits by 38%–60% on multi-turn coding tasks. Notably, Appendix D.2 warns that generic complaints must not pollute later records as verified evidence.
- **Relation to Quine:** Directly motivates `quine apply` pre-commit inspection, per-claim provenance distinguishing verified test evidence (`experiment`) from user pushback (`human_utterance`), and avoiding sycophantic silent abandonment of settled options without explicit `reopen_reason`.

### 25. Termination Lag: Coding Agents Solve Early but Stop Late
- **Authors:** Musa Cim, Burak Topcu, Mahmut Taylan Kandemir
- **Venue & Year:** Preprint `arXiv:2611.14960v1`, 2026
- **Identifier / URL:** `arXiv:2611.14960` · https://arxiv.org/abs/2611.14960 · full HTML https://arxiv.org/html/2611.14960v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Tracks intermediate patches across five models and three SWE-bench variants, finding 38%–82% of solved runs already pass on their initial source edit yet continue running for a median 35%–60% of remaining steps, occasionally reverting passing fixes (1%–8%).
- **Relation to Quine:** Supports Quine's goal/evidence anchoring (`quine check` and explicit `reaffirm` / `promote`) so agents stop once confirmed requirements hold rather than drifting during unconstrained post-solution exploration.

## Reusable Evaluation Benchmarks and Comparison Baselines

Verified benchmarks and open baseline projects usable alongside Quine's evaluation plan (all accessed `2026-11-28`):

| Project / Benchmark | Primary Domain | Verified Source / Identifier | Role in Quine Evaluation |
| --- | --- | --- | --- |
| **SWE-bench / Verified** | Single-turn repo issue resolution | Jimenez et al., ICLR 2024 (`arXiv:2310.06770`, https://github.com/SWE-bench/SWE-bench) | Baseline repository harness & execution verifier primitives |
| **SWE-Bench Pro** | Long-horizon multi-file enterprise SWE | Deng et al., 2025 (`arXiv:2509.16941`) | Complex multi-file task complexity benchmark |
| **SWE-Interact** | User-driven multi-turn SWE with revisions | Raghavendra et al., 2026 (`arXiv:2606.30573`) | Scripted user simulator + progressive constraint evolution protocol |
| **Ambig-SWE** | Underspecified interactive SWE tasks | Vijayvargiya et al., ICLR 2026 (`arXiv:2502.13069`) | Measuring clarification-question triggers under Rules 14–15 |
| **SWE-chat** | In-the-wild human–agent coding sessions | Baumann et al., 2026 (`arXiv:2604.20779`) | Empirical failure-mode calibration (pushback & survival rates) |
| **STALE** | Implicit conflict & policy adaptation | Chao et al., 2026 (`arXiv:2605.06527`) | Premise resistance and stale dependency world-change test pattern |
| **Belief-R** | Defeasible ΔR belief revision | Wilie et al., 2024 (`arXiv:2406.19764`) | Micro-benchmark for non-monotonic premise updates |
| **LongMemEval** | Multi-session temporal & knowledge update | Wu et al., ICLR 2025 (`arXiv:2410.10813`, https://github.com/xiaowu0162/LongMemEval) | Knowledge-update & abstention memory baseline evaluation |
| **MADR (`adr/madr`)** | Markdown Architecture Decision Records | https://github.com/adr/madr | Core strong-baseline template (`AGENTS.md + ADR` control arm) |
| **sqlew** | MCP-backed ADR memory for coding agents | Kitayama, TechRxiv 2026 (`10.36227/techrxiv.177205025.54351571/v2`) | Closest ADR-tool baseline (MCP ADR vs. Quine CLI belief graph) |
| **Zep / Graphiti** | Temporal KG memory layer | `arXiv:2501.13956`, https://github.com/getzep/graphiti | Adjacent temporal invalidation memory baseline |
| **Letta (MemGPT)** | Stateful OS-style agent memory platform | `arXiv:2310.08560`, https://github.com/letta-ai/letta | Adjacent unstructured stateful memory system comparison |
| **HippoRAG / A-MEM** | KG-PPR & Zettelkasten memory systems | `arXiv:2405.14831`, https://github.com/OSU-NLP-Group/HippoRAG; `arXiv:2502.12110`, https://github.com/WujiangXu/A-mem | Adjacent autonomous memory-linking baselines |

## Pending Verification Leads (Not Included in Numbered Entries Above)

These works are foundational or directly cited by verified papers above, but either lacked open abstracts/full text in Crossref/OpenAlex/Semantic Scholar during this offline verification run or had only secondary citations without fetched primary repository metadata:

- **Jon Doyle (1979):** *A truth maintenance system*, *Artificial Intelligence* 12(3):231–272 (`10.1016/0004-3702(79)90008-0` verified via Crossref; publisher abstract/full text unavailable in open APIs).
- **Johan de Kleer (1986):** *An assumption-based TMS*, *Artificial Intelligence* 28(2):127–162 (`10.1016/0004-3702(86)90080-9` verified via Crossref; abstract/full text unavailable in open APIs).
- **Phan Minh Dung (1995):** *On the acceptability of arguments and its fundamental role in nonmonotonic reasoning, logic programming and n-person games*, *Artificial Intelligence* 77(2):321–357 (`10.1016/0004-3702(94)00041-x` verified via Crossref; abstract/full text unavailable in open APIs).
- **Luc Moreau et al. (2010/2011):** *The Open Provenance Model core specification (v1.1)*, *Future Generation Computer Systems* 27(6):743–756 (`10.1016/j.future.2010.07.005` verified via Crossref; abstract/full text unavailable in open APIs).
- **Related secondary leads:** Goal Structuring Notation (Kelly & Weaver 2004 original workshop PDF), Nygard (2011 blog *Documenting Architecture Decisions*), `MemoryAgentBench` primary dataset repository (analyzed critically in Pakhomov & Nijkamp, `arXiv:2610.09193`), `SWE-Together` (evaluated in Bui, `arXiv:2610.34654`), and `HorizonBench` (evaluated in Sun & He, `arXiv:2608.01619`).
