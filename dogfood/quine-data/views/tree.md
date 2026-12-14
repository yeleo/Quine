# Quine 决策树总览

## 概览统计

- 节点数: 62
- 边数: 33
- 活跃冲突: 0
- 待定/调查中边: 0

## 节点列表（按类型）

### goal

- **G1** (`in`, conf=`null`): 减少人的注意力消耗:人只提供事实并做必要决定,其余由 AI 完成。
- **G2** (`in`, conf=`null`): 任何 LLM 加 Quine,能与人从事实出发共同推演方案,并随环境变化持续迭代。
- **G3** (`in`, conf=`null`): 完全开源,方法论优先。
- **G4** (`in`, conf=`null`): 中文将逐步成为核心沟通语言,与英文同等重要。
- **G5** (`in`, conf=`null`): 在同等的人力、时间与 token 配额下，通过对比使用与不使用 Quine 的效果，证明 Quine 的价值；远期目标是形成论文。
- **G6** (`in`, conf=`null`): 人类只负责提供最基础的事实、决策、目标等信息;所有需要动手的工作,包括执行命令、改文件、配置、发布,都交给 AI 模型完成。
- **G7** (`in`, conf=`null`): 学人的做法：人的注意力有限，所以只记结论、后续按结论办。Quine 日常只读结论、不重读全部过程，以减少上下文消耗，避免因上下文装不下而丢信息。

### decision

- **D1** (`in`, conf=`null`): 真相源为文本事件日志(JSON Lines),SQLite 为可重建投影。
- **D10** (`in`, conf=`null`): conflict(两个有效节点之间存在 confirmed contradicts 边)一律报 ERROR。理由:减少对矛盾前提的无效投入。
- **D11** (`in`, conf=`null`): testimony 类证据最高只能使节点达到 supported。理由:人也会出错。
- **D12** (`in`, conf=`null`): 项目名为 Quine(蒯因)。
- **D13** (`in`, conf=`null`): 发行包名 quine-belief,导入名 quine_belief,命令 quine。
- **D14** (`in`, conf=`null`): README 从读者面临的困难出发,技术细节放在 docs。
- **D15** (`in`, conf=`null`): CI 矩阵覆盖 3.12 至 3.15。
- **D16** (`in`, conf=`null`): 决策分支模型采用 selection=single|multi 与唯一 confirmed under 边构成无环子树，选项翻案时整棵子树失效。
- **D17** (`in`, conf=`null`): 需复核（needs_review）基于直接上游 state_ts(u) > ack_ts(n) 判定；触发条件涵盖语义/选项/有效性变更及置信度降级，不因置信度升级触发。
- **D18** (`in`, conf=`null`): 人工闸门事件通过 actor/source 与 quote 唯一性校验防止无意越界；真正的防伪强制性依赖代码评审与分支保护。
- **D19** (`in`, conf=`null`): 采用双语完整对话协议（docs/{en,zh}/dialogue-protocol.md）作为唯一真相源，仅提供薄适配层（AGENTS.md + SKILL.md）。
- **D2** (`in`, conf=`null`): CLI 加 JSON 为唯一对外契约;先不做 MCP。
- **D20** (`in`, conf=`null`): AI 通过高层命令 quine apply 写入，默认预览、提交时校验摘要一致；原始 append 仅用于导入与脚本；长文本走 stdin 或文件；支持批量操作文件。
- **D21** (`in`, conf=`null`): 委托来源（delegated）只适用于决策，事实不能被委托；委托产生的决策带 delegated 标记，不强制复核；拿不准就再问人。
- **D22** (`in`, conf=`null`): 写入前的敏感信息检查默认开启，可配置为 on|warn|off。
- **D23** (`in`, conf=`null`): 路线：先完成自举，再为 Antigravity、Claude Code、dsh、Codex 等平台做适配，最后在实际项目中结合不同 AI 模型与 IDE 环境测试。
- **D24** (`in`, conf=`null`): T4 中先实现高层命令，再做适配器。
- **D25** (`in`, conf=`null`): 事实落地中，人对复述的确认回答单独记为一条原话（source.confirmation），与最初原话一起保存。
- **D26** (`in`, conf=`null`): 带不确定语气的话默认记为猜想；人明确说确定或亲眼所见才记为事实。
- **D27** (`in`, conf=`null`): 新增“未决问题”节点类型（question），依赖它的决策被标记。
- **D28** (`in`, conf=`null`): 事实框架槽位（basis、certainty、scope、told_by）与 hearsay_only 标记。
- **D29** (`in`, conf=`null`): AI 不要求人类运行命令、编辑文件或点击设置;确实只有人才能做的事(登录、双因素、凭据,以及批准不可逆动作),AI 必须说明原因并给出最小操作。
- **D3** (`in`, conf=`null`): 核心仅用 Python 标准库,可选扩展隔离。
- **D30** (`in`, conf=`null`): T5.0 已将本地提交历史的作者与署名邮箱重写为作者的 GitHub noreply 邮箱，仓库已关联并推送至 https://github.com/yeleo/Quine 的 main 分支（历史标签 v0.4.2 仍指向 f6534c1 保留不动）。（本条目由 Hydrogen 于 T5.5 自行写入；T8 修订，修订文本经作者预览确认。）
- **D31** (`in`, conf=`null`): 上游有任何变动（包括变得更可靠），所有直接和间接受影响的内容都要复查；先由 AI 逐条查，只有结论可能要改或 AI 拿不准时才找人。
- **D32** (`in`, conf=`null`): 项目大到超出单次上下文时，用索引分片保证全量检查不遗漏。
- **D4** (`in`, conf=`null`): 许可证 Apache-2.0,贡献流程用 DCO。
- **D5** (`in`, conf=`null`): 最低 Python 版本为 3.12。
- **D6** (`in`, conf=`null`): 四类节点(猜想、事实、目标、决策);置信度为有序等级且由证据派生;AI 提议统一采用三态(确认、否决、需要调查);采用结论卡。
- **D7** (`in`, conf=`null`): 工具仓库与项目数据仓库分离。
- **D8** (`in`, conf=`null`): 验证分级:只读验证 AI 自主运行,有副作用的需人批准。
- **D9** (`in`, conf=`null`): Python 版本是外部 requirement,运行环境由 conda 等工具提供,不进入 Quine 设计。

### question

- **Q1** (`in`, conf=`null`) [status=open]: 评估实验的第三方盲评者与被试来源尚未确定。
- **Q2** (`in`, conf=`null`) [status=answered]: 首次推向 GitHub yeleo/Quine 之前，是否已核查并清理全部历史与工作树中的隐私或本机路径泄露?（本条目由 Hydrogen 于 T5.5 自行写入，未经作者复核）

### conjecture

- **C1** (`in`, conf=`conjecture`): 人向系统注入根事实时,双向对话比单向书写的结构化文件更能降低表述失真(代价是效率更低)。
- **C2** (`in`, conf=`conjecture`): 多通道取并集加变更触发的全量扫描,可使隐含依赖的召回相对 LLM 判断能力接近完全,且召回率可被测量。
- **C3** (`in`, conf=`supported`): 目标环境的 SQLite 支持 FTS5。
- **C4** (`in`, conf=`supported`): 十万级事件的日志体积与重放成本可接受。
- **C5** (`out`, conf=`refuted`): 100 万事件（20 万节点）的全量重放耗时不超过 60 秒且峰值内存不超过 500 MB。
- **C6** (`in`, conf=`supported`): 猜想:PyPI 上 quine-belief 尚未被占用。
- **C7** (`in`, conf=`conjecture`): 只维护完整对话协议（docs/{en,zh}/dialogue-protocol.md）与薄适配层（AGENTS.md + SKILL.md）已足以跨模型稳定遵守 13 条对话规则。
- **C8** (`in`, conf=`conjecture`): 在同等人力与 token 预算下，于一个复杂项目、至少两个模型上，使用 Quine 优于强基线（AGENTS.md 加 ADR 笔记）。

### fact

- **F1** (`in`, conf=`supported`): AI 单次推理能处理的上下文有上限，但远大于人一次能同时关注的量。
- **F10** (`in`, conf=`supported`): dsh 指 DeepSeek Harness,DeepSeek 开源的 Agent 程序。
- **F11** (`out`, conf=`supported`) [已废弃]: 项目仓库地址为 https://github.com/yeleo/Quine,截至 2026-11-28 尚无任何提交。
- **F12** (`in`, conf=`supported`): GitHub 仓库 https://github.com/yeleo/Quine 已完成推送并已有提交（截至 2026-12-01 共 30 个提交），首个提交哈希为 90370e25d4a9890be36bda14e014688637f273d5，提交时间为 2026-11-25T08:36:01Z。
- **F13** (`in`, conf=`supported`): 在 5 个通用模式（tools/privacy_patterns.generic.json，sha256=27d28b9c755e5e381c3a815352d1504e86a2207ca0e0b7f4ac988bf0c46974a2）覆盖范围内，截至当前 main（498b2b1）对全部 36 个提交元数据、2 个附注标签对象、428 个历史对象与 124 个工作树受跟踪文件的扫描结果：非 noreply 邮箱 0 处；提交元数据、附注标签对象与当前工作树均 0 处匹配；未重写的历史对象中残留 6 处本机路径匹配（blobs 8b4df31/904c37a 共 4 处，v0.4.2、v0.4.3 标签的快照仍含旧版文档里的路径；blobs 596b7bb/83ae222 共 2 处，T2.P0 前早期对象），仓库历史未重写。
- **F2** (`in`, conf=`supported`): 某台目标环境的 Python 版本输出为 3.10.22
- **F3** (`in`, conf=`supported`): PyYAML(YAML 1.1)会把未加引号的 yes/no 解析为布尔值。
- **F4** (`in`, conf=`supported`): Windows 下 python3 可能解析到 .bat 垫片。
- **F5** (`in`, conf=`supported`): Python 3.10 已 EOL(最后版本 3.10.22);3.11 EOL 2027-10,3.12 EOL 2028-10,3.13 EOL 2029-10,3.14 EOL 2030-10;3.15.0 于 2026-10-09 发布。
- **F6** (`in`, conf=`supported`): AI 记忆与信念修订领域已有多个相邻开源项目(foghorn、Crux、Hypotree、MnemeBrain Lite、ftl-beliefs、aelfrice、dent8 等),它们主要面向智能体运行时记忆。
- **F7** (`in`, conf=`supported`): PyPI 上 quine 这个名字已被占用。
- **F8** (`in`, conf=`supported`): T2 已完成向 Quine 的全仓改名（发行包名 quine-belief、导入包名 quine_belief、命令 quine），源码与文档旧名残留为零。
- **F9** (`in`, conf=`supported`): Windows 默认 PATH 中的 python 为 3.10.22（不满足 >=3.12 约束）；本机已安装 Python 3.14.9（miniconda3）、conda 3.13.18（py313）与 3.15.2（py315），WSL 已安装 3.12.14 与 3.14.4。

## 已确认依赖关系

- `D1` -> `depends` -> `F3`
- `D13` -> `depends` -> `C6`
- `D13` -> `depends` -> `F7`
- `D16` -> `depends` -> `D6`
- `D16` -> `depends` -> `G1`
- `D17` -> `depends` -> `D1`
- `D18` -> `depends` -> `D8`
- `D18` -> `depends` -> `G1`
- `D19` -> `depends` -> `G2`
- `D19` -> `depends` -> `G4`
- `D20` -> `depends` -> `G1`
- `D21` -> `depends` -> `G1`
- `D24` -> `depends` -> `D23`
- `D25` -> `depends` -> `G1`
- `D26` -> `depends` -> `G2`
- `D27` -> `depends` -> `G2`
- `D29` -> `depends` -> `G6`
- `D3` -> `depends` -> `D9`
- `D31` -> `depends` -> `G1`
- `D32` -> `depends` -> `F1`
- `D32` -> `depends` -> `G1`
- `D5` -> `depends` -> `D9`
- `D5` -> `depends` -> `F5`
- `D8` -> `depends` -> `G1`
- `G7` -> `depends` -> `G1`

## 全部关系边

- `C8` -[depends, `rejected`]-> `G5`
- `C8` -[supports, `confirmed`]-> `G5`
- `D1` -[depends, `confirmed`]-> `F3`
- `D13` -[depends, `confirmed`]-> `C6`
- `D13` -[depends, `confirmed`]-> `F7`
- `D15` -[under[3.12], `confirmed`]-> `D5`
- `D16` -[depends, `confirmed`]-> `D6`
- `D16` -[depends, `confirmed`]-> `G1`
- `D17` -[depends, `confirmed`]-> `D1`
- `D17` -[depends, `rejected`]-> `F1`
- `D18` -[depends, `confirmed`]-> `D8`
- `D18` -[depends, `confirmed`]-> `G1`
- `D19` -[depends, `confirmed`]-> `G2`
- `D19` -[depends, `confirmed`]-> `G4`
- `D20` -[depends, `confirmed`]-> `G1`
- `D21` -[depends, `confirmed`]-> `G1`
- `D24` -[depends, `confirmed`]-> `D23`
- `D25` -[depends, `confirmed`]-> `G1`
- `D26` -[depends, `rejected`]-> `G1`
- `D26` -[depends, `confirmed`]-> `G2`
- `D27` -[depends, `rejected`]-> `G1`
- `D27` -[depends, `confirmed`]-> `G2`
- `D29` -[depends, `confirmed`]-> `G6`
- `D3` -[depends, `confirmed`]-> `D9`
- `D30` -[depends, `rejected`]-> `F13`
- `D30` -[depends, `rejected`]-> `Q2`
- `D31` -[depends, `confirmed`]-> `G1`
- `D32` -[depends, `confirmed`]-> `F1`
- `D32` -[depends, `confirmed`]-> `G1`
- `D5` -[depends, `confirmed`]-> `D9`
- `D5` -[depends, `confirmed`]-> `F5`
- `D8` -[depends, `confirmed`]-> `G1`
- `G7` -[depends, `confirmed`]-> `G1`
