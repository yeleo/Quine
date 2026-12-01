<!-- source-sha256: abfee27fe24620f443ff5b824f34b1a1ec87ffb1e68ed86296ef6572b06f2a38 -->
# Quine CLI 命令参考

## 全局参数

所有子命令均支持以下全局参数（可置于子命令前或后）：

- `--root <DIR>`：包含 `quine-data/` 的目标项目根目录（默认 `.`）。
- `--lang {en,zh}`：输出语言（优先级：`--lang` > `QUINE_LANG` 环境变量 > 系统 locale > `en`）。
- `--json`：输出单行 JSON，固定包含 `"schema_version": "2.0"`、`"ok"`、`"command"`、`"code"` 与本地化的 `"message"`。所有 JSON 键名与 `"code"` 保持稳定英文标识。

## 退出码

- `0`：通过或仅有警告（包括仅含 WARN 的 `check`）。
- `1`：业务规则或门禁失败（`append` 校验拒绝、`check` 存在 ERROR、`card --verify` 摘要不一致、目标节点不存在或非法模拟类型）。
- `2`：参数错误、环境前置失败（如未执行 `quine init`）或未预期异常（仅输出一行明确提示，严禁打印堆栈）。

## 子命令

- `quine init`：幂等创建 `quine-data/{events,views,.cache}`、`quine-data/config.json`（默认 `{"redaction": "on", "telemetry": "on"}`）与 `.gitignore`（内容为 `.cache/` 与 `telemetry/`），不覆盖已有文件。
- `quine apply [--file F] [--actor-type ai|human] [--actor-id ID] [--model M] [--commit --expect-digest D] [--allow-sensitive "理由"]`：推荐的高层批量写入命令（`schema: "quine-ops/1"`）。从 `--file` 或 `stdin` 读取操作文件，按“命令行参数 > `QUINE_ACTOR_TYPE/ID/MODEL` 环境变量 > 默认 `{"type":"ai","id":"unspecified"}`（输出一行提示）”解析执行者，自动补全 `id`、`ts`（同批事件依次递增 `1` 毫秒）、`causes` 与 `file_sha256`，并在 `telemetry="on"` 时向 `quine-data/telemetry/apply.jsonl` 追加一行隐私安全的调用摘要。
  - 默认只读预览：按顺序在内存状态上校验全部操作（后续操作可引用同批前序操作新建的节点；任一失败则整体拒绝、零写入并以退出码 `1` 报告从 1 开始的操作序号及原因），输出操作总数、新建节点、被人工闸门标记的操作、每个操作解析后的 `source`，以及基于“规范化操作列表 + actor”计算的 SHA-256 `digest`。
  - 指定 `--commit --expect-digest <D>` 时，在文件锁内按当前磁盘状态重新校验并核对 `<D>`（不一致则拒绝写入、退出 `1`），通过后一次性写入全部事件并 `fsync`。
- `quine ops-schema`：输出 `quine-ops/1` 格式规范以及全部 20 种操作的必填/可选字段与规则说明（`add_node`、`assert_fact`、`add_question`、`answer_question`、`drop_question`、`revise_node`、`promote`、`deprecate_node`、`add_evidence`、`retract_evidence`、`raise_defeater`、`resolve_defeater`、`record_search`、`link`、`resolve_edge`、`link_under`、`resolve_under`、`define_option`、`set_option_state`、`reaffirm`）。
- `quine ops-example [操作名]`：输出可直接使用的 `quine-ops/1` 示例 JSON（可指定单个操作名或省略输出起步流程示例）。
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
  - **WARN**（无 ERROR 时退出 `0`）：`NEEDS_REVIEW`、`review_due`、证据 `scope` 冲突、重新提议被否决的边未带 `reopen_reason`、证据文件哈希已变（`STALE`，含 `excerpt` 是否仍存在）、`source.kind=conversation_summary` 事件、`NO_CONFIRMATION`（缺 `source.confirmation` 的旧 AI `human_utterance` 事件）、`TESTIMONY_NO_BASIS`（缺 `basis`/`certainty` 的旧 `testimony`）、`HEARSAY_ONLY`（仅由 `told_by` 口头证言支撑的 `fact` 节点）、`OPEN_QUESTION_BLOCKS`（被未决问题经 `confirmed depends` 阻塞的 `decision` 节点）、`QUOTE_REUSED`（启发式警告：空白规范化后的同一 `confirmation.quote` 被复用于 `>= 3` 条人工闸门事件且跨 `>= 2` 个不同 subject，仅输出涉及事件数与前 3 个事件 ID，绝不回显引文内容）、`QUOTE_NOT_FOUND`（`source.ref` 为仓库相对路径且 `source.quote` 或不同于它的 `source.confirmation.quote` 未唯一命中）、`QUOTE_NOT_IN_TRANSCRIPT`（传入 `--transcript` 时，AI 写入的 `human_utterance` 原话或确认引文未在 `role=user` 消息中命中，仅显示事件 ID 与数量，绝不回显内容）、现有日志中的 `SENSITIVE_PATTERN` 命中（按模式聚合，只显示事件 ID 与模式名，绝不显示命中内容），以及未决（`proposed`/`investigating`）边。
- `quine render`：生成 `quine-data/views/tree.md` 与 `quine-data/views/cards.md`。
- `quine doctor`：报告 Python 版本、SQLite 版本、FTS5 可用性及 `quine-data` 状态。
