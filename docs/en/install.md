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
- **Editable development install (not separately re-verified on `0.4.0`):** `pip install -e .` (or run directly without installing via `PYTHONPATH=src python -m quine_belief --help`).

## 2. Install Directly from GitHub (Unverified)

```bash
pip install git+https://github.com/yeleo/Quine
```

- **Status: Unverified — the repository has not been pushed yet.** As of `2026-11-28`, `https://github.com/yeleo/Quine` exists on GitHub with zero commits (`HTTP 409` empty repository on `/commits`), so remote `pip install git+...` cannot yet be executed until the initial push.

## 3. Isolated / Zero-Dependency Verification

```bash
PYTHONPATH=src python -S -I -m quine_belief --json doctor
```

Quine's core imports only the Python standard library and works cleanly under `-S -I` isolated execution.
