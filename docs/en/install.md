# Installing Quine (`quine-belief`)

> **Requirements:** Python `>= 3.12` (stdlib-only core; zero third-party runtime dependencies).

## 1. Install from a Local Clone (Verified)

First create and activate a clean virtual environment:

```bash
git clone https://github.com/yeleo/Quine.git
cd Quine
# Linux / macOS / WSL:
python3 -m venv .venv
source .venv/bin/activate
# Windows PowerShell (or CMD: .venv\Scripts\activate.bat):
# py -3.12 -m venv .venv
# .venv\Scripts\Activate.ps1

pip install .
quine --json doctor
```

- **Debian / Ubuntu / WSL note:** If `python3 -m venv .venv` fails because `ensurepip` or `python3-venv` is missing, install the system venv package first (`sudo apt update && sudo apt install -y python3-venv`, or `python3.<minor>-venv` matching your Python version).

- **Verification status (`2026-11-28`, Windows `Python 3.14.9` clean `venv`):**
  - Built wheel `quine_belief-0.4.0-py3-none-any.whl` and installed `quine-belief-0.4.0` via `pip install .` (`exit 0`).
  - Verified installed `quine` console script via `quine --json doctor` (`exit 0`, `"fts5_available": true`).
- **Post-push fresh clone verification (`2026-12-01`, Windows `Python 3.14.9` clean `venv`, `origin/main` `ba52471`):**
  - Ran `git clone https://github.com/yeleo/Quine.git` (`exit 0`), `pip install .` (`quine-belief-0.4.2`, `exit 0`), and `quine --json doctor` (`exit 0`, `"fts5_available": true`).
  - Verified end-to-end temp project workflow: `quine --root <proj> --lang en --json init` (`exit 0`) -> `quine apply --file ops.json` preview (`exit 0`, `"committed": false`) -> `quine apply --file ops.json --commit --expect-digest <digest>` (`exit 0`, `"committed": true`, `"appended_count": 3`) -> `quine check` (`exit 0`, `"error_count": 0`).
- **Editable development install (verified on `0.5.0`):** `pip install -e .` (or run directly without installing via `PYTHONPATH=src python -m quine_belief --help`).

## 2. Install Directly from GitHub (Verified)

```bash
pip install git+https://github.com/yeleo/Quine
quine --json doctor
```

- **Verification status (`2026-12-01`, Windows `Python 3.14.9` separate clean `venv`, `origin/main` `ba52471`):**
  - Executed `pip install git+https://github.com/yeleo/Quine` (`exit 0`, resolved `https://github.com/yeleo/Quine` to commit `ba524711710e21262b193795553fd581b0b6fdd1`, installed `quine-belief-0.4.2`).
  - Verified installed entrypoint with `quine --root <proj> --lang en --json doctor` (`exit 0`, `"fts5_available": true`).

## 3. Isolated / Zero-Dependency Verification

```bash
python -S -I -c "import sys; sys.path.insert(0, 'src'); from quine_belief.cli.main import main; raise SystemExit(main(['--json', 'doctor']))"
```

Quine's core imports only the Python standard library and works cleanly under `-S -I` isolated execution. Note: `-I` ignores `PYTHONPATH` and omits the current working directory from `sys.path`, while `-S` skips `site` (`site-packages`), so passing `-c` to inject only `'src'` explicitly verifies zero-dependency execution without relying on `PYTHONPATH`.

## 4. Verification Status (`0.5.0` / `main` `ee642c4`)

Re-verified on `2026-12-09` against `main` (`ee642c4d01ee319bebaf4a8e5bf6c7b46411aa38`, package `quine-belief 0.5.0`):

- **Clean `venv` + `pip install .` (`Windows`, `Python 3.13.18`):** Verified (`quine_belief-0.5.0-py3-none-any.whl`, `quine --version` -> `quine 0.5.0`, `quine --json doctor` -> `ok=true`, `sqlite_version="3.54.1"`, `fts5_available=true`, exit `0`).
- **Editable install `pip install -e .` (`Windows`, `Python 3.13.18`):** Verified (`quine_belief-0.5.0-0.editable-py3-none-any.whl`, `quine --version` -> `quine 0.5.0`, `quine --json doctor` -> `fts5_available=true`, exit `0`).
- **GitHub install `pip install git+https://github.com/yeleo/Quine` (`Windows`, `Python 3.13.18`):** Verified (resolved to `ee642c4d01ee319bebaf4a8e5bf6c7b46411aa38`, built `quine-belief 0.5.0`, `quine --json doctor` -> `fts5_available=true`, exit `0`).
- **Isolated `-S -I` check (`python -S -I -c ...`):** Verified on both `Windows` (`Python 3.13.18`, `SQLite 3.54.1`, `fts5_available=true`, exit `0`) and `WSL` (`Python 3.14.4`, `SQLite 3.46.1`, `fts5_available=true`, exit `0`).
- **Five-minute quickstart workflow (`Windows`, `Python 3.13.18`):** Verified (`init` -> `ops-example` -> `ops-schema` -> `apply` preview `committed=false` -> `apply --commit --expect-digest <digest>` `committed=true`, `appended_count=5` -> `check` `error_count=0`, `warning_count=0`, exit `0`).
- **WSL `venv` / `pip install .`:** **Not verified** (`python3 -m venv` failed in the current WSL `Python 3.14.4` environment because `python3.14-venv` / `ensurepip` is not installed).
- **PyPI package install (`pip install quine-belief`):** **Not verified** (`quine-belief 0.5.0` has not been published to PyPI yet).
