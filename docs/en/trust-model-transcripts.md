# Local Transcript Storage Survey & `quine check --transcript`

> Audit date: `2026-12-01`. Findings below combine official platform documentation / upstream open-source repositories with read-only local host checks. Any item not directly observable on this machine is marked **Unverified**.

## 1. Platform Survey: Does the Host Save Conversation Transcripts Locally?

| Platform | Saved Locally? | Documented / Observed Location | Format & Schema Summary | Local Verification Status (`2026-12-01`) |
| --- | --- | --- | --- | --- |
| **Antigravity** | **Yes** | App: `~/.gemini/antigravity/brain/<conversationId>/.system_generated/logs/transcript.jsonl` (`transcript_full.jsonl`), plus `conversations/<conversationId>.db` and `conversation_summaries.db`. CLI / IDE: `~/.gemini/antigravity-cli/...`, `~/.gemini/antigravity-ide/...` | JSONL with `type` in `{USER_INPUT, PLANNER_RESPONSE, GENERIC, SYSTEM_MESSAGE}` (`step_index`, `source`, `status`, `created_at`, `content`, `thinking`, `tool_calls`), plus SQLite 3 databases (`trajectory_meta`, `steps`, `conversations_fts`, etc.). | **App verified locally** under `C:\Users\yeleo\.gemini\antigravity\`. CLI & IDE paths (`antigravity-cli`, `antigravity-ide`): **Unverified** locally (documented in official hooks docs only). |
| **Claude Code** | **Yes** (configurable) | Default: `~/.claude/projects/<project>/<session-id>.jsonl` (`<project>` = cwd with non-alphanumerics replaced by `-`; truncated to 200 chars + path hash). Configurable via `CLAUDE_CONFIG_DIR`, `CLAUDE_CODE_PROJECT_DIR_NAME`, `cleanupPeriodDays` (30-day default), `--no-session-persistence`, `CLAUDE_CODE_SKIP_PROMPT_HISTORY`. | UTF-8 JSONL (one message, tool use/result, model request, or metadata entry per line; official docs note the internal entry format changes between versions and recommend `/export` or script interfaces). | **Unverified locally** (`claude` CLI not installed on Windows or WSL; neither `~/.claude` exists locally). Location and behavior verified from official docs (`2026-12-01`). |
| **OpenAI Codex** | **Yes** (configurable) | Default `$CODEX_HOME` (`~/.codex/`): per-session rollouts under `~/.codex/sessions/YYYY/MM/DD/rollout-<timestamp>-<conversation_id>.jsonl` (plus `archived_sessions/` and `~/.codex/history.jsonl` controlled by `history.persistence = save-all \| none` and `history.max_bytes`). | JSONL (`RolloutLine` objects; optional `.jsonl.zst` zstd compression worker in upstream `codex-rs/rollout/src/compression.rs`). | **Unverified locally** (`codex` CLI not installed on Windows or WSL; neither `~/.codex` exists locally). Path and format verified from official docs and `openai/codex` source (`2026-12-01`). |
| **DeepSeek Harness (`dsh`)** | **Yes** | Default `$DSH_HOME` (`~/.dsh`): `<root>/--<normalized-cwd>--/<encoded-session-id>/session.jsonl.zstd` (`session.jsonl` when `compression: 'none'`; versioned `session.v1..v3.jsonl[.zstd]`). | Zstandard-compressed UTF-8 JSONL by default (`28 b5 2f fd` frame magic; raw JSONL optional). `SessionEvent` records use `type` (`session`, `turn/start`, `step/start`, `user/message` with `data.{content,id,role,source}`, `assistant/chunk` with `data.{chunk,step,turn}`, etc.). | **Verified locally** under `C:\Users\yeleo\.dsh\sessions\` (read-only zstd decompression via Python 3.14 `compression.zstd`) and in `deepseek-ai/deepseek-harness`. Closed-source desktop app overrides (if any): **Unverified**. |

### Official Sources Checked (`2026-12-01`)

- **Antigravity:** `https://antigravity.google/docs/hooks.md` (`transcriptPath` field and `<app_data_dir>/brain/<conversationId>/.system_generated/logs/transcript.jsonl`).
- **Claude Code:** `https://code.claude.com/docs/en/sessions.md` ("Where transcripts are stored"), `https://code.claude.com/docs/en/hooks.md` (`transcript_path`), and `https://code.claude.com/docs/en/cli-reference.md`.
- **OpenAI Codex:** `https://learn.chatgpt.com/docs/config-file/config-reference.md` (`history.persistence`, `history.max_bytes`), `https://learn.chatgpt.com/docs/hooks.md` (`transcript_path`), and `https://github.com/openai/codex` (`codex-rs/rollout/src/recorder.rs`, `compression.rs`, `lib.rs`, `codex-rs/core/src/config/mod.rs`).
- **DeepSeek Harness (`dsh`):** `https://github.com/deepseek-ai/deepseek-harness` (`packages/session/session-persistence-jsonl/README.md`, `.agents/notes/archived/architecture/2026-07-19-zstandard-jsonl-session-logs.md`, `2026-07-24-project-session-directories.md`, `docs/user/session-control.md`).

---

## 2. Optional Transcript Verification: `quine check --transcript FILE`

Because every host platform writes transcripts in its own versioned, proprietary, or compressed format, Quine's stdlib-only core does **not** hardcode host-specific parsers or implicitly read `~/.gemini`, `~/.claude`, `~/.codex`, or `~/.dsh`. Instead, `quine check` provides a repeatable `--transcript FILE` option taking a normalized JSONL format:

```json
{"role":"user","text":"Use stdlib only; no third-party dependencies."}
{"role":"assistant","content":[{"type":"text","text":"Read-back: ..."}]}
{"role":"user","content":[{"type":"text","text":"Confirmed, record that constraint."}]}
```

- **Input schema (JSONL):** Each non-empty line must be a JSON object with `role` in `{"user", "assistant", "system"}` and `text` or `content` (either a string or a list of segment objects whose `text` string fields are joined with single spaces).
- **Check rule:** For every log event with `actor.type == "ai"` and `source.kind == "human_utterance"`, both `source.quote` and `source.confirmation.quote` (including resolved `same_as_quote=true`, after whitespace normalization) must appear as a substring inside at least one `role == "user"` message across the supplied `--transcript` file(s).
- **Diagnostic (`WARN [QUOTE_NOT_IN_TRANSCRIPT]`):** Any unmatched event emits an aggregated `WARN [QUOTE_NOT_IN_TRANSCRIPT]` displaying **only event IDs and counts**—never echoing quote text or transcript contents.
- **No `--transcript` supplied:** `quine check` behaves identically to prior versions with zero transcript I/O.

## 3. Scope & Known Limitations (Including `dogfood`)

1. **Why `dogfood` cannot be verified with `--transcript`:** In this repository's `dogfood/` store, the author's verbatim quotes originated across multiple out-of-band conversations between the author and the reviewer/task books (outside any single host AI transcript file readable by Quine). Therefore `dogfood` cannot be audited against a single `--transcript` file. `--transcript` targets the **"single human conversing with one host AI"** workflow, where the session transcript can be exported/normalized to JSONL.
2. **External normalization required:** Host logs (`Antigravity` `USER_INPUT`, `Claude Code` internal entries, `Codex` `RolloutLine`, `DeepSeek Harness` `.jsonl.zstd`) must be converted to `{role, text|content}` JSONL before passing `--transcript`.
3. **Substring matching boundary:** Checking normalized substring containment in pooled `role == "user"` messages can still yield false positives on very short reply strings (e.g., `"A"`) and cannot detect out-of-context reuse across different turns in the same session.
4. **Local file trust boundary:** Like `actor` and `source.confirmation`, `--transcript` improves auditability against accidental AI fabrication/drift, but cannot defeat a writer with full local filesystem access who edits both the event log and the transcript file.
