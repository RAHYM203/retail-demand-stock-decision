"""Pick the windows for the two simple rules on the tuning year, so that the forecast model has a fair opponent.

Tries several averaging windows for each rule, plus a third rule that reads the target straight from past two-week totals.
Costs use the base assumptions. The test-year column is shown for information and plays no part in the choice.
"""
import multiprocessing
from concurrent.futures import ProcessPoolExecutor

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


def yearly_cost(candidate):
    """Cost in the tuning and the test year, with the best setting per department from the tuning year."""
    rule, level, spread = candidate
    target = past_quantiles(P, level) if rule == "past quantile" else targets(P, rule, HORIZON, level, spread)
    miss, keep, _ = unit_costs(**BASE)
    x = np.stack([replay(target[..., k], DEMAND, PRICE, HORIZON - 1, np.zeros(1), GROUPS, len(NAMES))[:, :, 0]
                  for k in range(target.shape[2])])
    c = x[..., METRICS.index("lost")] * miss + x[..., METRICS.index("left")] * keep       # setting, week, department-store
    tune, test = 0, 0
    for i in NAMES.groupby("dept_id").groups.values():
        a, b = c[:, WARM_UP:len(TUNE), i].sum((1, 2)), c[:, len(TUNE):, i].sum((1, 2))
        tune, test = tune + a.min(), test + b[a.argmin()]
    return dict(rule=rule, average_weeks=level, spread_weeks=spread, tuning_cost=tune, test_cost=test)


if __name__ == "__main__":
    P = load()
    DEMAND, PRICE = inputs(P)
    GROUPS, NAMES = store_groups(P)
    with ProcessPoolExecutor(4, multiprocessing.get_context("fork")) as pool:      # workers share the data loaded above
        rows = list(pool.map(yearly_cost, CANDIDATES))
    d = pd.DataFrame(rows).astype({"spread_weeks": "Int64"}).round({"tuning_cost": 0, "test_cost": 0})
    d["chosen"] = d.tuning_cost == d.groupby("rule").tuning_cost.transform("min")
    d.to_csv(RESULTS / "simple_rules.csv", index=False)
    print(d.to_string())
