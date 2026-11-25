#!/usr/bin/env python3
"""Generate seed/seed.jsonl from the bootstrap specification."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

EPOCH_BASE_MS = 1795564800000  # 2026-11-25T00:00:00.000Z

ACTOR: dict[str, Any] = {"type": "ai", "id": "seed-builder"}
SOURCE: dict[str, Any] = {"kind": "conversation_summary", "ref": "quine-bootstrap-2026-11-25"}
SOURCE_T2_DERIV: dict[str, Any] = {
    "kind": "derivation",
    "ref": "T2 task book approved by author (2026-11-25)",
}
SOURCE_D5_D15_HUMAN: dict[str, Any] = {
    "kind": "human_utterance",
    "quote": (
        'D5 的选项 "3.10"(rejected,理由:已 EOL)、"3.11"(rejected,理由:2027-10 EOL,窗口过短)、'
        '"3.12"(chosen);子决策"CI 矩阵覆盖 3.12 至 3.15"挂在 D5 的 "3.12" 下。'
    ),
    "ref": "T2 task book and T3 prompt (2026-11-25)",
}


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


def _probe_pypi_json(package: str) -> dict[str, Any]:
    """Perform a real HTTP GET against PyPI JSON endpoint and capture status/metadata."""
    url = f"https://pypi.org/pypi/{package}/json"
    req = urllib.request.Request(url, headers={"User-Agent": "quine-seed-builder/0.2"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="replace"))
            info = data.get("info", {})
            return {
                "ok": True,
                "status": int(resp.status),
                "url": url,
                "name": info.get("name"),
                "version": info.get("version"),
                "summary": info.get("summary"),
            }
    except urllib.error.HTTPError as exc:
        return {
            "ok": True,
            "status": int(exc.code),
            "url": url,
            "reason": str(exc.reason),
        }
    except Exception as exc:
        return {
            "ok": False,
            "url": url,
            "error": f"{type(exc).__name__}: {exc}",
        }


def build_dogfood_events(
    *,
    allow_pyyaml: bool = True,
    pyyaml_python: str | None = None,
    allow_pypi: bool = True,
) -> list[dict[str, Any]]:
    """Build extended Quine dogfood events with honest provenance on top of T1 baseline."""
    events = build_seed_events(allow_pyyaml=allow_pyyaml, pyyaml_python=pyyaml_python)
    seq = len(events)
    created: dict[str, str] = {ev["subject"]: ev["id"] for ev in events if ev["type"] == "node.created"}

    def add(
        ev_type: str,
        subject: str,
        payload: dict[str, Any],
        causes: list[str] | None = None,
        source: dict[str, Any] | None = None,
    ) -> str:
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
                "source": source if source is not None else SOURCE,
                "causes": causes or [],
                "schema_v": 2,
            }
        )
        if ev_type == "node.created":
            created[subject] = ev_id
        return ev_id

    # === 1.1 Restored author-confirmed content (conversation_summary: quine-bootstrap-2026-11-25) ===
    d10_ev = add(
        "node.created",
        "D10",
        {
            "kind": "decision",
            "statement": "conflict(两个有效节点之间存在 confirmed contradicts 边)一律报 ERROR。理由:减少对矛盾前提的无效投入。",
        },
        source=SOURCE,
    )
    _ = d10_ev
    d11_ev = add(
        "node.created",
        "D11",
        {
            "kind": "decision",
            "statement": "testimony 类证据最高只能使节点达到 supported。理由:人也会出错。",
        },
        source=SOURCE,
    )
    _ = d11_ev
    d12_ev = add(
        "node.created",
        "D12",
        {
            "kind": "decision",
            "statement": "项目名为 Quine(蒯因)。",
        },
        source=SOURCE,
    )
    _ = d12_ev
    d13_ev = add(
        "node.created",
        "D13",
        {
            "kind": "decision",
            "statement": "发行包名 quine-belief,导入名 quine_belief,命令 quine。",
        },
        source=SOURCE,
    )
    d14_ev = add(
        "node.created",
        "D14",
        {
            "kind": "decision",
            "statement": "README 从读者面临的困难出发,技术细节放在 docs。",
        },
        source=SOURCE,
    )
    _ = d14_ev

    # F6: Related open-source projects (document evidence only, NO search.recorded)
    f6_ev = add(
        "node.created",
        "F6",
        {
            "kind": "fact",
            "statement": "AI 记忆与信念修订领域已有多个相邻开源项目(foghorn、Crux、Hypotree、MnemeBrain Lite、ftl-beliefs、aelfrice、dent8 等),它们主要面向智能体运行时记忆。",
        },
        source=SOURCE,
    )
    f6_projects = (
        ("foghorn", "https://pypi.org/project/foghorn-ai/", "PyPI project page for foghorn-ai"),
        ("Crux", "https://github.com/ardey26/crux", "GitHub repository page for Crux"),
        ("Hypotree", "https://github.com/tygryso/hypotree", "GitHub repository page for Hypotree"),
        ("MnemeBrain Lite", "https://github.com/mnemebrain/mnemebrain-lite", "GitHub repository page for MnemeBrain Lite"),
        ("ftl-beliefs", "https://pypi.org/project/ftl-beliefs/", "PyPI project page for ftl-beliefs"),
        ("aelfrice", "https://github.com/robotrocketscience/aelfrice", "GitHub repository page for aelfrice"),
        ("dent8", "https://github.com/xyzzylabs/dent8", "GitHub repository page for dent8"),
    )
    for idx, (proj_name, proj_uri, proj_method) in enumerate(f6_projects, start=1):
        add(
            "evidence.added",
            "F6",
            {
                "evidence_id": f"ev-F6-{idx}",
                "kind": "document",
                "method": proj_method,
                "result": "supports",
                "scope": {"project": proj_name},
                "observed_at": "2026-11-25",
                "reproducible": True,
                "uri": proj_uri,
            },
            causes=[f6_ev],
            source=SOURCE,
        )

    # F7: PyPI 'quine' is already taken (document + real HTTP experiment)
    f7_ev = add(
        "node.created",
        "F7",
        {
            "kind": "fact",
            "statement": "PyPI 上 quine 这个名字已被占用。",
        },
        source=SOURCE,
    )
    add(
        "evidence.added",
        "F7",
        {
            "evidence_id": "ev-F7-1",
            "kind": "document",
            "method": "PyPI project page for quine",
            "result": "supports",
            "observed_at": "2026-11-25",
            "reproducible": True,
            "uri": "https://pypi.org/project/quine/",
        },
        causes=[f7_ev],
        source=SOURCE,
    )
    if allow_pypi:
        q_probe = _probe_pypi_json("quine")
        if q_probe.get("ok"):
            q_status = q_probe["status"]
            q_result = "supports" if q_status == 200 else "inconclusive"
            q_excerpt = (
                f"GET https://pypi.org/pypi/quine/json -> HTTP {q_status} "
                f"(name={q_probe.get('name')!r}, version={q_probe.get('version')!r}, summary={q_probe.get('summary')!r})"
            )
            add(
                "evidence.added",
                "F7",
                {
                    "evidence_id": "ev-F7-2",
                    "kind": "experiment",
                    "method": "urllib.request GET https://pypi.org/pypi/quine/json",
                    "result": q_result,
                    "scope": {"registry": "PyPI"},
                    "observed_at": "2026-11-25",
                    "reproducible": True,
                    "uri": "https://pypi.org/pypi/quine/json",
                    "excerpt": q_excerpt,
                },
                causes=[f7_ev],
                source={"kind": "evidence", "ref": "https://pypi.org/pypi/quine/json"},
            )

    # C6: PyPI 'quine-belief' availability conjecture + real HTTP experiment (and quine-web note)
    c6_ev = add(
        "node.created",
        "C6",
        {
            "kind": "conjecture",
            "statement": "猜想:PyPI 上 quine-belief 尚未被占用。",
            "falsifier": "GET https://pypi.org/pypi/quine-belief/json 返回 200。",
        },
        source=SOURCE,
    )
    if allow_pypi:
        qb_probe = _probe_pypi_json("quine-belief")
        qw_probe = _probe_pypi_json("quine-web")
        if qb_probe.get("ok"):
            qb_status = qb_probe["status"]
            qb_reason = qb_probe.get("reason", "")
            qb_result = "refutes" if qb_status == 200 else ("supports" if qb_status == 404 else "inconclusive")
            if qw_probe.get("ok"):
                qw_note = (
                    f"同时检查 GET https://pypi.org/pypi/quine-web/json -> "
                    f"HTTP {qw_probe['status']} ({qw_probe.get('reason', '')})"
                )
            else:
                qw_note = f"同时检查 quine-web 失败: {qw_probe.get('error', 'unknown')}"
            add(
                "evidence.added",
                "C6",
                {
                    "evidence_id": "ev-C6-1",
                    "kind": "experiment",
                    "method": "urllib.request GET https://pypi.org/pypi/quine-belief/json (and quine-web/json)",
                    "result": qb_result,
                    "scope": {"registry": "PyPI"},
                    "observed_at": "2026-11-25",
                    "reproducible": True,
                    "uri": "https://pypi.org/pypi/quine-belief/json",
                    "excerpt": f"GET https://pypi.org/pypi/quine-belief/json -> HTTP {qb_status} ({qb_reason})",
                    "note": qw_note,
                },
                causes=[c6_ev],
                source={"kind": "evidence", "ref": "https://pypi.org/pypi/quine-belief/json"},
            )

    # D13 depends F7 and depends C6 (author-confirmed in 1.1)
    add(
        "edge.resolved",
        "D13->depends->F7",
        {"edge": {"src": "D13", "dst": "F7", "type": "depends"}, "state": "confirmed", "note": "bootstrap dependency"},
        causes=[d13_ev, f7_ev],
        source=SOURCE,
    )
    add(
        "edge.resolved",
        "D13->depends->C6",
        {"edge": {"src": "D13", "dst": "C6", "type": "depends"}, "state": "confirmed", "note": "bootstrap dependency"},
        causes=[d13_ev, c6_ev],
        source=SOURCE,
    )

    # === 1.2 Honest renumbering & provenance for T2 implementation items (NEVER conversation_summary) ===
    # F8 (renumbered from T2 F6): rename implementation fact
    f8_source = {"kind": "derivation", "ref": "T2 P0 commit b831a87 and repository verification (2026-11-25)"}
    f8_ev = add(
        "node.created",
        "F8",
        {
            "kind": "fact",
            "statement": "T2 已完成向 Quine 的全仓改名（发行包名 quine-belief、导入包名 quine_belief、命令 quine），源码与文档旧名残留为零。",
        },
        source=f8_source,
    )
    add(
        "evidence.added",
        "F8",
        {
            "evidence_id": "ev-F8-1",
            "kind": "observation",
            "method": "pyproject.toml metadata check and test_rename_zero_residual_and_package_entrypoint",
            "result": "supports",
            "scope": {"package": "quine-belief", "cli": "quine"},
            "observed_at": "2026-11-25",
            "reproducible": True,
            "excerpt": "name = 'quine-belief', quine = 'quine_belief.cli.main:entrypoint'",
        },
        causes=[f8_ev],
        source={"kind": "evidence", "ref": "T2 P0 commit b831a87 and unit test verification (2026-11-25)"},
    )

    # F9 (renumbered from T2 F7): Windows PATH Python & installed matrix observation
    f9_source = {"kind": "evidence", "ref": "Local Windows and WSL python version probes (2026-11-25)"}
    f9_ev = add(
        "node.created",
        "F9",
        {
            "kind": "fact",
            "statement": "Windows 默认 PATH 中的 python 为 3.10.22（不满足 >=3.12 约束）；本机已安装 Python 3.14.9（miniconda3）、conda 3.13.18（py313）与 3.15.2（py315），WSL 已安装 3.12.14 与 3.14.4。",
        },
        source=f9_source,
    )
    add(
        "evidence.added",
        "F9",
        {
            "evidence_id": "ev-F9-1",
            "kind": "observation",
            "method": "where.exe python & python --version across Windows conda envs and WSL",
            "result": "supports",
            "scope": {"os": "windows"},
            "observed_at": "2026-11-25",
            "reproducible": True,
            "excerpt": "PATH python -> face Python 3.10.22; miniconda3 -> Python 3.14.9; py313 -> Python 3.13.18; py315 -> Python 3.15.2; WSL python3 -> Python 3.14.4; WSL comfyui -> Python 3.12.14",
        },
        causes=[f9_ev],
        source=f9_source,
    )

    # C3, C4 real observations + C5 1M benchmark refutation (honest evidence/derivation sources)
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
        source={"kind": "evidence", "ref": "Windows sqlite3 FTS5 probe (2026-11-25)"},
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
        source={"kind": "evidence", "ref": "T2 100k benchmark run on Windows and WSL (2026-11-25)"},
    )
    c5_ev = add(
        "node.created",
        "C5",
        {
            "kind": "conjecture",
            "statement": "100 万事件（20 万节点）的全量重放耗时不超过 60 秒且峰值内存不超过 500 MB。",
            "falsifier": "任意规模为 100 万事件的合成日志重放在默认环境中超过 60 秒或 tracemalloc 峰值内存超过 500 MB。",
        },
        source=SOURCE_T2_DERIV,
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
        source={"kind": "evidence", "ref": "T2 1M benchmark observation on Windows-11 (2026-11-25)"},
    )

    # C7 (renumbered from T2 C6): Thin dialogue protocol + thin adapter cross-model conjecture
    add(
        "node.created",
        "C7",
        {
            "kind": "conjecture",
            "statement": "只维护完整对话协议（docs/{en,zh}/dialogue-protocol.md）与薄适配层（AGENTS.md + SKILL.md）已足以跨模型稳定遵守 13 条对话规则。",
            "falsifier": "在至少两类不同模型或跨会话盲测中出现跳过滚动账本、遗漏矛盾追问或未先运行 quine check，且增厚适配器可显著改善遵守率，则反驳本猜想。",
            "note": "状态:待检验",
            "tags": ["investigating"],
        },
        source=SOURCE_T2_DERIV,
    )

    # Restore D5 options & D15 to task book definitions
    add(
        "node.revised",
        "D5",
        {
            "revisit_if": "3.12 进入 EOL 前一年",
            "reason": "补充结构化 revisit_if 条件以配合 T2 决策分支模型",
        },
        causes=[created["D5"]],
        source=SOURCE_T2_DERIV,
    )
    opt_310_ev = add(
        "option.defined",
        "D5",
        {
            "key": "3.10",
            "summary": "以 Python 3.10 作为最低支持版本",
            "state": "rejected",
            "reason_rejected": "已 EOL",
        },
        causes=[created["D5"], created["F5"]],
        source=SOURCE_D5_D15_HUMAN,
    )
    opt_311_ev = add(
        "option.defined",
        "D5",
        {
            "key": "3.11",
            "summary": "以 Python 3.11 作为最低支持版本",
            "state": "rejected",
            "reason_rejected": "2027-10 EOL,窗口过短",
        },
        causes=[created["D5"], created["F5"]],
        source=SOURCE_D5_D15_HUMAN,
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
        source=SOURCE_D5_D15_HUMAN,
    )

    d15_ev = add(
        "node.created",
        "D15",
        {"kind": "decision", "statement": "CI 矩阵覆盖 3.12 至 3.15。"},
        causes=[created["D5"], opt_312_ev],
        source=SOURCE_T2_DERIV,
    )
    add(
        "edge.resolved",
        "D15->under->D5[3.12]",
        {
            "edge": {"src": "D15", "dst": "D5", "type": "under", "option": "3.12"},
            "state": "confirmed",
            "note": "子决策 CI 矩阵覆盖 3.12 至 3.15 挂在 D5 的 3.12 选项下",
        },
        causes=[d15_ev, opt_310_ev, opt_311_ev, opt_312_ev],
        source=SOURCE_D5_D15_HUMAN,
    )

    # D16-D19 (renumbered from T2 D11-D14): T2 design records with source.kind=derivation
    d16_ev = add(
        "node.created",
        "D16",
        {"kind": "decision", "statement": "决策分支模型采用 selection=single|multi 与唯一 confirmed under 边构成无环子树，选项翻案时整棵子树失效。"},
        causes=[created["G1"], created["D6"]],
        source=SOURCE_T2_DERIV,
    )
    d17_ev = add(
        "node.created",
        "D17",
        {"kind": "decision", "statement": "需复核（needs_review）基于直接上游 state_ts(u) > ack_ts(n) 判定；触发条件涵盖语义/选项/有效性变更及置信度降级，不因置信度升级触发。"},
        causes=[created["F1"], created["D1"]],
        source=SOURCE_T2_DERIV,
    )
    d18_ev = add(
        "node.created",
        "D18",
        {"kind": "decision", "statement": "人工闸门事件通过 actor/source 与 quote 唯一性校验防止无意越界；真正的防伪强制性依赖代码评审与分支保护。"},
        causes=[created["G1"], created["D8"]],
        source=SOURCE_T2_DERIV,
    )
    d19_ev = add(
        "node.created",
        "D19",
        {"kind": "decision", "statement": "采用双语完整对话协议（docs/{en,zh}/dialogue-protocol.md）作为唯一真相源，仅提供薄适配层（AGENTS.md + SKILL.md）。"},
        causes=[created["G2"], created["G4"]],
        source=SOURCE_T2_DERIV,
    )
    _ = (d16_ev, d17_ev, d18_ev, d19_ev)

    for src, dst, c_ev in (
        ("D16", "G1", created["G1"]),
        ("D16", "D6", created["D6"]),
        ("D17", "F1", created["F1"]),
        ("D17", "D1", created["D1"]),
        ("D18", "G1", created["G1"]),
        ("D18", "D8", created["D8"]),
        ("D19", "G2", created["G2"]),
        ("D19", "G4", created["G4"]),
    ):
        add(
            "edge.proposed",
            f"{src}->depends->{dst}",
            {
                "edge": {"src": src, "dst": dst, "type": "depends"},
                "rationale": "derived dependency from T2 task book awaiting human confirmation",
            },
            causes=[created[src], c_ev],
            source=SOURCE_T2_DERIV,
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
    allow_pypi: bool = True,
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
    events = build_dogfood_events(
        allow_pyyaml=allow_pyyaml,
        pyyaml_python=pyyaml_python,
        allow_pypi=allow_pypi,
    )
    tmp_jsonl = dogfood_root / "_dogfood_events.tmp.jsonl"
    try:
        write_events_jsonl(tmp_jsonl, events)
        if quine_main(["--root", str(dogfood_root), "init"]) != 0:
            raise RuntimeError("quine init failed for dogfood store")
        if quine_main(["--root", str(dogfood_root), "append", "--file", str(tmp_jsonl)]) != 0:
            raise RuntimeError("quine append failed for dogfood store")
        if quine_main(["--root", str(dogfood_root), "rebuild"]) != 0:
            raise RuntimeError("quine rebuild failed for dogfood store")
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
    parser.add_argument("--no-pypi", action="store_true", help="Build without live PyPI HTTP probes")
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
            allow_pypi=not args.no_pypi,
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
