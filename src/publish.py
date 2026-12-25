"""Write the charts, the dashboard data and the headline numbers from results/."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from decide import BASE, SETTING, Sim, unit_costs
from panel import RESULTS, ROOT
from simulate import METHODS, WASTE

INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
MISSED, HOLDING, WASTED, GREY = "#f47230", "#257de0", "#00b894", "#b9bec4"
IMG = ROOT / "docs" / "img"
RECENT = "Average of last 4 weeks"
plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": MUTED, "axes.labelcolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "text.color": INK, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "axes.titlesize": 12, "svg.hashsalt": "m5"})


def save(fig, name):
    fig.savefig(IMG / name, dpi=150, bbox_inches="tight", facecolor="white", metadata={"Software": None})
    plt.close(fig)


def cost_chart(curve):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.9))
    for ax, waste, title in ((axes[0], 0, "Stock that keeps: too little costs more.\nCheapest target: 95%"),
                             (axes[1], 0.05, "If 5% of leftovers spoil each week, the\nanswer flips. Cheapest target: 50%")):
        c = curve[(curve.method == "model") & (curve.waste_rate == waste) & (curve.setting_no < 10)]
        c = c.groupby(["setting_no", "setting"], as_index=False)[["cost_missed", "cost_holding", "cost_waste"]].sum()
        base = np.zeros(len(c))
        for col, color, label in (("cost_missed", MISSED, "Too little: margin on missed sales"), ("cost_holding", HOLDING, "Too much: holding cost"),
                                  ("cost_waste", WASTED, "Too much: waste")):
            v = c[col].to_numpy() / 1e6
            if v.sum():
                ax.bar(c.setting, v, 0.74, base, color=color, label=label, edgecolor="white", linewidth=1)
            base += v
        k = int(base.argmin())
        ax.annotate(rf"\${base[k]:.2f}M", (k, base[k]), (0, 6), textcoords="offset points", ha="center", weight="bold")
        ax.set_title(title, pad=12)
        ax.set_xlabel("Share of order periods the stock should cover")
        ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True); ax.tick_params(length=0)
        ax.tick_params(axis="x", labelsize=9)
    axes[0].set_ylabel(r"Yearly cost, 10 stores (million \$; scales differ)")
    fig.legend(*axes[1].get_legend_handles_labels(), loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.07))
    fig.tight_layout()
    save(fig, "cost_by_target.png")


def value_chart(value):
    b, fast = value.loc["Base case"], value.loc["Delivery before the next week"]
    bars = [("Fixed weeks of cover", b.cost_cover, GREY), ("Safety stock from past variation", b.cost_textbook, GREY),
            ("Forecast model", b.cost_model, HOLDING), ("Forecast model + delivery\nbefore the next week starts", fast.cost_model, MISSED)]
    fig, ax = plt.subplots(figsize=(9, 3.4))
    for i, (label, v, color) in enumerate(bars):
        ax.barh(i, v / 1e3, 0.62, color=color)
        change = "" if i == 0 else f"   (saves ${(bars[i - 1][1] - v) / 1e3:,.0f}K more)"
        ax.annotate((f"${v / 1e3:,.0f}K{change}").replace("$", r"\$"), (v / 1e3, i), (6, 0), textcoords="offset points", va="center")
    ax.set_yticks(range(4), [x[0] for x in bars]); ax.invert_yaxis(); ax.tick_params(length=0)
    ax.tick_params(axis="y", labelcolor=INK)
    ax.set_xlim(0, 620); ax.set_xticks([]); ax.spines["bottom"].set_visible(False)
    ax.set_title("A shorter wait for deliveries saves more than a better forecast", pad=22)
    ax.text(0, 1.03, "Simulated yearly cost of missed sales and storage, 10 stores, stock that keeps. Transport cost not included", transform=ax.transAxes, color=MUTED, fontsize=10)
    save(fig, "value_of_forecast.png")


def accuracy_chart(acc):
    a = acc[acc.cut == "department"].pivot(index="group", columns="method", values="weighted_error") * 100
    a = a.sort_values("Forecast model", ascending=False)
    fig, ax = plt.subplots(figsize=(9, 3.8))
    y = np.arange(len(a))
    ax.hlines(y, a["Forecast model"], a[RECENT], color=GRID, linewidth=3)
    ax.scatter(a[RECENT], y, s=70, color="#8a9098", label=RECENT, zorder=3)
    ax.scatter(a["Forecast model"], y, s=70, color=HOLDING, label="Forecast model", zorder=3)
    ax.set_yticks(y, a.index); ax.tick_params(length=0); ax.tick_params(axis="y", labelcolor=INK)
    ax.set_xlim(0, 75); ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
    ax.set_xlabel("Forecast error as % of units sold (lower is better)")
    ax.set_title("The model beats a recent average in every department", pad=12)
    ax.legend(frameon=False, loc="upper right")
    save(fig, "accuracy_by_department.png")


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
    flip = {s: f"{next(w for (share, w), v in lean.items() if share == s and v > 0.5):.0%}" for s in (0.4, 1.0)}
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
        rule_gap=k(first - b.cost_textbook), fast_store_week=f"${(b.cost_model - fast.cost_model) / 520:,.0f}", saving_store=f"${b.saving_vs_textbook / 10:,.0f}",
        stock_weeks=f"{(base.weeks_of_stock * base.revenue).sum() / base.revenue.sum():.1f} weeks",
    )
    money = ["none", "best", "saving", "low", "high", "saving_rule", "saving_fast", "revenue"]
    quoted = {"README.md": money + ["weeks_40", "much", "error", "error_avg", "suspicious", "filled_loss", "met", "flip", "top20", "wins"],
              "docs/executive_memo.md": money + ["weeks_40", "suspicious", "flip", "top20", "fast_store_week", "filled_loss"],
              "docs/findings.md": money + ["weeks_40", "weeks_100", "waste_vs_miss", "waste_vs_miss_100", "much", "cover", "textbook", "model", "fast",
                                           "per_1000", "error", "error_avg", "filled_loss", "flip", "flip_all_lost", "top20", "top50", "fast_store_week", "wins", "gap_pairs", "gap_share", "rule_gap"],
              "docs/data_quality.md": ["saving", "filled_loss", "suspicious"]}
    json.dump(dict(values=v, quoted_in=quoted), open(RESULTS / "headline.json", "w"), indent=1)
    return v


if __name__ == "__main__":
    IMG.mkdir(parents=True, exist_ok=True)
    curve, plan, acc = (pd.read_csv(RESULTS / f"{f}.csv") for f in ("cost_curve", "stock_plan", "forecast_accuracy"))
    value = pd.read_csv(RESULTS / "forecast_value.csv").set_index("case")
    cost_chart(curve); value_chart(value); accuracy_chart(acc); dashboard()
    for name, v in headline(curve, value, plan, acc).items():
        print(f"{name:16} {v}")
