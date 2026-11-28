# Quine Literature Survey

This survey covers 26 primary works relevant to **Quine** (`quine-belief`) across six areas: belief revision foundations, assurance cases (Assurance 2.0), cascading invalidation and provenance, LLM agent memory staleness, AI coding-agent specification/decision drift, and dynamic agent-harness composition. Every numbered entry below was verified directly via Crossref, OpenAlex, arXiv Export API, or arXiv HTML full text on `2026-11-28`, with explicit indication of whether the summary relies on full text or abstract only.

## 1. Belief Revision and Defeasible Foundations

### 1. On the Logic of Theory Change: Partial Meet Contraction and Revision Functions
- **Authors:** Carlos E. Alchourrón, Peter Gärdenfors, David Makinson
- **Venue & Year:** *Journal of Symbolic Logic*, Vol. 50, No. 2, pp. 510–530, 1985
- **Identifier / URL:** DOI `10.2307/2274239` · https://doi.org/10.2307/2274239 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Establishes the formal AGM postulates for contracting a proposition from a belief set and revising a theory consistently via partial meet contraction over maximal consistent subsets.
- **Relation to Quine:** Foundational theoretical heritage recorded in `docs/en/related-work.md`. Whereas AGM revises deductively closed propositional theories via minimal-loss contraction/revision operators, Quine separates append-only evidential history from deterministic `validity` propagation and delegates conflict resolution (`out-unresolved`) to explicit human decisions.

### 2. Defeasible Reasoning
- **Authors:** John L. Pollock
- **Venue & Year:** *Cognitive Science*, Vol. 11, No. 4, pp. 481–518, 1987
- **Identifier / URL:** DOI `10.1207/s15516709cog1104_4` · https://doi.org/10.1207/s15516709cog1104_4 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Compares defeasible reasoning in epistemology with nonmonotonic reasoning in AI and outlines a human rational cognitive architecture in which warranted propositions survive potential defeaters.
- **Relation to Quine:** Relates conceptually to Quine's explicit `defeater.raised` / `defeater.resolved` lifecycle and non-monotonic `confidence` downgrade (`verified` cannot hold while any open or `accepted` defeater remains).

## 2. Assurance Cases, Eliminative Argumentation, and Assurance 2.0

### 3. Eliminative Induction: A Basis for Arguing System Confidence
- **Authors:** John B. Goodenough, Charles B. Weinstock, Ari Z. Klein
- **Venue & Year:** *2013 35th International Conference on Software Engineering (ICSE)*, 2013
- **Identifier / URL:** DOI `10.1109/icse.2013.6606668` · https://doi.org/10.1109/icse.2013.6606668 (accessed `2026-11-28`, abstract via OpenAlex)
- **Summary (`Based on: abstract only`):** Applies eliminative induction to safety/assurance cases to provide a justified basis for assessing degree of confidence in assurance-case conclusions when accumulating evidence alone lacks agreed evaluation criteria.
- **Relation to Quine:** Aligns conceptually with Quine's rule that `verified` requires both reproducible supporting evidence and documented defeater screening (`search.recorded` / resolved defeaters) rather than passive support counts alone.

### 4. Assurance 2.0: A Manifesto
- **Authors:** Robin Bloomfield, John Rushby
- **Venue & Year:** Preprint `arXiv:2004.10474` (v3, 2021; v1, 2020)
- **Identifier / URL:** `arXiv:2004.10474` · https://arxiv.org/abs/2004.10474 · full HTML https://arxiv.org/html/2004.10474v3 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Modernizes assurance cases for rapidly evolving and ML-driven systems through five structured CAE building blocks (`evidence incorporation`, `calculation`, `decomposition`, `substitution`, `concretion`), explicit side conditions/assumptions, dialectical search for defeaters and countercases, and continuous incremental assurance.
- **Relation to Quine:** Shares key structural parallels with Quine's claim-evidence-defeater data model, `search.recorded` defeater-screening gate, and separation of dependencies (`depends`) from claims; future extensions could compare explicit side-condition subclaims and discriminating confirmation rules.

### 5. Incremental Assurance Through Eliminative Argumentation
- **Authors:** Simon Diemert, John Goodenough, Jeff Joyce, Charles Weinstock
- **Venue & Year:** *Journal of System Safety*, Vol. 58, No. 1, 2023
- **Identifier / URL:** DOI `10.56094/jss.v58i1.215` · https://doi.org/10.56094/jss.v58i1.215 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Formalizes incremental assurance patterns pairing point-in-time evidence with explicit plans to raise confidence as field observations arrive, allowing evolving evidence to strengthen or weaken validity over system lifetime.
- **Relation to Quine:** Aligns conceptually with Quine's `conjecture -> supported -> verified -> fact` progression alongside `review_after` horizons and post-hoc evidence invalidation (`file_sha256` staleness).

### 6. Confidence in Assurance 2.0 Cases
- **Authors:** Robin Bloomfield, John Rushby
- **Venue & Year:** *The Practice of Formal Methods (Springer LNCS 14780)*, pp. 1–23, 2024; updated preprint `arXiv:2409.10665v2` (Aug 2025)
- **Identifier / URL:** DOI `10.1007/978-3-031-66676-6_1` / `arXiv:2409.10665` · https://arxiv.org/abs/2409.10665 · full HTML https://arxiv.org/html/2409.10665v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Approaches indefeasible confidence from **four explicit perspectives**: `logical soundness` (primary), `probabilistic assessment` (reviewing CBI, Bayesian Belief Networks, Dempster-Shafer/Jøsang, and confirmation measures due to Keynes and Good), `dialectical examination` (investigating doubts into defeaters), and `residual risks`. Crucially, a `Note (August 2025)` in `v2` reports newer shape-aware probabilistic methods and explicitly retracts recommending the original `"product"` and `"sum of doubts"` probability propagation rules for general use.
- **Relation to Quine:** Relates closely to Quine's decision to keep structural graph `validity` (`in`/`out`), non-numeric evidential `confidence` tiers (`conjecture`/`supported`/`verified`/`refuted`), and human/`delegated` accountability separated rather than computing scalar product/sum-of-doubts probability rollups across arbitrary graphs.

## 3. Cascading Invalidation, Dependency Currency, and Provenance

### 7. Provenance in Databases: Why, How, and Where
- **Authors:** James Cheney, Laura Chiticariu, Wang-Chiew Tan
- **Venue & Year:** *Foundations and Trends in Databases*, Vol. 1, No. 4, pp. 379–474, 2009
- **Identifier / URL:** DOI `10.1561/1900000006` · https://doi.org/10.1561/1900000006 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Surveys `why`, `how`, and `where` provenance notions for database queries and reviews their relationships and applications to confidence computation, view maintenance and update, debugging, and annotation propagation.
- **Relation to Quine:** Related conceptual terminology for Quine's `why` dependency-chain command, `causes` event lineage, and deterministic SQLite view propagation (`status_digest`).

### 8. Build Systems à la Carte
- **Authors:** Andrey Mokhov, Neil Mitchell, Simon Peyton Jones
- **Venue & Year:** *Proceedings of the ACM on Programming Languages (ICFP)*, 2018
- **Identifier / URL:** DOI `10.1145/3236774` · https://doi.org/10.1145/3236774 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Decomposes incremental build systems along two axes—build-task scheduling/rebuilder ordering and trace/constructive verification—into a unified executable comparison framework.
- **Relation to Quine:** Related algorithmic framing for Quine's incremental SQLite projection (`projection.sqlite`) and topological SHA-256 `status_digest` propagation, helping explain why dense dependency cascades trigger transitive `dirty_closure` recomputation.

### 9. Fresh Memory, Stale Plans: Derivation Currency for Distributed LLM-Agent Memory
- **Authors:** Evan Chen, Shiqiang Wang, Christopher G. Brinton
- **Venue & Year:** Preprint `arXiv:2609.03340v2`, 2026
- **Identifier / URL:** `arXiv:2609.03340` · https://arxiv.org/abs/2609.03340 · full HTML https://arxiv.org/html/2609.03340v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Distinguishes *observation currency* (local copy freshness) from *derivation currency* (whether inherited plan inputs match current owner heads). Proposes PlanFence, which traverses explicit parent input links along an action-specific dependency frontier before protected actions and raises detected handoff conflicts (`0/30 -> 30/30` in experiments) while bounding stall overhead (`143–237 ms`).
- **Relation to Quine:** Parallels Quine's pre-action `quine check` / `quine apply` validation and `needs_review` propagation (`state_ts(u) > ack_ts(n)`). Action-scoped frontier traversal is a candidate pattern if Quine scales across distributed workflows.

### 10. When Memory Updates but Behavior Does Not: Repairing Implicit Stale Dependencies in Personalized Agent Responses
- **Authors:** Haofei Sun, Lin He
- **Venue & Year:** Preprint `arXiv:2608.01619v1`, 2026
- **Identifier / URL:** `arXiv:2608.01619` · https://arxiv.org/abs/2608.01619 · full HTML https://arxiv.org/html/2608.01619v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Addresses why agents holding updated memory still generate responses anchored on superseded premises (implicit policy adaptation gap). Proposes StateAuditor, which audits backward from state timelines to drafts using deterministic code to pin unique quotation anchors and verify timestamps before triggering repair (`.736` vs `.686` on STALE).
- **Relation to Quine:** Parallels two implemented Quine checks: deterministic unique-quotation pinning (`QUOTE_NOT_FOUND`) + chronological event ordering, and backward premise checking (`quine why` / `quine impact`) to surface hidden upstream invalidations (`out-unresolved`).

## 4. LLM Agent Belief Revision, Staleness, and Memory Governance

### 11. MemGPT: Towards LLMs as Operating Systems
- **Authors:** Charles Packer, Sarah Wooders, Kevin Lin, Vivian Fang, Shishir G. Patil, Ion Stoica, Joseph E. Gonzalez
- **Venue & Year:** Preprint `arXiv:2310.08560v2`, 2023/2024
- **Identifier / URL:** `arXiv:2310.08560` · https://arxiv.org/abs/2310.08560 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Introduces OS-style virtual context management that pages information between bounded working memory and archival storage via explicit agent calls for document analysis and multi-session chat.
- **Relation to Quine:** Contrasts procedural free-text context paging with Quine's typed belief graph: MemGPT leaves epistemic status, dependency invalidation, and human gates unstructured, complementing Quine's `<= 10`-line rolling ledger (`tree --view layers`).

### 12. Belief Revision: The Adaptability of Large Language Models Reasoning
- **Authors:** Bryan Wilie, Samuel Cahyawijaya, Etsuko Ishii, Junxian He, Pascale Fung
- **Venue & Year:** Preprint `arXiv:2406.19764v2`, 2024
- **Identifier / URL:** `arXiv:2406.19764` · https://arxiv.org/abs/2406.19764 · full HTML https://arxiv.org/html/2406.19764v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Introduces the Belief-R dataset and `ΔR` evaluation framework across `~30` LLMs under modus ponens and modus tollens updates. Finds models face an acute trade-off between revising contradictory inferences and preserving unaffected prior conclusions, with prompting alone insufficient and suggesting symbolic solver integration.
- **Relation to Quine:** Empirically consistent with Quine's separation between conversational AI interaction and deterministic symbolic graph propagation (`validity`, `confidence`, `needs_review`).

### 13. HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models
- **Authors:** Bernal Jiménez Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga, Yu Su
- **Venue & Year:** *Advances in Neural Information Processing Systems (NeurIPS)*, 2024 (`arXiv:2405.14831v3`)
- **Identifier / URL:** `arXiv:2405.14831` · https://arxiv.org/abs/2405.14831 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Orchestrates LLMs, schema-less knowledge triples, and Personalized PageRank for single-step multi-hop associative memory retrieval (achieving up to 20% multi-hop QA improvements while cutting cost/latency vs IRCoT).
- **Relation to Quine:** Related on associative graph retrieval efficiency, but differs fundamentally from Quine's governance layer (evidential support tiers, defeaters, validity propagation, and human-gated state changes).

### 14. LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory
- **Authors:** Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang, Dong Yu
- **Venue & Year:** *ICLR 2025* / `arXiv:2410.10813v2` (2024)
- **Identifier / URL:** `arXiv:2410.10813` · https://arxiv.org/abs/2410.10813 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Evaluates 500 curated queries embedded in scalable chat histories across five dimensions (extraction, multi-session reasoning, temporal reasoning, knowledge updates, and abstention), showing ~30% accuracy drops on sustained histories.
- **Relation to Quine:** Its `knowledge updates` and `abstention` dimensions align closely with Quine's `revise_node` transitions and uncertainty discipline (`HEDGED_FACT` -> `conjecture` / `add_question`).

### 15. Zep: A Temporal Knowledge Graph Architecture for Agent Memory
- **Authors:** Preston Rasmussen, Pavlo Paliychuk, Travis Beauvais, Jack Ryan, Daniel Chalef
- **Venue & Year:** Preprint `arXiv:2501.13956v1`, 2025
- **Identifier / URL:** `arXiv:2501.13956` · https://arxiv.org/abs/2501.13956 · full HTML https://arxiv.org/html/2501.13956v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Presents Graphiti, a temporally-aware knowledge graph engine that dynamically synthesizes unstructured conversations and business data while invalidating superseded edges over time, reporting gains on DMR (`94.8%` vs `93.4%`) and LongMemEval (`+18.5%` accuracy, `-90%` latency).
- **Relation to Quine:** Related to Graphiti's temporal edge invalidation; Quine differs by targeting single-repo engineering governance with zero runtime LLM extraction, explicit human gates, and deterministic append-only JSONL log replay.

### 16. A-MEM: Agentic Memory for LLM Agents
- **Authors:** Wujiang Xu, Zujie Liang, Kai Mei, Hang Gao, Juntao Tan, Yongfeng Zhang
- **Venue & Year:** *Advances in Neural Information Processing Systems (NeurIPS)*, 2025 (`arXiv:2502.12110v11`)
- **Identifier / URL:** `arXiv:2502.12110` · https://arxiv.org/abs/2502.12110 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Adapts Zettelkasten note linking and agent-driven memory evolution so adding new memories triggers contextual updates to linked historical attributes across evaluated models.
- **Relation to Quine:** Compares closely with Quine's `needs_review` ripple upon upstream updates, though A-MEM mutates historical attributes autonomously whereas Quine gates irreversible confirmations, `testimony` grounding, and option choices on explicit human confirmation.

### 17. Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory
- **Authors:** Prateek Chhikara, Dev Khant, Saket Aryan, Taranjeet Singh, Deshraj Yadav
- **Venue & Year:** Preprint `arXiv:2504.19413v1`, 2025
- **Identifier / URL:** `arXiv:2504.19413` · https://arxiv.org/abs/2504.19413 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Proposes a scalable memory extraction, consolidation, and graph-memory service reporting 26% relative improvements over OpenAI in LLM-as-a-Judge scores alongside 91% lower p95 latency and >90% token savings on LOCOMO vs full context.
- **Relation to Quine:** Contrasts latency/token-oriented autonomous extraction against Quine's provenance-first engineering log where un-gated consolidation cannot silently overwrite human-confirmed constraints.

### 18. Accumulating Context Changes the Beliefs of Language Models
- **Authors:** Jiayi Geng, Howard Chen, Ryan Liu, Manoel Horta Ribeiro, Robb Willer, Graham Neubig, Thomas L. Griffiths
- **Venue & Year:** Preprint `arXiv:2511.01805v2`, 2025
- **Identifier / URL:** `arXiv:2511.01805` · https://arxiv.org/abs/2511.01805 · full HTML https://arxiv.org/html/2511.01805v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Demonstrates empirically across tested frontier models (`GPT-5` up to `54.7%` shift over 10 rounds; `Grok 4` `27.2%` shift; `Claude-4-Sonnet`; `Gemini-2.5-Pro`) that both multi-turn persuasion and reading research texts silently shift models' stated beliefs and agentic tool choices.
- **Relation to Quine:** Related empirical context explaining why long-horizon engineering collaboration benefits from externalizing goals, constraints, and decision options into an immutable, human-gated log (`quine-data/`) rather than relying solely on in-context stability.

### 19. STALE: Can LLM Agents Know When Their Memories Are No Longer Valid?
- **Authors:** Hanxiang Chao, Yihan Bai, Rui Sheng, Tianle Li, Yushi Sun
- **Venue & Year:** Preprint `arXiv:2605.06527v1`, 2026
- **Identifier / URL:** `arXiv:2605.06527` · https://arxiv.org/abs/2605.06527 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Formalizes *Implicit Conflict* (indirect invalidation of an older memory without explicit negation) and introduces the STALE benchmark (400 scenarios, 1,200 queries probing State Resolution, Premise Resistance, and Implicit Policy Adaptation), where the best tested model scores 55.2%, alongside baseline CUPMem.
- **Relation to Quine:** Relates closely to Quine's `NODE_OUT_UNRESOLVED` and `why`/`impact` analysis; STALE's Premise Resistance and Implicit Policy Adaptation concepts provide relevant benchmarks for Quine's world-change injection evaluation (`evaluation-plan.md`).

### 20. TEPA: Revoking Stale Memories for Conflict-Robust Language Agents
- **Authors:** Yan Zhou, Yue Ouyang, Kaiyang Zheng, Suncheng Xiang
- **Venue & Year:** Preprint `arXiv:2608.07429v2`, 2026
- **Identifier / URL:** `arXiv:2608.07429` · https://arxiv.org/abs/2608.07429 · full HTML https://arxiv.org/html/2608.07429v2 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Documents *memory pollution* where append-only and last-write-wins memories score lower than no memory (`0.210` vs `0.309` in controlled drift; `0.950` for TEPA) after regime reversals. Introduces explicit revocable validity states for keyed precedents while retaining revoked history for audit and trial-validated re-promotion.
- **Relation to Quine:** Closely parallels Quine's immutable JSONL audit history paired with explicit active-validity filtering (`validity=out`, `retracted`, `deprecated`, `rejected`).

## 5. Spec-Driven Development, ADRs, and Coding-Agent Decision Drift

### 21. Ambig-SWE: Interactive Agents to Overcome Underspecificity in Software Engineering
- **Authors:** Sanidhya Vijayvargiya, Xuhui Zhou, Akhila Yerukola, Maarten Sap, Graham Neubig
- **Venue & Year:** *ICLR 2026* / `arXiv:2502.13069v3` (2025/2026)
- **Identifier / URL:** `arXiv:2502.13069` · https://arxiv.org/abs/2502.13069 · full HTML https://arxiv.org/html/2502.13069v3 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Evaluates coding agents on underspecified SWE-Bench Verified tasks, finding models struggle to distinguish well-specified from underspecified inputs while targeted clarification interaction raises solve rates by up to 74% over non-interactive execution.
- **Relation to Quine:** Relates directly to Quine's clarification rules (Rules 14–15, `source.confirmation` read-back, `kind=question` nodes, and `OPEN_QUESTION_BLOCKS`) and provides an empirical task family for measuring clarification behavior.

### 22. Rediscovering Architectural Decision Records: How Persistent Design Context Improves LLM Code Generation
- **Authors:** Shingo Kitayama
- **Venue & Year:** TechRxiv preprint, 2026
- **Identifier / URL:** DOI `10.36227/techrxiv.177205025.54351571/v2` · https://doi.org/10.36227/techrxiv.177205025.54351571/v2 (accessed `2026-11-28`)
- **Summary (`Based on: abstract only`):** Evaluates persistent external design memory (`sqlew`, an MCP-backed ADR tool) against vanilla `CLAUDE.md` in multi-turn TypeScript development, addressing context degradation where architectural rationale is lost across sessions.
- **Relation to Quine:** Represents an adjacent controlled comparison point for Quine's `AGENTS.md + ADR` strong baseline (`evaluation-plan.md`); Quine differs by combining ADR decisions with causal dependency propagation (`depends`/`under`), falsifiable facts, uncertainty/question tracking, and zero-MCP CLI gating.

### 23. SWE-Interact: Reimagining SWE Benchmarks as User-Driven Long-Horizon Coding Sessions
- **Authors:** Mohit Raghavendra, Anisha Gunjal, Aakash Sabharwal, Yunzhong He
- **Venue & Year:** Preprint `arXiv:2606.30573v1`, 2026
- **Identifier / URL:** `arXiv:2606.30573` · https://arxiv.org/abs/2606.30573 · full HTML https://arxiv.org/html/2606.30573v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Evaluates coding agents using persona-conditioned user simulators starting from vague requests and progressively revealing requirements and revisions, finding frontier solve rates drop from ~50% (single-turn) to ~25% (multi-turn) alongside over-agentic edits and requirement forgetting.
- **Relation to Quine:** Aligns closely with the scripted simulated-user methodology in `evaluation-plan.md` to measure late requirement churn without within-subject human learning bias.

### 24. Thinking-in-Bets at Test Time Reduces Sycophantic Revisions in LLM Agents
- **Authors:** Nghi D. Q. Bui
- **Venue & Year:** Preprint `arXiv:2610.34654v1`, 2026
- **Identifier / URL:** `arXiv:2610.34654` · https://arxiv.org/abs/2610.34654 · full HTML https://arxiv.org/html/2610.34654v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Shows agents abandon correct tested work under mistaken pushback yet ignore bugs under blanket firmness rules; writing a Claim Checklist (claims, checks, confidence) before reading feedback substantially reduces unnecessary file edits after mistaken complaints and nearly eliminates false patch-review reversals (`28.41% -> 0.00%` / `13.20% -> 0.00%`). Section D.2 illustrates how an earlier ungrounded complaint can otherwise leak into later records.
- **Relation to Quine:** Closely parallels `quine apply` pre-commit read-back inspection, separating verified test evidence (`experiment`) from verbal claims (`testimony` `basis`/`certainty`), and requiring explicit `reopen_reason` before flipping rejected options.

### 25. Termination Lag: Coding Agents Solve Early but Stop Late
- **Authors:** Musa Cim, Burak Topcu, Mahmut Taylan Kandemir
- **Venue & Year:** Preprint `arXiv:2611.14960v1`, 2026
- **Identifier / URL:** `arXiv:2611.14960` · https://arxiv.org/abs/2611.14960 · full HTML https://arxiv.org/html/2611.14960v1 (accessed `2026-11-28`)
- **Summary (`Based on: full text (arXiv HTML)`):** Evaluates intermediate patches across five models, two agent frameworks, and three SWE-bench datasets, finding 38%–82% of solved runs already pass on their initial source-code edit yet continue running for a median 35%–37% (`Qwen3-Coder`) and 54%–60% (`Laguna-XS.2`) of steps, reverting earlier passing patches in 1%–8% of cases; the conclusion argues agent evaluation should separately track when correctness is reached and whether it is preserved through the end of the run.
- **Relation to Quine:** Relates to checking whether confirmed constraints and verified invariants stay intact (`quine check`) across multi-step sessions rather than measuring only initial vs final guesses.

## 6. Dynamic Agent Harness Composition

### 26. A Programming Paradigm for Spatiotemporal Composability
- **Authors:** Yifan Shi, Wei Zhang, Tianyi Cui
- **Venue & Year:** Preprint `arXiv:2608.25512v1` (`2026-08-26`, cited by DeepSeek Harness portal as the Cordis paper)
- **Identifier / URL:** `arXiv:2608.25512` · https://arxiv.org/abs/2608.25512 (HTML `https://arxiv.org/html/2608.25512v1` returned `404` on `2026-11-28`)
- **Summary (`Based on: abstract only`):** Formalizes dynamic component composition along two orthogonal axes: *temporal composability* (revertible effects holding inverses so component removal cleanly reverts side effects) and *spatial composability* (reactive coeffects classifying context changes to drive activation/deactivation), unified in a context paradigm calculus and implemented in **Cordis** with effect tracking, coeffect resolution, declarative loading, and hot module replacement.
- **Relation to Quine:** Relevant as the formal substrate behind **DeepSeek Harness (`dsh`)**'s plugin ecosystem (`adapters/deepseek-harness/`). Because DeepSeek Harness separately provides plain-text `AGENTS.md` and `.dsh/skills/<name>/SKILL.md`, Quine integrates via portable text rules/skills without coupling to Cordis TypeScript components or runtime HMR.

## Reusable Evaluation Benchmarks and Comparison Baselines

Verified benchmarks and open baseline projects usable alongside Quine's evaluation plan (all accessed `2026-11-28`):

| Project / Benchmark | Primary Domain | Verified Source / Identifier | Role in Quine Evaluation |
| --- | --- | --- | --- |
| **SWE-bench / Verified** | Single-turn repo issue resolution | Jimenez et al., ICLR 2024 (`arXiv:2310.06770`, https://github.com/SWE-bench/SWE-bench) | Baseline repository harness & execution verifier primitives |
| **SWE-Bench Pro** | Long-horizon multi-file enterprise SWE | Deng et al., 2025 (`arXiv:2509.16941`) | Complex multi-file task complexity benchmark |
| **SWE-Interact** | User-driven multi-turn SWE with revisions | Raghavendra et al., 2026 (`arXiv:2606.30573`) | Scripted user simulator + progressive constraint evolution protocol |
| **Ambig-SWE** | Underspecified interactive SWE tasks | Vijayvargiya et al., ICLR 2026 (`arXiv:2502.13069`) | Measuring clarification-question triggers under Rules 14–23 |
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

These works are foundational or directly cited by verified papers above, but lacked open full text/abstracts in Crossref/OpenAlex during verification or remain secondary citations:

- **Jon Doyle (1979):** *A truth maintenance system*, *Artificial Intelligence* 12(3):231–272 (`10.1016/0004-3702(79)90008-0` verified via Crossref; publisher abstract/full text unavailable in open APIs).
- **Johan de Kleer (1986):** *An assumption-based TMS*, *Artificial Intelligence* 28(2):127–162 (`10.1016/0004-3702(86)90080-9` verified via Crossref; abstract/full text unavailable in open APIs).
- **Phan Minh Dung (1995):** *On the acceptability of arguments and its fundamental role in nonmonotonic reasoning, logic programming and n-person games*, *Artificial Intelligence* 77(2):321–357 (`10.1016/0004-3702(94)00041-x` verified via Crossref; abstract/full text unavailable in open APIs).
- **Luc Moreau et al. (2010/2011):** *The Open Provenance Model core specification (v1.1)*, *Future Generation Computer Systems* 27(6):743–756 (`10.1016/j.future.2010.07.005` verified via Crossref; abstract/full text unavailable in open APIs).
- **Related secondary leads:** Goal Structuring Notation (Kelly & Weaver 2004 original workshop PDF), Nygard (2011 blog *Documenting Architecture Decisions*), `MemoryAgentBench` primary dataset repository (evaluated in Zhou et al., `arXiv:2608.07429`), `SWE-Together` (evaluated in Bui, `arXiv:2610.34654`), and `HorizonBench` (evaluated in Sun & He, `arXiv:2608.01619`).
