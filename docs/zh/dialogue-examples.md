<!-- source-sha256: 5e3925a612de0396ee35438722b1ab7f2128e7f4e2d8244fe961dcb5849edde5 -->
# Quine 带批注对话协作示范

以下九段对话示范 Quine 的完整协作工作流（`quine apply` 先复述确认 -> 预览 -> 人明确确认 -> `--commit --expect-digest`）、每层不超过 10 行的滚动账本复述，以及“事实落地”（`source.confirmation`、`assert_fact`、不确定改记猜想、`hearsay_only`、转述句说话人本人确定度确认与 `kind=question` 未决问题）边界。每段均对应 `docs/examples/<编号>-<名称>.zh.json` 中的中文可执行操作文件，并附带程序按 `--lang zh` 实测生成的预览输出（非手写），且每句 `source.quote` 与 `confirmation.quote` 均与下方对话中人所说的话完全一致。

> 示例中人类原话不含节点编号的约定：在本组带批注示例中，人类原话（`source.quote` 与 `confirmation.quote`）均不得包含系统分配的节点编号（如 `G1`、`F1`、`D1`、`C1`、`Q1`），人只能用自然语言指代（如“安全策略那条”“那个配额问题”），节点编号仅出现在 AI 的复述（`readback`）与滚动账本中。原因：真实对话里人不会自发使用系统编号，示例里出现编号的“原话”往往意味着 AI 在替人写话。本规则**仅适用于示例**；在真实项目数据中，人在回复 AI 已标注编号的条目时直接引用编号完全正常，工具不得对其报错或告警。
>
> `same_as_quote` 适用条件说明：`same_as_quote=true` **仅用于**“人对 AI 列出的选项的直接回复”（例如示例 1 中人对选项 A/B 列表的直接回答）；其余人工闸门操作（`resolve_edge`、`assert_fact`、`question.answered` 等）均须使用独立的 `readback` 与匹配该操作内容的 `confirmation.quote`，禁止跨无关操作复用确认引文。

## 示例 1：新项目从根目标起问（`01-new-project.zh.json`）

> 批注：先锁定根目标再收拢技术选项；用不超过 10 行的滚动账本复述。`#3`、`#4`（`define_option`）演示 `same_as_quote=true` 的唯一正当用法——人对 AI 列出的选项 A/B 列表直接回复；而 `#6`（`resolve_edge` `D1->supports->G1`）则有自己独立的 `readback` 与 `confirmation.quote`，不得复用选型确认。

**人：** 我想做一个本地优先的 Python CLI 任务清单工具，零第三方依赖，用本地 JSON 文件存任务。不用第三方库的话，CLI 参数解析应该怎么做？
**AI（先复述目标并列出选项）：** 先请您复述确认根目标 `G1` 与待定决策 `D1`。针对 `D1`，我列出两个选项：**选项 A（推荐）：** 使用 Python 标准库 `argparse` 及子解析器；**选项 B：** 编写自定义循环手动解析 `sys.argv`。另请单独确认是否将 `D1` 关联为支撑 `G1`。
**人：**
- 关于 `G1`：是的，这个根目标准确。
- 关于 `D1`：确认，记下这条 CLI 参数解析决策。
- 对 `D1` 所列选项回复：选 A（用标准库 argparse），同时否决 B（手写 sys.argv）。
- 关于 `D1 -> supports -> G1`：同时确认把 CLI 解析决策关联为支撑这个根目标。确认，CLI 解析决策直接支撑根目标。

**AI（滚动账本与预览）：**

```text
滚动账本（分层复述）：
G1 [goal] 本地优先、零第三方依赖的 Python CLI 任务工具
└─ D1 [decision] CLI 参数解析策略 -> chosen: argparse；rejected: manual_argv
   边 (confirmed)：D1 -[supports]-> G1
```

命令：`quine --lang zh apply --file docs/examples/01-new-project.zh.json --actor-type ai --actor-id quine-agent`

```text
预览通过：6 个操作（预计 6 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 6 | 新建节点 (2): G1(goal), D1(decision)
  人工闸门标记操作 (3): #3 define_option->D1, #4 define_option->D1, #6 resolve_edge->D1->supports->G1
  各操作来源 (source):
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "是的，这个根目标准确。", "readback": "根目标 G1：构建仅使用 Python 标准库与本地 JSON 文件存储的本地优先 CLI 任务清单工具。", "rounds": 1}, "kind": "human_utterance", "quote": "我想做一个本地优先的 Python CLI 任务清单工具，零第三方依赖，用本地 JSON 文件存任务。"}
    - #2 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，记下这条 CLI 参数解析决策。", "readback": "待定决策 D1：选定 CLI 参数解析策略（单选，若子命令超 15 个或需 shell 补全插件则重审）。", "rounds": 1}, "kind": "human_utterance", "quote": "不用第三方库的话，CLI 参数解析应该怎么做？"}
    - #3 define_option (option.defined -> D1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "readback": "选项 A（选中）：使用 Python 标准库 argparse 及子解析器；选项 B（否决）：手写解析 sys.argv。", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "选 A（用标准库 argparse），同时否决 B（手写 sys.argv）。"}
    - #4 define_option (option.defined -> D1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "readback": "否决选项 B（手写 sys.argv 解析），因标准库 argparse 已能完善处理帮助、枚举与退出码。", "rounds": 1, "same_as_quote": true}, "kind": "human_utterance", "quote": "选 A（用标准库 argparse），同时否决 B（手写 sys.argv）。"}
    - #5 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #6 resolve_edge (edge.resolved -> D1->supports->G1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，CLI 解析决策直接支撑根目标。", "readback": "确认关联边 D1 -[supports]-> G1：CLI 参数解析决策 D1（标准库 argparse）直接支撑根目标 G1。", "rounds": 1}, "kind": "human_utterance", "quote": "同时确认把 CLI 解析决策关联为支撑这个根目标。"}
  digest: d2e36b2af0ecd0756ac0a2c2d56a97264e4d091b2efce6e363aa74d1dcf7c4e1
  确认提交请运行: quine apply ... --commit --expect-digest d2e36b2af0ecd0756ac0a2c2d56a97264e4d091b2efce6e363aa74d1dcf7c4e1
```

**人：** 确认按此预览摘要提交。
**AI：** 传入上述预览 digest 与 `--commit --expect-digest` 执行原子提交。

## 示例 2：存量项目的只读盘点（`02-existing-inventory.zh.json`）

> 批注：进入已有项目先只读盘点；尚未经运行时验证或作者确认的推论必须记为 `conjecture` 与 `proposed` 边，绝不伪装成 `fact`；已确认目标附上 `source.confirmation`。

**人：** 修改代码之前，先盘点一下这个仓库里现有的东西。
**AI（只读盘点与复述）：** 我只读检查了 `pyproject.toml`（未改动任何源码）。复述根目标 `G1`：在提出任何修改前，先对现有代码库执行只读盘点；并暂将未经验证的推断记为猜想 `C1` 与 `proposed` 边。
**人：** 好，先把根目标记下来，下一步再去核查 max_workers。
**AI（滚动账本与预览）：**

```text
滚动账本（分层复述）：
G1 [goal] 重构前先盘点现有遗留服务代码库
└─ C1 [conjecture] 从配置推测 max_workers <= 8（尚待核实）
   边 (proposed)：C1 -[supports]-> G1
```

命令：`quine --lang zh apply --file docs/examples/02-existing-inventory.zh.json --actor-type ai --actor-id quine-agent`

```text
预览通过：3 个操作（预计 3 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 3 | 新建节点 (2): G1(goal), C1(conjecture)
  人工闸门标记操作 (0): 无
  各操作来源 (source):
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "好，先把根目标记下来，下一步再去核查 max_workers。", "readback": "根目标 G1：在提出任何修改前，先对现有代码库执行只读盘点。", "rounds": 1}, "kind": "human_utterance", "quote": "修改代码之前，先盘点一下这个仓库里现有的东西。"}
    - #2 add_node (node.created -> C1): {"kind": "derivation", "ref": "pyproject.toml"}
    - #3 link (edge.proposed -> C1->supports->G1): {"kind": "derivation"}
  digest: ca0ced827c291d52e6632dfa75c4ccfb2f9b45d0fdc4c8fc589c0c1d82e578d0
  确认提交请运行: quine apply ... --commit --expect-digest ca0ced827c291d52e6632dfa75c4ccfb2f9b45d0fdc4c8fc589c0c1d82e578d0
```

**AI：** 带 `--expect-digest` 确认提交。

## 示例 3：抓矛盾（`03-catch-contradiction.zh.json`）

> 批注：当新条目与已确认全域（`scope_universal=true`）`fact` 冲突时，显式建立 `contradicts` 边并用专属 `readback` + `confirmation.quote` 确认（因确认冲突边不是回复选项列表，不使用 `same_as_quote`），使 `quine check` / `quine impact` 持续暴露矛盾直到处置完成。

**人：** 确认约束：工具必须完全离线运行，禁止任何外发网络调用。不过早期草稿里还提过每小时一次 HTTPS 心跳。
**AI（复述节点并提示矛盾边）：** 请分别确认全域离线事实 `F1`、待核实心跳猜想 `C1`，以及显式矛盾边 `C1 -[contradicts]-> F1`（让 `quine check` 持续暴露冲突直到废弃或改写 `C1`）：
**人：**
- 关于 `F1`：是的，这条全域离线约束准确。
- 关于 `C1`：好的，先把早期草稿的心跳项记作待核实猜想。
- 关于 `C1 -> contradicts -> F1`：把完全离线约束与那个心跳猜想之间的矛盾记下来。确认，保留这条心跳项与离线约束的冲突边以便持续追踪。

**AI（滚动账本与预览）：**

```text
滚动账本（分层复述）：
F1 [fact, scope_universal] 工具完全离线运行，禁止外发网络请求
C1 [conjecture] 同步进程需每小时发送 HTTPS 遥测心跳
!! 边 (confirmed)：C1 -[contradicts]-> F1 -> quine check 将报错提醒冲突
```

命令：`quine --lang zh apply --file docs/examples/03-catch-contradiction.zh.json --actor-type ai --actor-id quine-agent`

```text
预览通过：4 个操作（预计 4 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 4 | 新建节点 (2): F1(fact), C1(conjecture)
  人工闸门标记操作 (1): #4 resolve_edge->C1->contradicts->F1
  各操作来源 (source):
    - #1 add_node (node.created -> F1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "是的，这条全域离线约束准确。", "readback": "全域事实 F1：本工具必须严格离线运行，禁止一切外发网络请求。", "rounds": 1}, "kind": "human_utterance", "quote": "确认约束：工具必须完全离线运行，禁止任何外发网络调用。"}
    - #2 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "好的，先把早期草稿的心跳项记作待核实猜想。", "readback": "待核实猜想 C1：早期草稿曾提议每小时向遥测服务器发送一次 HTTPS 心跳。", "rounds": 1}, "kind": "human_utterance", "quote": "不过早期草稿里还提过每小时一次 HTTPS 心跳。"}
    - #3 link (edge.proposed -> C1->contradicts->F1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->contradicts->F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，保留这条心跳项与离线约束的冲突边以便持续追踪。", "readback": "确认矛盾边 C1 -[contradicts]-> F1，使 quine check 持续暴露该冲突直到 C1 被废弃或改写。", "rounds": 1}, "kind": "human_utterance", "quote": "把完全离线约束与那个心跳猜想之间的矛盾记下来。"}
  digest: f190b66763fcf58541bd31fd32076db677a299269b6cc0083ecf686605d6ae04
  确认提交请运行: quine apply ... --commit --expect-digest f190b66763fcf58541bd31fd32076db677a299269b6cc0083ecf686605d6ae04
```

**AI：** 带 `--expect-digest` 提交后，再向人确认是否废弃 `C1` 以消除活跃冲突。

## 示例 4：“需要调查”与预算耗尽的如实汇报（`04-investigate-budget-exhausted.zh.json`）

> 批注：检索预算用尽时如实停在 `conjecture`，不得编造证据或强行晋升；用 `record_search`（必填非空 `method` 与 `query`，属自述记录）、待解 `defeater` 留痕，并附带可执行下一步（规则 23）。

**人：** 查一下 Windows CI 跑符号链接测试是否需要特殊权限，最多搜 2 次就停。
**AI（如实汇报预算耗尽并复述）：** 两次检索预算已耗尽，离线环境缺少托管 runner 实测记录，无法确认所有 Windows 策略组合。复述待查猜想 `C1`：Windows 用户态创建符号链接需特殊权限或开发者模式（检索上限 2 次），并记录检索与待解 `DF1`：
**人：** 明白，按“仍需调查”的猜想记下来。
**AI（滚动账本与预览）：**

```text
滚动账本（分层复述）：
C1 [conjecture] Windows 用户态符号链接通常需特权或开发者模式
├─ search："WinError 1314 symlink unprivileged Windows"（none_found，自述）
└─ DF1 [open] 开发者模式与 GitHub runner 尚未实测 -> 下一步需真机调查
```

命令：`quine --lang zh apply --file docs/examples/04-investigate-budget-exhausted.zh.json --actor-type ai --actor-id quine-agent`

```text
预览通过：3 个操作（预计 3 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 3 | 新建节点 (1): C1(conjecture)
  人工闸门标记操作 (0): 无
  各操作来源 (source):
    - #1 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "明白，按“仍需调查”的猜想记下来。", "readback": "待查猜想 C1：Windows 用户态创建符号链接需特殊权限或开发者模式（检索上限 2 次）。", "rounds": 1}, "kind": "human_utterance", "quote": "查一下 Windows CI 跑符号链接测试是否需要特殊权限，最多搜 2 次就停。"}
    - #2 record_search (search.recorded -> C1): {"kind": "derivation"}
    - #3 raise_defeater (defeater.raised -> C1): {"kind": "derivation"}
  digest: 5b716cbc0a753fa11c777c199f8c3ac1dcef93625350cdb72825e72febd47c4c
  确认提交请运行: quine apply ... --commit --expect-digest 5b716cbc0a753fa11c777c199f8c3ac1dcef93625350cdb72825e72febd47c4c
```

**AI：** 带 `--expect-digest` 提交未决状态，不虚构结论。

## 示例 5：一次委托决策（`05-delegated-decision.zh.json`）

> 批注：若人明确授权 AI 代做选择（而非模糊说“随便”去掩盖事实），**仅可在决策相关操作**上使用 `source.kind="delegated"`（必填 `quote` + `rationale`）；视图会标出 `delegated`，但不会误触 `needs_review`。

**人：** 帮忙整理 CLI 写入安全设计。预览摘要怎么保证“我看到的和写入的一致”，这部分细节由你决定。
**AI（先复述根目标并说明委托范围）：** 请先确认根目标 `G1`（梳理并设计信念库 CLI 写入安全工作流）；对于您明确授权的技术选型 `D1`，我将以 `source.kind="delegated"` 选用规范化 JSON 的 SHA-256（仅限决策，不触碰任何事实/证据）：
**人：** 好，这个目标是对的。请生成委托决策预览。
**AI（滚动账本与预览）：**

```text
滚动账本（分层复述）：
G1 [goal] 整理信念库 CLI 写入安全工作流
└─ D1 [decision, delegated] 预览-确认摘要算法选择
   └─ chosen：sha256_canonical_json（日后人用 reaffirm 复核可清除 delegated 标记）
```

命令：`quine --lang zh apply --file docs/examples/05-delegated-decision.zh.json --actor-type ai --actor-id quine-agent`

```text
预览通过：5 个操作（预计 5 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 5 | 新建节点 (2): G1(goal), D1(decision)
  人工闸门标记操作 (2): #3 define_option->D1, #5 resolve_edge->D1->supports->G1
  各操作来源 (source):
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "好，这个目标是对的。", "readback": "根目标 G1：梳理并设计信念库 CLI 写入安全工作流。", "rounds": 1}, "kind": "human_utterance", "quote": "帮忙整理 CLI 写入安全设计。"}
    - #2 add_node (node.created -> D1) [delegated]: {"kind": "delegated", "quote": "预览摘要怎么保证“我看到的和写入的一致”，这部分细节由你决定。", "rationale": "利用标准库 hashlib 对规范化 JSON（解析后操作序列 + actor）计算 SHA-256 具有确定性且零外部依赖。"}
    - #3 define_option (option.defined -> D1) [gated, delegated]: {"kind": "delegated", "quote": "预览摘要怎么保证“我看到的和写入的一致”，这部分细节由你决定。", "rationale": "与 Quine 现有的 SHA-256 摘要约定一致，避免引入外部加密库。"}
    - #4 link (edge.proposed -> D1->supports->G1): {"kind": "derivation"}
    - #5 resolve_edge (edge.resolved -> D1->supports->G1) [gated, delegated]: {"kind": "delegated", "quote": "预览摘要怎么保证“我看到的和写入的一致”，这部分细节由你决定。", "rationale": "D1 直接落地 G1 的写入安全要求。"}
  digest: 95fdec8bf3b6bb0e084c290ccae7a003c861aa8307a8283d7ccc108b1ae476c3
  确认提交请运行: quine apply ... --commit --expect-digest 95fdec8bf3b6bb0e084c290ccae7a003c861aa8307a8283d7ccc108b1ae476c3
```

**人：** 确认，提交这个委托决策。
**AI：** 使用精确 `digest` 提交；后续如人工抽查，可通过 `quine apply` 执行 `reaffirm`（带 `human_utterance`）清除 `delegated` 标记。

## 示例 6：决策前显式列前置条件（`06-decision-prerequisites.zh.json`）

> 批注（规则 22）：在新建 `decision` 形成最终选项与确认前，AI 主动列出其前置依赖（经 `assert_fact` 落地的带 `scope`/`basis`/`certainty` 事实、未经证实的 `conjecture`，以及阻塞该决策的 `question`）；`F1` 同时展示复述纠偏后 `first_reaction: "edited"`、`rounds: 2`。三条前置依赖边（`#7`、`#9`、`#11`）均有各自的专属复述与确认，绝不复用同一句确认引文或误用 `same_as_quote`。

**人：** 我们想通过共享缓存加快 Linux 和 Windows 开发构建。安全策略禁止把构建产物传出公司内网，这点我亲眼核对过。每仓库存储配额还没测准。选存储方案前，先把这几项前置条件挂到决策上，暂不敲定选项。
**AI（复述抓出作用域细节并逐条确认前置依赖）：** 我初版复述 `F1` 时漏写了内网作用域（经您纠正补全 `scope={"network": "corporate-lan"}`，`rounds=2`、`first_reaction="edited"`）。请分别确认 `G1`、`F1`、`Q1`、`D1` 以及三条前置依赖边 `D1->depends->F1`、`D1->depends->C1`、`D1->depends->Q1`：
**人：**
- `G1`：确认，记下这个共享缓存加速目标。
- `F1`（复述纠偏）：修改补充：作用域限定为 CI 构建缓存，确认。
- `Q1`：对，先把那个配额问题单独记成待查问题。
- `D1`：确认，先记下暂不敲定选项的缓存后端决策。
- `D1 -> F1`：把安全策略那条确认为缓存后端选型的前置依赖。确认，缓存选型依赖那条安全策略。
- `D1 -> C1`：把吞吐量那条猜想确认为缓存后端选型的前置依赖。确认，缓存选型依赖那条吞吐量猜想。
- `D1 -> Q1`：把那个配额问题确认为缓存后端选型的阻塞依赖。确认，缓存选型依赖那个配额问题。

**AI（滚动账本与预览）：**

```text
滚动账本（分层复述）：
G1 [goal] 设计跨平台开发构建缓存分发方案
F1 [fact, supported] CI 构建缓存严禁传出企业内网（scope network=corporate-lan）
C1 [conjecture] 内网兼容 S3 存储峰值支持 2 GB/s 并发读
Q1 [question, open] 内网集群能给单仓库分配多少缓存配额？
D1 [decision, unchosen, blocked_by=Q1] 选择内网缓存后端 -> 显式依赖 F1, C1, Q1
```

命令：`quine --lang zh apply --file docs/examples/06-decision-prerequisites.zh.json --actor-type ai --actor-id quine-agent`

```text
预览通过：11 个操作（预计 12 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 11 | 新建节点 (5): G1(goal), F1(fact), C1(conjecture), Q1(question), D1(decision)
  人工闸门标记操作 (4): #2 assert_fact->F1, #7 resolve_edge->D1->depends->F1, #9 resolve_edge->D1->depends->C1, #11 resolve_edge->D1->depends->Q1
  各操作来源 (source):
    - #1 add_node (node.created -> G1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，记下这个共享缓存加速目标。", "readback": "根目标 G1：通过跨平台共享缓存加速开发构建。", "rounds": 1}, "kind": "human_utterance", "quote": "我们想通过共享缓存加快 Linux 和 Windows 开发构建。"}
    - #2 assert_fact (node.created + evidence.added -> F1) [gated]: {"confirmation": {"first_reaction": "edited", "quote": "修改补充：作用域限定为 CI 构建缓存，确认。", "readback": "事实 F1（作用域 network=corporate-lan，亲眼核实且确定）：CI 构建缓存必须留在企业内网内，禁止外传外部 SaaS。", "rounds": 2}, "kind": "human_utterance", "quote": "安全策略禁止把构建产物传出公司内网，这点我亲眼核对过。"}
    - #3 add_node (node.created -> C1): {"kind": "derivation", "ref": "docs/zh/data-model.md"}
    - #4 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "对，先把那个配额问题单独记成待查问题。", "readback": "未决问题 Q1：在敲定缓存淘汰与后端选型前，需查明内网集群单仓库配额。", "rounds": 1}, "kind": "human_utterance", "quote": "每仓库存储配额还没测准。"}
    - #5 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，先记下暂不敲定选项的缓存后端决策。", "readback": "创建决策 D1（暂不选定选项），接下来为其逐条挂接前置条件 F1、C1 与 Q1。", "rounds": 1}, "kind": "human_utterance", "quote": "选存储方案前，先把这几项前置条件挂到决策上，暂不敲定选项。"}
    - #6 link (edge.proposed -> D1->depends->F1): {"kind": "derivation"}
    - #7 resolve_edge (edge.resolved -> D1->depends->F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，缓存选型依赖那条安全策略。", "readback": "确认依赖边 D1 -[depends]-> F1：内网缓存选型 D1 必须遵守仅限企业内网的安全事实 F1。", "rounds": 1}, "kind": "human_utterance", "quote": "把安全策略那条确认为缓存后端选型的前置依赖。"}
    - #8 link (edge.proposed -> D1->depends->C1): {"kind": "derivation"}
    - #9 resolve_edge (edge.resolved -> D1->depends->C1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，缓存选型依赖那条吞吐量猜想。", "readback": "确认依赖边 D1 -[depends]-> C1：后端选型 D1 依赖尚未压测验证的 2 GB/s 吞吐猜想 C1。", "rounds": 1}, "kind": "human_utterance", "quote": "把吞吐量那条猜想确认为缓存后端选型的前置依赖。"}
    - #10 link (edge.proposed -> D1->depends->Q1): {"kind": "derivation"}
    - #11 resolve_edge (edge.resolved -> D1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，缓存选型依赖那个配额问题。", "readback": "确认依赖边 D1 -[depends]-> Q1：在查明单仓库配额问题 Q1 前，D1 暂不敲定最终选项。", "rounds": 1}, "kind": "human_utterance", "quote": "把那个配额问题确认为缓存后端选型的阻塞依赖。"}
  digest: a36190b8a52cb93c9166dbaf4b2386136ec480f07fa98e96e02f32e3f26533f0
  确认提交请运行: quine apply ... --commit --expect-digest a36190b8a52cb93c9166dbaf4b2386136ec480f07fa98e96e02f32e3f26533f0
```

**AI：** 带 `--expect-digest` 提交；在配额问题 `Q1` 与基准 `C1` 核实之前，`D1` 不会草率拍板。

## 示例 7：不确定语气改记为猜想（`07-hedged-to-conjecture.zh.json`）

> 批注（规则 18 与规则 23）：原话含“我记得 / 应该是”等不确定语气，直接记作 `fact` 会被核心规则 `HEDGED_FACT` 拒绝；AI 复述说明原因后将其记为带 `falsifier` 的 `conjecture`，同时挂出核查 `gateway.yaml` 的 `Q1` 并对 `C1`、`Q1`、`C1 -> depends -> Q1` 分别做专属确认（不复用确认，不使用 `same_as_quote`）。

**人：** 我记得生产环境 API 网关超时时间应该是 30 秒。
**AI（不确定语气拦截并逐条复述）：** 原话带有“我记得 / 应该是”等不确定表述，不能按 `fact` 记账。请分别确认将其落为可证伪猜想 `C1`、新增核查 `gateway.yaml` 的问题 `Q1`，以及依赖边 `C1 -[depends]-> Q1`：
**人：**
- `C1`：抓得对，先把 30 秒超时这条按待核实猜想记下来。
- `Q1`：再挂一个待查问题，下一步去查 gateway.yaml 的 request_timeout。确认，记下检查 gateway.yaml 配置的那个问题。
- `C1 -> Q1`：把网关超时这条猜想依赖于检查配置文件的问题这条关联确认下来。确认，超时猜想依赖于这个配置文件检查问题。

**AI（滚动账本与预览）：**

```text
滚动账本（分层复述）：
C1 [conjecture, blocked_by=Q1] 生产环境上游 API 网关超时为 30 秒
└─ Q1 [question, open] 生产 gateway.yaml 中的 request_timeout 确切值是多少？
```

命令：`quine --lang zh apply --file docs/examples/07-hedged-to-conjecture.zh.json --actor-type ai --actor-id quine-agent`

```text
预览通过：4 个操作（预计 4 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 4 | 新建节点 (2): C1(conjecture), Q1(question)
  人工闸门标记操作 (1): #4 resolve_edge->C1->depends->Q1
  各操作来源 (source):
    - #1 add_node (node.created -> C1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "抓得对，先把 30 秒超时这条按待核实猜想记下来。", "readback": "由于原话含“我记得 / 应该是”等不确定表述，我将该条记为未验证猜想 C1（证伪条件：配置文件或探测 != 30 秒）。", "rounds": 1}, "kind": "human_utterance", "quote": "我记得生产环境 API 网关超时时间应该是 30 秒。"}
    - #2 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，记下检查 gateway.yaml 配置的那个问题。", "readback": "未决问题 Q1：检查生产环境 gateway.yaml 中的确切 request_timeout 配置值。", "rounds": 1}, "kind": "human_utterance", "quote": "再挂一个待查问题，下一步去查 gateway.yaml 的 request_timeout。"}
    - #3 link (edge.proposed -> C1->depends->Q1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> C1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，超时猜想依赖于这个配置文件检查问题。", "readback": "确认依赖边 C1 -[depends]-> Q1：猜想 C1 依赖未决问题 Q1 对 gateway.yaml 的核实。", "rounds": 1}, "kind": "human_utterance", "quote": "把网关超时这条猜想依赖于检查配置文件的问题这条关联确认下来。"}
  digest: 61205e10b03444a34fea98fb20f7cbdf899a7e012fb4988d9ce1989f9d79ca4f
  确认提交请运行: quine apply ... --commit --expect-digest 61205e10b03444a34fea98fb20f7cbdf899a7e012fb4988d9ce1989f9d79ca4f
```

**AI：** 提交 `C1`、`Q1` 与 `C1 -> depends -> Q1`，既遵守了不确定语气红线，又给出了可执行验证出口。

## 示例 8：传闻支撑的事实（须说话人本人确认确定度）与索取一手文档（`08-hearsay-ask-doc.zh.json`）

> 批注（规则 20、规则 23 与转述确定语气规则）：当 `basis="told_by"` 时，`source.quote` 中的确定词（如“肯定”）可能属于被转述者而非说话人本人，**不会**计入“明确确定”（核心会拦截为 `TOLD_BY_NEEDS_OWN_CERTAINTY`）；人必须在复述后的 `source.confirmation.quote` 中亲自明确表达确定态度（如“我确定”），同时 `Q1` 拥有各自独立的确认记录。

**人：** 昨天运维负责人亲口告诉我的，预发布环境容器肯定跑的是 Python 3.12.7。
**AI（补全事实框架 + 追问说话人本人确定度 + 索取一手文档）：** 由于“肯定”出现在转述句里，不能直接推定为您本人的确定态度；请您在确认 `F1`（`scope={"env": "staging"}`、`basis="told_by"`、将标记为 `hearsay_only`）时明确表明您本人是否确定，并单独确认建立问题 `Q1` 以索取预发布 `Dockerfile` 或实测 `python --version`：
**人：**
- `F1`：是的，我确定他当时就是这么明确告诉我的——先按 hearsay_only 记下预发布 Python 版本这条。
- `Q1`：加上去拿预发布 Dockerfile 或实测 python --version 的提醒问题。确认，加上索取预发布 Dockerfile 的提醒问题。

**AI（滚动账本与预览）：**

```text
滚动账本（分层复述）：
F1 [fact, supported, hearsay_only, blocked_by=Q1] 预发布容器运行 Python 3.12.7（env=staging，口头转述）
└─ Q1 [question, open] 补充预发布 Dockerfile 或实测 python --version 以消除 hearsay_only？
```

命令：`quine --lang zh apply --file docs/examples/08-hearsay-ask-doc.zh.json --actor-type ai --actor-id quine-agent`

```text
预览通过：3 个操作（预计 4 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 3 | 新建节点 (2): F1(fact), Q1(question)
  人工闸门标记操作 (1): #1 assert_fact->F1
  各操作来源 (source):
    - #1 assert_fact (node.created + evidence.added -> F1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "是的，我确定他当时就是这么明确告诉我的——先按 hearsay_only 记下预发布 Python 版本这条。", "readback": "事实 F1（作用域 env=staging，出处 told_by 运维负责人 -> hearsay_only）：预发布运行 Python 3.12.7。由于“肯定”出现在转述句中，请确认您本人是否确定，再以 certainty='sure' 落盘。", "rounds": 1}, "kind": "human_utterance", "quote": "昨天运维负责人亲口告诉我的，预发布环境容器肯定跑的是 Python 3.12.7。"}
    - #2 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，加上索取预发布 Dockerfile 的提醒问题。", "readback": "未决问题 Q1：收集预发布 Dockerfile 或实测 python --version，使 F1 脱离 hearsay_only 状态。", "rounds": 1}, "kind": "human_utterance", "quote": "加上去拿预发布 Dockerfile 或实测 python --version 的提醒问题。"}
    - #3 link (edge.proposed -> F1->depends->Q1): {"kind": "derivation"}
  digest: 0dc712b1361f0a01ba1b1998fb1db24c199465747f5e651c95239408f679cdd4
  确认提交请运行: quine apply ... --commit --expect-digest 0dc712b1361f0a01ba1b1998fb1db24c199465747f5e651c95239408f679cdd4
```

**AI：** 提交 `F1` 与 `Q1`；后续运行 `quine check` 将持续显示 `WARN [HEARSAY_ONLY]` 直至补充一手文档或实验证据。

## 示例 9：不知道记为问题节点并阻塞决策（`09-open-question-blocks.zh.json`）

> 批注（规则 19 与规则 23）：当人对关键前置条件明确回答“不知道 / 没测过”时，记为 `kind=question`（`Q1`）并用 `confirmed depends` 链接受影响的决策 `D1`。`D1` 的 `validity` 仍为 `in`（不触发误报错 `NODE_OUT_UNRESOLVED`），但会在各视图显示 `blocked_by_open_question: ["Q1"]` 并在 `check` 报 `WARN [OPEN_QUESTION_BLOCKS]`，且 `Q1`、`D1` 与 `D1 -> depends -> Q1` 分别各自复述确认。

**人：** 我也不知道咱们自建 Windows runner 有没有开开发者模式，之前没测过。
**AI（复述问题、决策与阻塞边）：** 请分别确认登记未决问题 `Q1`、建立决策 `D1`，以及将 `D1` 经 `confirmed depends` 指向 `Q1`（`D1` 保持 `validity="in"`，待直接在 runner 上试跑 `os.symlink` 后再回答关闭）：
**人：**
- `Q1`：是的，把开发者模式这条记为未决问题。
- `D1`：为 Windows CI 符号链接测试要求建立一条决策。确认，记下这条 Windows CI 符号链接测试决策。
- `D1 -> Q1`：把符号链接测试决策标成依赖并阻塞于那个开发者模式问题，直到我们在 Windows runner 上跑完 os.symlink 测试。确认，符号链接测试决策依赖那个未决问题，下一步去 Windows runner 上跑 os.symlink。

**AI（滚动账本与预览）：**

```text
滚动账本（分层复述）：
Q1 [question, open] 自建 Windows runner 是否启用开发者模式支持非特权符号链接？
D1 [decision, validity=in, blocked_by=Q1] 确定 Windows CI 符号链接测试要求 -> 下一步在 runner 实测 os.symlink
```

命令：`quine --lang zh apply --file docs/examples/09-open-question-blocks.zh.json --actor-type ai --actor-id quine-agent`

```text
预览通过：4 个操作（预计 4 条事件），未写入任何文件
  执行者 (actor): {"id": "quine-agent", "type": "ai"}
  操作总数: 4 | 新建节点 (2): Q1(question), D1(decision)
  人工闸门标记操作 (1): #4 resolve_edge->D1->depends->Q1
  各操作来源 (source):
    - #1 add_question (node.created (+ edge.proposed) -> Q1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "是的，把开发者模式这条记为未决问题。", "readback": "未决问题 Q1：确认自建 Windows CI runner 是否启用开发者模式以支持非特权符号链接（目前未知/未测）。", "rounds": 1}, "kind": "human_utterance", "quote": "我也不知道咱们自建 Windows runner 有没有开开发者模式，之前没测过。"}
    - #2 add_node (node.created -> D1): {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，记下这条 Windows CI 符号链接测试决策。", "readback": "决策 D1：确定 Windows CI 符号链接权限测试要求（在等待 runner 核查期间保持 valid=in）。", "rounds": 1}, "kind": "human_utterance", "quote": "为 Windows CI 符号链接测试要求建立一条决策。"}
    - #3 link (edge.proposed -> D1->depends->Q1): {"kind": "derivation"}
    - #4 resolve_edge (edge.resolved -> D1->depends->Q1) [gated]: {"confirmation": {"first_reaction": "accepted_as_is", "quote": "确认，符号链接测试决策依赖那个未决问题，下一步去 Windows runner 上跑 os.symlink。", "readback": "确认依赖边 D1 -[depends]-> Q1：在 Windows runner 上实测 os.symlink 前，D1 保持有效但显式标为被 Q1 阻塞。", "rounds": 1}, "kind": "human_utterance", "quote": "把符号链接测试决策标成依赖并阻塞于那个开发者模式问题，直到我们在 Windows runner 上跑完 os.symlink 测试。"}
  digest: 0fc8d3015ea6e52e5563871a0976a2ad25238b1ad04a1624d9fe5014debac54c
  确认提交请运行: quine apply ... --commit --expect-digest 0fc8d3015ea6e52e5563871a0976a2ad25238b1ad04a1624d9fe5014debac54c
```

**AI：** 提交 `Q1` 与 `D1`；测试落地成事实 `F#` 后即可用 `answer_question` 将 `Q1` 转为 `answered` 并触发 `D1` 复核。
