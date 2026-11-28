<!-- source-sha256: 0d809a969f6a804820bb5b3209d4590b0d823c6e7f9433442a61b62b31a7d225 -->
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
- **可编辑开发模式（`0.4.0` 未单独复测）：** `pip install -e .`（或免安装直接运行 `PYTHONPATH=src python -m quine_belief --help`）。

## 2. 直接从 GitHub 安装（未验证）

```bash
pip install git+https://github.com/yeleo/Quine
```

- **状态：未验证：仓库尚未推送。** 截至 `2026-11-28`，GitHub 仓库 `https://github.com/yeleo/Quine` 已创建但尚无任何提交（`/commits` 接口返回 `HTTP 409` 空仓库），因此远程 `pip install git+...` 需待首次推送后方可实测验证。

## 3. `-S -I` 零依赖隔离运行

```bash
PYTHONPATH=src python -S -I -m quine_belief --json doctor
```

Quine 核心仅导入 Python 标准库，支持在关闭 site-packages 的隔离环境中运行。
