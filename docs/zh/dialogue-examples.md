<!-- source-sha256: 84d4f380c4aaa156b5c1d21d72af64ce1999518af4ef07f4b6a17181b0a6d2a7 -->
# Quine 带批注对话协作示范

以下五段对话示范 Quine 的标准工作流（`quine apply` 预览 -> 人明确确认 -> `--commit --expect-digest`）、每层不超过 10 行的滚动账本复述，以及诚实不编造边界。每段均对应 `docs/examples/*.json` 中的真实可执行操作文件，并附带程序按 `--lang zh` 实测生成的预览输出（非手写）。

## 示例 1：新项目从根目标起问（`01-new-project.json`）

> 批注：先锁定根目标再收拢技术选项；用不超过 10 行的滚动账本复述，默认先预览再提交。

**人：** 我想做一个本地优先的 Python CLI 任务清单工具，零第三方依赖，用本地 JSON 文件存任务。CLI 参数解析怎么定？
**AI（提出方案并预览）：** 标准库 `argparse` 即可支持子命令且不引入外部依赖。当前滚动账本与预览如下：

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
    - #1 add_node (node.created -> G1): {"kind": "human_utterance", "quote": "I want a local-first Python CLI task tracker with zero third-party dependencies, storing tasks in a local JSON file."}
    - #2 add_node (node.created -> D1): {"kind": "human_utterance", "quote": "How should we parse CLI arguments without third-party libraries?"}
    - #3 define_option (option.defined -> D1) [gated]: {"kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
    - #4 define_option (option.defined -> D1) [gated]: {"kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
    - #5 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #6 resolve_edge (edge.resolved -> D1->supports->G1) [gated]: {"kind": "human_utterance", "quote": "Confirmed, use stdlib argparse."}
  digest: 85e96f331c101d553034e688651e63f72625ad1e9750cae203d04f3aeef87bfe
  确认提交请运行: quine apply ... --commit --expect-digest 85e96f331c101d553034e688651e63f72625ad1e9750cae203d04f3aeef87bfe
```

**人：** 确认，使用标准库 argparse。
**AI：** 传入上述预览 digest 与 `--commit --expect-digest` 执行原子提交。

## 示例 2：存量项目的只读盘点（`02-existing-inventory.json`）

> 批注：进入已有项目先只读盘点；尚未经运行时验证或作者确认的推论必须记为 `conjecture` 与 `proposed` 边，绝不伪装成 `fact`。

**人：** 修改代码之前，先盘点一下这个仓库里现有的东西。
**AI（只读盘点与预览）：** 我只读检查了 `pyproject.toml`（未改动任何源码）。现将盘点基线（根目标 `G1` 与待验证推论 `C1`）提交预览：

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
    - #1 add_node (node.created -> G1): {"kind": "human_utterance", "quote": "Inventory what we already have in this repo before editing anything."}
    - #2 add_node (node.created -> C1): {"kind": "derivation", "ref": "pyproject.toml"}
    - #3 link (edge.proposed -> C1->supports->G1): {"kind": "derivation"}
  digest: f2f964bb7db0ed7284d8468bf5966c965f0df4a1febffe7968acf9cd69c0e685
  确认提交请运行: quine apply ... --commit --expect-digest f2f964bb7db0ed7284d8468bf5966c965f0df4a1febffe7968acf9cd69c0e685
```

**人：** 好，先把盘点基线落盘，下一步再核查 `max_workers`。
**AI：** 带 `--expect-digest` 确认提交。

## 示例 3：抓矛盾（`03-catch-contradiction.json`）

> 批注：当新需求与已有 `fact` 冲突时，显式建立 `contradicts` 边暴露矛盾（可用 `quine check` / `quine impact` 查看影响），请人拍板取舍。

**人：** 确认约束：工具必须完全离线运行，禁止任何外发网络调用。不过早期草稿里还提过每小时一次 HTTPS 心跳。
**AI（捕获矛盾并预览）：** 每小时 HTTPS 心跳与已确认的完全离线事实 `F1` 直接冲突。我先建议并确认 `contradicts` 边以防止隐患被掩盖：

```text
滚动账本（分层复述）：
F1 [fact] 工具完全离线运行，禁止外发网络请求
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
    - #1 add_node (node.created -> F1): {"kind": "human_utterance", "quote": "Constraint confirmed: the tool must run completely offline with zero outbound network calls."}
    - #2 add_node (node.created -> C1): {"kind": "human_utterance", "quote": "Earlier draft also mentioned an hourly HTTPS heartbeat."}
    - #3 link (edge.proposed -> C1->contradicts->F1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->contradicts->F1) [gated]: {"kind": "human_utterance", "quote": "Yes, record that contradiction between offline-only and the telemetry heartbeat."}
  digest: e4443d655cb883216a3d5781cda25fd8a2fad244836111737144a0fcf761f7f0
  确认提交请运行: quine apply ... --commit --expect-digest e4443d655cb883216a3d5781cda25fd8a2fad244836111737144a0fcf761f7f0
```

**人：** 是的，先把完全离线约束与遥测心跳之间的矛盾记下来。
**AI：** 带 `--expect-digest` 提交后，再向人确认是否废弃 `C1` 以消除活跃冲突。

## 示例 4：“需要调查”与预算耗尽的如实汇报（`04-investigate-budget-exhausted.json`）

> 批注：检索预算用尽时如实停在 `conjecture`，不得编造证据或强行晋升；用 `record_search`（必填非空 `method` 与 `query`，属自述记录）和待解 `defeater` 留痕。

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
    - #1 add_node (node.created -> C1): {"kind": "human_utterance", "quote": "Check whether Windows CI needs special privileges for the symlink test, and stop after 2 searches."}
    - #2 record_search (search.recorded -> C1): {"kind": "derivation"}
    - #3 raise_defeater (defeater.raised -> C1): {"kind": "derivation"}
  digest: f4a1227e44f678b68451d085960493cadaa61cbebe51f01596f50e3efbcf9143
  确认提交请运行: quine apply ... --commit --expect-digest f4a1227e44f678b68451d085960493cadaa61cbebe51f01596f50e3efbcf9143
```

**人：** 明白，按“仍需调查”的现状记下来吧。
**AI：** 带 `--expect-digest` 提交未决状态，不虚构结论。

## 示例 5：一次委托决策（`05-delegated-decision.json`）

> 批注：若人明确授权 AI 代做选择（而非模糊说“随便”去掩盖事实），**仅可在决策相关操作**上使用 `source.kind="delegated"`（必填 `quote` + `rationale`）；视图会标出 `delegated`，但不会误触 `needs_review`。

**人：** 帮忙整理 CLI 写入安全设计。预览摘要怎么保证“我看到的和写入的一致”，这部分细节由你决定。
**AI（委托决策与预览）：** 已将您的明确授权记录为 `source.kind="delegated"`（仅用于决策 `D1` 与其选项及对根目标的支持边，不触碰任何事实/证据）：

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
    - #1 add_node (node.created -> G1): {"kind": "human_utterance", "quote": "Help organize the CLI write safety design."}
    - #2 add_node (node.created -> D1) [delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "SHA-256 over canonicalized JSON (resolved ops + actor) using stdlib hashlib is deterministic and zero-dependency."}
    - #3 define_option (option.defined -> D1) [gated, delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "Matches Quine's existing SHA-256 digest conventions and avoids external crypto libraries."}
    - #4 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #5 resolve_edge (edge.resolved -> D1->supports->G1) [gated, delegated]: {"kind": "delegated", "quote": "You decide how the preview digest guarantees what I review is what gets committed.", "rationale": "D1 directly implements the write safety requirement of G1."}
  digest: f9b1cdebea9f09554cc7fe3c967b44e2a5922e43328395849ce7ec921af0efe3
  确认提交请运行: quine apply ... --commit --expect-digest f9b1cdebea9f09554cc7fe3c967b44e2a5922e43328395849ce7ec921af0efe3
```

**人：** 确认，提交这个委托决策。
**AI：** 使用精确 `digest` 提交；后续如人工抽查，可通过 `quine apply` 执行 `reaffirm`（带 `human_utterance`）清除 `delegated` 标记。
