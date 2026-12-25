# How much stock to order in ten Walmart stores

For store replenishment managers and supply chain leads
Simulation on real sales of 30,490 product-store pairs, year to May 2016

For products that keep, order enough to cover demand 95% of the time, and set the safety stock from each product's own past sales. If 4% to 5% or more of the leftovers spoil each week, order only the expected demand. Before paying for a forecasting model, find out why some products show long gaps in sales.

## Why

A missed sale costs as much as storing one spare unit for about 27 weeks. Ordering only the expected demand costs $941K a year in missed sales and storage, on sales of $44.9 million. At the 95% target it is $371K. With spoilage this changes, since one spoiled unit costs as much as almost eight missed sales.

![Yearly cost by stock target](img/cost_by_target.png)

## Savings per year

Setting safety stock from past variation instead of a fixed number of weeks saves $65K. A forecasting model saves another $29K (range $26K to $32K), and the top 20% of products bring in 65% of that. Delivery before the next week starts, instead of a week later, saves $134K. That is $257 per store per week, before transport cost.

## What could be wrong

- The margin (24.6%), the storage cost (25% of stock value a year) and the share of missed sales really lost (40%) are assumptions. With other values the dollar amounts change. For products that keep, the order of the three savings stayed the same in all six cases I tested.
- About 10% of product-days are in unusual gaps in sales. If these were empty shelves, the model would cost $8K a year more than the simple rule.
- Product names are hidden, so I can't say which foods are fresh.

## Next steps

1. Enter your own margins, storage costs and spoilage in the dashboard.
2. Compare the longest sales gaps with stock records. If most were empty shelves, skip the model.
3. Try the 95% target in two stores for eight weeks and compare with two similar stores.
4. Ask logistics what faster delivery would cost. It pays off below $257 per store per week.
