<!-- source-sha256: 13dcec7c2e3e4762ea68ee8086a87cdc7d243447ebcb5ea577e2c23571b49f29 -->
# Quine CLI 命令参考

## 全局参数

所有子命令均支持以下全局参数（可置于子命令前或后）：

- `--root <DIR>`：包含 `quine-data/` 的目标项目根目录（默认 `.`）。
- `--lang {en,zh}`：输出语言（优先级：`--lang` > `QUINE_LANG` 环境变量 > 系统 locale > `en`）。注意：命令行 `--help` 帮助页目前仅提供英文。
- `--json`：输出单行 JSON，固定包含 `"schema_version": "2.0"`、`"ok"`、`"command"`、`"code"` 与本地化的 `"message"`。所有 JSON 键名与 `"code"` 保持稳定英文标识。
- `--version`：读取 `__version__` 输出 `quine <版本>` 并以退出码 `0` 退出，无需传入子命令。

## 退出码

- `0`：通过或仅有警告（包括仅含 WARN 的 `check`）。
- `1`：业务规则或门禁失败（`append` 校验拒绝、`check` 存在 ERROR、`card --verify` 摘要不一致、目标节点不存在、非法模拟类型，或 `pack --max-chars` 预算小于不可裁剪下限 `PACK_BUDGET_TOO_SMALL`）。
- `2`：参数错误、环境前置失败（如未执行 `quine init`）或未预期异常（仅输出一行明确提示，严禁打印堆栈）。

## 子命令

- `quine init`：幂等创建 `quine-data/{events,views,.cache}`、`quine-data/config.json`（默认 `{"redaction": "on", "telemetry": "on"}`）与 `.gitignore`（内容为 `.cache/` 与 `telemetry/`），不覆盖已有文件。
- `quine apply [--file F] [--actor-type ai|human] [--actor-id ID] [--model M] [--commit --expect-digest D] [--allow-sensitive "理由"]`：推荐的高层批量写入命令（`schema: "quine-ops/1"`）。从 `--file` 或 `stdin` 读取操作文件，按“命令行参数 > `QUINE_ACTOR_TYPE/ID/MODEL` 环境变量 > 默认 `{"type":"ai","id":"unspecified"}`（输出一行提示）”解析执行者，自动补全 `id`、`ts`（同批事件依次递增 `1` 毫秒）、`causes` 与 `file_sha256`，并在 `telemetry="on"` 时向 `quine-data/telemetry/apply.jsonl` 追加一行隐私安全的调用摘要。
  - 默认只读预览：按顺序在内存状态上校验全部操作（后续操作可引用同批前序操作新建的节点；任一失败则整体拒绝、零写入并以退出码 `1` 报告从 1 开始的操作序号及原因），输出操作总数、新建节点、被人工闸门标记的操作、每个操作解析后的 `source`，以及基于“规范化操作列表 + actor”计算的 SHA-256 `digest`。
  - 指定 `--commit --expect-digest <D>` 时，在文件锁内按当前磁盘状态重新校验并核对 `<D>`（不一致则拒绝写入、退出 `1`），通过后一次性写入全部事件并 `fsync`。
- `quine ops-schema`：输出 `quine-ops/1` 格式规范以及全部 20 种操作的必填/可选字段与规则说明（`add_node`、`assert_fact`、`add_question`、`answer_question`、`drop_question`、`revise_node`、`promote`、`deprecate_node`、`add_evidence`、`retract_evidence`、`raise_defeater`、`resolve_defeater`、`record_search`、`link`、`resolve_edge`、`link_under`、`resolve_under`、`define_option`、`set_option_state`、`reaffirm`）。
- `quine ops-example [操作名]`：输出可直接使用的 `quine-ops/1` 示例 JSON（默认 5 步起步流程示例支持 `--lang en|zh`，其余单操作示例保持英文）。
- `quine next-id <kind>`：返回 `goal`（`G`）、`fact`（`F`）、`conjecture`（`C`）、`decision`（`D`）或 `question`（`Q`）的下一个可用节点 ID（`<前缀><最大数字+1>`）。
- `quine append [--file F] [--allow-sensitive "理由"]`：从文件或 `stdin` 读取并校验底层 JSON/JSONL 事件，自动补全 `id`、`ts` 与 `file_sha256`，执行与 `quine apply` 完全一致的人工闸门、`source.confirmation` 门禁、模糊确认过滤与敏感信息检测，并原子写入 `quine-data/events/YYYY-MM.jsonl`。
- `quine rebuild [--full]`：默认从重放游标增量更新 `projection.sqlite`；指定 `--full`、日志与游标不一致或 `PROJECTION_SCHEMA_VERSION` 相比旧缓存变更时自动全量重建。重放遇到未知事件类型或 `schema_v` 时报 `ERROR` 并跳过该行而不崩溃。
- `quine show <ID> [--now ISO]`：输出节点 `<ID>` 的完整派生状态，含 `scope_universal`、`why_it_matters`、`question_status`、`answer_node`、`hearsay_only`、`blocked_by_open_question`、证据 `basis`/`certainty`/`told_by`、`selection`、`revisit_if`、`options`、`under`、`needs_review` 与 `delegated`。
- `quine why <ID> [--now ISO]`：只读命令，沿 `confirmed depends` 与 `confirmed under` 边向上展开“该节点建立在什么之上”，每层显示节点 id、kind、置信度、有效性及徽标（含 `delegated`、`hearsay_only`、`blocked_by_open_question(...)`、`status=...`），标出 `out` 节点，并在链末给出失效或有效结论。
- `quine card <ID>`：输出结论卡 `{id, kind, statement, scope, scope_universal, question_status, answer_node, confidence, validity, needs_review, delegated, hearsay_only, blocked_by_open_question, options, under, depends, evidence_counts, status_digest}`，其中 `status_digest` 除 `(validity, confidence, last_event, needs_review, delegated, options, under, 上游 digest)` 外，在激活时还会纳入 `hearsay_only` 与 `blocked_by_open_question`。
- `quine card --verify <ID> <digest>`：摘要一致退出 `0`，否则退出 `1`。
- `quine impact [<ID>] [--simulate refute|deprecate | --simulate-option <DECISION_ID> <KEY>]`：纯只读影响分析，区分 `will_be_out`、`restored`、`will_need_review` 与 `possible`（经 `proposed`/`investigating` 边），均附带关联证据计数。`--simulate-option` 在内存中翻转选项状态（`chosen -> rejected`，否则 `-> chosen`），允许 `single` 模式临时出现两个 `chosen`。
- `quine tree [--depth N] [--only-issues] [--delegated] [--kind K] [--now ISO]`：输出决策与信念森林。根节点为没有 `confirmed under` 边的节点；每个决策节点先列选项及状态，再列各选项下的子节点；每行显示 `[id] kind 置信度/有效性` 与徽标（`needs_review`、`conflict`、`review_due`、`out-unresolved`、`delegated`、`hearsay_only`、`blocked_by_open_question(...)`），后接陈述前 60 个字符及缩进的 `depends` 附注行。
  - `quine tree --from <ID> --direction up|down [--depth N] [--now ISO]`：以 `<ID>` 为起点，只读展开上游（`up`，它依赖什么）或下游（`down`，什么依赖它）依赖树；同一节点重复出现时只展开一次并标 `(see above)`。不可与 `--delegated` 同时使用。注：`--root <DIR>` 始终只表示包含 `quine-data/` 的项目根目录。
  - `quine tree --view layers [--only-issues] [--delegated] [--kind K] [--now ISO]`：按 `goal -> decision -> question -> conjecture -> fact` 分层列出，每个节点一行并附其依赖的 id 列表，适合鸟瞰。
- `quine questions [--open] [--json]`：列出 `question` 节点、派生状态（`open | answered | dropped`）、`why_it_matters`、`answer_node` 及当前被其阻塞的 `decision` ID（`--open` 仅列出未决问题）。
- `quine stats [--json]`：汇总 `quine-data/telemetry/apply.jsonl` 中的 `quine apply` 遥测统计：预览次数、提交次数、拒绝总次数及按错误码分布，以及报告了 `first_reaction` 的确认中 `readback` 的 `accepted_as_is` / `edited` 次数与占比。
- `quine check [--now ISO] [--verbose] [--transcript FILE ...]`：直接基于事件日志和磁盘证据文件执行完整校验。人读输出按 `code` 聚合（每个 code 一行，最多显示 3 个示例）；`--verbose` 输出全部。JSON 输出保留完整的 `errors`、`warnings` 与 `findings` 列表，并附带 `counts` 汇总。可选且可重复传入 `--transcript FILE`（含 `{role, text|content}` 的规范化 JSONL 对话记录），校验所有 `actor.type=ai` 且 `source.kind=human_utterance` 事件的 `source.quote` 与 `confirmation.quote`（空白规范化后）是否均在 `role=user` 消息中命中（限制与格式详见 [`docs/zh/trust-model-transcripts.md`](trust-model-transcripts.md)）。
  - **ERROR**（退出 `1`）：信封/载荷校验失败、事件引用悬空、`confirmed depends`/`under` 组合环路、活跃 `conflict`、`NODE_OUT_UNRESOLVED`（未废弃且非 `refuted` 的节点因上游失效或非选中选项而处于 `out`，并输出失效链）、`file_sha256` 未变时 `excerpt` 不再唯一命中、活跃证据文件缺失或路径越界、重放未知类型/版本。
  - **WARN**（无 ERROR 时退出 `0`）：`NEEDS_REVIEW`、`review_due`（未废弃节点）、证据 `scope` 冲突、重新提议被否决的边未带 `reopen_reason`、证据文件哈希已变（`STALE`，含 `excerpt` 是否仍存在）、`source.kind=conversation_summary` 事件、`NO_CONFIRMATION`（缺 `source.confirmation` 的旧 AI `human_utterance` 事件）、`TESTIMONY_NO_BASIS`（缺 `basis`/`certainty` 的旧 `testimony`）、`HEARSAY_ONLY`（仅由 `told_by` 口头证言支撑的 `fact` 节点）、`OPEN_QUESTION_BLOCKS`（被未决问题经 `confirmed depends` 阻塞的 `decision` 节点）、`QUOTE_REUSED`（启发式警告：空白规范化后的同一 `confirmation.quote` 被复用于 `>= 3` 条事件——同 `subject` 且通过 `causes` 关联到相同确认引文前置事件的 `evidence.added` 合算为 1 条——且跨 `>= 2` 个不同 subject，仅输出涉及事件数、subject 数与前 3 个事件 ID，绝不回显引文内容）、`QUOTE_NOT_FOUND`（`source.ref` 为仓库相对路径且 `source.quote` 或不同于它的 `source.confirmation.quote` 未唯一命中）、`QUOTE_NOT_IN_TRANSCRIPT`（传入 `--transcript` 时，AI 写入的 `human_utterance` 原话或确认引文未在 `role=user` 消息中命中，仅显示事件 ID 与数量，绝不回显内容）、现有日志中的 `SENSITIVE_PATTERN` 命中（按模式聚合，只显示事件 ID 与模式名，绝不显示命中内容），以及未决（`proposed`/`investigating`）边。
  - **处置 `WARN [HEARSAY_ONLY]`：**
    - *警告含义：* 当某个 `fact` 节点存在至少 1 条未撤回的 `result="supports"` 证据，且所有活跃支持证据均为 `kind="testimony"` 且 `basis="told_by"`（仅传闻支撑）时触发。
    - *退出码影响：* 仅作 `WARN` 警告，**不影响** `quine check` 退出码（无 `ERROR` 时仍退出 `0`）。
    - *消除方式：* 通过 `quine apply` 执行 `add_evidence`（`result="supports"`）补充非传闻支撑证据——通常应补充一手可核验证据（如带 `path` 与 `excerpt` 的 `document`、`observation` 或 `experiment`），或非 `told_by` 类型的 `testimony`（如 `basis="observed_firsthand"`）。
- `quine render`：生成 `quine-data/views/tree.md` 与 `quine-data/views/cards.md`。
- `quine doctor`：报告 Python 版本、SQLite 版本、FTS5 可用性及 `quine-data` 状态。
- `quine pack [--now ISO] [--format md|json] [--max-chars N]`：严格只读、确定性的新会话上下文恢复包命令，直接从事件日志读取而不读系统时钟，也不写入 `events/`、`.cache/`、`views/` 或 `telemetry/`。项目名仅取 `--root` 的目录名（绝不输出完整本机路径），对排序后的事件文件计算 SHA-256，并在 `7. 活跃猜想`（`Active Conjectures`）节完整列出所有未废弃、`validity == "in"` 且未推翻的猜想节点（含 ID、置信度、标记、陈述、证伪条件与来源）。
  - `--now ISO`：显式指定统计基准时间 `as_of`（省略时取最后一个事件的时间戳；空库时为 `null`/`（无事件）`），并透传给内部检查；非法时间戳按退出码 `2` 报错。
  - `--format md|json`：指定输出 Markdown（默认）或单行 JSON（`--format json` 与全局 `--json` 等价；同时传 `--json` 与 `--format md` 按退出码 `2` 报错）。
  - `--max-chars N`：按正整数字符预算裁剪输出（`<= 0` 按退出码 `2` 报错）；按序列化后字符串长度计算，JSON 始终保持合法可解析并附带 `truncated_count` 与 `section_counts`。绝不裁剪 `0. 新会话须知` 与 `1. 头部概览`（含统计基准时间说明及需用 `quine check --verbose` 查看的历史来源警告条数），其余各层按优先级从尾部向前逐条裁剪：`引用节点 -> 活跃猜想 -> 结论卡 -> 被推翻的假设 -> 待办（UNRESOLVED_EDGE，再非阻塞 WARN/派生待办，最后 ERROR） -> 有效决策（普通决策，再含冲突/需复核/阻塞标记的决策） -> 未决问题 -> 目标`（先弃被动引用上下文，再弃尚未证实的活跃猜想，保留已证实事实结论、负向边界、阻塞修复与有效决策）。若预算低于头部与须知最小可用值，则以退出码 `1` 返回 `PACK_BUDGET_TOO_SMALL` 并给出精确最小可用预算。

### 示例：`quine --root dogfood --lang zh pack --max-chars 1600`

```markdown
# Quine 上下文恢复包：dogfood

## 0. 新会话须知

- 人工闸门事件（确认/否决依赖或 under 边、定义或修改选项、废弃/重申节点、修订决策 statement/scope、testimony 证据、变更 kind、关闭或放弃问题）须先呈示可读摘要并经人在本轮明确确认后写入。
- 所有写入须先执行 `quine apply` 只读预览并展示摘要与 `digest`，经人确认后再带 `--commit --expect-digest <digest>` 提交；不得手写或直接编辑事件日志。
- 严禁编造、改写或复用人类 `source.quote` 与 `source.confirmation.quote`；转述、总结、派生与委托必须如实标注，绝不将转述写成作者直接说出。
- 不确定语气记为猜想（`conjecture` 并写明 `falsifier`），不知道的缺口记为未决问题（`question` 并链接被阻塞决策）；AI 承担全部动手执行工作（规则 24）。

**读完后先复述要点，再继续工作。**

## 1. 头部概览

- 项目名：`dogfood` | Quine 版本：`0.5.0`
- 统计基准时间：`2026-12-09T04:46:42.579Z`
- 事件日志摘要哈希：`f50110767a846af18ee7f43c88d7d26666757c604d12379fd59c6ef4ebfa447c`
- 规模统计：节点 60、边 29、事件 143
- 检查计数：错误 0（无）；警告 65（CONVERSATION_SUMMARY_SOURCE=56, QUOTE_REUSED=4, TESTIMONY_NO_BASIS=4, UNRESOLVED_EDGE=1）
- 注：检查结果以统计基准时间为准，不是实时状态。
- 注：另有 60 条历史来源警告，用 `quine check --verbose` 查看。

## 2. 目标（4/6）

- **G1**: 减少人的注意力消耗:人只提供事实并做必要决定,其余由 AI 完成。 [来源: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **G2**: 任何 LLM 加 Quine,能与人从事实出发共同推演方案,并随环境变化持续迭代。 [来源: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **G3**: 完全开源,方法论优先。 [来源: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **G4**: 中文将逐步成为核心沟通语言,与英文同等重要。 [来源: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]

## 3. 有效决策（0/31）

- 无

## 4. 未决问题（0/1）

- 无

## 5. 待办（0/8）

- 无

## 6. 结论卡（0/12）

- 无

## 7. 活跃猜想（0/7）

- 无

## 8. 被推翻的假设（0/1）

- 无

## 9. 引用节点（0/0）

- 无

已裁剪：活跃猜想 7 条、结论卡 12 条、被推翻的假设 1 条、待办 8 条、有效决策 31 条、未决问题 1 条、目标 2 条（共 62 条）
```

未经裁剪的 `quine --root dogfood --lang zh pack` 中 `## 7. 活跃猜想（7/7）`、`## 8. 被推翻的假设（1/1）` 与 `## 9. 引用节点（0/0）` 节示例：

```markdown
## 7. 活跃猜想（7/7）

- **C1** [conjecture]: 人向系统注入根事实时,双向对话比单向书写的结构化文件更能降低表述失真(代价是效率更低)。 | 证伪条件: 对同一批事实,对话记录与事后人工核对的本意相比,失真率不低于单向书写,则削弱本猜想。 [来源: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C2** [conjecture]: 多通道取并集加变更触发的全量扫描,可使隐含依赖的召回相对 LLM 判断能力接近完全,且召回率可被测量。 | 证伪条件: 埋入的已知依赖中,并集召回低于全量扫描单独召回,或存在两者都漏掉的同类依赖。 [来源: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C3** [supported]: 目标环境的 SQLite 支持 FTS5。 | 证伪条件: doctor 报告 FTS5 不可用。 [来源: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C4** [supported]: 十万级事件的日志体积与重放成本可接受。 | 证伪条件: 见第 8 节基准,重放超过阈值(全量重建 > 60 秒 或 峰值内存 > 500MB)。 [来源: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C6** [supported]: 猜想:PyPI 上 quine-belief 尚未被占用。 | 证伪条件: GET https://pypi.org/pypi/quine-belief/json 返回 200。 [来源: kind=conversation_summary | ref="quine-bootstrap-2026-11-25"]
- **C7** [conjecture]: 只维护完整对话协议（docs/{en,zh}/dialogue-protocol.md）与薄适配层（AGENTS.md + SKILL.md）已足以跨模型稳定遵守 13 条对话规则。 | 证伪条件: 在至少两类不同模型或跨会话盲测中出现跳过滚动账本、遗漏矛盾追问或未先运行 quine check，且增厚适配器可显著改善遵守率，则反驳本猜想。 [来源: kind=derivation | ref="T2 task book approved by author (2026-11-25)"]
- **C8** [conjecture]: 在同等人力与 token 预算下，于一个复杂项目、至少两个模型上，使用 Quine 优于强基线（AGENTS.md 加 ADR 笔记）。 | 证伪条件: 跨至少 5 个任务、至少 2 个模型，指标上与强基线无显著差异。 [来源: kind=derivation | ref="T4 task book approved by author (2026-11-25)"]

## 8. 被推翻的假设（1/1）

- **C5** (conjecture): 100 万事件（20 万节点）的全量重放耗时不超过 60 秒且峰值内存不超过 500 MB。 [来源: kind=derivation | ref="T2 task book approved by author (2026-11-25)"] | 推翻方: ev-C5-1 [observation | actor=ai:seed-builder] method=`python bench/run.py --scales 1000000 --skip-impact (T1 90370e2 baseline & P1 b0b8308 on Windows-11)` [推翻方来源: kind=evidence | ref="T2 1M benchmark observation on Windows-11 (2026-11-25)"]

## 9. 引用节点（0/0）

- 无
```

## 在 Windows PowerShell 写 ops 文件（5.1）

虽然 `quine apply` 与 `quine append` 已兼容跳过用户输入 JSON 开头的 UTF-8 BOM，但在 **Windows PowerShell 5.1** 中准备含中文或全角标点的 `quine-ops/1` 数据时，仍有三个常见编码与语法陷阱：

1. 重定向（`>` / `Out-File`）默认写入 **带 BOM 的 UTF-16 LE**，而 `Set-Content -Encoding UTF8` 默认写入带 UTF-8 BOM 的文件。
2. 管道 `$OutputEncoding` 默认为 `us-ascii`，不覆盖时直接通过 `stdin` 传给外部命令会把中文字符变成 `?`。
3. PowerShell 词法解析器会把双引号字符串（`"..."`）或裸参数里的中文全角引号（`“` / `”`）当作字符串定界符从而截断/报错（而单引号 here-string `@' ... '@` 与 Python 字符串/JSON 字面量会原样保留）。

### 方案 A：设置 UTF-8 后通过 `stdin` 直接传入单引号 JSON（无 BOM）

```powershell
[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)

@'
{
  "schema": "quine-ops/1",
  "ops": [
    {
      "op": "add_node",
      "kind": "fact",
      "statement": "示例：通过 stdin 保留“中文引号”",
      "source": {
        "kind": "human_utterance",
        "quote": "请记录“中文引号”这条测试事实",
        "confirmation": {
          "quote": "确认内容一致",
          "readback": "记录“中文引号”测试事实"
        }
      }
    }
  ]
}
'@ | quine --root <proj> --lang zh apply --actor-type ai --actor-id <id>
```

### 方案 B：用 Python 写入无 BOM 的 UTF-8 文件再传 `--file`

在按上述三行设置 UTF-8 管道（或直接从独立 `.py` 脚本 / ASCII `\u201c` 转义运行）后，使用 Python `encoding="utf-8"` 写出 `ops.json`：

```powershell
@'
import json, pathlib
doc = {
    "schema": "quine-ops/1",
    "ops": [{
        "op": "add_node",
        "kind": "fact",
        "statement": "示例：Python 写入无 BOM 的“中文引号”操作文件",
        "source": {
            "kind": "human_utterance",
            "quote": "用 Python 保存“中文引号”再预览",
            "confirmation": {
                "quote": "确认无误可预览",
                "readback": "Python 写入无 BOM 的“中文引号”操作文件"
            }
        }
    }]
}
pathlib.Path("ops.json").write_text(
    json.dumps(doc, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
'@ | python -
quine --root <proj> --lang zh apply --file ops.json --actor-type ai --actor-id <id>
```

> **提示：** 若在 Windows PowerShell 5.1 里把上述中文直接存为 `.ps1` 脚本文件执行，PowerShell 5.1 要求该 `.ps1` 脚本自身带 UTF-8 BOM（而上述两种写法生成或传入 `quine apply` 的 JSON 内容仍严格保持无 BOM UTF-8）。
