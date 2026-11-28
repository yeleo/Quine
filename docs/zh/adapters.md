<!-- source-sha256: f5c8916f5283e0a99b2ec0b08097b452a379b833b6a429f8762991bd96b29a49 -->
# Quine 平台适配器说明

本文档说明 Quine 如何在不同 AI 编码平台暴露协作协议与 CLI 命令；所有适配器均严禁注册 MCP 服务器（`adapters/` 下刻意不提供 `mcp_config.json`，CLI + JSON 是唯一对外接口）。

## 单一来源生成工作流

全部平台适配文件均由同一套模板源码生成：

- `adapters/src/agents_snippet.md`：紧凑的双语核心约束片段（不超过 `12` 行，仅当项目存在 `quine-data/` 时生效）。
- `adapters/src/skill_body.md`：共享的 Quine 技能正文（`quine apply` 预览 -> 确认 -> 提交工作流、`ops-schema` 指针与协议红线；绝不向模型手教底层 JSONL 事件信封格式）。
- `adapters/build.py`：纯标准库生成脚本，将模板渲染为 UTF-8 / LF 的 `adapters/AGENTS.md` 与 `adapters/<platform>/...` 文件。

任何修改 `adapters/src/` 或 `adapters/build.py` 之后均须执行：

```text
python adapters/build.py
python adapters/build.py --check
```

## 三层约束模型（Constraint Tiers）

Quine 通过三层互补机制落地工程治理与边界守卫：

1. **Tier 1（提示词约束）：** 各平台项目指令文件（`AGENTS.md` / `CLAUDE.md`）与技能文档（`SKILL.md`）。属于软约束，仅当 `quine-data/` 存在时生效，提醒 Agent 先读后写、默认用 `quine apply` 预览、拿不准先问，并严格区分事实、推论与委托决策。
2. **Tier 2（CLI 硬闸门）：** `quine apply`、`quine append` 与 `quine check`。由代码强制校验事件格式、人工闸门、模糊回复拒绝、`delegated` 仅限决策边界、规范化 SHA-256 `--expect-digest` 提交锁、证据路径沙箱校验与写入前敏感信息扫描。
3. **Tier 3（平台钩子与权限机制——当前仅作核实文档说明）：** 下表与各平台 `STATUS.md` 记录了已从官方文档核实的平台级拦截能力。当前版本**不**自动生成或安装 hook 脚本与权限配置；团队若需阻断大模型直接改写 `quine-data/events/`，可按平台文档手工部署。

## 各平台适配与核实状态（2026-11-28）

每个平台目录均附带 `STATUS.md`，逐项标注官方文档链接、访问日期（`2026-11-28`）与未核实项：

- **Antigravity**（`adapters/antigravity/`）：**已核实。**
  - 技能文件：`adapters/antigravity/skills/quine/SKILL.md`（安装到 `.agents/skills/quine/SKILL.md`，兼容旧版 `.agent/skills/`）。YAML frontmatter 使用已核实的 `name`（可选，默认取目录名）与 `description`（必填，用于渐进式触发匹配）。同时支持通用 `adapters/AGENTS.md`、`GEMINI.md` 及 `.agents/rules/*.md`（`trigger` frontmatter）。
  - Tier 3 参考（仅文档说明）：`.agents/hooks.json`（`SessionStart`、`PreToolUse`、`PostToolUse`、`PreInvocation`、`PostInvocation`、`Stop`）与权限优先级（`Deny > Ask > Allow`）。
- **Claude Code**（`adapters/claude-code/`）：**已核实。**
  - 指令与技能：`adapters/claude-code/CLAUDE.md`（放置于 `./CLAUDE.md` 或 `./.claude/CLAUDE.md`；文档亦支持 `.claude/rules/*.md` 与 `AGENTS.md`）以及 `adapters/claude-code/.claude/skills/quine/SKILL.md`（按官方 `skills.md`，旧版 `.claude/commands/` 已合并入技能机制并支持 `/quine` 触发）。
  - Tier 3 参考（仅文档说明）：`./.claude/settings.json` 中的 `permissions`（`allow`/`ask`/`deny`）与 `hooks`（`PreToolUse`、`PostToolUse`、`SessionStart` 等）。
- **OpenAI Codex**（`adapters/codex/`）：**已核实。**
  - 指令与技能：`adapters/codex/AGENTS.md`（放置于仓库根或子目录的 `AGENTS.md` / `AGENTS.override.md`，受 `project_doc_max_bytes` 默认 `32 KiB` 上限限制）以及 `adapters/codex/.agents/skills/quine/SKILL.md`（`REPO` 作用域 `.agents/skills/<name>/SKILL.md`，通过 `$quine` 或 `/skills` 触发）。
  - Tier 3 参考（仅文档说明）：`.codex/hooks.json`（`SessionStart`、`UserPromptSubmit`、`PreToolUse`、`PermissionRequest`、`PostToolUse`、`Stop`）、`.codex/rules/*.rules`（`prefix_rule`）与 `config.toml`（`approval_policy`、`sandbox_mode`）。
- **DeepSeek Agent Desktop（`deepseek-harness` / `dsh`）**（`adapters/deepseek-agent-desktop/`）：**部分核实。**
  - 基于官方公开仓库 `deepseek-ai/deepseek-harness`（`master` 分支）及文档站核实：项目级指令读取 `AGENTS.md` / `CLAUDE.md`（生成 `adapters/deepseek-agent-desktop/AGENTS.md`），项目级技能位于 `<projectRoot>/.dsh/skills/<name>/SKILL.md`（优先级 rank `100`）或 `.agents/skills/<name>/SKILL.md`（rank `200`），要求 kebab-case `name` 与 `description`（生成 `adapters/deepseek-agent-desktop/.dsh/skills/quine/SKILL.md`）。
  - 未核实 / 无静态配置机制：工具前/后钩子（`tools/pre-execute`）、斜杠命令与审批预设（`ctx.approval`）均为 Cordis TypeScript 插件 API，无已验证的项目级静态 JSON 配置模式；闭源桌面端打包与开发者预览版后续变动无法从公开源码核实，建议同时保留 `adapters/AGENTS.md` 作兜底。

## 扩展新平台

1. 联网查阅目标平台官方文档（指令文件位置、技能 frontmatter 规范、钩子/权限机制），记下文档 URL 与核实日期。
2. 在 `adapters/build.py` 中新增 `_build_<platform>_status()` 函数与 `compute_expected_files()` 输出映射，复用 `adapters/src/agents_snippet.md` 与 `_render_skill_md()`（禁止复制粘贴协议正文）。
3. 执行 `python adapters/build.py` 与 `python adapters/build.py --check`，同步更新 `docs/{en,zh}/adapters.md`，并运行 `python tools/check_docs_parity.py` 与完整单元测试套件。
