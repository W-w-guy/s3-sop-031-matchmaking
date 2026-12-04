# -*- coding: utf-8 -*-
"""AC1 反向用例：8 类非法配置必须各自被 sop-lint 判出对应 error code。

只断言「合规配置能通过」是不够的——lint 退化成恒返回 [] 时，那种断言照样过。
每类错误只坏一处，因此每个用例只允许命中自己那一类码。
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


def base():
    return copy.deepcopy(E.template())


def _e01(t):
    t["trigger"]["event"] = "opportunity.updated"


def _e02(t):
    t["trigger"]["bind"] = "company"


def _e05(t):
    del t["steps"][0]["sla_desc"]


def _e06(t):
    t["steps"][1]["id"] = t["steps"][0]["id"]


def _e09(t):
    t["steps"][0]["checklist"] = t["steps"][0]["checklist"][:1]


def _e10(t):
    t["steps"][2]["escalation"] = "escalate"


def _e12(t):
    t["scripts"][0]["body"] = t["scripts"][0]["body"] + " 联系人：{未声明变量}"


def _e13(t):
    t["scripts"][1]["vars"] = [v for v in t["scripts"][1]["vars"] if v != "企业名称"]
    t["scripts"][1]["body"] = t["scripts"][1]["body"].replace("{企业名称}", "本空间")


BAD = [("E01", _e01), ("E02", _e02), ("E05", _e05), ("E06", _e06),
       ("E09", _e09), ("E10", _e10), ("E12", _e12), ("E13", _e13)]


def test_ac1_shipped_config_lints_clean():
    tpl = json.load(open(SHIPPED, encoding="utf-8"))
    errs, warns = E.lint_template(tpl)
    assert errs == [] and warns == [], (errs, warns)


def test_ac1_shipped_config_publishes():
    tpl = json.load(open(SHIPPED, encoding="utf-8"))
    ok, code, detail = E.publish(tpl)
    assert ok and code == "published", (ok, code, detail)
    assert tpl["version"] == E.TEMPLATE_VERSION


@pytest.mark.parametrize("code,mut", BAD, ids=[c for c, _ in BAD])
def test_ac1_lint_rejects_each_error_class(code, mut):
    t = base()
    mut(t)
    errs, _ = E.lint_template(t)
    codes = [c for c, _ in errs]
    assert code in codes, "%s 未被判出，实得 %s" % (code, codes)
    assert len(errs) == 1, "只坏一处却报出 %d 条：%s" % (len(errs), errs)


def test_ac1_publish_blocks_when_error():
    t = base()
    _e10(t)
    ok, code, detail = E.publish(t)
    assert not ok and code == "lint_failed", (ok, code, detail)
