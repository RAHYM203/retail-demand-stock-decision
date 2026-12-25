"""Replay the test year product by product with the chosen settings, then find in SQL where the model earns its saving."""
import os

import duckdb
import numpy as np
import pandas as pd

from decide import BASE, Sim, unit_costs
from panel import BUILD, ROOT, TUNE, load
from simulate import METRICS, inputs, replay, targets

RULES = {"textbook": 1, "model": 2}

if __name__ == "__main__":
    p = load()
    demand, price = inputs(p)
    sim = Sim("h2")
    best = sim.best(0, **BASE)                                   # method, department
    dept = p["keys"].dept_id.map({d: i for i, d in enumerate(sim.depts)}).to_numpy()
    miss, keep, _ = unit_costs(**BASE)
    parts = []
    for rule, m in RULES.items():
        target = np.take_along_axis(targets(p, rule, 2), best[m][dept][None, :, None], axis=2)[..., 0]
        x = replay(target, demand, price, 1, np.zeros(1), dept, len(sim.depts), by_product=True)[len(TUNE):, :, 0].sum(0)
        parts.append(p["keys"][["item_id", "store_id", "dept_id"]].assign(
            rule=rule, cost_missed=x[:, METRICS.index("lost")] * miss, cost_holding=x[:, METRICS.index("left")] * keep))
    pd.concat(parts).to_parquet(BUILD / "product_costs.parquet", index=False)
    os.chdir(ROOT)
    with duckdb.connect("data/build/m5.duckdb") as con:
        con.execute("SET enable_progress_bar = false")
        con.execute((ROOT / "sql/analysis/where_the_saving_is.sql").read_text(encoding="utf-8"))
    for name in ("saving_by_class", "saving_by_rank"):
        print(pd.read_csv(ROOT / "results" / f"{name}.csv").to_string())
