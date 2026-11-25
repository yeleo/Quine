# dtree (v2)

[中文文档](README.zh-CN.md)

**dtree** is an open-source, fact-grounded collaborative decision tree governance engine. Any LLM paired with `dtree` can work alongside humans starting from verifiable facts, derive confidence and validity deterministically, and iterate continuously as environments change.

## Core Principles

- **Stdlib-only core**: `src/dtree/` uses only the Python standard library (`>= 3.12`), with zero third-party runtime dependencies (no PyYAML). Optional extensions belong in `extras` (none implemented in v2 milestone T1).
- **Append-only source of truth**: Decisions, facts, goals, conjectures, evidence, defeaters, searches, and edges live in `dtree-data/events/YYYY-MM.jsonl`.
- **Rebuildable SQLite projection**: `dtree-data/.cache/projection.sqlite` indexes nodes, edges, evidence, defeaters, cards, and FTS5/LIKE search, and can be deleted and rebuilt at any time.
- **CLI + JSON contract**: All commands support `--root`, `--lang {en,zh}`, and `--json` (`"schema_version": "2.0"`). No IDE plugins or MCP servers in core.
- **Tool/Data separation**: The `dtree` tool repository is independent from any project's `dtree-data/` directory.

## Installation & Requirements

- Python `>= 3.12` (tested matrix target: 3.12, 3.13, 3.14, 3.15).
- Distribution placeholder name in `pyproject.toml`: `dtree-governance` (*PyPI availability unverified*). Import package name: `dtree`.

Run directly from source without external dependencies:

```bash
PYTHONPATH=src python -m dtree doctor
```

## Quick Start

```bash
# 1. Initialize project data directory
python -m dtree init --root /path/to/project

# 2. Append events (e.g. bootstrap seed)
python -m dtree append --root /path/to/project --file seed/seed.jsonl

# 3. Rebuild SQLite projection
python -m dtree rebuild --root /path/to/project

# 4. Inspect node, conclusion card, impact, and invariants
python -m dtree show F3 --root /path/to/project
python -m dtree card F5 --root /path/to/project --json
python -m dtree impact D9 --root /path/to/project --simulate deprecate
python -m dtree check --root /path/to/project
python -m dtree render --root /path/to/project --lang en
```

## Documentation

- [Data Model & Derivation Rules](docs/en/data-model.md)
- [CLI Reference & Exit Codes](docs/en/cli.md)
- [Contributing (DCO + AI Disclosure)](CONTRIBUTING.md)

## License

Licensed under the [Apache License, Version 2.0](LICENSE). All contributions require Developer Certificate of Origin (DCO) sign-off and explicit AI participation disclosure; see [CONTRIBUTING.md](CONTRIBUTING.md) and [NOTICE](NOTICE).
