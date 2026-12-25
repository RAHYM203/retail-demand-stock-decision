"""Replay two years of weekly orders for every product, ordering rule, safety setting and waste rate.

Every rule works the same way: at the end of each week, order enough to bring stock on the shelf plus stock on the way
up to a target. Rules differ only in how the target is set. Recorded sales stand in for demand. Unmet demand is lost.
Money is stored at shelf-price value; src/decide.py turns it into cost.
"""
import multiprocessing
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from forecast import QUANTILES
from panel import BUILD, HORIZONS, LAST_WEEK, TEST, TUNE, _mean, eligible, load

METHODS = ("cover", "textbook", "model")
WASTE = np.array([0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.1, 0.15, 0.2, 0.3])      # share of leftover stock thrown away each week
COVER = np.array([-1, -0.5, 0, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5, 6, 8])          # extra weeks of average sales on top of the weeks an order covers
SAFETY = np.array([-1, -0.5, 0, 0.5, 0.85, 1.28, 1.65, 2, 2.33, 2.6, 3, 3.5, 4])   # standard deviations of safety stock
WINDOWS = {"cover": (4, None), "textbook": (4, 52)}         # weeks for the average and the spread, chosen in src/baselines.py
MODEL = ("20%", "35%", "50%", "70%", "80%", "90%", "95%", "97.5%", "99%", "99.5%", "99.5% +1/4", "99.5% +1/2", "99.5% +1")
METRICS = ("demand", "lost", "left", "wasted", "demand_units", "lost_units", "left_units", "wasted_units")
YEARS = list(TUNE) + list(TEST)


def targets(p, method, horizon, level_weeks=None, spread_weeks=None):
    """Order-up-to level, shape (weeks, products, settings)."""
    if method == "model":
        q = np.concatenate([np.load(BUILD / f"model_{y}_h{horizon}.npy") for y in ("tune", "test")])
        spread = q[..., -1] - q[..., QUANTILES.index(0.5)]
        return np.concatenate([q] + [(q[..., -1] + m * spread)[..., None] for m in (0.25, 0.5, 1)], axis=2)
    if level_weeks is None:
        level_weeks, spread_weeks = WINDOWS[method]
    out = []
    for week in YEARS:
        u = p["units"][:, :week - 1]
        level = _mean(u[:, -level_weeks:])
        if method == "cover":
            s = level[:, None] * (horizon + COVER)
        else:
            with np.errstate(all="ignore"):
                past = u[:, -spread_weeks:]
                n = np.maximum(np.isfinite(past).sum(1), 2)
                sd = np.sqrt(np.nansum((past - _mean(past)[:, None]) ** 2, axis=1) / (n - 1))
            s = level[:, None] * horizon + SAFETY * (np.sqrt(horizon) * sd)[:, None]
        s[~eligible(p, week - 1)] = np.nan
        out.append(s.astype(np.float32))
    return np.stack(out)


def replay(target, demand, price, lead, waste, groups, n_groups, by_product=False):
    """Simulate one rule and setting. target is (weeks, products); demand and price match it.

    Returns totals with shape (weeks, groups, waste rates, metrics), or product totals over the test year.
    """
    weeks, n = target.shape
    on_hand = np.zeros((n, len(waste)), np.float32)
    on_way = np.zeros_like(on_hand)
    started = np.zeros(n, bool)
    luck = np.random.default_rng(11)             # same draws for every rule, so differences come from the rule
    ids = (groups[:, None] * len(waste) + np.arange(len(waste))).ravel()
    out = np.zeros((weeks, n if by_product else n_groups, len(waste), len(METRICS)))
    for i in range(weeks):
        ok = np.isfinite(target[i])
        goal = np.where(ok, np.rint(np.nan_to_num(target[i])), 0)[:, None]
        new = ok & ~started
        on_hand[new] = goal[new]
        started |= ok
        order = np.maximum(goal - on_hand - on_way, 0)
        if lead:
            on_hand += on_way
            on_way = order
        else:
            on_hand += order
        d = np.where(ok, demand[i], 0)[:, None]
        sold = np.minimum(on_hand, d)
        rest = on_hand - sold
        thrown = np.floor(rest * waste + luck.random((n, 1), np.float32))     # whole units, right on average
        on_hand = rest - thrown
        lost = d - sold
        pr = np.where(ok, price[i], 0)[:, None]
        full = np.broadcast_to(d, rest.shape)
        for j, m in enumerate((full * pr, lost * pr, on_hand * pr, thrown * pr, full, lost, on_hand, thrown)):
            if by_product:
                out[i, :, :, j] = m
            else:
                out[i, :, :, j] = np.bincount(ids, m.ravel(), n_groups * len(waste)).reshape(n_groups, -1)
    return out


def inputs(p, filled=False):
    demand = p["units"][:, YEARS[0] - 1:LAST_WEEK].T.copy()
    price = p["price"][:, YEARS[0] - 1:LAST_WEEK].T
    if filled:
        import duckdb
        m = duckdb.sql(f"SELECT * FROM '{BUILD}/missed_units.parquet'").df()
        k = p["keys"].reset_index().merge(m, on=["item_id", "store_id"])
        k = k[(k.week_no >= YEARS[0]) & (k.week_no <= LAST_WEEK)]
        np.add.at(demand, (k.week_no.to_numpy() - YEARS[0], k["index"].to_numpy()), np.rint(k.missed_units.to_numpy()))
    return demand, price


def store_groups(p):
    g = p["keys"].groupby(["dept_id", "store_id"])
    return g.ngroup().to_numpy(), g.size().reset_index()[["dept_id", "store_id"]]


def simulate(job):
    """All settings of one rule: array of setting, week, department-store, waste rate, metric."""
    horizon, filled, method = job
    demand, price = inputs(P, filled)
    target = targets(P, method, horizon)
    waste = WASTE[:1] if filled else WASTE
    return np.stack([replay(target[..., k], demand, price, horizon - 1, waste, GROUPS, len(NAMES))
                     for k in range(target.shape[2])]).astype(np.float32)


if __name__ == "__main__":
    P = load()
    GROUPS, NAMES = store_groups(P)
    NAMES.to_csv(BUILD / "groups.csv", index=False)
    runs = {"h1": (1, False), "h2": (2, False), "filled": (2, True)}
    jobs = [(*run, method) for run in runs.values() for method in METHODS]
    with ProcessPoolExecutor(4, multiprocessing.get_context("fork")) as pool:      # workers share the data loaded above
        done = list(pool.map(simulate, jobs))
    for i, tag in enumerate(runs):
        # method, setting, week, department-store, waste rate, metric
        np.save(BUILD / f"sim_{tag}.npy", np.stack(done[i * len(METHODS):(i + 1) * len(METHODS)]))
        print("simulated", tag)
