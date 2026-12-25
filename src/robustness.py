"""Two checks on the main comparison between the forecast model and the simple rules.

1. The same comparison one year earlier. Everything moves back by 52 weeks: settings and simple-rule windows are chosen on
   weeks 122 to 173 and costs measured on weeks 174 to 225. The model behind the choice of settings has only 60 weeks of
   training data, because the features need a year of history first.
2. Finer steps between the settings, in case one rule gained from the grid I happened to pick.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

import simulate
from baselines import CANDIDATES, HORIZON, cost_table, tuned_cost
from decide import interval
from forecast import QUANTILES, TRAIN_ROWS, run
from panel import BUILD, RESULTS, TUNE, _mean, demand_ahead, eligible, load
from simulate import MODEL, inputs, store_groups, targets

EARLY = range(122, 174)
YEARS = [*EARLY, *TUNE]
TRAIN_WEEKS = 60
FINE_MODEL = np.array([0.8, 0.85, 0.875, 0.9, 0.92, 0.935, 0.95, 0.96, 0.97, 0.975, 0.985])
FINE_SAFETY = np.array([1, 1.15, 1.28, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2, 2.15])


def forecast_error(p):
    """Error of the model and of the 4-week average over weeks 174 to 225, as a share of units."""
    q = np.load(BUILD / f"model_tune_h{HORIZON}.npy")[..., QUANTILES.index(0.5)]
    miss = np.zeros(3)
    for i, week in enumerate(TUNE):
        t = week - 1
        ok = eligible(p, t)
        y = demand_ahead(p, t, HORIZON)[ok]
        miss += [np.abs(y - q[i, ok]).sum(), np.abs(y - HORIZON * _mean(p["units"][ok, t - 4:t])).sum(), y.sum()]
    return miss[0] / miss[2], miss[1] / miss[2]


def cheapest_target(c):
    """The single target with the lowest total cost, if every department had to use the same one."""
    return MODEL[int(c.sum((1, 2)).argmin())]


def year_before(p, groups, names):
    demand, price = inputs(p, years=YEARS)
    jobs = [c for c in CANDIDATES if c[0] != "past quantile"] + [("model", None, None)]

    def table(job):
        return cost_table(targets(p, job[0], HORIZON, *job[1:], years=YEARS, forecasts=("early", "tune")), demand, price, groups, names)

    with ThreadPoolExecutor(4) as pool:            # threads share the data; numpy does the heavy work
        tables = dict(zip(jobs, pool.map(table, jobs)))
    done = {j: tuned_cost(c, names) for j, c in tables.items()}
    best = {rule: min((j for j in jobs if j[0] == rule), key=lambda j: done[j][0]) for rule in ("cover", "textbook", "model")}
    cover, rule, model = (done[j][1] for j in best.values())
    saving = rule - model
    low, high = interval(saving.sum(1))
    wins = {k: int((pd.Series(saving.sum(0)).groupby(names[f"{k}_id"]).sum() > 0).sum()) for k in ("dept", "store")}
    error, average = forecast_error(p)
    ok = np.stack([eligible(p, w - 1) for w in TUNE])
    revenue = np.where(ok, np.nan_to_num(demand[len(EARLY):] * price[len(EARLY):]), 0).sum()
    return dict(test_weeks="174-225", cost_cover=cover.sum(), cost_textbook=rule.sum(), cost_model=model.sum(), saving_vs_textbook=saving.sum(),
                low=low, high=high, revenue=revenue, departments_where_model_wins=wins["dept"], stores_where_model_wins=wins["store"],
                cheapest_target=cheapest_target(tables["model", None, None][:, len(EARLY):]), model_error=error, average_error=average)


def main_year():
    v = pd.read_csv(RESULTS / "forecast_value.csv").set_index("case").loc["Base case"]
    acc = pd.read_csv(RESULTS / "forecast_accuracy.csv").query("cut == 'all'").set_index("method").weighted_error
    curve = pd.read_csv(RESULTS / "cost_curve.csv").query("method == 'model' and waste_rate == 0")
    total = (curve.cost_missed + curve.cost_holding).groupby(curve.setting).sum()
    return dict(test_weeks="226-277", cost_cover=v.cost_cover, cost_textbook=v.cost_textbook, cost_model=v.cost_model,
                saving_vs_textbook=v.saving_vs_textbook, low=v.low_vs_textbook, high=v.high_vs_textbook, revenue=v.revenue,
                departments_where_model_wins=int(v.departments_where_model_wins), stores_where_model_wins=int(v.stores_where_model_wins),
                cheapest_target=total.idxmin(), model_error=acc["Forecast model"], average_error=acc["Average of last 4 weeks"])


def finer_steps(p, groups, names):
    demand, price = inputs(p)
    q, known = targets(p, "model", HORIZON)[..., :len(QUANTILES)], np.array(QUANTILES)
    i = np.searchsorted(known, FINE_MODEL, side="right") - 1
    w = ((FINE_MODEL - known[i]) / (known[i + 1] - known[i])).astype(np.float32)
    simulate.SAFETY, before = FINE_SAFETY, simulate.SAFETY
    fine = {"model": q[..., i] * (1 - w) + q[..., i + 1] * w, "textbook": targets(p, "textbook", HORIZON)}
    simulate.SAFETY = before
    cost = {m: tuned_cost(cost_table(t, demand, price, groups, names), names)[1].sum() for m, t in fine.items()}
    return pd.DataFrame([dict(cost_textbook=cost["textbook"], cost_model=cost["model"], saving_vs_textbook=cost["textbook"] - cost["model"])])


if __name__ == "__main__":
    p = load()
    groups, names = store_groups(p)
    np.save(BUILD / f"model_early_h{HORIZON}.npy", run(p, EARLY, HORIZON, TRAIN_ROWS, train_weeks=TRAIN_WEEKS)[0])
    d = pd.DataFrame([main_year(), year_before(p, groups, names)])
    d = d.round({"model_error": 4, "average_error": 4, **{c: 0 for c in d.columns[1:8]}})
    d.to_csv(RESULTS / "second_year.csv", index=False)
    print(d.T.to_string())
    fine = finer_steps(p, groups, names).round()
    fine.to_csv(RESULTS / "finer_steps.csv", index=False)
    print(fine.to_string())
