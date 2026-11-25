# Contributing to Quine

Thank you for contributing to `Quine` (`quine-belief`)!

## Developer Certificate of Origin (DCO)

All contributions require a Developer Certificate of Origin (DCO) sign-off. By adding a `Signed-off-by` line to every commit message (`git commit -s`), you certify that you have the right to submit the work under the project's Apache-2.0 license, in accordance with DCO 1.1 (`https://developercertificate.org/`):

```text
Signed-off-by: Your Name <your.email@example.com>
```

Use `git commit -s` to add this line automatically.

## AI Participation Disclosure

Because `Quine` is designed for human-AI collaborative reasoning, all contributions MUST explicitly disclose AI participation:

1. **Pull Requests & Issues**: State which AI assistant/model (if any) was used, the scope of AI involvement (e.g., drafting, refactoring, test generation), and how a human contributor verified the output.
2. **Commit Trailers**: When AI meaningfully assisted with a commit, include a trailer such as:
   ```text
   Assisted-by: <Model or Tool Name>
   ```
   alongside your `Signed-off-by:` trailer.
3. **Event Logs**: When recording `Quine` events (`quine append`), accurately set `actor.type` (`human` | `ai` | `system`), `actor.id`, and `actor.model` (when `actor.type` is `ai`).

## Engineering Constraints

- **Core zero dependencies**: Code under `src/quine_belief/` MUST use only the Python standard library (no third-party imports such as `pyyaml`).
- **Python version**: Target `requires-python >= 3.12`; do not rely on syntax or stdlib additions introduced after Python 3.12.
- **Cross-platform I/O**: Explicitly pass `encoding="utf-8"` and `newline="\n"` on file writes; use `pathlib.Path` for paths.
- **Tests**: Add `unittest` coverage under `tests/` and verify both standard runs and `python -S -I` isolated zero-dependency runs.
- **Bilingual documentation**: Keep `README.md` / `README.zh-CN.md` and `docs/en/` / `docs/zh/` synchronized, updating source SHA-256 headers and checking with `python tools/check_docs_parity.py`.
