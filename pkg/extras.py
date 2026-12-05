# -*- coding: utf-8 -*-
"""本单特有产物：模板配置 JSON、话术表 CSV、双方话术 Markdown、步骤定义 JSON。"""
import json
import os

import engine as E
from kitlib import tables as T


TEMPLATE_REL = "sop/templates/matchmaking.json"   # 订单【本单范围】点名的路径（正本）
COPY_REL = "docs/matchmaking.json"                # 包内副本，逐字节复制，保持一致


def _dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return path


def write_extras(docs):
    root = os.path.dirname(docs)
    tmp = E.template()
    # 正本写到订单指定路径；docs/ 下保留一份副本，内容逐字节相同（不重新序列化）
    canon = _dump(os.path.join(root, *TEMPLATE_REL.split("/")), tmp)
    p1 = os.path.join(docs, "matchmaking.json")
    with open(canon, "rb") as src, open(p1, "wb") as dst:
        dst.write(src.read())

    rows = [dict(script_id=x["id"], side=x["side"], scene=x["scene"],
                 channel=x["channel"], version=x["version"],
                 vars="、".join(x["vars"]), body=x["body"]) for x in E.SCRIPTS]
    p2 = T.write_csv(os.path.join(docs, "scripts.csv"),
                     ["script_id", "side", "scene", "channel", "version", "vars", "body"], rows)

    L = ["# 双方话术（需求方版 / 供给方版各一版，全部虚构）", "",
         "> 变量用 {变量名} 记号；渲染时替换，残留未替换变量视为不合规（sop-lint E12）。",
         "> 变量 {企业名称} 为每版必含项；不含即报 sop-lint E13。", ""]
    for x in E.SCRIPTS:
        L += ["## %s %s · %s（%s）" % (x["id"], x["side"], x["scene"], x["channel"]), "",
              "- 版本：%s" % x["version"],
              "- 变量：%s" % "、".join("{%s}" % v for v in x["vars"]), "",
              "> %s" % x["body"], ""]
    p3 = T.write_text(os.path.join(docs, "scripts.md"), L)

    steps = []
    for s in E.STEPS:
        steps.append(dict(id=s["id"], name=s["name"], role=s["role"],
                          support=s.get("support") or [], tmode=s["tmode"],
                          sla=s["sla"], sla_desc=s["sla_desc"],
                          outputs=list(s["outputs"]), checklist=list(s["checklist"]),
                          escalation=s["escalation"],
                          gate=list(E.COMPLETION_GATES.get(s["id"], []))))
    p4 = os.path.join(docs, "steps.json")
    with open(p4, "w", encoding="utf-8", newline="\n") as f:
        json.dump({"roles": E.ROLES, "base": E.BASE.strftime("%Y-%m-%dT%H:%M"),
                   "sla_unit": E.SLA_UNIT,
                   "owner_role": E.OWNER_ROLE, "trigger": E.TRIGGER_EVENT,
                   "bind": E.BIND_OBJECT, "steps": steps}, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return [canon, p1, p2, p3, p4]
