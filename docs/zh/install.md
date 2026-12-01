<!-- source-sha256: 9adeedb56460ced7777577defb0a37e88d6332eb197563323b22936790229cb7 -->
# 安装 Quine（`quine-belief`）

> **环境要求：** Python `>= 3.12`（核心引擎仅使用标准库，零第三方运行时依赖）。

## 1. 从本地克隆目录安装（已实测验证）

```bash
git clone https://github.com/yeleo/Quine.git
cd Quine
pip install .
quine --json doctor
```

- **实测验证记录（`2026-11-28`，Windows `Python 3.14.9` 独立 `venv` 虚拟环境）：**
  - 在仓库根目录执行 `pip install .`，成功构建 `quine_belief-0.4.0-py3-none-any.whl` 并安装 `quine-belief-0.4.0`（退出码 `0`）。
  - 运行安装后的可执行入口 `quine --json doctor`，正常返回（退出码 `0`，`"fts5_available": true`）。
- **推送后全新克隆验证（`2026-12-01`，Windows `Python 3.14.9` 独立 `venv`，`origin/main` `ba52471`）：**
  - 执行 `git clone https://github.com/yeleo/Quine.git`（退出码 `0`）、`pip install .`（安装 `quine-belief-0.4.2`，退出码 `0`）与 `quine --json doctor`（退出码 `0`，`"fts5_available": true`）。
  - 在临时项目走通完整工作流：`quine --root <proj> --lang en --json init`（退出码 `0`）→ `quine apply --file ops.json` 预览（退出码 `0`，`"committed": false`）→ `quine apply --file ops.json --commit --expect-digest <digest>` 提交（退出码 `0`，`"committed": true`，`"appended_count": 3`）→ `quine check`（退出码 `0`，`"error_count": 0`）。
- **可编辑开发模式（`0.4.x` 未单独复测）：** `pip install -e .`（或免安装直接运行 `PYTHONPATH=src python -m quine_belief --help`）。

## 2. 直接从 GitHub 安装（已实测验证）

```bash
pip install git+https://github.com/yeleo/Quine
quine --json doctor
```

- **实测验证记录（`2026-12-01`，Windows `Python 3.14.9` 独立 `venv`，`origin/main` `ba52471`）：**
  - 执行 `pip install git+https://github.com/yeleo/Quine`（退出码 `0`，将 `https://github.com/yeleo/Quine` 解析到提交 `ba524711710e21262b193795553fd581b0b6fdd1` 并构建安装 `quine-belief-0.4.2`）。
  - 运行安装后的入口 `quine --root <proj> --lang en --json doctor`（退出码 `0`，`"fts5_available": true`）。

## 3. `-S -I` 零依赖隔离运行

```bash
PYTHONPATH=src python -S -I -m quine_belief --json doctor
```

Quine 核心仅导入 Python 标准库，支持在关闭 site-packages 的隔离环境中运行。
