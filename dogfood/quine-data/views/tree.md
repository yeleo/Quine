# Quine 决策树总览

## 概览统计

- 节点数: 32
- 边数: 17
- 活跃冲突: 0
- 待定/调查中边: 0

## 节点列表（按类型）

### goal

- **G1** (`in`, conf=`null`): 减少人的注意力消耗:人只提供事实并做必要决定,其余由 AI 完成。
- **G2** (`in`, conf=`null`): 任何 LLM 加 Quine,能与人从事实出发共同推演方案,并随环境变化持续迭代。
- **G3** (`in`, conf=`null`): 完全开源,方法论优先。
- **G4** (`in`, conf=`null`): 中文将逐步成为核心沟通语言,与英文同等重要。

### decision

- **D1** (`in`, conf=`null`): 真相源为文本事件日志(JSON Lines),SQLite 为可重建投影。
- **D10** (`in`, conf=`null`): T2 全项目改名为 Quine（发行包 quine-belief / 导入包 quine_belief / 命令 quine）。
- **D11** (`in`, conf=`null`): 决策分支模型采用 selection=single|multi 与唯一 confirmed under 边构成无环子树，选项翻案时整棵子树失效。
- **D12** (`in`, conf=`null`): 需复核（needs_review）基于直接上游 state_ts(u) > ack_ts(n) 判定；触发条件涵盖语义/选项/有效性变更及置信度降级，不因置信度升级触发。
- **D13** (`in`, conf=`null`): 人工闸门事件通过 actor/source 与 quote 唯一性校验防止无意越界；真正的防伪强制性依赖代码评审与分支保护。
- **D14** (`in`, conf=`null`): 采用双语完整对话协议（docs/{en,zh}/dialogue-protocol.md）作为唯一真相源，仅提供薄适配层（AGENTS.md + SKILL.md）。
- **D15** (`in`, conf=`null`): CI 验证矩阵涵盖 Python 3.12+ 与 PyYAML 依赖探测。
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
- **F6** (`in`, conf=`supported`): 项目改名为 Quine（中文：蒯因），发行包名为 quine-belief、导入包名为 quine_belief、命令为 quine；PyPI 上 quine 已被占用（HTTP 200，0.0.2 'Quine meta package'），quine-belief 与 quine-web 均未占用（HTTP 404）。
- **F7** (`in`, conf=`supported`): Windows 默认 PATH 中的 python 为 3.10.22（不满足 >=3.12 约束）；本机已安装 Python 3.14.9（miniconda3）、conda 3.13.18（py313）与 3.15.2（py315），WSL 已安装 3.12.14 与 3.14.4。

### conjecture

- **C1** (`in`, conf=`conjecture`): 人向系统注入根事实时,双向对话比单向书写的结构化文件更能降低表述失真(代价是效率更低)。
- **C2** (`in`, conf=`conjecture`): 多通道取并集加变更触发的全量扫描,可使隐含依赖的召回相对 LLM 判断能力接近完全,且召回率可被测量。
- **C3** (`in`, conf=`supported`): 目标环境的 SQLite 支持 FTS5。
- **C4** (`in`, conf=`supported`): 十万级事件的日志体积与重放成本可接受。
- **C5** (`out`, conf=`refuted`): 100 万事件（20 万节点）的全量重放耗时不超过 60 秒且峰值内存不超过 500 MB。
- **C6** (`in`, conf=`conjecture`): 只维护完整对话协议（docs/{en,zh}/dialogue-protocol.md）与薄适配层（AGENTS.md + SKILL.md）已足以跨模型稳定遵守 13 条对话规则。

## 已确认依赖关系

- `D1` -> `depends` -> `F3`
- `D10` -> `depends` -> `F6`
- `D11` -> `depends` -> `D6`
- `D11` -> `depends` -> `G1`
- `D12` -> `depends` -> `D1`
- `D12` -> `depends` -> `F1`
- `D13` -> `depends` -> `D8`
- `D13` -> `depends` -> `G1`
- `D14` -> `depends` -> `G2`
- `D14` -> `depends` -> `G4`
- `D15` -> `depends` -> `F3`
- `D15` -> `depends` -> `F7`
- `D3` -> `depends` -> `D9`
- `D5` -> `depends` -> `D9`
- `D5` -> `depends` -> `F5`
- `D8` -> `depends` -> `G1`

## 全部关系边

- `D1` -[depends, `confirmed`]-> `F3`
- `D10` -[depends, `confirmed`]-> `F6`
- `D11` -[depends, `confirmed`]-> `D6`
- `D11` -[depends, `confirmed`]-> `G1`
- `D12` -[depends, `confirmed`]-> `D1`
- `D12` -[depends, `confirmed`]-> `F1`
- `D13` -[depends, `confirmed`]-> `D8`
- `D13` -[depends, `confirmed`]-> `G1`
- `D14` -[depends, `confirmed`]-> `G2`
- `D14` -[depends, `confirmed`]-> `G4`
- `D15` -[depends, `confirmed`]-> `F3`
- `D15` -[depends, `confirmed`]-> `F7`
- `D15` -[under[3.12], `confirmed`]-> `D5`
- `D3` -[depends, `confirmed`]-> `D9`
- `D5` -[depends, `confirmed`]-> `D9`
- `D5` -[depends, `confirmed`]-> `F5`
- `D8` -[depends, `confirmed`]-> `G1`
