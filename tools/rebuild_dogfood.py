#!/usr/bin/env python3
"""Rebuild dogfood/quine-data from seed base events + sorted dogfood/ops/*.json via quine apply --commit."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _ensure_src_on_path() -> None:
    src_dir = str(REPO_ROOT / "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)


def _run_quine(args: list[str]) -> tuple[int, str, str]:
    _ensure_src_on_path()
    from quine_belief.cli.main import main as quine_main

    out_buf = io.StringIO()
    err_buf = io.StringIO()
    with redirect_stdout(out_buf), redirect_stderr(err_buf):
        rc = quine_main(args)
    return rc, out_buf.getvalue(), err_buf.getvalue()


def _append_f10_legacy_testimony(target_root: Path) -> None:
    """Append F10's T4 legacy testimony without fabricating basis/certainty."""
    rc_s, out_s, err_s = _run_quine(["--root", str(target_root), "--json", "show", "F10"])
    if rc_s != 0:
        raise RuntimeError(f"failed to read F10 before legacy testimony append: {out_s} {err_s}")
    f10_data = json.loads(out_s)
    created_ev_id = f10_data["last_event_id"]
    legacy_ev = {
        "actor": {"type": "ai", "id": "quine-t4-bootstrap", "model": "gemini-4"},
        "type": "evidence.added",
        "subject": "F10",
        "payload": {
            "evidence_id": "ev-f10-legacy-t4",
            "kind": "testimony",
            "method": "author statement",
            "result": "supports",
            "observed_at": "2026-11-28T00:00:00Z",
            "reproducible": False,
            "note": 'Author oral testimony on T4 planning: "DeepSeek 公司开发的Agent 桌面程序"',
        },
        "source": {
            "kind": "human_utterance",
            "quote": "DeepSeek 公司开发的Agent 桌面程序",
            "confirmation": {
                "quote": "上面你提出的对我的话的复述都没有问题 确认通过",
                "readback": "dsh 指 DeepSeek Harness,DeepSeek 开源的 Agent 程序。适用范围不限;来源是作者给出官网链接。",
                "first_reaction": "accepted_as_is",
                "rounds": 1,
            },
        },
        "causes": [created_ev_id],
        "schema_v": 2,
    }
    tmp_ev = target_root / "_f10_legacy_testimony.tmp.jsonl"
    try:
        tmp_ev.write_text(json.dumps(legacy_ev, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        rc_a, out_a, err_a = _run_quine(["--root", str(target_root), "append", "--file", str(tmp_ev)])
        if rc_a != 0:
            raise RuntimeError(f"quine append legacy F10 testimony failed: {out_a} {err_a}")
    finally:
        if tmp_ev.exists():
            tmp_ev.unlink()


def _probe_github_repo_f11(target_root: Path) -> None:
    """Optionally probe GitHub API for yeleo/Quine and add experiment evidence on F11."""
    repo_url = "https://api.github.com/repos/yeleo/Quine"
    commits_url = "https://api.github.com/repos/yeleo/Quine/commits"
    headers = {"User-Agent": "Quine-Dogfood-Rebuild/0.5.0"}
    try:
        with urllib.request.urlopen(urllib.request.Request(repo_url, headers=headers), timeout=15) as r_repo:
            repo_meta = json.loads(r_repo.read().decode("utf-8"))
            repo_status = r_repo.status
    except Exception:
        return

    commits_status: int | str = "unknown"
    commits_msg = ""
    try:
        with urllib.request.urlopen(urllib.request.Request(commits_url, headers=headers), timeout=15) as r_cm:
            commits_status = r_cm.status
    except urllib.error.HTTPError as e:
        commits_status = e.code
        try:
            commits_msg = json.loads(e.read().decode("utf-8")).get("message", "")
        except Exception:
            commits_msg = str(e)
    except Exception as e:
        commits_msg = str(e)

    if repo_status != 200 or repo_meta.get("default_branch") != "main" or commits_status != 409:
        return

    ops_doc = {
        "schema": "quine-ops/1",
        "ops": [
            {
                "op": "add_evidence",
                "node": "F11",
                "kind": "experiment",
                "method": "Python urllib HTTP GET probe to GitHub REST API (/repos/yeleo/Quine & /commits)",
                "result": "supports",
                "uri": repo_url,
                "observed_at": "2026-11-28",
                "reproducible": True,
                "note": (
                    f"HTTP {repo_status} on /repos/yeleo/Quine "
                    f"(default_branch={repo_meta.get('default_branch')}, size={repo_meta.get('size')}, "
                    f"created_at={repo_meta.get('created_at')}, pushed_at={repo_meta.get('pushed_at')}); "
                    f"HTTP {commits_status} on /commits ({commits_msg})."
                ),
                "source": {"kind": "evidence"},
            }
        ],
    }
    tmp_ops = target_root / "_f11_github_probe.tmp.json"
    try:
        tmp_ops.write_text(json.dumps(ops_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        rc_p, out_p, err_p = _run_quine(
            [
                "--root",
                str(target_root),
                "--json",
                "apply",
                "--file",
                str(tmp_ops),
                "--actor-type",
                "ai",
                "--actor-id",
                "quine-t5-bootstrap",
                "--model",
                "gemini-4",
            ]
        )
        if rc_p != 0:
            raise RuntimeError(f"quine apply F11 preview failed: {out_p} {err_p}")
        digest = json.loads(out_p)["digest"]
        rc_c, out_c, err_c = _run_quine(
            [
                "--root",
                str(target_root),
                "--json",
                "apply",
                "--file",
                str(tmp_ops),
                "--actor-type",
                "ai",
                "--actor-id",
                "quine-t5-bootstrap",
                "--model",
                "gemini-4",
                "--commit",
                "--expect-digest",
                digest,
            ]
        )
        if rc_c != 0:
            raise RuntimeError(f"quine apply F11 --commit failed: {out_c} {err_c}")
    finally:
        if tmp_ops.exists():
            tmp_ops.unlink()


def rebuild_dogfood_store(
    target_root: Path,
    *,
    ops_dir: Path,
    allow_pyyaml: bool = True,
    allow_pypi: bool = True,
    allow_github: bool = True,
    pyyaml_python: str | None = None,
) -> dict[str, object]:
    """Build base dogfood store from seed/build_seed.py and apply sorted ops/*.json via quine apply --commit."""
    seed_dir = str(REPO_ROOT / "seed")
    if seed_dir not in sys.path:
        sys.path.insert(0, seed_dir)
    import build_seed  # noqa: E402

    data_dir = target_root / "quine-data"
    if data_dir.exists():
        shutil.rmtree(data_dir)
    target_root.mkdir(parents=True, exist_ok=True)

    base_events = build_seed.build_dogfood_events(
        allow_pyyaml=allow_pyyaml,
        pyyaml_python=pyyaml_python,
        allow_pypi=allow_pypi,
    )
    tmp_jsonl = target_root / "_dogfood_base.tmp.jsonl"
    applied_ops_files: list[str] = []
    try:
        build_seed.write_events_jsonl(tmp_jsonl, base_events)
        rc, out, err = _run_quine(["--root", str(target_root), "init"])
        if rc != 0:
            raise RuntimeError(f"quine init failed: {out} {err}")
        rc, out, err = _run_quine(["--root", str(target_root), "append", "--file", str(tmp_jsonl)])
        if rc != 0:
            raise RuntimeError(f"quine append base failed: {out} {err}")
    finally:
        if tmp_jsonl.exists():
            tmp_jsonl.unlink()

    _ops_actor_by_prefix = (
        ("0001-", "quine-t4-bootstrap", "gemini-4"),
        ("0002-", "quine-t5-bootstrap", "gemini-4"),
        ("0003-", "quine-t7-bootstrap", "gemini-4"),
        ("0004-", "quine-t7-release", "gemini-4"),
        ("0005-", "quine-t8", "gemini-4"),
        ("0006-", "quine-t9", "gemini-4"),
        ("0007-", "hydrogen", "gemini-4-hydrogen-xhigh"),
        ("0008-", "hydrogen", "gemini-4-hydrogen-xhigh"),
        ("0009-", "hydrogen", "gemini-4-hydrogen-xhigh"),
        ("0010-", "hydrogen", "gemini-4-hydrogen-xhigh"),
    )
    for op_file in sorted(ops_dir.glob("*.json")):
        actor_id, actor_model = next(
            ((aid, mdl) for pfx, aid, mdl in _ops_actor_by_prefix if op_file.name.startswith(pfx)),
            ("quine-t8", "gemini-4"),
        )
        rc_p, out_p, err_p = _run_quine(
            [
                "--root",
                str(target_root),
                "--json",
                "apply",
                "--file",
                str(op_file),
                "--actor-type",
                "ai",
                "--actor-id",
                actor_id,
                "--model",
                actor_model,
            ]
        )
        if rc_p != 0:
            raise RuntimeError(f"quine apply preview failed on {op_file.name}: {out_p} {err_p}")
        digest = json.loads(out_p)["digest"]

        rc_c, out_c, err_c = _run_quine(
            [
                "--root",
                str(target_root),
                "--json",
                "apply",
                "--file",
                str(op_file),
                "--actor-type",
                "ai",
                "--actor-id",
                actor_id,
                "--model",
                actor_model,
                "--commit",
                "--expect-digest",
                digest,
            ]
        )
        if rc_c != 0:
            raise RuntimeError(f"quine apply --commit failed on {op_file.name}: {out_c} {err_c}")
        applied_ops_files.append(op_file.name)
        if op_file.name.startswith("0001-"):
            _append_f10_legacy_testimony(target_root)

    if allow_github:
        _probe_github_repo_f11(target_root)

    rc, out, err = _run_quine(["--root", str(target_root), "--json", "rebuild"])
    if rc != 0:
        raise RuntimeError(f"quine rebuild failed: {out} {err}")
    rc, out, err = _run_quine(["--root", str(target_root), "--lang", "zh", "render"])
    if rc != 0:
        raise RuntimeError(f"quine render failed: {out} {err}")
    rc, out, err = _run_quine(["--root", str(target_root), "--json", "check"])
    if rc != 0:
        raise RuntimeError(f"quine check failed: {out} {err}")
    chk = json.loads(out)
    (data_dir / ".gitignore").write_text(".cache/\ntelemetry/\n", encoding="utf-8", newline="\n")

    return {
        "target_root": str(target_root),
        "base_events": len(base_events),
        "applied_ops_files": applied_ops_files,
        "total_events": chk["events"],
        "nodes": chk["nodes"],
        "edges": chk["edges"],
        "errors": chk["error_count"],
        "warnings": chk["warning_count"],
    }


def main(argv: list[str] | None = None) -> int:
    _ensure_src_on_path()
    from quine_belief.cli.output import configure_utf8_stdio

    configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Rebuild dogfood store using seed base + dogfood/ops/*.json.")
    parser.add_argument(
        "--dogfood-root",
        default=str(REPO_ROOT / "dogfood"),
        help="Target store root directory (default: dogfood)",
    )
    parser.add_argument(
        "--ops-dir",
        default=str(REPO_ROOT / "dogfood" / "ops"),
        help="Directory containing sorted *.json quine-ops/1 files",
    )
    parser.add_argument(
        "--check-temp",
        action="store_true",
        help="Rebuild in an isolated temp directory and run quine check without altering committed files",
    )
    parser.add_argument("--no-pyyaml", action="store_true", help="Disable PyYAML probe during base seed generation")
    parser.add_argument("--no-pypi", action="store_true", help="Disable live PyPI probe during base seed generation")
    parser.add_argument("--no-github", action="store_true", help="Disable live GitHub repo probe for F11 evidence")
    parser.add_argument("--pyyaml-python", default=None, help="Optional Python executable for PyYAML probe")
    args = parser.parse_args(argv)

    ops_dir = Path(args.ops_dir).resolve()
    if args.check_temp:
        with tempfile.TemporaryDirectory() as tmp:
            summary = rebuild_dogfood_store(
                Path(tmp),
                ops_dir=ops_dir,
                allow_pyyaml=not args.no_pyyaml,
                allow_pypi=not args.no_pypi,
                allow_github=not args.no_github,
                pyyaml_python=args.pyyaml_python,
            )
            print(json.dumps(summary, ensure_ascii=False))
            return 0

    summary = rebuild_dogfood_store(
        Path(args.dogfood_root).resolve(),
        ops_dir=ops_dir,
        allow_pyyaml=not args.no_pyyaml,
        allow_pypi=not args.no_pypi,
        allow_github=not args.no_github,
        pyyaml_python=args.pyyaml_python,
    )
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
