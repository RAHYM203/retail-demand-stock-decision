"""What if every department has its own margin, storage cost and share of lost sales?

The base case uses one set of costs for all departments because the data has none. Here each department gets its own random costs,
drawn evenly from the ranges tested in docs/metrics.md. Settings are chosen again for each draw, on the tuning year.
Stock that keeps only. The draws are not a forecast of Walmart's costs. They show whether the conclusions need equal costs.
"""
import numpy as np
import pandas as pd

from decide import M, Sim
from panel import RESULTS
from simulate import METHODS, MODEL

DRAWS = 5000
RANGES = dict(margin=(0.15, 0.35), holding=(0.15, 0.40), lost_share=(0.40, 1.0))


def yearly_cost(sim, miss, keep):
    """Test-year cost and chosen setting, shape (method, draw, department)."""
    totals = []
    for x in (sim.tune, sim.test):
        x = x[:, :, None, :, 0]                                   # method, setting, draw, department, metric; no spoilage
        totals.append(x[..., M["lost"]] * miss + x[..., M["left"]] * keep)
    tune, test = totals
    best = tune.argmin(1)
    return np.take_along_axis(test, best[:, None], 1)[:, 0], best


if __name__ == "__main__":
    two_weeks, one_week = Sim("h2"), Sim("h1")
    rng = np.random.default_rng(7)
    margin, holding, lost_share = (rng.uniform(*r, (DRAWS, len(two_weeks.depts))) for r in RANGES.values())
    miss, keep = margin * lost_share, (1 - margin) * holding / 52
    slow, best = yearly_cost(two_weeks, miss, keep)
    fast, _ = yearly_cost(one_week, miss, keep)
    cover, rule, model = slow.sum(2)
    saves = {"Variation rule instead of fixed weeks": cover - rule, "Forecast model instead of variation rule": rule - model,
             "Delivery before the next week": model - fast[METHODS.index("model")].sum(1)}
    rows = [dict(result=f"{name}: yearly saving", low=np.percentile(s, 2.5), middle=np.median(s), high=np.percentile(s, 97.5),
                 share_of_draws_above_zero=(s > 0).mean()) for name, s in saves.items()]
    a, b, c = saves.values()
    rows.append(dict(result="Delivery saves most, then the variation rule, then the model", share_of_draws_above_zero=((c > a) & (a > b)).mean()))
    target = best[METHODS.index("model")]
    d = pd.DataFrame(rows).round({"low": 0, "middle": 0, "high": 0, "share_of_draws_above_zero": 4})
    d.rename(columns={"share_of_draws_above_zero": "share_of_draws_where_true"}).to_csv(RESULTS / "cost_mix.csv", index=False)
    t = pd.Series([MODEL[k] for k in target.ravel()]).value_counts(normalize=True).round(4)
    t.rename_axis("cheapest_target").rename("share_of_departments_and_draws").to_csv(RESULTS / "cost_mix_targets.csv")
    print(d.to_string(), t.to_string(), sep="\n")
