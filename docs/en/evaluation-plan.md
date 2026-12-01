# Quine Empirical Evaluation Plan

This document specifies the empirical evaluation principles, experimental design, metrics, bias mitigations, and telemetry inventory for evaluating Quine (`quine-belief`).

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
3. **Human intervention count & review time:** Number of corrective dialogue turns, read-back revision rate (`first_reaction: edited`), and cumulative human wall-clock time spent reviewing/correcting AI drift.
4. **Artifact defect rate:** Functional bugs, failed acceptance tests, or missed constraints in final deliverable code/config.
5. **Token & step budget usage:** Input, output, and tool-call tokens consumed under an identical cap per task.
6. **`needs_review` precision & recall:** Against pre-labeled ground truth `T_affected` after world-change injections (`TP / (TP + FP)` and `TP / (TP + FN)`).

## Generalization, Bias Controls, and Reporting Commitments

- **Multi-model & multi-IDE coverage:** Evaluate across `>= 2` distinct model families (e.g., frontier reasoning vs. fast coding models) and across multiple harnesses (`Antigravity`, `Claude Code`, `Codex`, `DeepSeek Harness`) via the generated adapters.
- **Author-as-developer bias:** Since the Quine author is both tool builder and domain expert, evaluate final artifacts and decision graphs using **blind third-party grading** (evaluators do not know whether Quine or `AGENTS.md+ADR` produced a given artifact).
- **Pre-registration & honest negative reporting:** Pre-register primary hypotheses (e.g., `C8` falsifier: across `>= 5` tasks and `>= 2` models), exclusion rules, and statistical tests prior to data collection. Publish **negative, mixed, or null results** faithfully (including token overhead vs. accuracy trade-offs).
- **Publication AI-disclosure check:** Before submitting any resulting paper, verify and comply with the target conference/journal's **then-current AI writing and coding-agent disclosure policy** (do not hardcode transient policy rules in advance).

## Dogfood Reproducibility & CI Consistency Policy

For self-hosting integrity, `tools/rebuild_dogfood.py` rebuilds the repository's belief store deterministically from `seed/build_seed.py`, committed ops batches (`dogfood/ops/0001-t4-nodes.json`, `dogfood/ops/0002-t5-nodes.json`, `dogfood/ops/0003-t7-nodes.json`, `dogfood/ops/0004-post-push-fact.json`), and checked-in probe/legacy appends:

- **Graph-state parity (mandatory in tests/CI):** Running `rebuild_dogfood.py --check-temp --no-pyyaml --no-pypi --no-github` (offline-safe in CI) **must** match the committed `dogfood/` store identically across all offline/core nodes (`G1`–`G6`, `D1`–`D30`, `F1`–`F10`, `F12`, `C1`–`C8`, `Q1`–`Q2`), all edge endpoints/types/states, `delegated`, `scope_universal`, `question_status`, `hearsay_only`, and `blocked_by_open_question`.
- **Allowed CI vs. committed differences:** Exact event JSONL **bytes** differ across runs because event timestamps (`ts`), random event ID suffixes, and optional live network probe evidence (`PyYAML` / `PyPI` / GitHub `yeleo/Quine` probe `F11` when `--no-pyyaml` / `--no-pypi` / `--no-github` flags or network isolation apply) depend on wall-clock time and live network availability. Offline core nodes must still agree 100% in structure and derived states.

## Telemetry & Data Inventory

| Data Item | Status in Quine (`v0.4.0`) | Required Addition for Study Harness |
| --- | --- | --- |
| Committed events (`node`, `option`, `edge`, `evidence`, `defeater`, `search`, `question`) with `ts`, `actor`, `source`, and `source.confirmation` | **Emitted** in `quine-data/events/YYYY-MM.jsonl` | None (add experiment run/task session ID metadata externally or via `tags`) |
| `delegated` counts & post-hoc `human_utterance` `reaffirm` clearance | **Emitted** in logs + `card` / `tree` | None |
| Active check diagnostics (`NODE_OUT_UNRESOLVED`, `NEEDS_REVIEW`, `REOPEN_WITHOUT_REASON`, `UNRESOLVED_EDGE`, `QUOTE_NOT_FOUND`, `SENSITIVE_PATTERN`, `HEARSAY_ONLY`, `OPEN_QUESTION_BLOCKS`, `TESTIMONY_NO_BASIS`, `NO_CONFIRMATION`) | **Emitted** via `quine check --json` | Periodic snapshot collector per dialogue turn (harness-side) |
| `quine apply` preview/commit/rejected counts, rejection error codes, op-type counts, and `first_reaction` (`accepted_as_is` / `edited`) ratios | **Built-in in `0.4.0`** via `quine-data/telemetry/apply.jsonl` (`config.telemetry="on"`) and summarized by `quine stats` (never stores plaintext statements, quotes, paths, secrets, or node IDs; `first_reaction` serves as a self-reported proxy for `C1` alongside `C8` third-party grading) | External study timer for human wall-clock review latency and post-hoc diff audit |
| Read-only query frequency (`tree`, `show`, `why`, `impact`, `questions`, `stats`) | **Not logged** | Wrapper/harness invocation audit log |
| Per-turn LLM token usage, tool calls, and human wall-clock timestamps | **Out of scope of Quine core** | Captured externally by IDE/harness runner & user-study timing harness |
