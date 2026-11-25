<!-- source-sha256: f7c42a67764b33fc9e9be5de98ff7d20f5e34293aab7a4e1a81515b721d05cdb -->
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

- `quine init`：幂等创建 `quine-data/{events,views,.cache}` 与 `.gitignore`（内容为 `.cache/`），不覆盖已有文件。
- `quine append [--file F]`：从文件或 `stdin` 读取并校验 JSON/JSONL 事件，自动补全 `id`、`ts` 与 `file_sha256`，并通过 `O_APPEND` 原子写入 `quine-data/events/YYYY-MM.jsonl`。
- `quine rebuild [--full]`：默认从重放游标增量更新 `projection.sqlite`；指定 `--full` 或日志与游标不一致时自动全量重建。重放遇到未知事件类型或 `schema_v` 时报 `ERROR` 并跳过该行而不崩溃。
- `quine show <ID> [--now ISO]`：输出节点 `<ID>` 的完整派生状态。
- `quine card <ID>`：输出结论卡 `{id, kind, statement, scope, confidence, validity, depends, evidence_counts, status_digest}`，其中 `status_digest` 为 `(validity, confidence, last_event, 上游 digest)` 的 SHA-256。
- `quine card --verify <ID> <digest>`：摘要一致退出 `0`，否则退出 `1`。
- `quine impact <ID> [--simulate refute|deprecate]`：纯只读影响分析，区分 `will_be_out`（经 `confirmed depends` 传递）与 `possible`（经 `proposed`/`investigating` 边），均附带关联证据计数。
- `quine check [--now ISO] [--verbose]`：直接基于事件日志和磁盘证据文件执行完整校验。人读输出按 `code` 聚合（每个 code 一行，最多显示 3 个示例）；`--verbose` 输出全部。JSON 输出保留完整的 `errors`、`warnings` 与 `findings` 列表，并附带 `counts` 汇总。
  - **ERROR**（退出 `1`）：信封/载荷校验失败、事件引用悬空、`confirmed depends` 环路、活跃 `conflict`、`NODE_OUT_UNRESOLVED`（未废弃且非 `refuted` 的节点因上游失效而处于 `out`，并输出失效链）、`file_sha256` 未变时 `excerpt` 不再唯一命中、活跃证据文件缺失或路径越界、重放未知类型/版本。
  - **WARN**（无 ERROR 时退出 `0`）：`review_due`、证据 `scope` 冲突、重新提议被否决的边未带 `reopen_reason`、证据文件哈希已变（`STALE`，含 `excerpt` 是否仍存在）、`source.kind=conversation_summary` 事件、未决（`proposed`/`investigating`）边。
- `quine render`：生成 `quine-data/views/tree.md` 与 `quine-data/views/cards.md`。
- `quine doctor`：报告 Python 版本、SQLite 版本、FTS5 可用性及 `quine-data` 状态。
