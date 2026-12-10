<!-- source-sha256: 4a36468c2d80f354899402fd46bf0f92fe2e7b012ab7aca49c844bdadbc28596 -->
# 更新日志（Changelog）

本项目的所有重要变更均记录于此文件（中文版与英文版 [CHANGELOG.md](CHANGELOG.md) 保持内容对等，由 `tools/check_docs_parity.py` 校验 SHA-256 同步状态）。

## [Unreleased]

### 新增
- **Windows PowerShell 5.1 编写 `quine-ops/1` 文件指南（`docs/{en,zh}/cli.md`）：** 新增专门小节，说明 Windows PowerShell 5.1 处理中文引号与管道时的编码陷阱（默认 `us-ascii` 的 `$OutputEncoding`、`Out-File` 的 UTF-16LE、`Set-Content -Encoding UTF8` 的 BOM 及双引号内全角引号解析问题），并给出两种实测可用的无 BOM UTF-8 写法（设置 UTF-8 后单引号 `@' ... '@ | quine apply` 经 `stdin` 直传，以及用 Python `encoding="utf-8"` 写 `--file`）。
- **扩展复查规则 `D31` 设计文档（`docs/{en,zh}/design-review-rule.md`、`tools/check_docs_parity.py`）——仅设计文档，尚未实现：** 记录了计划在 `0.6.0` 之后实现的 `node.ai_reviewed` 方案（`ai_ack_ts` 与 `review_state` 物理隔离于人工 `ack_ts`、`delegated` 与现行人工闸门）、含建边确认基线与 `visited` 有环终止保障的重放期前向因果传播规则、对 `dogfood` 库的实测影响分析（前向建边后因果模型下存量积压为 `0`，朴素时间戳下仅 3 个引导节点受影响）、`check`/`pack`/`tree` 输出调整、4 个备选方案取舍及 5 项分步实现与验收标准（对纯改日期及纯清委托两处边界明确标为待作者决定）。当前运行时行为完全保持不变。
- **为 `quine pack` 增加活跃猜想（Active Conjectures）段落（`src/quine_belief/core/pack.py`、`docs/{en,zh}/cli.md`、`tests/test_t8_pack.py`）：** 新增 `7. 活跃猜想` / `7. Active Conjectures` 段落与顶层 JSON 字段 `active_conjectures`，按自然编号顺序列出所有未废弃、`validity == "in"` 且未被推翻的 `conjecture` 节点（含 ID、置信度、标记、陈述、`falsifier` 证伪条件与来源）；避免与 `referenced_nodes` 重复列出，同时继续扫描其陈述与证伪条件中的未列名节点引用。顺延编号 `8. 被推翻的假设` 与 `9. 引用节点`，更新 `--max-chars` 裁剪优先级（`referenced_nodes -> active_conjectures -> conclusions -> ...`，零静默丢失并显式计数），并同步更新 `dogfood` 文档示例与回归测试。

### 变更
- **在 `dogfood` 中拆分 `F1` 为 `F1` + `D32`、否决 `D17->depends->F1` 并链接确认 `D31->depends->G1`（`dogfood/quine-data/events/2026-12.jsonl`、`dogfood/ops/0010-f1-split-d32-edges.json`、`dogfood/quine-data/views/{tree,cards}.md`、`tools/rebuild_dogfood.py`、`tests/test_t4_dogfood.py`、`tests/test_t10.py`、`docs/{en,zh}/cli.md`）：** 通过 `quine apply --commit --expect-digest` 写入经作者确认的四项变更：修订 `F1` 仅保留观察部分（`AI 单次推理能处理的上下文有上限，但远大于人一次能同时关注的量。`，并在 `reason` 中注明来源仅为转述、无实测）、拆出新决策 `D32`（`项目大到超出单次上下文时，用索引分片保证全量检查不遗漏。`）、否决 `D17->depends->F1`（保留两端节点），并以 `derivation` 提议后确认 `D31->depends->G1`。归档 `0010-f1-split-d32-edges.json`，重新生成 `dogfood` Markdown 视图，在 `tools/rebuild_dogfood.py` 注册 `0010-`，同步更新 `docs/{en,zh}/cli.md` 文档示例数字（`61` 节点、`30` 边、`148` 已提交事件、`0` 错误、`65` 警告：`UNRESOLVED_EDGE` `1 -> 0`、`QUOTE_REUSED` `4 -> 5`）及回归测试。
- **在 `main` 上重新实测更新安装与五分钟上手文档（`docs/{en,zh}/install.md`）：** 新增第 4 节记录基于 `main`（`ee642c4`）的 `0.5.0` 实测状态，涵盖 Windows 干净 `venv` + `pip install .`、可编辑 `pip install -e .`、`pip install git+https://github.com/yeleo/Quine`、`-S -I` 隔离 `doctor` 与五分钟上手完整流程，以及 WSL `-S -I` 通过结果；同时对 WSL `venv`（缺 `python3.14-venv`）与 PyPI（`pip install quine-belief`）明确标为未验证。
- **将测试里硬编码的 `dogfood` 计数改为实时日志推导（`tests/test_t4_apply.py`、`tests/test_t4_dogfood.py`、`tests/test_t10.py`、`tests/test_t12.py`）：** 将 `next-id decision`、`UNRESOLVED_EDGE`、`applied_ops_files`、`nodes`/`edges`/`total_events`、`questions` 计数及 `test_t10_2` 各类别警告期望值改为直接从 `dogfood` 实时日志与 CLI 状态推导，同时保留精确的 `QUOTE_REUSED == 4` 与 `--now` 基线校验，并修正 `tests/test_t12.py` 遍历 `dogfood/quine-data/events` 而非不存在的 `dogfood/events`。
- **在 `dogfood` 中记录新复查规则 `D31` 并完成 4 条待定边裁决（`dogfood/quine-data/events/2026-12.jsonl`、`dogfood/ops/0008-d31-review-rule.json`、`dogfood/ops/0009-resolve-four-edges.json`、`dogfood/quine-data/views/{tree,cards}.md`、`tools/rebuild_dogfood.py`、`tests/test_t4_dogfood.py`、`tests/test_t8_pack.py`、`tests/test_t10.py`、`docs/{en,zh}/cli.md`）：** 通过 `quine apply --commit --expect-digest` 写入新决策 `D31`（规定上游有任何变动包括变得更可靠时由 AI 先逐条复查直接与间接受影响条目，仅结论可能改或拿不准时找人；计划 0.6.0 后实现，暂不修订 `D17`）及 4 条边裁决（`C8->supports->G5`、`D26->depends->G2`、`D27->depends->G2` 置为 `confirmed`，`D30->depends->F13` 置为 `rejected`，仅留 `D17->depends->F1` 保持 `investigating`），归档 `0008-` 与 `0009-` ops 文件并重新生成视图；在 `tools/rebuild_dogfood.py` 注册（离线重建 `total_events=140` / 库内提交 `143`、`60` 节点、`29` 边、`0` 错误、`65` 警告：`UNRESOLVED_EDGE` `5 -> 1`、`QUOTE_REUSED` `3 -> 4`），并同步更新回归测试与中英文文档示例。
- **在 `dogfood` 中正式弃用过期节点 `F11`（`dogfood/quine-data/events/2026-12.jsonl`、`dogfood/ops/0007-deprecate-f11.json`、`dogfood/quine-data/views/{tree,cards}.md`、`tools/rebuild_dogfood.py`、`tests/test_t4_dogfood.py`、`docs/{en,zh}/cli.md`）：** 通过 `quine apply --commit --expect-digest` 写入弃用事件以标注早期空仓事实 `F11` 已由 `F12` 取代，归档 `dogfood/ops/0007-deprecate-f11.json` 并重新生成 `dogfood` Markdown 视图；在 `tools/rebuild_dogfood.py` 注册 `0007-`，同步更新 `tests/test_t4_dogfood.py`（离线重建 `total_events: 135` / 库内提交 `138`、`F11` `validity="out"` 且 `deprecated=true`）与 `docs/{en,zh}/cli.md` 文档示例统计数字（`events=138`、`conclusions 0/12`、`65 item(s) total`；`quine check` 0 错误、68 警告且 `REVIEW_DUE` 为 0）。

### 修复
- **兼容用户输入 JSON 的 UTF-8 BOM 头（`src/quine_belief/cli/main.py`、`src/quine_belief/core/{events,check,store}.py`、`tools/scan_privacy.py`、`tests/test_t12.py`）：** 在 `quine apply`（`--file` 与 `stdin`）、`quine append`（`--file`、`stdin` 与 `parse_event_input`）、`quine check --transcript`、`quine-data/config.json`（`load_config`）以及 `tools/scan_privacy.py --patterns` 中兼容去除可选的开头 UTF-8 BOM（`\ufeff`），同时严格保持 `quine-data/events/*.jsonl` 事件日志的无 BOM 纯 UTF-8 读写格式不变。
- **安装文档改进（`docs/{en,zh}/install.md`）：** 在第 1 节补充创建与激活虚拟环境步骤（含 Debian/Ubuntu/WSL 缺少 `python3-venv` 时的安装说明），并将第 3 节 `-S -I` 隔离运行命令改写为通过 `-c` 显式注入 `'src'`，不再依赖会被 `-I` 忽略的 `PYTHONPATH`。
- **关键报错补充可执行“下一步”提示（`src/quine_belief/i18n/{en,zh}.py`）：** 在不回显引文原文且保持 `--json` 的 `code` 字段不变的前提下，为 `CONFIRMATION_REQUIRED`（列出 `readback` + `quote` 或选项直答时 `same_as_quote: true`，并指向 `quine ops-example`）、通用 `HUMAN_GATE_VIOLATION`（先向人复述并取得原话再补 `quote` 与 `source.confirmation`）、`DIGEST_MISMATCH`（说明操作或状态已变更，请不带 `--commit` 重跑预览取新摘要并重新确认）与 `NODE_NOT_FOUND`（提示用 `quine tree` / `quine questions` / `quine next-id <kind>` 查询编号）补齐中英文指引。
- **补充 `quine ops-schema` 的 `source.confirmation` 结构说明（`src/quine_belief/core/apply.py`、`src/quine_belief/cli/output.py`）：** 为 `source_schema` 补充中英双语解释（明确列出 `quote`、`readback`、`same_as_quote`、`first_reaction`、`rounds` 的含义与可选值），并在人类可读输出中也渲染 `source.confirmation` 各字段说明。
- **README 补充五分钟上手入口（`README.md`、`README.zh-CN.md`）：** 新增“五分钟上手 / Five-minute quickstart”链接清单，指向 `install.md`、`cli.md`、`dialogue-examples.md`，并明确说明 `quine ops-example` 与 `quine ops-schema` 是编写操作文件的起点。
- **修复默认 actor 提示多余双花括号（`src/quine_belief/i18n/{en,zh}.py`）：** 移除 `apply.actor_default_notice` 中多余的转义双花括号 `{{...}}`，使无格式化参数调用时中英文均正常输出 `{"type":"ai","id":"unspecified"}`。
- **支持 `quine ops-example` 默认起步示例中文输出并注明 `--help` 仅英文（`src/quine_belief/core/apply.py`、`src/quine_belief/cli/main.py`、`docs/{en,zh}/cli.md`）：** 为 `get_ops_example` 增加 `lang` 参数，使默认 5 步起步流程示例在 `--lang zh` 下输出中文演示文本（20 个单操作示例保持英文，且中英文第 5 步 `resolve_edge` 均改用独立 `quote` 与 `readback` 而不使用 `same_as_quote: true`）；同时在 `docs/{en,zh}/cli.md` 注明命令行 `--help` 帮助页目前仅提供英文。
- **补充 `HEARSAY_ONLY` 警告处置说明（`docs/{en,zh}/cli.md`）：** 说明 `WARN [HEARSAY_ONLY]` 的触发含义、无 `ERROR` 时不影响 `quine check` 返回退出码 `0`，以及如何通过 `add_evidence`（`result="supports"`）补充可核验证据（`document`/`observation`/`experiment`）或非 `told_by` 证言（`observed_firsthand`）来消除该警告。
- **精确放行 GitHub 网页合并提交者系统 noreply 地址（`tools/privacy_patterns.generic.json`、`tests/test_t8_privacy_regression.py`）：** 在 `GEN01` 白名单 `email_allowlist` 中精确添加 `main` 合并提交 `efa3066` 所用的单个 GitHub 系统 noreply 提交者邮箱（不放宽 `email_suffix_allowlist`，不按域名或任意 noreply 放行；`patterns_file_sha256` 由 `27d28b9c755e5e381c3a815352d1504e86a2207ca0e0b7f4ac988bf0c46974a2` 变更为 `33f6a2eee4006e3635257f16da5e7d09b9796a4cb2974fb6e043634eb45a8e7d`），并补充提交元数据回归测试。
- **在 `test_t10` 的 dogfood 检查中固定 `--now` 时间基线（`tests/test_t10.py`）：** 在 `test_t10_2_dogfood_quote_reused_real_clusters` 中为 `quine check` 固定传入 `--now "2026-12-04T00:00:00Z"`，避免日历推进后触发 `REVIEW_DUE` 导致预期警告总数 `68` 随日期漂移。
- **跳过已废弃节点的 `REVIEW_DUE` 警告（`src/quine_belief/core/check.py`、`docs/{en,zh}/{cli,data-model}.md`、`tests/test_sandbox_and_check.py`）：** 更新 `quine check`，使仅对未废弃且 `review_after < now` 的节点发出 `WARN [REVIEW_DUE]`（与 `quine pack` 保持一致），同步中英文文档并补充回归测试（验证已废弃过期节点不触发 `REVIEW_DUE`，未废弃过期节点仍正常触发）。
- **补齐 `decision` 节点 `node.revised`（`statement` / `scope`）人工闸门：** 扩展写入时校验（`src/quine_belief/core/validate.py`、`src/quine_belief/core/apply.py`），使通过 `quine apply` 或 `quine append` 修订已有 `decision` 节点的 `statement` 或 `scope` 受到人工闸门约束（须提供带非空 `quote` 与 `confirmation` 的 `human_utterance`、`delegated` 或 `conversation_summary`；拒绝 `derivation`/`evidence`/空原话并在报错中指明具体受约束字段及下一步参考 `quine ops-example`），同时保持仅改 `reason`/`revisit_if`/`review_after`/`note`、其他节点类型及旧日志重放兼容不变。同步更新规则 10/17、`docs/{en,zh}/data-model.md`、`quine pack` 新会话须知（`docs/{en,zh}/cli.md`）与回归测试（`tests/test_t10.py`）。
- **收紧 `source.ref` 相对文件路径判定（`src/quine_belief/core/sandbox.py`、`src/quine_belief/core/derive.py`）：** 改进 `is_repo_relative_ref`，不再把任何含 `.`/`/`/`\` 的普通文本一概视作路径；对版本串、缩写、普通斜杠词与含空格语句（如 `v0.4.2`、`T2.P0`、`e.g`、`N/A`、`and/or`、`TCP/IP`、`Mr.Smith`、`1.` 及带空格整句）不再误报 `QUOTE_NOT_FOUND`，同时保留仓库内已存在常规文件、白名单扩展名缺失文件（`missing.md`、`notes/missing.md`）、`./`/`../` 前缀及首段为根下真实目录的路径（`docs/missing`）检测，并持续严格拦截越界与绝对路径读取/回显。
- **扩展 `QUOTE_REUSED` 覆盖至 `node.created` 等非闸门确认事件（`src/quine_belief/core/derive.py`、`src/quine_belief/i18n/{en,zh}.py`）：** 将所有带 `source.confirmation` 的事件纳入 `confirmation_quote_uses` 记账，同时按图结构合并同一 `subject` 上 `causes` 命中相同空白规范化 `confirmation.quote` 已记账前置事件的 `evidence.added`（避免单次 `assert_fact` 重复计数，同时保持 `>= 3 条事件且 >= 2 个不同 subject` 阈值不变）。将 `warn.quote_reused` 文案改为中性措辞（`事件` / `events`），使 `dogfood` 中既有多节点共用确认（`D25`–`D27` 与 `G5`/`D21`/`D23`/`F10`）自然暴露（`QUOTE_REUSED` `1 -> 3`，总警告 `66 -> 68`），未改动任何历史事件；同步更新 `docs/{en,zh}/{cli,data-model}.md` 与回归测试（`tests/test_t4_dogfood.py`、`tests/test_t10.py`）。

## [0.5.0] - 2026-12-03

### 新增
- **`quine pack`（`--now`、`--format md|json`、`--max-chars N`）：** 严格只读、确定性的新会话上下文恢复包命令，直接从事件日志读取而不读系统时钟，也不写入 `events/`、`.cache/`、`views/` 或 `telemetry/`。仅输出项目目录基名（绝不输出完整本机路径），并对排序后的事件日志文件计算 `events_sha256`；输出涵盖 `0. 新会话须知`、`1. 头部概览`（含统计基准时间说明及需用 `quine check --verbose` 查看的历史来源警告条数）、`2. 目标`、`3. 有效决策`、`4. 未决问题`、`5. 待办`（按严重度分级排序，待确认边最多展开 10 条并附 `unresolved_edges_summary` 汇总）、`6. 结论卡`（仅限已验证或已有支撑的 `fact` 节点）、`7. 被推翻的假设`（避免括号与来源方括号嵌套），以及 `8. 引用节点`（为各层提及但未出现在任意已列层中的节点，按图状态真实输出 `ID 一句话陈述 (kind, validity)` 简短引用，如 `Q1.why_it_matters` 引用的 `C8` 与 `D30->depends->F13` 理由引用的 `Q2`）。指定 `--max-chars N` 时保持 JSON 合法可解析，并按 `引用节点 -> 结论卡 -> 被推翻的假设 -> 待办（UNRESOLVED_EDGE，再非阻塞 WARN/派生待办，最后 ERROR） -> 有效决策（普通决策，再含冲突/需复核/阻塞标记的决策） -> 未决问题 -> 目标` 顺序从尾部向前裁剪，绝不裁剪须知与头部（低于最小可用预算时报 `PACK_BUDGET_TOO_SMALL`）。
- **仓库通用隐私扫描器（`tools/scan_privacy.py`）与回归测试（`tests/test_t8_privacy_regression.py`）：** 支持基于通用规则文件 `tools/privacy_patterns.generic.json`（及可选未入库的本地自定义规则文件）扫描 git 提交历史元数据、附注标签对象、历史对象与工作树受跟踪文件，仅输出脱敏计数与命中位置而不回显敏感原文，并配套工作树隐私回归测试。
- **CLI `--version` 参数：** 在 `src/quine_belief/cli/main.py` 新增顶层 `--version` 参数（读取 `__version__` 输出 `quine <版本>` 并以退出码 `0` 退出，无需子命令），补充 `tests/test_p0.py` 单测并同步 `docs/{en,zh}/cli.md`。
- **中文更新日志与双语平价校验（`CHANGELOG.zh-CN.md`）：** 新增与英文 `CHANGELOG.md` 内容对等的中文更新日志 `CHANGELOG.zh-CN.md`，并在 `tools/check_docs_parity.py` 注册 `("CHANGELOG.md", "CHANGELOG.zh-CN.md")` 纳入 CI 平价校验。

### 变更与实测注记
- **文档本机路径清理（`docs/{en,zh}/trust-model-transcripts.md`）：** 将文档示例中的本机用户目录路径替换为 `%USERPROFILE%` 占位符；既有附注标签 `v0.4.2` 与 `v0.4.3` 的历史快照仍保留当时旧版文档中的路径，未重写 git 历史（已作为事实 `F13` 记入 `dogfood`）。
- **`dogfood` 边处置与 `QUOTE_REUSED` 真实反馈（`dogfood/ops/0005-t8-f13-q2-d30.json`、`dogfood/ops/0006-t9-edge-triage.json`）：** 记录隐私扫描事实 `F13`、回答并关闭 `Q2`（`answer_node=F13`）、经 `quine apply` 修订 `D30`，并首次由作者确认处置全部 17 条历史 `proposed` 边（`12` 条确认、`4` 条否决并另提 `C8->supports->G5`、`D26->depends->G2`、`D27->depends->G2`、`D30->depends->F13` 共 4 条待确认改连边、`1` 条 `D17->depends->F1` 置为 `investigating`）。全批 17 条人工闸门事件按作者实话复述共用同一句原话（`"没啥问题  按照推荐来"`），如设计预期触发 1 条 `WARN [QUOTE_REUSED]`（涉及 `17` 条事件 / `17` 个不同 `subject`），日志原样保留该触发状态而未为消警拆分引文或放宽规则。
- **单次冷启动试验观察与局限说明：** 在一次非受控的冷启动试验中，无先验对话上下文的 AI 仅凭 `quine pack` 输出即准确复述了项目状态（仅此单次、人工判读，不得记为“已验证有效”）；已知局限在于 `quine pack` 恢复的是项目信念与决策状态，而非当前正在执行的临时任务。
- **版本号升级与测试去硬编码：** 将 `pyproject.toml`、`src/quine_belief/__init__.py` 与 `tools/rebuild_dogfood.py` 升级至 `0.5.0`；移除 `tests/test_p0.py` 中的硬编码版本断言（改为动态对比 `pyproject.toml`），并移除 `tests/test_t8_pack.py` 中硬编码的 `as_of` 与 `unresolved_edges_summary` 计数（改为从 `dogfood` 事件日志动态推导）。

## [0.4.3] - 2026-12-02

### 修复与变更
- **Windows CI UTF-8 标准流修复与 `v0.4.2` 后整合：** 历史标签 `v0.4.2` 仍指向 `f6534c1` 保持不动（该提交在 GitHub Actions Run `46592190476` 的非 UTF-8 控制台代码页环境下于 `windows-latest` Python `3.12`/`3.13`/`3.14` 失败）。后续提交在 `tools/check_docs_parity.py` 与 `tools/rebuild_dogfood.py` 修复了 UTF-8 `stdout`/`stderr` 重配置（附回归测试 `test_t7_5_docs_parity_utf8_stdio_under_cp1252`），使 `0.4.3` 成为 Ubuntu 与 Windows（Python `3.12`–`3.15`）全矩阵通过的首个发布点，同时包含 `0.4.2` 引入的 T7 修正（`dogfood` 来源还原、`docs/examples/` 人类引文去节点编号、对话协议规则 24 与 `quine check --transcript`）。
- **CI 工作流与安装验证文档：** 升级 `.github/workflows/ci.yml` 中的 GitHub Actions 步骤（`actions/checkout@v7`、`actions/setup-python@v7`），在 `dogfood` 记入推送后 GitHub 提交实证事实 `F12`（`dogfood/ops/0004-post-push-fact.json`），并在 `docs/{en,zh}/install.md` 记录全新克隆与 `pip install git+https://github.com/yeleo/Quine` 实测结果。
- **版本号更新：** 在 `pyproject.toml`、`src/quine_belief/__init__.py`、`tests/test_p0.py` 与 `tools/rebuild_dogfood.py` 将包版本升至 `0.4.3`。

## [0.4.2] - 2026-12-01

### 新增
- **对话协议规则 24 与 `AGENTS` 边界提示：** 在 `docs/{en,zh}/dialogue-protocol.md` 新增规则 24（所有动手工作由 AI 执行，不让人类运行命令、改文件或点设置；先穷尽 AI 方案再说明原因请求唯一必需的人工登录/双因素/凭据；绝不索要令牌或密码），并同步更新 `adapters/src/agents_snippet.md`（`12` 行，满足 `<= 12` 行上限）及 `adapters/` 下全部 12 个生成文件。
- **可选对话记录核验（`quine check --transcript FILE`）与宿主存储调研（`docs/{en,zh}/trust-model-transcripts.md`）：**
  - 严格基于官方文档、上游仓库与只读本机观察，调研 Antigravity、Claude Code、OpenAI Codex 与 DeepSeek Harness（`dsh`）的本地对话记录存储行为（未核实项明确标注）。
  - 实现可重复传入的 `quine check --transcript FILE`，支持规范化 JSONL（`role` 为 `user|assistant|system`，含字符串或分段列表格式的 `text`/`content`），核查所有 `actor.type="ai"` 且 `source.kind="human_utterance"` 事件的 `source.quote` 与 `confirmation.quote`（空白规范化后）是否出现在 `role="user"` 消息中，未命中时按聚合报告 `WARN [QUOTE_NOT_IN_TRANSCRIPT]`（仅输出事件 ID 与数量，绝不回显引文或对话原文；未传 `--transcript` 时默认行为不变），并记录 `dogfood` 适用范围限制。
- **`dogfood` 目标/决策（`G6`、`D29`）与保留 T5.5 审计轨迹（`D30`、`Q2`）：** 新增 `dogfood/ops/0003-t7-nodes.json` 记录经作者确认的 `G6`、`D29` 及待确认边 `D29->depends->G6`；将 T5.5 Hydrogen 自行写入条目重编号为 `D30` 与 `Q2`，标明 `source={"kind":"derivation","ref":"authored by Hydrogen in T5.5; not reviewed by author"}`。
- **测试（`tests/test_t4_dogfood.py`、`tests/test_t7_rules_and_transcripts.py`）：** 补充 T7 `dogfood` 来源校验、示例人类引文禁含节点编号（同时允许真实日志含编号）、规则 24/适配器/`README` 检查，以及 `--transcript` 命中/漏检/分段列表/零回显/默认行为一致测试。

### 变更
- **`dogfood` 来源还原（`dogfood/ops/0001-t4-nodes.json`、`dogfood/ops/0002-t5-nodes.json`、`tools/rebuild_dogfood.py`）：** 将 `G5`、`D21`、`D23`、`F10` 及 `F10` 遗留证言 `ev-f10-legacy-t4` 上未获授权的 `same_as_quote=true` 替换为真实确认原话 `AUTHOR_CONFIRMATION_A` 与逐条复述；还原 `D25`–`D27`（`human_utterance` + `same_as_quote=true` + 分条列出 3 个问题的 `readback`）、`D28` 与 `Q1`（`derivation`，`ref="T5 task book relayed by author (2026-11-28)"`）及 `F11`（`conversation_summary`，`ref="quine-bootstrap-2026-11-28"`，修正 `note` 与 `review_after="2026-12-05"` 并保留实时 GitHub 实验证据）；更新 `docs/{en,zh}/data-model.md` 与规则 17，明确一条回复同时确认多项时 `readback` 须逐项列明；对无引文的 `derivation`/`evidence` 事件跳过 `QUOTE_NOT_FOUND` 检查（`check.py`）。
- **对话示例（`docs/examples/01..09.{en,zh}.json`、`docs/{en,zh}/dialogue-examples.md`）：** 将全部 18 个示例文件中人类 `source.quote` 与 `confirmation.quote` 里的系统分配节点编号替换为自然语言指代（保留 AI `readback` 中的编号），在示例文档说明该仅限示例的规范，并重生成实时预览输出与 SHA-256 平价校对。
- **`README.md` / `README.zh-CN.md` 与版本：** 更新“Quine 做什么”首条补充未决问题说明（`and what you don't know yet` / `你还不知道什么`），同步 SHA-256 平价，并将包版本升至 `0.4.2`。

## [0.4.1] - 2026-11-29

### 新增
- **`WARN [QUOTE_REUSED]` 启发式检查（`quine check`）：** 当同一份空白规范化后的 `confirmation.quote`（含展开的 `same_as_quote=true`）被复用于 `>= 3` 条人工闸门事件且跨 `>= 2` 个不同 `subject` 时触发警告，仅显示涉及事件数、subject 数及前 3 个事件 ID（绝不回显引文原文），并写明启发式误报/漏报边界。
- **`basis="told_by"` 说话人确定性归属（`TOLD_BY_NEEDS_OWN_CERTAINTY`）：** 对 `basis="told_by"` 的 `assert_fact` 与 `add_evidence(kind="testimony")`，`source.quote` 中的确定词不再算作说话人本人明确确认确定性（亦不得借 `same_as_quote=true` 替补），必须在 `source.confirmation.quote` 明确表达说话人自己的确定态度；不确定/委婉语气检查（`HEDGED_FACT`）同时覆盖 `source.quote` 与 `source.confirmation.quote`。已同步写入 `docs/{en,zh}/data-model.md`（含间接引语机器归属局限说明）及 `docs/{en,zh}/dialogue-protocol.md`。
- **测试（`tests/test_t6_rules_and_parity.py`、`tests/test_t4_docs_adapters.py`）：** 新增双语拆分的示例重放一致性测试（`en` + `zh`）、18 个示例文件 `QUOTE_REUSED == 0` 自动化检查、`QUOTE_REUSED` 触发/不触发/零回显/双写入路径测试、`told_by` 与 `observed_firsthand` 确定性测试、`AGENTS` 模板约束检查以及 `README` 状态/平价检查。

### 变更
- **双语拆分与防复用的对话示例：** 将 `docs/examples/01..09-*.json` 拆分为 9 份英文（`*.en.json`）与 9 份中文（`*.zh.json`）操作文件；对齐全部 `.zh.json` 原话、复述及说明文字与 `docs/zh/dialogue-examples.md`；为每条人工闸门操作配备内容匹配的独立确认原话（消除示例 1、6、7、8、9 中的引文复用）；严格限制 `same_as_quote=true` 仅用于人对 AI 所列选项的直接回复；更新示例 8 在 `confirmation.quote` 中补充说话人自身确定性表达，并重生成 `docs/{en,zh}/dialogue-examples.md` 中的实时预览输出。
- **`AGENTS` 片段与适配器：** 在 `adapters/src/agents_snippet.md`（`12` 行，满足 `<= 12` 行上限）恢复“改代码前先运行 `quine check`；有 ERROR 先汇报给人”与显式 `human-gated` 确认措辞（“不得绕过人写 `human-gated` 事件”），并重新生成 `adapters/` 下全部 12 个文件。
- **`README.md` / `README.zh-CN.md` 与版本：** 更新“状态”段落及 `早期,见"状态"` 标记，同步 SHA-256 平价并将包版本升至 `0.4.1`。

## [0.4.0] - 2026-11-28

### 新增
- **事实落地防编造闸门（`schema_v = 2` 向后兼容扩展）：**
  - AI 写入 `human_utterance` 事件时在 `quine apply` 与 `quine append` 均强制要求 `source.confirmation`（含 `quote`、`readback` 及可选 `same_as_quote`、`first_reaction`、`rounds`）；旧日志缺省时按聚合报 `WARN [NO_CONFIRMATION]`，并将 `QUOTE_NOT_FOUND` 扩展至不同于原话的 `confirmation.quote`。
  - 证言认识论槽位（`basis` ∈ `{observed_firsthand, remembered, told_by, inferred}`、`certainty` ∈ `{sure, likely}`，`basis="told_by"` 时必填 `told_by`），严格拒绝 `basis="assumed"` 与 `certainty="guess"`；旧证言缺失时聚合报 `WARN [TESTIMONY_NO_BASIS]`；在 `show`/`card`/`tree`/`why` 与 `status_digest` 暴露 `hearsay_only` 徽标并报 `WARN [HEARSAY_ONLY]`。
  - 新增复合操作 `assert_fact`（自动展开为 `node.created(kind=fact)` + `evidence.added(testimony)`），并支持与键值 `scope` 二选一的 `scope_universal=true` 布尔标记。
  - 在 `src/quine_belief/core/models.py` 集中维护不确定语气守卫（`HEDGED_FACT`），除非存在未被否定的明确确定词否则拒绝记为事实。
- **未决问题节点生命周期（`kind=question`，前缀 `Q`）：**
  - 新增操作 `add_question`、`answer_question`（`question.answered` -> 指向 `fact`/`decision`/`goal`）、`drop_question`（`question.dropped`），及命令 `quine next-id question` 与 `quine questions [--open]`。
  - 派生状态 `question_status`（`open | answered | dropped`）、在 `show`/`card`/`tree`/`why` 与 `status_digest` 展示 `blocked_by_open_question`，并对依赖未决问题的决策报 `WARN [OPEN_QUESTION_BLOCKS]`（不使节点变成 `validity=out`）。
- **隐私安全本地写入遥测：** `quine-data/telemetry/apply.jsonl`（由 `quine-data/.gitignore` 中的 `telemetry/` 忽略，受 `config.json` 中 `telemetry: on | off` 控制），仅记录时间戳、模式、结果、错误码、操作数及 `first_reaction` / `rounds`，新增 `quine stats [--json]` 并注明 `C1` 指标的代理口径局限。
- **打包与文档：** 在 `pyproject.toml` 补齐 `[project.urls]`（`Homepage`、`Issues`）；新增双语安装指南 `docs/{en,zh}/install.md`、对话协议规则 17–23、可运行示例 `06..09`（并同步更新示例 `01..05` 补全 `source.confirmation`）；在各平台 `STATUS.md` 列出 `<= 25` 词原话引文与未使用的可选能力声明；在文献综述补入正式条目 `#26`（`Cordis`，`arXiv:2608.25512v1`）。
- **`dogfood` 与仓库历史溯源：** 将本地 git 提交历史作者、提交者与 `Signed-off-by` 重写为经核实的 GitHub noreply 邮箱（`7627720+yeleo@users.noreply.github.com`）；用 DeepSeek Harness 官方文档证据更新 `F10`；补入 `D25`–`D28`、`F11`（对 `yeleo/Quine` 仓库的实时空仓 API 探测）与 `Q1`，并记录 CI `dogfood` 对齐策略。

### 变更
- 将包版本升至 `0.4.0`（`pyproject.toml`、`quine_belief/__init__.py`），SQLite 投影缓存架构版本升至 `PROJECTION_SCHEMA_VERSION = "5"`（日志 `schema_v` 仍为 `2`；`0.2.0`/`0.3.0` 旧版引擎无法读取 `kind=question` 与 `question.*` 事件）。
- 根据经核实的 `deepseek-ai/deepseek-harness`（`dsh`）文档（`AGENTS.md` + `.dsh/skills/quine/SKILL.md`），将 `adapters/deepseek-agent-desktop/` 重命名为 `adapters/deepseek-harness/`，并在 `adapters/src/` 补充规则 17–23 提示（“先复述后确认”“不确定记猜想”“不知道记问题”）。
- 对照 arXiv/Crossref/OpenAlex 一手来源全面核审 `docs/{en,zh}/literature.md` 全部 26 篇文献，修正 `#6`（四视角与 2025 年 8 月撤稿说明）、`#15`（删除未实证的 `AST` 描述）、`#24`（补齐 `38%–60%` 降幅与 `D.2`）、`#25`（严格对齐原文结论）及全篇中性表述。

## [0.3.0] - 2026-11-28

### 新增
- 高层批量写入命令 `quine apply`（`quine-ops/1`），支持 16 种操作（`add_node`、`revise_node`、`promote`、`deprecate_node`、`add_evidence`、`retract_evidence`、`raise_defeater`、`resolve_defeater`、`record_search`、`link`、`resolve_edge`、`link_under`、`resolve_under`、`define_option`、`set_option_state`、`reaffirm`），默认只读预览并输出规范化 SHA-256 `digest`（`--commit --expect-digest` 核验后写入），原子性顺序内存校验与从 1 开始的精准报错序号、文件锁内 `+1ms` 时间戳递增及 `fsync`、执行者优先级解析（`CLI > QUINE_ACTOR_* > 默认 unspecified`），以及完善的 Windows UTF-8 `stdin` 保留。
- 辅助 CLI 命令 `quine ops-schema`、`quine ops-example [op]` 与 `quine next-id <kind>`。
- 向后兼容的 `source.kind="delegated"`（`schema_v = 2`），严格限用于决策节点（须提供 `quote` 与 `rationale`）；在 `show`/`card`/`tree`/`why` 与结论卡 `status_digest` 派生展示 `delegated` 状态，支持 `quine tree --delegated`，并可通过带 `human_utterance` 的 `node.reaffirmed` 清除委托标记。
- 模糊确认过滤：在 `apply` 与 `append` 双路径拒绝模糊/非承诺性措辞（`AMBIGUOUS_CONFIRMATION_PHRASES`），同时放行明确简短确认（如 `好`、`确认`、`ok`、`A`）。
- 新增 `quine-data/config.json`（由 `quine init` 生成默认 `{"redaction": "on"}`，拒绝未知键）与保守的写入前敏感模式扫描（`on | warn | off`，支持 `--allow-sensitive` 附理由放行记为 `source.redaction_override`，`quine check` 聚合报告 `WARN [SENSITIVE_PATTERN]` 且不回显命中内容）。
- 新增对话协议规则 14–16、5 份可运行带注示例（`docs/examples/01..05-*.json`、`docs/{en,zh}/dialogue-examples.md`）、单源适配器模板（`adapters/src/`、`adapters/build.py`）与多平台适配器及核查报告（`antigravity`、`claude-code`、`codex`、`deepseek-agent-desktop`）。
- 新增 `tools/rebuild_dogfood.py`（基于 `seed/build_seed.py` + `dogfood/ops/0001-t4-nodes.json` 经 `quine apply --commit` 重建）、评估方法计划（`docs/{en,zh}/evaluation-plan.md`）以及实证文献综述（`docs/{en,zh}/literature.md`）。

### 变更
- 将包版本升至 `0.3.0`（`pyproject.toml`、`quine_belief/__init__.py`）与 SQLite 投影缓存版本（`PROJECTION_SCHEMA_VERSION = "4"`）。
- 修复 T3 评审意见：将 `quine tree --root <ID>` 改为 `--from <ID>`（使全局 `--root` 严格专指项目根目录）；修正 `D5` 选项与 `D15->under->D5[3.12]` 来源为 `conversation_summary`（`ref="T2/T3 task book relayed by author, 2026-11-25"`）；将 Antigravity `SKILL.md` 格式说明移入 `docs/{en,zh}/adapters.md`；保持 `D16`–`D19` 的 `proposed` 边状态不变。
- 重写 `adapters/AGENTS.md`（双语 `<= 12` 行，作用域限定 `quine-data/`）并重新生成 `SKILL.md`，引导 AI 使用 `quine apply` 而非手写底层 JSONL 事件格式。

## [0.2.0-T3] - 2026-11-25

### 新增
- 只读向上追因命令 `quine why <ID> [--now ISO]`，高亮显示 `OUT` 失效节点、折叠重复展开节点（`see_above`）并安全终止于环路。
- 新增 `quine tree --from <ID> --direction up|down`（T3 初版为 `--root <ID>`，于 `0.3.0` 改名为 `--from`）与 `quine tree --view layers`（`goal -> decision -> conjecture -> fact`）。
- 还原经作者确认的 `dogfood` 节点（`D10`–`D14`、`F6`、`F7`、`C6`、`D13->depends->{F7,C6}`），并附真实 PyPI HTTP 探测证据（`ev-F7-2`、`ev-C6-1`）。

### 变更
- 清理 `dogfood` 来源记录，移除 T2 派生节点（`F8`、`F9`、`C5`、`C7`、`D15`–`D19`）上未经授权使用的 `conversation_summary`，改用 `derivation` / `evidence` 来源。
- 按“从读者面临的困难出发、技术细节放入 `docs/`”重写 `README.md` 与 `README.zh-CN.md`。

## [0.2.0] - 2026-11-25

### 变更
- 项目由 `dtree` 正式更名为 **Quine**（蒯因）；PyPI 发行包名 `quine-belief`，Python 导入包名 `quine_belief`，命令 `quine`，数据目录 `quine-data/`，语言环境变量 `QUINE_LANG`。
- 种子数据如实性修正：移除 `F2`、`F3` 与 `F5` 上未实际执行过的引导期 `search.recorded`（`none_found`）事件（相应派生置信度调整为 `supported`），并将 `model="human+ai"` 替换为 `{"type":"ai","id":"seed-builder"}`。
- `quine check` 人读输出改为按错误码聚合（每个错误码最多显示 3 个示例，加 `--verbose` 看全量）；JSON 输出保留完整 `errors`/`warnings`/`findings` 列表与 `counts` 汇总。
- 明确 `schema_v = 2` 向后兼容增量演化策略（可重建 SQLite 缓存版本升至 `PROJECTION_SCHEMA_VERSION = "3"`）。
- 优化 `_try_incremental_rebuild`（单遍顺序前缀校验与尾部读取、批量查询 `seen_events`/`causes`、复用 `scope_json` 序列化），记录万级/十万级事件性能瓶颈分析，同时保持全量与增量 SQLite 重建完全一致。

### 新增
- `NODE_OUT_UNRESOLVED` 错误检查规则及上游失效追因链（例如 `D5 ← F5(refuted)`）。
- 决策选项模型（`selection=single|multi`、`revisit_if`、`option.defined`、`option.state_set`）、`under` 父选项边及其整棵子树失效/恢复机制、`depends` + `under` 组合 DAG 无环校验，以及 `quine impact --simulate-option <decision> <key>`。
- `node.reaffirmed` 事件、选择性直接上游 `needs_review` 追踪（`state_ts(u) > ack_ts(n)`，置信度升级不触发）、结论卡 `status_digest` 纳入及 `NEEDS_REVIEW` 检查警告。
- `quine tree [--depth N] [--only-issues] [--kind K] [--json]` 命令及 `views/tree.md` 视图更新。
- `append` 人工闸门校验（`actor.type == "ai"` 时要求带非空 `quote` 的 `human_utterance` 或 `conversation_summary`）、`CONVERSATION_SUMMARY_SOURCE` / `QUOTE_NOT_FOUND` 检查，以及“信任模型与已知局限”文档。
- 与 IDE 无关的双语对话协议（`docs/{en,zh}/dialogue-protocol.md`）、薄适配器（`adapters/AGENTS.md`、`adapters/antigravity/skills/quine/SKILL.md`）、相关工作与 Cairn 同名避撞调研（`docs/{en,zh}/related-work.md`），以及受 CI 检验的自举信念存储（`dogfood/quine-data/`）。

## [2.0.0a1] - 2026-11-25

### 新增
- 从零构建的 v2 仓库骨架与仅依赖 Python 标准库的核心引擎。
- 仅追加 JSONL 事件日志（`dtree-data/events/YYYY-MM.jsonl`），采用 `schema_v = 2`、原子性 `O_APPEND` 写入与基于 `(ts, id)` 的确定性重放。
- 证据路径沙箱隔离、空白规范化后唯一摘录（`excerpt`）匹配与 SHA-256 过期失效追踪。
- 可重建 SQLite 投影（`dtree-data/.cache/projection.sqlite`），支持游标增量更新、FTS5 自动探测与 `LIKE` 回退、以及防环递归 CTE 可达性查询。
- 支持 `--root`、`--lang {en,zh}` 与 `--json`（`schema_version: "2.0"`）的 CLI：`init`、`append`、`rebuild`、`show`、`card`、`impact`、`check`、`render`、`doctor`。
- 中英双语文档、SHA-256 平价校验工具、引导种子数据、基准测试套件及 `unittest` 测试套件。
