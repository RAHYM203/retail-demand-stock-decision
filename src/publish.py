"""Write the charts, the dashboard data and the headline numbers from results/."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

from decide import BASE, SETTING, Sim, unit_costs
from panel import RESULTS, ROOT
from simulate import METHODS, WASTE

IMG = ROOT / "docs" / "img"
RECENT = "Average of last 4 weeks"
TAG = "#ffd23f"                                      # same yellow label as in the dashboard
THEMES = {"": dict(ink="#1b1f23", soft="#596168", line="#dfe3e6", grey="#8492a0", miss="#a8321f", back="#ffffff"),
          "_dark": dict(ink="#eef1f3", soft="#a9b2ba", line="#343a40", grey="#7f8d9b", miss="#f07a63", back="#0d1117")}
FONT = next((f for f in ("Inter", "Segoe UI", "Arial") if f in font_manager.get_font_names()), "DejaVu Sans")
plt.rcParams.update({"font.family": FONT, "font.size": 13, "svg.hashsalt": "m5",
                     "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False})


def dollars(v):
    return rf"\${v / 1e6:.2f}M" if v >= 1e6 else rf"\${v / 1e3:.0f}K"


def draw(chart, name, *data):
    """Save one chart twice, for GitHub's light and dark pages."""
    for suffix, c in THEMES.items():
        with plt.rc_context({"text.color": c["ink"], "axes.edgecolor": c["grey"], "axes.labelcolor": c["soft"], "xtick.color": c["soft"],
                             "ytick.color": c["soft"], "axes.facecolor": c["back"]}):
            fig = chart(c, *data)
            fig.savefig(IMG / f"{name}{suffix}.png", dpi=170, bbox_inches="tight", pad_inches=0.15, facecolor=c["back"], metadata={"Software": None})
            plt.close(fig)


def cost_chart(c, curve):
    """Total cost by target, with and without spoilage, on one scale."""
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    for waste, color, label in ((0.05, c["miss"], "5% of leftovers\nspoil each week"), (0, c["ink"], "Nothing spoils")):
        d = curve[(curve.method == "model") & (curve.waste_rate == waste) & (curve.setting_no < 10)]
        d = d.groupby(["setting_no", "setting"], as_index=False)[["cost_missed", "cost_holding", "cost_waste"]].sum()
        total = d[["cost_missed", "cost_holding", "cost_waste"]].sum(axis=1)
        k = int(total.idxmin())
        ax.plot(d.setting, total / 1e6, color=color, linewidth=2.6, marker="o", markersize=5, clip_on=False)
        ax.annotate(dollars(total[k]), (k, total[k] / 1e6), (0, 13), textcoords="offset points", ha="center", color="#1b1f23", weight="bold",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor=TAG, edgecolor="none"))
        ax.annotate(label, (9, total[9] / 1e6), (12, 0), textcoords="offset points", va="center", color=color, weight="bold")
    ax.set_xlim(-0.3, 9.1); ax.set_ylim(0, 5)
    ax.set_yticks(range(6), ["0"] + [rf"\${v}M" for v in range(1, 6)])
    ax.yaxis.grid(True, color=c["line"]); ax.set_axisbelow(True); ax.tick_params(length=0, pad=7)
    ax.set_xlabel("Stock target: share of order periods the stock should cover", labelpad=10)
    ax.set_title("Yearly cost in ten stores. The yellow label marks the cheapest target", loc="left", fontsize=13, pad=16)
    return fig


def value_chart(c, value):
    b, fast = value.loc["Base case"], value.loc["Delivery before the next week"]
    bars = [("Fixed weeks of stock", b.cost_cover), ("Safety stock from past variation", b.cost_textbook),
            ("Forecast model", b.cost_model), ("Forecast model, and delivery\nbefore the next week starts", fast.cost_model)]
    fig, ax = plt.subplots(figsize=(9.5, 3.5))
    for i, (_, v) in enumerate(bars):
        ax.barh(i, v / 1e3, 0.5, color=c["ink"] if i == 3 else c["grey"])
        ax.annotate(dollars(v), (v / 1e3, i), (8, 0), textcoords="offset points", va="center", weight="bold")
        if i:
            ax.annotate(f"saves {dollars(bars[i - 1][1] - v)}", (v / 1e3, i), (62, 0), textcoords="offset points", va="center", color=c["soft"])
    ax.set_yticks(range(4), [x[0] for x in bars]); ax.invert_yaxis(); ax.tick_params(length=0, pad=8)
    ax.tick_params(axis="y", labelcolor=c["ink"])
    ax.set_xlim(0, 560); ax.set_xticks([]); ax.spines["bottom"].set_visible(False)
    ax.set_title("Yearly cost in ten stores for stock that keeps. Transport is not included", loc="left", fontsize=13, pad=12)
    return fig


def accuracy_chart(c, acc):
    a = acc[acc.cut == "department"].pivot(index="group", columns="method", values="weighted_error") * 100
    a = a.sort_values("Forecast model", ascending=False)
    fig, ax = plt.subplots(figsize=(9.5, 4))
    y = np.arange(len(a))
    ax.hlines(y, a["Forecast model"], a[RECENT], color=c["grey"], linewidth=2)
    for method, color, side in (("Forecast model", c["ink"], "right"), (RECENT, c["grey"], "left")):
        ax.scatter(a[method], y, s=80, color=color, zorder=3)
        ax.annotate(method, (a[method].iloc[-1], y[-1]), (-10 if side == "right" else 10, 0), textcoords="offset points", ha=side, va="center",
                    color=c["ink"] if side == "right" else c["soft"], weight="bold")
    ax.set_yticks(y, a.index); ax.tick_params(length=0, pad=8); ax.tick_params(axis="y", labelcolor=c["ink"])
    ax.set_xlim(0, 70); ax.xaxis.set_major_formatter("{x:.0f}%"); ax.xaxis.grid(True, color=c["line"]); ax.set_axisbelow(True)
    ax.set_xlabel("Forecast error as a share of units sold (lower is better)", labelpad=10)
    return fig


def dashboard():
    out = dict(base=BASE, waste=WASTE.tolist(), methods=list(METHODS), settings=SETTING, tune={}, test={}, demand={})
    for tag in ("h1", "h2"):
        s = Sim(tag)
        out["depts"] = s.depts
        out["demand"][tag] = s.test[0, 0, :, 0, 0].round().astype(int).tolist()
        for name, x in (("tune", s.tune), ("test", s.test)):
            out[name][tag] = x[..., 1:4].round().astype(int).tolist()        # lost, left, wasted at shelf price
    (ROOT / "site" / "data.js").write_text("// Written by src/publish.py\nwindow.DATA = " + json.dumps(out, separators=(",", ":")) + ";\n")


def headline(curve, value, plan, acc):
    b, fast, filled = value.loc["Base case"], value.loc["Delivery before the next week"], value.loc["Suspected empty shelves counted as demand"]
    a40, a100 = pd.read_csv(RESULTS / "unit_costs.csv").itertuples()
    k = lambda v: f"${v / 1000:,.0f}K"
    dry = curve[(curve.method == "model") & (curve.waste_rate == 0)].groupby("setting")[["cost_missed", "cost_holding"]].sum().sum(axis=1)
    err = acc[acc.cut == "all"].set_index("method").weighted_error
    out = pd.read_csv(RESULTS / "suspected_stockouts.csv").set_index("dept_id").loc["ALL"]
    by_rank = pd.read_csv(RESULTS / "saving_by_rank.csv").set_index("top_share_of_products").share_of_saving
    gaps = pd.read_csv(RESULTS / "saving_by_class.csv").query("sales_class == 'A' and pattern == 'has gaps'").iloc[0]
    rules = pd.read_csv(RESULTS / "simple_rules.csv").query("rule == 'textbook'").set_index(["average_weeks", "spread_weeks"])
    first = rules.test_cost[8, 26]                                    # the first version of this rule, before its windows were tuned
    m = plan[plan.method == "model"].assign(lean=lambda x: x.setting.isin(["20%", "35%", "50%"]))
    lean = m.groupby(["lost_share", "waste_rate"]).lean.mean()         # share of departments where extra stock no longer pays
    flip = {}                                                         # lowest spoilage rate where that is most departments
    for share in (0.4, 1.0):
        rates = lean[share]
        flip[share] = f"{rates[rates > 0.5].index.min():.0%}"
    def near(waste):                                                  # targets that cost at most 5% more than the cheapest one
        total = curve[(curve.method == "model") & (curve.waste_rate == waste)].groupby(["setting_no", "setting"])[["cost_missed", "cost_holding", "cost_waste"]].sum().sum(axis=1)
        return [name for _, name in total[total <= 1.05 * total.min()].index], total.droplevel(0) / total.min() - 1
    near_dry, near_5 = near(0)[0], near(0.05)[0]
    before = pd.read_csv(RESULTS / "second_year.csv").set_index("test_weeks").loc["174-225"]
    finer = pd.read_csv(RESULTS / "finer_steps.csv").iloc[0]
    formula = pd.read_csv(RESULTS / "formula_check.csv").set_index("waste_rate")
    mix = pd.read_csv(RESULTS / "cost_mix.csv").set_index("result").loc["Forecast model instead of variation rule: yearly saving"]
    base = plan[(plan.lost_share == 0.4) & (plan.waste_rate == 0) & (plan.method == "model")]
    v = dict(
        weeks_40=f"{a40.weeks_of_storage_equal_to_one_missed_sale:.0f} weeks", weeks_100=f"{a100.weeks_of_storage_equal_to_one_missed_sale:.0f} weeks",
        waste_vs_miss=f"{a40.missed_sales_equal_to_one_wasted_unit:.1f}", waste_vs_miss_100=f"{a100.missed_sales_equal_to_one_wasted_unit:.1f}",
        none=k(dry["50%"]), best=k(dry["95%"]), much=k(dry["99.5%"]),
        cover=k(b.cost_cover), textbook=k(b.cost_textbook), model=k(b.cost_model), fast=k(fast.cost_model),
        saving=k(b.saving_vs_textbook), low=k(b.low_vs_textbook), high=k(b.high_vs_textbook), saving_rule=k(b.cost_cover - b.cost_textbook),
        saving_fast=k(b.cost_model - fast.cost_model), per_1000=f"${b.saving_vs_textbook_per_1000:.2f}", revenue=f"${b.revenue / 1e6:.1f} million",
        filled_loss=k(-filled.saving_vs_textbook), error=f"{err['Forecast model']:.0%}", error_avg=f"{err[RECENT]:.0%}",
        suspicious=f"{out.share_of_days:.0%}", met=f"{1 - base.lost_sales.sum() / base.revenue.sum():.0%}",
        flip=flip[0.4], flip_all_lost=flip[1.0], top20=f"{by_rank[0.2]:.0%}", top50=f"{by_rank[0.5]:.0%}",
        wins=f"{b.departments_where_model_wins:.0f} of 7", gap_pairs=f"{gaps.product_store_pairs / 30490:.0%}", gap_share=f"{gaps.share_of_saving:.0%}",
        near_dry=f"{near_dry[0]} to {near_dry[-1]}", near_5=f"{near_5[0]} to {near_5[-1]}", cost_of_70_at_5=f"{near(0.05)[1]['70%']:.0%}",
        saving_before=k(before.saving_vs_textbook), low_before=k(before.low), high_before=k(before.high), revenue_before=f"${before.revenue / 1e6:.1f} million",
        cover_before=k(before.cost_cover), textbook_before=k(before.cost_textbook), model_before=k(before.cost_model),
        finer=k(finer.saving_vs_textbook), mix_low=k(mix.low), mix_high=k(mix.high), formula_dry=f"{formula.formula[0]:.0%}", formula_5=f"{formula.formula[0.05]:.0%}",
        rule_fast=k(b.cost_textbook - fast.cost_textbook), rule_gap=k(first - b.cost_textbook), fast_store_week=f"${(b.cost_model - fast.cost_model) / 520:,.0f}", saving_store=f"${b.saving_vs_textbook / 10:,.0f}",
        stock_weeks=f"{(base.weeks_of_stock * base.revenue).sum() / base.revenue.sum():.1f} weeks",
    )
    money = ["none", "best", "saving", "low", "high", "saving_rule", "saving_fast", "revenue"]
    quoted = {"README.md": money + ["weeks_40", "much", "error", "error_avg", "suspicious", "filled_loss", "met", "near_5", "top20", "wins", "saving_before"],
              "docs/executive_memo.md": money + ["weeks_40", "suspicious", "near_5", "top20", "fast_store_week", "filled_loss", "saving_before"],
              "docs/findings.md": money + ["weeks_40", "weeks_100", "waste_vs_miss", "waste_vs_miss_100", "much", "cover", "textbook", "model", "fast",
                                           "per_1000", "error", "error_avg", "filled_loss", "flip", "flip_all_lost", "top20", "top50", "fast_store_week", "wins", "gap_pairs", "gap_share", "rule_gap",
                                           "near_dry", "near_5", "cost_of_70_at_5", "saving_before", "low_before", "high_before", "revenue_before", "formula_dry", "formula_5", "rule_fast", "mix_low", "mix_high"],
              "docs/decisions.md": ["finer", "saving", "rule_gap"],
              "docs/data_quality.md": ["saving", "filled_loss", "suspicious"]}
    json.dump(dict(values=v, quoted_in=quoted), open(RESULTS / "headline.json", "w"), indent=1)
    return v


if __name__ == "__main__":
    IMG.mkdir(parents=True, exist_ok=True)
    curve, plan, acc = (pd.read_csv(RESULTS / f"{f}.csv") for f in ("cost_curve", "stock_plan", "forecast_accuracy"))
    value = pd.read_csv(RESULTS / "forecast_value.csv").set_index("case")
    draw(cost_chart, "cost_by_target", curve)
    draw(value_chart, "value_of_forecast", value)
    draw(accuracy_chart, "accuracy_by_department", acc)
    dashboard()
    for name, v in headline(curve, value, plan, acc).items():
        print(f"{name:16} {v}")
