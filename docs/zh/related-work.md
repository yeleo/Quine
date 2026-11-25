<!-- source-sha256: 618a6294272d2623ff165c987f98be5610475db812df85e9b86cae2771e12377 -->

# 相关项目对比分析 (Related Work)

本文档基于 `2026-11-25` 当日直接抓取并核对的 GitHub API 元数据、PyPI / crates.io 注册表响应、公开文档(`REQ.html`)与各仓库 `README.md` 文本,对 [README.md](../../README.md) 中提到的相关项目以及“Cairn 命名碰撞”代表项目进行对比分析。

> **核实边界与诚实原则:** 以下分析严格以 `2026-11-25` 实际读取到的仓库元数据与 README/公开文档为依据。未曾逐文件阅读的内部源码细节均明确标注为**未验证**,不做猜测或补全。

---

## 1. README 中列出的相关项目

### 1.1 `foghorn`(`https://github.com/sandeep-alluru/foghorn`)

- **它是什么:** `README.md` 致谢中列出的项目;但 `2026-11-25` 实测 `HEAD` 与 `GET` 请求均返回 HTTP `404`。作者 `sandeep-alluru` 的公开仓库列表(含其主页 README)共有 7 个仓库(`cyberguard`、`deepseek-harness-rc`、`ER-CLI`、`grokrc`、`keel-h3-turbo`、`prompt-packs`、`sandeep-alluru`),未见 `foghorn`。PyPI 上的同名包 `foghorn`(`0.7.1`)为一个无关的 DNS 服务器。
- **信念/依赖/置信度/来源建模:** **未验证**(目标仓库不可达 / HTTP `404`)。
- **人在其中的角色:** **未验证**。
- **存储方式:** **未验证**。
- **开源协议与最近活跃时间(`2026-11-25`):** **未验证**(`404`;作者个人主页仓库 `sandeep-alluru/sandeep-alluru` 最近推送时间为 `2026-10-26T04:41:38Z`,`0` stars,无开源协议)。
- **与 Quine 的重叠与本质差异:** 上游仓库 `404`,无法核实。
- **值得 Quine 借鉴的设计:** 无(未验证)。
- **明确不借鉴的设计及原因:** **未验证**;在找到可访问源码前不纳入设计参考。

---

### 1.2 `Crux`(`https://github.com/ardey26/crux`)

- **它是什么:** 自述为 “Agentic knowledge versioning. `git` for what an AI agent believes about the world.” 跨 agent 执行步追踪其读取过的文件、HTTP 端点、环境变量与命令输出快照,并在下游陈旧时发出告警。README 明确标注 `## Status: shelved`。
- **信念/依赖/置信度/来源建模:**
  - 信念按观测对象键(`file` 的 path、`http_endpoint` 的 url、`env_var` 的 key、`shell_output` 的 command)保存状态快照与追踪字段(`exists`、`hash`、`size`、`status_code`、`stdout_hash`、`exit_code`)。
  - 依赖图记录构件间依赖(如 `utils.py` 依赖 `config.json`),支持权重与字段级过滤级联。
  - 失效采用连续浮点衰减:每跳按 `weight * 0.7` 衰减,低于 `0.6` 为 `uncertain`、低于 `0.3` 为 `invalidated`。README 坦承这些衰减常数系人为拍定,且 Hook 自动生成的 `weight=0.9` 边单跳 `0.63` 甚至无法跌破 `0.6` 阈值。
  - 支持历史快照查询(`query_at`)与试探分支(`branch`)。
  - README 之外的 Rust daemon 内部实现细节:**未验证**。
- **人在其中的角色:** 极弱/全自动;主要通过 Python SDK 与 Claude Code Hooks(`SessionStart`、`PreToolUse`、`PostToolUse`)拦截读取和命令。
- **存储方式:** 常驻 Rust 守护进程(`daemon/`),通过 Unix Socket(`/tmp/crux.sock`)与 MessagePack RPC 通信,维护事件日志与信念图(具体落盘格式:**未验证**)。
- **开源协议与最近活跃时间(`2026-11-25`):** GitHub API 返回 `license: null`(未检测到 SPDX 协议;仓库内是否另有协议文本:**未验证**);`3` stars;主语言 `Python`(配 Rust daemon);`pushed_at: 2026-10-28T04:34:37Z`(已搁置)。
- **与 Quine 的重叠与本质差异:** 两者都具备事件日志、依赖图与历史回溯;但 Crux 面向运行时环境易变状态的连续权重衰减追踪,Quine 面向跨会话架构信念、离散认知等级与人机共决门控。
- **值得 Quine 借鉴的具体设计:**
  - **字段级失效过滤:** 仅当上游相关字段变化时触发下游提醒(Quine 在 `needs_review` 中实现了精准判定:仅响应语义/状态变化与置信度降级,不响应置信度升级)。
  - **负向评测诚实度(`MCI` 场景集):** 专门构造误级联(`a3`)、信念抖动(`a4`)与语义等价(`b1`)等反例而非只测正向路径。
- **明确不借鉴的设计及原因:**
  - **拍脑袋连续衰减系数(`0.7` 每跳):** Crux 自述已证明魔法阈值脆弱;Quine 采用离散等级与布尔 `in`/`out` 传播。
  - **Unix Socket 常驻守护进程架构(`/tmp/crux.sock`):** 破坏 Windows 移植性与零常驻、纯标准库 CLI 约束。
  - **每次读文件的 Hook 级新鲜度检查:** 现代编程 agent 已在单会话内阻止读写陈旧文件(这也是 Crux 被作者搁置的原因)。

---

### 1.3 `Hypotree`(`https://github.com/tygryso/hypotree`)

- **它是什么:** 面向自主 agent 研发循环的自修正假设 DAG(“Memory That Forgets”),以 MCP Server(20 个工具,另有 `preset="essential"`)和 Python API 提供,并内置实时 Web 仪表盘(`networkx` + `d3-zoom`)。
- **信念/依赖/置信度/来源建模:**
  - 基于 ATMS(de Kleer 1986)构建假设 DAG:实验失败触发写回上游失效,并整棵下游子树级联变为 `PRUNED`。
  - 支持互斥假设组(`exclusion_group`、`exclusion_closed`):证伪同一互斥组中其余项后,剩余唯一项自动消去确认(`VERIFIED` by elimination),而 `exclusion_closed=False` 则禁止开放集合的误消去。
  - 双时态 `status_history` 支持时间回溯(`at=`),提供反事实弱点排序(`what_would_change_my_mind`)以及区分实测代价与免费推论的推导轨迹(`generate_learning_path`)。
  - README 之外的 Python/SQLite 内部表结构:**未验证**。
- **人在其中的角色:** 可观测与软引导:人通过仪表盘(`hypotree://dashboard`)审查进度并下发 `pin`/`suspend`/`clear` 调度指令(`POST /api/directive`)调整候选优先级,但不能也不伪造证据,决策确认本身不由人逐项审批。
- **存储方式:** 本地 SQLite WAL 模式(存放在 `$XDG_DATA_HOME/mcp_hypotree/...` 或 `%LOCALAPPDATA%\mcp_hypotree\...`,明确要求本地磁盘共享内存)。
- **开源协议与最近活跃时间(`2026-11-25`):** `MIT`;`13` stars;`Python`;`pushed_at: 2026-08-20T18:38:25Z`;版本 `0.6.0`(README 徽章显示 942 项测试)。
- **与 Quine 的重叠与本质差异:** 两者都遵循 ATMS 式依赖修正、前提出错即剪枝子树,并区分封闭互斥选择与开放假设。本质差异在于 Hypotree 面向高吞吐自主实验探索(Thompson Sampling + 租约调度)并以可变 SQLite-WAL 作为真相源,Quine 面向 Git 托管的人机架构协作与人工闸门事件日志。
- **值得 Quine 借鉴的具体设计:**
  - **封闭集合 vs 开放集合语义(`exclusion_closed`):** 对应 Quine 的有限决策选项(`selection=single|multi`)与开放猜想隔离,防止无边界前提下的伪消去证明。
  - **显式区分实测证据与推论及反事实影响(`what_would_change_my_mind`):** 与 Quine 的 `impact --simulate` / `--simulate-option` 及证据来源分层高度契合。
  - **明确标注变更状态的工具清单(`mutating_tool_names`):** 帮助宿主和人分清只读查询与写状态命令边界。
- **明确不借鉴的设计及原因:**
  - **自主 Thompson Sampling 与租约抢占:** 适合自动跑大量实验,不适合人类把关重大架构分歧。
  - **二进制 SQLite-WAL 直接作真相源:** 无法在 Git diff 中直接审计,且网络盘受限;Quine 坚持 JSONL 为唯一真相源、SQLite 为可丢弃重建投影。
  - **`networkx` + Web 仪表盘核心依赖:** 违反核心仅用 Python 标准库的约束。

---

### 1.4 `MnemeBrain Lite`(`https://github.com/mnemebrain/mnemebrain-lite`)

- **它是什么:** AI agent 的开源信念状态引擎,提供 Python `BeliefMemory` API 与 FastAPI HTTP 服务(`0.0.0.0:8000`),主打 Belnap 四值逻辑与显式矛盾保留。
- **信念/依赖/置信度/来源建模:**
  - `Belief` 节点采用 Belnap 四值真值态:`TRUE`、`FALSE`、`BOTH`(同时有支持与攻击证据即矛盾)与 `NEITHER`。
  - `Evidence` 带 `SUPPORTS` / `ATTACKS` 极性与权重;置信度采用对数几率融合再经 sigmoid 映射到 `[0, 1]`。
  - 受 AGM 启发的 `revise()` 与 `retract()` 动态重算受影响信念,`explain()` 输出支持、反驳及已过期证据链;写入时通过向量嵌入相似度合并重复声明(`believe()`)。
  - Kuzu 图数据库结构及 FastAPI 内部代码:**未验证**。
- **人在其中的角色:** 基本为自动化后端及评测引擎(`mnemebrain-benchmark`),README 未设计人工确认闸门。
- **存储方式:** 嵌入式图数据库(Kuzu)加可选 PyTorch / OpenAI 向量嵌入(默认目录 `./mnemebrain_data`)。
- **开源协议与最近活跃时间(`2026-11-25`):** `MIT`;`4` stars;`Python`;`pushed_at: 2026-06-17T17:29:31Z`。
- **与 Quine 的重叠与本质差异:** 两者都将“矛盾”视为一等状态保留(`BOTH` / `contradicts`)而非静默覆写旧陈述,并支持依据回溯与撤销。差异在于 MnemeBrain 依赖向量聚类与连续权重拟合运行时记忆,而 Quine 依赖精确文本事件、离散证据等级、引用校对和决策选项树。
- **值得 Quine 借鉴的具体设计:**
  - **Belnap 四值直觉(`BOTH` vs `NEITHER`):** 保留正反冲突(`ACTIVE_CONFLICT`)和证据空缺状态,不掩盖未解决矛盾。
  - **极性化解释链(`SUPPORTS` / `ATTACKS` / 过期):** 清晰呈现支撑、反驳与失效依据(`card` / `show`)。
- **明确不借鉴的设计及原因:**
  - **基于向量嵌入静默合并表述(`believe()`):** 会模糊精确约束措辞、丧失确定性重放,且引入 `torch`/Kuzu 重依赖。
  - **连续 log-odds 权重分数:** 容易用叠加复述代替真实复现实验,难以向审计者解释具体等级标准。

---

### 1.5 `aelfrice`(`https://github.com/robotrocketscience/aelfrice`)

- **它是什么:** 基于 Hook 的本地编程 agent 记忆工具,从用户日常提示词与提交信息中自动抓取信念入 SQLite,并在每次提示前通过实体索引与 BM25 注入锁定信念和候选记忆。
- **信念/依赖/置信度/来源建模:**
  - 5 类信念(`factual`、`requirement`、`correction`、`preference`、`speculative`),记录来源与贝叶斯置信度分值。
  - 11 种关系边(`TEMPORAL_NEXT`、`DERIVED_FROM`、`RELATES_TO`、`SUPPORTS`、`CITES`、`IMPLEMENTS`、`TESTS`、`CONTRADICTS`、`SUPERSEDES`、`POTENTIALLY_STALE`、`RESOLVES`),通过 Git commit 短语模式(如 `"X supersedes Y"`)或对话采集写入。
  - 支持 `/aelf:lock` 锁定为硬约束、`/aelf:confirm`、`/aelf:promote`、正负情感反馈调分,以及审计 `MEMORY.md`。
  - 贝叶斯更新公式及 SQLite 内部表结构:**未验证**。
- **人在其中的角色:** 被动采集 + 事后整理:正常对话句子和表扬/抱怨可自动改写信念分数,并通过 `/aelf:lock`、`/aelf:review`、`/aelf:promote` 进行人工固化与清理。
- **存储方式:** 本地 SQLite(实体索引 + BM25 检索;默认后台调用本机 `claude` CLI 标注并检查 PyPI 更新)。
- **开源协议与最近活跃时间(`2026-11-25`):** `MIT`;`8` stars;`Python`;`pushed_at: 2026-11-24T21:49:18Z`(近期非常活跃)。
- **与 Quine 的重叠与本质差异:** 两者都坚持无云端本地存储、区分未验证猜想(`speculative`)与锁定真相、支持 `CONTRADICTS`/`SUPERSEDES`/`RESOLVES` 及自检(`/aelf:doctor` vs `quine check`)。本质差异是 `aelfrice` 被动抓取聊天语句并结合情感反馈和贝叶斯调分,而 Quine 严禁静默采集对话并要求显式事件和人工引文门控。
- **值得 Quine 借鉴的具体设计:**
  - **写前敏感凭据/密钥脱敏正则:** 防止 `source.quote` 或摘要意外把 token 写入 Git 追踪的事件日志。
  - **明确区隔未确认猜想与已锁定事实:** 契合 `conjecture` 与人工确认 `decision`/`confirmed` 的分层。
  - **将存储与钩子自检做成一等命令文化:** 与 Quine 的 `check`、`doctor` 一致。
- **明确不借鉴的设计及原因:**
  - **被动刮取自然语言提示词与情感反馈加减分:** 用户一句“太好了”不是可复现实验证据,被动抓取也会向日志注入大量噪音。
  - **默认后台拉起 LLM CLI 与联网版本检查:** 破坏 Quine 核心完全离线、纯标准库与确定性行为边界。

---

### 1.6 `ftl-beliefs`(`https://github.com/benthomasson/ftl-beliefs`)

- **它是什么:** 零外部依赖(Python 3.10+ 标准库)的轻量 CLI 工具,将经典真值维护(ATMS、AGM)落地为适合 LLM agent 工作流的 Markdown 知识库。
- **信念/依赖/置信度/来源建模:**
  - `beliefs.md`(当前信念、来源、前提 `assumes`、依赖与巩固度 entrenchment)与只追加 `nogoods.md`(矛盾记录库)。
  - 6 个核心操作:`add`(ATMS)、`resolve`(AGM 巩固度冲突裁决)、`nogoods`(查矛盾库)、`check-stale`(关键词/否定启发式检出过期)、`check-refs`(核对所引用文件是否存在且一致)、`compact`(受 token 预算约束的摘要)。
  - 显式原则:**标记 `STALE` 而不静默删改**——发现冲突或陈旧时标记待人/agent 核查,不擅自把 `IN` 改为 `OUT`(级联撤销由姊妹仓库 `ftl-reasons` 处理)。
  - README 之外的解析器和评分代码细节:**未验证**。
- **人在其中的角色:** 审校者与仲裁者,借助 `STALE` 标记和 `/beliefs` Skill 工作流参与确认。
- **存储方式:** 人类和 LLM 皆可直接阅读的纯 Markdown(`beliefs.md`、`nogoods.md`),无数据库与服务进程。
- **开源协议与最近活跃时间(`2026-11-25`):** PyPI `0.2.0`(`license_expression: MIT`, `requires_python: >=3.10`);GitHub `benthomasson/ftl-beliefs` API 显示 `license: null`(`2` stars, `Python`, `pushed_at: 2026-03-25T11:25:36Z`, `updated_at: 2026-09-08T20:09:34Z`)。
- **与 Quine 的重叠与本质差异:** 与 Quine 在理念和技术约束上高度相近:同源 Doyle (1979) / de Kleer (1986) / AGM (1985)、纯 Python 标准库、只追加矛盾记录(`nogoods.md` / `contradicts`)、引用校验(`check-refs` vs `QUOTE_NOT_FOUND`)以及“只标不删”原则(`STALE` vs `needs_review` / `NODE_OUT_UNRESOLVED`)。本质差异是 `ftl-beliefs` 以直接编辑 Markdown 主文件为主、依赖数字巩固度,而 Quine 采用只追加 JSONL 事件流 + 可重建 SQLite 索引、细粒度人工闸门校验与多选项决策子树(`under`)。
- **值得 Quine 借鉴的具体设计:**
  - **`check-refs` 源文件引用核对:** 直接呼应 Quine 在 `check` 中新增的仓库内 `source.ref` 引文唯一命中校验(`QUOTE_NOT_FOUND`)。
  - **只标陈旧(`STALE`)不静默回退:** 对应 P1 的 `needs_review` + `node.reaffirmed` 与 P0 的 `NODE_OUT_UNRESOLVED`。
  - **纯标准库 + 轻量化 Skill 分发模式:** 保持核心零依赖与跨工具适配简洁性。
- **明确不借鉴的设计及原因:**
  - **基于关键词重叠和否定词的 `check-stale` 启发式:** 在跨语言、同义改写和架构细节变更时容易误报/漏报。
  - **以可变 Markdown 为唯一底层账本:** 多事件并发更新和因果回溯不如结构化只追加 JSONL 严谨;Quine 改为通过生成只读 `views/*.md` 提供人类可读视图。

---

### 1.7 `dent8`(`https://github.com/xyzzylabs/dent8`)

- **它是什么:** 用 Rust 编写的 “A memory firewall for coding agents”(`dent8-core` / `dent8` CLI),在 agent 与长期记忆之间以权限层级(`human > CI > agent`)、可信签名与哈希链仲裁每一次写入。
- **信念/依赖/置信度/来源建模:**
  - Format v2 只追加事实事件日志(`assert`、`supersede`、`derive`、`retract`),每条事件带权威等级(`high`/`medium`/`low`)、签发密钥授权及 SHA-256 哈希链(支持外部 witness)。
  - **权威仲裁防越权:** 低权威源不能覆盖高权威事实,且校验写入者的**真实**签名权威而非仅看事件自报字段,拦截“权限洗白”。
  - **次生污染传播与次协调矛盾:** 撤销基石事实时,衍生结论在 `verify` 中标记为 tainted;冲突保留为受争议对而非覆盖;TTL/valid-time 控制时效;多独立来源累积“实得巩固度”。
  - Agent 的 `source` 与 `authority` 由部署配置注入而非工具入参,防止模型自行提权。
  - README 与 crates.io 元数据之外的 Rust 源码实现:**未验证**。
- **人在其中的角色:** 最高信任根(`human > CI > agent`)、密钥签发与吊销者,并通过 `dent8 explain`、`dent8 verify` 与只读浏览器界面 `dent8 ui` 审计。
- **存储方式:** 单一契约下支持三种后端:本地文件日志(默认)、嵌入式 SQLite、Postgres;配合 SHA-256 事件哈希链与 `0600` 本地密钥文件。
- **开源协议与最近活跃时间(`2026-11-25`):** GitHub `Apache-2.0`(README 声明 `Apache-2.0 OR MIT`,crates.io `dent8-core` `0.8.0` 为 `Apache-2.0 OR MIT`,总下载 `954` 次);`4` stars;`Rust`;`pushed_at: 2026-07-30T18:43:05Z`。
- **与 Quine 的重叠与本质差异:** 在可信边界和防篡改视角上最接近 Quine:只追加事件流、基石撤回触发下游污染(`derive`/`retract` vs `depends`/`out`/`NODE_OUT_UNRESOLVED`)、保留矛盾对、可重放 `explain` 以及自狗食(`scripts/dogfood-facts.jsonl`)。本质差异是 `dent8` 侧重带本地密钥授权的防火墙/运行时服务,而 Quine 定位在纯标准库 Git 协作工具(明确写清自报 `actor` 需靠代码评审和分支保护兜底)并额外建立了多选项决策树(`option.*` + `under`)。
- **值得 Quine 借鉴的具体设计:**
  - **清醒的信任边界声明与权限外置理念:** 直接塑造了 Quine `Trust model and known limitations` 文档章节对自报 `actor` 伪造风险的坦诚披露。
  - **对抗性攻击面测试清单(`core.tally`):** 显式区分已拦截、仅检测与模型外攻击类别。
  - **在 CI 中自狗食仓库自身不变量(`dogfood`):** Quine 已在 `dogfood/quine-data/` 与 CI 检查步骤中落地。
- **明确不借鉴的设计及原因:**
  - **自管 `0600` 密钥颁发链与外部 Witness 服务器:** 在基于 Git 评审与提交签名的工作流中引入额外密钥运维复杂度。
  - **Postgres / 编译型二进制基础设施:** 违背纯 Python 标准库零依赖原则。

---

### 1.8 `Doorstop`(`https://github.com/doorstop-dev/doorstop`)

- **它是什么:** 成熟的版本控制需求管理工具,将需求、测试用例等文本条目存为目录中的独立 YAML 文件并与代码同库提交。
- **信念/依赖/置信度/来源建模:**
  - 目录即文档、YAML 文件即条目(`REQ001`、`REQ002`...),建立文档层级与跨条目父子追溯链。
  - 在链接上保存上游内容指纹,上游改动时自动将受影响子条目标记为**待复核 / suspect**(`review` / `clear`),直到人工审阅清除(自 `REQ.html` 可见第 3/4 章的变更控制、基准版本与开发者追溯;源码内部 YAML 字段与指纹计算细节:**未验证**)。
  - **不**建模认知置信度分级(`conjecture`/`supported`/`verified`)、反驳证据或决策多方案分支。
- **人在其中的角色:** 核心编写者、审校者与批准者,将每条需求变更绑定到版本控制下的开发者身份。
- **存储方式:** 每条目一个 YAML 文件直接存于 VCS(Git 等)目录中;支持导出 HTML / Markdown 报告(`REQ.html` 内置 MathJax 渲染)。
- **开源协议与最近活跃时间(`2026-11-25`):** README 与仓库声明 `LGPLv3`(GitHub API 返回 `NOASSERTION`);`701` stars;`Python`;`pushed_at: 2026-11-07T13:03:54Z`。
- **与 Quine 的重叠与本质差异:** Doorstop 的可疑链接(`suspect` / `review` / `clear`)直接启发了 Quine 的 `needs_review` 与 `node.reaffirmed`。本质差异是 Doorstop 管静态确定性需求条目(YAML 文件),不处理探索期假设、证伪实验或冲突认知,而 Quine 专注于人机围绕事实和猜想持续迭代、演进判断的过程。
- **值得 Quine 借鉴的具体设计:**
  - **上游指纹变脏即触发复核、人工确认方清除(`needs_review` + `node.reaffirmed`):** 精准对应 `state_ts(u) > ack_ts(n)` 机制。
  - **面向人读的静态发布视图:** 对应 Quine 在仓库中生成并维护 `views/tree.md`、`views/cards.md`。
- **明确不借鉴的设计及原因:**
  - **每条目一个可变 YAML 文件 + 强制 PyYAML 依赖:** 原地覆盖 YAML 丢失跨条目因果序,且引入非标准库解析风险(如 YAML 1.1 布尔值陷阱)。
  - **缺乏认知状态与分支选项模型:** 无法支撑“猜想→证据→多选项→翻案回退”推演。

---

### 1.9 `Archgate`(`https://github.com/archgate/cli`)

- **它是什么:** 将架构决策记录(ADR)转化为可执行仓库检查规则(`.archgate/adrs/*.md` + `.rules.ts`),接入 pre-commit 钩子、CI 与主流 AI 编程编辑器。
- **信念/依赖/置信度/来源建模:**
  - 第一层为带 YAML frontmatter 的 Markdown ADR 文档,记录决策结论、原因及允许/禁止边界。
  - 第二层为配套 `.rules.ts` 自动化脚本,`archgate check` 扫描仓库并在违规时返回退出码 `1`。
  - 不建模前提依赖图、假设验证过程或上游事实坍塌时的级联失效。
  - README 之外的编辑器插件与规则执行器内部代码:**未验证**。
- **人在其中的角色:** 编写并审批 ADR 与规则脚本,通过提交钩子和 CI 阻断违规合入。
- **存储方式:** 仓库内 `.archgate/adrs/` 目录下的 Markdown 与 TypeScript 文件。
- **开源协议与最近活跃时间(`2026-11-25`):** `Apache-2.0`;`75` stars;`TypeScript`(提供 npm、pip `0.61.0` 等多语言分发包装);`pushed_at: 2026-11-25T07:29:05Z`。
- **与 Quine 的重叠与本质差异:** 两者都让决策离开聊天框进入代码库并由 CI 退出码门禁,且均引导 AI 在动手改码前先读架构规则。差异在于 Archgate 偏“执行层静态检查”(ADR 是否被代码结构遵守),Quine 偏“认知层因果维护”(决策为何成立、备选如何、依赖哪些可证伪前提)。
- **值得 Quine 借鉴的具体设计:**
  - **CI 门禁化退出码检查:** 在 `.github/workflows/ci.yml` 中运行 `quine --root dogfood check`,防止悬空失效节点合入。
  - **轻量 AI 适配规则(“动手前先查决策”):** 直接体现在 `adapters/AGENTS.md` 与 `adapters/antigravity/skills/quine/SKILL.md`。
- **明确不借鉴的设计及原因:**
  - **内嵌 TypeScript/Node 规则运行环境:** 会为 Quine 引入庞大外部运行时依赖,偏离纯标准库定位。

---

## 2. “Cairn”命名碰撞专项调研(`2026-11-25`)

在确定改名为 **Quine**(发行包 `quine-belief`)前,对历史上曾考察的命名 **Cairn**(`cairn`)进行了 PyPI 与 GitHub 检索,发现以下实质性撞车:

| 项目 / 包 | 类型 / 语言 | 协议 | 活跃状态(`2026-11-25`) | 核心模型与存储 | 与 Quine 的对比与启发 |
|---|---|---|---|---|---|
| [`PyPI: cairn`](https://pypi.org/project/cairn/) | PyPI 包(`0.2.3`) | 未知(摘要未列出) | 已占用 | 版本管理实用工具(与信念管理无关) | 包名已被占,无法直接注册。 |
| [`MSUHydrogeology/cairn`](https://github.com/MSUHydrogeology/cairn) | 科研软件工程协作方法(`Python 3.12+`) | `MIT`(代码) + `CC BY 4.0`(文档) + `CC BY-ND 4.0`(徽标) | `39` stars,`pushed_at: 2026-11-23T20:25:59Z`,有 Zenodo DOI | `AGENTS.md`、书面提案、独立评审、代码旁保留决策与不确定性记录 | 与 Quine 在人审文化与“显式保留不确定性”上高度共鸣;定位上是方法论与模板库而非真值维护图引擎。 |
| [`Arshdeep-Yadav/Cairn`](https://github.com/Arshdeep-Yadav/Cairn) | MCP Server + Web 工作区(`TypeScript`) | `MIT` | `2` stars,`pushed_at: 2026-11-24T18:50:39Z` | Obsidian 风格 Markdown + YAML + 内存图索引 + SSE 界面 + 密钥脱敏 + 登录鉴权 | 在敏感信息自动脱敏与决策/风险视图上有参考价值;技术栈为带鉴权 HTTP 服务,与 Quine 轻量化 CLI 路线不同。 |
| [`YUNGC0DE/git-cairn`](https://github.com/YUNGC0DE/git-cairn) | Git 提交尾注记忆工具(`Go`) | `MIT` | `2` stars,`pushed_at: 2026-08-08T22:21:02Z` | 随提交调用本地 `claude`/`cursor-agent`,生成 `rejected`、`invariant` 与 `Cairn-Confidence` 提交 trailer | **双通道验证器启发:** 生成摘要模型与只读 diff 核验模型分离(输出 `supported`/`contradicted`/`unverifiable`);依赖 LLM Hook 而非显式事件日志。 |
| [`ZalOZKAN/Cairn`](https://github.com/ZalOZKAN/Cairn) | 本地决策记忆 CLI(`Python 3.10+`) | `MIT` | `0` stars,`pushed_at: 2026-11-12T13:11:36Z` | `.cairn/` 目录 + SQLite,支持时间衰减排序、失效/替代保留及被拒方案记录 | 同样保留已失效历史与被拒方案;采用时间衰减排序而非强制依赖传播。 |

**结论:** 不仅 PyPI 名称 `cairn` 已被占用,GitHub 上也已有至少 4 个名称高度重合、均主打 “Cairn + AI coding agent 决策记忆” 的开源仓库。同时,`MSUHydrogeology/cairn` 的人审与不确定性保留文化、`YUNGC0DE/git-cairn` 的“写者与 diff 核验者分离”设计尤为亮眼。(以上项目 README 与 API 之外的源码实现均**未验证**。)

---

## 3. 按优先级排序的可借鉴设计清单

1. **[P0 — v0.2 已落地] 基于上游变更指纹的 `needs_review` 与人工 `node.reaffirmed`(`Doorstop`、`ftl-beliefs`)**
   - 仅当上游语义状态变动或置信度降级(`state_ts(u) > ack_ts(n)`)时标记直接下游待复核,绝不静默删改。
2. **[P0 — v0.2 已落地] 仓内自狗食与 CI 健康门禁(`dent8`、`Archgate`)**
   - 在 `dogfood/quine-data/` 维护 Quine 自身架构信念并在 CI 中执行 `quine --root dogfood check`。
3. **[P0 — v0.2 已落地] 清晰的自我声明信任边界与仓内引文核对(`dent8`、`ftl-beliefs`)**
   - 文档如实写明自述 `actor` 防呆不防伪,并用 `QUOTE_NOT_FOUND` 校对相对路径引用。
4. **[P1 — v0.2 已落地] 封闭选项集与排他失效传播(`Hypotree`)**
   - 通过 `selection=single|multi`、`chosen`/`reserved`/`rejected`、`reopen_reason` 与 `under` 子树实装结构化决策回溯。
5. **[P1 — 建议下一步] 独立的 Diff 核验通道校验 AI 证据宣称(`YUNGC0DE/git-cairn`)**
   - 让独立只读核验代理对比代码变更与引文证据,降低同一对话上下文自我背书风险。
6. **[P2 — 建议下一步] `source.quote` 与备注写前敏感凭据脱敏检查(`aelfrice`、`Arshdeep-Yadav/Cairn`)**
   - 在 `append` 前对疑似密钥、令牌模式告警或拒写,降低提交到 Git 历史后的泄露风险。
7. **[P2 — 后续迭代] 误级联、震荡与权限洗白对抗基准(`Crux`、`dent8`)**
   - 在 `bench/` 与测试集中加入等价改写零级联、并发反复切换选项、低可信伪装测试类场景。
8. **[P3 — 长期观察] 决策节点与外部可运行校验脚本的轻量关联(`Archgate`)**
   - 允许为特定 `decision` 关联外部只读校验命令引用,同时保持核心不绑死任何特定语言运行时。
