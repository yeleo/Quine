# Quine 结论卡视图

## C1

- 类型: `conjecture`
- Statement: 人向系统注入根事实时,双向对话比单向书写的结构化文件更能降低表述失真(代价是效率更低)。
- 置信度: `conjecture`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `d3b2cfa10720d3e94802d4e159e85991e46ad7415fb6a2dda10532fb5d420dcf`

## C2

- 类型: `conjecture`
- Statement: 多通道取并集加变更触发的全量扫描,可使隐含依赖的召回相对 LLM 判断能力接近完全,且召回率可被测量。
- 置信度: `conjecture`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `31804477cd36a5574ffb551d5c24ff5deb6b2d5116450666bb2de3879409a8c7`

## C3

- 类型: `conjecture`
- Statement: 目标环境的 SQLite 支持 FTS5。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 1}`
- 状态摘要: `a64beebdd8b2f9dd4f828952e146b587138c1d346f98f9a597cde346cd83e677`

## C4

- 类型: `conjecture`
- Statement: 十万级事件的日志体积与重放成本可接受。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 1}`
- 状态摘要: `719c0ceac0ebb4cd126a38c22b083947a32b18866f8497d7d2d88f61a8a30eae`

## C5

- 类型: `conjecture`
- Statement: 100 万事件（20 万节点）的全量重放耗时不超过 60 秒且峰值内存不超过 500 MB。
- 置信度: `refuted`
- 有效性: `out`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 1, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `4238f762510374897894b6a7e5c484de47c9a78454da48e1add5a445d4298377`

## C6

- 类型: `conjecture`
- Statement: 只维护完整对话协议（docs/{en,zh}/dialogue-protocol.md）与薄适配层（AGENTS.md + SKILL.md）已足以跨模型稳定遵守 13 条对话规则。
- 置信度: `conjecture`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `a469e76cd285c3eafdf6e055d8b54991024cd8c2f4cac0ed6728ff1d2df5762b`

## D1

- 类型: `decision`
- Statement: 真相源为文本事件日志(JSON Lines),SQLite 为可重建投影。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: F3(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `504eabffe9573a42dbd39247e3dc91b5114e9f659e1bcd709cae7efe0291ade4`

## D10

- 类型: `decision`
- Statement: T2 全项目改名为 Quine（发行包 quine-belief / 导入包 quine_belief / 命令 quine）。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: F6(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `49ee729d7b6000f005a43c70d8b73e482139323a175461cd1867fcf84ac51cb3`

## D11

- 类型: `decision`
- Statement: 决策分支模型采用 selection=single|multi 与唯一 confirmed under 边构成无环子树，选项翻案时整棵子树失效。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: D6(in), G1(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `f63fad754241cc616e13647012f9b095f1d50e0afd360c9f6b1e87d2c1fdb9b7`

## D12

- 类型: `decision`
- Statement: 需复核（needs_review）基于直接上游 state_ts(u) > ack_ts(n) 判定；触发条件涵盖语义/选项/有效性变更及置信度降级，不因置信度升级触发。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: D1(in), F1(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `1a7f38c42e556e4cccd47611fba9e0ff9f6616a54e2d3c9d6dbb3a1950e13c1f`

## D13

- 类型: `decision`
- Statement: 人工闸门事件通过 actor/source 与 quote 唯一性校验防止无意越界；真正的防伪强制性依赖代码评审与分支保护。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: D8(in), G1(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `3b30a13822a288d3213de66fbee6b66fcaf2e9090db947b2100831903710c4c3`

## D14

- 类型: `decision`
- Statement: 采用双语完整对话协议（docs/{en,zh}/dialogue-protocol.md）作为唯一真相源，仅提供薄适配层（AGENTS.md + SKILL.md）。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: G2(in), G4(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `fcace6daf96d9538a9218ea412467f49e8c3ae2a2c6ba3c439b5100eeb9ea2bc`

## D15

- 类型: `decision`
- Statement: CI 验证矩阵涵盖 Python 3.12+ 与 PyYAML 依赖探测。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: D5[3.12:chosen]
- 依赖项: F3(in), F7(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `e8aceb4bc3d9c5d55085fd5df242b19af4e5df98167a77c861de6fb833ce9c3f`

## D2

- 类型: `decision`
- Statement: CLI 加 JSON 为唯一对外契约;先不做 MCP。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `a1ed576c461a829c586cf6aed5b30a9a3d1b1067ff9962068755730fdfe7d409`

## D3

- 类型: `decision`
- Statement: 核心仅用 Python 标准库,可选扩展隔离。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: D9(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `cb32b7819330ca2ec3320d3732b57921529128dec60a6d344b7d0d6ca51de4b0`

## D4

- 类型: `decision`
- Statement: 许可证 Apache-2.0,贡献流程用 DCO。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `19834588f80aa14e82f38061231878ac26dd0397223089fff415dc857a7e4e17`

## D5

- 类型: `decision`
- Statement: 最低 Python 版本为 3.12。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: 3.10[rejected], 3.11[rejected], 3.12[chosen]
- 所属选项: （无）
- 依赖项: D9(in), F5(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `c86256fa8c4c3a4bd9c6b37df79f9b41589c88fca6432a3239b6130a3d7e9716`

## D6

- 类型: `decision`
- Statement: 四类节点(猜想、事实、目标、决策);置信度为有序等级且由证据派生;AI 提议统一采用三态(确认、否决、需要调查);采用结论卡。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `ac7619bf89fbf87a14678dc83567da039b3d54e26cfefbc1dedddfe02d3fa37f`

## D7

- 类型: `decision`
- Statement: 工具仓库与项目数据仓库分离。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `fbf4891165e2cbcc2204e3d3a1933f7a1ad2ba710b5ad0392464f42c2628dd45`

## D8

- 类型: `decision`
- Statement: 验证分级:只读验证 AI 自主运行,有副作用的需人批准。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: G1(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `c4a5b14efc8dab3907cd3062042c9b137d6c1ad8eb1e1f105fe5e9b0a3671915`

## D9

- 类型: `decision`
- Statement: Python 版本是外部 requirement,运行环境由 conda 等工具提供,不进入 Quine 设计。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `607684611254b8003b21a7157de218aadd533feca431dc15086112125cadb80b`

## F1

- 类型: `fact`
- Statement: AI 的算力和耐心近似不受限,但单次推理上下文有限,需要索引分片保证全量检查不遗漏。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 1}`
- 状态摘要: `a618d165c7332ff295a48437dd0911b110b132b507693b893584017c5899f4ec`

## F2

- 类型: `fact`
- Statement: 某台目标环境的 Python 版本输出为 3.10.22
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 1}`
- 状态摘要: `89d955cfa4afdcde703e5273e0a7df0bca91fad181b5eceff1e7172714ef9dc4`

## F3

- 类型: `fact`
- Statement: PyYAML(YAML 1.1)会把未加引号的 yes/no 解析为布尔值。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 1}`
- 状态摘要: `50841db6d074c476aad519b54f48a502c557b4a73ca69cc2d0387da08fc92d6a`

## F4

- 类型: `fact`
- Statement: Windows 下 python3 可能解析到 .bat 垫片。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 1}`
- 状态摘要: `9f5eacaef34b04dbfa0505c2db7ca476e387769eb3ec563006ecf95c7377c140`

## F5

- 类型: `fact`
- Statement: Python 3.10 已 EOL(最后版本 3.10.22);3.11 EOL 2027-10,3.12 EOL 2028-10,3.13 EOL 2029-10,3.14 EOL 2030-10;3.15.0 于 2026-10-09 发布。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 2, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 2}`
- 状态摘要: `efdd7eca6d8003ab35ec569ed3525c334e600159501a2af534d6248c66318fdb`

## F6

- 类型: `fact`
- Statement: 项目改名为 Quine（中文：蒯因），发行包名为 quine-belief、导入包名为 quine_belief、命令为 quine；PyPI 上 quine 已被占用（HTTP 200，0.0.2 'Quine meta package'），quine-belief 与 quine-web 均未占用（HTTP 404）。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 2, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 2}`
- 状态摘要: `9efba6136850f9fe98d095b8c4023c07dd9c9b54386f895ff2a904e8e196e0b3`

## F7

- 类型: `fact`
- Statement: Windows 默认 PATH 中的 python 为 3.10.22（不满足 >=3.12 约束）；本机已安装 Python 3.14.9（miniconda3）、conda 3.13.18（py313）与 3.15.2（py315），WSL 已安装 3.12.14 与 3.14.4。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 1}`
- 状态摘要: `eb055a2e5f4e9362e3b6868cdbd661ef0f2bd15f6fc150e8893665bc20744f2f`

## G1

- 类型: `goal`
- Statement: 减少人的注意力消耗:人只提供事实并做必要决定,其余由 AI 完成。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `92394ae319e83549d9603e328b04e55a32273e600f75f977672b7dc71013cf5d`

## G2

- 类型: `goal`
- Statement: 任何 LLM 加 Quine,能与人从事实出发共同推演方案,并随环境变化持续迭代。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `3b1effcb8006ac330a0a1b818e879254f7940542e9eee92fe4fc2a4f9fb9bbf9`

## G3

- 类型: `goal`
- Statement: 完全开源,方法论优先。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `7391af28ce3600b4628b2a4a953cc61f3d3deee8c4b3b4e93f54c33ed8ef3432`

## G4

- 类型: `goal`
- Statement: 中文将逐步成为核心沟通语言,与英文同等重要。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `e44a5385a71965d8ce97803b6cee2f997ad95603730248936d19f7c1d34da426`
