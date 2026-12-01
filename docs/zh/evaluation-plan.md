<!-- source-sha256: c78580b283489f0dfdd53709e5ccf385bf89e5c0d05c65ec121f2257b15a134a -->
# Quine 实证评估方案

本文档阐述评估 Quine（`quine-belief`）工程价值的实验原则、对照设计、指标体系、偏差控制与遥测数据清单。

## 核心主张与对照基线

- **待检验主张（对应 dogfood 中的 `G5` / `C8`）：** 在同一复杂项目上，由同一位开发者投入同等时间与精力、在相同 AI 模型与 token 配额下，使用 Quine 的结构化信念与决策治理比不使用 Quine 以及比强基线取得更好效果。
- **必须设置的对照基线（禁止仅与“完全无约束对话”对比）：**
  1. **无 Quine 基线：** 仅用常规对话与仓库 `README`。
  2. **强基线（`AGENTS.md` + ADR 笔记）：** 给出等价的精简 `AGENTS.md` 提示约束，配合基于 Markdown 的架构决策记录（如 MADR 格式），但不提供依存关系图、失效传递或 CLI 硬闸门。
  3. **相邻项目/工具基线：** 在匹配任务上纳入同类开源记忆层或规范校验流程作为横向参考。

## 实验设计与“世界变化”注入

- **控制被试内学习效应：** 同一个人无法把完全相同的复杂任务做两遍而不受首次记忆污染。因此采用两路并行的设计：
  - **真人实验：** 采用平衡**交叉设计（crossover design，AB/BA 分组）**，设计难度匹配、领域均衡的多阶段任务集（`>= 5` 个任务），交叉切换“Quine vs. 强基线”顺序。
  - **可重复大规模实验：** 结合脚本化的**“模拟用户（simulated user）”**运行框架——模拟用户掌握标准答案与隐藏需求，在多随机种子下确定性地释放模糊指令、追问和反驳，避免人类学习效应并扩大样本量。
- **可控的“世界变化”注入：** 在预定的对话检查点注入预先设计的外部变化事件，事先标注好真正应当受影响的下游节点与决策集合 `T_affected`：
  - 需求反转或范围收缩（如中途确认离线运行约束）
  - 运行时/依赖停止维护或版本废弃（如最低 Python 版本约束被证伪）
  - 反例或测试推翻此前已获支持的断言
  借此可精确量化各方案的**漏查率**（假阴性：遗漏未失效修正的决策）与**误报率**（假阳性：误伤无关决策）。

## 评估指标

1. **残留的“建立在失效前提上的决策”数量：** 最终代码或方案中仍隐含依赖已推翻前提或被否决选项的残留决策数（对应 `out-unresolved` 实质影响）。
2. **被否决方案被重新提出的次数：** 智能体忘记历史否决结论并重复推荐已否决方案（或无 `reopen_reason` 重开）的次数。
3. **人的介入次数与时间：** 开发者人工纠正漂移的轮数、复述修正比例（`first_reaction: edited`）、审批介入次数及总审阅耗时。
4. **产物缺陷率：** 最终产出代码的单元测试失败率、违反已确认约束的缺陷数或回归 bug 数。
5. **Token 与步数配额消耗：** 在相同预算上限下完成任务所消耗的输入/输出/工具调用 token。
6. **`needs_review` 标记的精确率与召回率：** 对照世界变化注入前预标的真实受影响集合 `T_affected` 计算精确率与召回率。

## 多模型跨平台、偏差控制与诚实披露原则

- **多模型与多 IDE 覆盖：** 在至少 `2` 个不同模型家族与多种接入环境（`Antigravity`、`Claude Code`、`Codex`、`DeepSeek Harness`）下验证适配器真实可行性。
- **控制研究者偏差：** 因 Quine 作者同时也是工具开发者与被试时存在确认偏误，最终产物与决策图质量需采用**盲评或第三方独立评分**（评审者不知晓产物由哪一组生成）。
- **预登记与负面结果报告：** 实验前预先登记核心假设（如 `C8` 的证伪门槛）与分析口径；对实验中的**负面、无显著差异或负收益结果**（例如 `apply` 额外交互开销导致 token 轻微上升）均如实报告。
- **AI 写作与辅助披露政策：** 到撰写和投稿论文时，须按目标会议或期刊**届时有效**的 AI 参与披露规定核实执行（当前不在文档中硬编码具体会议条款）。

## Dogfood 可复现性与 CI 一致性约定

为保障自举数据可复现，`tools/rebuild_dogfood.py` 从 `seed/build_seed.py`、仓库内操作批次（`dogfood/ops/0001-t4-nodes.json`、`dogfood/ops/0002-t5-nodes.json`、`dogfood/ops/0003-t7-nodes.json`、`dogfood/ops/0004-post-push-fact.json`）以及遗留/探针记录确定性重建信念库：

- **图状态一致（测试与 CI 强制要求）：** 在 CI 离线安全模式下运行 `rebuild_dogfood.py --check-temp --no-pyyaml --no-pypi --no-github` 时，离线核心节点（`G1`–`G6`、`D1`–`D30`、`F1`–`F10`、`F12`、`C1`–`C8`、`Q1`–`Q2`）、所有边端点/类型/状态、`delegated`、`scope_universal`、`question_status`、`hearsay_only` 与 `blocked_by_open_question` **必须**与库内提交版 `dogfood/` 完全一致。
- **允许的 CI 与提交版差异：** 事件 JSONL 原始**字节流**不要求完全相等，原因在于事件时间戳（`ts`）、随机事件 ID 后缀以及受网络状态和 `--no-pyyaml`/`--no-pypi`/`--no-github` 标志控制的外部实时探针证据（`PyYAML` / `PyPI` / GitHub `yeleo/Quine` 仓库探测 `F11`）随运行环境而变；离线核心节点的结构与派生状态仍须 100% 匹配。

## 采集数据清单

| 数据项 | Quine（`v0.4.0`）支持状态 | 研究评估尚需新增的能力 |
| --- | --- | --- |
| 已提交事件（`node`、`option`、`edge`、`evidence`、`defeater`、`search`、`question`）及其 `ts`、`actor`、`source` 与 `source.confirmation` | **已直接产出**于 `quine-data/events/YYYY-MM.jsonl` | 无需改动核心（可通过 `tags` 或外层实验脚本关联任务/组别 ID） |
| `delegated` 决策占比及事后 `human_utterance` `reaffirm` 清除轨迹 | **已直接产出**于事件日志与 `card` / `tree` | 无 |
| 校验诊断（`NODE_OUT_UNRESOLVED`、`NEEDS_REVIEW`、`REOPEN_WITHOUT_REASON`、`UNRESOLVED_EDGE`、`QUOTE_NOT_FOUND`、`SENSITIVE_PATTERN`、`HEARSAY_ONLY`、`OPEN_QUESTION_BLOCKS`、`TESTIMONY_NO_BASIS`、`NO_CONFIRMATION`） | **已直接产出**（`quine check --json`） | 在实验 runner 侧按对话轮次抓取快照 |
| `quine apply` 预览/提交/拒绝次数、拒绝错误码与操作分布，以及 `first_reaction`（`accepted_as_is` / `edited`）比例 | **`0.4.0` 已内置**：通过 `quine-data/telemetry/apply.jsonl` 记录并在 `quine stats` 汇总（`config.telemetry="on"`，绝不落盘明文陈述、原话、路径、秘钥或节点 ID；`first_reaction` 与 `C8` 独立评审配对用作 `C1` 代理指标） | 外部实验框架记录人类审阅墙钟耗时与事后修订 diff 审计 |
| 只读查询调用频次（`tree`、`show`、`why`、`impact`、`questions`、`stats`） | **未记录** | 由外壳封装或评测 harness 审计 CLI 调用流 |
| 每轮大模型 token 用量、工具调用次数与人类实际耗时 | **超出 Quine 核心职责** | 由各 IDE/Agent 评测框架与计时脚手架在外部采集 |
