# -*- coding: utf-8 -*-
"""集成测试：事件生成实例（AC2）、第③步双确认门禁（AC3）、escalation 配置（AC4）。

全部使用虚构事件与虚构企业标识，不含任何真实个人信息或企业信息。
"""
import copy
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "pkg"))
import engine as E  # noqa: E402

SHIPPED = os.path.join(ROOT, "docs", "matchmaking.json")
OWNER = "虚拟会员经理甲"
EV = {"type": "opportunity.created",
      "opportunity": {"id": "OPP-2026-0001", "stage": "new",
                      "owner_member_manager": OWNER}}


def inst():
    return E.on_event(copy.deepcopy(EV))


# ---------------- AC2 ----------------
def test_ac2_event_creates_instance():
    i = inst()
    assert i["bind"] == "opportunity" and i["bind_id"] == "OPP-2026-0001"
    assert [s["step_id"] for s in i["steps"]] == [s["id"] for s in E.STEPS]
    assert all(s["status"] == "pending" for s in i["steps"])


def test_ac2_first_step_assigned_to_owner():
    i = inst()
    assert i["owner"] == OWNER and i["owner_role"] == "会员经理"
    assert i["steps"][0]["assignee"] == OWNER, i["steps"][0]
    assert i["steps"][0]["step_id"] == "S01"
    assert [s["assignee"] for s in i["steps"][1:]] == [""] * 5


def test_ac2_missing_owner_raises():
    ev = copy.deepcopy(EV)
    ev["opportunity"]["owner_member_manager"] = ""
    with pytest.raises(ValueError, match="owner_member_manager_missing"):
        E.on_event(ev)


def test_ac2_wrong_event_type_raises():
    ev = copy.deepcopy(EV)
    ev["type"] = "membership.activated"
    with pytest.raises(ValueError, match="event_mismatch"):
        E.on_event(ev)


# ---------------- AC3 ----------------
def test_ac3_only_demand_confirmed_rejected():
    i = inst()
    ok, code, _ = E.complete_step(i, "S03", {"demand_confirm_at": "2026-05-07T10:00"})
    assert not ok and code == "missing_required_fields"
    assert E.step_of(i, "S03")["status"] == "pending"


def test_ac3_only_supply_confirmed_rejected():
    i = inst()
    ok, code, _ = E.complete_step(i, "S03", {"supply_confirm_at": "2026-05-07T11:00"})
    assert not ok and code == "missing_required_fields"
    assert E.step_of(i, "S03")["status"] == "pending"


def test_ac3_both_missing_rejected():
    i = inst()
    ok, code, _ = E.complete_step(i, "S03", {})
    assert not ok and code == "missing_required_fields"
    assert E.step_of(i, "S03")["status"] == "pending"


def test_ac3_both_confirmed_passes():
    i = inst()
    ok, code, _ = E.complete_step(i, "S03", {"demand_confirm_at": "2026-05-07T10:00",
                                             "supply_confirm_at": "2026-05-07T11:00"})
    assert ok and code == "ok"
    assert E.step_of(i, "S03")["status"] == "done"


def test_ac3_gate_fields_are_exactly_the_two_confirm_times():
    assert E.COMPLETION_GATES["S03"] == ["demand_confirm_at", "supply_confirm_at"]


# ---------------- AC4 ----------------
def test_ac4_all_steps_remind_only():
    bad = [s["id"] for s in E.STEPS if s["escalation"] != "remind_only"]
    assert bad == [], bad


def test_ac4_shipped_json_steps_all_remind_only():
    tpl = json.load(open(SHIPPED, encoding="utf-8"))
    bad = [s["id"] for s in tpl["steps"] if s.get("escalation") != "remind_only"]
    assert bad == [] and len(tpl["steps"]) == 6, (bad, len(tpl["steps"]))


def test_ac4_allowed_set_is_exactly_remind_only():
    assert E.ALLOWED_ESCALATION == ["remind_only"]
    assert E.ESCALATION_REMIND_ONLY == "remind_only"


def test_ac4_lint_detects_escalate():
    tpl = copy.deepcopy(E.template())
    tpl["steps"][0]["escalation"] = "escalate"
    errs, _ = E.lint_template(tpl)
    assert [c for c, _ in errs] == ["E10"], errs
