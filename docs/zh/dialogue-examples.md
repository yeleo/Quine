<!-- source-sha256: 474b14cb5cd82ae6598e11ea534707aaeeec7e90f782704f8f64e94bd92ac6ea -->
# Quine 带批注对话协作示范

以下九段对话示范 Quine 的完整协作工作流（`quine apply` 先复述确认 -> 预览 -> 人明确确认 -> `--commit --expect-digest`）、每层不超过 10 行的滚动账本复述，以及“事实落地”（`source.confirmation`、`assert_fact`、不确定改记猜想、`hearsay_only` 与 `kind=question` 未决问题）边界。每段均对应 `docs/examples/*.json` 中的真实可执行操作文件，并附带程序按 `--lang zh` 实测生成的预览输出（非手写）。

## 示例 1：新项目从根目标起问（`01-new-project.json`）

> 批注：先锁定根目标再收拢技术选项；用不超过 10 行的滚动账本复述，并在 AI 写入 `human_utterance` 时附上 `source.confirmation`（常规 `readback` + `quote`，或人对所列选项的直接选择 `same_as_quote=true`），默认先预览再提交。

**人：** 我想做一个本地优先的 Python CLI 任务清单工具，零第三方依赖，用本地 JSON 文件存任务。CLI 参数解析怎么定？
**AI（先复述确认、提出方案并预览）：** 我先复述确认根目标 `G1` 与待定决策 `D1`；标准库 `argparse` 可支持子命令且不引入外部依赖。当前滚动账本与预览如下：

```text
滚动账本（分层复述）：
G1 [goal] 本地优先、零第三方依赖的 Python CLI 任务工具
└─ D1 [decision] CLI 参数解析策略 -> chosen: argparse；rejected: manual_argv
```

命令：`quine --lang zh apply --file docs/examples/01-new-project.json --actor-type ai --actor-id quine-agent`

```text
预览通过：6 个操作（预计 6 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 6 | 新建节点 (2): G1(goal), D1(decision)
  人工闸门标记操作 (3): #3 define_option->D1, #4 define_option->D1, #6 resolve_edge->D1->supports->G1
  各操作来源 (source):
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, that root goal is accurate.", "readback": "Root goal G1: build a local-first Python CLI task tracker using stdlib only and local JSON file storage.", "rounds": 1}, "kind": "human_utterance", "quote": "I want a local-first Python CLI task tracker with zero third-party dependencies, storing tasks in a local JSON file."}
    - #2 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, log D1.", "readback": "Open decision D1 on CLI argument parsing (single selection, revisit if subcommands exceed 15 or require shell completion plugins).", "rounds": 1}, "kind": "human_utterance", "quote": "How should we parse CLI arguments without third-party libraries?"}
    - #3 define_option (option.defined -> D1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "readback": "Option A (chosen): use Python stdlib argparse; Option B (rejected): manual sys.argv parsing.", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
    - #4 define_option (option.defined -> D1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
    - #5 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #6 resolve_edge (edge.resolved -> D1->supports->G1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
  digest: 89b9858ce4e8ebadf4779a6c6178b3c362bdcfb1cee0c79f2a53211c65bc8289
  确认提交请运行: quine apply ... --commit --expect-digest 89b9858ce4e8ebadf4779a6c6178b3c362bdcfb1cee0c79f2a53211c65bc8289
```

**人：** 确认，使用标准库 argparse。
**AI：** 传入上述预览 digest 与 `--commit --expect-digest` 执行原子提交。

## 示例 2：存量项目的只读盘点（`02-existing-inventory.json`）

> 批注：进入已有项目先只读盘点；尚未经运行时验证或作者确认的推论必须记为 `conjecture` 与 `proposed` 边，绝不伪装成 `fact`；已确认目标附上 `source.confirmation`。

**人：** 修改代码之前，先盘点一下这个仓库里现有的东西。
**AI（只读盘点与预览）：** 我只读检查了 `pyproject.toml`（未改动任何源码）。先通过复述确认根目标 `G1`，再把未经验证的推论记为 `C1` 与 `proposed` 边：

```text
滚动账本（分层复述）：
G1 [goal] 重构前先盘点现有遗留服务代码库
└─ C1 [conjecture] 从配置推测 max_workers <= 8（尚待核实）
   边 (proposed)：C1 -[supports]-> G1
```

命令：`quine --lang zh apply --file docs/examples/02-existing-inventory.json --actor-type ai --actor-id quine-agent`

```text
预览通过：3 个操作（预计 3 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 3 | 新建节点 (2): G1(goal), C1(conjecture)
  人工闸门标记操作 (0): 无
  各操作来源 (source):
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, record that goal first.", "readback": "Root goal G1: perform a read-only inventory of the existing codebase before proposing any edits.", "rounds": 1}, "kind": "human_utterance", "quote": "Inventory what we already have in this repo before editing anything."}
    - #2 add_node (node.created -> C1): {"kind": "derivation", "ref": "pyproject.toml"}
    - #3 link (edge.proposed -> C1->supports->G1): {"kind": "derivation"}
  digest: 3208940d57eb76ea5d8ee35b714eeab696fffaa15a5d84810494e54971550c94
  确认提交请运行: quine apply ... --commit --expect-digest 3208940d57eb76ea5d8ee35b714eeab696fffaa15a5d84810494e54971550c94
```

**人：** 好，先把根目标与盘点基线落盘，下一步再核查 `max_workers`。
**AI：** 带 `--expect-digest` 确认提交。

## 示例 3：抓矛盾（`03-catch-contradiction.json`）

> 批注：当新需求与已确认适用范围为全域（`scope_universal=true`）的 `fact` 冲突时，显式建立 `contradicts` 边暴露矛盾（可用 `quine check` / `quine impact` 查看影响），请人拍板取舍。

**人：** 确认约束：工具必须完全离线运行，禁止任何外发网络调用。不过早期草稿里还提过每小时一次 HTTPS 心跳。
**AI（捕获矛盾并预览）：** 每小时 HTTPS 心跳与已确认的全域离线事实 `F1` 直接冲突。先通过复述确认 `F1` 与 `C1`，并建议确认 `contradicts` 边以防止隐患被掩盖：

```text
滚动账本（分层复述）：
F1 [fact, scope_universal] 工具完全离线运行，禁止外发网络请求
C1 [conjecture] 同步进程需每小时发送 HTTPS 遥测心跳
!! 边 (confirmed)：C1 -[contradicts]-> F1 -> quine check 将报错提醒冲突
```

命令：`quine --lang zh apply --file docs/examples/03-catch-contradiction.json --actor-type ai --actor-id quine-agent`

```text
预览通过：4 个操作（预计 4 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 4 | 新建节点 (2): F1(fact), C1(conjecture)
  人工闸门标记操作 (1): #4 resolve_edge->C1->contradicts->F1
  各操作来源 (source):
    - #1 add_node (node.created -> F1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, that universal offline rule is exact.", "readback": "Confirmed universal fact F1: the tool must run strictly offline with zero outbound network calls.", "rounds": 1}, "kind": "human_utterance", "quote": "Constraint confirmed: the tool must run completely offline with zero outbound network calls."}
    - #2 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, record that earlier heartbeat item as a conjecture.", "readback": "Open conjecture C1: the earlier draft proposed an hourly HTTPS heartbeat to a telemetry server.", "rounds": 1}, "kind": "human_utterance", "quote": "Earlier draft also mentioned an hourly HTTPS heartbeat."}
    - #3 link (edge.proposed -> C1->contradicts->F1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->contradicts->F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "readback": "Confirm contradicts edge C1 -> F1 so quine check keeps surfacing the conflict until C1 is resolved or deprecated.", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Yes, record that contradiction between offline-only and the telemetry heartbeat."}
  digest: d813ca83cab666a94f5db5b18853559b806dd61fa0145f69898166680e3404d7
  确认提交请运行: quine apply ... --commit --expect-digest d813ca83cab666a94f5db5b18853559b806dd61fa0145f69898166680e3404d7
```

**人：** 是的，先把完全离线约束与遥测心跳之间的矛盾记下来。
**AI：** 带 `--expect-digest` 提交后，再向人确认是否废弃 `C1` 以消除活跃冲突。

## 示例 4：“需要调查”与预算耗尽的如实汇报（`04-investigate-budget-exhausted.json`）

> 批注：检索预算用尽时如实停在 `conjecture`，不得编造证据或强行晋升；用 `record_search`（必填非空 `method` 与 `query`，属自述记录）、待解 `defeater` 留痕，并附带可执行下一步（规则 23）。

**人：** 查一下 Windows CI 跑符号链接测试是否需要特殊权限，最多搜 2 次就停。
**AI（如实汇报预算耗尽并预览）：** 两次检索预算已耗尽，离线环境缺少托管 runner 实测记录，无法确认所有 Windows 策略组合。我将 `C1` 保留为 `conjecture`，记录检索并挂起 `DF1`：

```text
滚动账本（分层复述）：
C1 [conjecture] Windows 用户态符号链接通常需特权或开发者模式
├─ search："WinError 1314 symlink unprivileged Windows"（none_found，自述）
└─ DF1 [open] 开发者模式与 GitHub runner 尚未实测 -> 下一步需真机调查
```

命令：`quine --lang zh apply --file docs/examples/04-investigate-budget-exhausted.json --actor-type ai --actor-id quine-agent`

```text
预览通过：3 个操作（预计 3 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 3 | 新建节点 (1): C1(conjecture)
  人工闸门标记操作 (0): 无
  各操作来源 (source):
    - #1 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, log that conjecture and investigate within 2 searches.", "readback": "Open conjecture C1: unprivileged Windows symlinks require special privilege or Developer Mode (capped at 2 searches).", "rounds": 1}, "kind": "human_utterance", "quote": "Check whether Windows CI needs special privileges for the symlink test, and stop after 2 searches."}
    - #2 record_search (search.recorded -> C1): {"kind": "derivation"}
    - #3 raise_defeater (defeater.raised -> C1): {"kind": "derivation"}
  digest: cbf6c610530d325f4572cf569376ea0dd8e27897d5c46eb6a3f812ce3ad911a1
  确认提交请运行: quine apply ... --commit --expect-digest cbf6c610530d325f4572cf569376ea0dd8e27897d5c46eb6a3f812ce3ad911a1
```

**人：** 明白，按“仍需调查”的现状记下来吧。
**AI：** 带 `--expect-digest` 提交未决状态，不虚构结论。

## 示例 5：一次委托决策（`05-delegated-decision.json`）

> 批注：若人明确授权 AI 代做选择（而非模糊说“随便”去掩盖事实），**仅可在决策相关操作**上使用 `source.kind="delegated"`（必填 `quote` + `rationale`）；视图会标出 `delegated`，但不会误触 `needs_review`。

**人：** 帮忙整理 CLI 写入安全设计。预览摘要怎么保证“我看到的和写入的一致”，这部分细节由你决定。
**AI（先复述根目标、委托决策并预览）：** 先经复述确认根目标 `G1`，再将您明确授权的技术选型记录为 `source.kind="delegated"`（仅用于决策 `D1` 与其选项及支持边，不触碰任何事实/证据）：

```text
滚动账本（分层复述）：
G1 [goal] 整理信念库 CLI 写入安全工作流
└─ D1 [decision, delegated] 预览-确认摘要算法选择
   └─ chosen：sha256_canonical_json（日后人用 reaffirm 复核可清除 delegated 标记）
```

命令：`quine --lang zh apply --file docs/examples/05-delegated-decision.json --actor-type ai --actor-id quine-agent`

```text
预览通过：5 个操作（预计 5 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 5 | 新建节点 (2): G1(goal), D1(decision)
  人工闸门标记操作 (2): #3 define_option->D1, #5 resolve_edge->D1->supports->G1
  各操作来源 (source):
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, that goal is right.", "readback": "Root goal G1: design and organize the belief store CLI write safety workflow.", "rounds": 1}, "kind": "human_utterance", "quote": "Help organize the CLI write safety design."}
    - #2 add_node (node.created -> D1) [delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "SHA-256 over canonicalized JSON (resolved ops + actor) using stdlib hashlib is deterministic and zero-dependency."}
    - #3 define_option (option.defined -> D1) [gated, delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "Matches Quine's existing SHA-256 digest conventions and avoids external crypto libraries."}
    - #4 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #5 resolve_edge (edge.resolved -> D1->supports->G1) [gated, delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "D1 directly implements the write safety requirement of G1."}
  digest: 42d2b4a6c663820bd486785c42a9450bf00512f90c08b99c39e3f7d025ed3870
  确认提交请运行: quine apply ... --commit --expect-digest 42d2b4a6c663820bd486785c42a9450bf00512f90c08b99c39e3f7d025ed3870
```

**人：** 确认，提交这个委托决策。
**AI：** 使用精确 `digest` 提交；后续如人工抽查，可通过 `quine apply` 执行 `reaffirm`（带 `human_utterance`）清除 `delegated` 标记。

## 示例 6：决策前显式列前置条件（`06-decision-prerequisites.json`）

> 批注（规则 22）：在新建 `decision` 形成最终选项与确认前，AI 主动列出其前置依赖（经 `assert_fact` 落地的带 `scope`/`basis`/`certainty` 事实、未经证实的 `conjecture`，以及阻塞该决策的 `question`）；示例中的 `F1` 同时展示复述纠偏后 `first_reaction: "edited"`、`rounds: 2` 的真实记录。

**人：** 我们想通过共享缓存加快 Linux 和 Windows 开发构建。安全策略禁止把构建产物传出公司内网，这点我亲眼核对过。每仓库存储配额还没测准——选存储方案前，先把这几项前置条件挂到决策上，暂不敲定选项。
**AI（复述抓出作用域细节并列出前置条件）：** 我初版复述漏写了内网作用域（经您纠正补全 `scope={"network": "corporate-lan"}`，`rounds=2`、`first_reaction="edited"`）。现把 `F1`、`C1` 与待查问题 `Q1` 明确挂为 `D1` 的前置依赖并保持选项未决：

```text
滚动账本（分层复述）：
G1 [goal] 设计跨平台开发构建缓存分发方案
F1 [fact, supported] CI 构建缓存严禁传出企业内网（scope network=corporate-lan）
C1 [conjecture] 内网兼容 S3 存储峰值支持 2 GB/s 并发读
Q1 [question, open] 内网集群能给单仓库分配多少缓存配额？
D1 [decision, unchosen, blocked_by=Q1] 选择内网缓存后端 -> 显式依赖 F1, C1, Q1
```

命令：`quine --lang zh apply --file docs/examples/06-decision-prerequisites.json --actor-type ai --actor-id quine-agent`

```text
预览通过：11 个操作（预计 12 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 11 | 新建节点 (5): G1(goal), F1(fact), C1(conjecture), Q1(question), D1(decision)
  人工闸门标记操作 (4): #2 assert_fact->F1, #7 resolve_edge->D1->depends->F1, #9 resolve_edge->D1->depends->C1, #11 resolve_edge->D1->depends->Q1
  各操作来源 (source):
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, record G1.", "readback": "Goal G1: accelerate cross-platform developer builds via a shared cache.", "rounds": 1}, "kind": "human_utterance", "quote": "We want faster developer builds using a shared cache across Linux and Windows."}
    - #2 assert_fact (node.created + evidence.added -> F1) [gated]: {"confirmation": {"first_reaction": "edited", "quote": "Edit: limit scope to CI build cache specifically; confirmed.", "readback": "Fact F1 (scope network=corporate-lan, firsthand sure): CI build caches must stay inside the corporate LAN with zero external SaaS uploads.", "rounds": 2}, "kind": "human_utterance", "quote": "Security policy forbids uploading artifacts outside the corporate LAN, confirmed firsthand."}
    - #3 add_node (node.created -> C1): {"kind": "derivation", "ref": "docs/en/data-model.md"}
    - #4 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, track Q1 explicitly before finalizing the decision.", "readback": "Open question Q1: determine per-repository intranet cache quota before locking in eviction/backend options.", "rounds": 1}, "kind": "human_utterance", "quote": "We haven't verified the per-repo storage quota yet."}
    - #5 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, list those three prerequisites explicitly on D1.", "readback": "Decision D1 remains unchosen while linked explicitly to prerequisite F1, unverified conjecture C1, and open question Q1.", "rounds": 1}, "kind": "human_utterance", "quote": "Hold options until we list all prerequisites for the cache backend choice."}
    - #6 link (edge.proposed -> D1->depends->F1): {"kind": "derivation"}
    - #7 resolve_edge (edge.resolved -> D1->depends->F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, list those three prerequisites explicitly on D1."}
    - #8 link (edge.proposed -> D1->depends->C1): {"kind": "derivation"}
    - #9 resolve_edge (edge.resolved -> D1->depends->C1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, list those three prerequisites explicitly on D1."}
    - #10 link (edge.proposed -> D1->depends->Q1): {"kind": "derivation"}
    - #11 resolve_edge (edge.resolved -> D1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, list those three prerequisites explicitly on D1."}
  digest: 7e9639c2e477a44a49f178082e187ec8f7b6865af99476b965fbc6a17b4533af
  确认提交请运行: quine apply ... --commit --expect-digest 7e9639c2e477a44a49f178082e187ec8f7b6865af99476b965fbc6a17b4533af
```

**人：** 确认，把这三条前置条件全部明确列在 D1 上。
**AI：** 带 `--expect-digest` 提交；在配额问题 `Q1` 与基准 `C1` 核实之前，`D1` 不会草率拍板。

## 示例 7：不确定语气改记为猜想（`07-hedged-to-conjecture.json`）

> 批注（规则 18 与规则 23）：原话含“我觉得 / 应该是 / 我记得（I think / should be / remember）”等不确定语气，直接记作 `fact` 会被核心规则 `HEDGED_FACT` 拒绝；AI 复述说明原因后将其记为带 `falsifier` 的 `conjecture`，并同时挂出核实下一步的 `Q1`。

**人：** 我记得生产环境 API 网关超时时间应该是 30 秒。
**AI（不确定语气拦截 -> 改记猜想 + 下一步检查）：** 原话带有 `"I think / should be / remember"` 不确定表述，不能按 `fact` 记账。我将它落为可证伪猜想 `C1`，并关联待办问题 `Q1` 以便下一步核查 `gateway.yaml`：

```text
滚动账本（分层复述）：
C1 [conjecture, blocked_by=Q1] 生产环境上游 API 网关超时为 30 秒
└─ Q1 [question, open] 生产 gateway.yaml 中的 request_timeout 确切值是多少？
```

命令：`quine --lang zh apply --file docs/examples/07-hedged-to-conjecture.json --actor-type ai --actor-id quine-agent`

```text
预览通过：4 个操作（预计 4 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 4 | 新建节点 (2): C1(conjecture), Q1(question)
  人工闸门标记操作 (1): #4 resolve_edge->C1->depends->Q1
  各操作来源 (source):
    - #1 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Good catch, keep it as a conjecture until we inspect gateway.yaml.", "readback": "Because you said 'I think ... should be ... remember', I recorded this as unverified conjecture C1 (falsifier: gateway config/probe != 30s) with follow-up Q1 to verify gateway.yaml.", "rounds": 1}, "kind": "human_utterance", "quote": "I think the API gateway timeout should be 30 seconds, from what I remember."}
    - #2 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "readback": "Question Q1 tracks checking production gateway.yaml for the exact request_timeout setting.", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Good catch, keep it as a conjecture until we inspect gateway.yaml."}
    - #3 link (edge.proposed -> C1->depends->Q1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Good catch, keep it as a conjecture until we inspect gateway.yaml."}
  digest: f59468cb06d93dcd39c277b803dc90a041eacad404cdc1fe30dbf94d7beb9173
  确认提交请运行: quine apply ... --commit --expect-digest f59468cb06d93dcd39c277b803dc90a041eacad404cdc1fe30dbf94d7beb9173
```

**人：** 抓得对，先按猜想记下来，下一步去查 `gateway.yaml`。
**AI：** 提交 `C1` 与 `Q1`，既遵守了不确定语气红线，又给出了可执行验证出口。

## 示例 8：传闻支撑的事实与向人索取文档/验证（`08-hearsay-ask-doc.json`）

> 批注（规则 20 与规则 23）：人明确说“确定”但信息来源属于口头转述（`basis="told_by"`、`certainty="sure"`、`told_by=...`）时，允许配合 `scope` 写入 `assert_fact`，置信度记为 `supported` 并自动派生 `hearsay_only=true`，在 `check`/`tree` 持续报 `WARN [HEARSAY_ONLY]`，同时挂出 `Q1` 提醒人补充一手 Dockerfile 或命令实测输出。

**人：** 昨天运维负责人亲口告诉我的，预发布环境容器肯定跑的是 Python 3.12.7。
**AI（补全事实框架 + 提示仅传闻依赖 + 索取一手文档）：** 您明确确认了肯定态度（`certainty="sure"`）及转述出处（`basis="told_by"`），我将以 `scope={"env": "staging"}` 记录 `F1`（将标为 `hearsay_only`），同时建立问题 `Q1` 请您提供预发布 `Dockerfile` 或实测 `python --version`：

```text
滚动账本（分层复述）：
F1 [fact, supported, hearsay_only, blocked_by=Q1] 预发布容器运行 Python 3.12.7（env=staging，口头转述）
└─ Q1 [question, open] 补充预发布 Dockerfile 或实测 python --version 以消除 hearsay_only？
```

命令：`quine --lang zh apply --file docs/examples/08-hearsay-ask-doc.json --actor-type ai --actor-id quine-agent`

```text
预览通过：3 个操作（预计 4 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 3 | 新建节点 (2): F1(fact), Q1(question)
  人工闸门标记操作 (1): #1 assert_fact->F1
  各操作来源 (source):
    - #1 assert_fact (node.created + evidence.added -> F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, record it now and add a reminder to fetch the staging Dockerfile.", "readback": "Fact F1 (scope env=staging, basis=told_by ops lead, certainty=sure -> hearsay_only): staging runs Python 3.12.7; will surface HEARSAY_ONLY prompting for primary Dockerfile or version check.", "rounds": 1}, "kind": "human_utterance", "quote": "Our ops lead told me yesterday that staging containers definitely run Python 3.12.7."}
    - #2 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, record it now and add a reminder to fetch the staging Dockerfile."}
    - #3 link (edge.proposed -> F1->depends->Q1): {"kind": "derivation"}
  digest: d36695a5b0f970d5aa4843d5c6941086f82e6701d3bbb324e33afd86765937ce
  确认提交请运行: quine apply ... --commit --expect-digest d36695a5b0f970d5aa4843d5c6941086f82e6701d3bbb324e33afd86765937ce
```

**人：** 确认先这样落库，并加上去拿 Dockerfile 的提醒。
**AI：** 提交 `F1` 与 `Q1`；后续运行 `quine check` 将持续显示 `WARN [HEARSAY_ONLY]` 直至补充一手文档或实验证据。

## 示例 9：不知道记为问题节点并阻塞决策（`09-open-question-blocks.json`）

> 批注（规则 19 与规则 23）：当人对关键前置条件明确回答“不知道 / 没测过”时，记为 `kind=question`（`Q1`）并用 `confirmed depends` 链接受影响的决策 `D1`。`D1` 的 `validity` 仍为 `in`（不触发误报错 `NODE_OUT_UNRESOLVED`），但会在各视图显示 `blocked_by_open_question: ["Q1"]` 并在 `check` 报 `WARN [OPEN_QUESTION_BLOCKS]`，待测试出结果后通过 `answer_question` 或 `drop_question` 闭环。

**人：** 我也不知道咱们自建 Windows runner 有没有开开发者模式，之前没测过。把 Windows CI 符号链接测试的决策 D1 标成被这个问题阻塞吧。
**AI（建问题节点 + 链接阻塞关系 + 明确测试动作）：** 登记未决问题 `Q1` 后将 `D1` 经 `confirmed depends` 指向 `Q1`：决策 `D1` 保持有效（`validity="in"`），同时显式携带 `blocked_by_open_question=["Q1"]`，待直接在 runner 上试跑 `os.symlink` 后再回答关闭：

```text
滚动账本（分层复述）：
Q1 [question, open] 自建 Windows runner 是否启用开发者模式支持非特权符号链接？
D1 [decision, validity=in, blocked_by=Q1] 确定 Windows CI 符号链接测试要求 -> 下一步在 runner 实测 os.symlink
```

命令：`quine --lang zh apply --file docs/examples/09-open-question-blocks.json --actor-type ai --actor-id quine-agent`

```text
预览通过：4 个操作（预计 4 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 4 | 新建节点 (2): Q1(question), D1(decision)
  人工闸门标记操作 (1): #4 resolve_edge->D1->depends->Q1
  各操作来源 (source):
    - #1 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Yes, record Q1 as an open question.", "readback": "Open question Q1: whether self-hosted Windows CI runners enable Developer Mode for unprivileged symlinks (unknown/untested).", "rounds": 1}, "kind": "human_utterance", "quote": "I don't know whether our self-hosted Windows runners enable Developer Mode; we haven't tested it."}
    - #2 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "Confirmed, commit D1 blocked by Q1 and next we run python os.symlink on the Windows runner.", "readback": "Decision D1 tracks the Windows CI symlink policy and depends on open question Q1 (stays valid/in while surfacing OPEN_QUESTION_BLOCKS).", "rounds": 1}, "kind": "human_utterance", "quote": "Link our Windows CI symlink test decision D1 as blocked by that question until we test it."}
    - #3 link (edge.proposed -> D1->depends->Q1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> D1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "Confirmed, commit D1 blocked by Q1 and next we run python os.symlink on the Windows runner."}
  digest: b6e66a9c88b170a14ad9cb47e2139af33e1b75fcb26db78ed4174eb5082dba6c
  确认提交请运行: quine apply ... --commit --expect-digest b6e66a9c88b170a14ad9cb47e2139af33e1b75fcb26db78ed4174eb5082dba6c
```

**人：** 确认，先把被 Q1 阻塞的 D1 提交落库，下一步在 Windows runner 上跑一下 `python os.symlink`。
**AI：** 提交 `Q1` 与 `D1`；测试落地成事实 `F#` 后即可用 `answer_question` 将 `Q1` 转为 `answered` 并触发 `D1` 复核。
