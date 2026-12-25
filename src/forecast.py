"""Train quantile models and save the forecast behind every weekly order in the tuning and test years.

Each year is predicted by a model that saw only earlier weeks.
Usage: python3 src/forecast.py [fraction of training rows]
"""
import sys
import time

import lightgbm as lgb
import numpy as np

from panel import BUILD, TEST, TUNE, demand_ahead, eligible, features, load

QUANTILES = (0.2, 0.35, 0.5, 0.7, 0.8, 0.9, 0.95, 0.975, 0.99, 0.995)
PARAMS = dict(objective="quantile", learning_rate=0.08, num_leaves=63, min_data_in_leaf=200, feature_fraction=0.7,
              bagging_fraction=0.7, bagging_freq=1, max_bin=127, num_threads=4, seed=7, verbose=-1,
              deterministic=True, force_row_wise=True)
TREES, TRAIN_WEEKS, TRAIN_ROWS = 180, 104, 900_000


def training_set(p, last_week, horizon, rows, use_price=True, weeks=TRAIN_WEEKS):
    """Orders from the `weeks` weeks (two years) before last_week whose demand was fully known by last_week."""
    rng = np.random.default_rng(7)
    X, y, w = [], [], []
    origins = range(last_week - horizon - weeks + 1, last_week - horizon + 1)
    for t in origins:
        ok = np.flatnonzero(eligible(p, t))
        ok = np.sort(rng.choice(ok, min(len(ok), rows // weeks), replace=False))
        f, names, scale = features(p, t, horizon, use_price)
        X.append(f[ok]); y.append(demand_ahead(p, t, horizon)[ok] / scale[ok]); w.append(scale[ok])
    return np.vstack(X), np.concatenate(y), np.concatenate(w), names


def run(p, year, horizon, rows, quantiles=QUANTILES, use_price=True, train_weeks=TRAIN_WEEKS):
    """Return forecasts with shape (weeks, products, quantiles). Entry i is the order for week year[i] onwards."""
    X, y, w, names = training_set(p, year[0] - 1, horizon, rows, use_price, train_weeks)
    data = lgb.Dataset(X, y, weight=w, feature_name=names, categorical_feature=["dept", "store"], params=PARAMS, free_raw_data=False)
    models = [lgb.train({**PARAMS, "alpha": q}, data, TREES) for q in quantiles]
    out = []
    for first in year:
        t = first - 1                                  # order placed at the end of the week before
        if t + horizon > p["units"].shape[1]:          # this order would arrive after the last week, so it is never used
            out.append(out[-1]); continue
        f, _, scale = features(p, t, horizon, use_price)
        q = np.column_stack([m.predict(f) for m in models]) * scale[:, None]
        q = np.maximum.accumulate(np.maximum(q, 0), axis=1)
        q[~eligible(p, t)] = np.nan
        out.append(q.astype(np.float32))
    return np.stack(out), models, names


if __name__ == "__main__":
    rows = int(TRAIN_ROWS * (float(sys.argv[1]) if len(sys.argv) > 1 else 1))
    p = load()
    for horizon in (1, 2):
        for name, year in (("tune", TUNE), ("test", TEST)):
            start = time.time()
            q, models, names = run(p, year, horizon, rows)
            np.save(BUILD / f"model_{name}_h{horizon}.npy", q)
            print(name, "horizon", horizon, round(time.time() - start), "s", flush=True)
            if name == "test" and horizon == 2:
                gain = models[QUANTILES.index(0.5)].feature_importance("gain")
                with open(BUILD.parents[1] / "results" / "feature_importance.csv", "w") as f:
                    f.write("feature,share_of_gain\n")
                    f.writelines(f"{n},{g / gain.sum():.4f}\n" for g, n in sorted(zip(gain, names), reverse=True))
    q, _, _ = run(p, TEST, 2, rows, quantiles=(0.5,), use_price=False)
    np.save(BUILD / "model_noprice_test_h2.npy", q)
