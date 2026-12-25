"""Choose how many past weeks the simple rules use, by their cost on the tuning year.

Also tries a third rule that takes the target from past two-week totals. The test-year cost is saved but not used to choose.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from decide import BASE, WARM_UP, unit_costs
from panel import RESULTS, TUNE, _mean, eligible, load
from simulate import METRICS, YEARS, inputs, replay, store_groups, targets

QUANTILES = np.array([0.5, 0.7, 0.8, 0.9, 0.95, 0.975, 0.99, 1])
CANDIDATES = ([("cover", w, None) for w in (2, 4, 8, 13)] + [("textbook", w, s) for w in (2, 4, 8, 13) for s in (13, 26, 52)]
              + [("past quantile", w, None) for w in (26, 52)])
HORIZON = 2


def past_quantiles(p, window):
    """Target = a high value of the product's own two-week totals over the last `window` weeks."""
    out = []
    for week in YEARS:
        u = p["units"][:, max(0, week - 1 - window):week - 1]
        totals = np.sort(u[:, 1:] + u[:, :-1], axis=1)              # missing weeks sort last
        last = np.maximum(np.isfinite(totals).sum(1) - 1, 0)[:, None]
        at = QUANTILES * last
        low = np.floor(at).astype(int)
        a, b = (np.take_along_axis(totals, i, 1) for i in (low, np.minimum(low + 1, last)))
        s = a + (b - a) * (at - low)
        s[~eligible(p, week - 1)] = np.nan
        out.append(s.astype(np.float32))
    return np.stack(out)


def cost_table(target, demand, price, groups, names):
    """Base-case cost of every setting, shape (setting, week, department-store)."""
    miss, keep, _ = unit_costs(**BASE)
    x = np.stack([replay(target[..., k], demand, price, HORIZON - 1, np.zeros(1), groups, len(names))[:, :, 0]
                  for k in range(target.shape[2])])
    return x[..., METRICS.index("lost")] * miss + x[..., METRICS.index("left")] * keep


def tuned_cost(c, names):
    """Best setting per department on the first year, then its cost on the second.

    Returns the first year's total and the second year's cost by week and department-store.
    """
    tune, test = 0, np.zeros((c.shape[1] - len(TUNE), len(names)))
    for i in names.groupby("dept_id").groups.values():
        a = c[:, WARM_UP:len(TUNE), i].sum((1, 2))
        tune, test[:, i] = tune + a.min(), c[a.argmin(), len(TUNE):, i].T
    return tune, test


def yearly_cost(candidate):
    rule, level, spread = candidate
    target = past_quantiles(P, level) if rule == "past quantile" else targets(P, rule, HORIZON, level, spread)
    tune, test = tuned_cost(cost_table(target, DEMAND, PRICE, GROUPS, NAMES), NAMES)
    return dict(rule=rule, average_weeks=level, spread_weeks=spread, tuning_cost=tune, test_cost=test.sum())


if __name__ == "__main__":
    P = load()
    DEMAND, PRICE = inputs(P)
    GROUPS, NAMES = store_groups(P)
    with ThreadPoolExecutor(4) as pool:            # threads share the data; numpy does the heavy work
        rows = list(pool.map(yearly_cost, CANDIDATES))
    d = pd.DataFrame(rows).astype({"spread_weeks": "Int64"}).round({"tuning_cost": 0, "test_cost": 0})
    d["chosen"] = d.tuning_cost == d.groupby("rule").tuning_cost.transform("min")
    d.to_csv(RESULTS / "simple_rules.csv", index=False)
    print(d.to_string())
