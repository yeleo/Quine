# Quine Empirical Evaluation Plan

This document specifies the empirical evaluation principles, experimental design, metrics, bias mitigations, and instrumentation requirements for evaluating Quine (`quine-belief`) without altering the core codebase during T4.

## Core Thesis & Baselines

- **Primary claim (dogfood `G5` / `C8`):** Under equal human time, human effort, AI model(s), and token budget on a realistic multi-step engineering project, structured Quine belief-and-decision governance outperforms unstructured collaboration and strong lightweight baselines.
- **Required comparison baselines (never compare solely against "no guidance"):**
  1. **No-Quine baseline:** Raw chat + repository README only.
  2. **Strong Markdown/ADR baseline:** Concise `AGENTS.md` prompt discipline + structured Architecture Decision Records (MADR-style notes in repo) without dependency tracking, `validity` propagation, or CLI gates.
  3. **Adjacent tool/harness comparison:** An external open memory or workflow baseline (e.g., repo ADR linter or graph/memory baseline) on matched tasks.

## Experimental Design & World-Change Injection

- **Controlling within-subject learning effects:** A human developer cannot perform the exact same complex task twice without carrying over solution memory. Therefore:
  - **Human studies:** Use a counterbalanced **crossover design** (`AB`/`BA`) across difficulty-matched, domain-balanced coding tasks (`>= 5` tasks) so each participant completes task pair A with Quine and task pair B with the strong baseline (reversed order across cohorts).
  - **Scalable repeated trials:** Pair human studies with scripted **"simulated user" benchmarks** that hold a hidden ground-truth specification and inject progressive clarifications and challenges deterministically across many runs and seeds.
- **Controlled world-change injections:** At pre-planned dialogue checkpoints, inject realistic exogenous changes whose true affected downstream node/decision set `T_affected` is known in advance:
  - Requirement scope reversals (e.g., offline-only requirement added mid-project)
  - Dependency/runtime EOL or deprecation (e.g., Python version floor invalidated)
  - Counter-evidence refuting an earlier verified or supported claim
  Measuring how baselines vs. Quine react yields exact **miss rate** (false negatives: stale decisions missed) and **false-alarm rate** (false positives: unaffected work flagged).

## Evaluation Metrics

1. **Residual invalid-premise decisions:** Count of active implemented design decisions or assumptions in final artifacts that still depend on invalidated or contradicted premises (`out-unresolved` equivalent).
2. **Silent rejected-option re-proposals:** Number of times a rejected option or requirement is re-proposed by the agent without acknowledging prior rejection or providing new `reopen_reason`.
3. **Human intervention count & review time:** Number of corrective dialogue turns and cumulative human wall-clock time spent reviewing/correcting AI drift.
4. **Artifact defect rate:** Functional bugs, failed acceptance tests, or missed constraints in final deliverable code/config.
5. **Token & step budget usage:** Input, output, and tool-call tokens consumed under an identical cap per task.
6. **`needs_review` precision & recall:** Against pre-labeled ground truth `T_affected` after world-change injections (`TP / (TP + FP)` and `TP / (TP + FN)`).

## Generalization, Bias Controls, and Reporting Commitments

- **Multi-model & multi-IDE coverage:** Evaluate across `>= 2` distinct model families (e.g., frontier reasoning vs. fast coding models) and across multiple harnesses (`Antigravity`, `Claude Code`, `Codex`, `DeepSeek Harness`) via the generated adapters.
- **Author-as-developer bias:** Since the Quine author is both tool builder and domain expert, evaluate final artifacts and decision graphs using **blind third-party grading** (evaluators do not know whether Quine or `AGENTS.md+ADR` produced a given artifact).
- **Pre-registration & honest negative reporting:** Pre-register primary hypotheses (e.g., `C8` falsifier: across `>= 5` tasks and `>= 2` models), exclusion rules, and statistical tests prior to data collection. Publish **negative, mixed, or null results** faithfully (including token overhead vs. accuracy trade-offs).
- **Publication AI-disclosure check:** Before submitting any resulting paper, verify and comply with the target conference/journal's **then-current AI writing and coding-agent disclosure policy** (do not hardcode transient policy rules in advance).

## Telemetry & Data Inventory (Design Specification Only)

| Data Item | Status in Quine Today (`v0.3.0`) | Required Addition for Study Harness |
| --- | --- | --- |
| Committed events (`node`, `option`, `edge`, `evidence`, `defeater`, `search`) with `ts`, `actor`, `source` | **Already emitted** in `quine-data/events/YYYY-MM.jsonl` | None (add experiment run/task session ID metadata externally or via `tags`) |
| `delegated` counts & post-hoc `human_utterance` `reaffirm` clearance | **Already emitted** cleanly in logs + `card` / `tree` | None |
| Active check diagnostics (`NODE_OUT_UNRESOLVED`, `NEEDS_REVIEW`, `REOPEN_WITHOUT_REASON`, `UNRESOLVED_EDGE`, `QUOTE_NOT_FOUND`, `SENSITIVE_PATTERN`) | **Already emitted** via `quine check --json` | Periodic snapshot collector per dialogue turn (harness-side) |
| `quine apply` preview runs, digest confirmation latency & churn | **Not persisted** (preview is strictly read-only) | Opt-in study telemetry wrapper logging preview counts, digests, and commit latency |
| Gate & redaction rejection counts (`HUMAN_GATE_VIOLATION`, `AMBIGUOUS_CONFIRMATION`, `DIGEST_MISMATCH`, `SENSITIVE_DATA_DETECTED` codes only — zero secrets) | **Ephemeral exit code `1` only** (not persisted) | CLI study-mode telemetry counter logging error code + op type cleanly |
| Read-only query frequency (`tree`, `show`, `why`, `impact`) | **Not logged** | Wrapper/harness invocation audit log |
| Per-turn LLM token usage, tool calls, and human wall-clock timestamps | **Out of scope of Quine core** | Captured externally by IDE/harness runner & user-study timing harness |
