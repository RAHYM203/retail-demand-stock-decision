# Too much stock or too little? Ordering for ten Walmart stores

A store manager orders once a week. Is it more expensive to order too much or too little, how much should they order, and is a forecasting model worth paying for?

I used five years of real Walmart sales (30,490 product-store pairs, 59 million daily rows) to forecast demand, replayed a year of weekly orders, and put a dollar cost on every missed sale and spare unit. It is built with SQL (DuckDB), Python and LightGBM.

For products that keep, running out costs more: one missed sale costs as much as storing a spare unit for 27 weeks. Order enough to cover demand 95% of the time: in the simulation that costs $371K a year, against $941K at a 50% target. Once 4% to 5% of leftover stock spoils each week, extra stock stops paying.

The forecasting model beats a well-tuned simple rule by $29K a year on $44.9 million of sales. That is a small gain, and it disappears if the long gaps in the sales records were empty shelves.

![Yearly cost by stock target](docs/img/cost_by_target.png)

[One-page memo](docs/executive_memo.md) ([PDF](docs/executive_memo.pdf)) · [Findings](docs/findings.md) · Dashboard: open `site/index.html` and move the spoilage slider

Sales and prices are real. The data has **no stock levels, margins or storage costs**, so every dollar figure comes from a simulation with costs I assumed. Walmart did not save this money.

![Dashboard](docs/img/dashboard.png)

## Results

Ordering only the expected demand costs $941K a year in missed sales and storage. Cover demand 95% of the time and that drops to $371K. Push on to 99.5% and it climbs back to $504K, because the extra stock costs more to keep than the sales it saves.

Most of the gain needs no machine learning. Setting safety stock from each product's own past variation, instead of a fixed number of weeks, saves $65K. The model adds $29K on top (95% range $26K to $32K) and wins in 5 of 7 departments. If you did want the model, start small: the top 20% of products in each store, ranked on the year before, bring in 65% of what it saves.

Then there are the gaps. About 10% of product-days on sale fall in long runs of zeros that don't fit the product's usual pattern. If those were empty shelves, the model would cost $8K more than the simple rule, because it learned from the gaps. I can't settle this without stock records.

Delivery turned out to matter more than either forecasting step. Getting orders before the next week starts, instead of a week later, saves $134K. Transport cost is not included.

![Value of each improvement](docs/img/value_of_forecast.png)

## How it works

| Step | What happens |
|---|---|
| Clean ([sql/](sql)) | DuckDB turns 59 million daily rows into 277 complete weeks and removes 12.3 million rows from before each product went on sale |
| Forecast | LightGBM predicts a range of demand for the two weeks an order has to cover. Its middle forecast misses by 29% of units, against 33% for the average of the last four weeks |
| Compare | The simple rules get the same tuning as the model. Settings are picked on one year and judged on the next |
| Simulate | Weekly orders for every product. Stock carries over, unmet demand is lost, and a share of leftovers can spoil. At the chosen settings 98% of demand is met |
| Cost | Margin 24.6% (Walmart annual report), 40% of missed sales really lost (Gruen and others, 2002), storage 25% of stock value a year |
| Rank ([SQL](sql/analysis/where_the_saving_is.sql)) | Sorts products by sales and gaps to find where the model earns its saving |

[Definitions](docs/metrics.md) · [Data problems](docs/data_quality.md) · [Decisions and why](docs/decisions.md)

## Limits

All departments share one margin and one storage cost. Real ones differ, and with product names hidden I can't tell which foods are fresh.

Sales stand in for demand, so true demand is higher wherever a shelf was empty. Pack sizes, minimum orders, shelf space and transport cost are left out. It is one test year, and the ten stores' data holds only part of what they sell.

## Rebuild

Python 3.13. The download is 325 MB and the run took about 30 minutes on 4 cores with 16 GB of memory, nearly all of it model training.

```
pip install -r requirements.txt
python src/run_all.py                      # download, build, train, simulate, test
python -m http.server 8000 -d site         # dashboard at http://localhost:8000
```

Published numbers are saved in [results/](results), with a short guide to each file. The tests check the headline figures in the documents against them. Without the downloaded data, `python -m pytest` runs the 15 checks that need only the saved results and skips the other 8.

## Source

M5 competition data from Walmart, published by the University of Nicosia ([M5 repository](https://github.com/Mcompetitions/M5-methods)) and described in Makridakis, Spiliotis and Assimakopoulos (2022), *International Journal of Forecasting* 38(4). I found no explicit licence with the files, so they are not included here. Check the terms before any commercial use.
