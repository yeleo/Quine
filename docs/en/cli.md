# Quine CLI Reference

## Global Flags

All subcommands accept the following flags (either before or after the subcommand):

- `--root <DIR>`: Target project root directory containing `quine-data/` (default: `.`).
- `--lang {en,zh}`: Output language (`--lang` > `QUINE_LANG` env var > system locale > `en`). CLI `--help` pages are currently provided in English only.
- `--json`: Emit single-line JSON output containing `"schema_version": "2.0"`, `"ok"`, `"command"`, `"code"`, and localized `"message"`. Keys and `"code"` remain stable English identifiers across locales.
- `--version`: Print `quine <version>` (from `__version__`) and exit `0` without requiring a subcommand.

## Exit Codes

- `0`: Success (including `check` with warnings only).
- `1`: Business rule or gate failure (validation rejection on `append`, `check` errors, `card --verify` mismatch, missing node ID, invalid simulation kind, or `pack --max-chars` budget smaller than the un-trimmable floor `PACK_BUDGET_TOO_SMALL`).
- `2`: Invalid CLI arguments, missing environment preconditions (e.g., `quine-data` not initialized), or unexpected runtime errors (always one clear line, never prints a traceback).

## Commands

- `quine init`: Idempotently creates `quine-data/{events,views,.cache}`, `quine-data/config.json` (default `{"redaction": "on", "telemetry": "on"}`), and `.gitignore` (`.cache/` and `telemetry/`). Never overwrites existing files.
- `quine apply [--file F] [--actor-type ai|human] [--actor-id ID] [--model M] [--commit --expect-digest D] [--allow-sensitive "reason"]`: Recommended high-level batch operations command (`schema: "quine-ops/1"`). Reads from `--file` or `stdin`, resolves `actor` from CLI flags > `QUINE_ACTOR_TYPE/ID/MODEL` > default `{"type":"ai","id":"unspecified"}` (emitting a 1-line notice), auto-fills `id`, `ts` (+1ms increments per event in batch), `causes`, and `file_sha256`, and records one privacy-safe invocation summary line to `quine-data/telemetry/apply.jsonl` whenever `telemetry="on"`.
  - Default mode is read-only preview: validates all operations sequentially in memory (later ops may reference nodes created earlier in the same batch; failures abort the whole batch at exit `1` naming the 1-based operation index), displays operation count, new nodes, human-gated operations, per-op resolved `source`, and a canonical SHA-256 `digest` over `(ops + actor)`.
  - Adding `--commit --expect-digest <D>` locks the store, re-validates against current disk state, verifies `<D>` matches the canonical digest (otherwise rejects at exit `1`), and writes all events atomically with `fsync`.
- `quine ops-schema`: Prints `quine-ops/1` format specification and required/optional fields for all 20 operations (`add_node`, `assert_fact`, `add_question`, `answer_question`, `drop_question`, `revise_node`, `promote`, `deprecate_node`, `add_evidence`, `retract_evidence`, `raise_defeater`, `resolve_defeater`, `record_search`, `link`, `resolve_edge`, `link_under`, `resolve_under`, `define_option`, `set_option_state`, `reaffirm`).
- `quine ops-example [op_name]`: Prints a ready-to-use `quine-ops/1` JSON example (the default 5-step starter workflow follows `--lang en|zh`; single-operation examples remain in English).
- `quine next-id <kind>`: Returns the next unused node ID (`<PREFIX><max+1>`) for `goal` (`G`), `fact` (`F`), `conjecture` (`C`), `decision` (`D`), or `question` (`Q`).
- `quine append [--file F] [--allow-sensitive "reason"]`: Validates low-level JSON/JSONL events from file or `stdin`, auto-fills `id`, `ts`, and `file_sha256`, enforces the same human gates, `source.confirmation` gate, ambiguity filter, and redaction rules as `quine apply`, and atomically appends to `quine-data/events/YYYY-MM.jsonl`.
- `quine rebuild [--full]`: Incrementally updates `projection.sqlite` from the replay cursor, or performs a `--full` rebuild (automatically falls back to full rebuild if logs diverged or `PROJECTION_SCHEMA_VERSION` changed from an older cache). Unknown event types or `schema_v` emit `ERROR` and are skipped without crashing.
- `quine show <ID> [--now ISO]`: Shows complete derived state for node `<ID>`, including `scope_universal`, `why_it_matters`, `question_status`, `answer_node`, `hearsay_only`, `blocked_by_open_question`, evidence `basis`/`certainty`/`told_by`, `selection`, `revisit_if`, `options`, `under`, `needs_review`, and `delegated`.
- `quine why <ID> [--now ISO]`: Strictly read-only upward explanation along `confirmed depends` and `confirmed under` edges, showing each layer's `id`, `kind`, `confidence`, `validity`, and badges (including `delegated`, `hearsay_only`, `blocked_by_open_question(...)`, `status=...`), highlighting `out` nodes, and stating the final invalidation conclusion at the end.
- `quine card <ID>`: Returns conclusion card `{id, kind, statement, scope, scope_universal, question_status, answer_node, confidence, validity, needs_review, delegated, hearsay_only, blocked_by_open_question, options, under, depends, evidence_counts, status_digest}` where `status_digest` incorporates `hearsay_only` and `blocked_by_open_question` when active alongside `(validity, confidence, last_event, needs_review, delegated, options, under, upstream_digests)`.
- `quine card --verify <ID> <digest>`: Exits `0` if digest matches, `1` otherwise.
- `quine impact [<ID>] [--simulate refute|deprecate | --simulate-option <DECISION_ID> <KEY>]`: Strictly read-only impact analysis separating `will_be_out`, `restored`, `will_need_review`, and `possible` (via `proposed`/`investigating` edges), each with evidence counts. `--simulate-option` flips an option in memory (`chosen -> rejected`, otherwise `-> chosen`), temporarily allowing two `chosen` options even under `selection=single`.
- `quine tree [--depth N] [--only-issues] [--delegated] [--kind K] [--now ISO]`: Renders the decision forest rooted at nodes without a `confirmed under` edge, listing decision options before their attached child nodes, badges (`needs_review`, `conflict`, `review_due`, `out-unresolved`, `delegated`, `hearsay_only`, `blocked_by_open_question(...)`), first 60 characters of statement, and indented `depends` notes.
  - `quine tree --from <ID> --direction up|down [--depth N] [--now ISO]`: Expands the upstream (`up`, what `<ID>` depends on) or downstream (`down`, what depends on `<ID>`) dependency tree starting from `<ID>`, expanding repeated nodes only once and labeling duplicates `(see above)`. Cannot combine with `--delegated`. Note: `--root <DIR>` always denotes the project directory containing `quine-data/`.
  - `quine tree --view layers [--only-issues] [--delegated] [--kind K] [--now ISO]`: Lists nodes in `goal -> decision -> question -> conjecture -> fact` layers, one node per line with its dependency IDs.
- `quine questions [--open] [--json]`: Lists `question` nodes, their derived status (`open | answered | dropped`), `why_it_matters`, `answer_node`, and currently blocked `decision` IDs (`--open` restricts to open questions).
- `quine stats [--json]`: Summarizes `quine apply` telemetry from `quine-data/telemetry/apply.jsonl`: preview counts, commit counts, rejected total and breakdown by error code, and `readback` `accepted_as_is` / `edited` counts and ratios (over confirmations reporting `first_reaction`).
- `quine check [--now ISO] [--verbose] [--transcript FILE ...]`: Validates directly against event logs and disk evidence files. Human output aggregates findings by `code` (one line per code with up to 3 examples); `--verbose` prints every finding individually. JSON output preserves complete `errors`, `warnings`, and `findings` lists alongside `counts` summaries. Optional repeatable `--transcript FILE` (normalized JSONL with `{role, text|content}`) verifies that `actor.type=ai` `source.kind=human_utterance` `source.quote` and `confirmation.quote` (whitespace-normalized) appear in `role=user` messages (see [`docs/en/trust-model-transcripts.md`](trust-model-transcripts.md)).
  - **ERROR** (exit `1`): Envelope/payload validation errors, dangling `causes`, combined `confirmed depends`/`under` cycles, active `conflict`, `NODE_OUT_UNRESOLVED` (non-deprecated, non-refuted node whose `validity=out` originates from an invalidated upstream premise or non-chosen option, showing the invalidation chain), unchanged `file_sha256` with non-unique `excerpt`, missing/sandbox-violating active evidence file, unknown replay types/versions.
  - **WARN** (exit `0` if no errors): `NEEDS_REVIEW`, `review_due` (non-deprecated nodes), evidence `scope` conflict, re-proposed rejected edge missing `reopen_reason`, changed evidence `file_sha256` (`STALE`, reporting whether `excerpt` is still present), `source.kind=conversation_summary` events, `NO_CONFIRMATION` (legacy AI `human_utterance` events missing `source.confirmation`), `TESTIMONY_NO_BASIS` (legacy testimony lacking `basis`/`certainty`), `HEARSAY_ONLY` (`fact` nodes backed solely by `told_by` testimony), `OPEN_QUESTION_BLOCKS` (`decision` nodes blocked by an `open` question via `confirmed depends`), `QUOTE_REUSED` (heuristic warning when the same whitespace-normalized `confirmation.quote` spans `>= 3` events — merging an `evidence.added` with its causal precursor on the same `subject` and confirmation quote — and `>= 2` distinct subjects, emitting only event count, subject count, and first 3 event IDs without echoing quote text), `QUOTE_NOT_FOUND` (when `source.ref` is a repo-relative path and `source.quote` or distinct `source.confirmation.quote` does not uniquely match), `QUOTE_NOT_IN_TRANSCRIPT` (when `--transcript` is supplied and an AI `human_utterance` quote/confirmation does not match any `role=user` message, emitting only event IDs and counts without echoing content), `SENSITIVE_PATTERN` hits in existing logs (emitting only `event_id` and pattern name, never secret content), and unresolved (`proposed`/`investigating`) edges.
  - **Handling `WARN [HEARSAY_ONLY]`:**
    - *Meaning:* Triggers on a `fact` node that has at least one un-retracted `result="supports"` evidence record when all active `supports` evidence items have `kind="testimony"` and `basis="told_by"`.
    - *Exit code:* `WARN` only — it does **not** affect the `quine check` exit code (`quine check` still exits `0` unless an `ERROR` is also present).
    - *How to clear:* Use `quine apply` with `add_evidence` (`result="supports"`) to attach non-hearsay supporting evidence—typically firsthand verifiable evidence (`kind="document"` with `path` + `excerpt`, `kind="observation"`, or `kind="experiment"`), or `kind="testimony"` with a non-`told_by` `basis` such as `observed_firsthand`.
- `quine render`: Generates `quine-data/views/tree.md` and `quine-data/views/cards.md`.
- `quine doctor`: Reports Python version, SQLite version, FTS5 availability, and `quine-data` status.
- `quine pack [--now ISO] [--format md|json] [--max-chars N]`: Strictly read-only, deterministic session context pack built directly from event logs without reading wall-clock time or writing `events/`, `.cache/`, `views/`, or `telemetry/`. Reports project directory basename only (never full paths), computes SHA-256 over sorted event files, and includes `7. Active Conjectures` (`活跃猜想`) listing all non-deprecated, `validity == "in"`, non-`refuted` `conjecture` nodes (ID, confidence, badges, statement, falsifier, source).
  - `--now ISO`: Overrides baseline time `as_of` (defaults to the last event timestamp, or `null`/`(none)` on an empty store) and passes `as_of` to internal checks; invalid timestamps fail at exit `2`.
  - `--format md|json`: Selects Markdown (default) or single-line JSON (`--format json` is equivalent to global `--json`; combining `--json` with `--format md` exits `2`).
  - `--max-chars N`: Positive integer character budget (`<= 0` exits `2`) applied to serialized output (`md` or compact `json`, preserving JSON validity and adding `truncated_count`/`section_counts`). Never truncates `0. New-Session Notice` or `1. Header Summary` (including the baseline-time caveat and historical provenance warning count inspected via `quine check --verbose`); trims tail-backwards in priority order `referenced_nodes -> active_conjectures -> conclusions -> refuted -> todos (UNRESOLVED_EDGE, then non-blocking WARN/derived, then ERROR) -> decisions (normal, then conflict/needs_review/blocked) -> open_questions -> goals` (passive references drop first, followed by unverified active conjectures before settled facts, negative boundaries, and active decisions). Budgets below the un-trimmable floor fail at exit `1` with `PACK_BUDGET_TOO_SMALL` and report the exact minimum usable budget.

### Example: `quine --root dogfood --lang en pack --max-chars 2500`

```markdown
# Quine Context Pack: dogfood

## 0. New-Session Notice

- Human-gated events (resolving depends/under edges, defining/setting options, deprecating/reaffirming nodes, revising decision statement/scope, testimony evidence, changing kind, answering/dropping questions) require presenting a readable summary and receiving explicit human confirmation in the current turn before writing.
- All writes must run read-only `quine apply` preview first, present the summary and `digest`, and commit only via `--commit --expect-digest <digest>` after confirmation; never hand-edit event logs.
- Never fabricate, alter, or reuse human `source.quote` or `source.confirmation.quote`; annotate relayed, summarized, derived, and delegated sources truthfully, never presenting a relay as direct speech.
- Record uncertain/hedged statements as `conjecture` (with a `falsifier`) and unknowns as `question` (linked to blocked decisions); AI executes all hands-on work (Rule 24).

**After reading this pack, restate the key points first before continuing work.**

## 1. Header Summary

- Project: `dogfood` | Quine version: `0.5.0`
- as_of (baseline time): `2026-12-09T04:46:42.579Z`
- Event log SHA-256: `f50110767a846af18ee7f43c88d7d26666757c604d12379fd59c6ef4ebfa447c`
- Counts: nodes=60, edges=29, events=143
- Check counts: errors=0 (none); warnings=65 (CONVERSATION_SUMMARY_SOURCE=56, QUOTE_REUSED=4, TESTIMONY_NO_BASIS=4, UNRESOLVED_EDGE=1)
- Note: Check results are evaluated as of `as_of` (baseline time), not live wall-clock time.
- Note: 60 additional historical provenance warning(s); run `quine check --verbose` to inspect.

## 2. Goals (4/6)

- **G1**: 减少人的注意力消耗:人只提供事实并做必要决定,其余由 AI 完成。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **G2**: 任何 LLM 加 Quine,能与人从事实出发共同推演方案,并随环境变化持续迭代。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **G3**: 完全开源,方法论优先。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **G4**: 中文将逐步成为核心沟通语言,与英文同等重要。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]

## 3. Active Decisions (0/31)

- none

## 4. Open Questions (0/1)

- none

## 5. Todos (0/8)

- none

## 6. Conclusions (0/12)

- none

## 7. Active Conjectures (0/7)

- none

## 8. Refuted Hypotheses (0/1)

- none

## 9. Referenced Nodes (0/0)

- none

Truncated: active_conjectures 7, conclusions 12, refuted 1, todos 8, decisions 31, open_questions 1, goals 2 (62 item(s) total)
```

Excerpt from `quine --root dogfood --lang en pack` showing `## 7. Active Conjectures (7/7)`, `## 8. Refuted Hypotheses (1/1)`, and `## 9. Referenced Nodes (0/0)` without truncation:

```markdown
## 7. Active Conjectures (7/7)

- **C1** [conjecture]: 人向系统注入根事实时,双向对话比单向书写的结构化文件更能降低表述失真(代价是效率更低)。 | falsifier: 对同一批事实,对话记录与事后人工核对的本意相比,失真率不低于单向书写,则削弱本猜想。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C2** [conjecture]: 多通道取并集加变更触发的全量扫描,可使隐含依赖的召回相对 LLM 判断能力接近完全,且召回率可被测量。 | falsifier: 埋入的已知依赖中,并集召回低于全量扫描单独召回,或存在两者都漏掉的同类依赖。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C3** [supported]: 目标环境的 SQLite 支持 FTS5。 | falsifier: doctor 报告 FTS5 不可用。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C4** [supported]: 十万级事件的日志体积与重放成本可接受。 | falsifier: 见第 8 节基准,重放超过阈值(全量重建 > 60 秒 或 峰值内存 > 500MB)。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C6** [supported]: 猜想:PyPI 上 quine-belief 尚未被占用。 | falsifier: GET https://pypi.org/pypi/quine-belief/json 返回 200。 [source: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C7** [conjecture]: 只维护完整对话协议（docs/{en,zh}/dialogue-protocol.md）与薄适配层（AGENTS.md + SKILL.md）已足以跨模型稳定遵守 13 条对话规则。 | falsifier: 在至少两类不同模型或跨会话盲测中出现跳过滚动账本、遗漏矛盾追问或未先运行 quine check，且增厚适配器可显著改善遵守率，则反驳本猜想。 [source: kind=derivation | ref="T2 task book approved by author (2026-11-25)"]
- **C8** [conjecture]: 在同等人力与 token 预算下，于一个复杂项目、至少两个模型上，使用 Quine 优于强基线（AGENTS.md 加 ADR 笔记）。 | falsifier: 跨至少 5 个任务、至少 2 个模型，指标上与强基线无显著差异。 [source: kind=derivation | ref="T4 task book approved by author (2026-11-25)"]

## 8. Refuted Hypotheses (1/1)

- **C5** (conjecture): 100 万事件（20 万节点）的全量重放耗时不超过 60 秒且峰值内存不超过 500 MB。 [source: kind=derivation | ref="T2 task book approved by author (2026-11-25)"] | refuted_by: ev-C5-1 [observation | actor=ai:seed-builder] method=`python bench/run.py --scales 1000000 --skip-impact (T1 90370e2 baseline & P1 b0b8308 on Windows-11)` [refuter source: kind=evidence | ref="T2 1M benchmark observation on Windows-11 (2026-11-25)"]

## 9. Referenced Nodes (0/0)

- none
```

## Writing `ops` Files in Windows PowerShell (5.1)

Although `quine apply` and `quine append` strip an optional leading UTF-8 BOM on user JSON inputs, **Windows PowerShell 5.1** introduces three common pitfalls when preparing non-ASCII / Chinese `quine-ops/1` payloads:

1. Redirection (`>` / `Out-File`) defaults to **UTF-16 LE with BOM**, and `Set-Content -Encoding UTF8` adds a UTF-8 BOM.
2. Pipe `$OutputEncoding` defaults to `us-ascii`, turning non-ASCII characters piped via `stdin` into `?` unless overridden.
3. PowerShell's tokenizer treats typographic Chinese/curly quotes (`“` / `”`) inside double-quoted strings (`"..."`) or bare arguments as quote delimiters (whereas single-quoted here-strings `@' ... '@` and Python string/JSON literals preserve them verbatim).

### Option A: Pipe single-quoted JSON via `stdin` (UTF-8 without BOM)

```powershell
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

@'
{
  "schema": "quine-ops/1",
  "ops": [
    {
      "op": "add_node",
      "kind": "fact",
      "statement": "示例：通过 stdin 保留“中文引号”",
      "source": {
        "kind": "human_utterance",
        "quote": "请记录“中文引号”这条测试事实",
        "confirmation": {
          "quote": "确认内容一致",
          "readback": "记录“中文引号”测试事实"
        }
      }
    }
  ]
}
'@ | quine --root <proj> --lang zh apply --actor-type ai --actor-id <id>
```

### Option B: Write a BOM-free UTF-8 file via Python, then pass `--file`

After setting the three UTF-8 encodings above (or running from a saved `.py` file / ASCII `\u201c` escapes), write `ops.json` using Python `encoding="utf-8"`:

```powershell
@'
import json, pathlib
doc = {
    "schema": "quine-ops/1",
    "ops": [{
        "op": "add_node",
        "kind": "fact",
        "statement": "示例：Python 写入无 BOM 的“中文引号”操作文件",
        "source": {
            "kind": "human_utterance",
            "quote": "用 Python 保存“中文引号”再预览",
            "confirmation": {
                "quote": "确认无误可预览",
                "readback": "Python 写入无 BOM 的“中文引号”操作文件"
            }
        }
    }]
}
pathlib.Path("ops.json").write_text(
    json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
'@ | python -
quine --root <proj> --lang zh apply --file ops.json --actor-type ai --actor-id <id>
```

> **Note:** If you store non-ASCII literals inside a `.ps1` script file run by Windows PowerShell 5.1 itself, PowerShell 5.1 requires UTF-8 with BOM on that `.ps1` file (while the JSON written or piped by the two recipes above stays strictly UTF-8 without BOM).
