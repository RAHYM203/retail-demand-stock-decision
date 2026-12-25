"""Check the simulator against the textbook newsvendor formula, on invented demand where the true distribution is known.

Best target = cost of too little / (cost of too little + cost of too much). The formula assumes that unmet demand waits for the
next delivery. In a shop it is lost, which leaves more stock for the next week, so the best target should come out a little lower.
The check runs both versions. The demand here is random and has nothing to do with Walmart.
"""
import numpy as np
import pandas as pd

from decide import BASE, unit_costs
from panel import RESULTS

LEVELS = np.array([0.3, 0.4, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975, 0.99])
WEEKS, PRODUCTS, MEAN = 400, 4000, 20


def best_target(demand, stock_levels, waste, waits):
    """Cheapest level when an order placed at the end of week t arrives a week after that."""
    miss, keep, throw = unit_costs(**BASE)
    cost = []
    for goal in stock_levels:
        shelf, coming, total = np.full(PRODUCTS, goal), np.zeros(PRODUCTS), 0.0
        for week, d in enumerate(demand):
            order = np.maximum(goal - shelf - coming, 0)
            shelf, coming = shelf + coming, order
            short = np.maximum(d - np.maximum(shelf, 0), 0)
            shelf = shelf - d if waits else np.maximum(shelf - d, 0)
            thrown = np.maximum(shelf, 0) * waste
            shelf = shelf - thrown
            if week >= 50:
                total += short.sum() * miss + np.maximum(shelf, 0).sum() * keep + thrown.sum() * throw
        cost.append(total)
    return LEVELS[int(np.argmin(cost))]


if __name__ == "__main__":
    rng = np.random.default_rng(5)
    draw = lambda size: rng.negative_binomial(3, 3 / (3 + MEAN), size).astype(float)
    levels = np.quantile(draw((400_000, 2)).sum(1), LEVELS)                # true two-week demand levels
    demand = draw((WEEKS, PRODUCTS))
    rows = []
    for waste in (0, 0.02, 0.05, 0.1):
        miss, keep, throw = unit_costs(**BASE)
        rows.append(dict(waste_rate=waste, formula=round(miss / (miss + keep * (1 - waste) + throw * waste), 3),
                         simulated_if_demand_waits=best_target(demand, levels, waste, True),
                         simulated_if_demand_is_lost=best_target(demand, levels, waste, False)))
    d = pd.DataFrame(rows)
    d.to_csv(RESULTS / "formula_check.csv", index=False)
    print(d.to_string())
