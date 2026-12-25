"""Score the forecasts on the test year, against simple rules a store could use."""
import numpy as np
import pandas as pd

from forecast import QUANTILES
from panel import BUILD, RESULTS, TEST, _mean, demand_ahead, eligible, load

H = 2
ORDER_DATES = [w - 1 for w in TEST if w - 1 + H <= 277]


def wape(y, f):
    return np.abs(y - f).sum() / y.sum()


def pinball(y, f, q):
    return np.maximum(q * (y - f), (q - 1) * (y - f)).sum() / y.sum()


if __name__ == "__main__":
    p = load()
    dept = p["keys"].dept_id.to_numpy()
    model, noprice = (np.load(BUILD / f"{f}_test_h2.npy") for f in ("model", "model_noprice"))
    parts = []
    for i, t in enumerate(ORDER_DATES):
        u = p["units"][:, :t]
        ok = eligible(p, t)
        level = _mean(u[:, -8:])
        recent = _mean(u[:, -4:])
        year_ago = _mean(u[:, [t - 52, t - 51]])
        parts.append(pd.DataFrame({
            "t": t, "dept": dept, "actual": demand_ahead(p, t, H), "level": level,
            "Average of last 4 weeks": recent * H, "Average of last 8 weeks": level * H,
            "Same weeks last year": np.where(np.isfinite(year_ago), year_ago, level) * H,
            "Forecast model": model[i, :, QUANTILES.index(0.5)], "Forecast model without prices": noprice[i, :, 0],
            **{f"q{q}": model[i, :, j] for j, q in enumerate(QUANTILES)},
        })[ok])
    d = pd.concat(parts, ignore_index=True)
    methods = ["Average of last 4 weeks", "Average of last 8 weeks", "Same weeks last year", "Forecast model", "Forecast model without prices"]
    num = d.columns[2:]
    d[num] = d[num].astype(float)
    d["speed"] = pd.cut(d.level, [-1, 1, 5, 20, 1e9], labels=["under 1 a week", "1 to 5 a week", "5 to 20 a week", "over 20 a week"])
    rows = []
    for kind, groups in (("all", [("all", d)]), ("department", d.groupby("dept")), ("sales speed", d.groupby("speed", observed=True))):
        for name, g in groups:
            for m in methods:
                rows.append(dict(cut=kind, group=name, method=m, forecasts=len(g), units=g.actual.sum(),
                                 weighted_error=round(wape(g.actual, g[m]), 4), bias=round((g[m] - g.actual).sum() / g.actual.sum(), 4)))
    pd.DataFrame(rows).to_csv(RESULTS / "forecast_accuracy.csv", index=False)

    cal = []
    for name, g in [("ALL", d)] + list(d.groupby("dept")):
        for q in QUANTILES:
            f = g[f"q{q}"]
            cal.append(dict(dept=name, target=q, demand_at_or_below=round((g.actual <= np.rint(f)).mean(), 4),
                            pinball=round(pinball(g.actual, f, q), 4)))
    pd.DataFrame(cal).to_csv(RESULTS / "forecast_calibration.csv", index=False)

    # error by order date: is the model better every week, or only on average?
    by_week = d.groupby("t").apply(lambda g: pd.Series({m: wape(g.actual, g[m]) for m in methods}), include_groups=False)
    by_week.index = [p["weeks"].week_start.iloc[t].date() for t in by_week.index]
    by_week.round(4).to_csv(RESULTS / "forecast_error_by_week.csv", index_label="first_week_covered")
    print(pd.DataFrame(rows).query("cut=='all'").to_string(), "\norder dates on which the model beats the 4-week average:",
          (by_week["Forecast model"] < by_week[methods[0]]).sum(), "of", len(by_week))
