# How much stock should a Walmart store order?

A store that orders too little loses sales. A store that orders too much pays to store the extra, or throws it away. I used five years of real sales from ten Walmart stores (30,490 product-store pairs, 59 million daily rows) to find out where the balance is. I forecast demand, replayed a year of weekly orders and put a dollar cost on each mistake. It is built with SQL (DuckDB), Python and LightGBM.

| Question | What I found |
|---|---|
| How much should a store order? | For products that keep, enough to cover demand 95% of the time. That costs $371K a year in the simulation. Ordering only the expected demand costs $941K |
| When does that change? | When leftovers spoil. At 5% a week, the cheapest targets are 50% to 70%, so little or no extra stock |
| Is a forecast model worth it? | A little. It saves $29K a year compared with a good simple rule, on sales of $44.9 million. In the year before it saved $22K |
| What helps more? | The simple rule itself saves $65K, and faster delivery saves $134K |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/cost_by_target_dark.png">
  <img alt="Yearly cost by stock target. If nothing spoils, the 95% target is cheapest at $371K. If 5% of leftovers spoil each week, the 50% target is cheapest at $1.64M" src="docs/img/cost_by_target.png">
</picture>

The sales and prices are real. The data has **no stock levels, margins or storage costs**, so I took the costs from published sources and simulated every dollar amount. Walmart did not save this money.

The [one-page memo](docs/executive_memo.md) ([PDF](docs/executive_memo.pdf)) is written for a store manager, and the details are in the [findings](docs/findings.md). To try other margins or spoilage rates, download the repository and open `site/index.html`.

![Dashboard](docs/img/dashboard.png)

## Why 95%?

One missed sale costs as much as storing a spare unit for 27 weeks, so some extra stock pays for itself. Past a point it stops: a 99.5% target costs $504K. The standard stock formula gives almost the same answer as my simulation, 96%.

## Is the forecast model worth it?

I compared LightGBM with two rules that a store could run in a spreadsheet. The first keeps a fixed number of weeks of stock. The second looks at how much each product's sales varied in the past and sets the safety stock from that. Moving from the first to the second saves $65K a year. LightGBM saves another $29K (between $26K and $32K if I allow for normal week-to-week variation). It does better in 5 of 7 departments, and the top 20% of products in each store bring in 65% of what it saves.

I'm not sure about that $29K. About 10% of the product-days on sale are in long runs of zeros that are unusual for the product. If the shelves were empty on those days, the model learned the wrong demand and would cost $8K more than the simple rule. Checking this needs stock records, which are not in the data.

Faster delivery saves more than the forecast does. If orders arrive before the next week starts instead of a week later, the cost drops by $134K. Extra transport cost is not included in that.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/value_of_forecast_dark.png">
  <img alt="Yearly cost by rule: fixed weeks $467K, safety stock $401K, forecast model $372K, model with faster delivery $238K" src="docs/img/value_of_forecast.png">
</picture>

## How I did it

1. **Clean.** The SQL in [sql/](sql) loads the daily sales, removes 12.3 million rows from before the products went on sale, and adds up the rest into 277 full weeks.
2. **Forecast.** LightGBM predicts a range of demand for the two weeks that each order has to cover. Its middle forecast is wrong by 29% of units, compared with 33% for the average of the last four weeks.
3. **Simulate.** Every product gets one order a week. Unsold stock stays on the shelf, a share of it can spoil, and demand that can't be met is lost.
4. **Compare.** All three rules choose their settings on one year and are judged on the next. The chosen targets met 98% of demand. That is more than 95% because a week that runs short still sells most of what customers want.

I assumed a margin of 24.6% (Walmart annual report), storage at 25% of the stock value a year, and that 40% of missed sales are really lost (Gruen and others, 2002). The other values I tested are in [metrics.md](docs/metrics.md). Problems in the data are described in [data_quality.md](docs/data_quality.md) and my main choices in [decisions.md](docs/decisions.md).

## Limits

- All departments have the same margin and storage cost here. I also gave each department its own random costs, 5,000 times, and the order of the savings never changed for products that keep.
- Product names are hidden, so I can't tell which foods are fresh.
- I used sales as demand. Real demand is higher whenever a shelf was empty.
- Pack sizes, minimum orders and shelf space are left out.
- The data ends in May 2016 and covers only part of what these stores sell.

## Run it yourself

Python 3.13. The download is 325 MB and the run takes about 30 minutes on 4 cores with 16 GB of memory, nearly all of it model training.

```
pip install -r requirements.txt
python src/run_all.py                      # download, build, train, simulate, test
python -m http.server 8000 -d site         # dashboard at http://localhost:8000
```

Every number above is saved in [results/](results), and the tests check that the documents match it. Without the downloaded data, `python -m pytest` runs the 17 checks that need only the saved results and skips the other 9.

## Source

M5 competition data from Walmart, published by the University of Nicosia ([M5 repository](https://github.com/Mcompetitions/M5-methods)) and described in Makridakis, Spiliotis and Assimakopoulos (2022), *International Journal of Forecasting* 38(4). I found no explicit licence with the files, so they are not included here. Check the terms before any commercial use.

## License

[MIT](LICENSE) for the code and text of this project. It does not cover Walmart's M5 data.
