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
- 状态摘要: `0e52c7350d137f3a2e732bd4d81bcdced0e452697baafe1e6b27b1a93d0884f5`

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
- 状态摘要: `8660f0b748e00ca1f7609fd91d00a5b6e7891e637da7eeb82f038b03cce218ba`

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
- 状态摘要: `5d75a36145fd46ac1800421ded7cab10cb06e769bb3d0654d75b2d55a7b8c60f`

## C6

- 类型: `conjecture`
- Statement: 猜想:PyPI 上 quine-belief 尚未被占用。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 1}`
- 状态摘要: `0aa625a5ec99a09c38258a495e9e7bde786ff135bcb9bd9264e77a297ed3fa5a`

## C7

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
- 状态摘要: `22249332924a37c38e942b62f404a0208785bf325c61b4aef7e906a95ca51989`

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
- Statement: conflict(两个有效节点之间存在 confirmed contradicts 边)一律报 ERROR。理由:减少对矛盾前提的无效投入。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `6ab2582c0b1e2d6c9624ee4363a97b375b2c43baa5b59679ed063d7394ff23de`

## D11

- 类型: `decision`
- Statement: testimony 类证据最高只能使节点达到 supported。理由:人也会出错。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `d278e02bd6f70a2d04014296ed76c3782937ebc215efdad091ca3aee62cb0784`

## D12

- 类型: `decision`
- Statement: 项目名为 Quine(蒯因)。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `379171ec117094af7805043b79d7fdc93667546429642ebe7a4e1a35dfa236e1`

## D13

- 类型: `decision`
- Statement: 发行包名 quine-belief,导入名 quine_belief,命令 quine。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: C6(in), F7(in)
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `859b2b9c122a6437df8d00ecb55f207c8cad75974f2e65b35da1796d8bf1959a`

## D14

- 类型: `decision`
- Statement: README 从读者面临的困难出发,技术细节放在 docs。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `aba69154f3f807b4c95d96ce56450625ae97f20a90113d6b9eeb720379a3d0c1`

## D15

- 类型: `decision`
- Statement: CI 矩阵覆盖 3.12 至 3.15。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: D5[3.12:chosen]
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `a4e4347d27fbc9a0f501438238e066e953b68ef115abee1c5bfeb055622d5ac9`

## D16

- 类型: `decision`
- Statement: 决策分支模型采用 selection=single|multi 与唯一 confirmed under 边构成无环子树，选项翻案时整棵子树失效。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `80402cd9dfcf9f861150a3d7f37a9abffb6ee3d323f4ed3c763f2819045da863`

## D17

- 类型: `decision`
- Statement: 需复核（needs_review）基于直接上游 state_ts(u) > ack_ts(n) 判定；触发条件涵盖语义/选项/有效性变更及置信度降级，不因置信度升级触发。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `5b2db28173ee77044a10131598a8f393f585dbad67787d372984e634d147d248`

## D18

- 类型: `decision`
- Statement: 人工闸门事件通过 actor/source 与 quote 唯一性校验防止无意越界；真正的防伪强制性依赖代码评审与分支保护。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `81d6ebcb2aa76a7b47b8d767cbc17bd62d9e6414976ffb3ee844dd6c6817c225`

## D19

- 类型: `decision`
- Statement: 采用双语完整对话协议（docs/{en,zh}/dialogue-protocol.md）作为唯一真相源，仅提供薄适配层（AGENTS.md + SKILL.md）。
- 置信度: `null`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 0, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 0}`
- 状态摘要: `ba01962104a30bd7abca2a3621cc1993eb802a5cb6c8e02c8ac09acf632e8b40`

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
- 状态摘要: `d98f1a662612e11a16176127c40b690021edabefafa85d0eae260790fbff10d2`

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
- Statement: AI 记忆与信念修订领域已有多个相邻开源项目(foghorn、Crux、Hypotree、MnemeBrain Lite、ftl-beliefs、aelfrice、dent8 等),它们主要面向智能体运行时记忆。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 7, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 7}`
- 状态摘要: `932b53aca4a4c0c81df9a172b5bca491ce25ea7037b2929b8fc472474d42cf41`

## F7

- 类型: `fact`
- Statement: PyPI 上 quine 这个名字已被占用。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 2, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 2}`
- 状态摘要: `ef04544ba3f47e3b068b8323540a872dd4d580218376f32ac7f7265e840fce6b`

## F8

- 类型: `fact`
- Statement: T2 已完成向 Quine 的全仓改名（发行包名 quine-belief、导入包名 quine_belief、命令 quine），源码与文档旧名残留为零。
- 置信度: `supported`
- 有效性: `in`
- 需复核: `False`
- 适用范围: `{}`
- 选项: （无）
- 所属选项: （无）
- 依赖项: （无）
- 证据计数: `{"active_total": 1, "inconclusive": 0, "refutes": 0, "retracted": 0, "scope_conflict": 0, "supports": 1}`
- 状态摘要: `a26e2cd0512fdd6a2fcf7f9d6701dc41b7ba556b4ec534c9092419381b23e2d0`

## F9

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
- 状态摘要: `0946a116a0783289abab14782125e44892efceb8ab7bdf57d8b942c53753a1b8`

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
