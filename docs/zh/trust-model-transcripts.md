<!-- source-sha256: de7225ffc8fb2922c216550785fe2f5253a8b4fc1319253ee89d7ce78f1867ee -->
# 本机对话记录存储调研与 `quine check --transcript`

> 调研日期：`2026-12-01`。以下结论严格依据官方文档、上游开源仓库源码与在本机的只读实测；在本机无法实测的项目均明确标注**未验证**。

## 1. 各平台在本机是否保存对话记录（位置与格式）

| 平台 | 是否本地保存 | 官方文档 / 实测位置 | 格式与结构摘要 | 本机实测状态（`2026-12-01`） |
| --- | --- | --- | --- | --- |
| **Antigravity** | **是** | App：`~/.gemini/antigravity/brain/<conversationId>/.system_generated/logs/transcript.jsonl`（及 `transcript_full.jsonl`），另有 `conversations/<conversationId>.db` 与 `conversation_summaries.db`。CLI / IDE：`~/.gemini/antigravity-cli/...`、`~/.gemini/antigravity-ide/...` | JSONL，条目的 `type` 为 `{USER_INPUT, PLANNER_RESPONSE, GENERIC, SYSTEM_MESSAGE}`（含 `step_index`、`source`、`status`、`created_at`、`content`、`thinking`、`tool_calls` 等），并伴随 SQLite 3 数据库（含 `trajectory_meta`、`steps`、`conversations_fts` 等表）。 | **App 已在本机实测**：`C:\Users\yeleo\.gemini\antigravity\` 存在上述文件与 SQLite 3 库；CLI 与 IDE 路径（`antigravity-cli`、`antigravity-ide`）仅见于官方 hooks 文档，在本机**未验证**。 |
| **Claude Code** | **是**（可配置关闭） | 默认：`~/.claude/projects/<project>/<session-id>.jsonl`（`<project>` 为工作目录将非字母数字替换为 `-`，超过 200 字符截断并附加路径哈希）。受 `CLAUDE_CONFIG_DIR`、`CLAUDE_CODE_PROJECT_DIR_NAME`、`cleanupPeriodDays`（默认 30 天）、`--no-session-persistence`、`CLAUDE_CODE_SKIP_PROMPT_HISTORY` 控制。 | UTF-8 JSONL（每行为一条消息、工具调用/结果、模型请求或元数据记录；官方文档明确说明内部条目格式会随版本变化，建议用 `/export` 或脚本接口读取）。 | **本机未验证**（Windows 与 WSL 均未安装 `claude`，且不存在 `~/.claude` 目录）；路径与行为依据官方文档（`2026-12-01`）。 |
| **OpenAI Codex** | **是**（可配置关闭） | 默认 `$CODEX_HOME`（`~/.codex/`）：单次会话 rollout 位于 `~/.codex/sessions/YYYY/MM/DD/rollout-<timestamp>-<conversation_id>.jsonl`（另有 `archived_sessions/` 与 `~/.codex/history.jsonl`，受 `history.persistence = save-all \| none` 及 `history.max_bytes` 控制）。 | JSONL（每行为 `RolloutLine` 对象；上游 `codex-rs/rollout/src/compression.rs` 支持后台压缩为 `.jsonl.zst` zstd 归档）。 | **本机未验证**（Windows 与 WSL 均未安装 `codex`，且不存在 `~/.codex` 目录）；路径与格式依据官方文档及 `openai/codex` 源码（`2026-12-01`）。 |
| **DeepSeek Harness (`dsh`)** | **是** | 默认 `$DSH_HOME`（`~/.dsh`）：`<root>/--<normalized-cwd>--/<encoded-session-id>/session.jsonl.zstd`（当 `compression: 'none'` 时为纯文本 `session.jsonl`；另有版本化文件名 `session.v1..v3.jsonl[.zstd]`）。 | 默认采用 Zstandard 压缩的 UTF-8 JSONL（魔数 `28 b5 2f fd`，可选明文 JSONL）。逻辑 `SessionEvent` 行含 `type`（如 `session`、`turn/start`、`step/start`、`user/message` 含 `data.{content,id,role,source}`、`assistant/chunk` 含 `data.{chunk,step,turn}` 等）。 | **已在本机实测**：`C:\Users\yeleo\.dsh\sessions\` 下确认存在 `session.jsonl.zstd`（通过 Python 3.14 `compression.zstd` 只读解压核实结构）并对照 `deepseek-ai/deepseek-harness` 源码；闭源桌面端是否存在额外覆盖逻辑：**未验证**。 |

### 已核查的官方文档与源码出处（`2026-12-01`）

- **Antigravity：** `https://antigravity.google/docs/hooks.md`（`transcriptPath` 字段与 `<app_data_dir>/brain/<conversationId>/.system_generated/logs/transcript.jsonl`）。
- **Claude Code：** `https://code.claude.com/docs/en/sessions.md`（"Where transcripts are stored"）、`https://code.claude.com/docs/en/hooks.md`（`transcript_path`）与 `https://code.claude.com/docs/en/cli-reference.md`。
- **OpenAI Codex：** `https://learn.chatgpt.com/docs/config-file/config-reference.md`（`history.persistence`、`history.max_bytes`）、`https://learn.chatgpt.com/docs/hooks.md`（`transcript_path`）与 `https://github.com/openai/codex`（`codex-rs/rollout/src/recorder.rs`、`compression.rs`、`lib.rs`、`codex-rs/core/src/config/mod.rs`）。
- **DeepSeek Harness (`dsh`)：** `https://github.com/deepseek-ai/deepseek-harness`（`packages/session/session-persistence-jsonl/README.md`、`.agents/notes/archived/architecture/2026-07-19-zstandard-jsonl-session-logs.md`、`2026-07-24-project-session-directories.md`、`docs/user/session-control.md`）。

---

## 2. 可选对话记录核验：`quine check --transcript FILE`

由于各宿主平台各自采用带版本演进的私有结构、SQLite/Protobuf 或 Zstandard 压缩格式，Quine 零第三方依赖的核心引擎**不**硬编码特定平台解析器，也**不**自动扫描 `~/.gemini`、`~/.claude`、`~/.codex` 或 `~/.dsh`。`quine check` 提供可重复传入的 `--transcript FILE` 参数，接受规范化 JSONL 格式：

```json
{"role":"user","text":"仅用标准库，不引入第三方依赖。"}
{"role":"assistant","content":[{"type":"text","text":"复述：..."}]}
{"role":"user","content":[{"type":"text","text":"确认，记下这条约束。"}]}
```

- **输入格式（JSONL）：** 每个非空行须为 JSON 对象，含 `role`（`user` | `assistant` | `system`）与 `text` 或 `content`（字符串，或包含 `text` 字符串字段的对象列表，列表片段以空格拼接）。
- **核验规则：** 对事件日志中所有 `actor.type == "ai"` 且 `source.kind == "human_utterance"` 的事件，其 `source.quote` 与 `source.confirmation.quote`（包括 `same_as_quote=true` 解析后的引文，经空白规范化后）均须在传入的 `--transcript` 文件的至少一条 `role == "user"` 消息中命中（子串匹配）。
- **诊断警告（`WARN [QUOTE_NOT_IN_TRANSCRIPT]`）：** 未命中时按事件聚合报 `WARN [QUOTE_NOT_IN_TRANSCRIPT]`，**仅显示事件 ID 与数量**，绝不回显原话或对话记录内容。
- **未传入 `--transcript`：** 行为与此前版本完全一致，不读取任何对话记录文件。

## 3. 适用范围与已知局限（含 `dogfood` 说明）

1. **为什么本仓库 `dogfood` 无法用此检查验证：** 本仓库 `dogfood/` 中作者的原话来自作者与评审者/任务书之间的多轮对话（位于当前 AI 宿主可读取的对话记录之外），因此 `dogfood` 无法通过 `--transcript` 验证。该检查适用于**“作者只与单一宿主 AI 对话”**、且可将宿主会话导出或转换到规范化 JSONL 的工作流。
2. **需外部预处理：** 各宿主原始日志（`Antigravity` `USER_INPUT`、`Claude Code` 内部格式、`Codex` `RolloutLine`、`DeepSeek Harness` `.jsonl.zstd`）需先经轻量脚本转换为 `{role, text|content}` JSONL 后再传入 `--transcript`。
3. **子串匹配启发式边界：** 对极短回复（如 `"A"`）在 `role == "user"` 消息池中做子串匹配存在漏判/误放行可能，且无法识别跨轮次借用无关历史回复的情况。
4. **本地文件信任边界：** 与 `actor` 和 `source.confirmation` 相同，`--transcript` 用于防 AI 无意越界或漏记与事后复核；若进程同时拥有修改事件日志和对话文件的完整本地权限，仍需依赖代码评审与分支保护。
