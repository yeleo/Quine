<!-- source-sha256: cf01293b2f62f23a69ed95562f44b22fa16e85578c8b167eb43058e32468c93d -->
# Quine 相关文献与基准调研

本调研整理了与 **Quine**（`quine-belief`）相关的 26 篇一手核实文献，覆盖六个主题：信念修订基础、保证案例（Assurance 2.0）、级联失效与溯源、大模型智能体记忆失效治理、AI 编码智能体规格与决策漂移，以及动态 Agent Harness 组合模型。全部编号条目均于 `2026-11-28` 通过 Crossref、OpenAlex、arXiv Export API 或 arXiv HTML 全文完成直接核实，并如实标注每条总结的阅读依据（全文 / 仅摘要）。

## 1. 信念修订与可废止推理基础

### 1. On the Logic of Theory Change: Partial Meet Contraction and Revision Functions
- **作者：** Carlos E. Alchourrón, Peter Gärdenfors, David Makinson
- **发表场合与年份：** *Journal of Symbolic Logic*，第 50 卷第 2 期，pp. 510–530，1985
- **标识 / URL：** DOI `10.2307/2274239` · https://doi.org/10.2307/2274239 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 提出了著名的 AGM 信念收缩（contraction）与修订形式化公理体系，通过极大相容子集定义“部分交收缩（partial meet contraction）”及理论修订函数。
- **与 Quine 的关系：** `docs/zh/related-work.md` 明确记录的理论源头之一。与 AGM 在演绎闭合命题集上自动做最小代价修订不同，Quine 将只增证据日志与确定性 `validity` 传播分离，并在 `out-unresolved` 处交由人显式裁决取舍。

### 2. Defeasible Reasoning
- **作者：** John L. Pollock
- **发表场合与年份：** *Cognitive Science*，第 11 卷第 4 期，pp. 481–518，1987
- **标识 / URL：** DOI `10.1207/s15516709cog1104_4` · https://doi.org/10.1207/s15516709cog1104_4 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 将哲学上的可废止推理（defeasible reasoning）与 AI 非单调推理联系起来，基于人类理性推理架构提出在经历反对理由（defeaters）挑战后仍具辩护性（warranted）的命题判定模型。
- **与 Quine 的关系：** 在概念上与 Quine 将反对理由（`defeater.raised` / `defeater.resolved`）显式建模、并令未解或成立的 `defeater` 阻止 `verified` 的非单调规则相关。

## 2. 保证案例、消除性论证与 Assurance 2.0

### 3. Eliminative Induction: A Basis for Arguing System Confidence
- **作者：** John B. Goodenough, Charles B. Weinstock, Ari Z. Klein
- **发表场合与年份：** *2013 35th International Conference on Software Engineering (ICSE)*，2013
- **标识 / URL：** DOI `10.1109/icse.2013.6606668` · https://doi.org/10.1109/icse.2013.6606668 （访问日期：`2026-11-28`，摘要经 OpenAlex 核实）
- **概括（`依据：仅摘要`）：** 指出保证案例虽提供安全/关键属性的结构化论证，但缺乏衡量结论置信度的公认依据，为此将消除性归纳（eliminative induction）引入保证案例的置信度论证基础。
- **与 Quine 的关系：** 与 Quine 要求 `verified` 不仅具备可复现支持证据、还须伴随主动反例检索（`search.recorded`）或已解决全部 `defeater` 的设计原则在概念上相对应。

### 4. Assurance 2.0: A Manifesto
- **作者：** Robin Bloomfield, John Rushby
- **发表场合与年份：** 预印本 `arXiv:2004.10474`（v3，2021；v1，2020）
- **标识 / URL：** `arXiv:2004.10474` · https://arxiv.org/abs/2004.10474 · HTML 全文 https://arxiv.org/html/2004.10474v3 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 针对 ML/AI 驱动与快速迭代系统提出 Assurance 2.0：将论证分为五种标准 CAE 构建块（`evidence incorporation`、`calculation`、`decomposition`、`substitution`、`concretion`），显式分离边条件/假设、要求主动搜寻反驳与反向案例（countercases）以支持持续增量保证。
- **与 Quine 的关系：** 与 Quine“断言—证据—反例检索—defeater”信念模型及将依赖前提（`depends`）与断言分离的做法具有清晰的结构对照；后续可进一步比对其显式边条件子断言与判别性确认度检查。

### 5. Incremental Assurance Through Eliminative Argumentation
- **作者：** Simon Diemert, John Goodenough, Jeff Joyce, Charles Weinstock
- **发表场合与年份：** *Journal of System Safety*，第 58 卷第 1 期，2023
- **标识 / URL：** DOI `10.56094/jss.v58i1.215` · https://doi.org/10.56094/jss.v58i1.215 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 提出增量保证论证模式，把“当前时点已有证据”与“随现场数据抵达而提升或削弱论证有效性的演进过程”结合进同一持续论证框架。
- **与 Quine 的关系：** 与 Quine 中 `conjecture -> supported -> verified -> fact` 渐进状态演化以及 `review_after`、`file_sha256` 过期复核机制相对应。

### 6. Confidence in Assurance 2.0 Cases
- **作者：** Robin Bloomfield, John Rushby
- **发表场合与年份：** *The Practice of Formal Methods (Springer LNCS 14780)*，pp. 1–23，2024；修订预印本 `arXiv:2409.10665v2`（2025 年 8 月）
- **标识 / URL：** DOI `10.1007/978-3-031-66676-6_1` / `arXiv:2409.10665` · https://arxiv.org/abs/2409.10665 · HTML 全文 https://arxiv.org/html/2409.10665v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 从**四个明确视角**探讨如何建立不可废止置信度（indefeasible confidence）：**逻辑可靠性（`logical soundness`，首要视角）**、**概率评估（`probabilistic assessment`）**（考察保守贝叶斯推理 CBI、贝叶斯网络 BBN、Dempster-Shafer/Jøsang 意见三角及 Keynes、Good 确认度衡量）、**辩证审查（`dialectical examination`）**（将疑点精细化为 `defeater`）以及**残余风险评估（`residual risks`）**。值得注意的是，`v2` 中新增的 **`Note (August 2025)`** 明确说明作者已提出顾及论证“形状”的新概率评估方法，并**撤回了对全文原有 `"product"` 与 `"sum of doubts"` 概率传播规则的通用推荐**。
- **与 Quine 的关系：** 与 Quine 将结构有效性（`validity`）、非数值化证据等级（`confidence`）与人工/委托责任（`delegated`）分维追踪、而不采用简化的乘积或怀疑加和标量汇聚概率的设计思路相契合。

## 3. 级联失效、派生时效性与数据溯源

### 7. Provenance in Databases: Why, How, and Where
- **作者：** James Cheney, Laura Chiticariu, Wang-Chiew Tan
- **发表场合与年份：** *Foundations and Trends in Databases*，第 1 卷第 4 期，pp. 379–474，2009
- **标识 / URL：** DOI `10.1561/1900000006` · https://doi.org/10.1561/1900000006 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 综述数据库查询结果的三类主流溯源语义（`why`、`how`、`where`），分析三者关系及其在置信度计算、视图增量维护与更新传播、调试中的作用。
- **与 Quine 的关系：** 与 Quine 的 `quine why` 追因链路、事件 `causes` 因果链以及确定性 SQLite 视图传播（`status_digest`）具有直接的概念相关性。

### 8. Build Systems à la Carte
- **作者：** Andrey Mokhov, Neil Mitchell, Simon Peyton Jones
- **发表场合与年份：** *Proceedings of the ACM on Programming Languages (ICFP)*，2018
- **标识 / URL：** DOI `10.1145/3236774` · https://doi.org/10.1145/3236774 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 从构建顺序/调度策略与轨迹校验策略两个正交维度剖析构建系统，给出可执行、可组合的统一比较框架。
- **与 Quine 的关系：** 与 Quine `projection.sqlite` 的增量游标重建与拓扑 SHA-256 `status_digest` 传播算法相关，也对应了高扇出依赖图上传递闭包（`dirty_closure`）重算开销的结构性特征（见 `data-model.md`）。

### 9. Fresh Memory, Stale Plans: Derivation Currency for Distributed LLM-Agent Memory
- **作者：** Evan Chen, Shiqiang Wang, Christopher G. Brinton
- **发表场合与年份：** 预印本 `arXiv:2609.03340v2`，2026
- **标识 / URL：** `arXiv:2609.03340` · https://arxiv.org/abs/2609.03340 · HTML 全文 https://arxiv.org/html/2609.03340v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 区分“观察时效性（observation currency，本地拷贝是否最新）”与“派生时效性（derivation currency，计划生成所依据的输入版本是否依然有效）”。所提 PlanFence 在受保护动作前沿沿显式输入依赖边回溯核对各自最新输入头，使移交冲突检出率从 `0/30` 提至 `30/30`，同时将动作延迟控制在 `143–237 ms`。
- **与 Quine 的关系：** 与 Quine 提交前执行 `quine check`/`quine apply` 校验及 `needs_review` 传播（`state_ts(u) > ack_ts(n)`）密切相关；其按动作前沿局部扫描依赖的思路可作分布式扩展对照。

### 10. When Memory Updates but Behavior Does Not: Repairing Implicit Stale Dependencies in Personalized Agent Responses
- **作者：** Haofei Sun, Lin He
- **发表场合与年份：** 预印本 `arXiv:2608.01619v1`，2026
- **标识 / URL：** `arXiv:2608.01619` · https://arxiv.org/abs/2608.01619 · HTML 全文 https://arxiv.org/html/2608.01619v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 剖析记忆已更新但生成行为仍隐含依赖旧前提的“隐式策略适应（IPA）鸿沟”，提出从带时间戳存储状态反向审计草稿的 StateAuditor，用确定性程序将每处引文唯一锚定到单条记录并校验时间戳新旧后再修复输出（在 STALE 上严格单query 指标 `.736` 对 `.686`）。
- **与 Quine 的关系：** 与 Quine 的两项核心检查密切相关：确定性程序核验唯一引文锚点与时间先后（`QUOTE_NOT_FOUND`、事件 `ts`），以及通过 `why` / `impact` 反向暴露未明说的失效上游依赖（`out-unresolved`）。

## 4. 大模型智能体信念修订、记忆失效与持久化系统

### 11. MemGPT: Towards LLMs as Operating Systems
- **作者：** Charles Packer, Sarah Wooders, Kevin Lin, Vivian Fang, Shishir G. Patil, Ion Stoica, Joseph E. Gonzalez
- **发表场合与年份：** 预印本 `arXiv:2310.08560v2`，2023/2024
- **标识 / URL：** `arXiv:2310.08560` · https://arxiv.org/abs/2310.08560 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 借鉴操作系统虚拟内存分页思想，通过函数调用在有界工作记忆与外部归档存储之间动态换入换出上下文以支撑长文档分析与多轮聊天。
- **与 Quine 的关系：** 代表自由文本式外部记忆分页范式，但未建模真值置信等级、依赖失效与人工确认闸门，与 Quine 的 `<= 10` 行滚动账本及结构化事件日志形成对照。

### 12. Belief Revision: The Adaptability of Large Language Models Reasoning
- **作者：** Bryan Wilie, Samuel Cahyawijaya, Etsuko Ishii, Junxian He, Pascale Fung
- **发表场合与年份：** 预印本 `arXiv:2406.19764v2`，2024
- **标识 / URL：** `arXiv:2406.19764` · https://arxiv.org/abs/2406.19764 · HTML 全文 https://arxiv.org/html/2406.19764v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 构建 Belief-R 数据集与 `ΔR` 评测框架检验约 `30` 个大语言模型在肯定前件/否定后件新增前提下的信念修订能力，发现模型在“及时推翻受冲突旧推论”与“保留不受影响推论”间面临显著权衡且仅靠提示策略难以解决，论文建议结合确定性符号求解器。
- **与 Quine 的关系：** 其实验结论与 Quine 把依赖传播与 `validity`/`confidence`/`needs_review` 判定交给确定性符号图引擎而非纯靠 LLM 上下文保持的设计分工相一致。

### 13. HippoRAG: Neurobiologically Inspired Long-Term Memory for Large Language Models
- **作者：** Bernal Jiménez Gutiérrez, Yiheng Shu, Yu Gu, Michihiro Yasunaga, Yu Su
- **发表场合与年份：** *NeurIPS 2024*（`arXiv:2405.14831v3`）
- **标识 / URL：** `arXiv:2405.14831` · https://arxiv.org/abs/2405.14831 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 借鉴海马体索引理论，结合 LLM 三元组抽取与 Personalized PageRank 进行单步多跳联想记忆检索，在多跳问答上取得最高 20% 提升且显著降低迭代检索开销。
- **与 Quine 的关系：** 聚焦图结构多跳联想召回，与 Quine 关注的证据强弱分级、`defeater` 反驳、失效传播及人工确认治理形成机制互补。

### 14. LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory
- **作者：** Di Wu, Hongwei Wang, Wenhao Yu, Yuwei Zhang, Kai-Wei Chang, Dong Yu
- **发表场合与年份：** *ICLR 2025* / `arXiv:2410.10813v2`（2024）
- **标识 / URL：** `arXiv:2410.10813` · https://arxiv.org/abs/2410.10813 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 构建包含 500 题的可扩展长期对话基准，评估信息抽取、跨会话推理、时间推理、知识更新（knowledge updates）与拒答（abstention），揭示长会话下约 30% 准确率下降。
- **与 Quine 的关系：** 其“知识更新”和“拒答”评测维度与 Quine 的 `revise_node` 演进及禁止无据晋升/不确定降级为猜想或问题节点的规则相对应。

### 15. Zep: A Temporal Knowledge Graph Architecture for Agent Memory
- **作者：** Preston Rasmussen, Pavlo Paliychuk, Travis Beauvais, Jack Ryan, Daniel Chalef
- **发表场合与年份：** 预印本 `arXiv:2501.13956v1`，2025
- **标识 / URL：** `arXiv:2501.13956` · https://arxiv.org/abs/2501.13956 · HTML 全文 https://arxiv.org/html/2501.13956v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 提出以时态感知知识图谱引擎 Graphiti 为核心的记忆服务 Zep，动态融合非结构化对话与结构化业务数据并随时间令过时边失效，在 DMR（`94.8%` 对 `93.4%`）与 LongMemEval（准确率提升最高 `18.5%`、延迟降低 `90%`）上显著优于基线。
- **与 Quine 的关系：** 与带失效生命周期的时态边建模相关；区别在于 Zep 依赖外部服务与 LLM 自动构图，而 Quine 面向单仓库工程治理，坚持零运行时 LLM 依赖、人工确认闸门与确定性 JSONL 日志重放。

### 16. A-MEM: Agentic Memory for LLM Agents
- **作者：** Wujiang Xu, Zujie Liang, Kai Mei, Hang Gao, Juntao Tan, Yongfeng Zhang
- **发表场合与年份：** *NeurIPS 2025*（`arXiv:2502.12110v11`）
- **标识 / URL：** `arXiv:2502.12110` · https://arxiv.org/abs/2502.12110 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 依据卡片盒（Zettelkasten）笔记原理让智能体动态建立链接，并在加入新记忆时触发关联历史记忆条目属性与表征的上下文演化。
- **与 Quine 的关系：** 其“新记忆触发关联历史节点更新”与 Quine 的 `needs_review` 波及机制相似，但 A-MEM 由智能体自主演化历史属性，而 Quine 对事实落地、问题关闭与决策选项设置严格人工确认闸门。

### 17. Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory
- **作者：** Prateek Chhikara, Dev Khant, Saket Aryan, Taranjeet Singh, Deshraj Yadav
- **发表场合与年份：** 预印本 `arXiv:2504.19413v1`，2025
- **标识 / URL：** `arXiv:2504.19413` · https://arxiv.org/abs/2504.19413 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 设计可扩展的记忆抽取、整合与图谱记忆架构，在 LOCOMO 基准上相比 OpenAI 基线提升 26% 相对得分，同时比全量上下文降低 91% P95 延迟并节省 90% 以上 token 开销。
- **与 Quine 的关系：** 面向延迟/token 优化的自动记忆整合对照基线，反衬出在架构约束治理场景下保留只增原话溯源与人工闸门校验的重要性。

### 18. Accumulating Context Changes the Beliefs of Language Models
- **作者：** Jiayi Geng, Howard Chen, Ryan Liu, Manoel Horta Ribeiro, Robb Willer, Graham Neubig, Thomas L. Griffiths
- **发表场合与年份：** 预印本 `arXiv:2511.01805v2`，2025
- **标识 / URL：** `arXiv:2511.01805` · https://arxiv.org/abs/2511.01805 · HTML 全文 https://arxiv.org/html/2511.01805v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 在 `GPT-5`（10 轮后信念偏移 `54.7%`）、`Grok 4`（阅读对立文本后偏移 `27.2%`）、`Claude-4-Sonnet` 与 `Gemini-2.5-Pro` 上实证发现，无论是交互对话还是阅读文本累积上下文，都会在无显式介入下悄然改变模型陈述信念与工具选择行为。
- **与 Quine 的关系：** 与 Quine 把根目标、事实约束与决策选项外置进不可变人工闸门日志（`quine-data/`）、而不依赖长程上下文隐式记忆稳定性这一设计决策直接相关。

### 19. STALE: Can LLM Agents Know When Their Memories Are No Longer Valid?
- **作者：** Hanxiang Chao, Yihan Bai, Rui Sheng, Tianle Li, Yushi Sun
- **发表场合与年份：** 预印本 `arXiv:2605.06527v1`，2026
- **标识 / URL：** `arXiv:2605.06527` · https://arxiv.org/abs/2605.06527 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 聚焦无显式否定的“隐式冲突（Implicit Conflict）”，提出含 400 个场景 / 1,200 条查询的 STALE 基准测试 State Resolution、Premise Resistance 与 Implicit Policy Adaptation，最优评测模型总准确率仅 55.2%，并给出写入期传播巩固基线 CUPMem。
- **与 Quine 的关系：** 与 Quine 的 `NODE_OUT_UNRESOLVED`、`why`/`impact` 检查直接相关，其 Premise Resistance 与 Implicit Policy Adaptation 评测思想也可用于 `evaluation-plan.md` 的世界变化注入实验设计。

### 20. TEPA: Revoking Stale Memories for Conflict-Robust Language Agents
- **作者：** Yan Zhou, Yue Ouyang, Kaiyang Zheng, Suncheng Xiang
- **发表场合与年份：** 预印本 `arXiv:2608.07429v2`，2026
- **标识 / URL：** `arXiv:2608.07429` · https://arxiv.org/abs/2608.07429 · HTML 全文 https://arxiv.org/html/2608.07429v2 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 刻画了环境反转下仅追加和最后写入优先记忆因陈旧条目污染提示词而差于无记忆的现象（受控漂移得分 `0.210` 对无记忆 `0.309`，TEPA 达 `0.950`），提出显式可撤销有效性状态，在屏蔽失效前例的同时保留撤销记录供审计和试验证实后复升。
- **与 Quine 的关系：** 与 Quine“只增事件历史供审计，同时通过 `validity=out`/`retracted`/`deprecated`/`rejected` 严格过滤活跃状态”的机制高度同构。

## 5. 规格驱动开发、ADR 与编码智能体决策漂移

### 21. Ambig-SWE: Interactive Agents to Overcome Underspecificity in Software Engineering
- **Authors（作者）：** Sanidhya Vijayvargiya, Xuhui Zhou, Akhila Yerukola, Maarten Sap, Graham Neubig
- **发表场合与年份：** *ICLR 2026* / `arXiv:2502.13069v3`（2025/2026）
- **标识 / URL：** `arXiv:2502.13069` · https://arxiv.org/abs/2502.13069 · HTML 全文 https://arxiv.org/html/2502.13069v3 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 基于 SWE-Bench Verified 构造欠指定评测集 Ambig-SWE，证明模型难以主动分辨需求是否欠指定，但一旦围绕缺失信息与人有效澄清，解决率最高可提升 74%。
- **与 Quine 的关系：** 与 Quine 对话协议规则 14–23（拒绝模糊确认、复述核验、`kind=question` 未决问题建模及 `OPEN_QUESTION_BLOCKS` 显式暴露缺口）以及澄清发问收益评估直接相关。

### 22. Rediscovering Architectural Decision Records: How Persistent Design Context Improves LLM Code Generation
- **作者：** Shingo Kitayama
- **发表场合与年份：** TechRxiv 预印本，2026
- **标识 / URL：** DOI `10.36227/techrxiv.177205025.54351571/v2` · https://doi.org/10.36227/techrxiv.177205025.54351571/v2 （访问日期：`2026-11-28`）
- **概括（`依据：仅摘要`）：** 围绕“多轮研发中设计意图跨会话退化”问题，将架构决策记录（ADR）改造为面向大模型的外部设计记忆工具 `sqlew`（通过 MCP 接入）并与常规 `CLAUDE.md` 对比研究。
- **与 Quine 的关系：** 与 `evaluation-plan.md` 中 `AGENTS.md + ADR` 强基线设定相近的实证参考；Quine 进一步补齐了依赖失效传播、可证伪事实验证、不确定/未决问题门禁以及无需 MCP 的纯 CLI 工作流。

### 23. SWE-Interact: Reimagining SWE Benchmarks as User-Driven Long-Horizon Coding Sessions
- **作者：** Mohit Raghavendra, Anisha Gunjal, Aakash Sabharwal, Yunzhong He
- **发表场合与年份：** 预印本 `arXiv:2606.30573v1`，2026
- **标识 / URL：** `arXiv:2606.30573` · https://arxiv.org/abs/2606.30573 · HTML 全文 https://arxiv.org/html/2606.30573v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 构建由用户模拟器驱动的多轮交互编码长程评测环境（初始需求模糊、渐进补充约束与修订反馈），实测主流前沿模型多轮解决率相对单轮基准近乎腰斩（约 `50%` 降至 `25%`），并暴露过度自主改写（over-agentic coding）与遗忘约束问题。
- **与 Quine 的关系：** 与 `evaluation-plan.md` 采用“脚本化模拟用户”规避单人重复学习效应、测量多轮需求变动返工的评测范式设计高度一致。

### 24. Thinking-in-Bets at Test Time Reduces Sycophantic Revisions in LLM Agents
- **作者：** Nghi D. Q. Bui
- **发表场合与年份：** 预印本 `arXiv:2610.34654v1`，2026
- **标识 / URL：** `arXiv:2610.34654` · https://arxiv.org/abs/2610.34654 · HTML 全文 https://arxiv.org/html/2610.34654v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 揭示模型遇用户误判指责时会盲目推翻已通过测试的代码，而单纯要求强硬则漏改真缺陷；要求智能体在读取反馈前先记录主张、支持检查与置信度的 Claim Checklist，可在错误抱怨后大幅减少不必要文件改动并几乎消除补丁评审假反转（如 SWE-Together `28.41% -> 0.00%`、SWE-Interact `13.20% -> 0.00%`）。第 D.2 节举例说明了此前无据抱怨会如何渗入后续记录。
- **与 Quine 的关系：** 与 `quine apply` 提交前复核、严格区分测试实证（`experiment`）与口头证言（`testimony` 的 `basis`/`certainty`），以及推翻已否决选项须带 `reopen_reason` 等约束高度相关。

### 25. Termination Lag: Coding Agents Solve Early but Stop Late
- **作者：** Musa Cim, Burak Topcu, Mahmut Taylan Kandemir
- **发表场合与年份：** 预印本 `arXiv:2611.14960v1`，2026
- **标识 / URL：** `arXiv:2611.14960` · https://arxiv.org/abs/2611.14960 · HTML 全文 https://arxiv.org/html/2611.14960v1 （访问日期：`2026-11-28`）
- **概括（`依据：全文（arXiv HTML）`）：** 追踪五个模型、两套框架与三个 SWE-bench 子集上的全部中间补丁，发现 `38%–82%` 的成功运行早在首次源码修改时已通过测试，但随后仍继续消耗中位数 `35%–37%`（`Qwen3-Coder`）乃至 `54%–60%`（`Laguna-XS.2`）的步数用于验证与探索，且有 `1%–8%` 最终破坏了原本正确的补丁；结论主张把“何时首次达标”与“结束前能否保住正确性”分开评测。
- **与 Quine 的关系：** 与多步会话中需区分“阶段性检查是否曾满足”与“最终提交前确认不变式是否仍然完好”（如 `quine check` 不变式检验）这一评测视角相关。

## 6. 动态 Agent Harness 组件组合机制

### 26. A Programming Paradigm for Spatiotemporal Composability
- **作者：** Yifan Shi, Wei Zhang, Tianyi Cui
- **发表场合与年份：** 预印本 `arXiv:2608.25512v1`（`2026-08-26`，DeepSeek Harness 官网标注为 Cordis 论文）
- **标识 / URL：** `arXiv:2608.25512` · https://arxiv.org/abs/2608.25512 （注：于 `2026-11-28` 访问 `https://arxiv.org/html/2608.25512v1` 返回 `404`）
- **概括（`依据：仅摘要`）：** 面向插件系统与自演化 Agent Harness 的动态组合难题，从“时间可组合性”（通过可逆效应保存逆操作并在移除组件时彻底撤销副作用）与“空间可组合性”（通过响应式协同效应依上下文变化声明式激活/停用组件依赖）两个正交维度建立统一上下文演算，并在支持效应追踪、协同效应解析与热模块替换的元框架 **Cordis** 中加以实现。
- **与 Quine 的关系：** 与 `adapters/deepseek-harness/` 对应的 **DeepSeek Harness (`dsh`)** 底层插件架构相关；因 `dsh` 同时官方提供纯文本 `AGENTS.md` 与 `.dsh/skills/<name>/SKILL.md` 加载机制，Quine 选择以跨宿主纯文本方式集成，而不绑定 Cordis TypeScript 插件包或运行时热更新机制。

## 可复用的评测基准与对照基线项目清单

以下项目与数据集的官方地址或标识均已于 `2026-11-28` 核实，可作为 Quine 实证评测的基准或对照基线：

| Project / 数据集 | 主要领域 | 已核实来源 / 标识 | 在 Quine 评估中的用途 |
| --- | --- | --- | --- |
| **SWE-bench / Verified** | 单轮仓库级缺陷修复 | Jimenez 等, ICLR 2024 (`arXiv:2310.06770`, https://github.com/SWE-bench/SWE-bench) | 代码仓库测试环境与基础执行校验器参照 |
| **SWE-Bench Pro** | 长周期多文件企业级任务 | Deng 等, 2025 (`arXiv:2509.16941`) | 复杂多文件长周期研发任务难度基准 |
| **SWE-Interact** | 多轮用户驱动需求演化编码 | Raghavendra 等, 2026 (`arXiv:2606.30573`) | 模拟用户与中途变更注入评测范式参照 |
| **Ambig-SWE** | 欠指定需求交互澄清编码 | Vijayvargiya 等, ICLR 2026 (`arXiv:2502.13069`) | 衡量规则 14–23 下澄清发问触发率 |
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
- **其他待进一步拉取一手文件的线索：** Goal Structuring Notation（Kelly & Weaver 2004 早期研讨会 PDF）、Nygard（2011 博客 *Documenting Architecture Decisions*）、`MemoryAgentBench` 原始数据集发布仓库（见 Zhou 等 `arXiv:2608.07429` 评测分析）、`SWE-Together`（见 Bui `arXiv:2610.34654` 评测使用）以及 `HorizonBench`（见 Sun & He `arXiv:2608.01619` 评测使用）。
