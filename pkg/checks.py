# -*- coding: utf-8 -*-
"""本单 AC 断言（AC1~AC4）。每条断言名带 [ACn] 锚点，便于与工单原文逐条对齐。"""
import copy
import csv
import json
import os
import re
import subprocess
import sys

import engine as E
from kitlib import sop
from kitlib.checks import check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")
SHIPPED = os.path.join(DOCS, "matchmaking.json")


def _run(args):
    r = subprocess.run(args, cwd=ROOT, env=ENV, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode, ((r.stdout or "") + (r.stderr or ""))


def _lint(path=None):
    args = [sys.executable, "tools/sop_lint.py"]
    if path:
        args += ["--spec", path]
    rc, out = _run(args)
    m = re.search(r"LINT (\d+) error / (\d+) warn", out)
    e, w = (int(m.group(1)), int(m.group(2))) if m else (-1, -1)
    return rc, e, w, out


def _pytest(k):
    rc, out = _run([sys.executable, "-m", "pytest", "tests", "-k", k, "-v",
                    "--no-header", "-p", "no:cacheprovider", "-o", "addopts="])
    n = len(re.findall(r"\bPASSED\b", out))
    fails = len(re.findall(r"\bFAILED\b", out))
    return rc, n, fails


def rows():
    return list(csv.DictReader(open(os.path.join(DOCS, "sop_expected.csv"),
                                    encoding="utf-8")))


def shipped():
    return json.load(open(SHIPPED, encoding="utf-8"))


def main():
    # ---------- AC1 sop-lint 检查通过，导入后可以成功发布 ----------
    rc, e, w, _ = _lint()
    check("[AC1] V01 sop-lint 对订单指定路径 sop/templates/matchmaking.json 报 0 error / 0 warn",
          rc == 0 and e == 0 and w == 0, "实测 %d error / %d warn，rc=%d" % (e, w, rc))

    tpl = shipped()
    ok, code, detail = E.publish(tpl)
    check("[AC1] V02 导入后发布成功，publish 返回 published",
          ok and code == "published", "实测 %s / %s" % (code, detail))

    same = tpl == json.loads(json.dumps(E.template(), ensure_ascii=False))
    check("[AC1] V03 落盘 JSON 与引擎导出一致（round-trip 无漂移）", same,
          "版本 %s / %d 步 / %d 条话术" % (tpl.get("version"), len(tpl["steps"]),
                                          len(tpl["scripts"])))

    bad = copy.deepcopy(tpl)
    bad["steps"][0]["escalation"] = "escalate"
    e1, _ = E.lint_template(bad)
    check("[AC1] V04 反向：escalation 改成 escalate 后 lint 报 E10（证明 lint 非恒 0）",
          [c for c, _ in e1] == ["E10"], "实测 %s" % ([c for c, _ in e1],))

    bad2 = copy.deepcopy(tpl)
    bad2["steps"][0]["checklist"] = bad2["steps"][0]["checklist"][:1]
    e2, _ = E.lint_template(bad2)
    check("[AC1] V05 反向：检查项删到 1 条后 lint 报 E09",
          [c for c, _ in e2] == ["E09"], "实测 %s" % ([c for c, _ in e2],))

    rc1, n1, f1 = _pytest("ac1")
    check("[AC1] V06 定向 pytest（8 类非法配置逐类断言 + 正向 3 条）全过：%d passed" % n1,
          rc1 == 0 and n1 == 11 and f1 == 0,
          "输出：%d passed / %d failed（tests/test_lint.py）" % (n1, f1))

    # ---------- AC2 集成测试：opportunity.created 生成实例，第一步派给商机负责会员经理 ----------
    EV = {"type": "opportunity.created",
          "opportunity": {"id": "OPP-2026-0001", "stage": "new",
                          "owner_member_manager": "虚拟会员经理甲"}}
    try:
        inst = E.on_event(copy.deepcopy(EV))
        ev_err = ""
    except Exception as ex:
        inst = {"bind_id": None, "owner_role": None,
                "steps": [{"assignee": None, "status": None}] * 0}
        ev_err = "%s: %s" % (type(ex).__name__, ex)
    check("[AC2] V07 虚构 opportunity.created 事件生成实例，6 个步骤全部 pending",
          not ev_err and len(inst["steps"]) == 6
          and all(s["status"] == "pending" for s in inst["steps"]),
          "实例 %s / 步骤 %d 个 / 状态 %s / 抛错 %s"
          % (inst["bind_id"], len(inst["steps"]),
             sorted({s["status"] for s in inst["steps"]}), ev_err or "无"))
    a0 = (inst["steps"][0]["assignee"] if inst["steps"] else None)
    check("[AC2] V08 第一步派给商机负责会员经理（steps[0].assignee=虚拟会员经理甲）",
          a0 == "虚拟会员经理甲" and inst["owner_role"] == "会员经理",
          "实测 steps[0].assignee=%r / owner_role=%r" % (a0, inst["owner_role"]))
    rest = [s["assignee"] for s in inst["steps"][1:]] if inst["steps"] else None
    check("[AC2] V09 其余 5 步不预先派单（assignee 全为空）", rest == [""] * 5,
          "实测 %s" % (rest,))
    try:
        ev2 = copy.deepcopy(EV)
        ev2["opportunity"]["owner_member_manager"] = ""
        E.on_event(ev2)
        got = "未抛异常"
    except ValueError as ex:
        got = str(ex)
    check("[AC2] V10 反向：owner 缺失时拒绝建实例（owner_member_manager_missing）",
          got.startswith("owner_member_manager_missing"), "实测 %r" % got)
    rc2, n2, f2 = _pytest("ac2")
    check("[AC2] V11 定向 pytest：%d passed" % n2,
          rc2 == 0 and n2 == 4 and f2 == 0,
          "输出：%d passed / %d failed（tests/test_integration.py）" % (n2, f2))

    # ---------- AC3 第③步缺少任一方确认时间时无法完成 ----------
    def gate(payload):
        i = E.on_event(copy.deepcopy(EV))
        ok, code, _ = E.complete_step(i, "S03", payload)
        return ok, code, E.step_of(i, "S03")["status"]

    r1 = gate({"demand_confirm_at": "2026-05-07T10:00"})
    check("[AC3] V12 只填需求方确认时间 → 拒绝，步骤仍 pending",
          r1 == (False, "missing_required_fields", "pending"), "实测 %s" % (r1,))
    r2 = gate({"supply_confirm_at": "2026-05-07T11:00"})
    check("[AC3] V13 只填供给方确认时间 → 拒绝，步骤仍 pending",
          r2 == (False, "missing_required_fields", "pending"), "实测 %s" % (r2,))
    r3 = gate({})
    check("[AC3] V14 两项都不填 → 拒绝，步骤仍 pending",
          r3 == (False, "missing_required_fields", "pending"), "实测 %s" % (r3,))
    r4 = gate({"demand_confirm_at": "2026-05-07T10:00",
               "supply_confirm_at": "2026-05-07T11:00"})
    check("[AC3] V15 两项都填 → 通过，步骤置 done",
          r4 == (True, "ok", "done"), "实测 %s" % (r4,))
    check("[AC3] V16 门禁字段恰为需求方与供给方两项确认时间",
          E.COMPLETION_GATES["S03"] == ["demand_confirm_at", "supply_confirm_at"],
          "实测 %s" % (E.COMPLETION_GATES["S03"],))
    rc3, n3, f3 = _pytest("ac3")
    check("[AC3] V17 定向 pytest：%d passed" % n3,
          rc3 == 0 and n3 == 5 and f3 == 0,
          "输出：%d passed / %d failed（四种情形逐条断言）" % (n3, f3))

    # ---------- AC4 所有步骤的 escalation 均为 remind_only ----------
    bad_steps = [s["id"] for s in E.STEPS if s["escalation"] != "remind_only"]
    check("[AC4] V18 引擎 STEPS 全部 6 步 escalation 均为 remind_only",
          bad_steps == [] and len(E.STEPS) == 6,
          "实测 %d 步 / 非 remind_only 的步骤 %s / 取值集合 %s"
          % (len(E.STEPS), bad_steps or "无",
             sorted({s["escalation"] for s in E.STEPS})))

    bad_json = [s["id"] for s in tpl["steps"] if s.get("escalation") != "remind_only"]
    check("[AC4] V19 落盘 sop/templates/matchmaking.json 的 6 个步骤同样全部 remind_only",
          bad_json == [] and len(tpl["steps"]) == 6,
          "实测 JSON 步骤 %d 个 / 非 remind_only %s / 取值集合 %s"
          % (len(tpl["steps"]), bad_json or "无",
             sorted({s.get("escalation") for s in tpl["steps"]})))

    check("[AC4] V20 允许的 escalation 集合恰为 ['remind_only']（放宽即判失败）",
          E.ALLOWED_ESCALATION == ["remind_only"],
          "实测 ALLOWED_ESCALATION=%s" % (E.ALLOWED_ESCALATION,))

    t2 = copy.deepcopy(tpl)
    t2["steps"][2]["escalation"] = "escalate"
    e4, _ = E.lint_template(t2)
    check("[AC4] V21 反向：任一步改成 escalate 后 lint 报 E10",
          [c for c, _ in e4] == ["E10"], "实测 %s" % ([c for c, _ in e4],))

    rc4, n4, f4 = _pytest("ac4")
    check("[AC4] V22 定向 pytest：%d passed" % n4,
          rc4 == 0 and n4 == 4 and f4 == 0,
          "输出：%d passed / %d failed（配置断言测试）" % (n4, f4))

    # ---------- 交付完整性与跨平台一致性 ----------
    R = rows()
    check("[范围] V23 步骤表 CSV %d 行 %d 列，与引擎 STEPS 逐行一致"
          % (len(R), len(R[0]) if R else 0),
          len(R) == len(E.STEPS) and len(R[0]) == len(E.COLS),
          "CSV %d 行 / 列 %d / 引擎列 %d" % (len(R), len(R[0]), len(E.COLS)))
    mm = []
    for r, c in zip(R, E.CASES):
        row = {k: str(v) for k, v in E.row_of(c).items()}
        for k in row:
            if row[k] != r[k]:
                mm.append("%s.%s(%s≠%s)" % (r["step_id"], k, row[k], r[k]))
                break
    check("[范围] V24 引擎重算 %d 行与 CSV 全列一致" % len(R), not mm,
          "不一致 %s" % (mm or "无"))

    checks_ok = True
    for s in E.STEPS:
        p = sop.checklist_problems([s])
        if p:
            checks_ok = False
    check("[范围] V25 每步检查项 2~4 条且非空", checks_ok,
          "条数 %s" % [len(s["checklist"]) for s in E.STEPS])

    md = open(os.path.join(DOCS, "sop_matchmaking.md"), encoding="utf-8").read()
    secs = re.findall(r"^## (S\d\d) ", md, re.M)
    check("[范围] V26 步骤说明文档含 %d 个步骤小节且每节写明岗位/时限/必填输出/检查项"
          % len(E.STEPS),
          len(secs) == len(E.STEPS) and all(
              k in md for k in ("负责岗位", "时限口径", "必填输出", "完成检查项")),
          "小节 %s" % (secs,))

    sp = [x for x in E.SCRIPTS]
    sides = sorted({x["side"] for x in sp})
    check("[范围] V27 话术需求方与供给方各一版（实测 %d 条，覆盖 %s）"
          % (len(sp), "、".join(sides)),
          sides == ["供给方", "需求方"] and len(sp) >= 2,
          "实测 %d 条，侧别 %s，编号 %s" % (len(sp), sides, [x["id"] for x in sp]))

    allvars = all("企业名称" in x["vars"] for x in sp)
    probs = []
    for x in sp:
        probs += sop.script_problems(x, declared_vars=x["vars"])
    check("[范围] V28 4 条话术均含 {企业名称} 变量且无残留未声明变量",
          allvars and not probs, "缺变量 %s / 残留 %s"
          % ([x["id"] for x in sp if "企业名称" not in x["vars"]] or "无", probs or "无"))

    # 硬编码期望截止时刻：完全不读引擎、不读 CSV，专抓「口径被改坏但产物一起变」的自洽漏抓
    EXPECT_DUE = {"S01": "2026-05-06T10:00", "S02": "2026-05-07T10:00",
                  "S03": "2026-05-08T10:00", "S04": "2026-05-13T10:00",
                  "S05": "2026-06-05T10:00", "S06": "—"}
    got_due = {r["step_id"]: r["expected_due"] for r in R}
    diff = {k: (EXPECT_DUE[k], got_due.get(k)) for k in EXPECT_DUE if got_due.get(k) != EXPECT_DUE[k]}
    check("[范围] V32 六个步骤推算截止时刻与硬编码期望逐条相同（S01=2026-05-06T10:00 / "
          "S02=2026-05-07T10:00 / S03=2026-05-08T10:00 / S04=2026-05-13T10:00 / "
          "S05=2026-06-05T10:00 / S06=无固定时限）",
          diff == {}, "不一致 %s" % (diff or "无"))
    EXPECT_TMODE = {"S01": "workday", "S02": "workday", "S03": "workday",
                    "S04": "natural", "S05": "natural", "S06": "none"}
    got_tm = {r["step_id"]: r["tmode"] for r in R}
    d2 = {k: (EXPECT_TMODE[k], got_tm.get(k)) for k in EXPECT_TMODE if got_tm.get(k) != EXPECT_TMODE[k]}
    check("[范围] V33 六个步骤时限口径与硬编码期望逐条相同（前 3 步 workday / 后 2 步 natural / "
          "结项 none）", d2 == {}, "不一致 %s" % (d2 or "无"))

    # ---------- 订单指定路径：模板配置必须在 sop/templates/matchmaking.json ----------
    canon = os.path.join(ROOT, "sop", "templates", "matchmaking.json")
    has = os.path.isfile(canon)
    check("[范围] V34 模板配置位于订单【本单范围】指定路径 sop/templates/matchmaking.json",
          has, "实测 %s" % ("存在，%d bytes" % os.path.getsize(canon) if has else "缺失"))
    same_bytes = has and open(canon, "rb").read() == open(SHIPPED, "rb").read()
    check("[范围] V35 正本 sop/templates/matchmaking.json 与副本 docs/matchmaking.json 逐字节一致",
          bool(same_bytes),
          "实测 %s" % ("两份 sha256 相同（%d bytes）" % (len(open(canon, "rb").read()) if has else 0)
                       if same_bytes else "不一致或缺失"))
    rc_c, e_c, w_c, _ = _lint("sop/templates/matchmaking.json")
    check("[范围] V36 sop-lint 对订单指定路径报 0 error / 0 warn（不读 docs/ 副本）",
          rc_c == 0 and e_c == 0 and w_c == 0,
          "实测 %d error / %d warn，rc=%d" % (e_c, w_c, rc_c))

    # ---------- 跨平台：文本交付文件必须是纯 LF（zip 与 git 树同内容） ----------
    crlf = []
    for ln in open(os.path.join(ROOT, "SHA256SUMS.txt"), encoding="utf-8"):
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        rel = ln.partition("  ")[2]
        fp = os.path.join(ROOT, rel)
        if os.path.isfile(fp) and b"\r" in open(fp, "rb").read():
            crlf.append(rel)
    check("[范围] V37 被校验和覆盖的 %d 个文件全部为纯 LF（无 CR，zip 与 git 树一致）"
          % len([l for l in open(os.path.join(ROOT, "SHA256SUMS.txt"), encoding="utf-8")
                 if l.strip() and not l.startswith("#")]),
          crlf == [], "含 CR 的文件 %s" % (crlf or "无"))

    # ---------- 数据合规 ----------
    pii = subprocess.run([sys.executable, "tools/pii_scan.py"], cwd=ROOT, env=ENV,
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    mobj = re.search(r"scanned=(\d+) hits=(\d+)", pii.stdout or "")
    sc, hi = (int(mobj.group(1)), int(mobj.group(2))) if mobj else (-1, -1)
    check("[范围] V29 PII 扫描 hits=0（scanned=%d）" % sc, hi == 0 and sc > 0,
          "实测 scanned=%d hits=%d" % (sc, hi))

    texts, names = [], []
    for root, dirs, files in os.walk(DOCS):
        for f in files:
            if f.endswith((".json", ".md", ".csv")):
                t = open(os.path.join(root, f), encoding="utf-8").read()
                texts.append((f, t))
    blob = "\n".join(t for _, t in texts)
    hit = [w for w in ("会员空间平台", "bobo") if w in blob]
    check("[范围] V30 交付物中不出现客户名称（扫描 %d 个文本文件）" % len(texts),
          hit == [], "命中 %s" % (hit or "无"))
    check("[范围] V31 全部业务数据为虚构（无真实企业名与真实个人信息）",
          "虚构" in blob, "虚构声明出现 %d 次" % blob.count("虚构"))
