<!-- source-sha256: 6c0ce91c098f5814be3d097211f3b867818071265cf53aad6db9683bfb9a1eb9 -->
# Quine 平台适配器说明

本文档说明 Quine 如何在不同 AI 编码平台暴露协作协议与 CLI 命令；所有适配器均不注册 MCP 服务器（不写 `mcp_config.json`，CLI + JSON 是唯一对外接口）。

## Antigravity 适配器格式说明

- 根据 Antigravity 内置文档（`skills.md` / `plugin/SKILL.md`）核实，`SKILL.md` 的 YAML frontmatter 支持字段为 `name`（可选，默认取目录名）与 `description`（必填，用于渐进式触发匹配）。
- 本技能不注册 MCP 服务器或 `mcp_config.json`，所有交互均通过 `quine` CLI（`--json` / `--lang`）完成。
