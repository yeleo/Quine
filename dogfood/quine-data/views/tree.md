# Quine 决策树总览

## 概览统计

- 节点数: 39
- 边数: 16
- 活跃冲突: 0
- 待定/调查中边: 8

## 节点列表（按类型）

### goal

- **G1** (`in`, conf=`null`): 减少人的注意力消耗:人只提供事实并做必要决定,其余由 AI 完成。
- **G2** (`in`, conf=`null`): 任何 LLM 加 Quine,能与人从事实出发共同推演方案,并随环境变化持续迭代。
- **G3** (`in`, conf=`null`): 完全开源,方法论优先。
- **G4** (`in`, conf=`null`): 中文将逐步成为核心沟通语言,与英文同等重要。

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
- **D3** (`in`, conf=`null`): 核心仅用 Python 标准库,可选扩展隔离。
- **D4** (`in`, conf=`null`): 许可证 Apache-2.0,贡献流程用 DCO。
- **D5** (`in`, conf=`null`): 最低 Python 版本为 3.12。
- **D6** (`in`, conf=`null`): 四类节点(猜想、事实、目标、决策);置信度为有序等级且由证据派生;AI 提议统一采用三态(确认、否决、需要调查);采用结论卡。
- **D7** (`in`, conf=`null`): 工具仓库与项目数据仓库分离。
- **D8** (`in`, conf=`null`): 验证分级:只读验证 AI 自主运行,有副作用的需人批准。
- **D9** (`in`, conf=`null`): Python 版本是外部 requirement,运行环境由 conda 等工具提供,不进入 Quine 设计。

### fact

- **F1** (`in`, conf=`supported`): AI 的算力和耐心近似不受限,但单次推理上下文有限,需要索引分片保证全量检查不遗漏。
- **F2** (`in`, conf=`supported`): 某台目标环境的 Python 版本输出为 3.10.22
- **F3** (`in`, conf=`supported`): PyYAML(YAML 1.1)会把未加引号的 yes/no 解析为布尔值。
- **F4** (`in`, conf=`supported`): Windows 下 python3 可能解析到 .bat 垫片。
- **F5** (`in`, conf=`supported`): Python 3.10 已 EOL(最后版本 3.10.22);3.11 EOL 2027-10,3.12 EOL 2028-10,3.13 EOL 2029-10,3.14 EOL 2030-10;3.15.0 于 2026-10-09 发布。
- **F6** (`in`, conf=`supported`): AI 记忆与信念修订领域已有多个相邻开源项目(foghorn、Crux、Hypotree、MnemeBrain Lite、ftl-beliefs、aelfrice、dent8 等),它们主要面向智能体运行时记忆。
- **F7** (`in`, conf=`supported`): PyPI 上 quine 这个名字已被占用。
- **F8** (`in`, conf=`supported`): T2 已完成向 Quine 的全仓改名（发行包名 quine-belief、导入包名 quine_belief、命令 quine），源码与文档旧名残留为零。
- **F9** (`in`, conf=`supported`): Windows 默认 PATH 中的 python 为 3.10.22（不满足 >=3.12 约束）；本机已安装 Python 3.14.9（miniconda3）、conda 3.13.18（py313）与 3.15.2（py315），WSL 已安装 3.12.14 与 3.14.4。

### conjecture

- **C1** (`in`, conf=`conjecture`): 人向系统注入根事实时,双向对话比单向书写的结构化文件更能降低表述失真(代价是效率更低)。
- **C2** (`in`, conf=`conjecture`): 多通道取并集加变更触发的全量扫描,可使隐含依赖的召回相对 LLM 判断能力接近完全,且召回率可被测量。
- **C3** (`in`, conf=`supported`): 目标环境的 SQLite 支持 FTS5。
- **C4** (`in`, conf=`supported`): 十万级事件的日志体积与重放成本可接受。
- **C5** (`out`, conf=`refuted`): 100 万事件（20 万节点）的全量重放耗时不超过 60 秒且峰值内存不超过 500 MB。
- **C6** (`in`, conf=`supported`): 猜想:PyPI 上 quine-belief 尚未被占用。
- **C7** (`in`, conf=`conjecture`): 只维护完整对话协议（docs/{en,zh}/dialogue-protocol.md）与薄适配层（AGENTS.md + SKILL.md）已足以跨模型稳定遵守 13 条对话规则。

## 已确认依赖关系

- `D1` -> `depends` -> `F3`
- `D13` -> `depends` -> `C6`
- `D13` -> `depends` -> `F7`
- `D3` -> `depends` -> `D9`
- `D5` -> `depends` -> `D9`
- `D5` -> `depends` -> `F5`
- `D8` -> `depends` -> `G1`

## 全部关系边

- `D1` -[depends, `confirmed`]-> `F3`
- `D13` -[depends, `confirmed`]-> `C6`
- `D13` -[depends, `confirmed`]-> `F7`
- `D15` -[under[3.12], `confirmed`]-> `D5`
- `D16` -[depends, `proposed`]-> `D6`
- `D16` -[depends, `proposed`]-> `G1`
- `D17` -[depends, `proposed`]-> `D1`
- `D17` -[depends, `proposed`]-> `F1`
- `D18` -[depends, `proposed`]-> `D8`
- `D18` -[depends, `proposed`]-> `G1`
- `D19` -[depends, `proposed`]-> `G2`
- `D19` -[depends, `proposed`]-> `G4`
- `D3` -[depends, `confirmed`]-> `D9`
- `D5` -[depends, `confirmed`]-> `D9`
- `D5` -[depends, `confirmed`]-> `F5`
- `D8` -[depends, `confirmed`]-> `G1`
