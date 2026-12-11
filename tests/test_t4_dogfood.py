"""T4.6, T5.5 & T7.1 tests: dogfood rebuild via tools/rebuild_dogfood.py, provenance fixes, and CI parity."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from quine_belief.core.store import get_data_dir
from tests.helpers import REPO_ROOT, run_cli

AUTHOR_CONFIRMED_CONVERSATION_NODES_REF = "quine-bootstrap-2026-11-28"
AUTHOR_CONFIRMATION_A = "上面你提出的对我的话的复述都没有问题 确认通过"
T5_THREE_Q_QUOTE = "三个问题都选 A 按照你的推荐方案走"
T5_THREE_Q_READBACK = (
    "①复述之后,人的确认回答单独记成一条原话,与最初原话一起保存;"
    "②带不确定语气的话默认记为猜想,人明确说确定或亲眼见过才记为事实;"
    "③'不知道'记为未决问题,依赖它的决策被标记。"
)
T5_RELAYED_REF = "T5 task book relayed by author (2026-11-28)"
T55_AUTHORED_REF = "authored by Hydrogen in T5.5; not reviewed by author"


class TestT4DogfoodRebuildAndNodes(unittest.TestCase):
    def test_dogfood_rebuild_via_apply_and_t5_node_assertions(self) -> None:
        dogfood_root = REPO_ROOT / "dogfood"

        # 1. Committed dogfood store must check with exit 0 and zero QUOTE_NOT_FOUND / NO_CONFIRMATION
        c_chk, out_chk, err_chk = run_cli(["--root", str(dogfood_root), "--json", "check"])
        self.assertEqual(c_chk, 0, msg=f"{out_chk} {err_chk}")
        chk = json.loads(out_chk)
        self.assertTrue(chk["ok"])
        self.assertEqual(chk["error_count"], 0)
        self.assertEqual(chk["counts"]["warnings"].get("NO_CONFIRMATION", 0), 0)
        self.assertEqual(chk["counts"]["warnings"].get("QUOTE_NOT_FOUND", 0), 0)

        # 2. Assert T4 + T5 + T7 nodes exist cleanly with required fields
        expected_ids = (
            "D20", "D21", "D22", "D23", "D24", "D25", "D26", "D27", "D28", "D29", "D30", "D31", "D32",
            "G5", "G6", "C8", "F1", "F10", "F11", "F12", "F13", "Q1", "Q2",
        )
        cards: dict[str, dict] = {}
        shows: dict[str, dict] = {}
        for nid in expected_ids:
            c_c, out_c, err_c = run_cli(["--root", str(dogfood_root), "--json", "card", nid])
            self.assertEqual(c_c, 0, msg=f"card {nid} failed: {out_c} {err_c}")
            cards[nid] = json.loads(out_c)
            c_s, out_s, err_s = run_cli(["--root", str(dogfood_root), "--json", "show", nid])
            self.assertEqual(c_s, 0, msg=f"show {nid} failed: {out_s} {err_s}")
            shows[nid] = json.loads(out_s)

        self.assertIn("委托", cards["D21"]["statement"])
        self.assertEqual(
            cards["D25"]["statement"],
            "事实落地中，人对复述的确认回答单独记为一条原话（source.confirmation），与最初原话一起保存。",
        )
        self.assertEqual(
            cards["D26"]["statement"],
            "带不确定语气的话默认记为猜想；人明确说确定或亲眼所见才记为事实。",
        )
        self.assertEqual(
            cards["D27"]["statement"],
            "新增“未决问题”节点类型（question），依赖它的决策被标记。",
        )
        self.assertEqual(
            cards["D28"]["statement"],
            "事实框架槽位（basis、certainty、scope、told_by）与 hearsay_only 标记。",
        )

        # F10 exact §1.3 statement, scope_universal, testimony(no basis/certainty) + document evidence, supported, no search
        self.assertEqual(cards["F10"]["kind"], "fact")
        self.assertEqual(cards["F10"]["statement"], "dsh 指 DeepSeek Harness,DeepSeek 开源的 Agent 程序。")
        self.assertTrue(cards["F10"]["scope_universal"])
        self.assertEqual(cards["F10"]["confidence"], "supported")
        self.assertFalse(cards["F10"]["hearsay_only"])
        f10_show = shows["F10"]
        self.assertEqual(len(f10_show["searches"]), 0)
        ev_kinds = {e["kind"]: e for e in f10_show["evidence"]}
        self.assertIn("testimony", ev_kinds)
        self.assertIsNone(ev_kinds["testimony"]["basis"])
        self.assertIsNone(ev_kinds["testimony"]["certainty"])
        self.assertIn("document", ev_kinds)
        self.assertEqual(ev_kinds["document"]["uri"], "https://www.deepseek.com/harness/")
        self.assertTrue(ev_kinds["document"]["reproducible"])

        # F11 restored T5 task book definition + live GitHub API experiment evidence preserved; deprecated in 0007 (superseded by F12)
        self.assertEqual(cards["F11"]["kind"], "fact")
        self.assertEqual(
            cards["F11"]["statement"],
            "项目仓库地址为 https://github.com/yeleo/Quine,截至 2026-11-28 尚无任何提交。",
        )
        self.assertEqual(
            shows["F11"]["note"],
            "awaiting read-back confirmation; reviewer's 2026-11-25 read-back date was wrong, corrected to 2026-11-28",
        )
        self.assertEqual(shows["F11"]["review_after"], "2026-12-05")
        self.assertTrue(shows["F11"]["deprecated"])
        self.assertEqual(cards["F11"]["validity"], "out")
        self.assertEqual(cards["F11"]["confidence"], "supported")
        self.assertGreaterEqual(cards["F11"]["evidence_counts"]["supports"], 1)

        # F12 post-push GitHub repo commits fact + experiment evidence (source.kind=evidence)
        self.assertEqual(cards["F12"]["kind"], "fact")
        self.assertIn("90370e25d4a9890be36bda14e014688637f273d5", cards["F12"]["statement"])
        self.assertIn("2026-11-25T08:36:01Z", cards["F12"]["statement"])
        self.assertEqual(cards["F12"]["confidence"], "supported")
        f12_evs = shows["F12"]["evidence"]
        self.assertEqual(len(f12_evs), 1)
        self.assertEqual(f12_evs[0]["kind"], "experiment")
        self.assertEqual(f12_evs[0]["result"], "supports")
        self.assertTrue(f12_evs[0]["reproducible"])

        # F13 privacy scan fact + experiment evidence (T8 part 2)
        self.assertEqual(cards["F13"]["kind"], "fact")
        self.assertIn("498b2b1", cards["F13"]["statement"])
        self.assertIn("非 noreply 邮箱 0 处", cards["F13"]["statement"])
        self.assertEqual(cards["F13"]["confidence"], "supported")
        f13_evs = shows["F13"]["evidence"]
        self.assertEqual(len(f13_evs), 1)
        self.assertEqual(f13_evs[0]["kind"], "experiment")
        self.assertEqual(f13_evs[0]["result"], "supports")
        self.assertTrue(f13_evs[0]["reproducible"])

        # D30 revised in T8 & Q2 answered by F13 (preserving original T5.5 node.created events)
        self.assertIn("T8 修订，修订文本经作者预览确认", cards["D30"]["statement"])
        self.assertNotIn("CI 全部", cards["D30"]["statement"])
        self.assertNotIn("须待作者另行确认", cards["D30"]["statement"])
        self.assertEqual(cards["Q2"]["question_status"], "answered")
        self.assertEqual(cards["Q2"]["answer_node"], "F13")

        # Q1 restored T5 task book definition
        self.assertEqual(cards["Q1"]["kind"], "question")
        self.assertEqual(cards["Q1"]["statement"], "评估实验的第三方盲评者与被试来源尚未确定。")
        self.assertEqual(shows["Q1"]["why_it_matters"], "决定 C8 能否被检验")
        self.assertEqual(cards["Q1"]["question_status"], "open")
        self.assertEqual(cards["Q1"]["validity"], "in")
        self.assertIsNone(cards["Q1"]["confidence"])

        # G6 & D29
        g6_stmt = (
            "人类只负责提供最基础的事实、决策、目标等信息;所有需要动手的工作,"
            "包括执行命令、改文件、配置、发布,都交给 AI 模型完成。"
        )
        d29_stmt = (
            "AI 不要求人类运行命令、编辑文件或点击设置;确实只有人才能做的事"
            "(登录、双因素、凭据,以及批准不可逆动作),AI 必须说明原因并给出最小操作。"
        )
        self.assertEqual(cards["G6"]["kind"], "goal")
        self.assertEqual(cards["G6"]["statement"], g6_stmt)
        self.assertEqual(cards["D29"]["kind"], "decision")
        self.assertEqual(cards["D29"]["statement"], d29_stmt)

        # D31 new review rule (recorded cleanly without revising D17 yet)
        self.assertEqual(cards["D31"]["kind"], "decision")
        self.assertEqual(cards["D31"]["validity"], "in")
        self.assertEqual(
            cards["D31"]["statement"],
            "上游有任何变动（包括变得更可靠），所有直接和间接受影响的内容都要复查；先由 AI 逐条查，只有结论可能要改或 AI 拿不准时才找人。",
        )
        self.assertIn("尚未实现", shows["D31"]["note"])

        # F1 revised (observation only) & D32 split out (sharding decision)
        self.assertEqual(cards["F1"]["kind"], "fact")
        self.assertEqual(cards["F1"]["validity"], "in")
        self.assertEqual(
            cards["F1"]["statement"],
            "AI 单次推理能处理的上下文有上限，但远大于人一次能同时关注的量。",
        )
        self.assertEqual(cards["D32"]["kind"], "decision")
        self.assertEqual(cards["D32"]["validity"], "in")
        self.assertEqual(
            cards["D32"]["statement"],
            "项目大到超出单次上下文时，用索引分片保证全量检查不遗漏。",
        )

        # 3. Verify T7 §1.2 & §1.3 exact event provenance & confirmations
        events = [
            json.loads(line)
            for p in sorted((get_data_dir(dogfood_root) / "events").glob("*.jsonl"))
            for line in p.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        created_by_sub = {
            ev["subject"]: ev
            for ev in events
            if ev["type"] == "node.created"
        }

        expected_readbacks_a = {
            "G5": "在同等的人力、时间与 token 配额下,通过对比使用与不使用 Quine 的效果来证明 Quine 的价值;远期希望形成论文。",
            "D21": "委托来源只适用于决策,事实不能被委托;委托产生的决策带 delegated 标记,不强制复核;拿不准时再问人。",
            "D23": "路线:先完成 Quine 自举,再为 Antigravity、Claude Code、DeepSeek Harness(dsh)、Codex 等平台做适配,最后在真实项目中结合不同 AI 模型与 IDE 环境测试。",
            "F10": "dsh 指 DeepSeek Harness,DeepSeek 开源的 Agent 程序。适用范围不限;来源是作者给出官网链接。",
        }
        for nid, expected_rb in expected_readbacks_a.items():
            ev = created_by_sub[nid]
            self.assertEqual(ev["source"]["kind"], "human_utterance", msg=nid)
            conf = ev["source"]["confirmation"]
            self.assertEqual(conf["quote"], AUTHOR_CONFIRMATION_A, msg=nid)
            self.assertEqual(conf["readback"], expected_rb, msg=nid)
            self.assertEqual(conf["first_reaction"], "accepted_as_is", msg=nid)
            self.assertEqual(conf["rounds"], 1, msg=nid)
            self.assertNotIn("same_as_quote", conf, msg=nid)

        f10_testimonies = [
            ev
            for ev in events
            if ev["type"] == "evidence.added"
            and ev["subject"] == "F10"
            and ev["payload"].get("kind") == "testimony"
        ]
        self.assertEqual(len(f10_testimonies), 1)
        f10_t_conf = f10_testimonies[0]["source"]["confirmation"]
        self.assertEqual(f10_testimonies[0]["source"]["kind"], "human_utterance")
        self.assertEqual(f10_t_conf["quote"], AUTHOR_CONFIRMATION_A)
        self.assertEqual(f10_t_conf["readback"], expected_readbacks_a["F10"])
        self.assertEqual(f10_t_conf["first_reaction"], "accepted_as_is")
        self.assertEqual(f10_t_conf["rounds"], 1)
        self.assertNotIn("same_as_quote", f10_t_conf)

        for nid in ("D20", "D24"):
            ev = created_by_sub[nid]
            self.assertEqual(ev["source"]["kind"], "human_utterance", msg=nid)
            self.assertTrue(ev["source"]["confirmation"].get("same_as_quote"), msg=nid)

        for nid in ("D25", "D26", "D27"):
            ev = created_by_sub[nid]
            self.assertEqual(ev["source"]["kind"], "human_utterance", msg=nid)
            self.assertEqual(ev["source"]["quote"], T5_THREE_Q_QUOTE, msg=nid)
            conf = ev["source"]["confirmation"]
            self.assertTrue(conf.get("same_as_quote"), msg=nid)
            self.assertEqual(conf["readback"], T5_THREE_Q_READBACK, msg=nid)

        for nid in ("D28", "Q1"):
            self.assertEqual(
                created_by_sub[nid]["source"],
                {"kind": "derivation", "ref": T5_RELAYED_REF},
                msg=nid,
            )

        self.assertEqual(
            created_by_sub["F11"]["source"],
            {"kind": "conversation_summary", "ref": AUTHOR_CONFIRMED_CONVERSATION_NODES_REF},
        )
        self.assertEqual(created_by_sub["F12"]["source"], {"kind": "evidence"})
        f12_ev_events = [
            ev for ev in events if ev["type"] == "evidence.added" and ev["subject"] == "F12"
        ]
        self.assertEqual(len(f12_ev_events), 1)
        self.assertEqual(f12_ev_events[0]["source"], {"kind": "evidence"})

        # G6 & D29 provenance & confirmations
        g6_src = created_by_sub["G6"]["source"]
        self.assertEqual(g6_src["kind"], "human_utterance")
        self.assertEqual(
            " ".join(g6_src["quote"].split()),
            " ".join("注意  人类只管最基础的事实、决策、目标等信息  所有需要动手的都应该交由ai模型完成".split()),
        )
        self.assertEqual(g6_src["quote"], "注意  人类只管最基础的事实、决策、目标等信息  所有需要动手的都应该交由ai模型完成")
        self.assertEqual(g6_src["confirmation"]["quote"], "G6 确认")
        self.assertEqual(g6_src["confirmation"]["readback"], g6_stmt)
        self.assertEqual(g6_src["confirmation"]["first_reaction"], "accepted_as_is")
        self.assertEqual(g6_src["confirmation"]["rounds"], 1)
        self.assertNotIn("same_as_quote", g6_src["confirmation"])

        d29_src = created_by_sub["D29"]["source"]
        self.assertEqual(d29_src["kind"], "human_utterance")
        self.assertEqual(d29_src["quote"], "D29 确认")
        self.assertTrue(d29_src["confirmation"]["same_as_quote"])
        self.assertEqual(d29_src["confirmation"]["readback"], d29_stmt)
        self.assertEqual(d29_src["confirmation"]["first_reaction"], "accepted_as_is")
        self.assertEqual(d29_src["confirmation"]["rounds"], 1)

        # Retained T5.5 Hydrogen-authored items D30 & Q2 (node.created preserved; revised/answered in T8)
        for nid in ("D30", "Q2"):
            self.assertEqual(
                created_by_sub[nid]["source"],
                {"kind": "derivation", "ref": T55_AUTHORED_REF},
                msg=nid,
            )
            self.assertNotIn("经作者批准", created_by_sub[nid]["payload"]["statement"])
            self.assertNotIn("approved by author", created_by_sub[nid]["source"]["ref"])
        revised_d30 = [ev for ev in events if ev["type"] == "node.revised" and ev["subject"] == "D30"]
        self.assertEqual(len(revised_d30), 1)
        self.assertEqual(revised_d30[0]["source"]["quote"], "可以")
        self.assertEqual(revised_d30[0]["source"]["confirmation"]["quote"], "可以")
        answered_q2 = [ev for ev in events if ev["type"] == "question.answered" and ev["subject"] == "Q2"]
        self.assertEqual(len(answered_q2), 1)
        self.assertEqual(answered_q2[0]["source"]["quote"], "可以")
        self.assertEqual(answered_q2[0]["source"]["confirmation"]["quote"], "可以")

        # 4. T9 edge triage: 12 confirmed, 4 rejected + relinked (proposed), 1 investigating
        expected_edge_states = (
            ("D16", "depends", "D6", "confirmed"),
            ("D16", "depends", "G1", "confirmed"),
            ("D17", "depends", "D1", "confirmed"),
            ("D17", "depends", "F1", "rejected"),
            ("D18", "depends", "D8", "confirmed"),
            ("D18", "depends", "G1", "confirmed"),
            ("D19", "depends", "G2", "confirmed"),
            ("D19", "depends", "G4", "confirmed"),
            ("D20", "depends", "G1", "confirmed"),
            ("D21", "depends", "G1", "confirmed"),
            ("D24", "depends", "D23", "confirmed"),
            ("D25", "depends", "G1", "confirmed"),
            ("D29", "depends", "G6", "confirmed"),
            ("C8", "depends", "G5", "rejected"),
            ("C8", "supports", "G5", "confirmed"),
            ("D26", "depends", "G1", "rejected"),
            ("D26", "depends", "G2", "confirmed"),
            ("D27", "depends", "G1", "rejected"),
            ("D27", "depends", "G2", "confirmed"),
            ("D30", "depends", "Q2", "rejected"),
            ("D30", "depends", "F13", "rejected"),
            ("D31", "depends", "G1", "confirmed"),
        )
        for src, etype, expected_dst, expected_state in expected_edge_states:
            if src not in shows:
                c_s, out_s, err_s = run_cli(["--root", str(dogfood_root), "--json", "show", src])
                self.assertEqual(c_s, 0, msg=f"show {src} failed: {out_s} {err_s}")
                shows[src] = json.loads(out_s)
            outgoing = shows[src]["edges"]["outgoing"]
            self.assertTrue(
                any(
                    e["type"] == etype and e["dst"] == expected_dst and e["state"] == expected_state
                    for e in outgoing
                ),
                msg=f"expected {src}-[{etype}:{expected_state}]->{expected_dst} in {outgoing}",
            )
        edge_states: dict[tuple[str, str, str, str], str] = {}
        for ev in events:
            if ev["type"] in ("edge.proposed", "edge.resolved"):
                pl = ev["payload"]
                edge = pl["edge"]
                ekey = (
                    str(edge.get("src", "")),
                    str(edge.get("type", "")),
                    str(edge.get("dst", "")),
                    str(edge.get("option", "")),
                )
                edge_states[ekey] = "proposed" if ev["type"] == "edge.proposed" else str(pl.get("state", ""))
        expected_unresolved = sum(1 for st_val in edge_states.values() if st_val in ("proposed", "investigating"))
        unresolved_warnings = [w for w in chk["warnings"] if w["code"] == "UNRESOLVED_EDGE"]
        quote_reused_warnings = [w for w in chk["warnings"] if w["code"] == "QUOTE_REUSED"]
        self.assertEqual(chk["counts"]["warnings"].get("UNRESOLVED_EDGE", 0), expected_unresolved)
        self.assertEqual(len(unresolved_warnings), expected_unresolved)
        self.assertEqual(chk["counts"]["warnings"].get("QUOTE_REUSED", 0), 6)
        self.assertEqual(len(quote_reused_warnings), 6)
        self.assertGreaterEqual(chk["nodes"], 61)
        self.assertGreaterEqual(chk["edges"], 30)
        self.assertGreaterEqual(chk["events"], 148)

        # 5. Offline CI parity check: rebuild_dogfood.py --check-temp --no-pyyaml --no-pypi --no-github
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "tools" / "rebuild_dogfood.py"),
                    "--dogfood-root",
                    tmp,
                    "--ops-dir",
                    str(dogfood_root / "ops"),
                    "--no-pyyaml",
                    "--no-pypi",
                    "--no-github",
                ],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=False,
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            rebuild_summary = json.loads(proc.stdout)
            expected_ops_files = [p.name for p in sorted((dogfood_root / "ops").glob("*.json"))]
            self.assertEqual(rebuild_summary["applied_ops_files"], expected_ops_files)
            self.assertTrue(
                {
                    "0001-t4-nodes.json",
                    "0002-t5-nodes.json",
                    "0003-t7-nodes.json",
                    "0004-post-push-fact.json",
                    "0005-t8-f13-q2-d30.json",
                    "0006-t9-edge-triage.json",
                    "0007-deprecate-f11.json",
                    "0008-d31-review-rule.json",
                    "0009-resolve-four-edges.json",
                    "0010-f1-split-d32-edges.json",
                }.issubset(expected_ops_files)
            )
            live_probe_events = sum(
                1
                for ev in events
                if ev["type"] == "evidence.added"
                and (
                    ev["payload"].get("evidence_id") in {"ev-F7-2", "ev-C6-1"}
                    or (
                        ev["subject"] == "F11"
                        and ev["payload"].get("uri") == "https://api.github.com/repos/yeleo/Quine"
                    )
                )
            )
            self.assertEqual(rebuild_summary["nodes"], chk["nodes"])
            self.assertEqual(rebuild_summary["edges"], chk["edges"])
            self.assertEqual(rebuild_summary["total_events"], chk["events"] - live_probe_events)
            self.assertEqual(rebuild_summary["errors"], 0)
            c_tchk, out_tchk, _ = run_cli(["--root", tmp, "--json", "check"])
            self.assertEqual(c_tchk, 0, msg=out_tchk)

            # Verify node/edge parity per docs/en/evaluation-plan.md (CI offline probes omit live PyYAML/PyPI/GitHub evidence on F7, F11, C6)
            c_q, out_q, _ = run_cli(["--root", str(dogfood_root), "--json", "questions"])
            self.assertEqual(c_q, 0)
            q_committed = json.loads(out_q)
            c_qo, out_qo, _ = run_cli(["--root", str(dogfood_root), "--json", "questions", "--open"])
            self.assertEqual(c_qo, 0)
            qo_committed = json.loads(out_qo)
            c_qt, out_qt, _ = run_cli(["--root", tmp, "--json", "questions"])
            self.assertEqual(c_qt, 0)
            q_tmp = json.loads(out_qt)
            c_qot, out_qot, _ = run_cli(["--root", tmp, "--json", "questions", "--open"])
            self.assertEqual(c_qot, 0)
            qo_tmp = json.loads(out_qot)
            self.assertEqual(q_committed["count"], q_tmp["count"])
            self.assertEqual(qo_committed["count"], qo_tmp["count"])
            self.assertIn("Q1", {q["id"] for q in qo_committed["questions"]})
            self.assertNotIn("Q2", {q["id"] for q in qo_committed["questions"]})

            probe_nodes = {"F7", "F11", "C6"}
            c_l, out_l, _ = run_cli(["--root", str(dogfood_root), "--json", "tree", "--view", "layers"])
            c_lt, out_lt, _ = run_cli(["--root", tmp, "--json", "tree", "--view", "layers"])
            self.assertEqual(c_l, 0)
            self.assertEqual(c_lt, 0)
            commit_obj = json.loads(out_l)
            tmp_obj = json.loads(out_lt)
            self.assertEqual(commit_obj["layer_order"], tmp_obj["layer_order"])
            commit_ids = [n["id"] for layer in commit_obj["layers"] for n in layer["nodes"]]
            tmp_ids = [n["id"] for layer in tmp_obj["layers"] for n in layer["nodes"]]
            self.assertEqual(sorted(commit_ids), sorted(tmp_ids))
            for nid in commit_ids:
                rc1, o1, _ = run_cli(["--root", str(dogfood_root), "--json", "card", nid])
                rc2, o2, _ = run_cli(["--root", tmp, "--json", "card", nid])
                self.assertEqual(rc1, 0, msg=nid)
                self.assertEqual(rc2, 0, msg=nid)
                c1, c2 = json.loads(o1), json.loads(o2)
                for fld in (
                    "kind", "statement", "scope", "scope_universal", "question_status",
                    "answer_node", "validity", "delegated", "hearsay_only",
                    "blocked_by_open_question", "options", "under", "depends",
                ):
                    self.assertEqual(c1[fld], c2[fld], msg=f"node {nid} field {fld} mismatch")
                if nid not in probe_nodes:
                    self.assertEqual(c1["confidence"], c2["confidence"], msg=f"node {nid} confidence mismatch")
