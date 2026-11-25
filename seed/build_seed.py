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

ACTOR: dict[str, Any] = {"type": "ai", "id": "seed-builder"}
SOURCE: dict[str, Any] = {"kind": "conversation_summary", "ref": "quine-bootstrap-2026-11-25"}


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
    add("node.created", "G2", {"kind": "goal", "statement": "任何 LLM 加 Quine,能与人从事实出发共同推演方案,并随环境变化持续迭代。"})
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
    add(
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

    f3_ev = add("node.created", "F3", {"kind": "fact", "statement": "PyYAML(YAML 1.1)会把未加引号的 yes/no 解析为布尔值。"})
    has_yaml, yaml_out = _probe_pyyaml(pyyaml_python) if allow_pyyaml else (False, None)
    if has_yaml and yaml_out is not None:
        add(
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
        add(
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
    add(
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
    add(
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
    d9_ev = add("node.created", "D9", {"kind": "decision", "statement": "Python 版本是外部 requirement,运行环境由 conda 等工具提供,不进入 Quine 设计。"})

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


def build_dogfood_events(*, allow_pyyaml: bool = True, pyyaml_python: str | None = None) -> list[dict[str, Any]]:
    """Build extended Quine dogfood events on top of honest T1 baseline events."""
    events = build_seed_events(allow_pyyaml=allow_pyyaml, pyyaml_python=pyyaml_python)
    seq = len(events)
    created: dict[str, str] = {ev["subject"]: ev["id"] for ev in events if ev["type"] == "node.created"}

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
        if ev_type == "node.created":
            created[subject] = ev_id
        return ev_id

    # F6 & F7: Quine rename / PyPI availability and Python matrix environment observations
    f6_ev = add(
        "node.created",
        "F6",
        {
            "kind": "fact",
            "statement": "项目改名为 Quine（中文：蒯因），发行包名为 quine-belief、导入包名为 quine_belief、命令为 quine；PyPI 上 quine 已被占用（HTTP 200，0.0.2 'Quine meta package'），quine-belief 与 quine-web 均未占用（HTTP 404）。",
        },
    )
    add(
        "evidence.added",
        "F6",
        {
            "evidence_id": "ev-F6-1",
            "kind": "observation",
            "method": "urllib.request GET https://pypi.org/pypi/{quine,quine-belief,quine-web}/json",
            "result": "supports",
            "scope": {"registry": "PyPI"},
            "observed_at": "2026-11-25",
            "reproducible": True,
            "excerpt": "quine -> HTTP 200 (version='0.0.2', summary='Quine meta package'); quine-belief -> HTTP 404; quine-web -> HTTP 404",
        },
        causes=[f6_ev],
    )
    add(
        "evidence.added",
        "F6",
        {
            "evidence_id": "ev-F6-2",
            "kind": "document",
            "method": "PyPI JSON metadata for quine-belief and package pyproject metadata",
            "result": "supports",
            "scope": {"package": "quine-belief", "cli": "quine"},
            "observed_at": "2026-11-25",
            "reproducible": True,
            "uri": "https://pypi.org/pypi/quine-belief/json",
            "excerpt": "name='quine-belief', script='quine', module='quine_belief'",
        },
        causes=[f6_ev],
    )

    f7_ev = add(
        "node.created",
        "F7",
        {
            "kind": "fact",
            "statement": "Windows 默认 PATH 中的 python 为 3.10.22（不满足 >=3.12 约束）；本机已安装 Python 3.14.9（miniconda3）、conda 3.13.18（py313）与 3.15.2（py315），WSL 已安装 3.12.14 与 3.14.4。",
        },
    )
    add(
        "evidence.added",
        "F7",
        {
            "evidence_id": "ev-F7-1",
            "kind": "observation",
            "method": "python --version & conda env Python version checks",
            "result": "supports",
            "scope": {"os": "windows"},
            "observed_at": "2026-11-25",
            "reproducible": True,
            "excerpt": "PATH python -> Python 3.10.22; C:\\ProgramData\\miniconda3\\python.exe -> 3.14.9; py313 -> Python 3.13.18; py315 -> Python 3.15.2",
        },
        causes=[f7_ev],
    )

    # C3 & C4: Real environment probe & 100k benchmark evidence
    add(
        "evidence.added",
        "C3",
        {
            "evidence_id": "ev-C3-1",
            "kind": "observation",
            "method": "sqlite3 FTS5 virtual table probe on Windows & WSL",
            "result": "supports",
            "scope": {"os": "windows", "python": "3.14.9"},
            "observed_at": "2026-11-25",
            "reproducible": True,
            "excerpt": "platform=Windows-11-10.0.26300-SP0, py=3.14.9, sqlite=3.53.4, fts5=True",
        },
        causes=[created["C3"]],
    )
    add(
        "evidence.added",
        "C4",
        {
            "evidence_id": "ev-C4-1",
            "kind": "observation",
            "method": "python bench/run.py --scales 100000 (T1 1dffe1c & P1 5e6dbeb on Windows / WSL)",
            "result": "supports",
            "scope": {"events": 100000, "nodes": 20000},
            "observed_at": "2026-11-25",
            "reproducible": True,
            "excerpt": "log=34.396 MiB; Win T1 23.3509s / 109.214 MiB; Win P1 31.8761s / 117.939 MiB (both <60s & <500MB)",
        },
        causes=[created["C4"]],
    )

    # C5: 1M event replay hypothesis -> refuted by real benchmark observation
    c5_ev = add(
        "node.created",
        "C5",
        {
            "kind": "conjecture",
            "statement": "100 万事件（20 万节点）的全量重放耗时不超过 60 秒且峰值内存不超过 500 MB。",
            "falsifier": "任意规模为 100 万事件的合成日志重放在默认环境中超过 60 秒或 tracemalloc 峰值内存超过 500 MB。",
        },
    )
    add(
        "evidence.added",
        "C5",
        {
            "evidence_id": "ev-C5-1",
            "kind": "observation",
            "method": "python bench/run.py --scales 1000000 --skip-impact (T1 1dffe1c baseline & P1 5e6dbeb on Windows-11)",
            "result": "refutes",
            "scope": {"events": 1000000, "nodes": 200000, "os": "windows"},
            "observed_at": "2026-11-25",
            "reproducible": True,
            "excerpt": "T1 Win 1M: full_rebuild_sec=214.1712 (>60s), peak_memory_tracemalloc_mib=1106.949 (>500MB); P1 Win 1M: full_rebuild_sec=310.7279, peak=1193.844 MiB",
        },
        causes=[c5_ev],
    )

    # C6: Thin dialogue protocol + thin adapter cross-model conjecture
    add(
        "node.created",
        "C6",
        {
            "kind": "conjecture",
            "statement": "只维护完整对话协议（docs/{en,zh}/dialogue-protocol.md）与薄适配层（AGENTS.md + SKILL.md）已足以跨模型稳定遵守 13 条对话规则。",
            "falsifier": "在至少两类不同模型或跨会话盲测中出现跳过滚动账本、遗漏矛盾追问或未先运行 quine check，且增厚适配器可显著改善遵守率，则反驳本猜想。",
            "note": "状态:待检验",
            "tags": ["investigating"],
        },
    )

    # Upgrade D5 with formal revisit_if & options before defining D15 child under D5[3.12]
    add(
        "node.revised",
        "D5",
        {
            "revisit_if": "3.12 进入 EOL 前一年",
            "reason": "补充结构化 revisit_if 条件以配合 T2 决策分支模型",
        },
        causes=[created["D5"]],
    )
    opt_310_ev = add(
        "option.defined",
        "D5",
        {
            "key": "3.10",
            "summary": "以 Python 3.10 作为最低支持版本",
            "state": "rejected",
            "reason_rejected": "Python 3.10 已达 EOL（最终版本 3.10.22），见 F5 与 F7。",
        },
        causes=[created["D5"], created["F5"], f7_ev],
    )
    opt_311_ev = add(
        "option.defined",
        "D5",
        {
            "key": "3.11",
            "summary": "以 Python 3.11 作为最低支持版本",
            "state": "rejected",
            "reason_rejected": "Python 3.11 将于 2027-10 EOL，维护窗口过短，见 F5。",
        },
        causes=[created["D5"], created["F5"]],
    )
    opt_312_ev = add(
        "option.defined",
        "D5",
        {
            "key": "3.12",
            "summary": "以 Python 3.12 作为最低支持版本",
            "state": "chosen",
            "note": "2028-10 EOL，兼顾标准库现代语法与维护周期。",
        },
        causes=[created["D5"], created["F5"]],
    )

    # D10-D14: Core T2 architectural decisions
    d10_ev = add(
        "node.created",
        "D10",
        {"kind": "decision", "statement": "T2 全项目改名为 Quine（发行包 quine-belief / 导入包 quine_belief / 命令 quine）。"},
        causes=[f6_ev],
    )
    d11_ev = add(
        "node.created",
        "D11",
        {"kind": "decision", "statement": "决策分支模型采用 selection=single|multi 与唯一 confirmed under 边构成无环子树，选项翻案时整棵子树失效。"},
        causes=[created["G1"], created["D6"]],
    )
    d12_ev = add(
        "node.created",
        "D12",
        {"kind": "decision", "statement": "需复核（needs_review）基于直接上游 state_ts(u) > ack_ts(n) 判定；触发条件涵盖语义/选项/有效性变更及置信度降级，不因置信度升级触发。"},
        causes=[created["F1"], created["D1"]],
    )
    d13_ev = add(
        "node.created",
        "D13",
        {"kind": "decision", "statement": "人工闸门事件通过 actor/source 与 quote 唯一性校验防止无意越界；真正的防伪强制性依赖代码评审与分支保护。"},
        causes=[created["G1"], created["D8"]],
    )
    d14_ev = add(
        "node.created",
        "D14",
        {"kind": "decision", "statement": "采用双语完整对话协议（docs/{en,zh}/dialogue-protocol.md）作为唯一真相源，仅提供薄适配层（AGENTS.md + SKILL.md）。"},
        causes=[created["G2"], created["G4"]],
    )
    d15_ev = add(
        "node.created",
        "D15",
        {"kind": "decision", "statement": "CI 验证矩阵涵盖 Python 3.12+ 与 PyYAML 依赖探测。"},
        causes=[created["D5"], opt_312_ev, created["F3"], f7_ev],
    )

    # Confirmed depends & under edges for D10-D15 (no node depends on refuted C5)
    for src, dst, c_ev in (
        ("D10", "F6", f6_ev),
        ("D11", "G1", created["G1"]),
        ("D11", "D6", created["D6"]),
        ("D12", "F1", created["F1"]),
        ("D12", "D1", created["D1"]),
        ("D13", "G1", created["G1"]),
        ("D13", "D8", created["D8"]),
        ("D14", "G2", created["G2"]),
        ("D14", "G4", created["G4"]),
        ("D15", "F3", created["F3"]),
        ("D15", "F7", f7_ev),
    ):
        add(
            "edge.resolved",
            f"{src}->depends->{dst}",
            {"edge": {"src": src, "dst": dst, "type": "depends"}, "state": "confirmed", "note": "dogfood dependency"},
            causes=[created[src], c_ev],
        )

    add(
        "edge.resolved",
        "D15->under->D5[3.12]",
        {
            "edge": {"src": "D15", "dst": "D5", "type": "under", "option": "3.12"},
            "state": "confirmed",
            "note": "CI Python matrix follows selected minimum Python 3.12 option",
        },
        causes=[d15_ev, opt_310_ev, opt_311_ev, opt_312_ev],
    )

    return events


def write_events_jsonl(output_path: Path, events: list[dict[str, Any]]) -> int:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as fh:
        for ev in events:
            fh.write(json.dumps(ev, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
    return len(events)


def write_seed_jsonl(output_path: Path, *, allow_pyyaml: bool = True, pyyaml_python: str | None = None) -> int:
    events = build_seed_events(allow_pyyaml=allow_pyyaml, pyyaml_python=pyyaml_python)
    return write_events_jsonl(output_path, events)


def build_dogfood_store(
    dogfood_root: Path,
    *,
    allow_pyyaml: bool = True,
    pyyaml_python: str | None = None,
) -> int:
    """Create or refresh a real quine-data store under dogfood_root with rendered views."""
    repo_root = Path(__file__).resolve().parent.parent
    src_dir = str(repo_root / "src")
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from quine_belief.cli.main import main as quine_main

    data_dir = dogfood_root / "quine-data"
    if data_dir.exists():
        shutil.rmtree(data_dir)
    events = build_dogfood_events(allow_pyyaml=allow_pyyaml, pyyaml_python=pyyaml_python)
    tmp_jsonl = dogfood_root / "_dogfood_events.tmp.jsonl"
    try:
        write_events_jsonl(tmp_jsonl, events)
        if quine_main(["--root", str(dogfood_root), "init"]) != 0:
            raise RuntimeError("quine init failed for dogfood store")
        if quine_main(["--root", str(dogfood_root), "append", "--file", str(tmp_jsonl)]) != 0:
            raise RuntimeError("quine append failed for dogfood store")
        if quine_main(["--root", str(dogfood_root), "--lang", "zh", "render"]) != 0:
            raise RuntimeError("quine render failed for dogfood store")
        if quine_main(["--root", str(dogfood_root), "check"]) != 0:
            raise RuntimeError("quine check failed for dogfood store")
    finally:
        if tmp_jsonl.exists():
            tmp_jsonl.unlink()
    (data_dir / ".gitignore").write_text(".cache/\n", encoding="utf-8", newline="\n")
    return len(events)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build seed/seed.jsonl or dogfood/quine-data")
    parser.add_argument(
        "--out",
        default=str(Path(__file__).resolve().parent / "seed.jsonl"),
        help="Output JSONL path for seed mode",
    )
    parser.add_argument(
        "--dogfood",
        action="store_true",
        help="Build full dogfood/quine-data store and rendered views instead of seed.jsonl",
    )
    parser.add_argument(
        "--dogfood-root",
        default=str(Path(__file__).resolve().parent.parent / "dogfood"),
        help="Project root containing quine-data/ when --dogfood is enabled",
    )
    parser.add_argument("--no-pyyaml", action="store_true", help="Build without PyYAML experiment evidence")
    parser.add_argument(
        "--pyyaml-python",
        default=None,
        help="Optional Python executable to probe PyYAML (default: current Python)",
    )
    args = parser.parse_args()
    if args.dogfood:
        count = build_dogfood_store(
            Path(args.dogfood_root),
            allow_pyyaml=not args.no_pyyaml,
            pyyaml_python=args.pyyaml_python,
        )
        print(f"Built dogfood store ({count} events) under {Path(args.dogfood_root) / 'quine-data'}")
        return 0
    count = write_seed_jsonl(
        Path(args.out),
        allow_pyyaml=not args.no_pyyaml,
        pyyaml_python=args.pyyaml_python,
    )
    print(f"Wrote {count} seed event(s) to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
