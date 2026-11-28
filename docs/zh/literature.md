<!-- source-sha256: 9fe3fa0bff0dcc4ed471d48eaf26592f0d23b04910d1b6f3699e97e59f042ab4 -->
# Quine 相关文献与基准调研

本调研整理了与 **Quine**（`quine-belief`）直接相关的 25 篇一手核实文献，覆盖五个主题：信念修订基础、保证案例（Assurance 2.0）、级联失效与溯源、大模型智能体记忆失效治理，以及 AI 编码智能体的规格与决策漂移。全部编号条目均于 `2026-11-28` 通过 Crossref、OpenAlex、arXiv Export API 或 arXiv HTML 全文完成直接元数据核实，并如实标注每条总结的阅读依据（全文 / 仅摘要）。

## 1. 信念修订与可废止推理基础

### 1. On the Logic of Theory Change: Partial Meet Contraction and Revision Functions
- **作者：** Carlos E. Alchourrón, Peter Gärdenfors, David Makinson
- **发表场合与年份：** *Journal of Symbolic Logic*，第 50 卷第 2 期，pp. 510–530，1985
- **标识 / URL：** DOI `10.2307/2274239` · https://doi.org/10.2307/2274239 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 提出了著名的 AGM 信念收缩（contraction）与修订公理体系，通过极大相容子集族的交集定义“部分交收缩（partial meet contraction）”，并证明其满足理论最小变更的表示定理。
- **与 Quine 的关系：** 为从知识库中撤回前提、维持一致性提供形式化理论源头；与 AGM 在演绎闭合集上自动做最小变更不同，Quine 将只增证据日志与确定性 `validity` 传播分离，并在 `out-unresolved` 处强制交由人显式裁决取舍。

### 2. Defeasible Reasoning
- **作者：** John L. Pollock
- **发表场合与年份：** *Cognitive Science*，第 11 卷第 4 期，pp. 481–518，1987
- **标识 / URL：** DOI `10.1207/s15516709cog1104_4` · https://doi.org/10.1207/s15516709cog1104_4 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 区分可废止推理与经典单调演绎，基于“理想推理者在面临反对理由（defeaters）后仍具辩护性（warranted）”构建非单调推理理论与程序原型。
- **与 Quine 的关系：** 直接启发了 Quine 将反对理由（`defeater.raised` / `defeater.resolved`）作为一等实体建模，并令任何未解或被接受的 defeater 非单调地拉低节点置信度。

## 2. 保证案例、消除性论证与 Assurance 2.0

### 3. Eliminative Induction: A Basis for Arguing System Confidence
- **作者：** John B. Goodenough, Charles B. Weinstock, Ari Z. Klein
- **发表场合与年份：** *2013 35th International Conference on Software Engineering (ICSE)*，2013
- **标识 / URL：** DOI `10.1109/icse.2013.6606668` · https://doi.org/10.1109/icse.2013.6606668 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 将消除性归纳（eliminative induction）引入保证案例（assurance cases），主张系统可信度不是单纯靠堆积正面案例提升，而是靠系统性地识别并排除怀疑理由（defeaters）。
- **与 Quine 的关系：** Quine 规定节点达到 `verified` 不仅需要可复现支持证据，还必须存在且通过反例检索（`search.recorded`）或解决全部已提出 `defeater`，正是这一原则的工程落地。

### 4. Assurance 2.0: A Manifesto
- **作者：** Robin Bloomfield, John Rushby
- **发表场合与年份：** 预印本 `arXiv:2004.10474`（v3，2021；v1，2020）
- **标识 / URL：** `arXiv:2004.10474` · https://arxiv.org/abs/2004.10474 · HTML 全文 https://arxiv.org/html/2004.10474v3 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 针对 AI 与快速迭代系统提出 Assurance 2.0 框架：把论证拆成五种标准构件、显式分离环境假设/边条件、结合确认度衡量消除确认偏误，并要求主动搜寻反驳与反向案例（countercases）以实现增量保证。
- **与 Quine 的关系：** 是 Quine“断言—证据—反例检索—defeater”信念模型与增量治理路线的核心方法论来源；后续设计可进一步借鉴其显式“理论/边条件”子断言和判别性确认度检查。

### 5. Incremental Assurance Through Eliminative Argumentation
- **作者：** Simon Diemert, John Goodenough, Jeff Joyce, Charles B. Weinstock
- **发表场合与年份：** *Journal of System Safety*，第 58 卷第 1 期，2023
- **标识 / URL：** DOI `10.56094/jss.v58i1.215` · https://doi.org/10.56094/jss.v58i1.215 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 提出增量保证论证模式，把“当前时点已有证据”与“随现场数据演化而提升置信度/消减残余怀疑的后续计划”结构化融合到同一论证树中。
- **与 Quine 的关系：** 与 Quine 中 `conjecture -> supported -> verified -> fact` 渐进升级以及 `review_after`、`file_sha256` 过期复核模型高度契合。

### 6. Confidence in Assurance 2.0 Cases
- **作者：** Robin Bloomfield, John Rushby
- **发表场合与年份：** *The Practice of Formal Methods (Springer LNCS 14780)*，pp. 1–23，2024；扩展预印本 `arXiv:2409.10665v2`（2025）
- **标识 / URL：** DOI `10.1007/978-3-031-66676-6_1` / `arXiv:2409.10665` · https://arxiv.org/abs/2409.10665 · HTML 全文 https://arxiv.org/html/2409.10665v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 从逻辑可靠性、概率确认度量（如 Keynes、Good 度量对无关证据免疫）、辩证式 defeater 排查与残余疑点四个维度刻画 Assurance 2.0 中不可废止置信度（indefeasible confidence）的评估路径。
- **与 Quine 的关系：** 说明为何不应只用单一主观置信数值，而应像 Quine 那样将结构有效性（`validity`）、证据强弱等级（`confidence`）与人工/委托责任（`delegated`）分维追踪。

## 3. 级联失效、派生时效性与数据溯源

### 7. Provenance in Databases: Why, How, and Where
- **作者：** James Cheney, Laura Chiticariu, Wang-Chiew Tan
- **发表场合与年份：** *Foundations and Trends in Databases*，第 1 卷第 4 期，pp. 379–474，2009
- **标识 / URL：** DOI `10.1561/1900000006` · https://doi.org/10.1561/1900000006 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 系统梳理了数据库查询结果的 Why、How、Where 三类溯源语义，并总结其在置信度计算、视图增量维护与更新传播、调试中的形式化应用。
- **与 Quine 的关系：** 为 Quine 的 `quine why` 追因链路、事件 `causes` 因果链以及局部确定性投影刷新机制提供标准溯源语境。

### 8. Build Systems à la Carte
- **作者：** Andrey Mokhov, Neil Mitchell, Simon Peyton Jones
- **发表场合与年份：** *Proceedings of the ACM on Programming Languages (ICFP)*，2018（期刊扩展版 *JFP*，2020）
- **标识 / URL：** DOI `10.1145/3236774` · https://doi.org/10.1145/3236774 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 用可组合抽象把构建系统分解为调度策略（拓扑、挂起式等）与变更校验策略（构造性追踪、早期截断、哈希校验）两个正交维度并统一对比分析。
- **与 Quine 的关系：** 直接启发了 Quine `projection.sqlite` 的增量游标重建与拓扑 SHA-256 `status_digest` 设计，并合理解释了高扇出依赖图上传递闭包重算的结构性瓶颈（见 `data-model.md`）。

### 9. Fresh Memory, Stale Plans: Derivation Currency for Distributed LLM-Agent Memory
- **Authors（作者）：** Evan Chen, Shiqiang Wang, Christopher G. Brinton
- **发表场合与年份：** 预印本 `arXiv:2609.03340v2`，2026
- **标识 / URL：** `arXiv:2609.03340` · https://arxiv.org/abs/2609.03340 · HTML 全文 https://arxiv.org/html/2609.03340v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 指出即使智能体本地拿到了“最新观察”（observation currency），其继承的执行计划仍可能基于旧输入生成（缺乏 derivation currency）。提出的 PlanFence 在受保护动作前沿显式输入依赖边回溯检查最新输入头并在必要时触发受控重规划。
- **与 Quine 的关系：** 与 Quine 基于显式依赖边界追踪 `state_ts(u) > ack_ts(n)` 从而阻断陈旧计划直接契合；其按保护动作范围局部扫描依赖前沿的思路对 Quine 未来优化跨分支校很有参考价值。

### 10. When Memory Updates but Behavior Does Not: Repairing Implicit Stale Dependencies in Personalized Agent Responses
- **作者：** Haofei Sun, Lin He
- **发表场合与年份：** 预印本 `arXiv:2608.01619v1`，2026
- **标识 / URL：** `arXiv:2608.01619` · https://arxiv.org/abs/2608.01619 · HTML 全文 https://arxiv.org/html/2608.01619v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 针对“存储事实已更新但回复行为仍沿用旧假设”的问题，提出从带时间戳的存储状态反向审计草稿的 StateAuditor，用确定性代码校验唯一引文锚点与时间先后后再触发修复，在 STALE 上取得稳定提升。
- **与 Quine 的关系：** 直接印证了 Quine 两项核心机制的价值：用确定性程序核验原话引用与时间顺序（`QUOTE_NOT_FOUND`、事件 `ts`），以及借助 `why` / `impact` 反向暴露大模型草稿中未明说的隐含失效依赖。

## 4. 大模型智能体信念修订、记忆失效与持久化系统

### 11. MemGPT: Towards LLMs as Operating Systems
- **作者：** Charles Packer, Sarah Wooders, Kevin Lin, Vivian Fang, Shishir G. Patil, Ion Stoica, Joseph E. Gonzalez
- **发表场合与年份：** 预印本 `arXiv:2310.08560v2`，2023/2024
- **标识 / URL：** `arXiv:2310.08560` · https://arxiv.org/abs/2310.08560 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 借鉴操作系统虚拟内存分页机制，通过模型工具调用在上下文工作记忆与外部归档存储之间动态换入换出上下文信息。
- **与 Quine 的关系：** 代表自由文本式外部记忆分页范式，但缺乏真值状态、依赖失效和人工审批；这恰是 Quine 配套提供每层 `<= 10` 行紧凑滚动账本与结构化信念库的动机。

### 12. Belief Revision: The Adaptability of Large Language Models Reasoning
- **作者：** Bryan Wilie, Samuel Cahyawijaya, Etsuko Ishii, Junxian He, Pascale Fung
- **发表场合与年份：** 预印本 `arXiv:2406.19764v2`，2024
- **标识 / URL：** `arXiv:2406.19764` · https://arxiv.org/abs/2406.19764 · HTML 全文 https://arxiv.org/html/2406.19764v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 提出 Belief-R 数据集与 ΔR 评测框架检验 ~30 个语言模型在肯定前件/否定后件补充前提下的可废止修订能力，发现模型在“及时修订新冲突”与“稳住无需修订的旧结论”之间普遍严重失衡，仅靠 CoT 等提示策略难以解决。
- **与 Quine 的关系：** 为 Quine 的架构分工提供关键实证支撑：既然大模型在纯上下文推理中很难平衡信念修订与守恒，就应把依赖传递与状态判定交给确定性符号图引擎计算。

### 13. HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models
- **作者：** Bernal Jiménez Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga, Yu Su
- **发表场合与年份：** *NeurIPS 2024*（`arXiv:2405.14831v3`）
- **标识 / URL：** `arXiv:2405.14831` · https://arxiv.org/abs/2405.14831 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 模仿海马体索引机制，将 LLM 抽取的知识三元组图与 Personalized PageRank 结合，大幅降低多跳长期记忆检索的延迟与开销。
- **与 Quine 的关系：** 展示了图结构在多跳联想中的检索优势，但它解决的是关联召回而非证据反驳、依赖失效或人机确认，与 Quine 形成互补。

### 14. LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory
- **作者：** Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang, Dong Yu
- **发表场合与年份：** *ICLR 2025* / `arXiv:2410.10813v2`（2024）
- **标识 / URL：** `arXiv:2410.10813` · https://arxiv.org/abs/2410.10813 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 构建包含 500 道题的长期多轮对话记忆基准，评测信息抽取、跨会话综合、时间推理、知识更新与拒答（abstention），揭示长会话下现有系统准确率约下降 30%。
- **与 Quine 的关系：** 其“知识更新（knowledge updates）”和“证据缺失时拒答（abstention）”两项能力要求与 Quine 的 `revise_node` 及禁止无据晋升高度对应。

### 15. Zep: A Temporal Knowledge Graph Architecture for Agent Memory
- **作者：** Preston Rasmussen, Pavlo Paliychuk, Travis Beauvais, Jack Ryan, Daniel Chalef
- **发表场合与年份：** 预印本 `arXiv:2501.13956v1`，2025
- **标识 / URL：** `arXiv:2501.13956` · https://arxiv.org/abs/2501.13956 · HTML 全文 https://arxiv.org/html/2501.13956v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 提出以双时态知识图谱引擎 Graphiti 为核心的记忆服务 Zep，在融合对话与业务数据时动态识别冲突并令过时关系边失效，在 DMR 与 LongMemEval 上取得高准确率与低延迟。
- **与 Quine 的关系：** 印证了带失效生命周期的时态边建模价值；区别在于 Zep 依赖外部服务与 LLM 自动构图，而 Quine 坚持零运行时 LLM 依赖、可审阅的本地事件日志与人工闸门控制。

### 16. A-MEM: Agentic Memory for LLM Agents
- **作者：** Wujiang Xu, Zujie Liang, Kai Mei, Hang Gao, Juntao Tan, Yongfeng Zhang
- **发表场合与年份：** *NeurIPS 2025*（`arXiv:2502.12110v11`）
- **标识 / URL：** `arXiv:2502.12110` · https://arxiv.org/abs/2502.12110 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 借鉴卡片盒（Zettelkasten）笔记法让智能体为新记忆建立结构化链接，并在新增记忆时由智能体反向触发历史记忆条目的上下文演化与更新。
- **与 Quine 的关系：** 其“新记忆触发关联历史节点复核”与 Quine 的 `needs_review` 波及机制类似，但 A-MEM 允许智能体自主改写历史属性，Quine 则对工程事实与关键确认设置严格的人工闸门。

### 17. Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory
- **作者：** Prateek Chhikara, Dev Khant, Saket Aryan, Taranjeet Singh, Deshraj Yadav
- **发表场合与年份：** 预印本 `arXiv:2504.19413v1`，2025
- **标识 / URL：** `arXiv:2504.19413` · https://arxiv.org/abs/2504.19413 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 设计面向生产环境的记忆抽取、整合与图表示架构，在 LOCOMO 基准上相比全量上下文大幅降低了 P95 延迟和 token 消耗并提升了问答表现。
- **与 Quine 的关系：** 可作为工业界记忆层基线参考，同时反衬出：若无前置红线校验与可追溯证据约束，自动“整合/覆盖”很容易在无声中丢失关键架构约束。

### 18. Accumulating Context Changes the Beliefs of Language Models
- **作者：** Jiayi Geng, Howard Chen, Ryan Liu, Manoel Horta Ribeiro, Robb Willer, Graham Neubig, Thomas L. Griffiths
- **发表场合与年份：** 预印本 `arXiv:2511.01805v2`，2025
- **标识 / URL：** `arXiv:2511.01805` · https://arxiv.org/abs/2511.01805 · HTML 全文 https://arxiv.org/html/2511.01805v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 在 GPT-5、Claude、Gemini、Grok 等模型上实证发现，无论是多轮辩论说服还是看似中立的长程调研阅读，不断累积的上下文都会在无显式指令下潜移默化地漂移模型的表述立场与工具选择行为。
- **与 Quine 的关系：** 为“为何长周期研发协作不能信任模型上下文内的隐式记忆，必须外置为不可变事件日志和显式根目标/约束表”提供直接实证依据。

### 19. STALE: Can LLM Agents Know When Their Memories Are No Longer Valid?
- **作者：** Hanxiang Chao, Yihan Bai, Rui Sheng, Tianle Li, Yushi Sun
- **发表场合与年份：** 预印本 `arXiv:2605.06527v1`，2026
- **标识 / URL：** `arXiv:2605.06527` · https://arxiv.org/abs/2605.06527 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 聚焦无显式否定的“隐式冲突（Implicit Conflict）”，构建含 400 个场景 / 1,200 条查询的 STALE 基准考察状态识别、前提抵抗（Premise Resistance）与隐式策略迁移，最佳测试模型仅得 55.2%，并提出写入期传播巩固基线 CUPMem。
- **与 Quine 的关系：** 其前提抵抗与隐式迁移评测维度直接对应 Quine 的 `NODE_OUT_UNRESOLVED` 与 `why`/`impact`，并直接启发 `evaluation-plan.md` 中的世界变化注入方案。

### 20. TEPA: Revoking Stale Memories for Conflict-Robust Language Agents
- **作者：** Yan Zhou, Yue Ouyang, Kaiyang Zheng, Suncheng Xiang
- **发表场合与年份：** 预印本 `arXiv:2608.07429v2`，2026
- **标识 / URL：** `arXiv:2608.07429` · https://arxiv.org/abs/2608.07429 · HTML 全文 https://arxiv.org/html/2608.07429v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 刻画了环境反转下仅追加或最后写入优先导致陈旧证据污染提示词（甚至差于无记忆）的现象，提出为记忆条目引入显式生命周期状态与撤销机制，在过滤检索污染的同时保留撤销历史以备审计或复升。
- **与 Quine 的关系：** 与 Quine“只增历史不删改，但用 `validity=out`/`retracted`/`deprecated`/`rejected` 严格隔离活跃状态与历史审计”的工程哲学高度同构。

## 5. 规格驱动开发、ADR 与编码智能体决策漂移

### 21. Ambig-SWE: Interactive Agents to Overcome Underspecificity in Software Engineering
- **作者：** Sanidhya Vijayvargiya, Xuhui Zhou, Akhila Yerukola, Maarten Sap, Graham Neubig
- **发表场合与年份：** *ICLR 2026* / `arXiv:2502.13069v3`（2025/2026）
- **标识 / URL：** `arXiv:2502.13069` · https://arxiv.org/abs/2502.13069 · HTML 全文 https://arxiv.org/html/2502.13069v3 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 基于 SWE-Bench Verified 构造需求欠指定基准 Ambig-SWE，证明当前大模型在发现需求缺失并主动发起澄清方面很脆弱，而一次有针对性的交互澄清即可最高带来 74% 的解决率提升。
- **与 Quine 的关系：** 为对话协议第 14–15 条（拒绝糊弄式确认、拿不准主动追问）以及 `evaluation-plan.md` 中对人机澄清收益的量化设计提供基准参照。

### 22. Rediscovering Architectural Decision Records: How Persistent Design Context Improves LLM Code Generation
- **作者：** Shingo Kitayama
- **发表场合与年份：** TechRxiv 预印本，2026
- **标识 / URL：** DOI `10.36227/techrxiv.177205025.54351571/v2` · https://doi.org/10.36227/techrxiv.177205025.54351571/v2 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 通过多轮 TypeScript 系统研发对照实验比较纯 `CLAUDE.md` 与借助 MCP 的外部 ADR 记忆工具 `sqlew`，发现保留决策理由（rationale）使研发耗时缩短 10.1%–14.6%，并使 LLM 在同条 TDD 规则下自发补充 16–25 个端到端测试（纯规则基线为 0）。
- **与 Quine 的关系：** 是与 Quine 评测主张最接近的受控实验（对应 `evaluation-plan.md` 的 `AGENTS.md + ADR` 强基线）；Quine 进一步补齐了跨节点依赖失效传播、证据可证伪性、模糊确认拦截及无需 MCP 的纯 CLI 协议。

### 23. SWE-Interact: Reimagining SWE Benchmarks as User-Driven Long-Horizon Coding Sessions
- **作者：** Mohit Raghavendra, Anisha Gunjal, Aakash Sabharwal, Yunzhong He
- **发表场合与年份：** 预印本 `arXiv:2606.30573v1`，2026
- **标识 / URL：** `arXiv:2606.30573` · https://arxiv.org/abs/2606.30573 · HTML 全文 https://arxiv.org/html/2606.30573v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 利用用户模拟器构建多轮交互式编码长程评测集，从模糊指令出发渐进披露约束并审查工作区；实测显示顶尖模型在交互设定下的解决率较单轮基准几乎腰斩（约 50% 降至 25%），突出暴露出过早过度改写（over-agentic coding）与遗忘约束问题。
- **与 Quine 的关系：** 直接支撑 `evaluation-plan.md` 采用“脚本化模拟用户”规避单人重复学习效应、测量后续变更撕裂率的评测思路。

### 24. Thinking-in-Bets at Test Time Reduces Sycophantic Revisions in LLM Agents
- **作者：** Nghi D. Q. Bui
- **发表场合与年份：** 预印本 `arXiv:2610.34654v1`，2026
- **标识 / URL：** `arXiv:2610.34654` · https://arxiv.org/abs/2610.34654 · HTML 全文 https://arxiv.org/html/2610.34654v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 指出大模型在面对用户误判指责时常顺从式抛弃已测试通过的正确代码，而要求其在读取反馈前先记录核心断言、核验依据与置信度的“Claim Checklist”能将多轮编码中的无效文件修改降低 38%–60%；附录 D.2 同时提醒应将用户一般抱怨与客观测试结果严格区分。
- **与 Quine 的关系：** 呼应了 `quine apply` 提交前逐项校验来源（`experiment` vs. `human_utterance`）、保留已验证节点及要求 `reopen_reason` 才能推翻已否决项的核心设计。

### 25. Termination Lag: Coding Agents Solve Early but Stop Late
- **作者：** Musa Cim, Burak Topcu, Mahmut Taylan Kandemir
- **发表场合与年份：** 预印本 `arXiv:2611.14960v1`，2026
- **标识 / URL：** `arXiv:2611.14960` · https://arxiv.org/abs/2611.14960 · HTML 全文 https://arxiv.org/html/2611.14960v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 在五个模型与三个 SWE-bench 子集上逐步骤记录补丁测试结果，发现 38%–82% 的成功运行早在首次源码修改时已达成正确解，却平均继续消耗 35%–60% 的额外步数并有 1%–8% 概率最终改坏原本正确的补丁。
- **与 Quine 的关系：** 进一步说明需要显式的目标完成锚点与不变式检查（`quine check` / 证据挂接），防止智能体在达成目标后因无目标探索而破坏既有约束。

## 可复用的评测基准与对照基线项目清单

以下项目与数据集的官方地址或标识均已于 `2026-11-28` 核实，可作为 Quine 实证评测的基准或对照基线：

| 项目 / 数据集 | 主要领域 | 已核实来源 / 标识 | 在 Quine 评估中的用途 |
| --- | --- | --- | --- |
| **SWE-bench / Verified** | 单轮仓库级缺陷修复 | Jimenez 等, ICLR 2024 (`arXiv:2310.06770`, https://github.com/SWE-bench/SWE-bench) | 代码仓库测试环境与基础执行校验器参照 |
| **SWE-Bench Pro** | 长周期多文件企业级任务 | Deng 等, 2025 (`arXiv:2509.16941`) | 复杂多文件长周期研发任务难度基准 |
| **SWE-Interact** | 多轮用户驱动需求演化编码 | Raghavendra 等, 2026 (`arXiv:2606.30573`) | 模拟用户与中途变更注入评测范式参照 |
| **Ambig-SWE** | 欠指定需求交互澄清编码 | Vijayvargiya 等, ICLR 2026 (`arXiv:2502.13069`) | 衡量规则 14–15 下澄清发问触发率 |
| **SWE-chat** | 开源社区真实人机协作会话集 | Baumann 等, 2026 (`arXiv:2604.20779`) | 校准真实打断、纠错与代码留存率基线 |
| **STALE** | 隐式冲突与陈旧依赖响应 | Chao 等, 2026 (`arXiv:2605.06527`) | 世界变化注入后的前提抵抗与失效修复对照 |
| **Belief-R** | 可废止推理 ΔR 信念修订 | Wilie 等, 2024 (`arXiv:2406.19764`) | 基础非单调前提修订能力微基准 |
| **LongMemEval** | 长程多会话时态与知识更新 | Wu 等, ICLR 2025 (`arXiv:2410.10813`, https://github.com/xiaowu0162/LongMemEval) | 知识更新与拒答指标对照 |
| **MADR (`adr/madr`)** | Markdown 架构决策记录模板 | https://github.com/adr/madr | 核心强基线对照组（`AGENTS.md + ADR` 笔记） |
| **sqlew** | 面向编码智能体的 MCP ADR 工具 | Kitayama, TechRxiv 2026 (`10.36227/techrxiv.177205025.54351571/v2`) | 最接近的 ADR 工具基线（MCP ADR vs. Quine CLI） |
| **Zep / Graphiti** | 时态知识图谱记忆层 | `arXiv:2501.13956`, https://github.com/getzep/graphiti | 相邻时态边失效记忆服务对照 |
| **Letta (MemGPT)** | 操作系统式有状态智能体记忆平台 | `arXiv:2310.08560`, https://github.com/letta-ai/letta | 相邻无依赖图分页记忆系统对照 |
| **HippoRAG / A-MEM** | KG-PPR 与卡片盒演化记忆系统 | `arXiv:2405.14831`, https://github.com/OSU-NLP-Group/HippoRAG；`arXiv:2502.12110`, https://github.com/WujiangXu/A-mem | 相邻自主关联记忆系统对照 |

## 待核实线索（未列入正文编号条目）

下列经典工作或二次引用基准在本次核实过程中或受限于出版商付费墙未能直接拉取开放摘要/全文，或尚缺直接获取的一手仓库/论文元数据，故依据规则单列于此：

- **Jon Doyle (1979):** *A truth maintenance system*，*Artificial Intelligence* 12(3):231–272（已通过 Crossref 核实 DOI `10.1016/0004-3702(79)90008-0` 与作者期刊卷期页码；出版商未开放摘要/全文）。
- **Johan de Kleer (1986):** *An assumption-based TMS*，*Artificial Intelligence* 28(2):127–162（已通过 Crossref 核实 DOI `10.1016/0004-3702(86)90080-9` 与卷期页码；出版商未开放摘要/全文）。
- **Phan Minh Dung (1995):** *On the acceptability of arguments and its fundamental role in nonmonotonic reasoning, logic programming and n-person games*，*Artificial Intelligence* 77(2):321–357（已通过 Crossref 核实 DOI `10.1016/0004-3702(94)00041-x`；出版商未开放摘要/全文）。
- **Luc Moreau 等 (2010/2011):** *The Open Provenance Model core specification (v1.1)*，*Future Generation Computer Systems* 27(6):743–756（已通过 Crossref 核实 DOI `10.1016/j.future.2010.07.005`；出版商未开放摘要/全文）。
- **其他待进一步拉取一手文件的线索：** Goal Structuring Notation（Kelly & Weaver 2004 早期研讨会 PDF）、Nygard（2011 博客 *Documenting Architecture Decisions*）、`MemoryAgentBench` 原始数据集发布仓库（见 Pakhomov & Nijkamp `arXiv:2610.09193` 对其冲突解决子集的评测分析）、`SWE-Together`（见 Bui `arXiv:2610.34654` 评测使用）以及 `HorizonBench`（见 Sun & He `arXiv:2608.01619` 评测使用）。
