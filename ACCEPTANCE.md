# ACCEPTANCE — 逐条 AC 判定（原文 / 判定方式 / 复核命令 / 实际输出原文）

以下输出为 `python tools/verify.py` 在交付包内的真实 stdout，未经修改。

## AC1

**原文**：sop-lint 检查通过，导入后可以成功发布

**判定方式**：对订单指定路径 sop/templates/matchmaking.json 跑 sop-lint，断言 errors=0 且 warnings=0；并断言该文件与 docs/matchmaking.json 逐字节一致（V34~V36）；再把该 JSON 读回传入 publish，断言 ok=True、code=published 且 version 与文件内一致。反向：8 类非法配置（事件类型错/绑定错/缺字段/检查项 1 条/escalation 非 remind_only/话术缺 {企业名称}/话术残留变量/步骤 id 重复）逐类断言必须报出对应 error code，证明 lint 不是恒为 0 命中

**复核命令**：`python tools/sop_lint.py --spec sop/templates/matchmaking.json && python tools/verify.py   # 看 V01~V06、V34~V36`

**实际输出原文**：

```
[PASS] [AC1] V01 sop-lint 对订单指定路径 sop/templates/matchmaking.json 报 0 error / 0 warn 实测 0 error / 0 warn，rc=0
[PASS] [AC1] V02 导入后发布成功，publish 返回 published 实测 published / version=1.0.0 errors=0 warnings=0
[PASS] [AC1] V03 落盘 JSON 与引擎导出一致（round-trip 无漂移） 版本 1.0.0 / 6 步 / 4 条话术
[PASS] [AC1] V04 反向：escalation 改成 escalate 后 lint 报 E10（证明 lint 非恒 0） 实测 ['E10']
[PASS] [AC1] V05 反向：检查项删到 1 条后 lint 报 E09 实测 ['E09']
[PASS] [AC1] V06 定向 pytest（8 类非法配置逐类断言 + 正向 3 条）全过：11 passed 输出：11 passed / 0 failed（tests/test_lint.py）
```

## AC2

**原文**：集成测试：虚构的 opportunity.created 事件生成实例，第一步派给商机负责会员经理

**判定方式**：pytest -k ac2 的四个用例真实通过；断言 on_event 返回实例的 steps[0].assignee 等于事件里的 owner_member_manager、steps[0].status=pending、其余步 assignee 为空。反向：owner 缺失抛 owner_member_manager_missing、事件类型不符抛 event_mismatch

**复核命令**：`python -m pytest tests -k ac2 -v   # 期望 4 passed`

**实际输出原文**：

```
[PASS] [AC2] V07 虚构 opportunity.created 事件生成实例，6 个步骤全部 pending 实例 OPP-2026-0001 / 步骤 6 个 / 状态 ['pending'] / 抛错 无
[PASS] [AC2] V08 第一步派给商机负责会员经理（steps[0].assignee=虚拟会员经理甲） 实测 steps[0].assignee='虚拟会员经理甲' / owner_role='会员经理'
[PASS] [AC2] V09 其余 5 步不预先派单（assignee 全为空） 实测 ['', '', '', '', '']
[PASS] [AC2] V10 反向：owner 缺失时拒绝建实例（owner_member_manager_missing） 实测 'owner_member_manager_missing'
[PASS] [AC2] V11 定向 pytest：4 passed 输出：4 passed / 0 failed（tests/test_integration.py）
```

## AC3

**原文**：第③步缺少任一方确认时间时无法完成（测试）

**判定方式**：pytest -k ac3 的四个情形逐个断言：只填需求方（拒绝）/ 只填供给方（拒绝）/ 都不填（拒绝）/ 都填（通过）；拒绝时 code=missing_required_fields 且步骤状态仍为 pending；并断言门禁字段恰好等于 COMPLETION_GATES['S03'] 的两项

**复核命令**：`python -m pytest tests -k ac3 -v   # 期望 5 passed`

**实际输出原文**：

```
[PASS] [AC3] V12 只填需求方确认时间 → 拒绝，步骤仍 pending 实测 (False, 'missing_required_fields', 'pending')
[PASS] [AC3] V13 只填供给方确认时间 → 拒绝，步骤仍 pending 实测 (False, 'missing_required_fields', 'pending')
[PASS] [AC3] V14 两项都不填 → 拒绝，步骤仍 pending 实测 (False, 'missing_required_fields', 'pending')
[PASS] [AC3] V15 两项都填 → 通过，步骤置 done 实测 (True, 'ok', 'done')
[PASS] [AC3] V16 门禁字段恰为需求方与供给方两项确认时间 实测 ['demand_confirm_at', 'supply_confirm_at']
[PASS] [AC3] V17 定向 pytest：5 passed 输出：5 passed / 0 failed（四种情形逐条断言）
```

## AC4

**原文**：所有步骤的 escalation 均为 remind_only（配置断言测试）

**判定方式**：遍历 STEPS 与 docs/matchmaking.json 的 steps，断言每步 escalation 均为 remind_only；断言允许集合恰为 ['remind_only']（放宽即报错）；反向：在副本里把任一步改成 escalate 后 lint 必须报 E10

**复核命令**：`python -m pytest tests -k ac4 -v   # 期望 4 passed`

**实际输出原文**：

```
[PASS] [AC4] V18 引擎 STEPS 全部 6 步 escalation 均为 remind_only 实测 6 步 / 非 remind_only 的步骤 无 / 取值集合 ['remind_only']
[PASS] [AC4] V19 落盘 sop/templates/matchmaking.json 的 6 个步骤同样全部 remind_only 实测 JSON 步骤 6 个 / 非 remind_only 无 / 取值集合 ['remind_only']
[PASS] [AC4] V20 允许的 escalation 集合恰为 ['remind_only']（放宽即判失败） 实测 ALLOWED_ESCALATION=['remind_only']
[PASS] [AC4] V21 反向：任一步改成 escalate 后 lint 报 E10 实测 ['E10']
[PASS] [AC4] V22 定向 pytest：4 passed 输出：4 passed / 0 failed（配置断言测试）
```

## 汇总

```
SUMMARY 37/37 PASS
```
