#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Cesim GlobalChallenge 决策陪练：CTSR 计算、目标反推、多回合台账诊断。

仅使用 Python 标准库。脚本只做确定性数值判定与数学分解，不做因果归因，
不预测 Cesim 平台的运算结果。

用法：
  python cesim_metrics.py ctsr --initial 10 --price 11.6 --dividends 0.3 --period 2
  python cesim_metrics.py target --initial 10 --price 11.6 --dividends 0.3 \
      --period 2 --planned-dividend 0.3 --target-ctsr 15
  python cesim_metrics.py diagnose --input round_log.csv [--team LZU-A] [--json]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover - 老版本 Python 或特殊 stdout
    pass

LINE = "=" * 70
DASH = "-" * 70


def ctsr_pct(p0: float, price: float, cum_dps: float, period: int) -> float:
    """CTSR_t (%) = 100 * [((Pt + ΣDPS) / P0)^(1/t) - 1]。"""
    if p0 <= 0:
        raise ValueError("初始股价 --initial 必须为正数")
    if period <= 0:
        raise ValueError("回合数 --period 必须为正整数")
    value_ratio = (price + cum_dps) / p0
    if value_ratio <= 0:
        raise ValueError("(当前股价 + 累计每股股息) 必须为正数")
    return 100.0 * (value_ratio ** (1.0 / period) - 1.0)


def num(row: dict, key: str):
    """读取台账数值；空值、非数值返回 None。"""
    raw = row.get(key)
    if raw is None:
        return None
    text = str(raw).strip().replace(",", "").replace("%", "")
    if text == "" or text.lower() in {"na", "n/a", "none", "null", "-"}:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def diff(row: dict, prev: dict | None, key: str):
    """环比差值；缺任一值则返回 None。"""
    if prev is None:
        return None
    cur, old = num(row, key), num(prev, key)
    if cur is None or old is None:
        return None
    return cur - old


def round_key(row: dict):
    raw = str(row.get("round", "")).strip()
    try:
        return (0, float(raw))
    except ValueError:
        return (1, raw)


def f(value, nd: int = 2) -> str:
    return "n/a" if value is None else f"{value:,.{nd}f}"


def cmd_ctsr(args) -> int:
    r = ctsr_pct(args.initial, args.price, args.dividends, args.period)
    value = args.price + args.dividends
    total = 100.0 * (value / args.initial - 1.0)
    price_part = 100.0 * (args.price / args.initial - 1.0)
    dps_part = 100.0 * (args.dividends / args.initial)

    print(LINE)
    print(f"CTSR 计算 — 第 {args.period} 回合")
    print(LINE)
    print(f"  P0 初始股价                 {args.initial:,.2f}")
    print(f"  Pt 当前股价                 {args.price:,.2f}")
    print(f"  ΣDPS 累计每股股息           {args.dividends:,.2f}")
    print(f"  V_t = Pt + ΣDPS            {value:,.2f}")
    print(DASH)
    print(f"  累计总回报（未年化）        {total:+,.2f}%")
    print(f"    其中 股价变动贡献         {price_part:+,.2f}%")
    print(f"    其中 累计股息贡献         {dps_part:+,.2f}%")
    print(f"  期数 t                      {args.period}")
    print(f"  CTSR（年化，获胜标准）      {r:+,.2f}%")
    print(DASH)
    print("提示：CTSR 是年均回报。累计总回报相同时，期数 t 越大，CTSR 越低。")
    print("      Cesim 官方说明该值还包含已付股息产生的利息累积，平台口径可能")
    print("      与本式有细微差异；以平台结果页显示的 CTSR 为准。")
    return 0


def cmd_target(args) -> int:
    r_now_pct = ctsr_pct(args.initial, args.price, args.dividends, args.period)
    r_now = r_now_pct / 100.0
    v_now = args.price + args.dividends
    t_next = args.period + 1
    dps_next = args.dividends + args.planned_dividend

    r_target = r_now if args.target_ctsr is None else args.target_ctsr / 100.0
    v_hold = args.initial * (1.0 + r_now) ** t_next
    v_target = args.initial * (1.0 + r_target) ** t_next
    price_hold = v_hold - dps_next
    price_target = v_target - dps_next

    print(LINE)
    print(f"下一回合目标反推 — 当前 t={args.period}，下一回合 t={t_next}")
    print(LINE)
    print(f"  当前 CTSR                   {r_now_pct:+,.2f}%")
    print(f"  当前每股股东价值 V_t        {v_now:,.2f}")
    print(f"  本回合计划每股派息          {args.planned_dividend:,.2f}")
    print(f"  下回合累计每股股息          {dps_next:,.2f}")
    print(DASH)

    print(f"[维持线] 保持 CTSR 不低于 {r_now_pct:+.2f}%")
    print(f"  所需 V_(t+1) >=             {v_hold:,.2f}  （V_t 需增长 {r_now * 100:+.2f}%）")
    print(f"  对应股价 >=                 {price_hold:,.2f}  （较当前股价 {(price_hold / args.price - 1) * 100:+.2f}%）")

    label = f"{args.target_ctsr:.2f}%" if args.target_ctsr is not None else "当前水平"
    print(DASH)
    print(f"[目标线] 达到 CTSR {label}")
    print(f"  所需 V_(t+1) >=             {v_target:,.2f}  （V_t 需增长 {(v_target / v_now - 1) * 100:+.2f}%）")
    print(f"  对应股价 >=                 {price_target:,.2f}  （较当前股价 {(price_target / args.price - 1) * 100:+.2f}%）")
    print(DASH)

    if r_now <= 0:
        v_zero = args.initial
        print(f"注意：当前 CTSR 为负，「维持线」只是维持负值的数学下界，不宜作为经营目标。")
        print(f"      回到 0% 所需 V_(t+1) = {v_zero:,.2f}，对应股价 = {v_zero - dps_next:,.2f}。")
    gap = v_target - v_now
    print(f"  距目标缺口（V 口径）        {gap:+,.2f}")
    print(f"  末期提示：t={t_next} 时，单回合收益被 1/t 摊薄；越往后，同样的绝对")
    print("            增量对 CTSR 的抬升越小。")
    print(DASH)
    print("以上均为数学下界，不是平台预测：股价形成机制未公开，且派息会减少现金、")
    print("可能触发自动短期贷款或挤占扩产与研发投入，从而反向影响股价。")
    return 0


TREND_KEYS = [
    ("ctsr_pct", "CTSR%"),
    ("share_price", "股价"),
    ("market_share_pct", "份额%"),
    ("net_profit_musd", "净利"),
    ("roce_pct", "ROCE%"),
    ("eps", "EPS"),
    ("capacity_util_pct", "利用率%"),
    ("defect_rate_pct", "不良%"),
]


def diagnose_round(row, prev, cfg) -> list[dict]:
    flags: list[dict] = []

    def add(code, level, text, fields):
        flags.append({"code": code, "level": level, "text": text, "verify": fields})

    ctsr = num(row, "ctsr_pct")
    price = num(row, "share_price")
    profit = num(row, "net_profit_musd")
    share = num(row, "market_share_pct")
    util = num(row, "capacity_util_pct")
    defect = num(row, "defect_rate_pct")
    eps = num(row, "eps")
    shares = num(row, "shares_outstanding_m")
    roce = num(row, "roce_pct")
    equity = num(row, "equity_ratio_pct")
    inventory = num(row, "inventory_musd")
    short_loan = num(row, "short_term_loan_musd")
    dividend = num(row, "dividend_per_share")
    rival = num(row, "opponent_best_ctsr_pct")

    d_ctsr = diff(row, prev, "ctsr_pct")
    d_price = diff(row, prev, "share_price")
    d_profit = diff(row, prev, "net_profit_musd")
    d_share = diff(row, prev, "market_share_pct")
    d_avg_price = diff(row, prev, "avg_price")
    d_eps = diff(row, prev, "eps")
    d_shares = diff(row, prev, "shares_outstanding_m")
    d_roce = diff(row, prev, "roce_pct")
    d_inventory = diff(row, prev, "inventory_musd")

    if d_ctsr is not None and d_ctsr < -0.01:
        add("CTSR_DROP", "高",
            f"CTSR 环比下降 {abs(d_ctsr):.2f} 个百分点；先运行 target 判断是否仅为年化摊薄",
            ["share_price", "cumulative_dps", "round"])
        if d_price is not None and d_price > 0:
            add("CTSR_DROP_PRICE_UP", "高",
                f"股价上涨 {d_price:.2f} 但 CTSR 下降：股东价值增速低于当前 CTSR，属年化摊薄或股数变化，勿直接判为经营恶化",
                ["shares_outstanding_m", "dividend_per_share", "cumulative_dps"])

    if rival is not None and ctsr is not None and ctsr < rival - 0.01:
        add("RIVAL_GAP", "中",
            f"落后同市场最高 CTSR {rival - ctsr:.2f} 个百分点；取对手同口径数据做相对比较",
            ["market_share_pct", "avg_price", "rd_spend_musd"])

    if profit is not None and profit < 0:
        add("NEGATIVE_PROFIT", "高",
            f"净利润为负（{profit:.2f}）：检查研发/广告费用化、过剩惩罚成本、价格战与利息",
            ["revenue_musd", "rd_spend_musd", "ad_spend_musd", "long_term_loan_musd"])

    if d_share is not None and d_profit is not None and d_share > 0.01 and d_profit < -0.01:
        add("SHARE_UP_PROFIT_DOWN", "高",
            f"份额 {d_share:+.2f}pp 而净利变动 {d_profit:+.2f}：疑似低价换量或费用/成本失控",
            ["avg_price", "capacity_util_pct", "ad_spend_musd", "rd_spend_musd", "defect_rate_pct"])

    if d_avg_price is not None and d_share is not None and d_avg_price > 0 and d_share < -0.01:
        add("PRICE_UP_SHARE_DOWN", "中",
            f"均价上升 {d_avg_price:.2f} 伴随份额 {d_share:.2f}pp：价格弹性为负，核对区域弹性与对手价格",
            ["market_share_pct", "avg_price", "esg_supplier_score"])

    if d_avg_price is not None and d_share is not None and abs(d_avg_price) < 0.01 and d_share < -0.5:
        add("RIVAL_MIX", "中",
            "本队价格基本未变但份额下滑：优先排查对手营销组合变化、同技术竞争者数量与网络覆盖率",
            ["market_share_pct", "rd_spend_musd", "ad_spend_musd"])

    if util is not None:
        if util < cfg["util_low"]:
            add("UTIL_LOW", "中",
                f"产能利用率 {util:.2f}% 低于最优区间下限 {cfg['util_low']:.0f}%：单位成本偏高、资产闲置",
                ["roce_pct", "long_term_loan_musd", "net_profit_musd"])
        elif util > cfg["util_high"]:
            add("UTIL_HIGH", "中",
                f"产能利用率 {util:.2f}% 高于最优区间上限 {cfg['util_high']:.0f}%：注意超负荷成本与缺货丢量",
                ["market_share_pct", "inventory_musd", "net_profit_musd"])

    if defect is not None and defect > cfg["defect_threshold"]:
        add("DEFECT_HIGH", "中",
            f"生产不良率 {defect:.2f}% 超过阈值 {cfg['defect_threshold']:.2f}%：推高单位成本",
            ["capacity_util_pct", "esg_supplier_score", "inventory_musd"])

    if d_roce is not None and d_roce < -0.01 and util is not None and util < cfg["util_low"]:
        add("ROCE_DOWN_LOW_UTIL", "高",
            "ROCE 下降且产能利用率偏低：典型扩产过早（建厂滞后 2 回合），折旧与利息同时上升",
            ["long_term_loan_musd", "equity_ratio_pct", "short_term_loan_musd"])

    if short_loan is not None and short_loan > 0:
        add("AUTO_SHORT_LOAN", "高",
            f"出现短期贷款 {short_loan:.2f}：期末现金可能低于下限而自动触发高息短贷",
            ["dividend_per_share", "inventory_musd", "net_profit_musd"])

    if d_inventory is not None and d_inventory > 0 and short_loan is not None and short_loan > 0:
        add("INVENTORY_CASH_SQUEEZE", "中",
            "库存上升且出现短贷：现金被占用，检查需求高估与物流/产能分配",
            ["inventory_musd", "market_share_pct", "short_term_loan_musd"])

    if equity is not None and equity < cfg["equity_threshold"]:
        add("LEVERAGE", "中",
            f"权益比率 {equity:.2f}% 低于阈值 {cfg['equity_threshold']:.0f}%：负债推高利率与风险折价",
            ["gearing_pct", "long_term_loan_musd", "roce_pct"])

    if d_eps is not None and d_shares is not None and d_eps < -0.001 and d_shares > 0:
        add("EPS_DILUTION", "中",
            "EPS 下降且在外流通股数上升：增发摊薄每股口径",
            ["shares_outstanding_m", "net_profit_musd", "eps"])

    if dividend is not None and dividend > 0 and profit is not None and profit < 0:
        add("DIVIDEND_CONSTRAINT", "中",
            "当期亏损却派息：核查留存利润与是否资不抵债，确认平台约束前提",
            ["equity_ratio_pct", "net_profit_musd", "dividend_per_share"])

    return flags


def load_rows(path: Path, team: str | None):
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [dict(r) for r in csv.DictReader(handle)]
    if team:
        rows = [r for r in rows if str(r.get("team", "")).strip() == team]
    if not rows:
        raise ValueError("台账无有效数据行（或 --team 过滤后为空）")
    grouped: dict[str, list[dict]] = {}
    for r in rows:
        grouped.setdefault(str(r.get("team", "")).strip() or "DEFAULT", []).append(r)
    for name in grouped:
        grouped[name].sort(key=round_key)
    return grouped


def cmd_diagnose(args) -> int:
    cfg = {
        "defect_threshold": args.defect_threshold,
        "equity_threshold": args.equity_threshold,
        "util_low": args.util_low,
        "util_high": args.util_high,
    }
    path = Path(args.input)
    if not path.is_file():
        print(f"错误：找不到台账文件 {path}", file=sys.stderr)
        return 3
    try:
        grouped = load_rows(path, args.team)
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 3

    result = {
        "parameters": cfg,
        "input": str(path),
        "teams": {},
    }

    for name, rows in grouped.items():
        pack = []
        for idx, row in enumerate(rows):
            prev = rows[idx - 1] if idx > 0 else None
            flags = diagnose_round(row, prev, cfg)
            pack.append({
                "round": row.get("round", ""),
                "flags": flags,
                "values": {k: num(row, k) for k, _ in TREND_KEYS},
            })
        result["teams"][name] = {"rounds": pack}

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print(LINE)
    print(f"台账诊断 — {path.name}")
    print(LINE)
    print(f"经验阈值：不良率 > {cfg['defect_threshold']:.2f}%，权益比率 < {cfg['equity_threshold']:.0f}%，"
          f"产能利用率最优区间 {cfg['util_low']:.0f}–{cfg['util_high']:.0f}%")
    print("阈值需按本届平台分布校准；脚本只输出数值红旗，不做因果结论。")

    for name, pack in result["teams"].items():
        print()
        print(DASH)
        print(f"队伍：{name}   共 {len(pack['rounds'])} 回合")
        print(DASH)
        print("回合  " + "  ".join(f"{label:>9}" for _, label in TREND_KEYS))
        for item in pack["rounds"]:
            values = item["values"]
            cells = "  ".join(f"{f(values[k], 2):>9}" for k, _ in TREND_KEYS)
            print(f"{str(item['round']):<5} {cells}")
        print()
        any_flag = False
        for item in pack["rounds"]:
            for flag in item["flags"]:
                any_flag = True
                print(f"  [回合 {item['round']}][{flag['level']}] {flag['code']}")
                print(f"      {flag['text']}")
                print(f"      待验：{', '.join(flag['verify'])}")
        if not any_flag:
            print("  未触发数值红旗（不代表经营无问题，需结合对手数据与情景判断）。")

    print()
    print(DASH)
    print("下一步：按 references/diagnostic-rules.md 的三段式补全症状→传导链→候选原因→动作，")
    print("        CTSR 变动先用 target 子命令排除年化摊薄。")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        description="Cesim GlobalChallenge CTSR 计算 / 目标反推 / 台账诊断（Python 标准库）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_ctsr = sub.add_parser("ctsr", help="计算单回合 CTSR 并拆解构成")
    p_ctsr.add_argument("--initial", type=float, required=True, help="初始回合股价 P0")
    p_ctsr.add_argument("--price", type=float, required=True, help="当前股价 Pt")
    p_ctsr.add_argument("--dividends", type=float, default=0.0, help="累计每股股息 ΣDPS")
    p_ctsr.add_argument("--period", type=int, required=True, help="当前回合数 t")
    p_ctsr.set_defaults(func=cmd_ctsr)

    p_target = sub.add_parser("target", help="反推下一回合维持/达成 CTSR 所需的股价与分红组合")
    p_target.add_argument("--initial", type=float, required=True, help="初始回合股价 P0")
    p_target.add_argument("--price", type=float, required=True, help="当前股价 Pt")
    p_target.add_argument("--dividends", type=float, default=0.0, help="当前累计每股股息")
    p_target.add_argument("--period", type=int, required=True, help="当前回合数 t")
    p_target.add_argument("--planned-dividend", type=float, default=0.0, help="下一回合计划每股股息")
    p_target.add_argument("--target-ctsr", type=float, default=None, help="目标 CTSR(%)，缺省为维持当前水平")
    p_target.set_defaults(func=cmd_target)

    p_diag = sub.add_parser("diagnose", help="读取多回合台账 CSV，输出数值红旗与趋势")
    p_diag.add_argument("--input", required=True, help="台账 CSV 路径")
    p_diag.add_argument("--team", default=None, help="只分析指定队伍")
    p_diag.add_argument("--json", action="store_true", help="输出 JSON")
    p_diag.add_argument("--defect-threshold", type=float, default=5.0, help="不良率阈值(%)，默认 5")
    p_diag.add_argument("--equity-threshold", type=float, default=30.0, help="权益比率下限(%)，默认 30")
    p_diag.add_argument("--util-low", type=float, default=75.0, help="产能利用率最优区间下限(%)，默认 75")
    p_diag.add_argument("--util-high", type=float, default=85.0, help="产能利用率最优区间上限(%)，默认 85")
    p_diag.set_defaults(func=cmd_diagnose)

    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
