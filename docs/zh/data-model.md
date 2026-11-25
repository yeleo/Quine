<!-- source-sha256: bde35c041400b42cac88c55e1d4f6a94494acd2a30940426009712a444191bd3 -->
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

1. `node.created`：`{kind: conjecture|fact|goal|decision, statement, scope?, review_after?, falsifier?, tags?, note?}`。`conjecture` 必须提供非空 `falsifier`。注：白名单中包含可选字符串字段 `note`（同时覆盖 `node.revised`）以支持自举备注与节点说明，其余未知字段均严格拒绝。
2. `node.revised`：`{statement?, scope?, review_after?, falsifier?, kind?, reason, note?}`。`kind` 变更仅允许 `conjecture -> fact`，且要求当前派生置信度为 `verified` 且 `source.quote` 非空。
3. `node.deprecated`：`{reason}`。
4. `evidence.added`：`{evidence_id, kind: testimony|experiment|observation|document|derivation, method, result: supports|refutes|inconclusive, scope?, observed_at, reproducible: bool, excerpt?, path?, uri?, note?, file_sha256?}`。
   - 若带 `path`：必须为项目根内的相对路径（禁止绝对路径、`..` 与符号链接逃逸），`excerpt` 必填且在文件内做空白规范化后必须唯一命中一次，`append` 时自动计算并写入 `file_sha256`。
5. `evidence.retracted`：`{evidence_id, reason}`。
6. `defeater.raised`：`{defeater_id, statement}`。
7. `defeater.resolved`：`{defeater_id, resolution: refuted|accepted|mitigated, note}`。`accepted` 表示反驳成立，永久阻止 `verified`。
8. `search.recorded`：`{search_kind: "defeater_search", outcome: none_found|found, note}`。
9. `edge.proposed`：`{edge: {src, dst, type: depends|supports|contradicts}, rationale, reopen_reason?}`。初始状态为 `proposed`。已被 `rejected` 的边再次提议若未带 `reopen_reason`，`check` 将报警告。
10. `edge.resolved`：`{edge: {src, dst, type}, state: confirmed|rejected|investigating, note}`。若无先前提议则直接创建该边（人工声明）。创建环路的 `confirmed depends` 边在 `append` 时拒绝。

语义说明：`src depends dst` 表示 `src` 依赖 `dst`（`dst` 失效为 `out` 时，`src` 随之失效）。

## 派生规则

- **scope 冲突**：证据 `scope` 与节点 `scope` 在同一键上取值不同，不计入置信度并在 `check` 中发出警告。
- **置信度**（仅 `conjecture` 与 `fact`；`goal` 与 `decision` 为 `null`），按优先级匹配第一项：
  1. `refuted`：存在未撤回且无 scope 冲突的 `refutes` 证据，或存在 `accepted` 反驳项。
  2. `verified`：存在 ≥1 条未撤回且无 scope 冲突、类型为 `{experiment, observation, document}` 且 `reproducible=true` 的支持证据；无未解决反驳项；且存在 `outcome=none_found` 的 `defeater_search` 记录，或存在至少一条反驳项且所有反驳项均已解决为 `refuted`/`mitigated`。（采用非空判据以确保零反驳项时 `defeater_search` 发挥实际门禁作用。）
  3. `supported`：存在 ≥1 条未撤回且无 scope 冲突的支持证据（`testimony` 最多到此）。
  4. `conjecture`：其他情况。
- **有效性 (`validity ∈ {in, out}`)**：当且仅当节点已 `deprecated`，或置信度为 `refuted`，或经 `confirmed depends` 边传递依赖某个 `out` 节点时为 `out`。
- **未解决的失效节点 (`NODE_OUT_UNRESOLVED`)**：未被 `deprecated` 且置信度非 `refuted` 的节点若处于 `validity=out`，`quine check` 将报 `ERROR [NODE_OUT_UNRESOLVED]` 并给出上游失效链（如 `D5 ← F5(refuted)`）。合法解除方式仅为：`node.deprecated`、将导致失效的边改为 `rejected`，或对 `under` 边改挂到有效选项下。被反驳的节点自身处于 `out` 为正常状态，不报错。
- **conflict（派生标记）**：两个 `validity=in` 且未 `deprecated` 的节点之间存在 `confirmed contradicts` 边。
- **review_due**：当 `review_after < now` 时触发警告（可通过 `--now` 注入测试时间）。

## SQLite 投影

包含表：`nodes`、`edges`、`evidence`、`defeaters`、`searches`、`cards`、`replay_cursor`（记录 `last_event_id`）、`file_cursors`、`seen_events`、`replay_errors`，以及在支持 FTS5 时建立 `nodes_fts`（否则自动降级为 `LIKE`）。可达性遍历使用环安全的 `WITH RECURSIVE ... UNION ...` 递归 CTE。
