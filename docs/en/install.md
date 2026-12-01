# Installing Quine (`quine-belief`)

> **Requirements:** Python `>= 3.12` (stdlib-only core; zero third-party runtime dependencies).

## 1. Install from a Local Clone (Verified)

```bash
git clone https://github.com/yeleo/Quine.git
cd Quine
pip install .
quine --json doctor
```

- **Verification status (`2026-11-28`, Windows `Python 3.14.9` clean `venv`):**
  - Built wheel `quine_belief-0.4.0-py3-none-any.whl` and installed `quine-belief-0.4.0` via `pip install .` (`exit 0`).
  - Verified installed `quine` console script via `quine --json doctor` (`exit 0`, `"fts5_available": true`).
- **Post-push fresh clone verification (`2026-12-01`, Windows `Python 3.14.9` clean `venv`, `origin/main` `ba52471`):**
  - Ran `git clone https://github.com/yeleo/Quine.git` (`exit 0`), `pip install .` (`quine-belief-0.4.2`, `exit 0`), and `quine --json doctor` (`exit 0`, `"fts5_available": true`).
  - Verified end-to-end temp project workflow: `quine --root <proj> --lang en --json init` (`exit 0`) -> `quine apply --file ops.json` preview (`exit 0`, `"committed": false`) -> `quine apply --file ops.json --commit --expect-digest <digest>` (`exit 0`, `"committed": true`, `"appended_count": 3`) -> `quine check` (`exit 0`, `"error_count": 0`).
- **Editable development install (not separately re-verified on `0.4.x`):** `pip install -e .` (or run directly without installing via `PYTHONPATH=src python -m quine_belief --help`).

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
PYTHONPATH=src python -S -I -m quine_belief --json doctor
```

Quine's core imports only the Python standard library and works cleanly under `-S -I` isolated execution.
