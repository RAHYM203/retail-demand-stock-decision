"""Checks on the data, the features, the simulation and the published numbers."""
import json
import re
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cost_mix import yearly_cost                        # noqa: E402
from decide import BASE, Sim, interval, unit_costs     # noqa: E402
from forecast import training_set                       # noqa: E402
from panel import LAST_WEEK, TEST, demand_ahead, features, load      # noqa: E402
from simulate import METRICS, WINDOWS, replay          # noqa: E402

M = {m: i for i, m in enumerate(METRICS)}


def needs_data():
    if not (ROOT / "data/build/m5.duckdb").exists():
        pytest.skip("needs data/build, run `python src/run_all.py` first")


@pytest.fixture(scope="session")
def con():
    needs_data()
    c = duckdb.connect(str(ROOT / "data/build/m5.duckdb"), read_only=True)
    c.execute("SET enable_progress_bar = false")
    return c


@pytest.fixture(scope="session")
def panel():
    needs_data()
    return load()


def one(con, sql):
    return con.execute(sql).fetchone()[0]


def test_weekly_key_is_unique(con):
    assert one(con, "SELECT count(*) - count(DISTINCT (item_id, store_id, week_no)) FROM weekly") == 0


def test_no_units_lost_between_daily_and_weekly(con):
    dropped = one(con, "SELECT sum(units) FROM daily WHERE week_id = 11617")
    assert one(con, "SELECT sum(units) FROM daily") - dropped == one(con, "SELECT sum(units) FROM weekly")


def test_all_products_and_stores_present(con):
    assert one(con, "SELECT count(DISTINCT (item_id, store_id)) FROM weekly") == 30490
    assert one(con, "SELECT max(week_no) FROM weekly") == LAST_WEEK


def test_weeks_have_seven_days(con):
    assert one(con, "SELECT count(*) FROM (SELECT week_id FROM calendar JOIN weeks USING (week_id) GROUP BY 1 HAVING count(*) <> 7)") == 0


def test_features_ignore_future_sales(panel):
    t = 230
    before = features(panel, t, 2)[0]
    changed = {**panel, "units": panel["units"].copy()}
    changed["units"][:, t:] = 999
    assert np.array_equal(before, features(changed, t, 2)[0], equal_nan=True)


def test_training_ignores_the_year_it_is_judged_on(panel):
    last = TEST[0] - 1
    changed = {**panel, "units": panel["units"].copy()}
    changed["units"][:, last:] = 999
    a, b = (training_set(x, last, 2, 104 * 50)[:3] for x in (panel, changed))
    assert all(np.array_equal(x, y, equal_nan=True) for x, y in zip(a, b))


def test_one_easter_week_a_year(con):
    assert one(con, "SELECT max(n) FROM (SELECT year(week_start), sum(easter) AS n FROM weeks GROUP BY 1)") == 1


def test_demand_ahead_covers_the_right_weeks(panel):
    i = 100
    assert demand_ahead(panel, 230, 2)[i] == panel["units"][i, 230] + panel["units"][i, 231]


def run(target, demand, lead, waste=0.0):
    t, d = (np.array(v, np.float32)[:, None] for v in (target, demand))
    return replay(t, d, np.ones_like(d), lead, np.array([waste]), np.zeros(1, int), 1)[:, 0, 0]


def test_simulation_by_hand_next_week_delivery():
    # Target 10. Week 1 starts with 10, sells 7, 3 left. Order 7 arrives a week later, so week 2 starts with 3 and loses 2.
    x = run([10, 10, 10], [7, 5, 4], lead=1)
    assert x[:, M["left"]].tolist() == [3, 0, 3]
    assert x[:, M["lost"]].tolist() == [0, 2, 0]


def test_simulation_by_hand_fast_delivery():
    x = run([10, 10, 10], [7, 12, 4], lead=0)
    assert x[:, M["left"]].tolist() == [3, 0, 6]
    assert x[:, M["lost"]].tolist() == [0, 2, 0]


@pytest.mark.parametrize("lead", [0, 1])
def test_simulation_matches_a_plain_loop(lead):
    rng = np.random.default_rng(5)
    target, demand = rng.integers(0, 15, (40, 30)), rng.poisson(5, (40, 30))
    left, lost = 0, 0
    for i in range(30):
        shelf, coming = target[0, i], 0
        for week in range(40):
            order = max(target[week, i] - shelf - coming, 0)
            arrived, coming = (coming, order) if lead else (order, 0)
            shelf += arrived
            sold = min(shelf, demand[week, i])
            shelf -= sold
            left, lost = left + shelf, lost + demand[week, i] - sold
    x = replay(target.astype(np.float32), demand.astype(np.float32), np.ones((40, 30), np.float32), lead, np.zeros(1), np.zeros(30, int), 1)
    assert (x[..., M["left"]].sum(), x[..., M["lost"]].sum()) == (left, lost)


def test_waste_removes_all_leftovers_at_full_rate():
    x = run([10, 10], [4, 4], lead=0, waste=1.0)
    assert x[:, M["wasted"]].tolist() == [6, 6] and x[:, M["left"]].sum() == 0


def test_stock_is_conserved():
    rng = np.random.default_rng(1)
    target, demand = rng.integers(5, 15, 60), rng.integers(0, 12, 60)
    x = run(target, demand, lead=0, waste=0.2)
    left = np.r_[target[0], x[:, M["left"]]]
    bought = np.maximum(target - left[:-1], 0)
    assert np.allclose(left[:-1] + bought - (demand - x[:, M["lost"]]) - x[:, M["wasted"]], left[1:])


def test_unit_costs_by_hand():
    miss, keep, waste = unit_costs(margin=0.25, holding=0.26, lost_share=0.4)
    assert (miss, keep, waste) == pytest.approx((0.10, 0.00375, 0.75))


def test_interval_contains_steady_total():
    lo, hi = interval(np.ones(52))
    assert lo == hi == 52


def test_costs_add_up():
    p = pd.read_csv(ROOT / "results/stock_plan.csv")
    assert np.allclose(p.cost_missed + p.cost_holding + p.cost_waste, p.cost, atol=0.01)
    assert p.fill_rate.between(0, 1).all()


def test_base_case_matches_department_plan():
    p = pd.read_csv(ROOT / "results/stock_plan.csv")
    v = pd.read_csv(ROOT / "results/forecast_value.csv").set_index("case").loc["Base case"]
    base = p[(p.lost_share == BASE["lost_share"]) & (p.waste_rate == 0)].groupby("method").cost.sum()
    for m in ("cover", "textbook", "model"):
        assert base[m] == pytest.approx(v[f"cost_{m}"], abs=1)


def test_simple_rules_use_the_windows_that_won_the_tuning_year():
    d = pd.read_csv(ROOT / "results/simple_rules.csv")
    best = d[d.chosen].set_index("rule")
    assert best.average_weeks["cover"] == WINDOWS["cover"][0]
    assert (best.average_weeks["textbook"], best.spread_weeks["textbook"]) == WINDOWS["textbook"]


def test_product_costs_add_up_to_the_base_case():
    v = pd.read_csv(ROOT / "results/forecast_value.csv").set_index("case").loc["Base case"]
    total = pd.read_csv(ROOT / "results/saving_by_class.csv").query("sales_class.isna()").iloc[0]
    assert total.variation_rule_cost == pytest.approx(v.cost_textbook, abs=2)
    assert total.model_cost == pytest.approx(v.cost_model, abs=2)


def test_dashboard_data_matches_results():
    text = (ROOT / "site/data.js").read_text(encoding="utf-8")
    d = json.loads(text[text.index("{"):text.rindex("}") + 1])
    assert d["base"] == BASE
    curve = pd.read_csv(ROOT / "results/cost_curve.csv")
    lost = np.array(d["test"]["h2"])[:, :, :, 0, 0].sum()              # waste rate 0, lost sales
    assert lost * unit_costs(**BASE)[0] == pytest.approx(curve[curve.waste_rate == 0].cost_missed.sum(), rel=1e-4)


def test_simulated_target_agrees_with_the_newsvendor_formula():
    d = pd.read_csv(ROOT / "results/formula_check.csv")
    assert np.allclose(d.formula, d.simulated_if_demand_waits, atol=0.06)
    assert (d.simulated_if_demand_is_lost <= d.simulated_if_demand_waits).all()


def test_second_year_table_repeats_the_base_case():
    d = pd.read_csv(ROOT / "results/second_year.csv").set_index("test_weeks").loc["226-277"]
    v = pd.read_csv(ROOT / "results/forecast_value.csv").set_index("case").loc["Base case"]
    assert d.saving_vs_textbook == pytest.approx(v.saving_vs_textbook, abs=1)


def test_department_costs_give_the_base_case_when_they_are_equal():
    needs_data()
    miss, keep, _ = unit_costs(**BASE)
    total = yearly_cost(Sim("h2"), np.full((1, 7), miss), np.full((1, 7), keep))[0].sum(2)[:, 0]
    v = pd.read_csv(ROOT / "results/forecast_value.csv").set_index("case").loc["Base case"]
    assert total == pytest.approx([v.cost_cover, v.cost_textbook, v.cost_model], rel=1e-6)


def test_numbers_in_text_come_from_results():
    facts = json.loads((ROOT / "results/headline.json").read_text(encoding="utf-8"))
    for name, keys in facts["quoted_in"].items():
        text = (ROOT / name).read_text(encoding="utf-8")
        for key in keys:
            assert facts["values"][key] in text, f"{key} = {facts['values'][key]} missing from {name}"


def test_no_stale_dollar_amounts_in_text():
    # every $...K amount in the documents must exist in headline.json
    known = set(json.loads((ROOT / "results/headline.json").read_text(encoding="utf-8"))["values"].values())
    for name in ("README.md", "site/index.html", "docs/executive_memo.md", "docs/findings.md", "docs/data_quality.md", "docs/decisions.md"):
        found = set(re.findall(r"\$\d+K", (ROOT / name).read_text(encoding="utf-8")))
        assert found <= known, f"{name}: {found - known}"
