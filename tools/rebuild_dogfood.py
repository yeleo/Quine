#!/usr/bin/env python3
"""Rebuild dogfood/quine-data from seed base events + sorted dogfood/ops/*.json via quine apply --commit."""

from __future__ import annotations

import argparse
import io
import json
import shutil
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def _run_quine(args: list[str]) -> tuple[int, str, str]:
    src_dir = str(REPO_ROOT / "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from quine_belief.cli.main import main as quine_main

    out_buf = io.StringIO()
    err_buf = io.StringIO()
    with redirect_stdout(out_buf), redirect_stderr(err_buf):
        rc = quine_main(args)
    return rc, out_buf.getvalue(), err_buf.getvalue()


def rebuild_dogfood_store(
    target_root: Path,
    *,
    ops_dir: Path,
    allow_pyyaml: bool = True,
    allow_pypi: bool = True,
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

    for op_file in sorted(ops_dir.glob("*.json")):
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
                "quine-t4-bootstrap",
                "--model",
                "gemini-4",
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
                "quine-t4-bootstrap",
                "--model",
                "gemini-4",
                "--commit",
                "--expect-digest",
                digest,
            ]
        )
        if rc_c != 0:
            raise RuntimeError(f"quine apply --commit failed on {op_file.name}: {out_c} {err_c}")
        applied_ops_files.append(op_file.name)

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
    (data_dir / ".gitignore").write_text(".cache/\n", encoding="utf-8", newline="\n")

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
                pyyaml_python=args.pyyaml_python,
            )
            print(json.dumps(summary, ensure_ascii=False))
            return 0

    summary = rebuild_dogfood_store(
        Path(args.dogfood_root).resolve(),
        ops_dir=ops_dir,
        allow_pyyaml=not args.no_pyyaml,
        allow_pypi=not args.no_pypi,
        pyyaml_python=args.pyyaml_python,
    )
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
