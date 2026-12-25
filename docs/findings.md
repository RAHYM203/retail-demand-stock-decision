# Findings

All amounts are simulated costs for the test year (52 weeks to 20 May 2016) in 10 stores with $44.9 million of sales. Unless I say otherwise, the margin is 24.6%, storage costs 25% of the stock value a year, 40% of missed sales are really lost, and delivery comes one week after ordering.

## 1. Products that keep

On a $10 product a missed sale costs $0.98 and a spare unit costs $0.036 a week to store. One missed sale is therefore worth 27 weeks of storage, or 68 weeks if every missed sale is really lost.

| Target | 50% (no safety stock) | 95% | 99.5% |
|---|---|---|---|
| Yearly cost | $941K | $371K | $504K |

95% is the cheapest target in six of seven departments. In HOUSEHOLD_2 it is 90%. If every missed sale is lost, the best target moves to 97.5% in all of them, so the exact number depends on the cost assumptions. Targets from 95% to 97.5% cost within 5% of the lowest, so being slightly off does not matter much.

To check the simulation, I compared it with the standard newsvendor formula: the cost of a missed sale divided by the cost of a missed sale plus the cost of a spare unit. That gives 96%. On invented demand, where I know the true answer, the simulated best target agrees with the formula as long as unmet demand waits for the next delivery. In a shop the sale is lost, which leaves more stock for the following week, and then the best target comes out lower than the formula (`formula_check.csv`).

The other files are `unit_costs.csv`, `cost_curve.csv` and `stock_plan.csv` in [results/](../results).

## 2. Products that spoil

One spoiled unit costs as much as 7.7 missed sales (3.1 if every missed sale is lost). When 2% of leftovers spoil each week, the best target is already down to 70% or 80%. At 4% it is 50%, meaning no safety stock, in five of seven departments, and at 5% in all of them. If every missed sale is lost, this happens between 10% and 15%.

This is a gradual change, not a sharp line. At 5% spoilage the cost curve is nearly flat: any target from 50% to 70% is within 5% of the lowest cost, and 70% costs only 3% more than 50%. The formula gives 70% there. The safe conclusion is that a 95% target is far too high once stock spoils at this rate, and that little or no safety stock is enough.

I don't know the real spoilage. For comparison, US supermarkets lost 11.6% to 12.7% of the fresh fruit, vegetables and meat supplied to them in 2011-12 ([USDA](https://ers.usda.gov/webdocs/publications/44100/59691_eib155_summary.pdf?v=4173.8)). That is a share of supply, while my rates are a share of weekly leftovers, so the two can't be compared directly.

## 3. The model and the simple rules

Holding a fixed number of weeks of stock costs $467K. Setting safety stock from past variation costs $401K, which is $65K less. The model costs $372K. (This differs a little from the $371K above because here each department uses its own best target.)

The model saves $29K compared with the variation rule, with a 95% range of $26K to $32K. That is $0.65 per $1,000 of sales. It is cheaper in all 10 stores but in only 5 of 7 departments: HOBBIES_2 and HOUSEHOLD_2 sell the slowest and do slightly better with the simple rule. The range only covers week-to-week variation in one year. It leaves out differences between years and wrong cost assumptions.

**The year before.** I repeated the comparison one year earlier, choosing the settings on weeks 122 to 173 and measuring on weeks 174 to 225. Sales were $39.0 million.

| | Fixed weeks | Past variation | Model | Model saves |
|---|---|---|---|---|
| Main test year | $467K | $401K | $372K | $29K ($26K to $32K) |
| Year before | $445K | $385K | $363K | $22K ($19K to $25K) |

The order of the three rules is the same, 95% is again the cheapest single target, and the model wins in all 10 stores and 6 of 7 departments. The two ranges do not overlap, so the saving differs from year to year by more than either range suggests. For another year I would expect roughly $19K to $32K, not exactly $29K. The model that chose the earlier year's settings had only 60 weeks to train on (`second_year.csv`).

I tried 18 versions of the simple rules on the tuning year and kept the best of each type (`simple_rules.csv`). My first version of the variation rule, with an 8-week average and 26 weeks of variation, costs $6K more and made the model look better than it is.

The forecast error is 29% of units, against 33% for the average of the last four weeks. The model was better on all 51 order dates, but the two-week windows overlap, so I would not count them as 51 separate tests. Without prices the error is 29.4% instead of 29.2%. The 95% forecast covered demand 95.0% of the time. In total units the middle forecast is about 6% too low, because for slow sellers the middle value is below the average.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="img/accuracy_by_department_dark.png">
  <img alt="Forecast error by department, model against the average of the last four weeks" src="img/accuracy_by_department.png">
</picture>

**Different costs in each department.** The base case uses one margin and one storage cost for all seven departments, which can't be true in a real store. So I drew random costs for each department separately, 5,000 times: a margin of 15% to 35%, storage at 15% to 40% a year, and 40% to 100% of missed sales lost. The model beat the simple rule every time, and the saving was between $24K and $41K in 95% of the draws. It is higher than in the base case because more missed sales count as lost. The order of the three savings (delivery, variation rule, model) never changed, and the cheapest target was between 90% and 99% in more than 99% of cases. This covers products that keep, and it does not solve the problem of the sales gaps in section 5 (`cost_mix.csv`, `cost_mix_targets.csv`).

## 4. Products that benefit most

I ranked products by their sales in the year before the test year, which a store could also do in advance. The top 20% bring in 65% of the saving and the top half 86%. For the slow sellers the model adds almost nothing.

Best sellers that still have weeks without a sale are 13% of the pairs and bring in 48% of the saving. These are also the products affected by the gaps in the next section. The query is [product_saving.sql](../sql/analysis/product_saving.sql).

## 5. Gaps in the sales

I found 41,683 runs of days with no sales that are very unlikely given what the product sold just before. They cover 10% of product-days on sale over two years. Half of them last 29 days or more, so many are probably withdrawn or seasonal products.

If all of them were empty shelves, the model would cost $8K more than the simple rule and would win in only 2 of 7 departments, because it learned the gaps as low demand. I can't tell from this data how many were. The search is in [04_suspected_stockouts.sql](../sql/04_suspected_stockouts.sql).

## 6. Delivery time

If orders arrive before the next week starts, the stock has to cover one week instead of two, and the model's cost falls from $372K to $238K. The difference is $134K, or $257 per store per week, so faster delivery is worth paying for only below that price. With the simple variation rule the difference is almost the same, $136K, so it does not depend on having the model. I tested just these two delivery times.

For products that keep, delivery saved the most in all six cost cases, then the variation rule, then the model. Once 2% or more spoils, the model saves more than the variation rule does (`value_by_step.csv`).

## Limits

Above 10% weekly spoilage the simulation says to stock very little. Those products need daily delivery and their own margins, which a weekly order doesn't describe. The other limits are in the [README](../README.md#limits).
