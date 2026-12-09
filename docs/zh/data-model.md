<!-- source-sha256: ac114d5976ec04a477cdd69938874d959ca5299beb78a4b4eda88849e1b3d6aa -->
# Quine 数据模型与派生规则

## 工具仓库与数据目录分离

`Quine`（`quine-belief`，CLI `quine`）将工具仓库与项目治理数据目录（`quine-data/`）严格分离：

- `quine-data/events/YYYY-MM.jsonl`：追加式事件日志（唯一真相源，纳入 Git 版本控制，UTF-8 编码、LF 换行）。
- `quine-data/views/{tree,cards}.md`：由 `quine render` 生成的可读 Markdown 视图。
- `quine-data/.cache/projection.sqlite`：可随时删除重建的 SQLite 投影缓存（`PROJECTION_SCHEMA_VERSION = "5"`，通过 `quine-data/.gitignore` 中的 `.cache/` 排除出 Git）。来自 `0.3.0` 的旧版 v4 缓存会自动触发全量重建。
- `quine-data/telemetry/apply.jsonl`：本地调用遥测日志，仅记录时间戳、模式、结果、错误码、操作计数与 `readback` 计数（通过 `quine-data/.gitignore` 中的 `telemetry/` 排除出 Git）。

## 事件日志信封格式 (`schema_v = 2`)

每行是一个紧凑的规范化 JSON 对象（`ensure_ascii=False`, `sort_keys=True`, `separators=(",", ":")`），以 `\n` 结尾：

- `id`：`"{ts_ms:013d}-{8位小写hex}"`，字典序即时间序。
- `ts`：UTC ISO8601 毫秒级时间戳，以 `Z` 结尾。
- `actor`：`{type: "human"|"ai"|"system", id: str, model?: str}`。
- `type`：事件类型标识。
- `subject`：节点 ID 或规范化边键（`"{src}->{type}->{dst}"`）。
- `payload`：事件载荷对象，按事件类型白名单严格校验。
- `source`：`{kind: "human_utterance"|"conversation_summary"|"evidence"|"derivation"|"delegated", quote?: str, ref?: str, rationale?: str, redaction_override?: str, confirmation?: {quote?, readback?, same_as_quote?, first_reaction?, rounds?}}`。
  - **`source.confirmation` 规则：** 当 `actor.type == "ai"` 且 `source.kind == "human_utterance"` 时，`quine apply` 与 `quine append` 均强制要求提供 `source.confirmation`：`quote`（非空，且通过模糊回复检测）与 `readback`（展示给人看的复述原文），以及可选字段 `same_as_quote`（`bool`，默认 `false`）、`first_reaction`（`accepted_as_is | edited`）与 `rounds`（`int >= 1`）。当 `same_as_quote=true` 时可省略 `readback` 与 `confirmation.quote`（仅用于 `source.quote` 本身即人对 AI 所列选项的直接回复，如 `"A"`，不得用于无关操作跳过复述，也不得用于替 `basis="told_by"` 提供说话人本人确定度）。一次回复确认多项时，`readback` 必须逐条列出每项内容。不适用于 `actor.type="human"`、`source.kind="delegated"` 或 `source.kind="conversation_summary"`。
- `causes`：前置事件 ID 数组（可为空 `[]`），引用的事件必须存在。
- `schema_v`：整数 `2`。在 `0.4.0` 中 `schema_v` 仍为 `2`，因为新增的事件类型、节点类型与可选字段属于向后兼容的加法扩展；T1–T4 历史事件日志可无碍重放。**向前兼容说明：** `0.2.0`/`0.3.0` 旧版引擎无法解析 `0.4.0` 新增的 `kind=question` 节点类型或 `question.answered`/`question.dropped` 事件。

重放顺序严格按 `(ts, id)` 排序，与文件内行序及合并顺序无关。`append` 通过 `os.open(..., os.O_APPEND)` 单次 `os.write` 整行并执行 `os.fsync`。

## 事件类型

1. `node.created`：`{kind: conjecture|fact|goal|decision|question, statement, scope?, scope_universal?, review_after?, falsifier?, why_it_matters?, tags?, note?, selection?, revisit_if?}`。
   - `conjecture` 必须提供非空 `falsifier`。
   - `fact` 支持可选布尔字段 `scope_universal`（不能与非空 `scope` 同时填写）；`assert_fact` 要求 `scope`（非空对象）与 `scope_universal=true` 二选一必填。
   - `decision` 支持可选字段 `selection`（`single|multi`，默认 `single`）与 `revisit_if`（字符串）。
   - `question`（ID 前缀 `Q`）支持可选 `why_it_matters`、`tags` 与 `review_after`，无需 `falsifier` 或 `scope`。
   - 白名单中包含可选 `note`（同时覆盖 `node.revised`），其余未知字段均严格拒绝。
2. `node.revised`：`{statement?, scope?, review_after?, falsifier?, kind?, reason, note?, revisit_if?}`。`kind` 变更仅允许 `conjecture -> fact`，且要求当前派生置信度为 `verified` 且 `source.quote` 非空（更改 `kind` 时，或修改 `decision` 节点的 `statement`/`scope` 时属人工闸门事件；单独修改 `reason`/`revisit_if`/`review_after`/`note` 不受约束）。
3. `node.deprecated`：`{reason}`（人工闸门事件）。
4. `node.reaffirmed`：`{note}`（人工闸门事件）。表示人已对照当前上游状态复核过此节点，更新 `ack_ts` 但不改变该节点的观察状态 `S(n)`。若以 `source.kind="human_utterance"` 写入，同时清除 `delegated` 标记。
5. `option.defined`：`subject` 为决策节点 id；`{key, summary, state: chosen|reserved|rejected, reason_rejected?, note?}`（人工闸门事件）。`key` 必须是非空字符串（拒绝布尔值与数字）。当 `state=rejected` 时 `reason_rejected` 必填。`selection=single` 时同一时刻最多只能有一个 `chosen`（允许零个 `chosen`）。
6. `option.state_set`：`subject` 为决策节点 id；`{key, state: chosen|reserved|rejected, reason, reopen_reason?}`（人工闸门事件）。从 `rejected` 变为 `chosen` 必须带非空 `reopen_reason`，否则 `append` 拒绝。
7. `evidence.added`：`{evidence_id, kind: testimony|experiment|observation|document|derivation, method, result: supports|refutes|inconclusive, scope?, observed_at, reproducible: bool, excerpt?, path?, uri?, note?, file_sha256?, basis?, certainty?, told_by?}`（当 `kind=testimony` 时属人工闸门事件）。
   - 当 `kind=testimony` 时：在 `quine apply` 中由 AI 写入时必填 `basis`（`observed_firsthand|remembered|told_by|inferred`）与 `certainty`（`sure|likely`）；当且仅当 `basis="told_by"` 时必填 `told_by`（写明是谁或哪份文件、系统）。`basis="assumed"` 与 `certainty="guess"` 一律拒绝（提示 `"请记为猜想并写出证伪条件"`）。旧证据缺失 `basis`/`certainty` 时重放不拒绝，但在 `check` 中报聚合 `WARN [TESTIMONY_NO_BASIS]`。
   - 若带 `path`：必须为项目根内的相对路径（禁止绝对路径、`..` 与符号链接逃逸），`excerpt` 必填且在文件内做空白规范化后必须唯一命中一次，`append`/`apply` 时自动计算并写入 `file_sha256`。
8. `evidence.retracted`：`{evidence_id, reason}`。
9. `defeater.raised`：`{defeater_id, statement}`。
10. `defeater.resolved`：`{defeater_id, resolution: refuted|accepted|mitigated, note}`。`accepted` 表示反驳成立，永久阻止 `verified`。
11. `search.recorded`：`{search_kind: "defeater_search", outcome: none_found|found, note, method?, query?}`。
12. `edge.proposed`：`{edge: {src, dst, type: depends|supports|contradicts|under, option?}, rationale, reopen_reason?}`。初始状态为 `proposed`。已被 `rejected` 的边再次提议若未带 `reopen_reason`，`check` 将报警告。对于 `under` 边，`src` 为子节点，`dst` 为决策节点，`option` 为必填且必须存在于 `dst` 的已定义选项中。
13. `edge.resolved`：`{edge: {src, dst, type, option?}, state: confirmed|rejected|investigating, note}`（人工闸门事件）。若无先前提议则直接创建该边（人工声明）。每个子节点最多只能有一条 `confirmed under` 边。图中由 `confirmed depends` 与 `confirmed under` 边共同构成的有向图必须无环，成环则在 `append` 时拒绝。
14. `question.answered`：`{answer_node, note}`（人工闸门事件；禁止 `delegated`）。将 `open` 问题转为 `answered`；`answer_node` 必须存在且 `kind ∈ {fact, decision, goal}`。更新 `state_ts`，触发依赖该问题的节点 `needs_review`。
15. `question.dropped`：`{reason}`（人工闸门事件；禁止 `delegated`）。将 `open` 问题转为 `dropped` 并更新 `state_ts`，触发依赖该问题的节点 `needs_review`。

语义说明：`src depends dst` 表示 `src` 依赖 `dst`（`dst` 失效为 `out` 时，`src` 随之失效）。`src under dst[option]` 表示 `src` 挂在决策节点 `dst` 的选项 `option` 下。

## 派生规则

- **scope 冲突**：证据 `scope` 与节点 `scope` 在同一键上取值不同，不计入置信度并在 `check` 中发出警告。
- **置信度**（仅 `conjecture` 与 `fact`；`goal`、`decision` 与 `question` 为 `null`），按优先级匹配第一项：
  1. `refuted`：存在未撤回且无 scope 冲突的 `refutes` 证据，或存在 `accepted` 反驳项。
  2. `verified`：存在 ≥1 条未撤回且无 scope 冲突、类型为 `{experiment, observation, document}` 且 `reproducible=true` 的支持证据；无未解决反驳项；且存在 `outcome=none_found` 的 `defeater_search` 记录，或存在至少一条反驳项且所有反驳项均已解决为 `refuted`/`mitigated`。（采用非空判据以确保零反驳项时 `defeater_search` 发挥实际门禁作用。）
  3. `supported`：存在 ≥1 条未撤回且无 scope 冲突的支持证据（`testimony` 最多到此）。
  4. `conjecture`：其他情况。
- **有效性 (`validity ∈ {in, out}`)**：问题节点的 `validity` 恒为 `in`（除非被 `deprecated`）；`open` 的问题**不会**导致依赖它的节点变为 `out`。一般而言，当且仅当节点已 `deprecated`，或置信度为 `refuted`，或经 `confirmed depends` 边传递依赖某个 `out` 节点，或经 `confirmed under` 边指向 `out` 的决策节点或状态不为 `chosen` 的选项时为 `out`。
- **仅传闻支撑事实 (`hearsay_only`)**：对 `fact` 节点为真，当且仅当其存在 ≥1 条未撤回 `supports` 证据，且所有未撤回 `supports` 证据均为 `kind="testimony"` 且 `basis="told_by"`。显示于 `show`、`card`、`tree`、`why`，纳入 `card.status_digest`，并在 `check` 中触发聚合 `WARN [HEARSAY_ONLY]`，提示“向人索取文档或设计验证”。
- **未决问题阻塞 (`blocked_by_open_question`)**：列出由 `src` 经 `confirmed depends` 指向的 `open` 问题 ID 列表。显示于 `show`、`card`、`tree`、`why` 并纳入 `card.status_digest`；当 `src.kind == "decision"` 时，`quine check` 发出聚合 `WARN [OPEN_QUESTION_BLOCKS]`。
- **未解决的失效节点 (`NODE_OUT_UNRESOLVED`)**：未被 `deprecated` 且置信度非 `refuted` 的节点若处于 `validity=out`，`quine check` 将报 `ERROR [NODE_OUT_UNRESOLVED]` 并给出上游失效链（如 `D5 ← F5(refuted)` 或 `D15 ← D5[3.12:rejected]`）。合法解除方式仅为：`node.deprecated`、将导致失效的边改为 `rejected`，或对 `under` 边改挂到有效选项下。被反驳的节点自身处于 `out` 为正常状态，不报错。
- **需复核 (`needs_review`)**：观察状态 `S(n) = (statement, scope, kind, options+state, question_status, validity, deprecated, confidence)`。触发复核的变化包括 `statement`、`scope`、`kind`、`options`、`question_status`（`open -> answered | dropped`）、`validity`、`deprecated` 的任何变化以及置信度降级（按 `refuted < conjecture < supported < verified`；升级不触发）。`state_ts(n)` 为最近一次触发变化的事件 `ts`（含传播变化）；`ack_ts(n) = max(node.created ts, node.reaffirmed ts...)`。当且仅当 `n` 未被废弃且存在经 `confirmed depends` 或 `confirmed under` 相连的直接上游 `u` 使 `state_ts(u) > ack_ts(n)` 时为真。在 `check`、`card`、`show`、`tree` 中显示并纳入 `card.status_digest`。
- **conflict（派生标记）**：两个 `validity=in` 且未 `deprecated` 的节点之间存在 `confirmed contradicts` 边。
- **review_due**：当未废弃节点的 `review_after < now` 时触发警告（可通过 `--now` 注入测试时间）。

## 人工闸门事件与校验

人工闸门事件类型包括：`edge.resolved`、`option.defined`、`option.state_set`、`node.deprecated`、`node.reaffirmed`、`node.revised`（当改变 `kind`，或修改 `decision` 的 `statement`/`scope` 时）、`evidence.added`（当 `kind=testimony` 时）、`question.answered` 与 `question.dropped`。

- `append` 与 `apply` 时：
  - 对任意事件，当 `actor.type == "ai"` 且 `source.kind == "human_utterance"` 时，必须提供 `source.confirmation`，且 `source.quote` 与 `source.confirmation.quote` 均须通过模糊确认过滤。
  - 否则，AI 写入人工闸门事件须满足 `source.kind == "conversation_summary"` 或合法的 `source.kind == "delegated"`（仅决策相关操作允许；`question.*` 与 `evidence.added` 一律禁止 `delegated`）。
- `check` 时：对 `conversation_summary` 事件（`CONVERSATION_SUMMARY_SOURCE`）、缺 `confirmation` 的旧 AI `human_utterance` 事件（`NO_CONFIRMATION`）及缺 `basis`/`certainty` 的旧 `testimony`（`TESTIMONY_NO_BASIS`）聚合报 `WARN`；当同一条 `confirmation.quote`（空白规范化后，含 `same_as_quote=true` 解析的引文）被复用于 3 个及以上事件（其中若 `evidence.added` 的 `causes` 命中同 `subject` 且相同确认引文的已记账前置事件则合算为 1 条，避免 `assert_fact` 重复计数）、且涉及 2 个及以上不同 `subject` 时报聚合 `WARN [QUOTE_REUSED]`（仅显示涉及事件数、subject 数与前 3 个事件 ID，绝不回显引文内容）；当 `source.ref` 为仓库内相对路径时，同时校验 `source.quote` 与不同于它的 `source.confirmation.quote` 在该文件（空白规范化后）中唯一命中，未命中给出 `WARN [QUOTE_NOT_FOUND]`。

## 信任模型与已知局限（Trust model and known limitations）

- 事件日志中的 `actor` 字段是自述的，AI 进程可以在形式上声称自己是 `human` 或伪造引用文本。
- **`same_as_quote=true` 的自述边界：** `source.quote` 是否真的是人对 AI 所列选项的直接回复属于自述字段，无法由机器核验；它仅应用于对 AI 所列选项的直接选择回复（如 `"A"`），不得用于在自由陈述或无关操作上跳过复述确认。
- **`QUOTE_REUSED` 的启发式边界：** 当空白规范化后的同一 `confirmation.quote` 出现在 `>= 3` 条事件（同 `subject` 且 `causes` 命中同确认引文已记账前置事件的 `evidence.added` 合算为 1 条）且跨 `>= 2` 个不同 `subject` 时触发 `WARN [QUOTE_REUSED]`，该规则属于**启发式**检查，既可能出现**误报**（例如 AI 在同一条 `readback` 中已逐条列出多项操作、而人以同一句“全部确认”确实同时确认多项），也可能出现**漏报**（例如复制粘贴时标点/措辞略有差异，或仅跨越 2 条事件）。为防止日志内容泄露，警告仅显示事件数量、subject 数与前 3 个事件 ID，不回显引文内容。
- **不确定语气与转述句确定度边界（`HEDGED_FACT` / `TOLD_BY_NEEDS_OWN_CERTAINTY`）：** 标记常量（`HEDGING_NEGATIONS`、`HEDGING_MARKERS_{ZH,EN}`、`CERTAINTY_MARKERS_{ZH,EN}`）集中维护于 `src/quine_belief/core/models.py`，覆盖 `assert_fact`、`add_node(kind=fact, source.kind=human_utterance)` 与 `add_evidence(kind=testimony, source.kind=human_utterance)`。系统会在 `source.quote` 与 `source.confirmation.quote` **两处**同时检查不确定标记与否定式不确定词（匹配前先屏蔽否定形式，确保其绝不被误判为确定标记）。非 `told_by` 场景下，任一引文出现确定标记即可覆盖不确定语气；当 `basis="told_by"` 时，`source.quote` 中的确定标记**不计入**“明确确定”（且 `same_as_quote=true` 不能将 `source.quote` 提升为确认确定度），仅 `source.confirmation.quote` 中的确定标记计入说话人本人的确定度（若仅 `source.quote` 含确定词则以 `TOLD_BY_NEEDS_OWN_CERTAINTY` 拒绝）。**已知局限：** 转述句里语气归属无法由机器判定（机器无法分辨转述句中的确定/不确定语气究竟属于被转述者还是说话人本人），且固定词表对词表外委婉表述存在漏判。
- **`first_reaction` 遥测代理指标与 `C1`：** 当 `config.json` 中 `telemetry="on"` 时，每次 `quine apply`（`preview`/`commit`/`rejected`）会向 `quine-data/telemetry/apply.jsonl` 追加一行隐私安全 JSON 记录 `{ts, mode, result, code?, ops, readback}`（绝不写入陈述、原话、路径、秘钥或节点 ID；未知操作记为 `"<invalid>"`）。`quine stats` 汇总预览/提交次数、按错误码分布的拒绝次数，以及报告了 `first_reaction` 的确认中 `accepted_as_is` 与 `edited` 占比。**局限说明：** `first_reaction` 由 AI 自述，只能作为衡量复述理解偏差（`C1`）的代理指标，不能替代独立金标准；需与 `C8` 人工抽检/事后修订 diff 结合评估复述确认在提交前拦截误解的实际效果。
- `search.recorded` 的 `method` 与 `query` 字段（在 `quine apply` 中必填非空，在底层 `schema_v=2` 中为可选字段）属于执行者自述记录，而非独立验证的运行日志。
- 来源诚实原则：节点的 `source` 必须指向真实存在的对话记录或仓库内文件（或真实派生/证据），AI 不得声称某内容来自作者未曾给出的对话。可通过可选 `quine check --transcript FILE` 对单宿主 JSONL 对话记录核验 AI `human_utterance` 原话与确认引文（未命中报 `WARN [QUOTE_NOT_IN_TRANSCRIPT]`，仅输出事件 ID 与数量）；各平台对话记录位置、格式及为什么本仓库 `dogfood`（作者原话来自作者与评审者的外部对话）不适用该检查，详见 [`docs/zh/trust-model-transcripts.md`](trust-model-transcripts.md)。
- **委托决策（`source.kind="delegated"`）：** 必须提供非空 `quote`（人的委托原话）与 `rationale`（AI 的推荐理由）。仅允许用于 decision 节点（对 decision 执行 `node.created`/`revised`/`deprecated`/`reaffirm`、`option.defined`/`option.state_set`）以及 `src` 为 decision 的 `edge.resolved`；对 fact、question、`question.answered`/`dropped`、evidence、conjecture 晋升、defeater 与 `search.recorded` 一律拒绝。当节点的“定义事件”（`node.created`、`option.defined`、`option.state_set`、`under` `edge.resolved`）任一来源为 `delegated`，且之后没有 `human_utterance` 的 `node.reaffirmed` 时，节点派生 `delegated = true`。
- **模糊确认检测的启发式边界：** `AMBIGUOUS_CONFIRMATION_PHRASES` 拒绝无明确承诺的 `human_utterance`（如 `随便`、`都行`、`whatever`、`up to you`、`you decide` 等），并提示在决策场景改用 `delegated`。该清单为基于规则的启发式匹配，存在漏判（例如清单外的委婉变体）；单独的明确简短确认（`好`、`确认`、`ok`、`A`）保持放行。
- **写入前敏感信息检测（`quine-data/config.json`）：** `quine init` 默认创建 `{"redaction": "on", "telemetry": "on"}`（`redaction` 支持 `on | warn | off`，`telemetry` 支持 `on | off`；出现未知键即报错）。保守正则规则会在写入前扫描可读文本字段（含 `source.confirmation.quote` 与 `source.confirmation.readback`，可用 `--allow-sensitive "<理由>"` 放行并写入 `source.redaction_override`，错误与警告均不回显命中密文）。正则检测同样是启发式手段，既可能误报也可能漏报，**不是安全边界**；其防的是敏感信息“持久化与扩散到 Git 历史”，不是防“泄露给模型”。
- **写入中途崩溃的残缺风险：** 尽管 `quine apply --commit` 会先在内存中完成整批校验并在文件锁内执行写入与 `fsync`，但基于多文件 `O_APPEND` 的写入若在操作系统调用中途遭遇磁盘满或断电，仍不具备跨文件两阶段 WAL 回滚能力，极端故障下可能留下残缺行，需人工清理修复。
- 这些客户端校验只用于防止无意越界并提高伪造成本，不能防止有意伪造。
- 真正的强制力需要人类代码评审以及对修改 `quine-data/events/` 的分支保护规则。

## SQLite 投影

包含表：`nodes`、`options`、`edges`、`evidence`、`defeaters`、`searches`、`cards`、`replay_cursor`（记录 `schema_version = "5"` 与 `last_event_id`）、`file_cursors`、`seen_events`、`replay_errors`，以及在支持 FTS5 时建立 `nodes_fts`（否则自动降级为 `LIKE`）。可达性遍历使用环安全的 `WITH RECURSIVE ... UNION ...` 递归 CTE。

## 增量重建性能评估与瓶颈说明

`_try_incremental_rebuild` 在所有投影表上严格保证与 `rebuild_projection(..., full=True)` 逐行一致：

- **局部单节点追加（`100,000` 事件日志、`34.396 MiB`，追加 `+1` 孤立节点，Windows 11 / Python 3.14.9）：** 增量耗时 **`0.0451 s`**（`cProfile`），约为未开 `tracemalloc` 全量重建（`4.9095 s`）的 `109×` 加速。
- **高扇出密集图级联（`bench/run.py`，`20,000` 节点、`avg_out_degree = 3.0`，追加 `+1,000` 随机事件）：**
  - P3 优化前（P1）：`10k` 增量 `0.2755 s`（Win）/ `0.1409 s`（WSL）；`100k` 增量 `3.8109 s`（Win）/ `1.4381 s`（WSL）。
  - P3 优化后：`10k` 增量 `0.2466 s`（Win）/ `0.1302 s`（WSL）；`100k` 增量 `2.951 s`（Win）/ `1.4343 s`（WSL）。
  - 注：`bench/run.py` 的全量重建计时（`100k` Win `26.1391 s` / WSL `14.416 s`，相对 T1 基线 `1.119×` / `1.315×`）包含 `tracemalloc` 追踪开销；关闭 `tracemalloc` 时 Win `100k` 全量重建约 `4.9 s`。
- **实测瓶颈定位：**
  1. **`status_digest` 传递闭合扩散（`dirty_closure`）：** 在随机高扇出 DAG 上，`1,000` 条随机变更会沿上游依赖传递波及全部 `20,000` 个节点（`rebuilt_nodes = 20,000`），必须从 SQLite 读出 `20k` 节点、`76.7k` 条边与 `20k` 条证据并重算哈希与批量 upsert。
  2. **P3 无损优化效果：** 将原本每文件 3 次扫描合并为单遍顺序流式读取校验前缀并解码增量尾部（`100k` 孤立追加从 `0.0687 s` 降至 `0.0451 s`），批量化 `seen_events`/`causes` 存在性查询（`100k` 下 `execute()` 调用从 `1,300` 次降至 `302` 次），并在 `nodes` 与 `cards` 间复用 `scope_json` 序列化。
  3. **结构性上限：** 若要在全图级联场景继续大幅提速，需要改变 `status_digest` 的传递计算或弱化确定性哈希契约；为守住强一致性与全量/增量逐表一致红线，有意维持当前传递语义不变。
