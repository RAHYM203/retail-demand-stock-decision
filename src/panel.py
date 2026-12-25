"""Weekly panel as matrices (one row per product-store, one column per week) and features by order date."""
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "data" / "build"
RESULTS = ROOT / "results"

LAST_WEEK = 277                      # last complete week of sales
TEST = range(226, 278)               # year used for the published results
TUNE = range(174, 226)               # year before it, used to choose safety stock
MIN_HISTORY = 8                      # weeks on sale before a product enters the comparison
HORIZONS = {1: "delivery before next week", 2: "delivery one week later"}


def load():
    """Return a dict of matrices. Week w is column w - 1. Units are NaN before a product is on sale."""
    con = duckdb.connect()
    df = con.sql(f"SELECT * FROM '{BUILD}/weekly.parquet' WHERE week_no <= {LAST_WEEK}").df()
    keys = df[["item_id", "dept_id", "cat_id", "store_id", "state_id"]].drop_duplicates(ignore_index=True)
    row = df.item_id.ne(df.item_id.shift()) | df.store_id.ne(df.store_id.shift())
    row = row.cumsum().to_numpy() - 1
    assert len(keys) == row[-1] + 1
    units = np.full((len(keys), LAST_WEEK), np.nan, np.float32)
    price = units.copy()
    units[row, df.week_no - 1] = df.units
    price[row, df.week_no - 1] = df.price
    weeks = con.sql(f"SELECT * FROM '{BUILD}/weeks.parquet' ORDER BY week_no").df()
    return dict(keys=keys, units=units, price=price, weeks=weeks)


def _mean(a, axis=1):
    n = np.isfinite(a).sum(axis)
    return np.where(n > 0, np.nansum(a, axis) / np.maximum(n, 1), np.nan)


def features(p, t, horizon, use_price=True):
    """Features for an order placed at the end of week t, covering weeks t+1 .. t+horizon.

    Sales come only from weeks up to t. From the weeks ahead it uses the calendar and the planned price,
    which a retailer sets itself. Unit features are divided by the product's own recent level.
    """
    u, k = p["units"][:, :t], p["keys"]
    target_weeks = np.arange(t, t + horizon)          # column indexes of the weeks ahead
    m4, m8, m13, m26, m52 = (_mean(u[:, -n:]) for n in (4, 8, 13, 26, 52))
    scale = (m8 + m26) / 2 + 0.3
    f = {}
    for lag in range(4):
        f[f"lag{lag}"] = u[:, -1 - lag] / scale
    for name, m in dict(m4=m4, m13=m13, m26=m26, m52=m52).items():
        f[name] = m / scale
    with np.errstate(all="ignore"):
        filled = np.where(np.isfinite(u), u, m26[:, None])
    f["sd8"] = filled[:, -8:].std(1) / scale
    f["sd26"] = filled[:, -26:].std(1) / scale
    f["max13"] = filled[:, -13:].max(1) / scale
    f["zero13"] = (filled[:, -13:] == 0).mean(1)
    f["weeks_since_sale"] = np.argmax(np.c_[filled[:, ::-1][:, :26] > 0, np.ones(len(u), bool)], axis=1)
    f["weeks_on_sale"] = np.minimum(np.isfinite(u).sum(1), 104)
    f["last_year"] = _mean(u[:, target_weeks - 52]) / scale
    f["last_year_change"] = _mean(u[:, target_weeks - 52]) / (_mean(u[:, t - 60:t - 52]) + 0.3)
    f["log_level"] = np.log(scale)

    # department and store seasonality a year ago, and the same product in all stores
    group = k.groupby(["dept_id", "store_id"], sort=False).ngroup().to_numpy()
    total = lambda cols: np.bincount(group, np.nansum(u[:, cols], 1) / len(cols))
    f["dept_season"] = (total(target_weeks - 52) / total(np.arange(t - 60, t - 52)))[group]
    f["dept_trend"] = (total(np.arange(t - 4, t)) / total(np.arange(t - 13, t)))[group]
    item = k.groupby("item_id", sort=False).ngroup().to_numpy()
    itot = lambda cols: np.bincount(item, np.nansum(u[:, cols], 1) / len(cols))
    f["item_trend"] = ((itot(np.arange(t - 2, t)) + 0.3) / (itot(np.arange(t - 13, t)) + 0.3))[item]

    if use_price:
        pr = p["price"]
        ahead, usual = _mean(pr[:, target_weeks]), _mean(pr[:, t - 26:t])
        f["price"] = ahead
        f["price_vs_now"] = ahead / pr[:, t - 1]
        f["price_vs_usual"] = ahead / usual

    w = p["weeks"].iloc[target_weeks]
    f["snap_days"] = k.state_id.map({s: w[f"snap_{s}"].sum() for s in ("CA", "TX", "WI")}).to_numpy()
    for c in ("events", "christmas", "thanksgiving", "easter", "superbowl", "summer_holiday"):
        f[c] = np.full(len(k), w[c].sum())
    f["week_of_year"] = np.full(len(k), w.week_start.iloc[0].dayofyear // 7)
    f["dept"] = k.dept_id.astype("category").cat.codes.to_numpy()
    f["store"] = k.store_id.astype("category").cat.codes.to_numpy()
    return np.column_stack(list(f.values())).astype(np.float32), list(f), scale.astype(np.float32)


def eligible(p, t):
    """Products with enough history at the order date."""
    return np.isfinite(p["units"][:, :t]).sum(1) >= MIN_HISTORY


def demand_ahead(p, t, horizon):
    return p["units"][:, t:t + horizon].sum(1)
