# Definitions

## Measured, from the data
| Term | Meaning |
|---|---|
| Week | Saturday to Friday, as in the source. The last two days of the data are dropped because they do not fill a week |
| On sale | A product counts from the first week in which the store has a price for it |
| Demand | Units sold. True demand is higher, because sales can't exceed what was on the shelf |
| Forecast error | Sum of absolute errors divided by units sold. It weights products by volume and works with zeros |

## Simulated
| Term | Meaning |
|---|---|
| Stock target | The level that shelf stock plus stock on the way is brought up to at the end of each week |
| "Cover demand 95% of the time" | The target is the demand level that the model expects to be exceeded in 5 of 100 order periods |
| Safety stock from past variation | Average of the last 4 weeks × weeks to cover, plus a number of standard deviations × √weeks to cover. The deviation uses the last 52 weeks |
| Order period | The weeks an order must cover: two with delivery one week later, one with delivery before the next week |
| Little or no extra stock | A target near 50%: order about what the model expects to sell |
| Demand met | Value sold divided by value demanded |
| Leftover stock | Units on the shelf at the end of a week |
| Waste | A fixed share of leftover stock thrown away each week |

## Cost per $1 of shelf price
| Cost | Formula | Base case |
|---|---|---|
| Missed sale | margin × share truly lost | 0.246 × 0.40 = $0.0984 |
| Spare unit for one week | (1 − margin) × yearly storage rate ÷ 52 | 0.754 × 0.25 ÷ 52 = $0.0036 |
| Wasted unit | 1 − margin | $0.754 |

## Where the assumptions come from
| Assumption | Base | Tested | Source |
|---|---|---|---|
| Margin | 24.6% | 15% to 35% | Gross profit rate for the whole company, [Walmart annual report, fiscal 2016](https://www.sec.gov/Archives/edgar/data/104169/000010416916000079/wmtars-1312016.htm). Margins by department are not public |
| Missed sales truly lost | 40% | 100% | Shoppers facing an empty shelf: 31% go to another store and 9% do not buy; the rest switch product or wait (Gruen, Corsten and Bharadwaj 2002, table quoted in [this paper](https://epub.uni-regensburg.de/21309/1/Diskussionsbeitrag_Stock-out__management.pdf)) |
| Storage cost | 25% of stock value a year | 15% to 40% | Common range of 20% to 30% ([NetSuite](https://www.netsuite.com/portal/resource/articles/inventory-management/inventory-carrying-costs.shtml)). This is a rule of thumb |
| Weekly waste | 0% | up to 30% | Unknown for these products, so it is shown as a scenario |
| Delivery | One week after ordering | Before the next week starts | Unknown, so both are shown |
