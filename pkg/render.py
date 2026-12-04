# -*- coding: utf-8 -*-
"""商机撮合 SOP 渲染：每步一个小节（岗位 / 时限 / 必填输出 / 检查项 / 升级方式）。"""
import engine as E
from kitlib import sop
from kitlib import tables as T

TMODE_CN = {"workday": "工作日", "natural": "自然日", "none": "无固定时限"}
UNIT = {"workday": "个工作日", "natural": "个自然日"}


def md_head():
    L = ["# 商机撮合 SOP 模板（6 步，全部虚构）", "",
         "> 全部岗位、企业、金额与时间均为**虚构**，仅用于模板说明与开发对照。",
         "> 机器可读的模板配置见 `matchmaking.json`；话术见 `scripts.csv` 与 `scripts.md`。", "",
         "## 模板口径", "",
         "- 触发事件：`opportunity.created`（撮合服务在采纳匹配或受理对接请求后生成商机）",
         "- 绑定对象：`opportunity`；主责岗位：**会员经理**",
         "- 时限口径三类，**不混用**：",
         "  - `workday`：第 N 个工作日（含起点当日为第 1 个工作日），周末不计；",
         "  - `natural`：第 N 个自然日（按 24 小时/日连续累加）；",
         "  - `none`：无固定时限，由动作触发（如结项）—— 表里写「—」，不假装有截止时刻。",
         "- 升级方式：**全部 remind_only**。升级由商机阶段 SLA 负责，本模板只提醒不升级，避免重复通知。",
         "- 时间基准为 naive datetime（不含时区），不依赖系统 tzdata。", "",
         "## 流程示意（6 步，每边带进入条件）", ""]
    L += sop.mermaid_flow(E.FLOW_NODES, E.FLOW_EDGES)
    L += ["", "## 责任矩阵", ""]
    L += sop.matrix(E.STEPS, E.ROLES)
    L += ["", "R = 负责（该步的执行岗位）；C = 协作（参与但不主责）。", ""]
    L += ["## 步骤时限一览", ""]
    L += T.grid(["步骤", "名称", "负责岗位", "口径", "时限", "推算截止时刻", "升级方式"],
                [[s["id"], s["name"], s["role"], TMODE_CN[s["tmode"]],
                  "—" if s["sla"] is None else "%d%s" % (s["sla"], UNIT[s["tmode"]]),
                  (E.due(E.BASE, s["sla"], s["tmode"]).strftime("%Y-%m-%d %H:%M")
                   if s["tmode"] != "none" else "—"),
                  s["escalation"]] for s in E.STEPS])
    L += ["", "> 上表以「%s（周三）10:00 收到 opportunity.created」为统一起算点，便于逐步核对。"
          % E.BASE.strftime("%Y-%m-%d"), ""]
    return L


def md_section(c):
    d = E.due(c["start"], c["sla"], c["tmode"])
    L = ["## %s %s" % (c["id"], c["name"]), "",
         "- 负责岗位：**%s**" % c["role"],
         "- 协作岗位：**%s**" % ("、".join(c.get("support") or []) or "无"),
         "- 时限口径：**%s** / 时限 **%s** / 推算截止 **%s**" % (
             TMODE_CN[c["tmode"]],
             "—" if c["sla"] is None else "%d%s" % (c["sla"], UNIT[c["tmode"]]),
             d.strftime("%Y-%m-%dT%H:%M") if d else "—"),
         "- 升级方式：**%s**（只提醒，升级由商机阶段 SLA 负责）" % c["escalation"], "",
         "**必填输出**", ""]
    L += ["- %s" % o for o in c["outputs"]]
    L += ["", "**完成检查项**", ""]
    L += ["- [ ] %s" % x for x in c["checklist"]]
    gate = E.COMPLETION_GATES.get(c["id"])
    if gate:
        L += ["", "> 完成门禁：%s 两项**都填**才能完成；只填一项或都不填一律拒绝，"
                  "且步骤状态保持 pending。" % " 与 ".join(gate)]
    L += [""]
    return L
