# How much stock to order in ten Walmart stores

For store replenishment managers and supply chain leads
Simulation on real sales of 30,490 product-store pairs, year to May 2016

For products that keep, order enough to cover demand 95% of the time, and set the safety stock from each product's own past sales. For products where about 5% of leftovers spoil each week, hold little or no extra stock. Before paying for a forecasting model, check why some products have long gaps in sales.

## Why

A missed sale costs as much as storing one spare unit for about 27 weeks. Ordering only the expected demand costs $941K a year in missed sales and storage, on sales of $44.9 million. At the 95% target it is $371K. One spoiled unit costs as much as almost eight missed sales, so with 5% spoilage the cheapest targets are 50% to 70%.

![Yearly cost by stock target](img/cost_by_target.png)

## Savings per year

Safety stock based on past variation, not a fixed number of weeks, saves $65K. A forecasting model saves another $29K (range $26K to $32K; $22K in the year before), and the top 20% of products bring in 65% of that. Delivery before the next week starts, not a week later, saves $134K ($257 per store per week) before transport cost.

## What could be wrong

- The margin (24.6%), the storage cost (25% of stock value a year) and the share of missed sales really lost (40%) are assumptions. Other values change the dollar amounts, but the order of the three savings stayed the same in all six cases I tested for products that keep.
- About 10% of product-days are in unusual gaps in sales. If these were empty shelves, the model would cost $8K a year more than the simple rule.
- Product names are hidden, so I can't say which foods are fresh.

## Next steps

1. Enter your own margins, storage costs and spoilage in the dashboard.
2. Check the longest sales gaps against stock records. If most were empty shelves, skip the model.
3. Try the 95% target in two stores for eight weeks, next to two similar stores.
4. Ask logistics for the cost of faster delivery. It pays off below $257 per store per week.
