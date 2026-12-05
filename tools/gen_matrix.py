# -*- coding: utf-8 -*-
"""生成 docs/VERIFICATION_MATRIX.md：买家可自己重放的判据表 + 反向注入清单。"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = json.load(open(os.path.join(ROOT, "spec.json"), encoding="utf-8"))
OUT = os.path.join(ROOT, "docs", "VERIFICATION_MATRIX.md")

GROUP = {"M1": "AC3", "M2": "AC4", "M3": "AC4", "M4": "范围", "M5": "范围",
         "M6": "AC2", "M7": "AC2", "M8": "范围", "M9": "AC1", "M10": "AC1"}

L = ["# 验收判据表（VERIFICATION MATRIX）", "",
     "> 买家可据此独立重放，不必读实现代码。每条 AC 给出：对应断言编号 / 硬阈值 / 复核命令；",
     "> 随后是**刻意构造的缺陷注入清单**——每一处都必须让 verify 变红，任一未被抓到即判该条判据失效。", "",
     "## 一、逐条 AC 的判据与硬阈值", "",
     "| AC | 原文 | 判据（断言编号） | 硬阈值 | 复核命令 |",
     "| --- | --- | --- | --- | --- |"]
THRESH = {
 "AC1": "sop-lint errors=0 且 warnings=0；publish 返回 published；8 类非法配置每类都必须被判出且只报 1 条 error",
 "AC2": "steps[0].assignee 恰为事件里的 owner_member_manager；其余 5 步 assignee 全为空；owner 缺失必须拒绝",
 "AC3": "只填需求方 / 只填供给方 / 两项都不填 → 三种情形均拒绝且状态保持 pending；两项都填 → 通过",
 "AC4": "6 个步骤 escalation 全为 remind_only；允许集合恰为 ['remind_only']；任一步改 escalate 必须报 E10",
}
ASSERTS = {"AC1": "V01~V06", "AC2": "V07~V11", "AC3": "V12~V17", "AC4": "V18~V22"}
for cid, src, how, cmd, _ in SPEC["acs"]:
    L.append("| %s | %s | %s | %s | `%s` |" % (cid, src, ASSERTS.get(cid, "-"),
                                              THRESH.get(cid, "-"), cmd.replace("|", "\\|")))
L += ["", "### 范围类判据（工单【本单范围】要求，非 AC 但同属交付完整度）", "",
      "| 项 | 判据（断言编号） | 硬阈值 |", "| --- | --- | --- |",
      "| 文本行尾 | V37 | 被 SHA256SUMS 覆盖的全部文件为纯 LF（无 CR），使 zip 内容与 git 树逐字节相同 |",
      "| 模板配置路径 | V34 / V35 / V36 | 正本位于订单指定路径 `sop/templates/matchmaking.json`；`docs/matchmaking.json` 副本与之逐字节一致；对正本跑 sop-lint 报 0 error / 0 warn |",
      "| 步骤表 | V23 / V24 | CSV 6 行 14 列，引擎重算与 CSV 全列逐格一致 |",
      "| 检查项 | V25 | 每步 2~4 条且非空 |",
      "| 步骤说明文档 | V26 | 6 个步骤小节，每节含负责岗位/时限口径/必填输出/检查项 |",
      "| 双方话术 | V27 / V28 | 需求方与供给方各一版（共 4 条），均含 {企业名称} 且无残留未声明变量 |",
      "| 时限推算 | V32 / V33 | 6 个截止时刻与 6 个口径均与硬编码期望逐条相同 |",
      "| 数据合规 | V29 / V30 / V31 | PII hits=0；不出现客户名称；全部虚构 |",
      "", "## 二、缺陷注入清单（%d 处，按 AC 分组）" % len(SPEC["mutations"]), "",
      "运行：`python tools/mutate.py`。判据：**每一处都必须被抓到（rc≠0）**，",
      "且 `[OK] 原件必须全绿` 这一步必须先通过——否则说明原件本身已是坏的。", "",
      "| 编号 | 注入的缺陷 | 归属 |", "| --- | --- | --- |"]
for name, old, new in SPEC["mutations"]:
    tag = GROUP.get(name.split()[0], "范围")
    L.append("| %s | %s | %s |" % (name.split()[0], name.split(" ", 1)[1], tag))
L += ["", "### 注入口径（为什么这样设计）", "",
      "1. **每处只坏一个行为**，因此每条注入只允许让对应判据变红；若一条注入同时打红多条，说明判据之间存在掩护，归因不可靠。",
      "2. **注入前先重跑 `tools/gen.py`**。docs/ 下的 Markdown / CSV / JSON 都是引擎生成的产物，只改引擎不重新生成，断言读到的是旧产物，注入会安静通过——那是注入机制失效，不是断言太弱。",
      "3. **注入只在临时副本里做**，跑完比对交付树源文件 sha256 前后一致，确保交付包内不含任何注入残留。",
      "4. **M9 / M10 是「让检查器本身失明」型注入**（lint 恒返回无错误、publish 恒成功）。这类最难被正向断言抓到：合规配置照样通过。它们靠 V04 / V05 / V21 的反向断言与 `test_ac1_publish_blocks_when_error` 抓出来。",
      "", "## 三、可独立验收 vs 须集成后验收", "",
      "| 范围 | 可独立验收的内容 |",
      "| --- | --- |",
      "| 可独立验收 | 模板 JSON 的字段完整性与枚举合法性、6 步 escalation 全 remind_only、第③步双确认门禁行为、话术变量可渲染、时限推算口径与截止时刻、PII 与虚构性 |",
      "| 须集成后验收 | 与 S3-MATCH 的 `opportunity.created` 真实事件联通（本包用虚构事件与接口桩验证）、与商机阶段 SLA 的实际提醒去重效果、SOP 工作台的实例渲染 |",
      "", "对接点已在 `README.md` 与 `docs/steps.json` 标明；工单【统一技术约定】允许依赖其他工单时先用接口桩或 mock。", "",
      "## 四、不通过时怎么处置", "",
      "| 情形 | 处置 |", "| --- | --- |",
      "| 断言失败（V01~V33 任一条 FAIL） | 判交付缺陷，须修正后重跑 `tools/verify.py` 至 31/33 以上全绿 |",
      "| 注入未被抓到（`MUTATION FAIL`） | 判该条判据失效，与交付缺陷同等严重——说明对应的护栏是空的 |",
      "| 与工单【本单范围】不一致（步骤数 / 时限 / escalation 口径） | 判交付缺陷，按工单原文修正 |",
      "| 要求新增工单未列出的步骤或字段 | 判范围变更，另开工单，不在本轮返工范围内 |",
      "| 复验仍不通过 | 按平台返工轮次处理，每轮只针对复验列出的缺陷，不扩大改动范围 |", ""]
open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("WROTE docs/VERIFICATION_MATRIX.md %d bytes" % os.path.getsize(OUT))
