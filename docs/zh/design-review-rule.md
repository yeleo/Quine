<!-- source-sha256: 10f83dc60fb9ea0ccf5c53c27ddac6a2838c196b29c5128a118da8bd4f4b2eff -->
# 设计文档：扩展复查规则（`D31`）——尚未实现

> **状态：** 仅设计方案（目标版本在 `0.6.0` 之后）。**本文档不修改任何运行时代码、事件格式或 CLI 行为。**
> 对应作者已确认的 `dogfood` 决策 **`D31`**：*“上游有任何变动（包括变得更可靠），所有直接和间接受影响的内容都要复查；先由 AI 逐条查，只有结论可能要改或 AI 拿不准时才找人。”*

## 背景：现行规则（`D17`）与目标规则（`D31`）对照

在 Quine 现行派生规则（`D17`，见 `src/quine_belief/core/derive.py`）下：

- **仅限直接上游：** `compute_node_needs_review(state, node)` 只检查直接（1 跳）已确认上游节点（`confirmed_depends_adj` 与 `confirmed_under_by_src`）的 `u.state_ts > node.ack_ts`。
- **仅限部分变更：** `u.state_ts` 只在 `statement`、`scope`、`kind`、`options`、`question_status`（`open -> answered | dropped`）、`validity`（`in <-> out`）、`deprecated` 变化或**置信度降级**（`refuted < conjecture < supported < verified`）时更新。
- **当前忽略的变更：** 置信度升级（如 `conjecture -> supported -> verified`）、已支撑或已验证节点新增支持证据、不翻转 `refuted` 的 `defeater.resolved`（`refuted`/`mitigated`）、`search.recorded`、元数据修订（`falsifier`、`note`、`revisit_if`、`review_after`），以及 `2` 跳及以上的间接受影响，目前均**不会**标记下游复查。

在 **`D31`** 下，*任意*上游变动（包括变得更可靠）均须驱动对*所有*直接和间接受影响下游条目的复查，并通过两阶段工作流由 AI 先承担例行逐条核查工作量，仅当结论可能要改或存在不确定性时再提交给人拍板。

---

## （a）“AI 已复查”的记录方式、防冒充红线与现行人工闸门共存机制

### 1. 选定机制：独立事件类型 `node.ai_reviewed` + 分离字段 `ai_ack_ts`

新增一个不设人工闸门的事件类型 `node.ai_reviewed`（对应 `quine-ops/1` 操作 `ai_review`），并在 `NodeState` 中维护与人工确认隔离的派生字段：

- **事件信封（`schema_v = 2` 向后兼容增量扩展）：**
  - `type`：`"node.ai_reviewed"`
  - `subject`：目标节点 ID（如 `"D15"`）
  - `actor`：`{ "type": "ai" | "human", "id": "<agent-id>", "model"?: "<model-id>" }`（`node.ai_reviewed` 仅用于记录 AI 阶段复查，绝不改写人工 `ack_ts`；人工确认继续使用 `reaffirm`）
  - `source`：严格限定为 `{"kind": "derivation", "ref": "<review-context>"}` 或 `{"kind": "evidence", "ref": "<evidence-ref>"}`（**必须拒绝** `source.kind = "human_utterance"` 与 `source.kind = "delegated"`，防止 AI 借此附带伪造人类原话或冒充授权）
  - `payload`：
    ```json
    {
      "outcome": "no_change_needed",
      "reviewed_upstream_ts": "2026-12-10T04:00:00.000Z",
      "upstream_frontier": ["F7", "C6"],
      "rationale": "F7 and C6 gained reproducible supporting evidence; D15 conclusion and chosen option remain unchanged.",
      "uncertain_points": []
    }
    ```
    字段约束：
    - `outcome` 取值限定为 `{"no_change_needed", "escalate_to_human"}`
    - `reviewed_upstream_ts`：本次 AI 核查覆盖到的上游最新有效变更时间戳
    - `upstream_frontier`：非空列表，记录本次逐条核查所对照的直接/间接上游节点 ID
    - `rationale`：非空理由说明，解释为何下游语义与结论仍然成立，或为何可能需调整
    - `uncertain_points`（可选字符串数组；当 `outcome == "escalate_to_human"` 时必填且非空）

- **`NodeState` 上的分离派生字段（`src/quine_belief/core/models.py`）：**
  - `ack_ts`：**人工**确认时间戳（取 `node.created` 的 `ts` 与各人工 `node.reaffirmed` `ts` 之最大值）。`node.ai_reviewed` 绝不修改 `ack_ts`。
  - `ai_ack_ts`：AI 核查有效基线时间戳，按 `ack_ts` 与所有 `outcome == "no_change_needed"` 的 `node.ai_reviewed` 事件中 `min(ev.ts, payload.reviewed_upstream_ts)` 的最大值计算（将 `reviewed_upstream_ts` 上限截断在 `ev.ts`，确保陈旧预览批次不会提前覆盖并发写入的后续变更）。
  - `escalation_state`：`None | {"escalated_ts": str, "reason": str, "uncertain_points": list[str], "event_id": str}`，只要发生 `outcome == "escalate_to_human"` 即置位，且只有在同一 `subject` 上出现**时间严格晚于 `escalated_ts` 的后续人工闸门决议**（`node.reaffirmed`、实质性 `node.revised`、`option.state_set`、`edge.resolved` 或 `node.deprecated`）时才可清除。
  - 派生状态枚举 `review_state`：`{"clean", "needs_ai_review", "needs_human_review"}`（与向后兼容布尔字段 `needs_review = (review_state != "clean")` 并行输出）。

### 2. 严格防冒充不变量（不得冒充人的确认）

1. **`ack_ts` 物理隔离：** 重放 `node.ai_reviewed` **严禁**修改 `node.ack_ts`。
2. **保留 `delegated` 标记：** 仅带 `source.kind == "human_utterance"` 的 `node.reaffirmed` 能清除 `delegated = True`；`node.ai_reviewed` **不得**清除 `delegated`。
3. **不绕过既有人工闸门：** `node.ai_reviewed` 不能替代任何人工闸门操作（`edge.resolved`、`option.defined`、`option.state_set`、`node.deprecated`、`node.reaffirmed`、修改决策 `statement`/`scope` 的 `node.revised`、变更 `kind` 的 `node.revised`、`kind="testimony"` 的 `evidence.added`、`question.answered`、`question.dropped`）。AI 在复查中一旦决定修改决策结论、切换选项或将猜想升级为事实，仍须走既有的 `quine apply` 复述确认流程（`source.quote` + `source.confirmation.readback` + `source.confirmation.quote`，或合法 `delegated`）。
4. **升级锁定（`outcome = "escalate_to_human"`）：** 一旦写入 `"escalate_to_human"`，`review_state` 即锁定为 `needs_human_review`，**不得**通过再补一条 `node.ai_reviewed(outcome="no_change_needed")` 自降级清除（除非先有人工事件落地）。
5. **禁止伪造 `human_utterance`：** 写入校验拒绝 `source.kind == "human_utterance"` 的 `node.ai_reviewed`（提示改用 `reaffirm`）。

### 3. 与现行人工闸门（`node.reaffirmed`）的共存关系

| 上游变化后的情形 | 先由谁处置 | 写入的事件 | `review_state` 变化 |
| --- | --- | --- | --- |
| 上游变动后下游语义明显不变、结论依然稳固 | AI（只读核查并写明理由） | `node.ai_reviewed`（`outcome="no_change_needed"`） | `needs_ai_review` -> `clean` |
| 上游证据强化使猜想具备 `promote` 条件 | AI 预览 `promote` 并请人确认 | `promote`（`human_utterance` + 确认） | 经人确认后执行 `node.revised` |
| AI 拿不准，或判断下游结论/选项可能需要修改 | AI 提交升级标记 | `node.ai_reviewed`（`outcome="escalate_to_human"`） | `needs_ai_review` -> `needs_human_review` |
| 人复核升级项后确认原结论无须修改 | 人经 `apply` 复述确认 | `node.reaffirmed`（`human_utterance` + 确认） | `needs_human_review` -> `clean`（推进人工 `ack_ts` 并同步消警） |
| 人不等 AI 先查，直接确认或修改节点 | 人直接操作 | `node.reaffirmed` / `node.revised` / `node.deprecated` | 直接覆盖此前待查基线（`ack_ts` 高于上游变动时间） |

---

## （b）间接受影响的传播规则与环的处理

### 1. `D31` 下触发下游 `change_ts(u)` 的上游事件范围

在 `D31` 下，将节点自身语义/可靠性变动（涵盖置信度升格与降格）全部纳入传播源：

- **纳入传播的上游变更事件（作用于未废弃节点 `u`）：**
  - `node.revised`：`statement`、`scope`、`scope_universal`、`kind`、`falsifier`、`revisit_if`、`note` 任一变更，以及仅修改 `review_after` 日期的修订。**作者已决定（2026-12-10）：触发**（所有 `node.revised` 均触发下游 AI 复查，仅调整 `review_after` 也不豁免——宁可多查，AI 复查成本低）。
  - `node.deprecated`：废弃节点 `u`。
  - `option.defined`、`option.state_set`：决策 `u` 上任何选项定义或状态变化（不再限于 `chosen` 翻转）。
  - `evidence.added`、`evidence.retracted`：**全部**证据增撤事件（包含 `supports`、`refutes`、`inconclusive`；无论触发 `conjecture -> supported -> verified` 升格、同级增强还是降格，均纳入触发）。
  - `defeater.raised`、`defeater.resolved`：提出或解决（`refuted`、`accepted`、`mitigated`）反驳项。
  - `search.recorded`：补充 `defeater_search` 记录（因 `none_found` 可促成 `verified`）。
  - `question.answered`、`question.dropped`：上游问题节点关闭。
  - 自身结构依存变化：对某节点 `src` 新增确认 `depends`/`under` 边，或既有已确认依存边被改为 `rejected`/`investigating`/`proposed` 时，更新 `src` 自身的变更时间戳，使其下游也感知基础已变化。
  - 仅用于清除 `delegated` 标记（且内容、证据、选项与有效性未变）的 `human_utterance` `node.reaffirmed`。**作者已决定（2026-12-10）：触发**（清除 `delegated` 均触发下游 AI 复查，不再保留为不传播——宁可多查，AI 复查成本低）。

- **不触发下游传播的事件：**
  - 所有只读命令（`check`、`pack`、`tree`、`show`、`why`、`card`、`impact`、`questions`、`stats`）。
  - 上游节点 `u` 上的 `node.ai_reviewed`（仅表示 AI 已核查 `u`；若 AI 借此修改 `u`，随附的 `node.revised` 或 `option.*` 事件会正常触发下游）。
  - 内容、证据、选项、有效性及 `delegated` 状态均未变更的纯 `node.reaffirmed`（清除 `delegated` 的情况已移入上方触发列表）。

### 2. 传递传播语义（`depends` + `under` 与建边确认时间戳边界）

仅沿已确认边传播：**confirmed `depends`**（`confirmed_depends_rev`: `u -> src`）与 **confirmed `under`**（`confirmed_under_by_dst`: `u -> child`）。`proposed`、`investigating`、`rejected`、`supports` 与 `contradicts` 边不传播强制 `review_state`（`quine impact` 仍按现状将 `proposed`/`investigating` 边列为 `possible`）。

采用**重放阶段前向因果传播（Forward Causal Propagation）**：
- 在边 `e = (child -> upstream)` 的确认时间戳 `edge_ts(e)` **之前**发生于 `upstream` 上的历史事件，在人确认边 `e` 时已经存在并可见；若传播建边前时间戳，会让先建节点、后补齐证据再确认连边的节点产生误报（见第 (c) 节 `dogfood` 实测）。
- 因此，在按 `(ts, id)` 确定性重放过程中，每当纳入传播的变更事件在时刻 `ts` 改变节点 `u` 时，沿当前已确认的反向依存边（`confirmed_depends_rev` 与 `confirmed_under_by_dst`）从 `u` 执行前向 BFS，更新所有直接（1 跳）与间接（`>= 2` 跳）可达未废弃下游节点 `child` 的 `child.latest_upstream_change_ts = max(child.latest_upstream_change_ts, ts)`。
- 当一条新确认边 `(child -> u)` 在时刻 `ts` 提交时，仅严格晚于 `ts` 的上游后续变更沿该边前向传播；若建边当下 `u` 已处于 `validity="out"`、`refuted` 或未决 `question` 状态，`NODE_OUT_UNRESOLVED` 与 `OPEN_QUESTION_BLOCKS` 规则会立即给出提示。

### 3. 环的处理策略

- **写入期拦截：** 在严格模式（`apply` / `append`）下，`edge.resolved(confirmed)` 创建 `depends`/`under` 环路已被 `CYCLE_DETECTED` 直接拒绝。
- **重放/手改日志容错：** 若历史或手工编辑的 JSONL 日志中出现环路（由 `quine check` 报 `ERROR [CYCLE_DETECTED]`），传播过程（无论按事件做前向 BFS，还是全图定点求值）都**必须**维护单次传播局部的 `visited: set[str]` 集合，保证每个节点每次仅入队一次（最坏时间复杂度封顶为 `O(V + E)`），彻底避免递归死循环或菱形图重复访问。
- **菱形重复路径（`A -> B -> D`、`A -> C -> D`）：** 每次前向传播使用 `visited`，避免重复访问 `D`，并且只更新一次 `D.latest_upstream_change_ts = max(D.latest_upstream_change_ts, ts)`。

---

## （c）与现行 `D17` 的迁移方案及对 `dogfood` 的实际影响

### 1. 对现有 `dogfood` 库的实测影响（基于 `main` `ee642c4`：`60` 节点、`29` 边、`143` 事件）

实查当前 `dogfood` 状态结果如下：

- **现行 `D17` 现状：** 当前 **`0` 个节点** 处于 `needs_review = true`（`quine check` 的 `NEEDS_REVIEW` 为 `0`）。
- **已确认依赖最大深度：** `2` 跳（节点 `D15`、`D17`、`D18`）。
- **历史时间戳对照结果：**
  1. **前向建边后因果模型（选定方案）：** 全库 `60` 个节点与全部多跳路径上，没有任何已确认边在确认连边之后出现过未确认的上游变更（核查全部相关节点：`D15` 的 `ack_ts` `.066Z` 晚于 `D5` 的 `.065Z` 变更；`F11`、`D30` 与 `Q2` 均无下游依存节点）。因此在该模型下，**现有 `dogfood` 存量待查积压为 `0` 条**，不会造成历史误报。
  2. **若朴素扩大 `node.state_ts` 且不考虑建边时间顺序：** 仅有 **3 个引导期节点**（`D3`、`D5`、`D13`）会因 `node.created`/`evidence.added` 时间晚于自身初始创建 `ack_ts` 而触发 `needs_ai_review`（`D9` 建于 `.027Z` 而 `D3` 建于 `.021Z`、`D5` 建于 `.023Z`；`F7`/`C6` 建于 `.046Z–.050Z` 而 `D13` 建于 `.036Z`），但它们的 `depends` 边均是在这批节点与证据完成**之后**（`.030Z`、`.031Z`、`.051Z`、`.052Z`）才确认连边的。采用前向因果传播即可自然消除这 3 条伪触发；若按朴素方案迁移，则上线时对这 3 条执行一次 `ai_review` 核查批即可清零。

### 2. 分阶段迁移步骤

1. **存储与缓存无痛升级：** 保持 JSONL 事件日志 `schema_v = 2` 向后兼容不变；SQLite 投影表新增 `ai_ack_ts`、`escalated_ts`、`escalation_note` 与 `review_state` 列，并将 `PROJECTION_SCHEMA_VERSION` 由 `"5"` 升为 `"6"`，旧缓存目录会自动执行 `--full` 全量重建。
2. **历史事件重放兼容：** 早于 `node.ai_reviewed` 引入前的事件流可确定性重放；若某节点在现有 `D17` 下原本就处于 `needs_review`，迁移后归类为 `needs_ai_review`（先由 AI 梳理，仍不可跳过人）。
3. **在代码实现完成后再处理 `D17`：** 仅当本设计对应代码真正落地时，通过 `quine apply --commit`（经人类复述确认）修订或废弃 `D17` 为由 `D31` 取代，并归档操作文件到 `dogfood/ops/`（本设计文档 PR 不修改 `dogfood`、不改 `D17`）。
4. **严禁静默洗历史：** 不得通过改写旧事件时间戳或自动补充未确认的 `node.reaffirmed` 来“压平”历史。

---

## （d）对 `pack`、`check`、`tree` 输出的改动

### 1. `quine check`

- **警告码拆分：**
  - 将原先单一的 `WARN [NEEDS_REVIEW]` 明确拆分为两条警告码：
    - `WARN [NEEDS_AI_REVIEW]`：节点 `n` 存在未经过 AI 复查的上游变更（`latest_upstream_change_ts > max(ack_ts, ai_ack_ts)`）；下一步引导指向执行逐条核查并在 `quine apply` 提交 `ai_review`（结论需改时升级或请人 `reaffirm`）。
    - `WARN [NEEDS_HUMAN_REVIEW]`：节点 `n` 已被 AI 标记 `escalate_to_human`，等待人工确认或处置（`reaffirm`、`revise_node`、`set_option_state`、`resolve_edge` 或 `deprecate_node`）。
  - 两者均属于 `WARN` 级别（无 `ERROR` 时仍以退出码 `0` 退出）；默认按错误码聚合并给出前 3 个节点 ID 示例，`--verbose` 展开全部。
  - `--json check`：`counts.warnings` 分别计数 `NEEDS_AI_REVIEW` 与 `NEEDS_HUMAN_REVIEW`，每条 finding 的 `params` 附加 `upstream_ids`（变动祖先节点）与 `latest_upstream_ts`，不回显原话正文。

### 2. `quine pack`

- **`New-Session Notice`（新会话须知）更新：** 新增一条工作纪律提示：新会话 AI 应先逐条核对 `NEEDS_AI_REVIEW` 队列（结论不改时写入 `ai_review` `no_change_needed`；结论可能改或拿不准时标记 `escalate_to_human` 交由人决定）。
- **`Todos` 分级（第 5 节）：** 固定按以下 6 级优先级排列：
  - **Tier 1（`priority=1`）：** `ERROR` 条目。
  - **Tier 2（`priority=2`）：** 需人介入的高优 `WARN`（`NEEDS_HUMAN_REVIEW`、`CONFLICT`、`REVIEW_DUE`、`OPEN_DEFEATER`）。
  - **Tier 3（`priority=3`）：** `OPEN_QUESTION_BLOCKS`。
  - **Tier 4（`priority=4`）：** `NEEDS_AI_REVIEW`（待 AI 例行核查队列；受 `--max-chars N` 预算限制时，尾部回退优先裁剪 Tier 4–6，保留 Tier 1–3，并在 `truncated_count` 如实计数、零静默丢失）。
  - **Tier 5（`priority=5`）：** `PROMOTABLE_CONJECTURE`。
  - **Tier 6（`priority=6`）：** `UNRESOLVED_EDGE`（`proposed` / `investigating`）。
- **徽标与 JSON 结构兼容：**
  - Markdown 徽标中英文分别显示为 `[needs_ai_review]` / `[待AI复查]` 与 `[needs_human_review]` / `[需人工复核]`。
  - JSON 节点条目（`decisions`、`goals`、`conclusions`、`active_conjectures`）新增 `"review_state": "clean" | "needs_ai_review" | "needs_human_review"`，同时保留布尔字段 `"needs_review": review_state != "clean"` 以兼顾兼容。

### 3. `quine tree`（含 `show` / `card` / `render`）

- **`quine tree`：** 行内徽标由 `[needs_review]` 细化为 `[needs_ai_review]` 与 `[needs_human_review]`；`--only-issues` 同时匹配两者。
- **`quine show` 与 `quine card`：** 新增展示 `review_state`、`ai_ack_ts`、`latest_upstream_change_ts` 与升级原因/存疑点（若已升级）；将 `review_state` 纳入 `card.status_digest` 计算（对应 `PROJECTION_SCHEMA_VERSION` 升级）。
- **`quine render`：** `views/tree.md` 区分输出 `NEEDS_AI_REVIEW` / `NEEDS_HUMAN_REVIEW`（`待AI复查` / `需人工复核`），`views/cards.md` 同步包含 `review_state` 字段。

---

## （e）备选方案对比与取舍（4 个方案）

| 方案 | 做法描述 | 优点 | 缺点与风险 | 结论 |
| --- | --- | --- | --- | --- |
| **方案 1：新增 `node.ai_reviewed` 事件 + 两级 `review_state` 状态** | 新增专用 `node.ai_reviewed` 事件及 `ai_review` 操作，物理区分 `ai_ack_ts` 与人工 `ack_ts`，并用 `escalate_to_human` 锁定 `needs_human_review`。 | 靠事件类型硬边界杜绝 AI 冒充人工确认；保留完整 AI 核查理由与边界轨迹；`pack`/`check`/`tree` 分流清晰。 | 需新增 1 个事件类型、1 个 CLI 操作，并升级一次 SQLite 缓存版本（`5 -> 6`）。 | **采纳** |
| **方案 2：复用 `node.reaffirmed`（加 `source.kind="ai_review"`）** | 沿用 `node.reaffirmed`，仅通过 `actor.type` 或新 `source.kind` 区分“人重申”与“AI 复查”。 | 不新增事件类型或 CLI 子命令。 | 高危兼容回归：任何遗漏判断的旧代码、脚本或后续迭代只要按 `ev_type == "node.reaffirmed"` 推进 `ack_ts` 或清除 `delegated`，就会实质让 AI 越权代替人工确认，违背防冒充铁律。 | **不采纳** |
| **方案 3：写入时实时为全部受影响下游追加 `review.flagged` 事件** | 每当上游事件提交，`quine apply` 当场向事件日志写入所有直接/间接下游的标记事件。 | 每次触发均在 JSONL 有独立历史事件落盘，无须重放推导。 | 写放大极严重（加 1 条上游证据会连带写入整棵下游子树 `O(N)` 条事件），极易引发日志 Git 合并冲突，且破坏只读命令及手工改日志的一致性。 | **不采纳** |
| **方案 4：限制传播跳数或仅限置信度降级触发（如 `depth <= 2`）** | 仅传播有限深度或继续跳过“更可靠”的上游升级以压低待查数量。 | 深层大图中待复查清单更短。 | 直接违背作者已确认的 `D31`（上游任何变动包括变得更可靠、覆盖全部直接与间接依赖）。降噪应靠 AI 批查与视图过滤参数实现，不能静默丢弃依赖覆盖。 | **不采纳** |

---

## （f）实现拆分为小任务及验收标准

1. **任务 1 —— 数据模型、事件校验与 `ai_review` 操作**
   - *范围：* `src/quine_belief/core/models.py`、`validate.py`、`apply.py`、`i18n/{en,zh}.py` 与单元测试。
   - *验收标准：* `node.ai_reviewed` 严格校验 `outcome`、`reviewed_upstream_ts`、`upstream_frontier` 与 `rationale`；拒绝 `source.kind in {"human_utterance", "delegated"}`；确认 `node.ai_reviewed` 绝不改动 `ack_ts`、绝不清除 `delegated`，且 `escalate_to_human` 后无法被第二条 `ai_review` 自解除。
2. **任务 2 —— 传递传播引擎与 SQLite 投影升级（`PROJECTION_SCHEMA_VERSION = "6"`）**
   - *范围：* `src/quine_belief/core/derive.py`、`projection.py`、`graph.py` 与单元测试。
   - *验收标准：* 任意上游语义/证据/反驳/检索/选项/问题关闭/废弃事件均沿已确认 `depends` 与 `under` 边前向传递传播（尊重建边确认时间并用 `visited` 在有环图上保证终止）；上游置信度升级同样使 `1` 跳和 `>= 2` 跳下游进入 `needs_ai_review`；SQLite 增量更新与 `--full` 重建逐行完全一致。
3. **任务 3 —— 只读与检查命令改造（`check`、`pack`、`tree`、`show`、`card`、`impact`、`render`）**
   - *范围：* `src/quine_belief/core/{check,pack,graph,render}.py`、`cli/`、`i18n/{en,zh}.py` 与单元测试。
   - *验收标准：* `check`（含 `--json`）、`pack`（须知、分级 `todos`、裁剪顺序与双语/JSON 平价）、`tree`（徽标与 `--only-issues`）、`card`（`status_digest`）、`impact --simulate`（`will_need_review` 涵盖间接传递下游）与 `render` 全部明确区分 `NEEDS_AI_REVIEW` 与 `NEEDS_HUMAN_REVIEW`，原有 `--max-chars` 预算测试无退化。
4. **任务 4 —— `dogfood` 迁移与处置 `D17`**
   - *范围：* `dogfood/`（经人确认执行 `quine apply --commit`）、`tools/rebuild_dogfood.py`、`tests/test_t4_dogfood.py`。
   - *验收标准：* `rebuild_dogfood.py --check-temp --no-pyyaml --no-pypi --no-github` 以 `0` 错误通过；经人工确认修订或废弃 `D17` 指向 `D31` 并完成首轮 `dogfood` 核查清零；视图及 Windows/WSL 全量测试通过。
5. **任务 5 —— 规范文档与适配器同步**
   - *范围：* `docs/{en,zh}/{data-model,cli,dialogue-protocol}.md`、`adapters/src/`、自动生成的 `adapters/`、`tools/check_docs_parity.py`、`CHANGELOG*.md`。
   - *验收标准：* `python tools/check_docs_parity.py` 通过、`python adapters/build.py --check` 通过（且 `AGENTS.md` 不超过 `12` 行）、`tools/scan_privacy.py` 工作树命中为 `0`。
