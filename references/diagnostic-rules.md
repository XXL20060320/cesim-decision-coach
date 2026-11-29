# 指标诊断规则库

> 数值阈值是**经验起点**，不是平台规则。本届参数（回合数、模块开关、市场分布）不同时，先按前 2–3 回合的自身与对手分布校准阈值，再用于判断。脚本只做确定性数值判定；归因与动作由本文件指导。

## 1. 数据字段与单位

台账模板：`assets/round_log_template.csv`。金额单位与平台显示保持一致（原案例为百万美元）；比率均为百分数。空白表示该回合未取得该字段，脚本会自动跳过相关规则。

| 字段 | 含义 | 来源报表 |
| --- | --- | --- |
| `team`, `round` | 队伍名、回合序号 | 自填 |
| `initial_share_price` | 初始回合股价 `P0`（全程不变） | 财务指标 |
| `share_price` | 本回合股价 `Pt` | 财务指标 |
| `dividend_per_share` | 本回合每股股息 | 财务指标 |
| `cumulative_dps` | 截至本回合累计每股股息 | 财务指标／自行累计 |
| `ctsr_pct` | 平台显示的累计股东回报率 | 结果页 |
| `market_share_pct` | 主要市场份额（可分市场另建列） | 市场报告 |
| `avg_price` | 加权平均单价 | 市场报告 |
| `revenue_musd`, `net_profit_musd` | 销售额、净利润 | 损益表 |
| `eps`, `shares_outstanding_m` | 每股盈利、在外流通股数 | 财务指标／资产负债表 |
| `roe_pct`, `roce_pct` | 权益回报率、已动用资本回报率 | 财务指标 |
| `capacity_util_pct` | 产能利用率 | 生产报告 |
| `defect_rate_pct` | 生产不良率／废品率 | 成本报告 |
| `inventory_musd` | 期末库存 | 资产负债表／生产报告 |
| `short_term_loan_musd`, `long_term_loan_musd` | 短期／长期贷款 | 资产负债表 |
| `equity_ratio_pct`, `gearing_pct` | 权益比率、杠杆比率 | 财务指标／资产负债表 |
| `rd_spend_musd`, `ad_spend_musd` | 研发投入、广告投入 | 损益表 |
| `esg_supplier_score` | CSR 供应商评分（模块启用时） | CSR 报告 |
| `opponent_best_ctsr_pct` | 同市场对手最高 CTSR | 结果页／小组页 |
| `notes` | 本回合关键决策与假设 | 自填 |

两行示例（数值仅为格式演示，非真实比赛数据）：

```csv
team,round,initial_share_price,share_price,dividend_per_share,cumulative_dps,ctsr_pct,market_share_pct,avg_price,revenue_musd,net_profit_musd,eps,shares_outstanding_m,roe_pct,roce_pct,capacity_util_pct,defect_rate_pct,inventory_musd,short_term_loan_musd,long_term_loan_musd,equity_ratio_pct,gearing_pct,rd_spend_musd,ad_spend_musd,esg_supplier_score,opponent_best_ctsr_pct,notes
LZU-A,1,10.00,11.20,0.00,0.00,12.00,25.0,320,120.0,8.5,0.85,10.0,9.0,11.0,78.0,3.0,0.0,0.0,20.0,52.0,38.0,12.0,6.0,,13.0,技术1聚焦 未建厂
LZU-A,2,10.00,11.60,0.30,0.30,9.09,27.0,305,132.0,7.2,0.72,10.0,7.5,9.5,69.0,5.5,4.2,3.1,24.0,47.0,45.0,14.0,7.5,,14.2,降价换份额 扩产提前
```

## 2. 诊断三段式

对每条红旗，固定输出四段：

1. **症状**：指标名 + 数值 + 环比方向。
2. **传导链**：该指标沿 `ctsr-playbook.md` 的树影响到 `P_t`／`ΣDPS`／`1/t` 的哪一段。
3. **候选原因**：按「自身经营／相对竞争／年化与会计口径」三类分组，最多各 2 条，标注证据强度（强／中／弱）。
4. **待验字段与动作**：下一份报表中用于证伪的字段，以及 1–2 个可执行的下回合动作。

## 3. 规则表

### 3.1 胜负口径类

| 红旗 | 触发 | 优先解释 | 待验字段 |
| --- | --- | --- | --- |
| `CTSR_DROP` | CTSR 环比下降 | **先算年化摊薄**：`V_t` 增速是否低于当前 CTSR；再查股价与新增股息 | `share_price`、`cumulative_dps`、`round` |
| `CTSR_DROP_PRICE_UP` | CTSR 降但股价升 | 几乎必然含年化摊薄或股数变化；不等于经营恶化 | `shares_outstanding_m`、`dividend_per_share` |
| `RIVAL_GAP` | 本队 CTSR 落后同市场最高值 | 相对竞争位置变化，需取对手同口径数据 | 对手份额／价格／技术／股价 |
| `CTSR_FLAT_VALUE_DOWN` | `V_t` 下降但平台 CTSR 未同步 | 核对累计股息口径、回合数、是否练习回合 | 平台结果页原始值 |

**首要动作**：运行 `python scripts/cesim_metrics.py target --initial ... --price ... --dividends ... --period ... --planned-dividend ...`，算出「维持线」与「目标线」。未做这一步，不得把 CTSR 下降直接归因为经营失误。

### 3.2 盈利与成本类

| 红旗 | 触发 | 传导链 | 候选原因 | 待验字段 |
| --- | --- | --- | --- | --- |
| `NEGATIVE_PROFIT` | 净利润 < 0 | `P_t` 的净利润质量 | 研发／广告费用化、过剩惩罚成本、价格战、利息 | 损益表分项、单位成本、利息 |
| `SHARE_UP_PROFIT_DOWN` | 份额升、净利降 | 销量↑ 但毛利↓ | 低价换量；广告/研发过重；产能利用率偏离最优区；物流成本 | `avg_price`、毛利率、`ad_spend_musd`、`rd_spend_musd`、`capacity_util_pct` |
| `PRICE_UP_SHARE_DOWN` | 提价、份额下降 | 价格弹性为负 | 定价高于相对营销组合可接受区间；对手降价 | 对手价格、区域弹性、特征数 |
| `DEFECT_HIGH` | 不良率超阈值（默认 5%） | 单位成本↑ → 毛利↓ | 外包占比、学习曲线累计不足、供应商切换、产地组合 | 成本报告、外包产量、CSR 报告 |
| `UTIL_LOW` | 产能利用率 < 75% | 单位成本偏高、资产闲置 → ROCE↓ | 扩产过早（建厂滞后 2 回合）、需求预测过于乐观 | 生产报告工厂数、需求预测 vs 实际 |
| `UTIL_HIGH` | 产能利用率 > 85% | 超负荷成本 / 缺货损失销量 | 需求低估、产能不足、物流优先权设置不当 | 缺货量、外包量、分区域销量 |
| `ROCE_DOWN_LOW_UTIL` | ROCE 降且利用率低 | 资本投入未产生回报 | 典型「扩产过早」，且折旧与利息同时上升 | 长期贷款、折旧、固定资产 |
| `INVENTORY_CASH_SQUEEZE` | 库存升且出现短贷 | 现金占用 → 自动短贷 → 利息 → 净利↓ | 需求高估、库存模块启用、物流分配失当 | 期末库存、库存成本、短期贷款 |

### 3.3 财务与资本结构类

| 红旗 | 触发 | 候选原因 | 待验字段 |
| --- | --- | --- | --- |
| `AUTO_SHORT_LOAN` | 短期贷款 > 0 | 期末现金低于下限（原案例 2 百万美元）；分红／回购／扩产过猛；亏损 | 期末现金、分红、资本开支 |
| `LEVERAGE` | 权益比率低于阈值（默认 30%） | 长贷推高利率与风险折价，压低 `P_t` | `gearing_pct`、利息、长贷规模 |
| `EPS_DILUTION` | EPS 降且在外流通股数升 | 增发摊薄每股口径 | 发行数量、回合初市价、净利润 |
| `DIVIDEND_CONSTRAINT` | 有股息但当期亏损 | 需核查留存利润与是否资不抵债；可能违反平台前提 | 留存收益、股东权益 |
| `TRANSFER_PRICING` | 各区域利润率与税率明显错配 | 转让价格乘数（原案例 1–2）未用于利润分摊 | 分区域损益表、实际税率 |

**分红专项**：分红使 `ΣDPS` 1:1 进入分子，但同时减少现金。判定顺序为：分子增益 → 现金下限与自动短贷 → 被放弃投资在剩余回合的复利。任何只算第一项的结论都不可用。

### 3.4 相对竞争与情景类

| 现象 | 优先排查 |
| --- | --- |
| 本队决策未变但份额下降 | 对手营销组合变化（技术代次、特征数、价格、广告）；同技术竞争者数量增加；网络覆盖率迁移 |
| 全行业销量下滑 | 平均价格水平、整体广告／研发投入、经济发展状况（市场前景） |
| 新技术产品卖不动 | 该区域网络覆盖率不足；技术上线太晚；同技术竞争者过多 |
| 份额预测与实际长期偏离 | 上期份额惯性项、市场份额按「区域市场」而非「按技术」计的口径混淆、蓝色预测格误当决策格 |
| 结果异常但找不到经营原因 | 是否未保存本回合决策而沿用上回合；是否仍在练习回合；模块开关（库存／HR／CSR）是否变化 |

## 4. 常见误判清单

1. 把 **CTSR 下降** 一律当作经营恶化，忽略 `1/t` 年化摊薄。
2. 把 **股价** 当成 `P/E × EPS` 的直接产物，忽略平台未公开的定价机制与相对排名。
3. 把 **累计股息** 漏算，导致自行计算的 CTSR 与平台值不符。
4. 把 **市场份额最大化** 当目标；手册明确指出股价会惩罚只看眼前利益的决策。
5. 把 **产能利用率 75–85%** 当最优经营点；成本最小化不等于利润最大化。
6. 忽略 **滞后**：自研 1 回合、建厂 2 回合，把本回合结果归因于本回合刚做的投资。
7. 忽略 **对手同口径数据**，只看本队绝对值的环比。
8. 把 **预测格（蓝色）** 的数值当实际决策，或把未保存决策沿用的结果当成新策略失效。
9. 把原案例的固定数值（最低现金、转让价格区间、模块配置）直接套用于本届参数。

## 5. 脚本用法

```bash
# 单回合 CTSR 与构成拆解
python scripts/cesim_metrics.py ctsr --initial 10 --price 11.6 --dividends 0.3 --period 2

# 下一回合维持 CTSR / 达成目标所需的股价与分红组合
python scripts/cesim_metrics.py target --initial 10 --price 11.6 --dividends 0.3 \
    --period 2 --planned-dividend 0.3 --target-ctsr 15

# 台账诊断（文本）
python scripts/cesim_metrics.py diagnose --input round_log.csv

# 台账诊断（JSON，供其它工具消费）与阈值校准
python scripts/cesim_metrics.py diagnose --input round_log.csv --team LZU-A --json \
    --defect-threshold 6 --equity-threshold 35 --util-low 70 --util-high 88
```

脚本输出红旗，不输出因果结论；因果结论按第 2 节三段式人工／模型补全，并标注证据强度。
