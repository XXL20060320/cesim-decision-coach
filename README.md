# Cesim 决策陪练（cesim-decision-coach）

面向 Cesim GlobalChallenge 商业模拟参赛队的决策陪练 Skill。把唯一获胜标准
「累计股东回报率（CTSR）」拆成每回合可执行的动作，并在结果公布后完成
「指标 → 归因 → 下回合动作 → 下回合验证」的闭环。

## 它能做什么

- **赛前 / 回合决策前**：按 CTSR 语言设定本回合目标，给出研发、产能、定价、财务、ESG／CSR 五个决策域的动作表。
- **单回合诊断**：读取报表数值，输出红旗清单、根因假设与待验证字段。
- **多轮复盘**：维护台账 CSV，对比趋势与拐点，判断剩余回合翻盘在数学上是否可行。
- **公式答疑**：CTSR、ROCE、EPS、转让价格等口径解释。

脚本只做确定性数值判定与数学分解，不登录 Cesim 平台、不代提交决策、
不预测平台运算结果，也不承诺获胜。

## 安装

作为一个 WorkBuddy Skill 使用。把整个 `cesim-decision-coach/` 目录放到：
- 用户级：`~/.workbuddy/skills/cesim-decision-coach/`，或
- 项目级：`<项目>/.workbuddy/skills/cesim-decision-coach/`

目录结构必须保持 `SKILL.md` 在根目录，脚本用相对路径引用 `references/` 与
`assets/`。

脚本仅依赖 Python 标准库（Python 3.10+），无需安装第三方包。

## 快速开始

```bash
# 计算单回合 CTSR 及构成拆解
python scripts/cesim_metrics.py ctsr --initial 10 --price 11.6 --dividends 0.3 --period 2

# 反推下一回合维持 / 达成目标所需股价
python scripts/cesim_metrics.py target --initial 10 --price 11.6 --dividends 0.3 \
    --period 2 --planned-dividend 0.3 --target-ctsr 15

# 台账诊断（复制 assets/round_log_template.csv 后填写）
python scripts/cesim_metrics.py diagnose --input round_log.csv
python scripts/cesim_metrics.py diagnose --input round_log.csv --team LZU-A --json
```

常用触发语：「我们第 3 回合 CTSR 从 18% 掉到 12%，股价还涨了，为什么」
「下一回合要不要建亚洲工厂」「帮我把 6 个回合的报表做成复盘」。

## 文件结构

```
cesim-decision-coach/
├── SKILL.md                             技能入口：路由、工作流、边界
├── references/
│   ├── platform-mechanics.md            平台机制、指标公式、报告构成
│   ├── ctsr-playbook.md                 CTSR 拆解树、年化摊薄、五域决策
│   ├── diagnostic-rules.md              红旗规则、字段释义、误判清单
│   └── lzu-2026-event.md                特定赛事情境（可按届次替换）
├── assets/
│   ├── round_log_template.csv           多回合台账表头
│   └── review_template.md               复盘报告模板
└── scripts/
    └── cesim_metrics.py                 CTSR 计算 / 目标反推 / 台账诊断
```

## 隐私与合规

- 公开版本已移除赛事报名问卷链接与联系人姓名／电话／邮箱。需要联系主办方时，
  请以赛事通知原文为准。
- `references/platform-mechanics.md` 的规则与指标口径整理自 Cesim Oy 官方
  《国际化综合管理模拟·入门手册》中文版及 Cesim 官方关于 cumulative total
  shareholder return 的说明；其中标注「原案例参考值」的数字可能被本届
  指导教师改写，使用前须以平台内资料核对。
- `references/lzu-2026-event.md` 整理自赛事通知，规则的最终解释权归主办方。
- 本仓库为个人学习与决策辅助工具，与 Cesim Oy、兰州大学及赛事主办方
  无隶属或授权关系。

## 许可

MIT，详见 [LICENSE](LICENSE)。该许可证覆盖本仓库的原创代码与文档；
第三方材料（官方手册内容、赛事通知规则要点）的版权归原权利人所有。
