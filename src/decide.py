"""Turn simulated stock into cost, pick the best setting per department, and value the better forecast.

Settings are chosen on the tuning year only. All amounts come from the test year after it.
"""
import json
from itertools import product

import numpy as np
import pandas as pd

from panel import BUILD, RESULTS, TEST, TUNE
from simulate import COVER, METHODS, METRICS, MODEL, SAFETY, WASTE

# Assumptions, with sources in docs/metrics.md. The data has none of these.
BASE = dict(margin=0.246, holding=0.25, lost_share=0.40)
LOST_SHARES = (0.40, 1.0)
COST_CASES = {"Base case": {}, "All missed sales are lost": dict(lost_share=1.0), "Margin 15%": dict(margin=0.15), "Margin 35%": dict(margin=0.35),
              "Holding cost 15% a year": dict(holding=0.15), "Holding cost 40% a year": dict(holding=0.40)}
N_TUNE, WARM_UP = len(TUNE), 8
SETTING = {"cover": [f"{c:g} extra weeks" for c in COVER], "textbook": [f"{s:g} std. dev." for s in SAFETY], "model": list(MODEL)}
M = {m: i for i, m in enumerate(METRICS)}


def unit_costs(margin, holding, lost_share):
    """Cost per dollar of shelf price: one missed sale, one spare unit kept a week, one unit thrown away."""
    return margin * lost_share, (1 - margin) * holding / 52, 1 - margin


def cost(x, **a):
    miss, keep, waste = unit_costs(**a)
    return x[..., M["lost"]] * miss + x[..., M["left"]] * keep + x[..., M["wasted"]] * waste


class Sim:
    def __init__(self, tag):
        raw = np.load(BUILD / f"sim_{tag}.npy").astype(float)      # method, setting, week, dept-store, waste, metric
        names = pd.read_csv(BUILD / "groups.csv")
        self.depts, self.stores = sorted(names.dept_id.unique()), sorted(names.store_id.unique())
        self.x = raw.reshape(*raw.shape[:3], len(self.depts), len(self.stores), *raw.shape[4:])
        self.tune = self.x[:, :, WARM_UP:N_TUNE].sum((2, 4))       # method, setting, dept, waste, metric
        self.test = self.x[:, :, N_TUNE:].sum((2, 4))

    def best(self, waste=0, **a):
        """Cheapest setting in the tuning year, shape (method, dept)."""
        return cost(self.tune[:, :, :, waste], **a).argmin(1)

    def weekly(self, waste=0, **a):
        """Test-year cost with those settings, shape (method, week, dept, store)."""
        b, y = self.best(waste, **a), self.x[:, :, N_TUNE:, :, :, waste]
        return np.stack([np.stack([cost(y[m, b[m, d], :, d], **a) for d in range(len(self.depts))], 1) for m in range(len(METHODS))])

    def chosen(self, m, d, waste, **a):
        k = self.best(waste, **a)[m, d]
        return k, dict(zip(METRICS, self.test[m, k, d, waste]))


def interval(diff, block=4, n=4000):
    """95% interval of a yearly total, resampling blocks of 4 weeks in a row."""
    rng = np.random.default_rng(3)
    starts = rng.integers(0, len(diff), (n, len(diff) // block))
    idx = (starts[..., None] + np.arange(block)) % len(diff)
    return np.percentile(diff[idx].sum((1, 2)), [2.5, 97.5])


def compare(sim, waste=0, depts=slice(None), **a):
    """Yearly cost by rule, and what the model saves against the other two."""
    w = sim.weekly(waste, **a)[:, :, depts].sum((2, 3))
    out = {f"cost_{m}": w[i].sum() for i, m in enumerate(METHODS)}
    for i, m in enumerate(METHODS[:2]):
        lo, hi = interval(w[i] - w[2])
        out.update({f"saving_vs_{m}": (w[i] - w[2]).sum(), f"low_vs_{m}": lo, f"high_vs_{m}": hi})
    return out


def summary(x):
    return dict(fill_rate=1 - x["lost"] / x["demand"], weeks_of_stock=x["left"] / x["demand"],
                waste_share=x["wasted"] / (x["demand"] - x["lost"] + x["wasted"]))


def unit_cost_table():
    """What one missed, spare or spoiled unit costs, per dollar of shelf price."""
    rows = []
    for share in LOST_SHARES:
        miss, keep, throw = unit_costs(**{**BASE, "lost_share": share})
        rows.append(dict(share_of_missed_sales_truly_lost=share, missed_unit=miss, spare_unit_per_week=keep, wasted_unit=throw,
                         weeks_of_storage_equal_to_one_missed_sale=miss / keep,
                         missed_sales_equal_to_one_wasted_unit=throw / miss,
                         break_even_chance_of_waste=(miss - keep) / throw))
    return pd.DataFrame(rows)


def cost_parts(x, **a):
    miss, keep, throw = unit_costs(**a)
    return dict(cost_missed=x["lost"] * miss, cost_holding=x["left"] * keep, cost_waste=x["wasted"] * throw)


def stock_plan(sim):
    """Best setting per department and rule, for stock that keeps and stock that spoils."""
    rows = []
    for share, (wi, waste), (d, dept), (m, method) in product(LOST_SHARES, enumerate(WASTE), enumerate(sim.depts), enumerate(METHODS)):
        a = {**BASE, "lost_share": share}
        k, x = sim.chosen(m, d, wi, **a)
        rows.append(dict(lost_share=share, waste_rate=waste, dept=dept, method=method, setting=SETTING[method][k], setting_no=k,
                         **summary(x), lost_sales=x["lost"], **cost_parts(x, **a), revenue=x["demand"]))
    plan = pd.DataFrame(rows)
    plan["cost"] = plan.cost_missed + plan.cost_holding + plan.cost_waste
    return plan


def cost_curve(sim):
    """Cost of every setting, from far too little stock to far too much."""
    rows = []
    for (wi, waste), (m, method) in product(enumerate(WASTE), enumerate(METHODS)):
        for (k, label), (d, dept) in product(enumerate(SETTING[method]), enumerate(sim.depts)):
            x = dict(zip(METRICS, sim.test[m, k, d, wi]))
            rows.append(dict(waste_rate=waste, method=method, setting=label, setting_no=k, dept=dept, **summary(x), **cost_parts(x, **BASE)))
    return pd.DataFrame(rows)


def forecast_value(sim, short, filled):
    """What the model saves against the simple rules, case by case."""
    everything = slice(None)
    food = [i for i, d in enumerate(sim.depts) if d.startswith("FOODS")]
    cases = [(name, sim, 0, everything, change) for name, change in COST_CASES.items()]
    cases += [("Delivery before the next week", short, 0, everything, {}),
              ("Suspected empty shelves counted as demand", filled, 0, everything, {})]
    cases += [(f"Food only, {w:.0%} of leftovers wasted weekly", sim, i, food, {}) for i, w in enumerate(WASTE)]
    rows = []
    for name, s, w, depts, change in cases:
        a = {**BASE, **change}
        r = compare(s, w, depts, **a)
        revenue = s.test[0, 0, depts, 0, M["demand"]].sum()
        _, rule, model = s.weekly(w, **a)[:, :, depts]                       # each: week, department, store
        rows.append(dict(case=name, **a, waste_rate=WASTE[w], **r, revenue=revenue,
                         saving_vs_textbook_per_1000=1000 * r["saving_vs_textbook"] / revenue,
                         stores_where_model_wins=int((rule.sum((0, 1)) > model.sum((0, 1))).sum()),
                         departments_where_model_wins=int((rule.sum((0, 2)) > model.sum((0, 2))).sum())))
    return pd.DataFrame(rows)


def value_by_step(sim, short):
    """What each improvement saves on top of the one before, in every case."""
    cases = [(name, change, 0) for name, change in COST_CASES.items()]
    cases += [(f"{w:.0%} of leftovers wasted weekly", {}, i) for i, w in enumerate(WASTE) if w]
    rows = []
    for name, change, w in cases:
        slow, fast = (compare(s, w, **{**BASE, **change}) for s in (sim, short))
        rows.append(dict(case=name, variation_rule_saves=slow["cost_cover"] - slow["cost_textbook"],
                         model_saves=slow["saving_vs_textbook"], delivery_within_days_saves=slow["cost_model"] - fast["cost_model"]))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    two_weeks, one_week, gaps_filled = Sim("h2"), Sim("h1"), Sim("filled")
    unit_cost_table().round(4).to_csv(RESULTS / "unit_costs.csv", index=False)
    stock_plan(two_weeks).round(4).to_csv(RESULTS / "stock_plan.csv", index=False)
    cost_curve(two_weeks).round(4).to_csv(RESULTS / "cost_curve.csv", index=False)
    value_by_step(two_weeks, one_week).round().to_csv(RESULTS / "value_by_step.csv", index=False)
    value = forecast_value(two_weeks, one_week, gaps_filled)
    value.round(4).to_csv(RESULTS / "forecast_value.csv", index=False)
    json.dump(dict(base=BASE, waste=WASTE.tolist(), settings=SETTING, test_revenue=float(value.revenue[0])),
              open(RESULTS / "assumptions.json", "w"), indent=1)
    print(value.set_index("case")[["cost_cover", "cost_textbook", "cost_model", "saving_vs_textbook"]].round().to_string())
