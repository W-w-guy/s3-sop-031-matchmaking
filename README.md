# 商机撮合 SOP 模板配置（6 步，全部虚构）

本包为「商机撮合 SOP 模板配置」交付物：可导入发布的模板配置正本位于订单【本单范围】点名的 `sop/templates/matchmaking.json`（触发 opportunity.created、绑定 opportunity、主责岗位会员经理、6 个步骤，每步含时限口径与推算截止、必填输出、2~4 条检查项、escalation=remind_only），包内 `docs/matchmaking.json` 为逐字节相同的副本（sha256 一致，由 V35 断言）。另含步骤说明文档 `docs/sop_matchmaking.md` + 双方话术 `docs/scripts.md` 与 `docs/scripts.csv` + 步骤定义 `docs/steps.json` + 集成测试。全部内容为**虚构**，不含任何真实企业或个人信息。

## 一条命令复跑

```
python tools/gen.py             # 重新生成 sop/templates/ 与 docs/ 下的交付物
python tools/verify.py          # 逐条断言 AC（37 条），任何一条失败即非零退出
python -m pytest tests -q       # 用例逐条比对 CSV 期望值
python tools/mutate.py          # 变异测试：改坏引擎 10 处，每处都必须让 verify 变红
python tools/build_docs.py      # 由实跑结果重生成 README / DATA_PROVENANCE / ACCEPTANCE
python tools/make_zip.py        # 打包 + SHA256SUMS
```

## 环境依赖

- Python 3.11+（标准库即可，无第三方依赖）
- 可选：pytest 7+ 用于跑 tests/（不装也能用 tools/verify.py 复核 AC）

## 目录

| 路径 | 内容 |
| --- | --- |
| `pkg/engine.py` | 业务规则引擎 + 示例定义 + 情形编号 |
| `pkg/render.py` | 逐例 Markdown 渲染 |
| `sop/templates/matchmaking.json` | ★订单【本单范围】指定路径：可导入发布的模板配置正本（触发 opportunity.created、6 步、escalation 全 remind_only） |
| `docs/matchmaking.json` | 上述配置的逐字节相同副本（sha256 一致；供测试与文档引用，不替换正本路径） |
| `docs/sop_matchmaking.md` | 步骤说明文档（每步岗位/时限口径/推算截止/必填输出/检查项） |
| `docs/scripts.md` | 双方话术文本（需求方版 2 条 + 供给方版 2 条，含 {企业名称} 变量） |
| `docs/scripts.csv` | 话术表（machine-readable） |
| `docs/steps.json` | 步骤定义（machine-readable，含完成门禁字段） |
| `docs/sop_expected.csv` | 步骤与时限期望表（6 行 14 列） |
| `docs/coverage.csv` | 6 类情形覆盖对照表 |
| `tools/sop_lint.py` | 配置检查器（sop-lint，0 error / 0 warn 才允许发布） |
| `tests/test_lint.py` | AC1 反向用例：8 类非法配置逐类断言必须报出对应 error code |
| `tests/test_integration.py` | AC2/AC3/AC4 集成测试（事件生成实例、双确认门禁、escalation 配置） |
| `tools/verify.py` | AC 断言器（37 条，非零退出可接 CI） |
| `tools/mutate.py` | 变异测试（10 处） |
| `tools/pii_scan.py` | PII 扫描（手机 / 邮箱 / 身份证 / 银行卡） |
| `report/` | 本次双平台实跑日志（打包时快照，不参与校验和） |

## 口径说明

- 触发 event=opportunity.created；绑定对象 opportunity；主责岗位会员经理
- 6 个步骤：需求受理 / 匹配复核 / 双方意愿确认 / 引荐或约见 / 对接后回访 / 结项记录
- 时限口径三类不混用：work（工作日 8 小时/日）/ natural（自然日 24 小时）/ none（无固定时限）
- 第③步完成门禁：需求方确认时间与供给方确认时间两项都填才能完成
- 升级方式全部 remind_only：升级由商机阶段 SLA 负责，本模板只提醒不升级，避免重复通知
- 结项结果枚举：成交 / 未成交（含原因）/ 搁置；满意度 1–5 整数；成交金额以分为单位整数
- 话术需求方版与供给方版各一版，均含 {企业名称} 变量；双方同意前不交换联系方式
