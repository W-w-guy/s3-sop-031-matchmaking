# -*- coding: utf-8 -*-
"""商机撮合 SOP 模板配置引擎（全部虚构数据，仅用于本单交付）。

口径（虚构）：
  · 触发：event=opportunity.created —— S3-MATCH 在采纳匹配或受理对接请求后生成商机
  · 绑定对象：opportunity；主责岗位：会员经理
  · 时限口径三类，不混用：
      work    工作日 09:00–18:00 内消耗（「N 个工作日」按 8 工作小时/日换算）
      natural 自然时间连续累加（「N 个自然日」按 24 小时/日）
      none    无固定时限（由动作触发，如结项）
  · 升级方式：全部 remind_only —— 升级由商机阶段 SLA 负责，本模板只提醒不升级，
    避免与商机 SLA 重复通知（工单原文要求）
"""
from datetime import datetime, timedelta

from kitlib import sop

WORK = (9, 18)
WORKDAYS_ONLY = True
HOLIDAYS = ()

ROLES = ["会员经理", "撮合专员", "商机负责人"]

TRIGGER_EVENT = "opportunity.created"
BIND_OBJECT = "opportunity"
OWNER_ROLE = "会员经理"
TEMPLATE_ID = "sop.templates.matchmaking"
TEMPLATE_VERSION = "1.0.0"

EVENT_TYPES = ["opportunity.created", "opportunity.stage_changed",
               "opportunity.closed", "membership.activated"]

ESCALATION_REMIND_ONLY = "remind_only"
ALLOWED_ESCALATION = ["remind_only"]

# 完成门禁：第③步「需求方确认时间」与「供给方确认时间」两项都填才能完成
COMPLETION_GATES = {"S03": ["demand_confirm_at", "supply_confirm_at"]}

# 结项可选结果
SETTLE_RESULTS = ["成交", "未成交", "搁置"]
MEET_FORMS = ["一对一引荐", "沙龙", "闭门会"]

# 步骤定义：6 步，每步含负责岗位 / 协作岗位 / 时限口径 / 必填输出 / 2~4 条检查项 / 升级方式
STEPS = [
    dict(id="S01", name="需求受理", role="会员经理", support=["撮合专员"],
         tmode="workday", sla=1, sla_desc="受理后 1 个工作日内完成",
         outputs=["需求卡：需求类型、行业、区域、预算区间、期望时间",
                  "需求卡字段完整性校验结果",
                  "可见范围：公开 / 仅员工撮合",
                  "敏感需求标记：融资并购类已设为仅员工撮合"],
         checklist=["需求卡必填字段是否完整",
                    "可见范围是否设置正确",
                    "融资并购等敏感需求是否已设为仅员工撮合"],
         escalation=ESCALATION_REMIND_ONLY),
    dict(id="S02", name="匹配复核", role="会员经理", support=["撮合专员"],
         tmode="workday", sla=2, sla_desc="2 个工作日内完成匹配复核",
         outputs=["采纳的候选方（至少 1 家，含匹配依据）",
                  "未采纳候选方的排除原因"],
         checklist=["是否至少采纳 1 家候选方",
                    "采纳是否写明匹配依据",
                    "未采纳的候选方是否写明排除原因"],
         escalation=ESCALATION_REMIND_ONLY),
    dict(id="S03", name="双方意愿确认", role="会员经理", support=["撮合专员"],
         tmode="workday", sla=3, sla_desc="3 个工作日内完成首次联系并取得双方确认",
         outputs=["需求方确认时间（demand_confirm_at）",
                  "供给方确认时间（supply_confirm_at）",
                  "首次联系记录：渠道与联系时间"],
         checklist=["需求方与供给方确认时间两项是否都填",
                    "双方同意前是否未交换联系方式",
                    "首次联系是否在 3 个工作日内"],
         escalation=ESCALATION_REMIND_ONLY),
]

STEPS += [
    dict(id="S04", name="引荐或约见", role="会员经理", support=["撮合专员"],
         tmode="natural", sla=7, sla_desc="双方确认后 7 个自然日内完成引荐或约见",
         outputs=["形式：一对一引荐 / 沙龙 / 闭门会",
                  "约见时间",
                  "约见记录：参与方与议题"],
         checklist=["形式是否在三种之内",
                    "约见时间是否落在双方确认后 7 个自然日内",
                    "约见记录是否已留存"],
         escalation=ESCALATION_REMIND_ONLY),
    dict(id="S05", name="对接后回访", role="会员经理", support=[],
         tmode="natural", sla=30, sla_desc="约见后 30 个自然日内完成回访",
         outputs=["进展说明", "是否进入下一阶段的判定"],
         checklist=["是否在约见后 30 个自然日内完成回访",
                    "进展说明是否已记录"],
         escalation=ESCALATION_REMIND_ONLY),
    dict(id="S06", name="结项记录", role="会员经理", support=["商机负责人"],
         tmode="none", sla=None, sla_desc="无固定时限：由结项动作触发",
         outputs=["结项结果：成交 / 未成交及原因 / 搁置",
                  "双方满意度 1–5",
                  "成交金额（可选，以分为单位，由员工填写）"],
         checklist=["结项结果是否在三种之内",
                    "满意度是否为 1–5 的整数",
                    "成交金额是否为整数分（成交时必填）"],
         escalation=ESCALATION_REMIND_ONLY),
]

# 话术：需求方版 / 供给方版各一版（工单要求「双方话术各一版」），变量含 {企业名称}
SCRIPTS = [
    dict(id="T01", kind="话术", side="需求方", scene="首次联系", channel="电话",
         version="正式版", vars=["企业名称", "联系人", "对接人"],
         limit=None,
         body="您好，我是{企业名称}会员空间的会员经理{对接人}。您提交的需求我们已经收到，"
              "正在做匹配复核。想跟{联系人}确认一下需求卡里的预算区间和期望时间是否还准确，"
              "大概占用您三分钟。"),
    dict(id="T02", kind="话术", side="供给方", scene="首次联系", channel="电话",
         version="正式版", vars=["企业名称", "联系人", "对接人"],
         limit=None,
         body="您好，我是{企业名称}会员空间的会员经理{对接人}。有一位需求方的情况和您的能力方向接近，"
              "想先跟{联系人}确认是否愿意接收这次引荐，以及方便沟通的时间段。"
              "在双方都确认之前，我们不会把任何联系方式给到对方。"),
    dict(id="T03", kind="话术", side="需求方", scene="引荐确认", channel="企业微信",
         version="正式版", vars=["企业名称", "联系人", "对接人", "时段"],
         limit=None,
         body="{联系人}您好，供给方那边已经确认接受这次引荐。我们计划的沟通形式与时段是{时段}，"
              "确认后我会把对方的公开信息同步给您。联系方式仍按约定，在您明确同意后再交换。"
              "——{企业名称}会员经理{对接人}"),
    dict(id="T04", kind="话术", side="供给方", scene="引荐确认", channel="企业微信",
         version="正式版", vars=["企业名称", "联系人", "对接人", "时段"],
         limit=None,
         body="{联系人}您好，需求方已确认，沟通时段为{时段}。我会把需求方的公开需求卡同步给您，"
              "不含联系信息。约见结束后 30 个自然日内我会回访一次，跟您确认进展。"
              "——{企业名称}会员经理{对接人}"),
]

CATS = [
    ("K1", "需求受理与可见范围"),
    ("K2", "匹配复核与候选方采纳"),
    ("K3", "双方意愿确认（双确认门禁）"),
    ("K4", "引荐或约见"),
    ("K5", "对接后回访"),
    ("K6", "结项记录"),
]

CAT_OF_STEP = {"S01": "K1", "S02": "K2", "S03": "K3",
               "S04": "K4", "S05": "K5", "S06": "K6"}

BASE = datetime(2026, 5, 6, 10, 0)   # 虚构：周三 10:00 收到 opportunity.created

COLS = ["step_id", "step_name", "role", "support", "tmode", "sla_value", "sla_unit",
        "sla_desc", "output_count", "checklist_count", "escalation", "cat",
        "expected_due", "expected_outputs"]

CASES = []
for s in STEPS:
    c = dict(s)
    c["cats"] = [CAT_OF_STEP[s["id"]]]
    c["start"] = BASE
    CASES.append(c)


def case_id(c):
    return c["id"]


def cats_of(c):
    return c["cats"]


def due(start, sla, tmode="workday"):
    """按时限口径推算截止时刻。

    tmode="workday" 第 N 个工作日（含起点当日为第 1 个工作日），周末不计
    tmode="natural" 第 N 个自然日（按 24 小时/日连续累加）
    tmode="none"    无固定时限，返回空串（不假装有截止时刻）

    为什么不用 deadline(hours) 近似「N 个工作日」：deadline 按时段内小时消耗，
    把 1 个工作日折成 8 小时会得到「1.9 个工作日」这种既不整也不符业务含义的时刻。
    """
    if tmode == "none" or sla is None:
        return ""
    if tmode == "natural":
        return start + timedelta(days=sla)
    return sop.workdays_after(start, sla, work=WORK, holidays=HOLIDAYS)

SLA_UNIT = {"workday": "工作日", "natural": "自然日", "none": "—"}


def row_of(c):
    tm = c.get("tmode", "workday")
    d = due(c["start"], c["sla"], tm)
    return dict(step_id=c["id"], step_name=c["name"], role=c["role"],
                support="、".join(c.get("support") or []) or "无",
                tmode=tm,
                sla_value="" if c["sla"] is None else c["sla"],
                sla_unit=SLA_UNIT.get(tm, ""),
                sla_desc=c["sla_desc"],
                output_count=len(c["outputs"]), checklist_count=len(c["checklist"]),
                escalation=c["escalation"],
                cat="、".join(c["cats"]),
                expected_due=d.strftime("%Y-%m-%dT%H:%M") if d else "—",
                expected_outputs=" / ".join(c["outputs"]))

def on_event(ev):
    """处理 opportunity.created，生成流程实例。

    第一步待办派给「商机负责会员经理」——AC2 的判据点。
    """
    if not isinstance(ev, dict):
        raise ValueError("event_not_dict")
    if ev.get("type") != TRIGGER_EVENT:
        raise ValueError("event_mismatch: 期望 %s，实得 %s"
                         % (TRIGGER_EVENT, ev.get("type")))
    op = ev.get("opportunity") or {}
    if not op.get("id"):
        raise ValueError("opportunity_missing_id")
    owner = (op.get("owner_member_manager") or "").strip()
    if not owner:
        raise ValueError("owner_member_manager_missing")
    steps = []
    for i, s in enumerate(STEPS):
        steps.append(dict(step_id=s["id"], name=s["name"], role=s["role"],
                          status="pending",
                          assignee=owner if i == 0 else "",
                          due=due(BASE, s["sla"], s["tmode"]).strftime("%Y-%m-%dT%H:%M")
                          if s["tmode"] != "none" else "",
                          escalation=s["escalation"]))
    return dict(template=TEMPLATE_ID, version=TEMPLATE_VERSION,
                bind=BIND_OBJECT, bind_id=op["id"],
                owner=owner, owner_role=OWNER_ROLE,
                stage=op.get("stage") or "new", steps=steps)


def step_of(inst, step_id):
    for s in inst["steps"]:
        if s["step_id"] == step_id:
            return s
    return None


def check_settle(p):
    """结项记录的字段校验：结果枚举 / 满意度 1–5 整数 / 成交金额整数分。"""
    r = p.get("result")
    if r not in SETTLE_RESULTS:
        return False, "settle_result_invalid"
    sat = p.get("satisfaction")
    if isinstance(sat, bool) or not isinstance(sat, int) or not (1 <= sat <= 5):
        return False, "satisfaction_invalid"
    amt = p.get("amount_fen")
    if r == "成交":
        if isinstance(amt, bool) or not isinstance(amt, int) or amt < 0:
            return False, "amount_fen_invalid"
    elif amt is not None:
        if isinstance(amt, bool) or not isinstance(amt, int):
            return False, "amount_fen_invalid"
    return True, "ok"


def complete_step(inst, step_id, payload):
    """完成一步。返回 (ok, code, detail)。

    AC3 的判据点：第③步的 COMPLETION_GATES 要求需求方与供给方确认时间
    **两项都填**；只填一方或都不填一律拒绝，且不改变步骤状态。
    """
    st = step_of(inst, step_id)
    if st is None:
        return False, "unknown_step", step_id
    if st["status"] == "done":
        return False, "already_done", step_id
    p = payload or {}
    need = COMPLETION_GATES.get(step_id, [])
    missing = [k for k in need if not str(p.get(k) or "").strip()]
    if missing:
        return False, "missing_required_fields", "缺 " + "、".join(missing)
    if step_id == "S06":
        ok, code = check_settle(p)
        if not ok:
            return False, code, ""
    st["status"] = "done"
    st["completed_at"] = str(p.get("completed_at") or "")
    return True, "ok", ""


# ---------------- 模板导出与 sop-lint ----------------
LINT_REQUIRED_STEP_FIELDS = ("id", "name", "role", "tmode", "sla_desc",
                             "outputs", "checklist", "escalation")
LINT_ALLOWED_TMODE = ("workday", "natural", "none")
LINT_CHECKLIST_RANGE = (2, 4)
LINT_MIN_STEPS = 5
LINT_SCRIPT_REQUIRED_VAR = "企业名称"


def template():
    """导出可发布 / 可 lint 的模板配置（docs/matchmaking.json 的内容）。"""
    steps = []
    for s in STEPS:
        steps.append(dict(id=s["id"], name=s["name"], role=s["role"],
                          support=s.get("support") or [],
                          tmode=s["tmode"], sla_hours=s["sla"],
                          sla_desc=s["sla_desc"],
                          outputs=list(s["outputs"]),
                          checklist=list(s["checklist"]),
                          escalation=s["escalation"],
                          gate=list(COMPLETION_GATES.get(s["id"], []))))
    scripts = [dict(id=x["id"], side=x["side"], scene=x["scene"],
                    channel=x["channel"], version=x["version"],
                    vars=list(x["vars"]), body=x["body"]) for x in SCRIPTS]
    return dict(template_id=TEMPLATE_ID, version=TEMPLATE_VERSION,
                trigger={"event": TRIGGER_EVENT, "bind": BIND_OBJECT},
                owner_role=OWNER_ROLE, steps=steps, scripts=scripts)


def lint_template(tpl):
    """sop-lint：返回 (errors, warnings)，每条形如 (code, message)。

    这里只做**配置层**校验（能导入、能发布、不与商机 SLA 重复升级），
    不评价业务条款是否合理。全空/缺键一律报 E 而非静默跳过。
    """
    E, W = [], []
    trg = tpl.get("trigger") or {}
    if not trg.get("event"):
        E.append(("E01", "缺少 trigger.event"))
    elif trg["event"] not in EVENT_TYPES:
        E.append(("E01", "trigger.event 不在已声明事件表：%s" % trg["event"]))
    if trg.get("bind") != BIND_OBJECT:
        E.append(("E02", "trigger.bind 必须为 %s，实得 %s" % (BIND_OBJECT, trg.get("bind"))))
    if tpl.get("owner_role") not in ROLES:
        E.append(("E03", "owner_role 不在岗位表：%s" % tpl.get("owner_role")))
    steps = tpl.get("steps") or []
    if not steps:
        E.append(("E04", "steps 为空，无法导入"))
    if 0 < len(steps) < LINT_MIN_STEPS:
        W.append(("W01", "步骤数 %d 少于 %d，请确认是否漏配" % (len(steps), LINT_MIN_STEPS)))
    seen = set()
    lo, hi = LINT_CHECKLIST_RANGE
    for s in steps:
        sid = s.get("id") or "?"
        miss = [k for k in LINT_REQUIRED_STEP_FIELDS if k not in s]
        if miss:
            E.append(("E05", "%s 缺字段 %s" % (sid, "、".join(miss))))
        if sid in seen:
            E.append(("E06", "步骤 id 重复：%s" % sid))
        seen.add(sid)
        if s.get("role") not in ROLES:
            E.append(("E07", "%s 的 role 不在岗位表：%s" % (sid, s.get("role"))))
        if s.get("tmode") not in LINT_ALLOWED_TMODE:
            E.append(("E08", "%s 的 tmode 非法：%s" % (sid, s.get("tmode"))))
        n = len(s.get("checklist") or [])
        if not (lo <= n <= hi):
            E.append(("E09", "%s 检查项 %d 条，应在 %d~%d" % (sid, n, lo, hi)))
        if s.get("escalation") not in ALLOWED_ESCALATION:
            E.append(("E10", "%s 的 escalation 为 %s，只允许 %s（升级由商机 SLA 负责，避免重复通知）"
                      % (sid, s.get("escalation"), "、".join(ALLOWED_ESCALATION))))
        if not (s.get("outputs") or []):
            E.append(("E11", "%s 无必填输出" % sid))
    scripts = tpl.get("scripts") or []
    if len(scripts) < 2:
        E.append(("E14", "话术至少需求方/供给方各一版，实得 %d 条" % len(scripts)))
    sides = sorted({x.get("side") for x in scripts})
    if scripts and sides != ["供给方", "需求方"]:
        E.append(("E15", "话术须覆盖需求方与供给方两版，实得 %s" % (sides,)))
    for sc in scripts:
        for p in sop.script_problems(sc, declared_vars=sc.get("vars")):
            E.append(("E12", "%s 话术不合规：%s" % (sc.get("id"), p)))
        if LINT_SCRIPT_REQUIRED_VAR not in (sc.get("vars") or []):
            E.append(("E13", "%s 话术缺 {%s} 变量" % (sc.get("id"), LINT_SCRIPT_REQUIRED_VAR)))
    return E, W


def publish(tpl):
    """发布：先 lint，有 error 一律拒绝；返回 (ok, code, detail)。"""
    E, W = lint_template(tpl)
    if E:
        return False, "lint_failed", "%d error / %d warn" % (len(E), len(W))
    return True, "published", "version=%s errors=0 warnings=%d" % (tpl.get("version"), len(W))


# 流程节点（Mermaid）：6 步一一对应，每边带进入条件
FLOW_NODES = [("N1", "需求受理"), ("N2", "匹配复核"), ("N3", "双方意愿确认"),
              ("N4", "引荐或约见"), ("N5", "对接后回访"), ("N6", "结项记录")]
FLOW_EDGES = [
    ("N1", "N2", "需求卡字段完整且可见范围已设置"),
    ("N2", "N3", "至少采纳 1 家候选方"),
    ("N3", "N4", "需求方与供给方确认时间均已填写"),
    ("N4", "N5", "约见记录已留存"),
    ("N5", "N6", "回访完成并给出下一步判定"),
]
