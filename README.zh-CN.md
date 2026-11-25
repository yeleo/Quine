<!-- source-sha256: 4245e5ef0b388ada9919fe9c861e15be15b77840dc8b49046c08433f28709208 -->
# dtree (v2)

[English README](README.md)

**dtree** 是一个开源的、基于事实共同推演决策树的治理引擎。任何 LLM 配合 `dtree`，都可以与人从可核验的“事实”出发共同推演方案，确定性地派生置信度与有效性，并随着环境变化持续迭代。

## 核心原则

- **核心零第三方依赖**：`src/dtree/` 仅使用 Python 标准库（`>= 3.12`），没有任何第三方运行时依赖（禁止使用 PyYAML）。可选扩展统一隔离到 `extras`（v2 里程碑 T1 暂不实现任何 extras）。
- **追加式唯一真相源**：所有决策、事实、目标、猜想、证据、反驳项、搜索记录与关系边均保存在 `dtree-data/events/YYYY-MM.jsonl`。
- **可重建 SQLite 投影**：`dtree-data/.cache/projection.sqlite` 为节点、边、证据、反驳项、结论卡与 FTS5/LIKE 检索建立索引，可随时删除并通过日志全量或增量重建。
- **CLI + JSON 契约**：所有子命令统一支持 `--root`、`--lang {en,zh}` 与 `--json`（包含 `"schema_version": "2.0"`）。核心不做任何 IDE 适配或 MCP。
- **工具与数据仓库分离**：`dtree` 工具仓库与任意目标项目的 `dtree-data/` 数据目录完全分离。

## 安装与环境要求

- Python `>= 3.12`（CI 目标矩阵：3.12、3.13、3.14、3.15）。
- `pyproject.toml` 中的发行包名占位为 `dtree-governance`（*PyPI 可用性未验证*），Python 导入名为 `dtree`。

无需任何第三方包即可直接从源码运行：

```bash
PYTHONPATH=src python -m dtree doctor
```

## 快速开始

```bash
# 1. 初始化目标项目的数据目录
python -m dtree init --root /path/to/project

# 2. 校验并追加事件（例如导入自举种子数据）
python -m dtree append --root /path/to/project --file seed/seed.jsonl

# 3. 重建 SQLite 投影
python -m dtree rebuild --root /path/to/project

# 4. 查看节点、结论卡、影响面与门禁检查
python -m dtree show F3 --root /path/to/project
python -m dtree card F5 --root /path/to/project --json
python -m dtree impact D9 --root /path/to/project --simulate deprecate
python -m dtree check --root /path/to/project
python -m dtree render --root /path/to/project --lang zh
```

## 文档

- [数据模型与派生规则](docs/zh/data-model.md)
- [CLI 命令参考与退出码](docs/zh/cli.md)
- [贡献指南（DCO + AI 披露）](CONTRIBUTING.md)

## 许可证

采用 [Apache License, Version 2.0](LICENSE) 开源许可证。所有贡献须遵守开发者原创声明（DCO）并明确披露 AI 参与情况，详见 [CONTRIBUTING.md](CONTRIBUTING.md) 与 [NOTICE](NOTICE)。
