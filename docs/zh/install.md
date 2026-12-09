<!-- source-sha256: 2d69999fa5cf90181c72e4d6cfa19d411be8d708326d2824e98dadba11be723b -->
# 安装 Quine（`quine-belief`）

> **环境要求：** Python `>= 3.12`（核心引擎仅使用标准库，零第三方运行时依赖）。

## 1. 从本地克隆目录安装（已实测验证）

请先创建并激活干净的虚拟环境：

```bash
git clone https://github.com/yeleo/Quine.git
cd Quine
# Linux / macOS / WSL：
python3 -m venv .venv
source .venv/bin/activate
# Windows PowerShell（或 CMD 下使用 .venv\Scripts\activate.bat）：
# py -3.12 -m venv .venv
# .venv\Scripts\Activate.ps1

pip install .
quine --json doctor
```

- **Debian / Ubuntu / WSL 说明：** 若执行 `python3 -m venv .venv` 因缺少 `ensurepip` 或 `python3-venv` 而失败，请先安装系统包再重建虚拟环境（`sudo apt update && sudo apt install -y python3-venv`，或安装与当前 Python 次版本匹配的 `python3.<minor>-venv`）。

- **实测验证记录（`2026-11-28`，Windows `Python 3.14.9` 独立 `venv` 虚拟环境）：**
  - 在仓库根目录执行 `pip install .`，成功构建 `quine_belief-0.4.0-py3-none-any.whl` 并安装 `quine-belief-0.4.0`（退出码 `0`）。
  - 运行安装后的可执行入口 `quine --json doctor`，正常返回（退出码 `0`，`"fts5_available": true`）。
- **推送后全新克隆验证（`2026-12-01`，Windows `Python 3.14.9` 独立 `venv`，`origin/main` `ba52471`）：**
  - 执行 `git clone https://github.com/yeleo/Quine.git`（退出码 `0`）、`pip install .`（安装 `quine-belief-0.4.2`，退出码 `0`）与 `quine --json doctor`（退出码 `0`，`"fts5_available": true`）。
  - 在临时项目走通完整工作流：`quine --root <proj> --lang en --json init`（退出码 `0`）→ `quine apply --file ops.json` 预览（退出码 `0`，`"committed": false`）→ `quine apply --file ops.json --commit --expect-digest <digest>` 提交（退出码 `0`，`"committed": true`，`"appended_count": 3`）→ `quine check`（退出码 `0`，`"error_count": 0`）。
- **可编辑开发模式（已在 `0.5.0` 上验证）：** `pip install -e .`（或免安装直接运行 `PYTHONPATH=src python -m quine_belief --help`）。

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
python -S -I -c "import sys; sys.path.insert(0, 'src'); from quine_belief.cli.main import main; raise SystemExit(main(['--json', 'doctor']))"
```

Quine 核心仅导入 Python 标准库，支持在 `-S -I` 隔离环境中运行。注：`-I` 会忽略 `PYTHONPATH` 且不把当前工作目录加入 `sys.path`，`-S` 会跳过 `site`（`site-packages`），因此改用 `-c` 显式仅将仓库 `'src'` 加入 `sys.path`，从而在不依赖 `PYTHONPATH` 的情况下完成零依赖校验。

## 4. 实测验证状态（`0.5.0` / `main` `ee642c4`）

于 `2026-12-09` 基于 `main`（`ee642c4d01ee319bebaf4a8e5bf6c7b46411aa38`，包版本 `quine-belief 0.5.0`）重新逐项验证：

- **干净 `venv` + `pip install .`（`Windows`、`Python 3.13.18`）：** 已验证通过（构建 `quine_belief-0.5.0-py3-none-any.whl`，`quine --version` 输出 `quine 0.5.0`，`quine --json doctor` 返回 `ok=true`、`sqlite_version="3.54.1"`、`fts5_available=true`，退出码 `0`）。
- **可编辑安装 `pip install -e .`（`Windows`、`Python 3.13.18`）：** 已验证通过（`quine_belief-0.5.0-0.editable-py3-none-any.whl`，`quine --version` 输出 `quine 0.5.0`，`quine --json doctor` 返回 `fts5_available=true`，退出码 `0`）。
- **从 GitHub 直接安装 `pip install git+https://github.com/yeleo/Quine`（`Windows`、`Python 3.13.18`）：** 已验证通过（解析至 `ee642c4d01ee319bebaf4a8e5bf6c7b46411aa38` 并构建安装 `quine-belief 0.5.0`，`quine --json doctor` 返回 `fts5_available=true`，退出码 `0`）。
- **隔离运行 `-S -I`（`python -S -I -c ...`）：** 在 `Windows`（`Python 3.13.18`、`SQLite 3.54.1`、`fts5_available=true`，退出码 `0`）与 `WSL`（`Python 3.14.4`、`SQLite 3.46.1`、`fts5_available=true`，退出码 `0`）均已验证通过。
- **五分钟上手完整流程（`Windows`、`Python 3.13.18`）：** 已验证通过（`init` → `ops-example` → `ops-schema` → `apply` 预览 `committed=false` → `apply --commit --expect-digest <digest>` 返回 `committed=true`、`appended_count=5` → `check` 返回 `error_count=0`、`warning_count=0`，退出码 `0`）。
- **WSL `venv` / `pip install .`：** **未验证**（当前 WSL `Python 3.14.4` 环境未安装 `python3.14-venv` / `ensurepip`，执行 `python3 -m venv` 直接失败）。
- **PyPI 安装（`pip install quine-belief`）：** **未验证**（`quine-belief 0.5.0` 尚未发布到 PyPI）。
