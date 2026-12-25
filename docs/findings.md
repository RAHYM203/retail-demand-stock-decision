# Findings

Amounts are simulated costs for the test year (52 weeks to 20 May 2016), 10 stores and $44.9 million of sales. The base case assumes a 24.6% margin, storage at 25% of stock value a year, 40% of missed sales really lost, and delivery one week after ordering.

## 1. For products that keep, too little stock costs more
On a $10 product a missed sale costs $0.98, and a spare unit costs $0.036 a week to store. One missed sale therefore equals 27 weeks of storage, or 68 weeks if every missed sale is really lost.

| Target | 50% (no safety stock) | 95% | 99.5% |
|---|---|---|---|
| Yearly cost | $941K | $371K | $504K |

95% is the cheapest target in six of seven departments. In HOUSEHOLD_2 it is 90%. If every missed sale is lost, it moves to 97.5% everywhere. I trust the direction more than the exact target, which shifts with the cost assumptions.

Source: `results/unit_costs.csv`, `results/cost_curve.csv`, `results/stock_plan.csv`

## 2. Spoilage reverses the advice
One spoiled unit costs as much as 7.7 missed sales, or 3.1 if every missed sale is lost. When 2% of leftovers spoil each week, the best target falls to 70% or 80%. At 4% it is 50% (no safety stock) in five of seven departments, and at 5% in all of them. If every missed sale is lost, this happens between 10% and 15%.

Where it turns depends on margins that the data does not have. For scale, US supermarkets lost 11.6% to 12.7% of the fresh fruit, vegetables and meat supplied to them in 2011-12 ([USDA](https://ers.usda.gov/webdocs/publications/44100/59691_eib155_summary.pdf?v=4173.8)). That is a share of supply and my rates are a share of weekly leftovers, so the two can't be compared directly.

Source: `results/stock_plan.csv`

## 3. A tuned simple rule gets most of the gain
Holding a fixed number of weeks costs $467K. Safety stock from past variation costs $401K, which is $65K less. The model costs $372K. (This is not exactly the $371K above because here each department uses its own best target.)

So the model saves $29K against the variation rule, with a 95% range of $26K to $32K, or $0.65 per $1,000 of sales. It is cheaper in all 10 stores but only 5 of 7 departments. HOBBIES_2 and HOUSEHOLD_2 sell the slowest and do slightly better with the simple rule. The range covers week-to-week variation in one year. It says nothing about wrong cost assumptions.

I tried 18 versions of the simple rules on the tuning year and kept the best of each type. Without this step (8-week average, 26 weeks of variation) the variation rule costs $6K more and the model looks better than it is.

The forecast error is 29% of units, against 33% for the average of the last four weeks. It is lower on all 51 order dates, although their two-week windows overlap, so these are not 51 separate tests. Without prices the error is 29.4% instead of 29.2%. The 95% forecast covered demand 95.0% of the time. The middle forecast is about 6% low in total units, because for slow sellers the middle value lies below the average.

Source: `results/simple_rules.csv`, `results/forecast_value.csv`, `results/forecast_accuracy.csv`, `results/forecast_calibration.csv`

![Forecast error by department](img/accuracy_by_department.png)

## 4. The model earns its saving on a few products
I ranked products by their sales in the year before the test year, so a store could make the same list in advance. The top 20% bring in 65% of the saving, and the top half 86%. Slow sellers add almost nothing, so they can stay on the simple rule.

Best sellers that still have weeks without a sale are 13% of the pairs and bring in 48% of the saving. These gaps are also where finding 5 applies, so this result needs the same caution.

Source: `results/saving_by_class.csv`, `results/saving_by_rank.csv`, `sql/analysis/where_the_saving_is.sql`

## 5. The gaps in sales could cancel the model's advantage
I found 41,683 runs of zero-sales days that are very unlikely given what the product sold just before. They cover 10% of product-days on sale over two years. Half last 29 days or more, so many are probably withdrawn or seasonal products.

If all of them were missed demand, the model would cost $8K more than the simple rule and win in only 2 of 7 departments, because it learned the gaps as low demand. The data can't show how many were empty shelves. Stock records would.

Source: `results/suspected_stockouts.csv`, `sql/04_suspected_stockouts.sql`

## 6. Shorter delivery saves more than a better forecast
If orders arrive before the next week starts, stock has to cover one week instead of two, and the model's cost falls from $372K to $238K. The difference of $134K is $257 per store per week. Faster delivery pays only if it costs less than that. I compared two delivery times and nothing between them.

For products that keep, delivery saved the most in all six cost cases, then the variation rule, then the model. Once 2% or more spoils, the model is worth more than the variation rule, which has little safety stock left to adjust.

Source: `results/value_by_step.csv`

## Where not to use these results
Above 10% weekly spoilage the simulation says to stock very little. Such products need daily delivery and their own margins, so weekly ordering does not describe them.
