<!-- source-sha256: 9dde1c486a5953269fbc0007baba5d1833d26ffda831fc8f4b54cda351f88787 -->
# Quine 数据模型与派生规则

## 工具仓库与数据目录分离

`Quine`（`quine-belief`，CLI `quine`）将工具仓库与项目治理数据目录（`quine-data/`）严格分离：

- `quine-data/events/YYYY-MM.jsonl`：追加式事件日志（唯一真相源，纳入 Git 版本控制，UTF-8 编码、LF 换行）。
- `quine-data/views/{tree,cards}.md`：由 `quine render` 生成的可读 Markdown 视图。
- `quine-data/.cache/projection.sqlite`：可随时删除重建的 SQLite 投影缓存（通过 `quine-data/.gitignore` 中的 `.cache/` 排除出 Git）。

## 事件日志信封格式 (`schema_v = 2`)

每行是一个紧凑的规范化 JSON 对象（`ensure_ascii=False`, `sort_keys=True`, `separators=(",", ":")`），以 `\n` 结尾：

- `id`：`"{ts_ms:013d}-{8位小写hex}"`，字典序即时间序。
- `ts`：UTC ISO8601 毫秒级时间戳，以 `Z` 结尾。
- `actor`：`{type: "human"|"ai"|"system", id: str, model?: str}`。
- `type`：事件类型标识。
- `subject`：节点 ID 或规范化边键（`"{src}->{type}->{dst}"`）。
- `payload`：事件载荷对象，按事件类型白名单严格校验。
- `source`：`{kind: "human_utterance"|"conversation_summary"|"evidence"|"derivation", quote?: str, ref?: str}`。
- `causes`：前置事件 ID 数组（可为空 `[]`），引用的事件必须存在。
- `schema_v`：整数 `2`。在 `0.2.0` 中 `schema_v` 仍为 `2`，因为新增的事件类型与可选字段属于向后兼容的加法扩展。

重放顺序严格按 `(ts, id)` 排序，与文件内行序及合并顺序无关。`append` 通过 `os.open(..., os.O_APPEND)` 单次 `os.write` 整行并执行 `os.fsync`。

## 事件类型

1. `node.created`：`{kind: conjecture|fact|goal|decision, statement, scope?, review_after?, falsifier?, tags?, note?, selection?, revisit_if?}`。`conjecture` 必须提供非空 `falsifier`。当 `kind=decision` 时支持可选字段 `selection`（`single|multi`，默认 `single`）与 `revisit_if`（字符串）。注：白名单中包含可选字符串字段 `note`（同时覆盖 `node.revised`）以支持自举备注与节点说明，其余未知字段均严格拒绝。
2. `node.revised`：`{statement?, scope?, review_after?, falsifier?, kind?, reason, note?, revisit_if?}`。`kind` 变更仅允许 `conjecture -> fact`，且要求当前派生置信度为 `verified` 且 `source.quote` 非空（更改 `kind` 时属人工闸门事件）。
3. `node.deprecated`：`{reason}`（人工闸门事件）。
4. `node.reaffirmed`：`{note}`（人工闸门事件）。表示人已对照当前上游状态复核过此节点，更新 `ack_ts` 但不改变该节点的观察状态 `S(n)`。
5. `option.defined`：`subject` 为决策节点 id；`{key, summary, state: chosen|reserved|rejected, reason_rejected?, note?}`（人工闸门事件）。`key` 必须是非空字符串（拒绝布尔值与数字）。当 `state=rejected` 时 `reason_rejected` 必填。`selection=single` 时同一时刻最多只能有一个 `chosen`（允许零个 `chosen`）。
6. `option.state_set`：`subject` 为决策节点 id；`{key, state: chosen|reserved|rejected, reason, reopen_reason?}`（人工闸门事件）。从 `rejected` 变为 `chosen` 必须带非空 `reopen_reason`，否则 `append` 拒绝。
7. `evidence.added`：`{evidence_id, kind: testimony|experiment|observation|document|derivation, method, result: supports|refutes|inconclusive, scope?, observed_at, reproducible: bool, excerpt?, path?, uri?, note?, file_sha256?}`（当 `kind=testimony` 时属人工闸门事件）。
   - 若带 `path`：必须为项目根内的相对路径（禁止绝对路径、`..` 与符号链接逃逸），`excerpt` 必填且在文件内做空白规范化后必须唯一命中一次，`append` 时自动计算并写入 `file_sha256`。
8. `evidence.retracted`：`{evidence_id, reason}`。
9. `defeater.raised`：`{defeater_id, statement}`。
10. `defeater.resolved`：`{defeater_id, resolution: refuted|accepted|mitigated, note}`。`accepted` 表示反驳成立，永久阻止 `verified`。
11. `search.recorded`：`{search_kind: "defeater_search", outcome: none_found|found, note}`。
12. `edge.proposed`：`{edge: {src, dst, type: depends|supports|contradicts|under, option?}, rationale, reopen_reason?}`。初始状态为 `proposed`。已被 `rejected` 的边再次提议若未带 `reopen_reason`，`check` 将报警告。对于 `under` 边，`src` 为子节点，`dst` 为决策节点，`option` 为必填且必须存在于 `dst` 的已定义选项中。
13. `edge.resolved`：`{edge: {src, dst, type, option?}, state: confirmed|rejected|investigating, note}`（人工闸门事件）。若无先前提议则直接创建该边（人工声明）。每个子节点最多只能有一条 `confirmed under` 边。图中由 `confirmed depends` 与 `confirmed under` 边共同构成的有向图必须无环，成环则在 `append` 时拒绝。

语义说明：`src depends dst` 表示 `src` 依赖 `dst`（`dst` 失效为 `out` 时，`src` 随之失效）。`src under dst[option]` 表示 `src` 挂在决策节点 `dst` 的选项 `option` 下。

## 派生规则

- **scope 冲突**：证据 `scope` 与节点 `scope` 在同一键上取值不同，不计入置信度并在 `check` 中发出警告。
- **置信度**（仅 `conjecture` 与 `fact`；`goal` 与 `decision` 为 `null`），按优先级匹配第一项：
  1. `refuted`：存在未撤回且无 scope 冲突的 `refutes` 证据，或存在 `accepted` 反驳项。
  2. `verified`：存在 ≥1 条未撤回且无 scope 冲突、类型为 `{experiment, observation, document}` 且 `reproducible=true` 的支持证据；无未解决反驳项；且存在 `outcome=none_found` 的 `defeater_search` 记录，或存在至少一条反驳项且所有反驳项均已解决为 `refuted`/`mitigated`。（采用非空判据以确保零反驳项时 `defeater_search` 发挥实际门禁作用。）
  3. `supported`：存在 ≥1 条未撤回且无 scope 冲突的支持证据（`testimony` 最多到此）。
  4. `conjecture`：其他情况。
- **有效性 (`validity ∈ {in, out}`)**：当且仅当节点已 `deprecated`，或置信度为 `refuted`，或经 `confirmed depends` 边传递依赖某个 `out` 节点，或经 `confirmed under` 边指向 `out` 的决策节点或状态不为 `chosen` 的选项时为 `out`。
- **未解决的失效节点 (`NODE_OUT_UNRESOLVED`)**：未被 `deprecated` 且置信度非 `refuted` 的节点若处于 `validity=out`，`quine check` 将报 `ERROR [NODE_OUT_UNRESOLVED]` 并给出上游失效链（如 `D5 ← F5(refuted)` 或 `D15 ← D5[3.12:rejected]`）。合法解除方式仅为：`node.deprecated`、将导致失效的边改为 `rejected`，或对 `under` 边改挂到有效选项下。被反驳的节点自身处于 `out` 为正常状态，不报错。
- **需复核 (`needs_review`)**：观察状态 `S(n) = (statement, scope, kind, options+state, validity, deprecated, confidence)`。触发复核的变化包括 `statement`、`scope`、`kind`、`options`、`validity`、`deprecated` 的任何变化以及置信度降级（按 `refuted < conjecture < supported < verified`；升级不触发）。`state_ts(n)` 为最近一次触发变化的事件 `ts`（含传播变化）；`ack_ts(n) = max(node.created ts, node.reaffirmed ts...)`。当且仅当 `n` 未被废弃且存在经 `confirmed depends` 或 `confirmed under` 相连的直接上游 `u` 使 `state_ts(u) > ack_ts(n)` 时为真。在 `check`、`card`、`show`、`tree` 中显示并纳入 `card.status_digest`。
- **conflict（派生标记）**：两个 `validity=in` 且未 `deprecated` 的节点之间存在 `confirmed contradicts` 边。
- **review_due**：当 `review_after < now` 时触发警告（可通过 `--now` 注入测试时间）。

## 人工闸门事件与校验

人工闸门事件类型包括：`edge.resolved`、`option.defined`、`option.state_set`、`node.deprecated`、`node.reaffirmed`、`node.revised`（当改变 `kind` 时）、`evidence.added`（当 `kind=testimony` 时）。

- `append` 时：当 `actor.type == "ai"` 时，必须满足 `(source.kind == "human_utterance" 且 source.quote 非空)` 或 `source.kind == "conversation_summary"`，否则拒绝并退出码 `1`。
- `check` 时：统计 `conversation_summary` 数量并聚合为 `WARN`；当 `source.ref` 为仓库内相对路径时，校验 `source.quote` 在该文件（空白规范化后）中唯一命中，未命中给出 `WARN [QUOTE_NOT_FOUND]`。

## 信任模型与已知局限（Trust model and known limitations）

- 事件日志中的 `actor` 字段是自述的，AI 进程可以在形式上声称自己是 `human` 或伪造引用文本。
- `search.recorded` 的 `method` 与 `query` 字段（在 `quine apply` 中必填非空，在底层 `schema_v=2` 中为可选字段）属于执行者自述记录，而非独立验证的运行日志。
- 来源诚实原则：节点的 `source` 必须指向真实存在的对话记录或仓库内文件，AI 不得声称某内容来自作者未曾给出的对话。
- **委托决策（`source.kind="delegated"`）：** 必须提供非空 `quote`（人的委托原话）与 `rationale`（AI 的推荐理由）。仅允许用于 decision 节点（对 decision 执行 `node.created`/`revised`/`deprecated`/`reaffirm`、`option.defined`/`option.state_set`）以及 `src` 为 decision 的 `edge.resolved`；对 fact、evidence、conjecture 晋升、defeater 与 `search.recorded` 一律拒绝。当节点的“定义事件”（`node.created`、`option.defined`、`option.state_set`、`under` `edge.resolved`）任一来源为 `delegated`，且之后没有 `human_utterance` 的 `node.reaffirmed` 时，节点派生 `delegated = true`。
- **模糊确认检测的启发式边界：** `AMBIGUOUS_CONFIRMATION_PHRASES` 拒绝无明确承若的 `human_utterance`（如 `随便`、`都行`、`whatever`、`you decide` 等），并提示在决策场景改用 `delegated`。该清单为基于规则的启发式匹配，存在漏判（例如清单外的委婉变体）；单独的明确简短确认（`好`、`确认`、`ok`、`A`）保持放行。
- **写入前敏感信息检测（`quine-data/config.json`）：** `quine init` 默认创建 `{"redaction": "on"}`（支持 `on | warn | off`；出现未知键即报错）。保守正则规则会在写入前扫描可读文本字段（可用 `--allow-sensitive "<理由>"` 放行并写入 `source.redaction_override`，错误与警告均不回显命中密文）。正则检测同样是启发式手段，既可能误报也可能漏报，**不是安全边界**；其防的是敏感信息“持久化与扩散到 Git 历史”，不是防“泄露给模型”。
- **写入中途崩溃的残缺风险：** 尽管 `quine apply --commit` 会先在内存中完成整批校验并在文件锁内执行写入与 `fsync`，但基于多文件 `O_APPEND` 的写入若在操作系统调用中途遭遇磁盘满或断电，仍不具备跨文件两阶段 WAL 回滚能力，极端故障下可能留下残缺行，需人工清理修复。
- 这些客户端校验只用于防止无意越界并提高伪造成本，不能防止有意伪造。
- 真正的强制力需要人类代码评审以及对修改 `quine-data/events/` 的分支保护规则。

## SQLite 投影

包含表：`nodes`、`options`、`edges`、`evidence`、`defeaters`、`searches`、`cards`、`replay_cursor`（记录 `last_event_id`）、`file_cursors`、`seen_events`、`replay_errors`，以及在支持 FTS5 时建立 `nodes_fts`（否则自动降级为 `LIKE`）。可达性遍历使用环安全的 `WITH RECURSIVE ... UNION ...` 递归 CTE。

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
