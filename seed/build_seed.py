#!/usr/bin/env python3
"""Generate seed/seed.jsonl from the bootstrap specification."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

EPOCH_BASE_MS = 1795564800000  # 2026-11-25T00:00:00.000Z

ACTOR: dict[str, Any] = {"type": "ai", "id": "seed", "model": "human+ai"}
SOURCE: dict[str, Any] = {"kind": "conversation_summary", "ref": "dtree-bootstrap-2026-11-25"}


def _det_id(ts_ms: int, label: str) -> str:
    hex8 = hashlib.sha256(f"{ts_ms}:{label}".encode("utf-8")).hexdigest()[:8]
    return f"{ts_ms:013d}-{hex8}"


def _format_ts(ts_ms: int) -> str:
    from datetime import datetime, timezone

    sec, ms = divmod(ts_ms, 1000)
    dt = datetime.fromtimestamp(sec, tz=timezone.utc)
    return f"{dt.strftime('%Y-%m-%dT%H:%M:%S')}.{ms:03d}Z"


def _probe_pyyaml(python_exe: str | None) -> tuple[bool, str | None]:
    if python_exe is None:
        try:
            import yaml  # type: ignore[import-not-found]

            return True, repr(yaml.safe_load("a: yes"))
        except Exception:
            return False, None

    resolved_exe = shutil.which(python_exe) or python_exe
    try:
        proc = subprocess.run(
            [resolved_exe, "-c", "import yaml; print(yaml.safe_load('a: yes'))"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=10,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return True, proc.stdout.strip()
    except OSError:
        pass
    return False, None


def build_seed_events(*, allow_pyyaml: bool = True, pyyaml_python: str | None = None) -> list[dict[str, Any]]:
    """Build deterministic schema_v=2 bootstrap seed events."""
    events: list[dict[str, Any]] = []
    seq = 0

    def add(ev_type: str, subject: str, payload: dict[str, Any], causes: list[str] | None = None) -> str:
        nonlocal seq
        ts_ms = EPOCH_BASE_MS + seq
        seq += 1
        ev_id = _det_id(ts_ms, f"{ev_type}:{subject}:{seq}")
        events.append(
            {
                "id": ev_id,
                "ts": _format_ts(ts_ms),
                "actor": ACTOR,
                "type": ev_type,
                "subject": subject,
                "payload": payload,
                "source": SOURCE,
                "causes": causes or [],
                "schema_v": 2,
            }
        )
        return ev_id

    # Goals
    g1_ev = add("node.created", "G1", {"kind": "goal", "statement": "减少人的注意力消耗:人只提供事实并做必要决定,其余由 AI 完成。"})
    add("node.created", "G2", {"kind": "goal", "statement": "任何 LLM 加 dtree,能与人从事实出发共同推演方案,并随环境变化持续迭代。"})
    add("node.created", "G3", {"kind": "goal", "statement": "完全开源,方法论优先。"})
    add("node.created", "G4", {"kind": "goal", "statement": "中文将逐步成为核心沟通语言,与英文同等重要。"})

    # Facts
    f1_ev = add("node.created", "F1", {"kind": "fact", "statement": "AI 的算力和耐心近似不受限,但单次推理上下文有限,需要索引分片保证全量检查不遗漏。"})
    add(
        "evidence.added",
        "F1",
        {
            "evidence_id": "ev-F1-1",
            "kind": "testimony",
            "method": "bootstrap conversation assertion",
            "result": "supports",
            "observed_at": "2026-11-25",
            "reproducible": False,
            "note": "仅 testimony 证据",
        },
        causes=[f1_ev],
    )

    f2_ev = add("node.created", "F2", {"kind": "fact", "statement": "某台目标环境的 Python 版本输出为 3.10.22", "scope": {}})
    f2_ev_id = add(
        "evidence.added",
        "F2",
        {
            "evidence_id": "ev-F2-1",
            "kind": "observation",
            "method": "python --version",
            "result": "supports",
            "scope": {},
            "observed_at": "2026-11-25",
            "reproducible": True,
            "excerpt": "Python 3.10.22",
            "note": "适用范围未限定,scope 留空",
        },
        causes=[f2_ev],
    )
    add(
        "search.recorded",
        "F2",
        {
            "search_kind": "defeater_search",
            "outcome": "none_found",
            "note": "bootstrap defeater search for F2",
        },
        causes=[f2_ev_id],
    )

    f3_ev = add("node.created", "F3", {"kind": "fact", "statement": "PyYAML(YAML 1.1)会把未加引号的 yes/no 解析为布尔值。"})
    has_yaml, yaml_out = _probe_pyyaml(pyyaml_python) if allow_pyyaml else (False, None)
    if has_yaml and yaml_out is not None:
        f3_ev_id = add(
            "evidence.added",
            "F3",
            {
                "evidence_id": "ev-F3-1",
                "kind": "experiment",
                "method": "python -c \"import yaml; print(yaml.safe_load('a: yes'))\"",
                "result": "supports",
                "scope": {"library": "PyYAML"},
                "observed_at": "2026-11-25",
                "reproducible": True,
                "excerpt": yaml_out,
            },
            causes=[f3_ev],
        )
    else:
        f3_ev_id = add(
            "evidence.added",
            "F3",
            {
                "evidence_id": "ev-F3-1",
                "kind": "testimony",
                "method": "bootstrap assertion without installed PyYAML",
                "result": "supports",
                "scope": {"library": "PyYAML"},
                "observed_at": "2026-11-25",
                "reproducible": False,
                "note": "未安装 PyYAML,无法运行实验验证,仅保留 testimony 证据",
            },
            causes=[f3_ev],
        )
    add(
        "search.recorded",
        "F3",
        {
            "search_kind": "defeater_search",
            "outcome": "none_found",
            "note": "bootstrap defeater search for F3",
        },
        causes=[f3_ev_id],
    )

    f4_ev = add("node.created", "F4", {"kind": "fact", "statement": "Windows 下 python3 可能解析到 .bat 垫片。"})
    add(
        "evidence.added",
        "F4",
        {
            "evidence_id": "ev-F4-1",
            "kind": "testimony",
            "method": "environment observation report",
            "result": "supports",
            "scope": {"os": "windows", "machine": "author"},
            "observed_at": "2026-11-25",
            "reproducible": False,
        },
        causes=[f4_ev],
    )

    f5_ev = add(
        "node.created",
        "F5",
        {
            "kind": "fact",
            "statement": "Python 3.10 已 EOL(最后版本 3.10.22);3.11 EOL 2027-10,3.12 EOL 2028-10,3.13 EOL 2029-10,3.14 EOL 2030-10;3.15.0 于 2026-10-09 发布。",
        },
    )
    f5_ev_1 = add(
        "evidence.added",
        "F5",
        {
            "evidence_id": "ev-F5-1",
            "kind": "document",
            "method": "Python Developer's Guide release cycle table",
            "result": "supports",
            "observed_at": "2026-11-25",
            "reproducible": True,
            "uri": "https://devguide.python.org/versions/",
        },
        causes=[f5_ev],
    )
    f5_ev_2 = add(
        "evidence.added",
        "F5",
        {
            "evidence_id": "ev-F5-2",
            "kind": "document",
            "method": "Python official downloads release listing",
            "result": "supports",
            "observed_at": "2026-11-25",
            "reproducible": True,
            "uri": "https://www.python.org/downloads/",
        },
        causes=[f5_ev],
    )
    add(
        "search.recorded",
        "F5",
        {
            "search_kind": "defeater_search",
            "outcome": "none_found",
            "note": "bootstrap defeater search for F5",
        },
        causes=[f5_ev_1, f5_ev_2],
    )

    # Conjectures
    add(
        "node.created",
        "C1",
        {
            "kind": "conjecture",
            "statement": "人向系统注入根事实时,双向对话比单向书写的结构化文件更能降低表述失真(代价是效率更低)。",
            "falsifier": "对同一批事实,对话记录与事后人工核对的本意相比,失真率不低于单向书写,则削弱本猜想。",
        },
    )
    add(
        "node.created",
        "C2",
        {
            "kind": "conjecture",
            "statement": "多通道取并集加变更触发的全量扫描,可使隐含依赖的召回相对 LLM 判断能力接近完全,且召回率可被测量。",
            "falsifier": "埋入的已知依赖中,并集召回低于全量扫描单独召回,或存在两者都漏掉的同类依赖。",
            "note": "状态:调查中",
            "tags": ["investigating"],
        },
    )
    add(
        "node.created",
        "C3",
        {
            "kind": "conjecture",
            "statement": "目标环境的 SQLite 支持 FTS5。",
            "falsifier": "doctor 报告 FTS5 不可用。",
        },
    )
    add(
        "node.created",
        "C4",
        {
            "kind": "conjecture",
            "statement": "十万级事件的日志体积与重放成本可接受。",
            "falsifier": "见第 8 节基准,重放超过阈值(全量重建 > 60 秒 或 峰值内存 > 500MB)。",
        },
    )

    # Decisions
    d1_ev = add("node.created", "D1", {"kind": "decision", "statement": "真相源为文本事件日志(JSON Lines),SQLite 为可重建投影。"})
    add("node.created", "D2", {"kind": "decision", "statement": "CLI 加 JSON 为唯一对外契约;先不做 MCP。"})
    d3_ev = add("node.created", "D3", {"kind": "decision", "statement": "核心仅用 Python 标准库,可选扩展隔离。"})
    add("node.created", "D4", {"kind": "decision", "statement": "许可证 Apache-2.0,贡献流程用 DCO。"})
    d5_ev = add(
        "node.created",
        "D5",
        {
            "kind": "decision",
            "statement": "最低 Python 版本为 3.12。",
            "review_after": "2027-10-01",
            "note": "revisit_if:3.12 进入 EOL 前一年",
        },
    )
    add(
        "node.created",
        "D6",
        {
            "kind": "decision",
            "statement": "四类节点(猜想、事实、目标、决策);置信度为有序等级且由证据派生;AI 提议统一采用三态(确认、否决、需要调查);采用结论卡。",
        },
    )
    add("node.created", "D7", {"kind": "decision", "statement": "工具仓库与项目数据仓库分离。"})
    d8_ev = add("node.created", "D8", {"kind": "decision", "statement": "验证分级:只读验证 AI 自主运行,有副作用的需人批准。"})
    d9_ev = add("node.created", "D9", {"kind": "decision", "statement": "Python 版本是外部 requirement,运行环境由 conda 等工具提供,不进入 dtree 设计。"})

    # Confirmed depends edges
    add(
        "edge.resolved",
        "D1->depends->F3",
        {"edge": {"src": "D1", "dst": "F3", "type": "depends"}, "state": "confirmed", "note": "bootstrap dependency"},
        causes=[d1_ev, f3_ev],
    )
    add(
        "edge.resolved",
        "D5->depends->F5",
        {"edge": {"src": "D5", "dst": "F5", "type": "depends"}, "state": "confirmed", "note": "bootstrap dependency"},
        causes=[d5_ev, f5_ev],
    )
    add(
        "edge.resolved",
        "D5->depends->D9",
        {"edge": {"src": "D5", "dst": "D9", "type": "depends"}, "state": "confirmed", "note": "bootstrap dependency"},
        causes=[d5_ev, d9_ev],
    )
    add(
        "edge.resolved",
        "D3->depends->D9",
        {"edge": {"src": "D3", "dst": "D9", "type": "depends"}, "state": "confirmed", "note": "bootstrap dependency"},
        causes=[d3_ev, d9_ev],
    )
    add(
        "edge.resolved",
        "D8->depends->G1",
        {"edge": {"src": "D8", "dst": "G1", "type": "depends"}, "state": "confirmed", "note": "bootstrap dependency"},
        causes=[d8_ev, g1_ev],
    )

    return events


def write_seed_jsonl(output_path: Path, *, allow_pyyaml: bool = True, pyyaml_python: str | None = None) -> int:
    events = build_seed_events(allow_pyyaml=allow_pyyaml, pyyaml_python=pyyaml_python)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as fh:
        for ev in events:
            fh.write(json.dumps(ev, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    return len(events)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build seed/seed.jsonl")
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent / "seed.jsonl"),
        help="Output JSONL path",
    )
    parser.add_argument("--no-pyyaml", action="store_true", help="Build without PyYAML experiment evidence")
    parser.add_argument(
        "--pyyaml-python",
        default=None,
        help="Optional Python executable to probe PyYAML (default: current Python)",
    )
    args = parser.parse_args()
    count = write_seed_jsonl(
        Path(args.out),
        allow_pyyaml=not args.no_pyyaml,
        pyyaml_python=args.pyyaml_python,
    )
    print(f"Wrote {count} seed event(s) to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
